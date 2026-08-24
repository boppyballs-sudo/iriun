"""State Tracker - Remembers all applied optimizations.

Persists a JSON file tracking which optimizations have been applied,
so the user never has to guess if something was already done.
"""

import os
import json
import time
import sys
from pathlib import Path

def _get_base_dir():
    """Get the base directory for state files. Works in both dev and PyInstaller builds."""
    if getattr(sys, 'frozen', False):
        # PyInstaller build - use the directory containing the exe
        return os.path.dirname(sys.executable)
    else:
        # Development - use the project root
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

STATE_DIR = os.path.join(_get_base_dir(), ".iriun_state")
STATE_FILE = os.path.join(STATE_DIR, "applied.json")


def _ensure_dir():
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
    except OSError:
        pass


def _load_state():
    _ensure_dir()
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
        except (json.JSONDecodeError, IOError, OSError):
            pass
    return {}


def _save_state(state):
    _ensure_dir()
    try:
        # Write to temp file first, then rename (atomic on most filesystems)
        tmp_file = STATE_FILE + ".tmp"
        with open(tmp_file, "w") as f:
            json.dump(state, f, indent=2)
        # Replace old file with new
        if os.path.exists(STATE_FILE):
            os.remove(STATE_FILE)
        os.rename(tmp_file, STATE_FILE)
    except (IOError, OSError):
        # Clean up temp file if rename failed
        try:
            if os.path.exists(tmp_file):
                os.remove(tmp_file)
        except OSError:
            pass


def mark_applied(category, key, value=True):
    """Mark an optimization as applied."""
    state = _load_state()
    if category not in state:
        state[category] = {}
    state[category][key] = {
        "applied": True,
        "value": value,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    _save_state(state)


def is_applied(category, key):
    """Check if an optimization has been applied."""
    state = _load_state()
    cat = state.get(category, {})
    entry = cat.get(key, {})
    return entry.get("applied", False)


def get_applied_value(category, key):
    """Get the value of an applied optimization."""
    state = _load_state()
    cat = state.get(category, {})
    entry = cat.get(key, {})
    return entry.get("value", None)


def get_applied_time(category, key):
    """Get when an optimization was applied."""
    state = _load_state()
    cat = state.get(category, {})
    entry = cat.get(key, {})
    return entry.get("timestamp", None)


def get_category_state(category):
    """Get all applied optimizations in a category."""
    state = _load_state()
    return state.get(category, {})


def clear_category(category):
    """Clear all tracking for a category."""
    state = _load_state()
    if category in state:
        del state[category]
    _save_state(state)


def clear_keys_by_prefix(category, prefix):
    """Clear all keys in a category that start with a given prefix."""
    state = _load_state()
    cat = state.get(category, {})
    keys_to_remove = [k for k in cat if k.startswith(prefix)]
    for key in keys_to_remove:
        del cat[key]
    if keys_to_remove:
        _save_state(state)
    return len(keys_to_remove)


def clear_all():
    """Clear all tracking."""
    _save_state({})


def get_all_state():
    """Get the entire state."""
    return _load_state()


def check_roblox_flags():
    """Check which Roblox flags are currently applied."""
    try:
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from modules.roblox_optimizer import read_current_flags, ALLOWLISTED_FLAGS
        flags = read_current_flags()
        return {
            "total_flags": len(flags),
            "safe_flags": sum(1 for k in flags if k in ALLOWLISTED_FLAGS),
            "risky_flags": sum(1 for k in flags if k not in ALLOWLISTED_FLAGS),
            "flags": flags,
        }
    except Exception:
        return {"total_flags": 0, "safe_flags": 0, "risky_flags": 0, "flags": {}}


def check_windows_optimizations():
    """Check which Windows optimizations have been applied via the main tool."""
    import subprocess
    results = {}

    # Check power plan
    try:
        r = subprocess.run(["powercfg", "/getactivescheme"], capture_output=True, text=True, timeout=10)
        if r.returncode == 0:
            if "Ultimate" in r.stdout:
                results["power_plan"] = "Ultimate Performance"
            elif "High" in r.stdout:
                results["power_plan"] = "High Performance"
            elif "Balanced" in r.stdout:
                results["power_plan"] = "Balanced"
            else:
                results["power_plan"] = "Custom"
    except Exception:
        results["power_plan"] = "Unknown"

    # Check Game Mode
    try:
        r = subprocess.run(
            ["reg", "query", r"HKCU\Software\Microsoft\GameBar", "/v", "AllowAutoGameMode"],
            capture_output=True, text=True, timeout=5
        )
        if "0x0" in r.stdout:
            results["game_mode"] = "Disabled"
        elif "0x1" in r.stdout:
            results["game_mode"] = "Enabled"
        else:
            results["game_mode"] = "Default"
    except Exception:
        results["game_mode"] = "Unknown"

    # Check UAC
    try:
        r = subprocess.run(
            ["reg", "query", r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System", "/v", "EnableLUA"],
            capture_output=True, text=True, timeout=5
        )
        if "0x0" in r.stdout:
            results["uac"] = "Disabled"
        elif "0x1" in r.stdout:
            results["uac"] = "Enabled"
        else:
            results["uac"] = "Unknown"
    except Exception:
        results["uac"] = "Unknown"

    # Check Windows Installer service
    try:
        r = subprocess.run(["sc", "qc", "msiserver"], capture_output=True, text=True, timeout=5)
        if "DISABLED" in r.stdout:
            results["windows_installer"] = "Disabled"
        elif "AUTO_START" in r.stdout or "DEMAND_START" in r.stdout:
            results["windows_installer"] = "Enabled"
        else:
            results["windows_installer"] = "Unknown"
    except Exception:
        results["windows_installer"] = "Unknown"

    # Check TrustedInstaller service
    try:
        r = subprocess.run(["sc", "qc", "TrustedInstaller"], capture_output=True, text=True, timeout=5)
        if "DISABLED" in r.stdout:
            results["trusted_installer"] = "Disabled"
        elif "AUTO_START" in r.stdout:
            results["trusted_installer"] = "Enabled"
        else:
            results["trusted_installer"] = "Unknown"
    except Exception:
        results["trusted_installer"] = "Unknown"

    # Check Software Protection service
    try:
        r = subprocess.run(["sc", "qc", "sppsvc"], capture_output=True, text=True, timeout=5)
        if "DISABLED" in r.stdout:
            results["software_protection"] = "Disabled"
        elif "AUTO_START" in r.stdout:
            results["software_protection"] = "Enabled"
        else:
            results["software_protection"] = "Unknown"
    except Exception:
        results["software_protection"] = "Unknown"

    # Check Nvidia Container services
    try:
        r = subprocess.run(["sc", "qc", "NVDisplay.ContainerLocalSystem"], capture_output=True, text=True, timeout=5)
        if "DISABLED" in r.stdout:
            results["nvidia_container"] = "Disabled"
        elif "AUTO_START" in r.stdout:
            results["nvidia_container"] = "Enabled"
        else:
            results["nvidia_container"] = "Not found"
    except Exception:
        results["nvidia_container"] = "Not found"

    # Check Task Scheduler service
    try:
        r = subprocess.run(["sc", "qc", "Schedule"], capture_output=True, text=True, timeout=5)
        if "DISABLED" in r.stdout:
            results["task_scheduler"] = "Disabled"
        elif "AUTO_START" in r.stdout:
            results["task_scheduler"] = "Enabled"
        else:
            results["task_scheduler"] = "Unknown"
    except Exception:
        results["task_scheduler"] = "Unknown"

    # Check Xbox services
    try:
        r = subprocess.run(["sc", "qc", "XblAuthManager"], capture_output=True, text=True, timeout=5)
        if "DISABLED" in r.stdout:
            results["xbox_services"] = "Disabled"
        elif "DEMAND_START" in r.stdout or "AUTO_START" in r.stdout:
            results["xbox_services"] = "Enabled"
        else:
            results["xbox_services"] = "Unknown"
    except Exception:
        results["xbox_services"] = "Unknown"

    # Check Bluetooth services
    try:
        r = subprocess.run(["sc", "qc", "bthserv"], capture_output=True, text=True, timeout=5)
        if "DISABLED" in r.stdout:
            results["bluetooth"] = "Disabled"
        elif "DEMAND_START" in r.stdout or "AUTO_START" in r.stdout:
            results["bluetooth"] = "Enabled"
        else:
            results["bluetooth"] = "Unknown"
    except Exception:
        results["bluetooth"] = "Unknown"

    # Check WiFi services
    try:
        r = subprocess.run(["sc", "qc", "WlanSvc"], capture_output=True, text=True, timeout=5)
        if "DISABLED" in r.stdout:
            results["wifi"] = "Disabled"
        elif "AUTO_START" in r.stdout:
            results["wifi"] = "Enabled"
        else:
            results["wifi"] = "Unknown"
    except Exception:
        results["wifi"] = "Unknown"

    # Check IPv6
    try:
        r = subprocess.run(
            ["reg", "query", r"HKLM\SYSTEM\CurrentControlSet\Services\Tcpip6\Parameters", "/v", "DisabledComponents"],
            capture_output=True, text=True, timeout=5
        )
        if "0x0" in r.stdout or "The system cannot find" in r.stdout:
            results["ipv6"] = "Enabled"
        elif "0xff" in r.stdout or "0x20" in r.stdout:
            results["ipv6"] = "Disabled"
        else:
            results["ipv6"] = "Unknown"
    except Exception:
        results["ipv6"] = "Unknown"

    # Check power plan count (for duplicates)
    try:
        r = subprocess.run(["powercfg", "/list"], capture_output=True, text=True, timeout=10)
        if r.returncode == 0:
            plan_count = sum(1 for line in r.stdout.split('\n') if "Power Scheme GUID:" in line)
            results["power_plan_count"] = plan_count
    except Exception:
        results["power_plan_count"] = 0

    return results


def get_status_summary():
    """Get a summary of all applied optimizations."""
    state = _load_state()
    summary = {
        "roblox": get_category_state("roblox"),
        "discord": get_category_state("discord"),
        "windows": get_category_state("windows"),
        "total_applied": sum(len(cat) for cat in state.values()),
    }
    return summary


def is_first_run():
    """Check if this is the first time running the app."""
    state = _load_state()
    return len(state) == 0


def scan_system():
    """Scan the system for existing optimizations and current state."""
    results = {
        "roblox": {},
        "discord": {},
        "windows": {},
    }

    # Scan Roblox
    try:
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from modules.roblox_optimizer import find_roblox_install, read_current_flags, ALLOWLISTED_FLAGS
        roblox_install = find_roblox_install()
        results["roblox"]["installed"] = roblox_install is not None
        results["roblox"]["install_path"] = roblox_install or "Not found"
        flags = read_current_flags()
        results["roblox"]["total_flags"] = len(flags)
        results["roblox"]["safe_flags"] = sum(1 for k in flags if k in ALLOWLISTED_FLAGS)
        results["roblox"]["risky_flags"] = sum(1 for k in flags if k not in ALLOWLISTED_FLAGS)
        results["roblox"]["has_fps_cap"] = "DFIntTaskSchedulerTargetFps" in flags
        results["roblox"]["renderer"] = "D3D11" if flags.get("FFlagDebugGraphicsPreferD3D11", "").lower() == "true" else (
            "Vulkan" if flags.get("FFlagDebugGraphicsPreferVulkan", "").lower() == "true" else (
                "OpenGL" if flags.get("FFlagDebugGraphicsPreferOpenGL", "").lower() == "true" else "Default"
            )
        )
    except Exception as e:
        results["roblox"]["error"] = str(e)

    # Scan Discord
    try:
        from modules.discord_optimizer import DISCORD_VARIANTS, get_cache_size
        for variant_name, variant_info in DISCORD_VARIANTS.items():
            data_dir = variant_info["data_dir"]
            installed = os.path.exists(data_dir)
            cache_size = get_cache_size(variant_name)
            results["discord"][variant_name] = {
                "installed": installed,
                "cache_mb": round(cache_size / (1024 * 1024), 1),
            }
    except Exception as e:
        results["discord"]["error"] = str(e)

    # Scan Windows
    results["windows"] = check_windows_optimizations()

    # Check Roblox priority
    try:
        import subprocess
        r = subprocess.run(
            ["reg", "query", r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Image File Execution Options\RobloxPlayerBeta.exe\PerfOptions", "/v", "CpuPriorityClass"],
            capture_output=True, text=True, timeout=5
        )
        if "0x3" in r.stdout:
            results["roblox"]["priority"] = "High"
        elif "0x2" in r.stdout:
            results["roblox"]["priority"] = "Normal"
        elif "0x1" in r.stdout:
            results["roblox"]["priority"] = "Low"
        else:
            results["roblox"]["priority"] = "Not set"
    except Exception:
        results["roblox"]["priority"] = "Not set"

    return results


def first_run_scan():
    """Run a comprehensive first-time scan and display results."""
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from modules.ui import Colors, print_status, print_separator, print_success, print_warning, print_info

    print()
    print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}FULL SYSTEM SCAN{Colors.RESET}")
    print_separator("═", 60, Colors.BRIGHT_CYAN)
    print()

    results = scan_system()

    # Roblox section
    print(f"  {Colors.BRIGHT_CYAN}{Colors.BOLD}ROBLOX{Colors.RESET}")
    print_separator("─", 40, Colors.DIM)
    roblox = results.get("roblox", {})
    if roblox.get("installed"):
        print_success(f"Found: {roblox.get('install_path', 'Unknown')}")
        print_info(f"Flags: {roblox.get('total_flags', 0)} total ({roblox.get('safe_flags', 0)} safe, {roblox.get('risky_flags', 0)} risky)")
        print_info(f"Renderer: {roblox.get('renderer', 'Default')}")
        print_info(f"FPS Cap: {'Set' if roblox.get('has_fps_cap') else 'Default'}")
        print_info(f"Priority: {roblox.get('priority', 'Not set')}")
    else:
        print_warning("Roblox not found")
    print()

    # Discord section
    print(f"  {Colors.BRIGHT_BLUE}{Colors.BOLD}DISCORD{Colors.RESET}")
    print_separator("─", 40, Colors.DIM)
    discord = results.get("discord", {})
    found_any = False
    for variant_name in ["Stable", "PTB", "Canary"]:
        variant = discord.get(variant_name, {})
        if variant.get("installed"):
            found_any = True
            print_success(f"{variant_name}: Installed (Cache: {variant.get('cache_mb', 0)} MB)")
    if not found_any:
        print_warning("Discord not found")
    print()

    # Windows section - comprehensive
    print(f"  {Colors.BRIGHT_GREEN}{Colors.BOLD}WINDOWS OPTIMIZATIONS{Colors.RESET}")
    print_separator("─", 40, Colors.DIM)
    windows = results.get("windows", {})

    # Power plan
    power_plan = windows.get('power_plan', 'Unknown')
    if power_plan in ("Ultimate Performance", "High Performance"):
        print_success(f"Power Plan: {power_plan}")
    else:
        print_warning(f"Power Plan: {power_plan}")

    # Power plan duplicates
    plan_count = windows.get('power_plan_count', 0)
    if plan_count > 3:
        print_warning(f"Power Plans: {plan_count} found (likely duplicates!)")
        print_info("Run 'Power Plan Cleanup' in Fixers to clean up")

    # Game Mode
    game_mode = windows.get('game_mode', 'Unknown')
    if game_mode == "Disabled":
        print_success(f"Game Mode: {game_mode}")
    else:
        print_info(f"Game Mode: {game_mode}")

    # UAC
    uac = windows.get('uac', 'Unknown')
    if uac == "Disabled":
        print_success(f"UAC: {uac}")
    else:
        print_info(f"UAC: {uac}")

    # Services
    print()
    print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}SERVICES{Colors.RESET}")
    print_separator("─", 40, Colors.DIM)

    # Windows Installer
    installer = windows.get('windows_installer', 'Unknown')
    if installer == "Disabled":
        print_warning(f"Windows Installer: {installer}")
    else:
        print_success(f"Windows Installer: {installer}")

    # TrustedInstaller
    trusted = windows.get('trusted_installer', 'Unknown')
    if trusted == "Disabled":
        print_warning(f"TrustedInstaller: {trusted}")
    else:
        print_success(f"TrustedInstaller: {trusted}")

    # Software Protection
    software = windows.get('software_protection', 'Unknown')
    if software == "Disabled":
        print_warning(f"Software Protection: {software}")
    else:
        print_success(f"Software Protection: {software}")

    # Nvidia Container
    nvidia = windows.get('nvidia_container', 'Not found')
    if nvidia == "Disabled":
        print_warning(f"Nvidia Container: {nvidia}")
    elif nvidia == "Not found":
        print_info(f"Nvidia Container: {nvidia}")
    else:
        print_success(f"Nvidia Container: {nvidia}")

    # Task Scheduler
    task_sched = windows.get('task_scheduler', 'Unknown')
    if task_sched == "Disabled":
        print_warning(f"Task Scheduler: {task_sched}")
    else:
        print_success(f"Task Scheduler: {task_sched}")

    # Xbox Services
    xbox = windows.get('xbox_services', 'Unknown')
    if xbox == "Disabled":
        print_warning(f"Xbox Services: {xbox}")
    else:
        print_success(f"Xbox Services: {xbox}")

    # Bluetooth
    bluetooth = windows.get('bluetooth', 'Unknown')
    if bluetooth == "Disabled":
        print_warning(f"Bluetooth: {bluetooth}")
    else:
        print_success(f"Bluetooth: {bluetooth}")

    # WiFi
    wifi = windows.get('wifi', 'Unknown')
    if wifi == "Disabled":
        print_warning(f"WiFi: {wifi}")
    else:
        print_success(f"WiFi: {wifi}")

    # IPv6
    ipv6 = windows.get('ipv6', 'Unknown')
    if ipv6 == "Disabled":
        print_warning(f"IPv6: {ipv6}")
    else:
        print_success(f"IPv6: {ipv6}")

    print()

    # Summary
    print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}SUMMARY{Colors.RESET}")
    print_separator("─", 40, Colors.DIM)

    total_applied = get_status_summary().get("total_applied", 0)
    if total_applied > 0:
        print_success(f"Previously applied optimizations: {total_applied}")
    else:
        print_info("No optimizations applied yet - ready to optimize!")

    # Recommendations
    print()
    print(f"  {Colors.BRIGHT_YELLOW}{Colors.BOLD}RECOMMENDATIONS{Colors.RESET}")
    print_separator("─", 40, Colors.DIM)

    if power_plan not in ("Ultimate Performance", "High Performance"):
        print_info("Consider switching to High Performance power plan")
    if plan_count > 3:
        print_info("Run Power Plan Cleanup to remove duplicates")
    if roblox.get("installed") and roblox.get("total_flags", 0) == 0:
        print_info("Run Roblox Optimizer to apply performance flags")
    if game_mode != "Disabled":
        print_info("Consider disabling Game Mode for better performance")
    if uac == "Enabled":
        print_info("Consider disabling UAC for fewer prompts")

    print()
    return results
