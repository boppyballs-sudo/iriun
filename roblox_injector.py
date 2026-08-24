"""IRIUN - Roblox Injector. Pre-injects FFlags and applies runtime optimizations.

This script runs in the background and:
1. Writes FFlags to ClientAppSettings.json IMMEDIATELY (before Roblox launches)
2. Continuously monitors the file to keep it fresh (handles Roblox updates)
3. When Roblox is detected running, applies runtime optimizations (priority, GPU, etc.)
4. Logs all actions

Flags are always on disk so they're ready before Roblox ever starts.
Can be placed in Windows startup to run automatically.
"""

import os
import sys
import json
import time
import subprocess
import ctypes
import threading
from pathlib import Path

# Optional imports for tray icon — injector works without them
_HAS_TRAY = False
try:
    from PIL import Image, ImageDraw
    import pystray
    _HAS_TRAY = True
except ImportError:
    pass

# Hide all subprocess windows
NO_WINDOW = subprocess.CREATE_NO_WINDOW

# ============================================================================
# PATHS
# ============================================================================
def _get_base_dir():
    """Get the base directory. Works in both dev and PyInstaller builds."""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.abspath(__file__))

SCRIPT_DIR = _get_base_dir()
LOCAL_APPDATA = os.environ.get("LOCALAPPDATA", "")
APPDATA = os.environ.get("APPDATA", "")
STATE_DIR = os.path.join(SCRIPT_DIR, ".iriun_state")
STATE_FILE = os.path.join(STATE_DIR, "applied.json")
CUSTOM_FLAGS_FILE = os.path.join(SCRIPT_DIR, "roblox_flags.json")
LOG_FILE = os.path.join(STATE_DIR, "injector.log")

# Roblox install locations to check
ROBLOX_SEARCH_PATHS = [
    os.path.join(LOCAL_APPDATA, "Roblox", "Versions"),
    os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Roblox", "Versions"),
    os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"), "Roblox", "Versions"),
]


def _get_bootstrapper_version_paths():
    """Find Roblox version dirs inside bootstrapper installs."""
    paths = []
    for bs in find_bootstrappers():
        versions_dir = os.path.join(bs["install"], "Versions")
        if os.path.isdir(versions_dir) and versions_dir not in paths:
            paths.append(versions_dir)
    return paths


def find_running_roblox_dir():
    """Get the directory of the currently running Roblox process."""
    try:
        r = subprocess.run(
            ["wmic", "process", "where", "name='RobloxPlayerBeta.exe'", "get", "ExecutablePath", "/FORMAT:LIST"],
            capture_output=True, text=True, timeout=5, creationflags=NO_WINDOW
        )
        for line in r.stdout.splitlines():
            if "ExecutablePath" in line and "=" in line:
                exe_path = line.split("=", 1)[1].strip()
                if exe_path and os.path.exists(exe_path):
                    return os.path.dirname(exe_path)
    except Exception:
        pass
    return None


def log(message):
    """Log a message to the log file and console."""
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    log_msg = f"[{timestamp}] {message}"
    if not getattr(sys, 'frozen', False):
        print(log_msg)

    os.makedirs(STATE_DIR, exist_ok=True)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(log_msg + "\n")
    except Exception:
        pass


def _get_latest_roblox_version():
    """Get the latest Roblox version directory name from the Roblox API."""
    try:
        import urllib.request
        url = "https://clientsettingscdn.roblox.com/v2/client-version/WindowsPlayer/channel/LIVE"
        req = urllib.request.Request(url, headers={"User-Agent": "Roblox"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            import json
            data = json.loads(resp.read().decode())
            return data.get("clientVersionUpload", "")
    except Exception:
        return ""


def find_roblox_install():
    """Find the current Roblox version directory.

    Priority: running process > API match > bootstrapper dirs > standard dirs.
    """
    # Highest priority: if Roblox is running, use THAT directory
    running_dir = find_running_roblox_dir()
    if running_dir:
        return running_dir

    # Build full search list: standard + bootstrapper version dirs
    all_search = list(ROBLOX_SEARCH_PATHS) + _get_bootstrapper_version_paths()

    # Try API first
    latest = _get_latest_roblox_version()
    if latest:
        for versions_dir in all_search:
            if not os.path.exists(versions_dir):
                continue
            target = os.path.join(versions_dir, latest)
            if os.path.isdir(target) and os.path.exists(os.path.join(target, "RobloxPlayerBeta.exe")):
                return target

    # Fallback: scan all
    for versions_dir in all_search:
        if not os.path.exists(versions_dir):
            continue
        try:
            for entry in os.listdir(versions_dir):
                full_path = os.path.join(versions_dir, entry)
                if os.path.isdir(full_path) and entry.startswith("version-"):
                    if os.path.exists(os.path.join(full_path, "RobloxPlayerBeta.exe")):
                        return full_path
        except (PermissionError, OSError):
            continue
    return None


def load_saved_flags():
    """Load the saved FFlags from the custom flags file."""
    if os.path.exists(CUSTOM_FLAGS_FILE):
        try:
            with open(CUSTOM_FLAGS_FILE, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
    return {}


# ============================================================================
# UNIVERSAL BOOTSTRAPPER DETECTION
# ============================================================================
# Each bootstrapper stores its ClientAppSettings.json in a different subfolder.
# The key is the registry display name (case-insensitive match), the value is
# the relative path from the install directory to the flags file's PARENT folder.
BOOTSTRAPPER_FLAG_PATHS = {
    "bloxstrap":  os.path.join("Modifications", "ClientSettings"),
    "fishstrap":  os.path.join("Modifications", "ClientSettings"),
    "froststrap": "ClientSettings",
    "voidstrap":  os.path.join("Mods", "ClientSettings"),
}

# Known bootstrapper names for registry scanning
BOOTSTRAPPER_NAMES = list(BOOTSTRAPPER_FLAG_PATHS.keys())


def _reg_query(hive, key_path, value_name=None):
    """Query a registry value. Returns the value string or None."""
    cmd = ["reg", "query", key_path]
    if value_name:
        cmd += ["/v", value_name]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=5, creationflags=NO_WINDOW)
        return result.stdout if result.returncode == 0 else None
    except Exception:
        return None


def find_bootstrappers():
    """Detect all installed Roblox bootstrappers.

    Returns a list of dicts: [{"name": "Froststrap", "install": "D:\\Froststrap",
    "flags_path": "D:\\Froststrap\\ClientSettings\\ClientAppSettings.json"}, ...]
    """
    found = []
    uninstall_hives = [
        r"HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
        r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
        r"HKLM\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall",
    ]
    for hive in uninstall_hives:
        for name in BOOTSTRAPPER_NAMES:
            key = f"{hive}\\{name.capitalize()}"
            output = _reg_query(hive, key, "InstallLocation")
            if not output:
                continue
            for line in output.splitlines():
                if "InstallLocation" in line and "REG_SZ" in line:
                    install_dir = line.split("REG_SZ")[-1].strip()
                    if install_dir and os.path.isdir(install_dir):
                        rel = BOOTSTRAPPER_FLAG_PATHS.get(name, "ClientSettings")
                        flags_file = os.path.join(install_dir, rel, "ClientAppSettings.json")
                        entry = {"name": name.capitalize(), "install": install_dir, "flags_path": flags_file}
                        if entry not in found:
                            found.append(entry)
    return found


def get_active_bootstrapper():
    """Get the bootstrapper registered as the roblox-player: URI handler."""
    output = _reg_query("HKCU", r"HKCU\SOFTWARE\Classes\roblox-player\shell\open\command")
    if not output:
        output = _reg_query("HKLM", r"HKLM\SOFTWARE\Classes\roblox-player\shell\open\command")
    if not output:
        return None
    for line in output.splitlines():
        if "(Default)" in line:
            # Extract the exe path from something like: "D:\Froststrap\Froststrap.exe" -player "%1"
            parts = line.split("REG_SZ")
            if len(parts) < 2:
                continue
            cmd = parts[-1].strip().strip('"')
            exe = cmd.split('"')[0].strip() if '"' in cmd else cmd.split()[0]
            exe_dir = os.path.dirname(exe)
            exe_name = os.path.basename(exe).lower().replace(".exe", "")
            for name in BOOTSTRAPPER_NAMES:
                if name in exe_name:
                    rel = BOOTSTRAPPER_FLAG_PATHS.get(name, "ClientSettings")
                    return {
                        "name": name.capitalize(),
                        "install": exe_dir,
                        "flags_path": os.path.join(exe_dir, rel, "ClientAppSettings.json"),
                    }
    return None


def sync_flags_to_bootstrapper(flags, bootstrapper):
    """Write IRIUN flags to a bootstrapper's config location."""
    path = bootstrapper["flags_path"]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        with open(path, "w") as f:
            json.dump(flags, f, indent=2)
        log(f"Synced {len(flags)} flags to {bootstrapper['name']} ({path})")
        return True
    except IOError as e:
        log(f"Failed to sync to {bootstrapper['name']}: {e}")
        return False


def sync_flags_to_all_bootstrappers(flags):
    """Write IRIUN flags to every detected bootstrapper's config."""
    bootstrappers = find_bootstrappers()
    if not bootstrappers:
        return 0
    synced = 0
    for bs in bootstrappers:
        if sync_flags_to_bootstrapper(flags, bs):
            synced += 1
    return synced


def bootstrapper_flags_current(bootstrapper):
    """Check if a bootstrapper's config matches our saved flags."""
    flags = load_saved_flags()
    if not flags:
        return True
    path = bootstrapper["flags_path"]
    if not os.path.exists(path):
        return False
    try:
        with open(path, "r") as f:
            existing = json.load(f)
        return existing == flags
    except (json.JSONDecodeError, IOError):
        return False


def all_bootstrapper_flags_current():
    """Check if all detected bootstrapper configs match saved flags."""
    bootstrappers = find_bootstrappers()
    if not bootstrappers:
        return True
    return all(bootstrapper_flags_current(bs) for bs in bootstrappers)


def find_all_roblox_dirs():
    """Find ALL Roblox version directories (standard + bootstrapper-managed)."""
    dirs = []
    all_search = list(ROBLOX_SEARCH_PATHS) + _get_bootstrapper_version_paths()
    for versions_dir in all_search:
        if not os.path.exists(versions_dir):
            continue
        try:
            for entry in os.listdir(versions_dir):
                full_path = os.path.join(versions_dir, entry)
                if os.path.isdir(full_path) and entry.startswith("version-"):
                    if os.path.exists(os.path.join(full_path, "RobloxPlayerBeta.exe")):
                        if full_path not in dirs:
                            dirs.append(full_path)
        except (PermissionError, OSError):
            continue
    return dirs


def inject_flags(roblox_dir):
    """Inject FFlags into the Roblox installation and all detected bootstrappers.

    Writes to ALL Roblox version directories (standard + bootstrapper-managed)
    so flags are present no matter which Roblox instance gets launched.
    """
    flags = load_saved_flags()
    if not flags:
        log("No saved flags found - skipping injection")
        return False

    injected = 0
    # Write to ALL Roblox version directories
    for d in find_all_roblox_dirs():
        settings_path = os.path.join(d, "ClientSettings", "ClientAppSettings.json")
        os.makedirs(os.path.dirname(settings_path), exist_ok=True)
        try:
            with open(settings_path, "w") as f:
                json.dump(flags, f, indent=2)
            injected += 1
        except IOError:
            pass

    if injected:
        log(f"Injected {len(flags)} flags into {injected} Roblox dir(s)")
    else:
        log("No Roblox installations found to inject into")
        return False

    # Sync to all detected bootstrappers' staging configs
    count = sync_flags_to_all_bootstrappers(flags)
    if count:
        log(f"Synced flags to {count} bootstrapper config(s)")
    return True


def flags_file_is_current(roblox_dir):
    """Check if the ClientAppSettings.json file exists and matches saved flags."""
    flags = load_saved_flags()
    if not flags:
        return True  # Nothing to inject

    settings_path = os.path.join(roblox_dir, "ClientSettings", "ClientAppSettings.json")
    if not os.path.exists(settings_path):
        return False

    try:
        with open(settings_path, "r") as f:
            existing = json.load(f)
        return existing == flags
    except (json.JSONDecodeError, IOError):
        return False


def set_roblox_priority(priority="high"):
    """Set Roblox process priority."""
    priority_map = {"low": "64", "normal": "32", "high": "128"}
    wmic_priority = priority_map.get(priority, "128")

    try:
        result = subprocess.run(
            ["wmic", "process", "where", "name='RobloxPlayerBeta.exe'", "CALL", "setpriority", wmic_priority],
            capture_output=True, text=True, timeout=10, creationflags=NO_WINDOW
        )
        if "ReturnValue = 0" in result.stdout:
            log(f"Set Roblox priority to {priority}")
            return True
    except Exception:
        pass
    return False


def force_dedicated_gpu():
    """Force Roblox to use the dedicated GPU."""
    roblox_dir = find_roblox_install()
    if not roblox_dir:
        return False

    exe_path = os.path.join(roblox_dir, "RobloxPlayerBeta.exe")
    try:
        subprocess.run(
            ["reg", "add", r"HKCU\SOFTWARE\Microsoft\DirectX\UserGpuPreferences",
             "/v", exe_path, "/t", "REG_SZ", "/d", "GpuPreference=2;", "/f"],
            capture_output=True, timeout=10, creationflags=NO_WINDOW
        )
        log("Set Roblox to use dedicated GPU")
        return True
    except Exception:
        return False


def disable_fullscreen_optimizations():
    """Disable Windows fullscreen optimizations for Roblox."""
    roblox_dir = find_roblox_install()
    if not roblox_dir:
        return False

    exe_path = os.path.join(roblox_dir, "RobloxPlayerBeta.exe")
    try:
        subprocess.run(
            ["reg", "add", r"HKCU\SOFTWARE\Microsoft\Windows NT\CurrentVersion\AppCompatFlags\Layers",
             "/v", exe_path, "/t", "REG_SZ", "/d", "~ DISABLEDXMAXIMIZEDWINDOWEDMODE", "/f"],
            capture_output=True, timeout=10, creationflags=NO_WINDOW
        )
        log("Disabled fullscreen optimizations for Roblox")
        return True
    except Exception:
        return False


def kill_crash_handler():
    """Kill RobloxCrashHandler.exe to free CPU/memory."""
    try:
        subprocess.run(
            ["taskkill", "/F", "/IM", "RobloxCrashHandler.exe"],
            capture_output=True, timeout=5, creationflags=NO_WINDOW
        )
    except Exception:
        pass


def trim_roblox_memory():
    """Trim Roblox process working set to prevent memory leaks."""
    try:
        import ctypes
        psapi = ctypes.windll.psapi
        kernel32 = ctypes.windll.kernel32

        r = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq RobloxPlayerBeta.exe", "/FO", "CSV", "/NH"],
            capture_output=True, text=True, timeout=5, creationflags=NO_WINDOW)
        if r.returncode != 0 or "RobloxPlayerBeta.exe" not in r.stdout:
            return

        for line in r.stdout.strip().split('\n'):
            if 'RobloxPlayerBeta.exe' not in line:
                continue
            try:
                parts = line.split(',')
                pid = int(parts[1].strip('" '))
                handle = kernel32.OpenProcess(0x0400 | 0x0010, False, pid)
                if handle:
                    psapi.EmptyWorkingSet(handle)
                    kernel32.CloseHandle(handle)
            except Exception:
                pass
    except Exception:
        pass


def is_roblox_running():
    """Check if Roblox is currently running."""
    try:
        result = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq RobloxPlayerBeta.exe"],
            capture_output=True, text=True, timeout=5, creationflags=NO_WINDOW
        )
        return "RobloxPlayerBeta.exe" in result.stdout
    except Exception:
        return False


def create_icon_image(color, size=64):
    """Create a simple colored circle icon."""
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    margin = 4
    draw.ellipse([margin, margin, size - margin, size - margin], fill=color)
    return img


def get_tray_icon(status):
    """Get the appropriate icon for the current status."""
    colors = {
        "waiting": (128, 128, 128, 255),   # Gray - waiting for Roblox
        "injected": (0, 200, 0, 255),      # Green - flags injected
        "running": (0, 120, 255, 255),     # Blue - Roblox running, applying
        "error": (255, 60, 60, 255),       # Red - error
    }
    return create_icon_image(colors.get(status, colors["waiting"]))


def show_toast_notification(title, message):
    """Show a Windows toast notification using PowerShell."""
    ps_script = f'''
    [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
    [Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null

    $template = @"
    <toast>
        <visual>
            <binding template="ToastGeneric">
                <text>{title}</text>
                <text>{message}</text>
            </binding>
        </visual>
        <audio silent="true"/>
    </toast>
"@

    $xml = New-Object Windows.Data.Xml.Dom.XmlDocument
    $xml.LoadXml($template)
    $toast = [Windows.UI.Notifications.ToastNotification]::new($xml)
    [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier("IRIUN - Roblox Injector").Show($toast)
    '''
    try:
        subprocess.run(
            ["powershell", "-WindowStyle", "Hidden", "-Command", ps_script],
            capture_output=True, timeout=5, creationflags=NO_WINDOW
        )
    except Exception:
        pass


def update_tray_icon(icon, status):
    """Update the tray icon image and tooltip."""
    if icon:
        tooltip = {
            "waiting": "IRIUN - Roblox Injector (Waiting)",
            "injected": "IRIUN - Roblox Injector (Flags Ready)",
            "running": "IRIUN - Roblox Injector (Applying...)",
            "error": "IRIUN - Roblox Injector (Error)"
        }
        icon.icon = get_tray_icon(status)
        icon.title = tooltip.get(status, "IRIUN - Roblox Injector")


def _get_tray_tooltip():
    """Build tooltip string showing detected bootstrapper info."""
    base = "IRIUN - Roblox Injector"
    bs = get_active_bootstrapper()
    if bs:
        return f"{base}\nBootstrapper: {bs['name']}\nSyncing flags to {bs['name']}"
    bootstrappers = find_bootstrappers()
    if bootstrappers:
        names = ", ".join(b["name"] for b in bootstrappers)
        return f"{base}\nDetected: {names}"
    return f"{base}\nStock Roblox (no bootstrapper)"


def watch_loop(icon=None):
    """Main watcher loop: bulletproof flag injection for any bootstrapper.

    Strategy:
    1. Pre-inject to ALL bootstrapper configs + Roblox version dir on startup
    2. When Roblox starts, IMMEDIATELY re-inject to Roblox version dir
       (overwrites whatever the bootstrapper copied — guarantees our flags win)
    3. While Roblox runs, verify flags every 5 seconds and re-inject if changed
    4. Re-sync bootstrapper configs every 30 seconds (catches external edits)
    """
    log("Watching for Roblox...")
    update_tray_icon(icon, "waiting")

    was_running = False
    flag_check_interval = 5    # Verify Roblox flags every 5 seconds while running
    bs_sync_interval = 30      # Re-sync bootstrapper configs every 30 seconds
    runtime_interval = 60      # Re-apply runtime opts every 60 seconds
    last_flag_check = 0
    last_bs_sync = 0
    last_runtime = 0

    # Detect all installed bootstrappers
    bootstrappers = find_bootstrappers()
    active_bs = get_active_bootstrapper()
    if bootstrappers:
        names = ", ".join(b["name"] for b in bootstrappers)
        log(f"Detected bootstrapper(s): {names}")
    if active_bs:
        log(f"Active URI handler: {active_bs['name']}")
        log(f"IRIUN flags will be injected via {active_bs['name']}'s config")
    if not bootstrappers and not active_bs:
        log("No bootstrapper detected - using stock Roblox paths")

    # Update tray tooltip with bootstrapper info
    if icon:
        try:
            icon.title = _get_tray_tooltip()
        except Exception:
            pass

    # === PHASE 1: Pre-inject everywhere before Roblox ever starts ===
    roblox_dir = find_roblox_install()
    flags = load_saved_flags()
    if roblox_dir and flags:
        # Write to Roblox version directory directly
        inject_flags(roblox_dir)
        # Write to all bootstrapper configs
        sync_flags_to_all_bootstrappers(flags)
        log("Pre-launch flags injected to all locations")
        update_tray_icon(icon, "injected")
    elif not roblox_dir:
        log("Roblox not installed yet - will inject when found")

    while True:
        now = time.time()
        running = is_roblox_running()

        # === Always: keep Roblox version dir flags current ===
        current_dir = find_roblox_install()
        if current_dir and not flags_file_is_current(current_dir):
            log("Roblox flags missing or changed - injecting")
            inject_flags(current_dir)
            if not running:
                update_tray_icon(icon, "injected")

        # === When Roblox JUST started: force re-inject immediately ===
        if running and not was_running:
            log("Roblox launched! Force-injecting IRIUN flags...")
            update_tray_icon(icon, "running")

            # Force-inject flags into the actual Roblox dir
            # This overwrites whatever the bootstrapper copied
            if current_dir:
                inject_flags(current_dir)
                log("IRIUN flags written to Roblox directory")

            # Re-sync bootstrapper configs too
            flags = load_saved_flags()
            if flags:
                sync_flags_to_all_bootstrappers(flags)

            # Apply runtime optimizations
            set_roblox_priority("high")
            force_dedicated_gpu()
            disable_fullscreen_optimizations()
            kill_crash_handler()
            trim_roblox_memory()

            log("All optimizations applied!")
            update_tray_icon(icon, "injected")
            last_flag_check = now
            last_runtime = now
            last_bs_sync = now

        # === While Roblox is running: continuous flag verification ===
        elif running and was_running:
            # Verify flags every 5 seconds (catches bootstrapper re-writes)
            if now - last_flag_check >= flag_check_interval:
                if current_dir and not flags_file_is_current(current_dir):
                    log("Flags were overwritten by bootstrapper - re-injecting!")
                    inject_flags(current_dir)
                last_flag_check = now

            # Re-apply runtime opts periodically
            if now - last_runtime >= runtime_interval:
                log("Periodic re-optimization...")
                set_roblox_priority("high")
                kill_crash_handler()
                trim_roblox_memory()
                last_runtime = now

        # === When Roblox closes ===
        elif not running and was_running:
            log("Roblox closed")
            update_tray_icon(icon, "injected")

        # === Periodic bootstrapper config sync (always, even when Roblox not running) ===
        if now - last_bs_sync >= bs_sync_interval:
            flags = load_saved_flags()
            if flags and not all_bootstrapper_flags_current():
                count = sync_flags_to_all_bootstrappers(flags)
                if count:
                    log(f"Bootstrapper config(s) re-synced to {count}")
            last_bs_sync = now

        was_running = running
        time.sleep(2)


def create_tray_icon():
    """Create and configure the system tray icon. Returns None if pystray/PIL fails."""
    if not _HAS_TRAY:
        log("pystray/PIL not available — running in headless mode")
        return None
    try:
        icon_image = get_tray_icon("waiting")

        def on_exit(icon, item):
            log("Auto-Injector stopped by user")
            icon.stop()

        def on_show_log(icon, item):
            try:
                os.startfile(LOG_FILE)
            except Exception:
                pass

        def on_show_status(icon, item):
            flags = load_saved_flags()
            bs = get_active_bootstrapper()
            bs_info = f"\nBootstrapper: {bs['name']}" if bs else ""
            if is_roblox_running():
                show_toast_notification("IRIUN Injector", f"Running{bs_info}\n{len(flags)} flags")
            else:
                show_toast_notification("IRIUN Injector", f"Waiting{bs_info}\n{len(flags)} flags")

        menu = pystray.Menu(
            pystray.MenuItem("Show Status", on_show_status, default=True),
            pystray.MenuItem("Open Log", on_show_log),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Exit", on_exit)
        )

        icon = pystray.Icon("iriun_injector", icon_image, "IRIUN - Roblox Injector", menu)
        return icon
    except Exception as e:
        log(f"Tray icon creation failed: {e} — running in headless mode")
        return None


def main(skip_singleton=False):
    """Main entry point."""
    # Singleton check — prevent multiple injector instances
    if not skip_singleton:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from modules.singleton import check_injector_singleton
        ok, singleton_mutex = check_injector_singleton()
        if not ok:
            sys.exit(0)

    try:
        is_admin = ctypes.windll.shell32.IsUserAnAdmin()
    except Exception:
        is_admin = False

    if not is_admin:
        log("Warning: Not running as admin - some features may not work")

    log("IRIUN - Roblox Injector started")
    log(f"Flags file: {CUSTOM_FLAGS_FILE}")

    flags = load_saved_flags()
    if flags:
        log(f"Loaded {len(flags)} saved flags")
    else:
        log("No saved flags found - run Roblox Optimizer first to save flags")

    bootstrappers = find_bootstrappers()
    if bootstrappers:
        for bs in bootstrappers:
            log(f"Bootstrapper detected: {bs['name']} at {bs['install']}")
    active_bs = get_active_bootstrapper()
    if active_bs:
        log(f"Active URI handler: {active_bs['name']}")
    else:
        log("No bootstrapper detected - using stock Roblox")

    force_dedicated_gpu()
    disable_fullscreen_optimizations()

    # Create tray icon (may return None if pystray/PIL unavailable)
    icon = create_tray_icon()

    # Start the injector watcher in a background thread
    watcher_thread = threading.Thread(target=watch_loop, args=(icon,), daemon=True)
    watcher_thread.start()

    if icon:
        # Run with tray icon (blocks until exit)
        try:
            icon.run()
        except KeyboardInterrupt:
            log("Auto-Injector stopped by user")
        except Exception as e:
            log(f"Tray icon error: {e} — continuing headless")
            # Fallback: keep running without tray icon
            try:
                while True:
                    time.sleep(60)
            except KeyboardInterrupt:
                log("Auto-Injector stopped by user")
    else:
        # Headless mode — no tray icon, just run the watcher
        log("Running in headless mode (no tray icon)")
        try:
            while True:
                time.sleep(60)
        except KeyboardInterrupt:
            log("Auto-Injector stopped by user")


if __name__ == "__main__":
    main()
