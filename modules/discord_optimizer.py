"""IRIUN - Discord Optimizer.

Reduces Discord's CPU/memory usage during gaming by:
- Lowering process priority
- Killing overlay process
- Clearing cache/GPU cache
- Managing startup entries
- Disabling hardware acceleration via settings
"""

import os
import sys
import json
import time
import shutil
import subprocess
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.ui import (
    Colors, clear, animate_text, animate_dots, loading_bar, spinner,
    print_header, print_banner as ui_banner, print_separator,
    print_success, print_error, print_warning, print_info, print_status,
    print_menu_item, ProgressBar,
)
from modules.state_tracker import (
    mark_applied, is_applied, get_category_state,
)
from modules import journal

# ============================================================================
# DISCORD PATHS
# ============================================================================
APPDATA = os.environ.get("APPDATA", "")
LOCAL_APPDATA = os.environ.get("LOCALAPPDATA", "")

DISCORD_VARIANTS = {
    "Stable": {
        "data_dir": os.path.join(APPDATA, "discord"),
        "install_dir": os.path.join(LOCAL_APPDATA, "Discord"),
        "process_name": "Discord.exe",
    },
    "PTB": {
        "data_dir": os.path.join(APPDATA, "discordptb"),
        "install_dir": os.path.join(LOCAL_APPDATA, "DiscordPTB"),
        "process_name": "DiscordPTB.exe",
    },
    "Canary": {
        "data_dir": os.path.join(APPDATA, "discordcanary"),
        "install_dir": os.path.join(LOCAL_APPDATA, "DiscordCanary"),
        "process_name": "DiscordCanary.exe",
    },
}

CACHE_FOLDERS = ["Cache", "Code Cache", "GPUCache", "blob_storage"]
SAFE_FOLDERS = ["Local Storage", "Session Storage", "IndexedDB"]


def print_banner():
    ui_banner(
        "IRIUN - DISCORD OPTIMIZER",
        "",
        Colors.BRIGHT_BLUE,
    )


# ============================================================================
# CACHE MANAGEMENT
# ============================================================================
def get_cache_size(variant="Stable"):
    """Get the total size of Discord cache folders."""
    variant_info = DISCORD_VARIANTS.get(variant)
    if not variant_info:
        return 0

    data_dir = variant_info["data_dir"]
    total_size = 0

    for folder in CACHE_FOLDERS:
        folder_path = os.path.join(data_dir, folder)
        if os.path.exists(folder_path):
            for root, dirs, files in os.walk(folder_path):
                for f in files:
                    try:
                        total_size += os.path.getsize(os.path.join(root, f))
                    except OSError:
                        pass

    return total_size


def get_log_size(variant="Stable"):
    """Get the size of Discord log files."""
    variant_info = DISCORD_VARIANTS.get(variant)
    if not variant_info:
        return 0

    data_dir = variant_info["data_dir"]
    total_size = 0

    # Log files
    logs_dir = os.path.join(data_dir, "logs")
    if os.path.exists(logs_dir):
        for root, dirs, files in os.walk(logs_dir):
            for f in files:
                try:
                    total_size += os.path.getsize(os.path.join(root, f))
                except OSError:
                    pass

    # Crash reports
    crash_dir = os.path.join(data_dir, "crashpad", "reports")
    if os.path.exists(crash_dir):
        for f in os.listdir(crash_dir):
            try:
                total_size += os.path.getsize(os.path.join(crash_dir, f))
            except OSError:
                pass

    return total_size


def clean_cache(variant="Stable", close_discord=True):
    """Clean Discord cache folders."""
    variant_info = DISCORD_VARIANTS.get(variant)
    if not variant_info:
        print_status(f"Unknown variant: {variant}", "ERROR")
        return 0

    data_dir = variant_info["data_dir"]
    process_name = variant_info["process_name"]

    if not os.path.exists(data_dir):
        print_status(f"Discord {variant} not found at: {data_dir}", "WARNING")
        return 0

    # Close Discord if requested
    if close_discord:
        try:
            subprocess.run(
                ["taskkill", "/F", "/IM", process_name],
                capture_output=True, timeout=10
            )
            time.sleep(2)
        except Exception:
            pass

    cleaned_size = 0
    for folder in CACHE_FOLDERS:
        folder_path = os.path.join(data_dir, folder)
        if os.path.exists(folder_path):
            folder_size = 0
            try:
                for root, dirs, files in os.walk(folder_path):
                    for f in files:
                        fp = os.path.join(root, f)
                        try:
                            folder_size += os.path.getsize(fp)
                            os.remove(fp)
                        except OSError:
                            pass
                cleaned_size += folder_size
                size_mb = folder_size / (1024 * 1024)
                print_status(f"Cleaned {folder}: {size_mb:.1f} MB", "SUCCESS")
            except Exception as e:
                print_status(f"Error cleaning {folder}: {e}", "WARNING")

    return cleaned_size


def clean_logs(variant="Stable"):
    """Clean Discord log files and crash reports."""
    variant_info = DISCORD_VARIANTS.get(variant)
    if not variant_info:
        return 0

    data_dir = variant_info["data_dir"]
    cleaned_size = 0

    # Clean logs
    logs_dir = os.path.join(data_dir, "logs")
    if os.path.exists(logs_dir):
        try:
            for f in os.listdir(logs_dir):
                fp = os.path.join(logs_dir, f)
                if os.path.isfile(fp):
                    cleaned_size += os.path.getsize(fp)
                    os.remove(fp)
            print_status("Cleaned log files", "SUCCESS")
        except Exception:
            pass

    # Clean crash reports
    crash_dir = os.path.join(data_dir, "crashpad", "reports")
    if os.path.exists(crash_dir):
        try:
            for f in os.listdir(crash_dir):
                fp = os.path.join(crash_dir, f)
                if os.path.isfile(fp):
                    cleaned_size += os.path.getsize(fp)
                    os.remove(fp)
            print_status("Cleaned crash reports", "SUCCESS")
        except Exception:
            pass

    return cleaned_size


def clean_old_versions():
    """Remove old Discord app versions (keeps latest)."""
    cleaned_size = 0

    for variant_name, variant_info in DISCORD_VARIANTS.items():
        install_dir = variant_info["install_dir"]
        if not os.path.exists(install_dir):
            continue

        # Find all app-* directories
        app_dirs = []
        for entry in os.listdir(install_dir):
            if entry.startswith("app-"):
                full_path = os.path.join(install_dir, entry)
                if os.path.isdir(full_path):
                    app_dirs.append((entry, full_path))

        if len(app_dirs) <= 1:
            continue

        # Sort by version (newest first)
        app_dirs.sort(reverse=True)

        # Keep the latest, remove the rest
        for name, path in app_dirs[1:]:
            try:
                dir_size = 0
                for root, dirs, files in os.walk(path):
                    for f in files:
                        try:
                            dir_size += os.path.getsize(os.path.join(root, f))
                        except OSError:
                            pass
                shutil.rmtree(path, ignore_errors=True)
                cleaned_size += dir_size
                print_status(f"Removed old {variant_name} version: {name} ({dir_size / (1024 * 1024):.1f} MB)", "SUCCESS")
            except Exception as e:
                print_status(f"Error removing {name}: {e}", "WARNING")

    return cleaned_size


# ============================================================================
# PROCESS MANAGEMENT
# ============================================================================
def kill_discord_processes():
    """Kill all Discord processes."""
    processes = ["Discord.exe", "DiscordPTB.exe", "DiscordCanary.exe", "DiscordOverlay.exe"]
    killed = 0

    for proc_name in processes:
        try:
            result = subprocess.run(
                ["taskkill", "/F", "/IM", proc_name],
                capture_output=True, timeout=10
            )
            if result.returncode == 0:
                killed += 1
                print_status(f"Killed {proc_name}", "SUCCESS")
        except Exception:
            pass

    if killed == 0:
        print_status("No Discord processes running", "INFO")
    return killed


def kill_overlay():
    """Kill only the Discord overlay process."""
    try:
        result = subprocess.run(
            ["taskkill", "/F", "/IM", "DiscordOverlay.exe"],
            capture_output=True, timeout=10
        )
        if result.returncode == 0:
            print_status("Killed Discord overlay process", "SUCCESS")
            return True
    except Exception:
        pass

    print_status("Discord overlay not running", "INFO")
    return False


def set_discord_priority(priority="below_normal"):
    """Set Discord process priority for all variants."""
    priority_map = {
        "low": "64",
        "below_normal": "16384",
        "normal": "32",
        "above_normal": "32768",
        "high": "128",
    }

    wmic_priority = priority_map.get(priority, "16384")

    for variant_name, variant_info in DISCORD_VARIANTS.items():
        process_name = variant_info["process_name"]
        try:
            result = subprocess.run(
                ["wmic", "process", "where", f"name='{process_name}'", "CALL", "setpriority", wmic_priority],
                capture_output=True, text=True, timeout=10
            )
            if "ReturnValue = 0" in result.stdout:
                print_status(f"Set {variant_name} priority to {priority}", "SUCCESS")
        except Exception:
            pass


def set_permanent_priority(priority="low"):
    """Set Discord CPU priority permanently via registry (IFEO)."""
    priority_map = {
        "low": "1",
        "normal": "2",
        "high": "3",
    }

    reg_priority = priority_map.get(priority, "1")

    for variant_name, variant_info in DISCORD_VARIANTS.items():
        process_name = variant_info["process_name"]
        try:
            reg_path = f"SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Image File Execution Options\\{process_name}\\PerfOptions"
            res = journal.set_registry_value(
                "discord", "HKLM", reg_path, "CpuPriorityClass", int(reg_priority), "REG_DWORD"
            )
            if res["ok"]:
                print_status(f"Set permanent {priority} priority for {variant_name}", "SUCCESS")
            else:
                print_status(res["message"], "WARNING")
        except Exception as e:
            print_status(f"Error setting priority for {variant_name}: {e}", "WARNING")


def restore_permanent_priority():
    """Remove permanent Discord CPU priority override."""
    for variant_name, variant_info in DISCORD_VARIANTS.items():
        process_name = variant_info["process_name"]
        try:
            reg_path = f"SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Image File Execution Options\\{process_name}\\PerfOptions"
            res = journal.delete_registry_value("discord", "HKLM", reg_path, "CpuPriorityClass")
            if res["ok"] and res["changed"]:
                print_status(f"Removed priority override for {variant_name}", "SUCCESS")
        except Exception:
            pass


# ============================================================================
# STARTUP MANAGEMENT
# ============================================================================
def disable_startup():
    """Disable Discord auto-start via registry."""
    run_key = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run"
    for variant_name, variant_info in DISCORD_VARIANTS.items():
        process_name = variant_info["process_name"].replace(".exe", "")
        # Try the variant's own name and the generic "Discord" name
        journal.delete_registry_value("discord", "HKCU", run_key, process_name)
        journal.delete_registry_value("discord", "HKCU", run_key, "Discord")

    print_status("Disabled Discord auto-start", "SUCCESS")


def enable_startup():
    """Re-enable Discord auto-start via registry."""
    discord_update = os.path.join(LOCAL_APPDATA, "Discord", "Update.exe")
    if os.path.exists(discord_update):
        try:
            run_key = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run"
            res = journal.set_registry_value(
                "discord", "HKCU", run_key, "Discord",
                f'"{discord_update}" --processStart Discord.exe', "REG_SZ",
            )
            if res["ok"]:
                print_status("Re-enabled Discord auto-start", "SUCCESS")
            else:
                print_status(res["message"], "WARNING")
        except Exception as e:
            print_status(f"Error enabling startup: {e}", "WARNING")
    else:
        print_status("Discord Update.exe not found", "ERROR")


# ============================================================================
# SETTINGS OPTIMIZATION
# ============================================================================
def get_settings_path(variant="Stable"):
    """Get the Discord settings.json path."""
    variant_info = DISCORD_VARIANTS.get(variant)
    if not variant_info:
        return None
    return os.path.join(variant_info["data_dir"], "settings.json")


def read_settings(variant="Stable"):
    """Read Discord settings.json."""
    path = get_settings_path(variant)
    if path and os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
    return {}


def apply_performance_settings(variant="Stable"):
    """Apply performance-optimized settings to Discord settings.json."""
    settings = read_settings(variant)

    # Performance settings
    settings["OPEN_ON_STARTUP"] = False
    settings["MINIMIZE_TO_TRAY"] = True

    path = get_settings_path(variant)
    if path:
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(settings, f, indent=2)
            print_status(f"Applied performance settings to {variant}", "SUCCESS")
            return True
        except IOError as e:
            print_status(f"Failed to write settings: {e}", "ERROR")
    return False


# ============================================================================
# LANGUAGE CLEANUP
# ============================================================================
def clean_language_packs(variant="Stable"):
    """Remove all language packs except en-US to save space."""
    variant_info = DISCORD_VARIANTS.get(variant)
    if not variant_info:
        return 0

    install_dir = variant_info["install_dir"]
    if not os.path.exists(install_dir):
        return 0

    cleaned_size = 0
    # Find the latest app-* directory
    app_dirs = sorted(
        [d for d in os.listdir(install_dir) if d.startswith("app-")],
        reverse=True
    )

    if not app_dirs:
        return 0

    locales_dir = os.path.join(install_dir, app_dirs[0], "locales")
    if not os.path.exists(locales_dir):
        return 0

    for f in os.listdir(locales_dir):
        if f == "en-US.pak":
            continue
        fp = os.path.join(locales_dir, f)
        if os.path.isfile(fp) and f.endswith(".pak"):
            try:
                cleaned_size += os.path.getsize(fp)
                os.remove(fp)
            except OSError:
                pass

    if cleaned_size > 0:
        print_status(f"Removed language packs: {cleaned_size / (1024 * 1024):.1f} MB", "SUCCESS")

    return cleaned_size


# ============================================================================
# GAMING MODE
# ============================================================================
def gaming_mode_enable():
    """Apply all Discord gaming optimizations at once."""
    print_status("Enabling Discord Gaming Mode...")

    # 1. Kill overlay
    kill_overlay()

    # 2. Lower priority
    set_discord_priority("below_normal")

    # 3. Set permanent low priority
    set_permanent_priority("low")

    # 4. Disable startup
    disable_startup()

    # 5. Apply performance settings
    for variant in DISCORD_VARIANTS:
        apply_performance_settings(variant)

    print_status("Discord Gaming Mode enabled!", "SUCCESS")
    print_status("Discord will run with reduced CPU/memory during gaming", "INFO")
    mark_applied("discord", "gaming_mode", True)


def gaming_mode_disable():
    """Restore Discord to normal operation."""
    print_status("Disabling Discord Gaming Mode...")

    # 1. Restore normal priority
    set_discord_priority("normal")

    # 2. Remove permanent priority override
    restore_permanent_priority()

    # 3. Re-enable startup
    enable_startup()

    print_status("Discord Gaming Mode disabled", "SUCCESS")
    print_status("Discord restored to normal operation", "INFO")


# ============================================================================
# DISPLAY STATE
# ============================================================================
def show_status():
    """Show current Discord status."""
    print("\n  Discord Status:")
    print("  " + "-" * 56)

    for variant_name, variant_info in DISCORD_VARIANTS.items():
        data_dir = variant_info["data_dir"]
        process_name = variant_info["process_name"]

        # Check if installed
        installed = os.path.exists(data_dir)
        # Check if running
        try:
            result = subprocess.run(
                ["tasklist", "/FI", f"IMAGENAME eq {process_name}"],
                capture_output=True, text=True, timeout=5
            )
            running = process_name.lower() in result.stdout.lower()
        except Exception:
            running = False

        status = "RUNNING" if running else ("INSTALLED" if installed else "NOT FOUND")
        cache_size = get_cache_size(variant_name) / (1024 * 1024)

        print(f"  {variant_name:10} | {status:12} | Cache: {cache_size:.1f} MB")

    print()


# ============================================================================
# MAIN RUN FUNCTION
# ============================================================================
def _show_status_bar():
    """Show current Discord status with applied optimizations."""
    for variant_name, variant_info in DISCORD_VARIANTS.items():
        data_dir = variant_info["data_dir"]
        process_name = variant_info["process_name"]
        installed = os.path.exists(data_dir)
        try:
            result = subprocess.run(
                ["tasklist", "/FI", f"IMAGENAME eq {process_name}"],
                capture_output=True, text=True, timeout=5)
            running = process_name.lower() in result.stdout.lower()
        except Exception:
            running = False
        cache_size = get_cache_size(variant_name) / (1024 * 1024)
        if running:
            status = f"{Colors.BRIGHT_GREEN}RUNNING{Colors.RESET}"
        elif installed:
            status = f"{Colors.BRIGHT_CYAN}INSTALLED{Colors.RESET}"
        else:
            status = f"{Colors.DIM}NOT FOUND{Colors.RESET}"
        print_status(f"{Colors.BRIGHT_WHITE}{variant_name:10}{Colors.RESET} | {status} | Cache: {Colors.BRIGHT_YELLOW}{cache_size:.1f} MB{Colors.RESET}")

    # Show applied optimizations
    discord_state = get_category_state("discord")
    if discord_state:
        print()
        print(f"  {Colors.BRIGHT_GREEN}✓ APPLIED:{Colors.RESET}")
        for key, entry in discord_state.items():
            if entry.get("applied"):
                value = entry.get("value", "")
                ts = entry.get("timestamp", "")
                label = key.replace("_", " ").title()
                if isinstance(value, bool):
                    value_str = "Yes" if value else "No"
                else:
                    value_str = str(value)
                print(f"    {Colors.BRIGHT_GREEN}●{Colors.RESET} {label}: {Colors.BRIGHT_WHITE}{value_str}{Colors.RESET} {Colors.DIM}({ts}){Colors.RESET}")


def run():
    """Run the Discord optimizer module with menu."""
    while True:
        clear()
        print_banner()
        _show_status_bar()

        print()
        print_separator("─", 60, Colors.DIM)
        print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}GAMING MODE{Colors.RESET}")
        print_separator("─", 60, Colors.DIM)
        print_menu_item(1, "Gaming Mode ON", "All optimizations at once", Colors.BRIGHT_GREEN)
        print_menu_item(2, "Gaming Mode OFF", "Restore normal operation", Colors.BRIGHT_YELLOW)
        print()
        print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}CLEANUP{Colors.RESET}")
        print_separator("─", 60, Colors.DIM)
        print_menu_item(3, "Clean Cache", "Cache, GPUCache, Code Cache", Colors.BRIGHT_CYAN)
        print_menu_item(4, "Clean Logs", "Log files and crash reports", Colors.BRIGHT_CYAN)
        print_menu_item(5, "Clean Old Versions", "Remove outdated app-* folders", Colors.BRIGHT_CYAN)
        print_menu_item(6, "Clean Language Packs", "Keep en-US only", Colors.BRIGHT_CYAN)
        print()
        print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}PROCESS & PRIORITY{Colors.RESET}")
        print_separator("─", 60, Colors.DIM)
        print_menu_item(7, "Kill Overlay", "Close overlay process", Colors.BRIGHT_RED)
        print_menu_item(8, "Kill All Discord", "Close all Discord processes", Colors.BRIGHT_RED)
        print_menu_item(9, "Set Low Priority", "Permanent via registry", Colors.BRIGHT_GREEN)
        print_menu_item(10, "Remove Priority", "Restore default priority", Colors.BRIGHT_YELLOW)
        print()
        print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}STARTUP{Colors.RESET}")
        print_separator("─", 60, Colors.DIM)
        print_menu_item(11, "Disable Auto-Start", "Stop Discord from starting on boot", Colors.BRIGHT_YELLOW)
        print_menu_item(12, "Enable Auto-Start", "Allow Discord to start on boot", Colors.BRIGHT_GREEN)
        print()
        print_separator("─", 60, Colors.DIM)
        print_menu_item(13, "Exit", "", Colors.BRIGHT_RED)
        print()

        choice = input(f"  {Colors.BRIGHT_BLUE}Select an option: {Colors.RESET}").strip()

        if choice == "1":
            clear()
            print_banner()
            animate_dots("Enabling gaming mode", Colors.BRIGHT_GREEN, 4, 0.12)
            gaming_mode_enable()
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "2":
            clear()
            print_banner()
            animate_dots("Restoring normal mode", Colors.BRIGHT_YELLOW, 3, 0.15)
            gaming_mode_disable()
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "3":
            clear()
            print_banner()
            animate_dots("Scanning cache", Colors.BRIGHT_CYAN, 3, 0.15)
            total = 0
            for variant in DISCORD_VARIANTS:
                total += clean_cache(variant, close_discord=False)
            if total > 0:
                print_success(f"Total cache cleaned: {total / (1024 * 1024):.1f} MB")
            else:
                print_info("No cache to clean")
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "4":
            clear()
            print_banner()
            animate_dots("Scanning logs", Colors.BRIGHT_CYAN, 3, 0.15)
            total = 0
            for variant in DISCORD_VARIANTS:
                total += clean_logs(variant)
            if total > 0:
                print_success(f"Total cleaned: {total / (1024 * 1024):.1f} MB")
            else:
                print_info("No logs to clean")
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "5":
            clear()
            print_banner()
            animate_dots("Scanning old versions", Colors.BRIGHT_CYAN, 3, 0.15)
            clean_old_versions()
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "6":
            clear()
            print_banner()
            animate_dots("Scanning language packs", Colors.BRIGHT_CYAN, 3, 0.15)
            total = 0
            for variant in DISCORD_VARIANTS:
                total += clean_language_packs(variant)
            if total == 0:
                print_info("No language packs to clean")
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "7":
            clear()
            print_banner()
            kill_overlay()
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "8":
            clear()
            print_banner()
            kill_discord_processes()
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "9":
            clear()
            print_banner()
            animate_dots("Setting permanent low priority", Colors.BRIGHT_GREEN, 3, 0.15)
            set_permanent_priority("low")
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "10":
            clear()
            print_banner()
            animate_dots("Removing priority override", Colors.BRIGHT_YELLOW, 3, 0.15)
            restore_permanent_priority()
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "11":
            clear()
            print_banner()
            animate_dots("Disabling auto-start", Colors.BRIGHT_YELLOW, 3, 0.15)
            disable_startup()
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "12":
            clear()
            print_banner()
            animate_dots("Enabling auto-start", Colors.BRIGHT_GREEN, 3, 0.15)
            enable_startup()
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "13":
            clear()
            print_banner()
            animate_text("  Goodbye!", Colors.BRIGHT_GREEN, 0.03)
            break

        else:
            print_error("Invalid option!")
            time.sleep(0.8)


def run_all():
    """Run all Discord optimizations non-interactively."""
    print_banner()
    print_status("Running all Discord optimizations...", "APPLY")
    print()

    steps = [
        ("Enabling gaming mode", gaming_mode_enable),
        ("Cleaning cache", lambda: sum(clean_cache(v, close_discord=False) for v in DISCORD_VARIANTS)),
        ("Cleaning logs", lambda: sum(clean_logs(v) for v in DISCORD_VARIANTS)),
        ("Removing old versions", clean_old_versions),
        ("Cleaning language packs", lambda: sum(clean_language_packs(v) for v in DISCORD_VARIANTS)),
    ]

    progress = ProgressBar(len(steps))
    for name, func in steps:
        progress.update(name)
        func()

    print()
    print_success("All Discord optimizations applied!")
    print()


if __name__ == "__main__":
    run()
