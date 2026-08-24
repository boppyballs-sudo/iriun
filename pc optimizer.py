"""Iriun - Windows Optimization Tool.

All optimizations are organized by category with protected features preserved.
"""

import psutil
import shutil
import tempfile
import os
import subprocess
import time
import platform
import sys
import ctypes

# Hide all subprocess windows
_CREATE_NO_WINDOW = 0x08000000

from modules import (
    process_monitor,
    registry_cleaner,
    startup_manager,
    system_health,
    memory_optimizer,
    aggressive_optimizer,
    game_optimizer,
    windows_tweaks,
    roblox_optimizer,
    discord_optimizer,
    gpu_optimizer,
    ip_rotator,
    mac_changer,
    public_ip_changer,
)
from modules.state_tracker import (
    mark_applied, is_applied, get_category_state, check_windows_optimizations,
)
from modules import journal
from modules.ui import (
    Colors,
    enable_ansi as enable_ansi_colors,
    clear as clear_screen,
    animate_text,
    print_header,
    print_success,
    print_error,
    print_warning,
    print_info,
    print_status,
    print_separator,
    ProgressBar,
)


# ============================================================================
# ADMIN CHECK
# ============================================================================
def is_admin() -> bool:
    """Check if running with admin privileges."""
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        # If we can't check, assume not admin
        return False


def request_admin():
    """Request admin privileges and restart the script."""
    print(f"\n  {Colors.BRIGHT_YELLOW}{Colors.BOLD}Iriun requires Administrator privileges.{Colors.RESET}")
    print(f"  {Colors.BRIGHT_WHITE}Please click 'Yes' on the UAC prompt.{Colors.RESET}\n")
    time.sleep(2)
    
    try:
        # Get the full path to the script
        if getattr(sys, 'frozen', False):
            script_path = sys.executable
        else:
            script_path = os.path.abspath(__file__)
        python_path = sys.executable
        
        # Re-run the script with admin privileges
        ctypes.windll.shell32.ShellExecuteW(
            None, "runas", python_path, f'"{script_path}"', None, 1
        )
        sys.exit(0)
    except Exception as e:
        print(f"  {Colors.BRIGHT_RED}Failed to get admin privileges: {e}{Colors.RESET}")
        print(f"  {Colors.BRIGHT_RED}Please right-click the script and select 'Run as Administrator'.{Colors.RESET}")
        input(f"\n  {Colors.DIM}Press Enter to exit...{Colors.RESET}")
        sys.exit(1)


# ============================================================================
# ASCII ART & BANNERS
# ============================================================================
BANNER = f"""{Colors.BRIGHT_CYAN}{Colors.BOLD}
╔══════════════════════════════════════════════════════════════════════════════╗
║                                                                              ║
║          ██╗██████╗ ██╗██╗   ██╗███╗   ██╗                                  ║
║          ██║██╔══██╗██║██║   ██║████╗  ██║                                  ║
║          ██║██████╔╝██║██║   ██║██╔██╗ ██║                                  ║
║          ██║██╔══██╗██║██║   ██║██║╚██╗██║                                  ║
║          ██║██║  ██║██║╚██████╔╝██║ ╚████║                                  ║
║          ╚═╝╚═╝  ╚═╝╚═╝ ╚═════╝ ╚═╝  ╚═══╝                                  ║
║                                                                              ║
║                    {Colors.BRIGHT_WHITE}IRIUN - PC OPTIMIZER{Colors.BRIGHT_CYAN}                                ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝
{Colors.RESET}"""

MENU_BANNER = f"""{Colors.BRIGHT_CYAN}{Colors.BOLD}
╔══════════════════════════════════════════════════════════════════════════════╗
║                          {Colors.BRIGHT_WHITE}IRIUN - MAIN MENU{Colors.BRIGHT_CYAN}                                ║
╚══════════════════════════════════════════════════════════════════════════════╝
{Colors.RESET}"""

SEPARATOR = f"{Colors.DIM}{'─' * 78}{Colors.RESET}"


# ============================================================================
# PROCESSES TO CLOSE
# ============================================================================
processes_to_close = [
    "SignalRgb.exe", "wallpaper32.exe", "TaskbarX.exe", "TranslucentTB.exe", "iCloudServices.exe",
    "iCloudDrive.exe", "BlueStacks.exe", "BlueStacksServices.exe", "MicrosoftEdgeUpdate.exe",
    "EADesktop.exe", "EACefSubProcess.exe", "RiotClientServices.exe", "msedge.exe",
    "EpicWebHelper.exe", "unsecapp.exe", "nvsphelper64.exe", "NVIDIA Share.exe", "browser_assistant.exe",
    "NVIDIA Web Helper.exe", "EpicGamesLauncher.exe", "Telegram.exe"
]

target_directories = [
    os.path.join(os.path.expanduser("~"), "Desktop"),
    os.path.join(os.path.expanduser("~"), "Documents"),
    os.path.join(os.path.expanduser("~"), "Downloads"),
]

# Power Plan GUIDs
BALANCED_GUID = "381b4222-f694-41f0-9685-ff5bb260df2e"
HIGH_PERFORMANCE_GUID = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"
ULTIMATE_PERFORMANCE_GUID = "e9a42b02-d5df-448d-aa00-03f14749eb61"

# Store original power plan for game optimizer
_original_power_plan = None


# ============================================================================
# PROGRESS PRINTER WITH ANIMATION
# ============================================================================
class ProgressPrinter:
    def __init__(self, total_tasks):
        self.total_tasks = total_tasks
        self.current_task = 0

    def print_progress(self, message):
        self.current_task += 1
        percent = int((self.current_task / self.total_tasks) * 100)
        bar_length = 40
        filled = int(bar_length * self.current_task / self.total_tasks)
        bar = "█" * filled + "░" * (bar_length - filled)
        
        color = Colors.BRIGHT_GREEN if percent == 100 else Colors.BRIGHT_CYAN
        print(f"\r  {color}[{bar}] {percent:3d}%{Colors.RESET} - {Colors.BRIGHT_WHITE}{message}{Colors.RESET}", end='', flush=True)
        
        if self.current_task == self.total_tasks:
            print()





# ============================================================================
# CORE FUNCTIONS
# ============================================================================
def delete_temp_folder():
    temp_folder = tempfile.gettempdir()
    for file_or_folder in os.listdir(temp_folder):
        file_or_folder_path = os.path.join(temp_folder, file_or_folder)
        try:
            if os.path.isfile(file_or_folder_path):
                os.unlink(file_or_folder_path)
            elif os.path.isdir(file_or_folder_path):
                shutil.rmtree(file_or_folder_path)
        except Exception:
            pass


def set_power_plan():
    system_info = platform.uname()
    if "Windows" in system_info.system:
        try:
            result = subprocess.run(["powercfg", "/query"], capture_output=True, check=True, text=True, creationflags=_CREATE_NO_WINDOW)
            power_plan_guid = result.stdout.split("(Ultimate Performance)")[0].split("Power Scheme GUID:")[-1].strip()
            set_actual_power_plan(power_plan_guid)
        except subprocess.CalledProcessError:
            pass


def cleanup_duplicate_power_plans():
    """Remove duplicate power plans, keeping only one of each type."""
    print_header("POWER PLAN CLEANUP")

    # Known power plan GUIDs and their names
    known_plans = {
        "381b4222-f694-41f0-9685-ff5bb260df2e": "Balanced",
        "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c": "High Performance",
        "e9a42b02-d5df-448d-aa00-03f14749eb61": "Ultimate Performance",
    }

    # Get list of all power plans
    try:
        result = subprocess.run(["powercfg", "/list"], capture_output=True, text=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        if result.returncode != 0:
            print_error("Could not list power plans")
            return

        lines = result.stdout.strip().split('\n')
        plans = []

        for line in lines:
            if "Power Scheme GUID:" in line:
                # Extract GUID and name
                # Format: "Power Scheme GUID: xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx  (Plan Name)"
                guid_part = line.split("Power Scheme GUID:")[1].strip()
                guid = guid_part.split("(")[0].strip()
                name = guid_part.split("(")[1].rstrip(")") if "(" in guid_part else "Unknown"
                plans.append({"guid": guid, "name": name})

        print_info(f"Found {len(plans)} power plans")

        # Group by name to find duplicates
        plan_groups = {}
        for plan in plans:
            name = plan["name"]
            if name not in plan_groups:
                plan_groups[name] = []
            plan_groups[name].append(plan)

        # Remove duplicates
        removed_count = 0
        for name, group in plan_groups.items():
            if len(group) > 1:
                print_warning(f"Found {len(group)} '{name}' plans - cleaning up...")

                # Keep the first one (or the known GUID if it matches)
                keep_guid = None
                for plan in group:
                    if plan["guid"] in known_plans:
                        keep_guid = plan["guid"]
                        break
                if not keep_guid:
                    keep_guid = group[0]["guid"]

                # Delete the rest
                for plan in group:
                    if plan["guid"] != keep_guid:
                        try:
                            subprocess.run(
                                ["powercfg", "/delete", plan["guid"]],
                                capture_output=True, timeout=10
, creationflags=_CREATE_NO_WINDOW)
                            print_success(f"Removed duplicate: {plan['guid']}")
                            removed_count += 1
                        except Exception as e:
                            print_error(f"Failed to remove {plan['guid']}: {e}")

        if removed_count > 0:
            print_success(f"Removed {removed_count} duplicate power plans")
            mark_applied("windows", "power_plan_cleanup", removed_count)
        else:
            print_success("No duplicate power plans found")
            mark_applied("windows", "power_plan_cleanup", 0)

    except Exception as e:
        print_error(f"Error during cleanup: {e}")


def delete_empty_folders(directory):
    for root, dirs, files in os.walk(directory, topdown=False):
        for folder in dirs:
            folder_path = os.path.join(root, folder)
            try:
                folder_contents = os.listdir(folder_path)
            except PermissionError:
                continue
            if not folder_contents:
                try:
                    os.rmdir(folder_path)
                except Exception:
                    pass


def close_unnecessary_tabs(process_names, duration=10):
    start_time = time.time()
    while time.time() - start_time < duration:
        for process in psutil.process_iter(['pid', 'name']):
            if process.info['name'] in process_names:
                try:
                    psutil.Process(process.info['pid']).terminate()
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass


def check_trimming():
    try:
        subprocess.run(["fsutil", "behavior", "query", "disabledeletenotify"], capture_output=True, check=True, creationflags=_CREATE_NO_WINDOW)
    except subprocess.CalledProcessError:
        pass


def check_ahci_mode():
    system_info = platform.uname()
    if "Windows" in system_info.system:
        try:
            result = subprocess.run(
                ["powershell", "Get-WmiObject -Class Win32_DiskDrive | Where-Object { $_.InterfaceType -eq 'IDE' }"],
                capture_output=True, check=True, text=True
, creationflags=_CREATE_NO_WINDOW)
            if "IDE" not in result.stdout:
                print_success("AHCI mode is enabled")
            else:
                print_warning("AHCI mode not enabled - consider enabling in BIOS")
        except subprocess.CalledProcessError:
            pass


def check_defragmentation():
    system_info = platform.uname()
    if "Windows" in system_info.system:
        try:
            result = subprocess.run(
                ["powershell", "Get-PhysicalDisk | Select-Object MediaType, DeviceId"],
                capture_output=True, text=True
, creationflags=_CREATE_NO_WINDOW)
            if "SSD" in result.stdout or "NVMe" in result.stdout:
                print_success("SSD detected - defragmentation not needed")
            else:
                print_warning("HDD detected - consider running defragmentation")
        except subprocess.CalledProcessError:
            pass


def set_actual_power_plan(power_plan_guid):
    try:
        subprocess.run(["powercfg", "/s", power_plan_guid], check=True, creationflags=_CREATE_NO_WINDOW)
    except subprocess.CalledProcessError:
        pass


def get_current_power_plan() -> str:
    """Get the current active power plan GUID."""
    try:
        result = subprocess.run(
            ["powercfg", "/getactivescheme"],
            capture_output=True, text=True, timeout=10
, creationflags=_CREATE_NO_WINDOW)
        if result.returncode == 0:
            # Extract GUID from output like "Power Scheme GUID: xxxx-xxxx (Plan Name)"
            output = result.stdout.strip()
            if "GUID:" in output:
                guid = output.split("GUID:")[1].split("(")[0].strip()
                return guid
    except Exception:
        pass
    return BALANCED_GUID


# ============================================================================
# POWER PLAN IMPORT
# ============================================================================
def import_power_plan():
    """Import Iriun custom power plans.
    
    Downloads and imports custom power plans from the GitHub repository.
    The power plan files are originally named "Quaked Ultimate Performance"
    but are displayed as "Iriun Ultimate Performance" in the UI.
    """
    print_header("POWER PLAN IMPORT")
    
    # Download power plans if not already present
    power_plan_dir = os.path.join(os.environ.get('TEMP', ''), 'IriunPowerPlans')
    os.makedirs(power_plan_dir, exist_ok=True)
    
    print_info("Downloading power plans...")
    
    # Download from GitHub (file names are "Quaked" - original source)
    try:
        url = "https://github.com/QuakedK/Oneclick/raw/refs/heads/main/Downloads/V8.0/PowerPlans.zip"
        zip_path = os.path.join(power_plan_dir, "PowerPlans.zip")
        
        if not os.path.exists(zip_path):
            subprocess.run(
                ["curl", "-s", "-L", url, "-o", zip_path],
                capture_output=True, timeout=30
, creationflags=_CREATE_NO_WINDOW)
        
        # Extract
        if os.path.exists(zip_path):
            subprocess.run(
                ["tar", "-xf", zip_path, "--strip-components=1"],
                cwd=power_plan_dir, capture_output=True, timeout=10
, creationflags=_CREATE_NO_WINDOW)
            print_success("Power plans downloaded")
        else:
            print_error("Failed to download power plans")
            return
    except Exception as e:
        print_error(f"Download error: {e}")
        return
    
    print(f"\n  {Colors.BRIGHT_WHITE}Choose a power plan:{Colors.RESET}")
    print(f"  {Colors.BRIGHT_GREEN}[1]{Colors.RESET} Iriun Ultimate Performance {Colors.BRIGHT_YELLOW}(Recommended){Colors.RESET}")
    print(f"  {Colors.BRIGHT_CYAN}[2]{Colors.RESET} Iriun Ultimate Performance Idle Off")
    print(f"  {Colors.BRIGHT_RED}[3]{Colors.RESET} Skip")
    
    choice = input(f"\n  {Colors.BRIGHT_CYAN}Select option: {Colors.RESET}").strip()
    
    if choice == "1":
        pow_file = os.path.join(power_plan_dir, "Quaked Ultimate Performance.pow")
        if os.path.exists(pow_file):
            subprocess.run(["powercfg", "-import", pow_file], capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
            print_success("Imported Iriun Ultimate Performance")
            
            # Activate it
            result = subprocess.run(["powercfg", "/list"], capture_output=True, text=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
            for line in result.stdout.split('\n'):
                if "Quaked Ultimate Performance" in line and "Idle Off" not in line:
                    guid = line.split("(")[0].split(":")[-1].strip() if ":" in line else ""
                    if guid:
                        subprocess.run(["powercfg", "/setactive", guid], capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
                        print_success("Activated Iriun Ultimate Performance")
        else:
            print_error("Power plan file not found")
    
    elif choice == "2":
        pow_file = os.path.join(power_plan_dir, "Quaked Ultimate Performance Idle Off.pow")
        if os.path.exists(pow_file):
            subprocess.run(["powercfg", "-import", pow_file], capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
            print_success("Imported Iriun Ultimate Performance Idle Off")
            
            # Activate it
            result = subprocess.run(["powercfg", "/list"], capture_output=True, text=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
            for line in result.stdout.split('\n'):
                if "Quaked Ultimate Performance Idle Off" in line:
                    guid = line.split("(")[0].split(":")[-1].strip() if ":" in line else ""
                    if guid:
                        subprocess.run(["powercfg", "/setactive", guid], capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
                        print_success("Activated Iriun Ultimate Performance Idle Off")
        else:
            print_error("Power plan file not found")
    
    else:
        print_info("Skipped power plan import")
    
    # Cleanup
    try:
        shutil.rmtree(power_plan_dir, ignore_errors=True)
    except Exception:
        pass


# ============================================================================
# FIXERS
# ============================================================================
def wifi_fixer():
    """Fix WiFi connectivity."""
    print_header("WIFI FIXER")
    print_info("Re-enabling WiFi services and drivers...")
    
    commands = [
        ["sc", "config", "LanmanWorkstation", "start=demand"],
        ["sc", "config", "WdiServiceHost", "start=demand"],
        ["sc", "config", "NcbService", "start=demand"],
        ["sc", "config", "ndu", "start=demand"],
        ["sc", "config", "Netman", "start=demand"],
        ["sc", "config", "netprofm", "start=demand"],
        ["sc", "config", "WwanSvc", "start=demand"],
        ["sc", "config", "Dhcp", "start=auto"],
        ["sc", "config", "DPS", "start=auto"],
        ["sc", "config", "lmhosts", "start=auto"],
        ["sc", "config", "NlaSvc", "start=auto"],
        ["sc", "config", "nsi", "start=auto"],
        ["sc", "config", "RmSvc", "start=auto"],
        ["sc", "config", "Wcmsvc", "start=auto"],
        ["sc", "config", "Winmgmt", "start=auto"],
        ["sc", "config", "WlanSvc", "start=auto"],
    ]
    
    for cmd in commands:
        try:
            subprocess.run(cmd, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass
    
    # Registry fixes
    reg_commands = [
        'reg add "HKLM\\Software\\Policies\\Microsoft\\Windows\\NetworkConnectivityStatusIndicator" /v "NoActiveProbe" /t REG_DWORD /d "0" /f',
        'reg add "HKLM\\System\\CurrentControlSet\\Services\\NlaSvc\\Parameters\\Internet" /v "EnableActiveProbing" /t REG_DWORD /d "1" /f',
        'reg add "HKLM\\System\\CurrentControlSet\\Services\\BFE" /v "Start" /t REG_DWORD /d "2" /f',
        'reg add "HKLM\\System\\CurrentControlSet\\Services\\Dnscache" /v "Start" /t REG_DWORD /d "2" /f',
        'reg add "HKLM\\System\\CurrentControlSet\\Services\\WinHttpAutoProxySvc" /v "Start" /t REG_DWORD /d "3" /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\vwifibus" /v "Start" /t REG_DWORD /d "3" /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\vwififlt" /v "Start" /t REG_DWORD /d "3" /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\vwifimp" /v "Start" /t REG_DWORD /d "3" /f',
    ]
    
    for cmd in reg_commands:
        try:
            subprocess.run(cmd, shell=True, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass
    
    # Network cleanup
    print_info("Flushing DNS and resetting network...")
    net_commands = ["ipconfig /release", "ipconfig /renew", "arp -d *", "nbtstat -R", "nbtstat -RR", "ipconfig /flushdns", "ipconfig /registerdns"]
    for cmd in net_commands:
        try:
            subprocess.run(cmd, shell=True, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass
    
    print_success("WiFi fix applied! A restart is recommended.")
    mark_applied("windows", "wifi_fixer", True)


def bluetooth_fixer():
    """Fix Bluetooth connectivity."""
    print_header("BLUETOOTH FIXER")
    print_info("Re-enabling Bluetooth services...")
    
    commands = [
        ["sc", "config", "BluetoothUserService", "start=demand"],
        ["sc", "config", "BTAGService", "start=demand"],
        ["sc", "config", "BthAvctpSvc", "start=demand"],
        ["sc", "config", "bthserv", "start=demand"],
    ]
    
    for cmd in commands:
        try:
            subprocess.run(cmd, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass
    
    print_success("Bluetooth services re-enabled! A restart is required.")
    mark_applied("windows", "bluetooth_fixer", True)


def ipv6_fixer():
    """Re-enable IPv6."""
    print_header("IPV6 FIXER")
    print_info("Re-enabling IPv6...")
    
    commands = [
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\Tcpip6\\Parameters" /v "DisabledComponents" /t REG_DWORD /d 0 /f',
        'powershell -Command "Enable-NetAdapterBinding -Name \'*\' -ComponentID ms_tcpip6"',
    ]
    
    for cmd in commands:
        try:
            subprocess.run(cmd, shell=True, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass
    
    print_success("IPv6 re-enabled!")
    mark_applied("windows", "ipv6_fixer", True)


def windows_security_fixer():
    """Fix Windows Security (Defender) issues."""
    print_header("WINDOWS SECURITY FIXER")
    print_info("Resetting Windows Security policies...")
    
    commands = [
        'reg delete "HKLM\\Software\\Microsoft\\Windows\\CurrentVersion\\Policies" /f',
        'reg delete "HKLM\\Software\\Policies" /f',
        'reg delete "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Policies" /f',
        'reg delete "HKCU\\Software\\Policies" /f',
        'reg delete "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows Defender" /v DisableAntiSpyware /f',
    ]
    
    for cmd in commands:
        try:
            subprocess.run(cmd, shell=True, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass
    
    print_success("Windows Security policies reset!")
    mark_applied("windows", "security_fixer", True)


def task_scheduler_fixer():
    """Fix Windows Task Scheduler service."""
    print_header("TASK SCHEDULER FIXER")
    print_info("Fixing Task Scheduler (NVIDIA installer error 0xE4000040)...")
    
    try:
        result = subprocess.run(["sc", "qc", "Schedule"], capture_output=True, text=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        
        if result.returncode == 0:
            if "DISABLED" in result.stdout:
                print_warning("Task Scheduler is DISABLED - re-enabling...")
                subprocess.run(["sc", "config", "Schedule", "start=", "auto"], capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
                print_success("Set to Automatic startup")
            else:
                print_success("Task Scheduler startup type is OK")
            
            result = subprocess.run(["sc", "query", "Schedule"], capture_output=True, text=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
            
            if "STOPPED" in result.stdout:
                print_warning("Task Scheduler is STOPPED - starting...")
                subprocess.run(["net", "start", "Schedule"], capture_output=True, timeout=30, creationflags=_CREATE_NO_WINDOW)
            
            result = subprocess.run(["sc", "query", "Schedule"], capture_output=True, text=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
            
            if "RUNNING" in result.stdout:
                print_success("Task Scheduler is now RUNNING")
                mark_applied("windows", "task_scheduler_fixer", True)
            else:
                print_error("Could not start Task Scheduler")
        else:
            print_error("Could not query Task Scheduler")
    except Exception as e:
        print_error(f"Error: {e}")


def explorer_restart():
    """Restart Windows Explorer."""
    print_header("EXPLORER RESTART")
    print_info("Restarting Windows Explorer...")
    
    try:
        subprocess.run(["taskkill", "/F", "/IM", "explorer.exe"], capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        time.sleep(1)
        subprocess.Popen("explorer.exe", creationflags=_CREATE_NO_WINDOW)
        print_success("Explorer restarted!")
        mark_applied("windows", "explorer_restart", True)
    except Exception as e:
        print_error(f"Error: {e}")


def uac_enabler():
    """Re-enable User Account Control (UAC).
    
    What this does:
    - Sets EnableLUA registry key to 1 (enabled)
    - UAC protects your PC from unauthorized changes
    - A restart is required for this to take effect
    
    When to use:
    - After disabling UAC for optimization
    - If you want to restore Windows security defaults
    - If programs are making changes without asking permission
    """
    print_header("UAC ENABLER")
    print_info("Re-enabling User Account Control (UAC)...")
    print_info("UAC protects your PC from unauthorized changes.")
    
    try:
        subprocess.run(
            ['reg', 'add', r'HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System',
             '/v', 'EnableLUA', '/t', 'REG_DWORD', '/d', '1', '/f'],
            capture_output=True, timeout=10
, creationflags=_CREATE_NO_WINDOW)
        print_success("UAC re-enabled!")
        mark_applied("windows", "uac_enabler", True)
        print_warning("A restart is required for this to take effect.")
    except Exception as e:
        print_error(f"Error: {e}")


def uac_disabler():
    """Disable User Account Control (UAC).
    
    What this does:
    - Sets EnableLUA registry key to 0 (disabled)
    - Removes the "Do you want to allow this app to make changes" prompts
    - Programs can make changes without asking permission
    
    When to use:
    - If you're tired of UAC prompts
    - For optimization purposes (reduces system overhead)
    - WARNING: This reduces security - only disable if you know what you're doing
    """
    print_header("UAC DISABLER")
    print_warning("Disabling UAC reduces security!")
    print_info("Programs can make changes without asking permission.")
    
    confirm = input(f"\n  {Colors.BRIGHT_YELLOW}Continue? (y/n): {Colors.RESET}").strip().lower()
    if confirm != 'y':
        print_info("Cancelled.")
        return
    
    try:
        subprocess.run(
            ['reg', 'add', r'HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System',
             '/v', 'EnableLUA', '/t', 'REG_DWORD', '/d', '0', '/f'],
            capture_output=True, timeout=10
, creationflags=_CREATE_NO_WINDOW)
        print_success("UAC disabled!")
        mark_applied("windows", "uac_disabler", True)
        print_warning("A restart is required for this to take effect.")
    except Exception as e:
        print_error(f"Error: {e}")


def windows_installer_enabler():
    """Re-enable Windows Installer service.
    
    What this does:
    - Sets msiserver service to Automatic startup
    - Allows you to install/uninstall programs using .msi files
    - Required for many application installers
    
    When to use:
    - If you can't install programs
    - If .msi installers are failing
    - After disabling Windows Installer for optimization
    """
    print_header("WINDOWS INSTALLER ENABLER")
    print_info("Re-enabling Windows Installer service...")
    print_info("Required for installing/uninstalling programs via .msi files.")
    
    try:
        subprocess.run(["sc", "config", "msiserver", "start=auto"], capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        print_success("Windows Installer re-enabled!")
        mark_applied("windows", "installer_enabler", True)
        print_warning("A restart is required for this to take effect.")
    except Exception as e:
        print_error(f"Error: {e}")


def windows_installer_disabler():
    """Disable Windows Installer service.
    
    What this does:
    - Sets msiserver service to Disabled startup
    - Prevents .msi installers from running
    - Can reduce background service overhead
    
    When to use:
    - For optimization purposes
    - If you don't use .msi installers
    - WARNING: This prevents installing/uninstalling many programs
    """
    print_header("WINDOWS INSTALLER DISABLER")
    print_warning("This prevents installing/uninstalling many programs!")
    print_info("Only disable if you don't use .msi installers.")
    
    confirm = input(f"\n  {Colors.BRIGHT_YELLOW}Continue? (y/n): {Colors.RESET}").strip().lower()
    if confirm != 'y':
        print_info("Cancelled.")
        return
    
    try:
        subprocess.run(["sc", "config", "msiserver", "start=disabled"], capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        print_success("Windows Installer disabled!")
        mark_applied("windows", "installer_disabler", True)
        print_warning("A restart is required for this to take effect.")
    except Exception as e:
        print_error(f"Error: {e}")


def trusted_installer_enabler():
    """Re-enable Windows Modules Installer (TrustedInstaller).
    
    What this does:
    - Sets TrustedInstaller service to Automatic startup
    - Required for Windows Update to install updates
    - Required for installing Windows components
    
    When to use:
    - If Windows Update is failing
    - If you can't install Windows features
    - After disabling TrustedInstaller for optimization
    """
    print_header("TRUSTEDINSTALLER ENABLER")
    print_info("Re-enabling Windows Modules Installer (TrustedInstaller)...")
    print_info("Required for Windows Update and installing Windows components.")
    
    try:
        subprocess.run(["sc", "config", "TrustedInstaller", "start=auto"], capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        print_success("TrustedInstaller re-enabled!")
        mark_applied("windows", "trusted_installer_enabler", True)
        print_warning("A restart is required for this to take effect.")
    except Exception as e:
        print_error(f"Error: {e}")


def trusted_installer_disabler():
    """Disable Windows Modules Installer (TrustedInstaller).
    
    What this does:
    - Sets TrustedInstaller service to Disabled startup
    - Prevents Windows Update from installing updates
    - Can reduce background service overhead
    
    When to use:
    - For optimization purposes
    - To prevent automatic Windows updates
    - WARNING: This prevents Windows Update from working
    """
    print_header("TRUSTEDINSTALLER DISABLER")
    print_warning("This prevents Windows Update from working!")
    print_info("Only disable if you don't want automatic updates.")
    
    confirm = input(f"\n  {Colors.BRIGHT_YELLOW}Continue? (y/n): {Colors.RESET}").strip().lower()
    if confirm != 'y':
        print_info("Cancelled.")
        return
    
    try:
        subprocess.run(["sc", "config", "TrustedInstaller", "start=disabled"], capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        print_success("TrustedInstaller disabled!")
        mark_applied("windows", "trusted_installer_disabler", True)
        print_warning("A restart is required for this to take effect.")
    except Exception as e:
        print_error(f"Error: {e}")


def software_protection_enabler():
    """Re-enable Software Protection service.
    
    What this does:
    - Sets sppsvc service to Automatic startup
    - Required for Windows Activation
    - Required for digital license validation
    
    When to use:
    - If Windows is showing as not activated
    - If you're getting activation errors
    - After disabling Software Protection for optimization
    """
    print_header("SOFTWARE PROTECTION ENABLER")
    print_info("Re-enabling Software Protection service...")
    print_info("Required for Windows Activation and digital license validation.")
    
    try:
        subprocess.run(
            ['reg', 'add', r'HKLM\SYSTEM\CurrentControlSet\Services\sppsvc',
             '/v', 'Start', '/t', 'REG_DWORD', '/d', '2', '/f'],
            capture_output=True, timeout=10
, creationflags=_CREATE_NO_WINDOW)
        print_success("Software Protection re-enabled!")
        mark_applied("windows", "software_protection_enabler", True)
        print_warning("A restart is required for this to take effect.")
    except Exception as e:
        print_error(f"Error: {e}")


def nvidia_container_enabler():
    """Re-enable Nvidia Container services.
    
    What this does:
    - Enables NVDisplay.ContainerLocalSystem (Nvidia Control Panel)
    - Enables NvContainerLocalSystem (Nvidia App, Clipping, Overlays)
    - Restores access to Nvidia Control Panel and Nvidia App
    
    When to use:
    - If Nvidia Control Panel is missing
    - If Nvidia App isn't working
    - If you can't use Nvidia clipping/overlays
    - After disabling Nvidia services for optimization
    """
    print_header("NVIDIA CONTAINER ENABLER")
    print_info("Re-enabling Nvidia Container services...")
    print_info("Restores Nvidia Control Panel, App, Clipping, and Overlays.")
    
    commands = [
        ["sc", "config", "NVDisplay.ContainerLocalSystem", "start=auto"],
        ["sc", "start", "NVDisplay.ContainerLocalSystem"],
        ["sc", "config", "NvContainerLocalSystem", "start=auto"],
        ["sc", "start", "NvContainerLocalSystem"],
    ]
    
    for cmd in commands:
        try:
            subprocess.run(cmd, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass
    
    print_success("Nvidia Container services re-enabled!")
    mark_applied("windows", "nvidia_container_enabler", True)
    print_info("Nvidia Control Panel and App should now be available.")


def nvidia_container_disabler():
    """Disable Nvidia Container services.
    
    What this does:
    - Disables NVDisplay.ContainerLocalSystem (Nvidia Control Panel)
    - Disables NvContainerLocalSystem (Nvidia App, Clipping, Overlays)
    - Reduces background service overhead
    
    When to use:
    - For optimization purposes
    - If you don't use Nvidia Control Panel or App
    - WARNING: This breaks Nvidia Control Panel, App, Clipping, and Overlays
    """
    print_header("NVIDIA CONTAINER DISABLER")
    print_warning("This breaks Nvidia Control Panel, App, Clipping, and Overlays!")
    
    confirm = input(f"\n  {Colors.BRIGHT_YELLOW}Continue? (y/n): {Colors.RESET}").strip().lower()
    if confirm != 'y':
        print_info("Cancelled.")
        return
    
    commands = [
        ["sc", "config", "NVDisplay.ContainerLocalSystem", "start=disabled"],
        ["sc", "stop", "NVDisplay.ContainerLocalSystem"],
        ["sc", "config", "NvContainerLocalSystem", "start=disabled"],
        ["sc", "stop", "NvContainerLocalSystem"],
    ]
    
    for cmd in commands:
        try:
            subprocess.run(cmd, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass
    
    print_success("Nvidia Container services disabled!")
    mark_applied("windows", "nvidia_container_disabler", True)


def amd_bloat_remover():
    """Remove AMD bloatware services.
    
    What this does:
    - Disables AMD Crash Defender Service
    - Disables AMD External Events Utility
    - Disables AMD User Experience Program Launcher
    - Reduces background service overhead
    
    When to use:
    - If you have AMD GPU/CPU and want to reduce bloat
    - For optimization purposes
    - These services are not essential for AMD hardware to work
    """
    print_header("AMD BLOAT REMOVER")
    print_info("Disabling AMD bloatware services...")
    print_info("These services are not essential for AMD hardware to work.")
    
    commands = [
        ['reg', 'add', r'HKLM\SYSTEM\CurrentControlSet\Services\AMD Crash Defender Service',
         '/v', 'Start', '/t', 'REG_DWORD', '/d', '4', '/f'],
        ['reg', 'add', r'HKLM\SYSTEM\CurrentControlSet\Services\AMD External Events Utility',
         '/v', 'Start', '/t', 'REG_DWORD', '/d', '4', '/f'],
        ['reg', 'add', r'HKLM\SYSTEM\CurrentControlSet\Services\AUEPLauncher',
         '/v', 'Start', '/t', 'REG_DWORD', '/d', '4', '/f'],
    ]
    
    for cmd in commands:
        try:
            subprocess.run(cmd, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass
    
    print_success("AMD bloatware services disabled!")
    mark_applied("windows", "amd_bloat_remover", True)


def xbox_service_enabler():
    """Re-enable Xbox services and reinstall Microsoft packages.
    
    What this does:
    - Reinstalls all Microsoft Store packages
    - Re-enables Xbox services (XboxGipSvc, XblAuthManager, XboxNetApiSvc, XblGameSave)
    - Re-enables many other Windows services
    - Resets scheduled tasks to default
    - Full network reset (flush DNS, reset winsock, etc.)
    
    When to use:
    - If Xbox Game Bar isn't working
    - If Microsoft Store apps are broken
    - After running aggressive optimization that broke things
    - This is a comprehensive "undo" for many optimizations
    """
    print_header("XBOX SERVICE ENABLER")
    print_info("Re-enabling Xbox services and reinstalling Microsoft packages...")
    print_info("This is a comprehensive fix for broken Microsoft apps.")
    
    confirm = input(f"\n  {Colors.BRIGHT_YELLOW}This will reinstall all Microsoft packages. Continue? (y/n): {Colors.RESET}").strip().lower()
    if confirm != 'y':
        print_info("Cancelled.")
        return
    
    # Reinstall Microsoft packages
    print_info("Reinstalling Microsoft packages...")
    try:
        subprocess.run(
            ['powershell', '-Command',
             'Get-AppXPackage | ForEach-Object {Add-AppxPackage -DisableDevelopmentMode -Register "$($_.InstallLocation)\\AppXManifest.xml"}'],
            capture_output=True, timeout=120
, creationflags=_CREATE_NO_WINDOW)
        print_success("Microsoft packages reinstalled!")
    except Exception as e:
        print_error(f"Error reinstalling packages: {e}")
    
    # Re-enable Xbox services
    print_info("Re-enabling Xbox services...")
    xbox_services = [
        ("XboxGipSvc", "demand"),
        ("XblAuthManager", "demand"),
        ("XboxNetApiSvc", "demand"),
        ("XblGameSave", "demand"),
    ]
    
    for svc, start_type in xbox_services:
        try:
            subprocess.run(["sc", "config", svc, f"start={start_type}"], capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass
    
    print_success("Xbox services re-enabled!")
    mark_applied("windows", "xbox_service_enabler", True)
    print_warning("A restart is recommended to complete the fix.")


def gamemode_disabler():
    """Disable Windows Game Mode.
    
    What this does:
    - Disables AllowAutoGameMode
    - Disables AutoGameModeEnabled
    - Prevents Windows from automatically optimizing games
    
    When to use:
    - If Game Mode is causing issues
    - If you want manual control over game optimization
    - For benchmarking purposes
    """
    print_header("GAMEMODE DISABLER")
    print_info("Disabling Windows Game Mode...")
    
    commands = [
        'reg add "HKCU\\Software\\Microsoft\\GameBar" /v "AllowAutoGameMode" /t REG_DWORD /d 0 /f',
        'reg add "HKCU\\Software\\Microsoft\\GameBar" /v "AutoGameModeEnabled" /t REG_DWORD /d 0 /f',
    ]
    
    for cmd in commands:
        try:
            subprocess.run(cmd, shell=True, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass
    
    print_success("Game Mode disabled!")
    mark_applied("windows", "gamemode_disabler", True)


def gamemode_enabler():
    """Re-enable Windows Game Mode.
    
    What this does:
    - Enables AllowAutoGameMode
    - Enables AutoGameModeEnabled
    - Allows Windows to automatically optimize games
    
    When to use:
    - If you want Windows to automatically optimize games
    - After disabling Game Mode for benchmarking
    """
    print_header("GAMEMODE ENABLER")
    print_info("Re-enabling Windows Game Mode...")
    
    commands = [
        'reg add "HKCU\\Software\\Microsoft\\GameBar" /v "AllowAutoGameMode" /t REG_DWORD /d 1 /f',
        'reg add "HKCU\\Software\\Microsoft\\GameBar" /v "AutoGameModeEnabled" /t REG_DWORD /d 1 /f',
    ]
    
    for cmd in commands:
        try:
            subprocess.run(cmd, shell=True, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass
    
    print_success("Game Mode re-enabled!")
    mark_applied("windows", "gamemode_enabler", True)


# ============================================================================
# STARTUP WITH GAME OPTIMIZER
# ============================================================================
IRIUN_STARTUP_NAME = "Iriun Game Optimizer"
IRIUN_STARTUP_SCRIPT = "iriuun_startup.py"


def enable_startup_game_optimizer():
    """Enable Iriun to start on Windows boot with Game Optimizer running.
    
    What this does:
    - Creates a Python launcher script in the Iriun directory
    - Adds a Windows Task Scheduler task to run on login
    - Task runs with highest privileges (admin)
    - Game Optimizer starts automatically in monitor mode
    - Power plan switches to Ultimate Performance automatically
    
    When to use:
    - If you want Iriun to optimize your system on every boot
    - If you want Game Optimizer running automatically
    - If you want maximum performance without manual intervention
    
    What can break:
    - Nothing critical - this is just an auto-start feature
    - Task Scheduler must be running (use Task Scheduler Fixer if not)
    - Admin privileges required for the task to run
    """
    print_header("ENABLE STARTUP WITH GAME OPTIMIZER")
    print_info("This will make Iriun start on Windows boot with Game Optimizer running.")
    print()
    print_info("What happens on startup:")
    print_info("  1. Iriun launches silently in the background")
    print_info("  2. Power plan switches to Ultimate Performance")
    print_info("  3. Game Optimizer starts monitoring for fullscreen games")
    print_info("  4. When a game is detected, system is optimized automatically")
    print_info("  5. When the game closes, system returns to normal")
    
    confirm = input(f"\n  {Colors.BRIGHT_YELLOW}Enable startup? (y/n): {Colors.RESET}").strip().lower()
    if confirm != 'y':
        print_info("Cancelled.")
        return
    
    # Get the path to the current script
    if getattr(sys, 'frozen', False):
        script_dir = os.path.dirname(sys.executable)
        script_path = sys.executable
    else:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        script_path = os.path.abspath(__file__)
    python_path = sys.executable
    
    # Create the launcher script
    launcher_content = f'''"""Iriun Startup Launcher - Auto-starts Game Optimizer on boot."""
import subprocess
import sys
import os
import time

def main():
    """Launch Iriun Game Optimizer silently."""
    # Wait a bit for system to fully boot
    time.sleep(10)
    
    # Get the directory of this script
    script_dir = r"{script_dir}"
    
    # Run the main Iriun script with game optimizer
    # Use pythonw.exe to run silently (no console window)
    pythonw = os.path.join(os.path.dirname(r"{python_path}"), "pythonw.exe")
    if not os.path.exists(pythonw):
        pythonw = r"{python_path}"
    
    # Build the command to run game optimizer
    cmd = [
        pythonw,
        r"{script_path}",
        "--startup",
        "--game-optimize"
    ]
    
    try:
        subprocess.Popen(
            cmd,
            cwd=script_dir,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except Exception:
        pass

if __name__ == "__main__":
    main()
'''
    
    launcher_path = os.path.join(script_dir, IRIUN_STARTUP_SCRIPT)
    try:
        with open(launcher_path, 'w') as f:
            f.write(launcher_content)
        print_success(f"Created launcher script: {launcher_path}")
    except Exception as e:
        print_error(f"Failed to create launcher: {e}")
        return
    
    # Create the Task Scheduler task
    task_name = IRIUN_STARTUP_NAME
    task_cmd = f'"{python_path}" "{launcher_path}"'
    
    # Delete existing task if it exists
    subprocess.run(
        ["schtasks", "/Delete", "/TN", task_name, "/F"],
        capture_output=True, timeout=10
, creationflags=_CREATE_NO_WINDOW)
    
    # Create new task
    result = subprocess.run(
        [
            "schtasks", "/Create",
            "/TN", task_name,
            "/TR", task_cmd,
            "/SC", "ONLOGON",
            "/RL", "HIGHEST",
            "/F"
        ],
        capture_output=True, text=True, timeout=10
, creationflags=_CREATE_NO_WINDOW)
    
    if result.returncode == 0:
        print_success("Startup task created successfully!")
        mark_applied("windows", "startup_game_optimizer", True)
        print()
        print_info("Iriun will now start automatically when you log in.")
        print_info("Game Optimizer will run in the background.")
        print_info("To disable: use 'Disable Startup Game Optimizer' option.")
    else:
        print_error(f"Failed to create startup task: {result.stderr}")
        print_info("Make sure Task Scheduler is running (use Task Scheduler Fixer).")


def disable_startup_game_optimizer():
    """Disable Iriun from starting on Windows boot.
    
    What this does:
    - Removes the Windows Task Scheduler task
    - Deletes the launcher script
    - Iriun will no longer start automatically
    
    When to use:
    - If you don't want Iriun to start on boot
    - If you want to disable the auto-game optimizer
    """
    print_header("DISABLE STARTUP GAME OPTIMIZER")
    print_info("Removing Iriun from Windows startup...")
    
    task_name = IRIUN_STARTUP_NAME
    
    # Delete the task
    result = subprocess.run(
        ["schtasks", "/Delete", "/TN", task_name, "/F"],
        capture_output=True, text=True, timeout=10
, creationflags=_CREATE_NO_WINDOW)
    
    if result.returncode == 0:
        print_success("Startup task removed!")
    else:
        print_info("No startup task found (already disabled).")
    
    # Delete the launcher script
    if getattr(sys, 'frozen', False):
        script_dir = os.path.dirname(sys.executable)
    else:
        script_dir = os.path.dirname(os.path.abspath(__file__))
    launcher_path = os.path.join(script_dir, IRIUN_STARTUP_SCRIPT)
    
    if os.path.exists(launcher_path):
        try:
            os.remove(launcher_path)
            print_success("Launcher script deleted!")
        except Exception as e:
            print_warning(f"Could not delete launcher: {e}")
    
    print()
    print_info("Iriun will no longer start automatically on boot.")


def check_startup_status():
    """Check if Iriun startup is enabled."""
    result = subprocess.run(
        ["schtasks", "/Query", "/TN", IRIUN_STARTUP_NAME],
        capture_output=True, text=True, timeout=10
, creationflags=_CREATE_NO_WINDOW)
    return result.returncode == 0


# ============================================================================
# NEW FIXERS - Fix everything that aggressive tweaks can break
# ============================================================================

def clipboard_fixer():
    """Fix clipboard history (Win+V)."""
    print_header("CLIPBOARD FIXER")
    print_info("Re-enabling clipboard history (Win+V)...")
    print_info("Clipboard needs background apps and Connected Devices services.")

    commands = [
        ["sc", "config", "CDPSvc", "start=demand"],
        ["sc", "config", "CDPUserSvc", "start=demand"],
    ]
    for cmd in commands:
        try:
            subprocess.run(cmd, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    reg_commands = [
        'reg add "HKCU\\Software\\Microsoft\\Clipboard" /v "EnableClipboardHistory" /t REG_DWORD /d 1 /f',
        'reg add "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\System" /v "AllowClipboardHistory" /t REG_DWORD /d 1 /f',
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\BackgroundAccessApplications" /v "GlobalUserDisabled" /t REG_DWORD /d 0 /f',
    ]
    for cmd in reg_commands:
        try:
            subprocess.run(cmd, shell=True, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    # Start services
    for svc in ["CDPSvc", "CDPUserSvc"]:
        try:
            subprocess.run(["net", "start", svc], capture_output=True, timeout=15, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    print_success("Clipboard history re-enabled!")
    print_warning("A restart may be required for Win+V to work.")
    mark_applied("windows", "clipboard_fixer", True)


def notifications_fixer():
    """Fix notifications and Action Center (Win+A)."""
    print_header("NOTIFICATIONS FIXER")
    print_info("Re-enabling Action Center (Win+A) and toast notifications...")

    commands = [
        ["sc", "config", "WpnService", "start=auto"],
        ["sc", "config", "WpnUserService", "start=auto"],
    ]
    for cmd in commands:
        try:
            subprocess.run(cmd, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    reg_commands = [
        'reg add "HKCU\\Software\\Policies\\Microsoft\\Windows\\Explorer" /v "DisableNotificationCenter" /t REG_DWORD /d 0 /f',
        'reg delete "HKCU\\Software\\Policies\\Microsoft\\Windows\\Explorer" /v "DisableNotificationCenter" /f',
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\PushNotifications" /v "ToastEnabled" /t REG_DWORD /d 1 /f',
    ]
    for cmd in reg_commands:
        try:
            subprocess.run(cmd, shell=True, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    for svc in ["WpnService", "WpnUserService"]:
        try:
            subprocess.run(["net", "start", svc], capture_output=True, timeout=15, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    print_success("Notifications and Action Center re-enabled!")
    print_warning("A restart may be required.")
    mark_applied("windows", "notifications_fixer", True)


def windows_search_fixer():
    """Fix Windows Search and Start Menu search."""
    print_header("WINDOWS SEARCH FIXER")
    print_info("Re-enabling Windows Search (Start Menu + File Explorer)...")

    commands = [
        ["sc", "config", "WSearch", "start=delayed-auto"],
    ]
    for cmd in commands:
        try:
            subprocess.run(cmd, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    # Start the service
    try:
        subprocess.run(["net", "start", "WSearch"], capture_output=True, timeout=30, creationflags=_CREATE_NO_WINDOW)
    except Exception:
        pass

    # Restart search processes
    for proc in ["SearchIndexer.exe", "SearchApp.exe", "SearchUI.exe"]:
        try:
            subprocess.run(["taskkill", "/F", "/IM", proc], capture_output=True, timeout=5, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    time.sleep(1)

    # Re-launch Start Menu search
    try:
        subprocess.Popen(
            ["powershell", "-Command", "Start-Process 'explorer.exe' -ArgumentList 'shell:::{2559a1f3-21d7-11d4-bdaf-00c04f60b9f0}'"],
            creationflags=subprocess.CREATE_NO_WINDOW
        )
    except Exception:
        pass

    print_success("Windows Search re-enabled!")
    print_warning("Search indexing may take a few minutes to rebuild.")
    mark_applied("windows", "search_fixer", True)


def start_menu_fixer():
    """Fix Start Menu if broken (often from UAC disable)."""
    print_header("START MENU FIXER")
    print_info("Fixing Start Menu...")

    # Re-register Start Menu packages
    commands = [
        'powershell -Command "Get-AppXPackage -AllUsers Microsoft.Windows.ShellExperienceHost | Foreach {Add-AppxPackage -DisableDevelopmentMode -Register ($_.InstallLocation + \'\\AppXManifest.xml\')}"',
        'powershell -Command "Get-AppXPackage -AllUsers Microsoft.Windows.Search | Foreach {Add-AppxPackage -DisableDevelopmentMode -Register ($_.InstallLocation + \'\\AppXManifest.xml\')}"',
    ]
    for cmd in commands:
        try:
            subprocess.run(cmd, shell=True, capture_output=True, timeout=60, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    # Restart Start Menu process
    try:
        subprocess.run(["taskkill", "/F", "/IM", "StartMenuExperienceHost.exe"], capture_output=True, timeout=5, creationflags=_CREATE_NO_WINDOW)
    except Exception:
        pass

    print_success("Start Menu re-registered!")
    print_warning("If Start Menu is still broken, try enabling UAC (restart required).")
    mark_applied("windows", "start_menu_fixer", True)


def game_bar_fixer():
    """Fix Xbox Game Bar (Win+G) and game recording."""
    print_header("GAME BAR FIXER")
    print_info("Re-enabling Xbox Game Bar (Win+G) and game recording...")

    commands = [
        ["sc", "config", "XblAuthManager", "start=demand"],
        ["sc", "config", "XblGameSave", "start=demand"],
        ["sc", "config", "XboxGipSvc", "start=demand"],
        ["sc", "config", "XboxNetApiSvc", "start=demand"],
    ]
    for cmd in commands:
        try:
            subprocess.run(cmd, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    reg_commands = [
        'reg add "HKCU\\System\\GameConfigStore" /v "GameDVR_Enabled" /t REG_DWORD /d 1 /f',
        'reg add "HKCU\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\GameDVR" /v "AppCaptureEnabled" /t REG_DWORD /d 1 /f',
        'reg add "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\GameDVR" /v "AllowGameDVR" /t REG_DWORD /d 1 /f',
        'reg delete "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\GameDVR" /v "AllowGameDVR" /f',
        'reg add "HKCU\\SOFTWARE\\Microsoft\\GameBar" /v "AutoGameModeEnabled" /t REG_DWORD /d 1 /f',
        'reg add "HKCU\\SOFTWARE\\Microsoft\\GameBar" /v "AllowAutoGameMode" /t REG_DWORD /d 1 /f',
        'reg add "HKCU\\SOFTWARE\\Microsoft\\GameBar" /v "UseNexusForGameBarEnabled" /t REG_DWORD /d 1 /f',
    ]
    for cmd in reg_commands:
        try:
            subprocess.run(cmd, shell=True, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    # Reinstall Game Bar app
    try:
        subprocess.run(
            ['powershell', '-Command', 'Get-AppxPackage -AllUsers Microsoft.XboxGameOverlay | ForEach {Add-AppxPackage -DisableDevelopmentMode -Register "$($_.InstallLocation)\\AppXManifest.xml"}'],
            capture_output=True, timeout=60
, creationflags=_CREATE_NO_WINDOW)
        subprocess.run(
            ['powershell', '-Command', 'Get-AppxPackage -AllUsers Microsoft.XboxGamingOverlay | ForEach {Add-AppxPackage -DisableDevelopmentMode -Register "$($_.InstallLocation)\\AppXManifest.xml"}'],
            capture_output=True, timeout=60
, creationflags=_CREATE_NO_WINDOW)
    except Exception:
        pass

    print_success("Xbox Game Bar re-enabled!")
    print_warning("A restart is recommended. Win+G should work after restart.")
    mark_applied("windows", "game_bar_fixer", True)


def print_spooler_fixer():
    """Fix printing - re-enable Print Spooler."""
    print_header("PRINT SPOOLER FIXER")
    print_info("Re-enabling Print Spooler service...")

    commands = [
        ["sc", "config", "Spooler", "start=auto"],
        ["sc", "config", "PrintNotify", "start=demand"],
    ]
    for cmd in commands:
        try:
            subprocess.run(cmd, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    try:
        subprocess.run(["net", "start", "Spooler"], capture_output=True, timeout=30, creationflags=_CREATE_NO_WINDOW)
    except Exception:
        pass

    print_success("Print Spooler re-enabled!")
    mark_applied("windows", "print_spooler_fixer", True)


def windows_update_fixer():
    """Fix Windows Update."""
    print_header("WINDOWS UPDATE FIXER")
    print_info("Re-enabling Windows Update services...")

    commands = [
        ["sc", "config", "wuauserv", "start=demand"],
        ["sc", "config", "UsoSvc", "start=delayed-auto"],
        ["sc", "config", "BITS", "start=demand"],
        ["sc", "config", "WaaSMedicSvc", "start=demand"],
        ["sc", "config", "DoSvc", "start=demand"],
    ]
    for cmd in commands:
        try:
            subprocess.run(cmd, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    # Reset WU components
    cmds = [
        "net stop wuauserv",
        "net stop bits",
        "net stop UsoSvc",
        'reg delete "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\WindowsUpdate" /f',
    ]
    for cmd in cmds:
        try:
            subprocess.run(cmd, shell=True, capture_output=True, timeout=15, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    for svc in ["wuauserv", "BITS", "UsoSvc"]:
        try:
            subprocess.run(["net", "start", svc], capture_output=True, timeout=30, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    print_success("Windows Update re-enabled!")
    print_warning("Check Settings > Windows Update to verify.")
    mark_applied("windows", "update_fixer", True)


def microsoft_store_fixer():
    """Fix Microsoft Store (error 0x80070422)."""
    print_header("MICROSOFT STORE FIXER")
    print_info("Fixing Microsoft Store (error 0x80070422)...")
    print_info("Error 0x80070422 = a required service is disabled.")

    commands = [
        ["sc", "config", "InstallService", "start=demand"],
        ["sc", "config", "ClipSVC", "start=demand"],
        ["sc", "config", "AppXSvc", "start=demand"],
        ["sc", "config", "TokenBroker", "start=demand"],
        ["sc", "config", "WSService", "start=demand"],
        ["sc", "config", "wlidsvc", "start=demand"],
        ["sc", "config", "AppReadiness", "start=demand"],
        ["sc", "config", "LicenseManager", "start=demand"],
        ["sc", "config", "StorSvc", "start=demand"],
        ["sc", "config", "wuauserv", "start=demand"],
        ["sc", "config", "UsoSvc", "start=demand"],
        ["sc", "config", "BITS", "start=demand"],
        ["sc", "config", "DoSvc", "start=demand"],
        ["sc", "config", "WaaSMedicSvc", "start=demand"],
        ["sc", "config", "CDPSvc", "start=demand"],
        ["sc", "config", "CDPUserSvc", "start=demand"],
        ["sc", "config", "WpnService", "start=auto"],
        ["sc", "config", "WpnUserService", "start=demand"],
    ]
    for cmd in commands:
        try:
            subprocess.run(cmd, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    # Fix per-user services that block Store (same as media fix)
    per_user_templates = [
        "DevicesFlowUserSvc", "DeviceAssociationBrokerSvc", "ConsentUxUserSvc",
        "AarSvc", "CloudBackupRestoreSvc", "CredentialEnrollmentManagerUserSvc",
        "DevicePickerUserSvc", "MessagingService", "NPSMSvc", "OneSyncSvc",
        "P9RdrService", "PenService", "PimIndexMaintenanceSvc", "UnistoreSvc",
        "UserDataSvc", "webthreatdefusersvc",
    ]
    for svc_name in per_user_templates:
        reg_path = f"HKLM\\SYSTEM\\CurrentControlSet\\Services\\{svc_name}"
        try:
            result = subprocess.run(
                ["reg", "query", reg_path, "/v", "Start"],
                capture_output=True, text=True, timeout=5
, creationflags=_CREATE_NO_WINDOW)
            if result.returncode == 0 and "0x4" in result.stdout:
                subprocess.run(
                    ["reg", "add", reg_path, "/v", "Start", "/t", "REG_DWORD", "/d", "3", "/f"],
                    capture_output=True, timeout=5
, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    # Start services
    for svc in ["wuauserv", "BITS", "UsoSvc", "InstallService", "ClipSVC",
                 "AppXSvc", "TokenBroker", "AppReadiness", "CDPSvc", "WpnService"]:
        try:
            subprocess.run(["net", "start", svc], capture_output=True, timeout=15, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    # Clear Windows Update policies that block Store
    reg_commands = [
        'reg delete "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\WindowsUpdate" /f',
        'reg delete "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\AppPrivacy" /v "LetAppsRunInBackground" /f',
    ]
    for cmd in reg_commands:
        try:
            subprocess.run(cmd, shell=True, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    # Re-register Store app
    try:
        subprocess.run(
            ['powershell', '-Command', 'Get-AppxPackage -AllUsers Microsoft.WindowsStore | ForEach {Add-AppxPackage -DisableDevelopmentMode -Register "$($_.InstallLocation)\\AppXManifest.xml"}'],
            capture_output=True, timeout=60
, creationflags=_CREATE_NO_WINDOW)
        subprocess.run(
            ['powershell', '-Command', 'Get-AppxPackage -AllUsers Microsoft.StorePurchaseApp | ForEach {Add-AppxPackage -DisableDevelopmentMode -Register "$($_.InstallLocation)\\AppXManifest.xml"}'],
            capture_output=True, timeout=60
, creationflags=_CREATE_NO_WINDOW)
        subprocess.run(
            ['powershell', '-Command', 'Get-AppxPackage -AllUsers Microsoft.DesktopAppInstaller | ForEach {Add-AppxPackage -DisableDevelopmentMode -Register "$($_.InstallLocation)\\AppXManifest.xml"}'],
            capture_output=True, timeout=60
, creationflags=_CREATE_NO_WINDOW)
    except Exception:
        pass

    # Reset Store cache
    try:
        subprocess.run(["wsreset.exe"], capture_output=True, timeout=30, creationflags=_CREATE_NO_WINDOW)
    except Exception:
        pass

    print_success("Microsoft Store fixed!")
    print_warning("A restart is recommended if Store still shows errors.")
    mark_applied("windows", "store_fixer", True)


def sleep_fixer():
    """Fix sleep and hibernate."""
    print_header("SLEEP FIXER")
    print_info("Re-enabling sleep and hibernate...")

    # Power settings
    commands = [
        "powercfg /hibernate on",
        "powercfg /change standby-timeout-ac 30",
        "powercfg /change standby-timeout-dc 15",
        "powercfg /change monitor-timeout-ac 15",
        "powercfg /change monitor-timeout-dc 10",
        "powercfg /change hibernate-timeout-ac 0",
        "powercfg /change hibernate-timeout-dc 0",
    ]
    for cmd in commands:
        try:
            subprocess.run(cmd, shell=True, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    # Registry: re-enable Modern Standby
    reg_commands = [
        'reg delete "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Power" /v "PlatformAoAcOverride" /f',
        'reg delete "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Power" /v "MSDisabled" /f',
    ]
    for cmd in reg_commands:
        try:
            subprocess.run(cmd, shell=True, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    print_success("Sleep and hibernate re-enabled!")
    print_warning("A restart is recommended.")
    mark_applied("windows", "sleep_fixer", True)


def network_connectivity_fixer():
    """Fix 'No Internet' when connected."""
    print_header("NETWORK CONNECTIVITY FIXER")
    print_info("Fixing network connectivity detection ('No Internet' issue)...")

    reg_commands = [
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\NlaSvc\\Parameters\\Internet" /v "EnableActiveProbing" /t REG_DWORD /d 1 /f',
        'reg delete "HKLM\\Software\\Policies\\Microsoft\\Windows\\NetworkConnectivityStatusIndicator" /v "NoActiveProbe" /f',
        'reg add "HKLM\\Software\\Policies\\Microsoft\\Windows\\NetworkConnectivityStatusIndicator" /v "NoActiveProbe" /t REG_DWORD /d 0 /f',
    ]
    for cmd in reg_commands:
        try:
            subprocess.run(cmd, shell=True, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    # Restart NlaSvc
    try:
        subprocess.run(["net", "stop", "NlaSvc"], capture_output=True, timeout=15, creationflags=_CREATE_NO_WINDOW)
        time.sleep(1)
        subprocess.run(["net", "start", "NlaSvc"], capture_output=True, timeout=15, creationflags=_CREATE_NO_WINDOW)
    except Exception:
        pass

    # Flush DNS
    for cmd in ["ipconfig /flushdns", "ipconfig /registerdns"]:
        try:
            subprocess.run(cmd, shell=True, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    print_success("Network connectivity detection fixed!")
    print_warning("A restart is recommended.")
    mark_applied("windows", "network_connectivity_fixer", True)


def vpn_fixer():
    """Fix VPN connectivity broken by PC optimizer."""
    print_header("VPN FIXER")
    print_info("Restoring VPN services and network settings...")
    print_info("Fixes: VPN won't connect, IKEv2/L2TP/WireGuard broken, IPsec failures")
    print()

    # 1. Re-enable VPN-critical Windows services
    print_info("Step 1/6: Re-enabling VPN services...")
    vpn_services = [
        # Core VPN/RAS services
        ("RasMan", "demand"),           # Remote Access Connection Manager
        ("RasAuto", "demand"),          # Remote Access Auto Connection Manager
        ("IKEEXT", "demand"),           # IKE and AuthIP IPsec Keying Modules
        ("PolicyAgent", "demand"),      # IPsec Policy Agent
        ("Eaphost", "demand"),          # Extensible Authentication Protocol
        ("SstpSvc", "demand"),          # Secure Socket Tunneling Protocol Service
        ("WinHttpAutoProxySvc", "demand"),  # WinHTTP Web Proxy Auto-Discovery
        # Supporting network services
        ("BFE", "auto"),                # Base Filtering Engine (firewall, needed for IPsec)
        ("Dnscache", "auto"),           # DNS Client
        ("NlaSvc", "auto"),             # Network Location Awareness
        ("Netman", "demand"),           # Network Connections
        ("netprofm", "demand"),         # Network List Service
        ("Wcmsvc", "auto"),             # Windows Connection Manager
        ("Dhcp", "auto"),               # DHCP Client
        ("nsi", "auto"),                # Network Store Interface Service
        ("WwanSvc", "demand"),          # WWAN AutoConfig (mobile VPN)
        ("WlanSvc", "auto"),            # WLAN AutoConfig (WiFi VPN)
    ]
    for svc, start_type in vpn_services:
        try:
            subprocess.run(
                ["sc", "config", svc, f"start={start_type}"],
                capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW
            )
        except Exception:
            pass

    # 2. Start critical VPN services immediately
    print_info("Step 2/6: Starting critical VPN services...")
    services_to_start = ["RasMan", "IKEEXT", "PolicyAgent", "BFE", "Eaphost"]
    for svc in services_to_start:
        try:
            subprocess.run(
                ["net", "start", svc],
                capture_output=True, timeout=15, creationflags=_CREATE_NO_WINDOW
            )
        except Exception:
            pass

    # 3. Fix VPN-related registry settings
    print_info("Step 3/6: Fixing registry settings...")
    reg_commands = [
        # Re-enable IPsec
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\IKEEXT\\Parameters" /v "DisabledComponents" /t REG_DWORD /d 0 /f',
        # Re-enable RasMan
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\RasMan" /v "Start" /t REG_DWORD /d 3 /f',
        # Fix VPN registry keys that optimizers delete
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\RasMan\\Parameters" /v "ServiceDll" /t REG_EXPAND_SZ /d "%SystemRoot%\\System32\\rasman.dll" /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\RasMan\\Parameters" /v "ServiceDllUnloadOnStop" /t REG_DWORD /d 1 /f',
        # Fix IKE/IPsec parameters
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\IKEEXT\\Parameters" /v "Start" /t REG_DWORD /d 3 /f',
        # Fix PolicyAgent
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\PolicyAgent" /v "Start" /t REG_DWORD /d 3 /f',
        # Re-enable network connectivity probing (VPNs need this)
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\NlaSvc\\Parameters\\Internet" /v "EnableActiveProbing" /t REG_DWORD /d 1 /f',
        # Fix proxy settings that optimizers sometimes break
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Internet Settings" /v "ProxyEnable" /t REG_DWORD /d 0 /f',
        # Re-enable IPv6 (many VPNs need it)
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\Tcpip6\\Parameters" /v "DisabledComponents" /t REG_DWORD /d 0 /f',
        # Fix WinHTTP proxy (affects VPN auto-detection)
        'reg add "HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Internet Settings\\WinHttp" /v "DisableWpad" /t REG_DWORD /d 0 /f',
    ]
    for cmd in reg_commands:
        try:
            subprocess.run(cmd, shell=True, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    # 4. Fix firewall rules for VPN protocols
    print_info("Step 4/6: Fixing firewall rules for VPN protocols...")
    firewall_commands = [
        # Allow IKEv2 (UDP 500, 4500)
        'netsh advfirewall firewall add rule name="VPN IKEv2 (UDP 500)" dir=in action=allow protocol=udp localport=500',
        'netsh advfirewall firewall add rule name="VPN IKEv2 (UDP 4500)" dir=in action=allow protocol=udp localport=4500',
        # Allow L2TP/IPsec (UDP 1701)
        'netsh advfirewall firewall add rule name="VPN L2TP (UDP 1701)" dir=in action=allow protocol=udp localport=1701',
        # Allow PPTP (TCP 1723)
        'netsh advfirewall firewall add rule name="VPN PPTP (TCP 1723)" dir=in action=allow protocol=tcp localport=1723',
        # Allow SSTP (TCP 443)
        'netsh advfirewall firewall add rule name="VPN SSTP (TCP 443)" dir=in action=allow protocol=tcp localport=443',
        # Allow WireGuard (UDP 51820)
        'netsh advfirewall firewall add rule name="VPN WireGuard (UDP 51820)" dir=in action=allow protocol=udp localport=51820',
        # Allow OpenVPN (UDP 1194)
        'netsh advfirewall firewall add rule name="VPN OpenVPN (UDP 1194)" dir=in action=allow protocol=udp localport=1194',
        # Allow GRE protocol (needed for PPTP)
        'netsh advfirewall firewall add rule name="VPN GRE Protocol" dir=in action=allow protocol=47',
        # Allow outbound VPN traffic
        'netsh advfirewall firewall add rule name="VPN IKEv2 Out" dir=out action=allow protocol=udp remoteport=500',
        'netsh advfirewall firewall add rule name="VPN IKEv2 Out (4500)" dir=out action=allow protocol=udp remoteport=4500',
        'netsh advfirewall firewall add rule name="VPN L2TP Out" dir=out action=allow protocol=udp remoteport=1701',
        'netsh advfirewall firewall add rule name="VPN OpenVPN Out" dir=out action=allow protocol=udp remoteport=1194',
    ]
    for cmd in firewall_commands:
        try:
            subprocess.run(cmd, shell=True, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    # 5. Reset network adapters and flush DNS
    print_info("Step 5/6: Resetting network stack...")
    net_commands = [
        "ipconfig /flushdns",
        "ipconfig /registerdns",
        "netsh winsock reset",
        "netsh int ip reset",
        "netsh int tcp reset",
        "netsh interface ip delete arpcache",
    ]
    for cmd in net_commands:
        try:
            subprocess.run(cmd, shell=True, capture_output=True, timeout=15, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    # 6. Fix VPN adapter bindings
    print_info("Step 6/6: Restoring VPN adapter bindings...")
    ps_commands = [
        # Re-enable WAN Miniport adapters
        'Get-NetAdapter | Where-Object {$_.InterfaceDescription -like "*WAN Miniport*"} | Enable-NetAdapter -ErrorAction SilentlyContinue',
        # Re-enable RAS async adapter
        'Get-NetAdapter | Where-Object {$_.Name -like "*VPN*" -or $_.Name -like "*RAS*" -or $_.Name -like "*PPP*"} | Enable-NetAdapter -ErrorAction SilentlyContinue',
        # Re-enable IPv6 on all adapters
        'Enable-NetAdapterBinding -Name "*" -ComponentID ms_tcpip6 -ErrorAction SilentlyContinue',
    ]
    for cmd in ps_commands:
        try:
            subprocess.run(
                ["powershell", "-Command", cmd],
                capture_output=True, timeout=20, creationflags=_CREATE_NO_WINDOW
            )
        except Exception:
            pass

    print()
    print_success("VPN fix applied!")
    print_warning("A restart is REQUIRED for all changes to take effect.")
    print_info("After restart, try connecting to your VPN again.")
    print_info("If using WireGuard, you may need to reinstall the WireGuard tunnel adapter.")
    mark_applied("windows", "vpn_fixer", True)


def tap_conflict_fixer():
    """Fix TAP adapter conflicts blocking VPN connections."""
    print_header("TAP ADAPTER CONFLICT FIXER")
    print_info("Fixing: 'Another app might be preventing VPN from connecting'")
    print_info("Resolves conflicts between OpenVPN Connect and ProtonVPN TAP adapters")
    print_info("Also cleans up duplicate TAP adapters that cause connection failures")
    print()

    try:
        import winreg
        class_key = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e972-e325-11ce-bfc1-08002be10318}"

        # 1. Disable the OpenVPN Connect TAP adapter (conflicts with ProtonVPN)
        print_info("Step 1/5: Disabling conflicting OpenVPN Connect TAP adapter...")
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, class_key)
        i = 0
        disabled_count = 0
        while True:
            try:
                subkey_name = winreg.EnumKey(key, i)
                subkey_path = f"{class_key}\\{subkey_name}"
                try:
                    subkey = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, subkey_path, 0, winreg.KEY_SET_VALUE | winreg.KEY_READ)
                    try:
                        desc, _ = winreg.QueryValueEx(subkey, "DriverDesc")
                        if "TAP-Windows Adapter V9 for OpenVPN Connect" in desc:
                            chars, _ = winreg.QueryValueEx(subkey, "Characteristics")
                            new_chars = chars | 0x1  # Set disabled bit
                            winreg.SetValueEx(subkey, "Characteristics", 0, winreg.REG_DWORD, new_chars)
                            disabled_count += 1
                    except FileNotFoundError:
                        pass
                    winreg.CloseKey(subkey)
                except Exception:
                    pass
                i += 1
            except OSError:
                break
        winreg.CloseKey(key)
        if disabled_count > 0:
            print_success(f"Disabled {disabled_count} conflicting OpenVPN Connect TAP adapter(s)")
        else:
            print_info("No conflicting OpenVPN Connect TAP adapters found")

        # 2. Clean up duplicate ProtonVPN TAP adapters (keep only 1)
        print_info("Step 2/5: Cleaning up duplicate ProtonVPN TAP adapters...")
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, class_key)
        i = 0
        protonvpn_taps = []
        while True:
            try:
                subkey_name = winreg.EnumKey(key, i)
                subkey_path = f"{class_key}\\{subkey_name}"
                try:
                    subkey = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, subkey_path, 0, winreg.KEY_SET_VALUE | winreg.KEY_READ)
                    try:
                        desc, _ = winreg.QueryValueEx(subkey, "DriverDesc")
                        if "ProtonVPN" in desc:
                            protonvpn_taps.append((subkey_path, subkey_name))
                    except FileNotFoundError:
                        pass
                    winreg.CloseKey(subkey)
                except Exception:
                    pass
                i += 1
            except OSError:
                break
        winreg.CloseKey(key)

        if len(protonvpn_taps) > 1:
            # Disable all but the first one
            for idx, (path, name) in enumerate(protonvpn_taps):
                if idx == 0:
                    # Keep first one enabled
                    try:
                        subkey = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path, 0, winreg.KEY_SET_VALUE | winreg.KEY_READ)
                        chars, _ = winreg.QueryValueEx(subkey, "Characteristics")
                        if chars & 0x1:
                            new_chars = chars & ~0x1
                            winreg.SetValueEx(subkey, "Characteristics", 0, winreg.REG_DWORD, new_chars)
                        winreg.CloseKey(subkey)
                    except Exception:
                        pass
                else:
                    # Disable duplicates
                    try:
                        subkey = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path, 0, winreg.KEY_SET_VALUE | winreg.KEY_READ)
                        chars, _ = winreg.QueryValueEx(subkey, "Characteristics")
                        new_chars = chars | 0x1
                        winreg.SetValueEx(subkey, "Characteristics", 0, winreg.REG_DWORD, new_chars)
                        winreg.CloseKey(subkey)
                    except Exception:
                        pass
            print_success(f"Disabled {len(protonvpn_taps) - 1} duplicate TAP adapter(s), kept 1")
        else:
            print_info("No duplicate ProtonVPN TAP adapters found")

        # 3. Ensure the remaining ProtonVPN TAP adapter is enabled
        print_info("Step 3/5: Ensuring ProtonVPN TAP adapter is enabled...")
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, class_key)
        i = 0
        enabled_count = 0
        while True:
            try:
                subkey_name = winreg.EnumKey(key, i)
                subkey_path = f"{class_key}\\{subkey_name}"
                try:
                    subkey = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, subkey_path, 0, winreg.KEY_SET_VALUE | winreg.KEY_READ)
                    try:
                        desc, _ = winreg.QueryValueEx(subkey, "DriverDesc")
                        if "ProtonVPN" in desc:
                            chars, _ = winreg.QueryValueEx(subkey, "Characteristics")
                            if chars & 0x1:  # If disabled
                                new_chars = chars & ~0x1  # Clear disabled bit
                                winreg.SetValueEx(subkey, "Characteristics", 0, winreg.REG_DWORD, new_chars)
                                enabled_count += 1
                    except FileNotFoundError:
                        pass
                    winreg.CloseKey(subkey)
                except Exception:
                    pass
                i += 1
            except OSError:
                break
        winreg.CloseKey(key)
        if enabled_count > 0:
            print_success(f"Enabled {enabled_count} ProtonVPN TAP adapter(s)")
        else:
            print_info("ProtonVPN TAP adapter already enabled")

        # 4. Stop conflicting OpenVPN processes
        print_info("Step 4/5: Stopping conflicting OpenVPN processes...")
        try:
            stopped = 0
            for proc in psutil.process_iter(['name', 'pid']):
                if proc.info['name'] and 'openvpn' in proc.info['name'].lower():
                    try:
                        proc.terminate()
                        stopped += 1
                    except Exception:
                        pass
            if stopped > 0:
                print_success(f"Stopped {stopped} OpenVPN process(es)")
            else:
                print_info("No OpenVPN processes running")
        except Exception:
            print_info("Could not check processes")

        # 5. Disable OpenVPN Connect service auto-start
        print_info("Step 5/5: Disabling OpenVPN Connect auto-start...")
        try:
            subprocess.run(
                ["sc.exe", "config", "OpenVPNService", "start=", "disabled"],
                capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW
            )
            subprocess.run(
                ["sc.exe", "stop", "OpenVPNService"],
                capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW
            )
            print_success("OpenVPN Connect service disabled")
        except Exception:
            print_info("OpenVPN Connect service not found or already disabled")

        # Remove VPN-blocking IPSec policies
        print_info("Removing VPN-blocking policies...")
        try:
            subprocess.run(
                'reg delete "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\IPSec" /f',
                shell=True, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW
            )
            print_success("Removed IPSec policy")
        except Exception:
            pass

    except Exception as e:
        print_error(f"Error during TAP fix: {e}")

    print()
    print_success("TAP adapter conflict fixed!")
    print_info("ProtonVPN should now be able to connect.")
    print_warning("If you need OpenVPN Connect later, re-enable its TAP adapter manually.")
    mark_applied("windows", "tap_conflict_fixer", True)


def background_apps_fixer():
    """Fix background apps (needed for clipboard, notifications, media detection)."""
    print_header("BACKGROUND APPS FIXER")
    print_info("Re-enabling background apps...")
    print_info("Required for: clipboard history, notifications, media detection, push notifications.")

    reg_commands = [
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\BackgroundAccessApplications" /v "GlobalUserDisabled" /t REG_DWORD /d 0 /f',
        'reg delete "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\BackgroundAccessApplications" /v "GlobalUserDisabled" /f',
        'reg add "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\AppPrivacy" /v "LetAppsRunInBackground" /t REG_DWORD /d 0 /f',
        'reg delete "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\AppPrivacy" /v "LetAppsRunInBackground" /f',
    ]
    for cmd in reg_commands:
        try:
            subprocess.run(cmd, shell=True, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    print_success("Background apps re-enabled!")
    print_warning("A restart is required. Clipboard (Win+V), notifications, and media detection will work.")
    mark_applied("windows", "background_apps_fixer", True)


def media_detection_fixer():
    """Fix media detection (GSMTC - Now Playing, Dynamic Island, media overlays)."""
    print_header("MEDIA DETECTION FIXER")
    print_info("Re-enabling media detection (GSMTC)...")
    print_info("Fixes: Now Playing, Dynamic Island, media overlays in taskbar.")

    # 1. Enable critical services via sc config
    commands = [
        ["sc", "config", "CDPSvc", "start=demand"],
        ["sc", "config", "CDPUserSvc", "start=demand"],
        ["sc", "config", "DPS", "start=auto"],
        ["sc", "config", "DusmSvc", "start=auto"],
        ["sc", "config", "SysMain", "start=auto"],
        ["sc", "config", "WpnService", "start=auto"],
        ["sc", "config", "WpnUserService", "start=demand"],
        ["sc", "config", "TokenBroker", "start=demand"],
        ["sc", "config", "Themes", "start=auto"],
        ["sc", "config", "FontCache", "start=auto"],
        ["sc", "config", "Schedule", "start=auto"],
        ["sc", "config", "Audiosrv", "start=auto"],
        ["sc", "config", "AudioEndpointBuilder", "start=auto"],
        ["sc", "config", "ClipSVC", "start=demand"],
        ["sc", "config", "AppXSvc", "start=demand"],
        ["sc", "config", "InstallService", "start=demand"],
        ["sc", "config", "AppReadiness", "start=demand"],
        ["sc", "config", "BFE", "start=auto"],
        ["sc", "config", "EventSystem", "start=auto"],
        ["sc", "config", "SENS", "start=auto"],
        ["sc", "config", "CryptSvc", "start=auto"],
        ["sc", "config", "BrokerInfrastructure", "start=auto"],
        ["sc", "config", "SystemEventsBroker", "start=auto"],
        ["sc", "config", "TimeBrokerSvc", "start=auto"],
        ["sc", "config", "DcomLaunch", "start=auto"],
        ["sc", "config", "RpcSs", "start=auto"],
        ["sc", "config", "PlugPlay", "start=auto"],
        ["sc", "config", "Power", "start=auto"],
        ["sc", "config", "SamSs", "start=auto"],
        ["sc", "config", "LicenseManager", "start=demand"],
        ["sc", "config", "cbdhsvc", "start=demand"],
        ["sc", "config", "CaptureService", "start=demand"],
    ]
    for cmd in commands:
        try:
            subprocess.run(cmd, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    # 2. Fix per-user services via registry (sc config doesn't work on these)
    #    These are the services the Oneclick optimizer disabled that break GSMTC.
    #    Per-user services have a suffix like _dc3e5 and inherit from templates.
    print_info("Fixing per-user services (registry-level)...")
    
    per_user_templates = [
        "DevicesFlowUserSvc",
        "DeviceAssociationBrokerSvc",
        "ConsentUxUserSvc",
        "AarSvc",
        "CloudBackupRestoreSvc",
        "CredentialEnrollmentManagerUserSvc",
        "DevicePickerUserSvc",
        "MessagingService",
        "NPSMSvc",
        "OneSyncSvc",
        "P9RdrService",
        "PenService",
        "PimIndexMaintenanceSvc",
        "UnistoreSvc",
        "UserDataSvc",
        "webthreatdefusersvc",
        "CDPUserSvc",
        "WpnUserService",
        "cbdhsvc",
        "CaptureService",
        "BluetoothUserService",
        "BcastDVRUserService",
        "PrintWorkflowUserSvc",
    ]

    fixed_count = 0
    for svc_name in per_user_templates:
        reg_path = f"HKLM\\SYSTEM\\CurrentControlSet\\Services\\{svc_name}"
        try:
            result = subprocess.run(
                ["reg", "query", reg_path, "/v", "Start"],
                capture_output=True, text=True, timeout=5
, creationflags=_CREATE_NO_WINDOW)
            if result.returncode == 0 and "0x4" in result.stdout:
                # Service is disabled (Start=4), change to Manual (3)
                subprocess.run(
                    ["reg", "add", reg_path, "/v", "Start", "/t", "REG_DWORD", "/d", "3", "/f"],
                    capture_output=True, timeout=5
, creationflags=_CREATE_NO_WINDOW)
                fixed_count += 1
        except Exception:
            pass

    # Also fix the per-user instances (e.g. DevicesFlowUserSvc_dc3e5)
    try:
        import winreg
        services_key = winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SYSTEM\CurrentControlSet\Services",
            0, winreg.KEY_READ
        )
        i = 0
        while True:
            try:
                subkey_name = winreg.EnumKey(services_key, i)
                # Check if this is a per-user service instance (has _XXXXX suffix)
                if "_" in subkey_name and subkey_name.split("_")[-1].isalnum() and len(subkey_name.split("_")[-1]) == 5:
                    template = subkey_name.rsplit("_", 1)[0]
                    if template in per_user_templates:
                        reg_path = f"HKLM\\SYSTEM\\CurrentControlSet\\Services\\{subkey_name}"
                        try:
                            result = subprocess.run(
                                ["reg", "query", reg_path, "/v", "Start"],
                                capture_output=True, text=True, timeout=5
, creationflags=_CREATE_NO_WINDOW)
                            if result.returncode == 0 and "0x4" in result.stdout:
                                subprocess.run(
                                    ["reg", "add", reg_path, "/v", "Start", "/t", "REG_DWORD", "/d", "3", "/f"],
                                    capture_output=True, timeout=5
, creationflags=_CREATE_NO_WINDOW)
                                fixed_count += 1
                                print_info(f"  Un-disabled: {subkey_name}")
                        except Exception:
                            pass
                i += 1
            except OSError:
                break
        winreg.CloseKey(services_key)
    except Exception:
        pass

    if fixed_count > 0:
        print_success(f"Fixed {fixed_count} disabled per-user services")
    else:
        print_info("All per-user services already enabled")

    # 3. Fix registry: background apps, notifications, SilentInstalledAppsEnabled
    reg_commands = [
        # Remove GlobalUserDisabled entirely (not just set to 0)
        'reg delete "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\BackgroundAccessApplications" /v "GlobalUserDisabled" /f',
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\BackgroundAccessApplications" /v "GlobalUserDisabled" /t REG_DWORD /d 0 /f',
        # Re-enable toast notifications
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\PushNotifications" /v "ToastEnabled" /t REG_DWORD /d 1 /f',
        # Critical for GSMTC: SilentInstalledAppsEnabled
        'reg add "HKCU\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager" /v "SilentInstalledAppsEnabled" /t REG_DWORD /d 1 /f',
    ]
    for cmd in reg_commands:
        try:
            subprocess.run(cmd, shell=True, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    # 4. Start critical services
    for svc in ["BFE", "EventSystem", "SENS", "CryptSvc", "DPS", "CDPSvc",
                 "CDPUserSvc", "WpnService", "WpnUserService", "TokenBroker",
                 "Themes", "FontCache", "Schedule", "Audiosrv", "AudioEndpointBuilder",
                 "ClipSVC", "AppXSvc", "InstallService", "BrokerInfrastructure",
                 "SystemEventsBroker", "TimeBrokerSvc", "DcomLaunch", "RpcSs"]:
        try:
            subprocess.run(["net", "start", svc], capture_output=True, timeout=15, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    # 5. Un-block app background permissions (especially Spotify)
    try:
        import winreg
        baa_path = r"Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications"
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, baa_path, 0, winreg.KEY_ALL_ACCESS)
        i = 0
        while True:
            try:
                subkey_name = winreg.EnumKey(key, i)
                subkey = winreg.OpenKey(key, subkey_name, 0, winreg.KEY_ALL_ACCESS)
                try:
                    winreg.DeleteValue(subkey, "UserDisabled")
                    print_info(f"  Un-blocked background: {subkey_name}")
                except FileNotFoundError:
                    pass
                winreg.CloseKey(subkey)
                i += 1
            except OSError:
                break
        winreg.CloseKey(key)
    except Exception:
        pass

    # 6. Re-register media WinRT components
    print_info("Re-registering media WinRT components...")
    media_dlls = [
        os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "Windows.Media.dll"),
        os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "Windows.Media.MediaControl.dll"),
    ]
    for dll in media_dlls:
        if os.path.exists(dll):
            try:
                subprocess.run(["regsvr32", "/s", dll], capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
            except Exception:
                pass

    # 7. Restart RuntimeBroker (needed for media session events)
    try:
        subprocess.run(["taskkill", "/F", "/IM", "RuntimeBroker.exe"], capture_output=True, timeout=5, creationflags=_CREATE_NO_WINDOW)
    except Exception:
        pass

    # 8. Re-enable Windhawk startup (Oneclick disables all startup apps)
    print_info("Re-enabling Windhawk startup...")
    windhawk_path = r"C:\Program Files\Windhawk\windhawk.exe"
    if os.path.exists(windhawk_path):
        try:
            subprocess.run(
                ["reg", "add", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run",
                 "/v", "Windhawk", "/t", "REG_SZ", "/d", f'"{windhawk_path}"', "/f"],
                capture_output=True, timeout=10
, creationflags=_CREATE_NO_WINDOW)
            # Also enable in StartupApproved
            subprocess.run(
                ["reg", "add", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run",
                 "/v", "Windhawk", "/t", "REG_BINARY", "/d", "0200000000000000", "/f"],
                capture_output=True, timeout=10
, creationflags=_CREATE_NO_WINDOW)
            print_success("Windhawk startup re-enabled")
        except Exception:
            pass

    print_success("Media detection re-enabled!")
    print_warning("A restart is REQUIRED for per-user services to be re-created.")
    print_info("After restart: open Spotify, play a song, and media overlays should work.")
    mark_applied("windows", "media_detection_fixer", True)


def firewall_fixer():
    """Fix Windows Firewall (BFE service)."""
    print_header("FIREWALL FIXER")
    print_info("Re-enabling Windows Firewall...")

    commands = [
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\BFE" /v "Start" /t REG_DWORD /d 2 /f',
        ["sc", "config", "BFE", "start=auto"],
        ["sc", "config", "MpsSvc", "start=auto"],
        ["sc", "config", "WdNisSvc", "start=demand"],
    ]
    for cmd in commands:
        try:
            if isinstance(cmd, list):
                subprocess.run(cmd, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
            else:
                subprocess.run(cmd, shell=True, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    for svc in ["BFE", "MpsSvc"]:
        try:
            subprocess.run(["net", "start", svc], capture_output=True, timeout=30, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    print_success("Windows Firewall re-enabled!")
    print_warning("A restart is recommended.")
    mark_applied("windows", "firewall_fixer", True)


def core_isolation_fixer():
    """Re-enable Core Isolation / Virtualization Based Security."""
    print_header("CORE ISOLATION FIXER")
    print_info("Re-enabling Core Isolation (VBS/HVCI)...")
    print_info("This restores Windows Security's memory integrity protection.")

    reg_commands = [
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\DeviceGuard\\Scenarios\\HypervisorEnforcedCodeIntegrity" /v "Enabled" /t REG_DWORD /d 1 /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\DeviceGuard" /v "EnableVirtualizationBasedSecurity" /t REG_DWORD /d 1 /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\DeviceGuard" /v "RequirePlatformSecurityFeatures" /t REG_DWORD /d 1 /f',
    ]
    for cmd in reg_commands:
        try:
            subprocess.run(cmd, shell=True, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    print_success("Core Isolation re-enabled!")
    print_warning("A restart is required. Enable it in Windows Security > Device Security.")
    mark_applied("windows", "core_isolation_fixer", True)


def text_input_fixer():
    """Fix text input (ctfmon, touch keyboard, emoji picker, voice typing)."""
    print_header("TEXT INPUT FIXER")
    print_info("Fixing text input (ctfmon, touch keyboard, emoji picker)...")

    # Check if ctfmon.exe exists and is running
    try:
        result = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq ctfmon.exe"],
            capture_output=True, text=True, timeout=5
, creationflags=_CREATE_NO_WINDOW)
        if "ctfmon.exe" not in result.stdout:
            # Try to start it
            ctfmon_path = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "ctfmon.exe")
            if os.path.exists(ctfmon_path):
                subprocess.Popen(ctfmon_path, creationflags=_CREATE_NO_WINDOW)
                print_success("Started ctfmon.exe")
            else:
                print_warning("ctfmon.exe not found - file may have been renamed/deleted")
        else:
            print_success("ctfmon.exe is already running")
    except Exception:
        pass

    # Re-register text input components
    commands = [
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run" /v "ctfmon" /t REG_SZ /d "\\"C:\\Windows\\System32\\ctfmon.exe\\"" /f',
    ]
    for cmd in commands:
        try:
            subprocess.run(cmd, shell=True, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    # Re-register TextInputHost if needed
    try:
        input_app = os.path.join(
            os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WindowsApps",
            "MicrosoftWindows.Client.CBS_cw5n1h2txyewy", "TextInputHost.exe"
        )
        if os.path.exists(input_app):
            print_success("TextInputHost.exe found")
        else:
            print_warning("TextInputHost.exe not found - touch keyboard/emoji may not work")
    except Exception:
        pass

    print_success("Text input fix applied!")
    print_warning("If text input is still broken, check: Settings > Time & Language > Language")
    mark_applied("windows", "text_input_fixer", True)


def visual_effects_fixer():
    """Restore visual effects and animations."""
    print_header("VISUAL EFFECTS FIXER")
    print_info("Restoring Windows visual effects and animations...")

    reg_commands = [
        'reg add "HKCU\\Control Panel\\Desktop" /v "DragFullWindows" /t REG_SZ /d "1" /f',
        'reg add "HKCU\\Control Panel\\Desktop\\WindowMetrics" /v "MinAnimate" /t REG_SZ /d "1" /f',
        'reg add "HKCU\\Software\\Microsoft\\Windows\\DWM" /v "EnableAeroPeek" /t REG_DWORD /d 1 /f',
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced" /v "ListviewAlphaSelect" /t REG_DWORD /d 1 /f',
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced" /v "ListviewShadow" /t REG_DWORD /d 1 /f',
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced" /v "TaskbarAnimations" /t REG_DWORD /d 1 /f',
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\VisualEffects" /v "VisualFXSetting" /t REG_DWORD /d 0 /f',
        'reg add "HKCU\\Software\\Microsoft\\Windows\\DWM" /v "Composition" /t REG_DWORD /d 1 /f',
        'reg add "HKCU\\Software\\Microsoft\\Windows\\DWM" /v "EnableTransparency" /t REG_DWORD /d 1 /f',
    ]
    for cmd in reg_commands:
        try:
            subprocess.run(cmd, shell=True, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    print_success("Visual effects restored!")
    print_warning("A restart or Explorer restart is recommended.")
    mark_applied("windows", "visual_effects_fixer", True)


def nvidia_services_fixer():
    """Re-enable Nvidia services (Control Panel, App, ShadowPlay)."""
    print_header("NVIDIA SERVICES FIXER")
    print_info("Re-enabling Nvidia services (Control Panel, App, ShadowPlay)...")

    commands = [
        ["sc", "config", "NVDisplay.ContainerLocalSystem", "start=auto"],
        ["sc", "config", "NvContainerLocalSystem", "start=auto"],
    ]
    for cmd in commands:
        try:
            subprocess.run(cmd, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    for svc in ["NVDisplay.ContainerLocalSystem", "NvContainerLocalSystem"]:
        try:
            subprocess.run(["net", "start", svc], capture_output=True, timeout=30, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    print_success("Nvidia services re-enabled!")
    mark_applied("windows", "nvidia_services_fixer", True)


def xbox_game_services_fixer():
    """Fix Xbox Game Services (Game Bar, Game Pass games, Minecraft Bedrock)."""
    print_header("XBOX GAME SERVICES FIXER")
    print_info("Re-enabling Xbox Game Services...")

    commands = [
        ["sc", "config", "XblAuthManager", "start=demand"],
        ["sc", "config", "XblGameSave", "start=demand"],
        ["sc", "config", "XboxGipSvc", "start=demand"],
        ["sc", "config", "XboxNetApiSvc", "start=demand"],
        ["sc", "config", "BcastDVRUserService", "start=demand"],
        ["sc", "config", "GameInputSvc", "start=demand"],
    ]
    for cmd in commands:
        try:
            subprocess.run(cmd, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    # Reinstall Gaming Services
    try:
        subprocess.run(
            ['powershell', '-Command',
             'Get-AppxPackage -AllUsers Microsoft.GamingServices | ForEach {Add-AppxPackage -DisableDevelopmentMode -Register "$($_.InstallLocation)\\AppXManifest.xml"}'],
            capture_output=True, timeout=60
, creationflags=_CREATE_NO_WINDOW)
    except Exception:
        pass

    print_success("Xbox Game Services re-enabled!")
    print_warning("If Game Pass games still won't launch, restart your PC.")
    mark_applied("windows", "xbox_game_services_fixer", True)


def smart_app_control_fixer():
    """Re-enable Smart App Control."""
    print_header("SMART APP CONTROL FIXER")
    print_info("Re-enabling Smart App Control...")

    try:
        subprocess.run(
            ['reg', 'add', r'HKLM\SYSTEM\CurrentControlSet\Control\CI\Policy',
             '/v', 'VerifiedAndReputablePolicyState', '/t', 'REG_DWORD', '/d', '1', '/f'],
            capture_output=True, timeout=10
, creationflags=_CREATE_NO_WINDOW)
        print_success("Smart App Control re-enabled!")
        print_warning("A restart is required. Enable it in Windows Security > App & Browser Control.")
    except Exception as e:
        print_error(f"Error: {e}")
    mark_applied("windows", "smart_app_control_fixer", True)


def windhawk_media_fixer():
    """Fix Windhawk Dynamic Island / media overlays (one-click comprehensive fix).

    What this does:
    - Fixes ALL disabled per-user services (the root cause from Oneclick optimizer)
    - Re-enables GSMTC media detection pipeline
    - Fixes background app permissions
    - Re-registers media WinRT components
    - Restores Microsoft Store functionality
    - Re-enables Windhawk startup
    - Restarts all relevant services

    When to use:
    - If Windhawk Dynamic Island doesn't show Spotify/media
    - If media overlays in the taskbar are broken
    - If the Oneclick optimizer broke media detection
    - If Microsoft Store shows error 0x80070422
    - If Windows Media Player won't open

    A restart is REQUIRED after running this fixer.
    """
    print_header("WINDHAWK MEDIA FIXER")
    print_info("One-click fix for Dynamic Island / media overlays.")
    print_info("Fixes everything the Oneclick optimizer broke for media detection.")
    print()

    # === STEP 1: Fix ALL disabled per-user services ===
    print_info("[1/6] Fixing disabled per-user services...")
    per_user_templates = [
        "DevicesFlowUserSvc", "DeviceAssociationBrokerSvc", "ConsentUxUserSvc",
        "AarSvc", "CloudBackupRestoreSvc", "CredentialEnrollmentManagerUserSvc",
        "DevicePickerUserSvc", "MessagingService", "NPSMSvc", "OneSyncSvc",
        "P9RdrService", "PenService", "PimIndexMaintenanceSvc", "UnistoreSvc",
        "UserDataSvc", "webthreatdefusersvc", "CDPUserSvc", "WpnUserService",
        "cbdhsvc", "CaptureService", "BluetoothUserService", "BcastDVRUserService",
        "PrintWorkflowUserSvc",
    ]

    fixed_count = 0
    for svc_name in per_user_templates:
        reg_path = f"HKLM\\SYSTEM\\CurrentControlSet\\Services\\{svc_name}"
        try:
            result = subprocess.run(
                ["reg", "query", reg_path, "/v", "Start"],
                capture_output=True, text=True, timeout=5
, creationflags=_CREATE_NO_WINDOW)
            if result.returncode == 0 and "0x4" in result.stdout:
                subprocess.run(
                    ["reg", "add", reg_path, "/v", "Start", "/t", "REG_DWORD", "/d", "3", "/f"],
                    capture_output=True, timeout=5
, creationflags=_CREATE_NO_WINDOW)
                fixed_count += 1
        except Exception:
            pass

    # Fix per-user instances (e.g. DevicesFlowUserSvc_dc3e5)
    try:
        import winreg
        services_key = winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SYSTEM\CurrentControlSet\Services",
            0, winreg.KEY_READ
        )
        i = 0
        while True:
            try:
                subkey_name = winreg.EnumKey(services_key, i)
                if "_" in subkey_name:
                    parts = subkey_name.split("_")
                    suffix = parts[-1]
                    if suffix.isalnum() and len(suffix) == 5:
                        template = "_".join(parts[:-1])
                        if template in per_user_templates:
                            reg_path = f"HKLM\\SYSTEM\\CurrentControlSet\\Services\\{subkey_name}"
                            try:
                                result = subprocess.run(
                                    ["reg", "query", reg_path, "/v", "Start"],
                                    capture_output=True, text=True, timeout=5
, creationflags=_CREATE_NO_WINDOW)
                                if result.returncode == 0 and "0x4" in result.stdout:
                                    subprocess.run(
                                        ["reg", "add", reg_path, "/v", "Start", "/t", "REG_DWORD", "/d", "3", "/f"],
                                        capture_output=True, timeout=5
, creationflags=_CREATE_NO_WINDOW)
                                    fixed_count += 1
                            except Exception:
                                pass
                i += 1
            except OSError:
                break
        winreg.CloseKey(services_key)
    except Exception:
        pass

    if fixed_count > 0:
        print_success(f"  Fixed {fixed_count} disabled services")
    else:
        print_info("  All services already enabled")

    # === STEP 2: Enable GSMTC services ===
    print_info("[2/6] Enabling GSMTC services...")
    svc_commands = [
        ["sc", "config", "CDPSvc", "start=demand"],
        ["sc", "config", "CDPUserSvc", "start=demand"],
        ["sc", "config", "WpnService", "start=auto"],
        ["sc", "config", "WpnUserService", "start=demand"],
        ["sc", "config", "TokenBroker", "start=demand"],
        ["sc", "config", "Themes", "start=auto"],
        ["sc", "config", "FontCache", "start=auto"],
        ["sc", "config", "Audiosrv", "start=auto"],
        ["sc", "config", "AudioEndpointBuilder", "start=auto"],
        ["sc", "config", "BFE", "start=auto"],
        ["sc", "config", "EventSystem", "start=auto"],
        ["sc", "config", "SENS", "start=auto"],
        ["sc", "config", "CryptSvc", "start=auto"],
        ["sc", "config", "BrokerInfrastructure", "start=auto"],
        ["sc", "config", "SystemEventsBroker", "start=auto"],
        ["sc", "config", "TimeBrokerSvc", "start=auto"],
        ["sc", "config", "DcomLaunch", "start=auto"],
        ["sc", "config", "RpcSs", "start=auto"],
        ["sc", "config", "ClipSVC", "start=demand"],
        ["sc", "config", "AppXSvc", "start=demand"],
        ["sc", "config", "InstallService", "start=demand"],
        ["sc", "config", "Schedule", "start=auto"],
        ["sc", "config", "DPS", "start=auto"],
    ]
    for cmd in svc_commands:
        try:
            subprocess.run(cmd, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass
    print_success("  Services configured")

    # === STEP 3: Fix registry ===
    print_info("[3/6] Fixing registry...")
    reg_commands = [
        'reg delete "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\BackgroundAccessApplications" /v "GlobalUserDisabled" /f',
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\BackgroundAccessApplications" /v "GlobalUserDisabled" /t REG_DWORD /d 0 /f',
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\PushNotifications" /v "ToastEnabled" /t REG_DWORD /d 1 /f',
        'reg add "HKCU\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager" /v "SilentInstalledAppsEnabled" /t REG_DWORD /d 1 /f',
        'reg delete "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\AppPrivacy" /v "LetAppsRunInBackground" /f',
    ]
    for cmd in reg_commands:
        try:
            subprocess.run(cmd, shell=True, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass
    print_success("  Registry fixed")

    # === STEP 4: Un-block background app permissions ===
    print_info("[4/6] Un-blocking background apps...")
    try:
        import winreg
        baa_path = r"Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications"
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, baa_path, 0, winreg.KEY_ALL_ACCESS)
        i = 0
        unblocked = 0
        while True:
            try:
                subkey_name = winreg.EnumKey(key, i)
                subkey = winreg.OpenKey(key, subkey_name, 0, winreg.KEY_ALL_ACCESS)
                try:
                    winreg.DeleteValue(subkey, "UserDisabled")
                    unblocked += 1
                except FileNotFoundError:
                    pass
                winreg.CloseKey(subkey)
                i += 1
            except OSError:
                break
        winreg.CloseKey(key)
        if unblocked > 0:
            print_success(f"  Un-blocked {unblocked} apps")
        else:
            print_info("  No apps were blocked")
    except Exception:
        pass

    # === STEP 5: Start services ===
    print_info("[5/6] Starting services...")
    for svc in ["BFE", "EventSystem", "SENS", "CryptSvc", "DPS", "CDPSvc",
                 "CDPUserSvc", "WpnService", "WpnUserService", "TokenBroker",
                 "Themes", "FontCache", "Schedule", "Audiosrv", "AudioEndpointBuilder",
                 "ClipSVC", "AppXSvc", "InstallService", "BrokerInfrastructure",
                 "SystemEventsBroker", "TimeBrokerSvc", "DcomLaunch", "RpcSs"]:
        try:
            subprocess.run(["net", "start", svc], capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass
    print_success("  Services started")

    # === STEP 6: Re-enable Windhawk startup + re-register media ===
    print_info("[6/6] Restoring Windhawk and media components...")

    # Re-enable Windhawk startup
    windhawk_path = r"C:\Program Files\Windhawk\windhawk.exe"
    if os.path.exists(windhawk_path):
        try:
            subprocess.run(
                ["reg", "add", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run",
                 "/v", "Windhawk", "/t", "REG_SZ", "/d", f'"{windhawk_path}"', "/f"],
                capture_output=True, timeout=10
, creationflags=_CREATE_NO_WINDOW)
            subprocess.run(
                ["reg", "add", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run",
                 "/v", "Windhawk", "/t", "REG_BINARY", "/d", "0200000000000000", "/f"],
                capture_output=True, timeout=10
, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    # Re-register media WinRT DLLs
    system_root = os.environ.get("SystemRoot", r"C:\Windows")
    media_dlls = [
        os.path.join(system_root, "System32", "Windows.Media.dll"),
        os.path.join(system_root, "System32", "Windows.Media.MediaControl.dll"),
    ]
    for dll in media_dlls:
        if os.path.exists(dll):
            try:
                subprocess.run(["regsvr32", "/s", dll], capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
            except Exception:
                pass

    # Re-register media AppX packages (ZuneMusic, etc.)
    try:
        subprocess.run(
            ['powershell', '-Command',
             'Get-AppxPackage -AllUsers *ZuneMusic* | ForEach {Add-AppxPackage -DisableDevelopmentMode -Register "$($_.InstallLocation)\\AppXManifest.xml"}'],
            capture_output=True, timeout=60
, creationflags=_CREATE_NO_WINDOW)
    except Exception:
        pass

    # Restart RuntimeBroker
    try:
        subprocess.run(["taskkill", "/F", "/IM", "RuntimeBroker.exe"], capture_output=True, timeout=5, creationflags=_CREATE_NO_WINDOW)
    except Exception:
        pass

    print()
    print_success("Windhawk Media Fix COMPLETE!")
    print()
    print_warning("A restart is REQUIRED for per-user services to be re-created.")
    print_info("After restart:")
    print_info("  1. Open Spotify and play a song")
    print_info("  2. The Dynamic Island should detect it")
    print_info("  3. If Media Player won't open, install it from Microsoft Store")
    mark_applied("windows", "windhawk_media_fixer", True)


# ============================================================================
# JOURNAL-BACKED REPAIR & UNDO
# ============================================================================
def network_repair_deep():
    """Restore the adapter/device services aggressive optimizers break.

    Targets the actual root causes of 'VPN won't connect' and dead WiFi:
    NetSetupSvc (adapter enumeration), DeviceInstall/DsmSvc (driver installs),
    WiFi radio stack, and the RAS/VPN service family. Every change is
    journaled, so this fixer itself can be undone via Undo All Changes.
    """
    print_header("NETWORK REPAIR (DEEP)")
    print_info("Restoring network adapter + device installation services...")
    print_info("Fixes: VPN adapters broken, Get-NetAdapter errors, dead WiFi")
    print()

    steps = [
        # (service, start_type, delayed) - Windows 10/11 defaults
        ("NetSetupSvc", "demand", None),      # Network Setup Service (CRITICAL)
        ("Netman", "demand", None),           # Network Connections
        ("netprofm", "demand", None),         # Network List Service
        ("DeviceInstall", "demand", None),    # Device Install Service (CRITICAL)
        ("DsmSvc", "demand", None),           # Device Setup Manager
        ("WlanSvc", "auto", None),            # WLAN AutoConfig (WiFi)
        ("RmSvc", "auto", None),              # Radio Management (WiFi radio)
        ("Wcmsvc", "auto", None),             # Windows Connection Manager
        ("TapiSrv", "demand", None),          # Telephony (RAS dependency)
        ("RasMan", "demand", None),           # Remote Access Connection Manager
        ("RasAuto", "demand", None),
        ("SstpSvc", "demand", None),
        ("IKEEXT", "demand", None),
        ("PolicyAgent", "demand", None),
        ("Eaphost", "demand", None),
        ("CertPropSvc", "demand", None),
        ("dot3svc", "demand", None),          # Wired AutoConfig
        ("WFDSConMgrSvc", "demand", None),    # Wi-Fi Direct
        ("wlpasvc", "demand", None),          # WPA3/Hotspot
        ("wcncsvc", "demand", None),          # Windows Connect Now
        ("LanmanWorkstation", "auto", None),  # SMB client
        ("LanmanServer", "auto", None),       # SMB server
        ("NlaSvc", "auto", None),
        ("BFE", "auto", None),
        ("Dhcp", "auto", None),
        ("Dnscache", "auto", None),
    ]
    fixed = []
    for svc, start_type, delayed in steps:
        res = journal.set_service_start("network_repair", svc, start_type, delayed=delayed)
        status = "SUCCESS" if res["ok"] else "ERROR"
        print_status(res["message"], status)
        if res["ok"]:
            fixed.append(svc)

    print()
    print_info("Starting critical services...")
    for svc in ["NetSetupSvc", "DeviceInstall", "Netman", "WlanSvc", "RmSvc", "RasMan"]:
        res = journal.start_service_now("network_repair", svc)
        if res["ok"]:
            print_status(res["message"], "SUCCESS" if res["changed"] else "INFO")

    print()
    print_info("Verifying adapter enumeration...")
    verify = subprocess.run(
        ["powershell", "-Command",
         "(Get-NetAdapter | Measure-Object).Count"],
        capture_output=True, text=True, timeout=30, creationflags=_CREATE_NO_WINDOW,
    )
    if verify.returncode == 0 and verify.stdout.strip().isdigit():
        print_success(f"Get-NetAdapter works again ({verify.stdout.strip()} adapter(s) found)")
    else:
        print_warning("Get-NetAdapter still failing - a restart is required for full repair")

    print()
    print_success(f"Network repair applied to {len(fixed)} services (all journaled/reversible).")
    print_info("Restart recommended. VPN/WiFi should work after restart.")
    mark_applied("windows", "network_repair_deep", True)


def undo_all_changes():
    """Revert every journaled IRIUN change back to its original value."""
    print_header("UNDO ALL CHANGES")

    summary = journal.journal_summary()
    if summary["total"] == 0:
        print_info("The journal is empty - nothing to undo.")
        return

    print_info(f"{summary['total']} reversible change(s) recorded:")
    for cat, n in sorted(summary["by_category"].items()):
        print(f"    {cat}: {n}")
    print()
    print_info("This restores the ORIGINAL value of every change IRIUN made")
    print_info("since journaling was enabled (services, registry, files, tasks).")

    confirm = input(f"\n  {Colors.BRIGHT_YELLOW}Undo everything? (y/n): {Colors.RESET}").strip().lower()
    if confirm != "y":
        print_info("Cancelled.")
        return

    report = journal.revert_all()

    if report["restored"]:
        print()
        print_info("Restored:")
        for line in report["restored"]:
            print(f"    {Colors.BRIGHT_GREEN}✓{Colors.RESET} {line}")
    if report["failed"]:
        print()
        print_warning("Failed (may need admin or restart):")
        for line in report["failed"]:
            print(f"    {Colors.BRIGHT_RED}✗{Colors.RESET} {line}")

    print()
    print_success(f"Done: {len(report['restored'])} restored, {len(report['failed'])} failed.")
    if report["failed"]:
        print_info("Run this again after a restart if failures persist.")
    else:
        print_info("A restart is recommended so all restored values take effect.")


# ============================================================================
# FIXERS MENU DEFINITION
# ============================================================================
def gpu_settings_fixer():
    """Revert all GPU optimizer changes back to defaults."""
    print_header("GPU SETTINGS FIXER")
    print_info("Reverting all GPU optimizer changes...")
    report = journal.revert_all(categories=["gpu"])
    for line in report["restored"]:
        print_success(line)
    for line in report["failed"]:
        print_error(line)
    if report["restored"]:
        print_success(f"{len(report['restored'])} GPU change(s) reverted")
    else:
        print_info("No GPU changes to revert")
    print_warning("A restart is recommended for all changes to take effect")
    mark_applied("windows", "gpu_settings_fixer", True)


def timer_resolution_fixer():
    """Restore default Windows timer resolution."""
    print_header("TIMER RESOLUTION FIXER")
    print_info("Restoring default Windows timer resolution...")
    try:
        subprocess.run(
            ['reg', 'delete', r'HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\kernel',
             '/v', 'GlobalTimerResolutionRequests', '/f'],
            capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW,
        )
        print_success("Timer resolution restored to default")
        print_warning("A restart is required")
    except Exception as e:
        print_error(f"Error: {e}")
    mark_applied("windows", "timer_resolution_fixer", True)


def power_plan_fixer():
    """Restore Balanced power plan and re-enable sleep/hibernate."""
    print_header("POWER PLAN FIXER")
    print_info("Restoring Balanced power plan and sleep settings...")

    # Switch to Balanced
    try:
        subprocess.run(
            ["powercfg", "/setactive", BALANCED_GUID],
            capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW,
        )
        print_success("Switched to Balanced power plan")
    except Exception:
        print_warning("Could not switch power plan")

    # Re-enable sleep
    sleep_cmds = [
        "powercfg /hibernate on",
        "powercfg /change standby-timeout-ac 30",
        "powercfg /change standby-timeout-dc 15",
        "powercfg /change monitor-timeout-ac 15",
        "powercfg /change monitor-timeout-dc 10",
    ]
    for cmd in sleep_cmds:
        try:
            subprocess.run(cmd, shell=True, capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass

    # Re-enable power throttling (default Windows behavior)
    try:
        subprocess.run(
            ['reg', 'delete', r'HKLM\SYSTEM\CurrentControlSet\Control\Power\PowerThrottling',
             '/v', 'PowerThrottlingOff', '/f'],
            capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW,
        )
    except Exception:
        pass

    print_success("Power plan restored to Balanced with default sleep settings")
    print_warning("A restart is recommended")
    mark_applied("windows", "power_plan_fixer", True)


def mpo_fixer():
    """Re-enable Multi-Plane Overlays (MPO) if GPU optimizer disabled them."""
    print_header("MPO FIXER")
    print_info("Re-enabling Multi-Plane Overlays (MPO)...")
    try:
        subprocess.run(
            ['reg', 'delete', r'HKLM\SOFTWARE\Microsoft\Windows\Dwm',
             '/v', 'OverlayTestMode', '/f'],
            capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW,
        )
        print_success("MPO re-enabled (OverlayTestMode removed)")
        print_warning("A restart is required")
    except Exception:
        print_info("MPO was not disabled (no change needed)")
    mark_applied("windows", "mpo_fixer", True)


FIXERS = [
    # (name, function, description, warning)
    # --- Journal-based undo / deep repair (TOP - always available) ---
    ("Undo All Changes", undo_all_changes, "Revert EVERYTHING IRIUN changed back to original values (journal-based)", None),
    ("Network Repair (Deep)", network_repair_deep, "Restores adapter/device services (fixes VPN adapters + dead WiFi at the root)", "Restart required"),
    # --- GPU Fixers (NEW) ---
    ("GPU Settings Fixer", gpu_settings_fixer, "Revert all GPU optimizer changes (HAGS, MSI mode, etc.)", "Restart recommended"),
    ("Timer Resolution Fixer", timer_resolution_fixer, "Restore default Windows timer resolution", "Restart required"),
    ("Power Plan Fixer", power_plan_fixer, "Restore Balanced plan + re-enable sleep/hibernate", "Restart recommended"),
    ("MPO Fixer", mpo_fixer, "Re-enable Multi-Plane Overlays (fixes display issues)", "Restart required"),
    # --- Windhawk / Media (TOP - most requested) ---
    ("Windhawk Media Fixer", windhawk_media_fixer, "One-click fix for Dynamic Island / media overlays", "Restart required"),
    ("Media Detection Fixer", media_detection_fixer, "Fixes Now Playing, media overlays (GSMTC)", "Restart required"),
    ("Microsoft Store Fixer", microsoft_store_fixer, "Fixes Store error 0x80070422", "Restart recommended"),
    # --- Network & Connectivity ---
    ("VPN Fixer", vpn_fixer, "Fixes VPN broken by optimizer (IKEv2/L2TP/WireGuard/OpenVPN)", "Restart required"),
    ("TAP Conflict Fixer", tap_conflict_fixer, "Fixes 'another app preventing VPN' (OpenVPN vs ProtonVPN)", None),
    ("WiFi Fixer", wifi_fixer, "Re-enables WiFi services and drivers", None),
    ("Bluetooth Fixer", bluetooth_fixer, "Re-enables Bluetooth services", None),
    ("IPv6 Fixer", ipv6_fixer, "Re-enables IPv6 networking", None),
    ("Network Connectivity Fixer", network_connectivity_fixer, "Fixes 'No Internet' when connected", None),
    ("Firewall Fixer", firewall_fixer, "Re-enables Windows Firewall (BFE)", None),
    # --- Windows Features ---
    ("Windows Security Fixer", windows_security_fixer, "Resets Windows Defender policies", None),
    ("Core Isolation Fixer", core_isolation_fixer, "Re-enables VBS/Core Isolation", None),
    ("Smart App Control Fixer", smart_app_control_fixer, "Re-enables Smart App Control", None),
    ("Task Scheduler Fixer", task_scheduler_fixer, "Fixes NVIDIA installer error 0xE4000040", None),
    ("Windows Update Fixer", windows_update_fixer, "Re-enables Windows Update services", None),
    ("UAC Enabler", uac_enabler, "Re-enables User Account Control", None),
    ("UAC Disabler", uac_disabler, "Disables User Account Control", "Reduces security"),
    # --- Apps & UI ---
    ("Clipboard Fixer", clipboard_fixer, "Fixes clipboard history (Win+V)", None),
    ("Notifications Fixer", notifications_fixer, "Fixes Action Center (Win+A) and toasts", None),
    ("Windows Search Fixer", windows_search_fixer, "Fixes Start Menu and File Explorer search", None),
    ("Start Menu Fixer", start_menu_fixer, "Fixes Start Menu if broken", None),
    ("Text Input Fixer", text_input_fixer, "Fixes ctfmon, touch keyboard, emoji picker", None),
    ("Visual Effects Fixer", visual_effects_fixer, "Restores Windows animations and effects", None),
    ("Background Apps Fixer", background_apps_fixer, "Re-enables background apps (needed for many features)", None),
    ("Explorer Restart", explorer_restart, "Restarts Windows Explorer", None),
    # --- Media ---
    ("Game Bar Fixer", game_bar_fixer, "Re-enables Xbox Game Bar (Win+G)", None),
    ("Xbox Game Services Fixer", xbox_game_services_fixer, "Fixes Game Pass, Xbox app, Minecraft", None),
    # --- Store & Installers ---
    ("Windows Installer Enabler", windows_installer_enabler, "Re-enables .msi installer support", None),
    ("Windows Installer Disabler", windows_installer_disabler, "Disables .msi installer support", "Prevents installing many programs"),
    ("TrustedInstaller Enabler", trusted_installer_enabler, "Re-enables Windows Update support", None),
    ("TrustedInstaller Disabler", trusted_installer_disabler, "Disables Windows Update support", "Prevents Windows Update"),
    ("Software Protection Enabler", software_protection_enabler, "Re-enables Windows Activation", None),
    # --- Hardware & GPU ---
    ("Nvidia Container Enabler", nvidia_container_enabler, "Re-enables Nvidia Control Panel/App", None),
    ("Nvidia Container Disabler", nvidia_container_disabler, "Disables Nvidia Control Panel/App", "Breaks Nvidia features"),
    ("Nvidia Services Fixer", nvidia_services_fixer, "Re-enables Nvidia background services", None),
    ("AMD Bloat Remover", amd_bloat_remover, "Disables AMD bloatware services", None),
    ("Print Spooler Fixer", print_spooler_fixer, "Re-enables printing (Print Spooler)", None),
    # --- Power ---
    ("Sleep Fixer", sleep_fixer, "Re-enables sleep and hibernate", None),
    ("GameMode Disabler", gamemode_disabler, "Disables Windows Game Mode", None),
    ("GameMode Enabler", gamemode_enabler, "Re-enables Windows Game Mode", None),
    ("Xbox Service Enabler", xbox_service_enabler, "Re-enables Xbox + reinstalls MS packages", "Reinstalls all Microsoft packages"),
    ("Power Plan Cleanup", cleanup_duplicate_power_plans, "Remove duplicate power plans", None),
    # --- Startup ---
    ("Enable Startup Game Optimizer", enable_startup_game_optimizer, "Auto-start Iriun with Game Optimizer on boot", None),
    ("Disable Startup Game Optimizer", disable_startup_game_optimizer, "Remove Iriun from Windows startup", None),
]


# ============================================================================
# MODULES LIST
# ============================================================================
MODULES = [
    ("Process Monitor", process_monitor),
    ("Registry Cleaner", registry_cleaner),
    ("Startup Manager", startup_manager),
    ("System Health", system_health),
    ("Memory Optimizer", memory_optimizer),
    ("Aggressive Optimizer", aggressive_optimizer),
    ("Game Optimizer", game_optimizer),
    ("Windows Tweaks", windows_tweaks),
    ("Roblox Optimizer", roblox_optimizer),
    ("Discord Optimizer", discord_optimizer),
    ("GPU Optimizer", gpu_optimizer),
    ("Rotating IP", ip_rotator),
    ("MAC Address Changer", mac_changer),
    ("Public IP Changer", public_ip_changer),
]


# ============================================================================
# QUICK OPTIMIZE
# ============================================================================
def quick_optimize():
    """Run quick optimization with animated progress."""
    print_header("QUICK OPTIMIZE")
    
    progress = ProgressPrinter(9)
    
    print(f"\n  {Colors.DIM}Starting quick optimization...{Colors.RESET}\n")
    
    progress.print_progress("Cleaning temp files")
    delete_temp_folder()
    
    progress.print_progress("Setting power plan")
    set_power_plan()
    
    progress.print_progress("Deleting empty folders")
    for directory in target_directories:
        delete_empty_folders(directory)
    
    progress.print_progress("Closing unnecessary processes")
    close_unnecessary_tabs(processes_to_close)
    
    progress.print_progress("SSD optimization check")
    
    progress.print_progress("Checking TRIM support")
    check_trimming()
    
    progress.print_progress("Checking AHCI mode")
    check_ahci_mode()
    
    progress.print_progress("Checking defragmentation")
    check_defragmentation()
    
    progress.print_progress("Complete!")

    print(f"\n  {Colors.BRIGHT_GREEN}{Colors.BOLD}✓ Quick optimization complete!{Colors.RESET}\n")
    mark_applied("windows", "quick_optimize", True)


# ============================================================================
# GAME OPTIMIZER WITH POWER PLAN SWITCHING
# ============================================================================
_game_optimizer_process = None


def game_optimize_with_power_plan():
    """Run game optimizer in background with automatic power plan switching."""
    global _original_power_plan, _game_optimizer_process

    # Save current power plan
    _original_power_plan = get_current_power_plan()
    print_info(f"Saved original power plan: {_original_power_plan[:8]}...")

    # Switch to Ultimate Performance
    print_info("Switching to Ultimate Performance power plan...")
    try:
        subprocess.run(["powercfg", "/setactive", ULTIMATE_PERFORMANCE_GUID], capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        print_success("Switched to Ultimate Performance")
    except Exception:
        try:
            subprocess.run(["powercfg", "/duplicatescheme", ULTIMATE_PERFORMANCE_GUID], capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
            subprocess.run(["powercfg", "/setactive", ULTIMATE_PERFORMANCE_GUID], capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
            print_success("Created and switched to Ultimate Performance")
        except Exception:
            print_warning("Could not switch power plan")

    # Launch game optimizer in background
    print_info("Starting Game Optimizer in background...")
    print_success("Game Optimizer is now RUNNING in the background!")
    print_info("It will automatically optimize when you launch a fullscreen game.")
    print_info("You can continue using the main menu.")
    print()

    # Track that game optimizer is running
    mark_applied("windows", "game_optimizer_running", True)

    # Launch in a separate process
    if getattr(sys, 'frozen', False):
        script_path = sys.executable
    else:
        script_path = os.path.abspath(__file__)
    try:
        _game_optimizer_process = subprocess.Popen(
            [sys.executable, "-c", f"""
import sys
sys.path.insert(0, r'{os.path.dirname(script_path)}')
from modules.game_optimizer import monitor_games
monitor_games(use_power_plan=True, hidden=False)
"""],
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except Exception as e:
        print_error(f"Failed to start Game Optimizer: {e}")


def stop_game_optimizer():
    """Stop the background game optimizer."""
    global _game_optimizer_process

    if _game_optimizer_process:
        try:
            _game_optimizer_process.terminate()
            _game_optimizer_process = None
            print_success("Game Optimizer stopped")
        except Exception:
            pass

    # Restore power plan
    if _original_power_plan:
        print_info("Restoring original power plan...")
        try:
            subprocess.run(["powercfg", "/setactive", _original_power_plan], capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
            print_success("Restored original power plan")
        except Exception:
            print_warning("Could not restore power plan - switching to Balanced")
            subprocess.run(["powercfg", "/setactive", BALANCED_GUID], capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)

    # Update tracking
    mark_applied("windows", "game_optimizer_running", False)


# ============================================================================
# RUN ALL
# ============================================================================
def run_all():
    """Run all optimization features."""
    clear_screen()
    print_header("RUN ALL OPTIMIZATIONS")
    
    total_steps = len(MODULES) + 1
    current_step = 0
    
    print(f"  {Colors.DIM}Running {total_steps} optimization modules...{Colors.RESET}\n")
    
    current_step += 1
    print(f"  {Colors.BRIGHT_CYAN}[{current_step}/{total_steps}]{Colors.RESET} Quick Optimize...")
    try:
        quick_optimize()
    except Exception as e:
        print_error(f"Error in Quick Optimize: {e}")
    
    for name, module in MODULES:
        current_step += 1
        print(f"\n  {Colors.BRIGHT_CYAN}[{current_step}/{total_steps}]{Colors.RESET} {name}...")
        try:
            if hasattr(module, 'run_all'):
                module.run_all()
            else:
                print_info(f"  Skipping {name} (requires interactive input)")
        except Exception as e:
            print_error(f"Error in {name}: {e}")
    
    print(f"\n  {Colors.BRIGHT_GREEN}{Colors.BOLD}✓ All optimizations complete!{Colors.RESET}\n")
    mark_applied("windows", "run_all", True)


# ============================================================================
# RUN EVERYTHING
# ============================================================================
def run_everything():
    """Run ALL optimizations including aggressive ones."""
    clear_screen()
    print_header("RUN EVERYTHING")
    print_warning("This will run all optimizations including aggressive system changes.")
    print_info("A system restore point is recommended.")
    
    confirm = input(f"\n  {Colors.BRIGHT_YELLOW}Continue? (y/n): {Colors.RESET}").strip().lower()
    if confirm != 'y':
        print_info("Cancelled.")
        return
    
    print(f"\n  {Colors.BRIGHT_CYAN}[Quick Optimize]{Colors.RESET}")
    try:
        quick_optimize()
    except Exception as e:
        print_error(f"Error in Quick Optimize: {e}")
    
    total_steps = len(MODULES) + 1
    current_step = 1
    
    for name, module in MODULES:
        current_step += 1
        print(f"\n  {Colors.BRIGHT_CYAN}[{current_step}/{total_steps}]{Colors.RESET} {name}...")
        try:
            if hasattr(module, 'run_all'):
                module.run_all()
            else:
                module.run()
        except Exception as e:
            print_error(f"Error in {name}: {e}")
    
    print(f"\n  {Colors.BRIGHT_GREEN}{Colors.BOLD}✓ EVERYTHING complete!{Colors.RESET}\n")


# ============================================================================
# SHOW MENU
# ============================================================================
def _get_indicator(category, key, applied_text="DONE", not_applied_text=""):
    """Get a status indicator for a menu item."""
    if is_applied(category, key):
        return f" {Colors.BRIGHT_GREEN}[{applied_text}]{Colors.RESET}"
    return ""


def show_menu():
    """Display the main menu with status indicators."""
    print(MENU_BANNER)

    # Quick Optimize with indicator
    quick_done = is_applied("windows", "quick_optimize")
    quick_indicator = f" {Colors.BRIGHT_GREEN}[DONE]{Colors.RESET}" if quick_done else ""
    print(f"  {Colors.BRIGHT_GREEN}{Colors.BOLD}[1]{Colors.RESET} {Colors.BRIGHT_WHITE}Quick Optimize{Colors.RESET} {Colors.DIM}(temp files, power plan, processes){Colors.RESET}{quick_indicator}")

    # Module options with indicators
    descriptions = {
        "Process Monitor": "View and manage running processes",
        "Registry Cleaner": "Clean invalid registry entries",
        "Startup Manager": "Manage startup programs",
        "System Health": "Check system health status",
        "Memory Optimizer": "Optimize RAM usage",
        "Aggressive Optimizer": "Maximum performance tweaks",
        "Game Optimizer": "Auto-optimize for games + power plan",
        "Windows Tweaks": "Oneclick-style Windows optimization",
        "Roblox Optimizer": "Performance flags & optimizations for Roblox",
        "Discord Optimizer": "Cache, priority, overlay, gaming mode",
        "Rotating IP": "Change local IP on every restart",
        "MAC Address Changer": "Spoof MAC address (like Technitium)",
        "Public IP Changer": "Change public IP (browsers/games) via WARP",
    }

    # Game optimizer background indicator
    game_running = is_applied("windows", "game_optimizer_running")

    for i, (name, _) in enumerate(MODULES, start=2):
        desc = descriptions.get(name, "")
        indicator = ""
        if name == "Game Optimizer" and game_running:
            indicator = f" {Colors.BRIGHT_GREEN}[RUNNING]{Colors.RESET}"
        elif name == "Roblox Optimizer" and is_applied("roblox", "preset_anti_stutter"):
            indicator = f" {Colors.BRIGHT_GREEN}[CONFIGURED]{Colors.RESET}"
        elif name == "Discord Optimizer" and is_applied("discord", "gaming_mode"):
            indicator = f" {Colors.BRIGHT_GREEN}[GAMING MODE]{Colors.RESET}"
        print(f"  {Colors.BRIGHT_CYAN}{Colors.BOLD}[{i}]{Colors.RESET} {Colors.BRIGHT_WHITE}{name}{Colors.RESET} {Colors.DIM}({desc}){Colors.RESET}{indicator}")

    # Special options
    idx = len(MODULES) + 2
    run_all_done = is_applied("windows", "run_all")
    run_all_indicator = f" {Colors.BRIGHT_GREEN}[DONE]{Colors.RESET}" if run_all_done else ""
    print(f"\n  {Colors.BRIGHT_YELLOW}{Colors.BOLD}[{idx}]{Colors.RESET} {Colors.BRIGHT_WHITE}Run All Optimizations{Colors.RESET} {Colors.DIM}(all modules){Colors.RESET}{run_all_indicator}")
    idx += 1
    print(f"  {Colors.BRIGHT_MAGENTA}{Colors.BOLD}[{idx}]{Colors.RESET} {Colors.BRIGHT_WHITE}Run EVERYTHING{Colors.RESET} {Colors.DIM}(all modules + aggressive){Colors.RESET}")
    idx += 1
    print(f"  {Colors.BRIGHT_BLUE}{Colors.BOLD}[{idx}]{Colors.RESET} {Colors.BRIGHT_WHITE}Import Power Plan{Colors.RESET} {Colors.DIM}(Iriun Ultimate Performance){Colors.RESET}")
    idx += 1

    # Fixers submenu
    fixers_applied = sum(1 for name, _, _, _ in FIXERS if is_applied("windows", name.lower().replace(" ", "_")))
    fixers_indicator = f" {Colors.BRIGHT_GREEN}[{fixers_applied}/{len(FIXERS)}]{Colors.RESET}" if fixers_applied > 0 else ""
    print(f"\n  {Colors.BRIGHT_WHITE}{Colors.BOLD}[{idx}]{Colors.RESET} {Colors.BRIGHT_WHITE}Fixers{Colors.RESET} {Colors.DIM}(WiFi, Bluetooth, UAC, Power Plan, etc.){Colors.RESET}{fixers_indicator}")
    idx += 1
    print(f"  {Colors.BRIGHT_GREEN}{Colors.BOLD}[{idx}]{Colors.RESET} {Colors.BRIGHT_WHITE}Check for Updates{Colors.RESET} {Colors.DIM}(auto-updater){Colors.RESET}")

    print(f"\n  {Colors.BRIGHT_RED}{Colors.BOLD}[0]{Colors.RESET} {Colors.BRIGHT_WHITE}Exit{Colors.RESET}")
    print(f"\n{SEPARATOR}")


def show_fixers_menu():
    """Display the fixers submenu with indicators."""
    clear_screen()
    print(f"\n{Colors.BRIGHT_CYAN}{Colors.BOLD}")
    print("  ╔══════════════════════════════════════════════════════════════╗")
    print("  ║                        FIXERS                              ║")
    print("  ╚══════════════════════════════════════════════════════════════╝")
    print(f"{Colors.RESET}")

    for i, (name, func, desc, warning) in enumerate(FIXERS, 1):
        # Check if this fixer has been applied
        key = name.lower().replace(" ", "_")
        applied = is_applied("windows", key)
        indicator = f" {Colors.BRIGHT_GREEN}[DONE]{Colors.RESET}" if applied else ""
        warning_icon = f" {Colors.BRIGHT_YELLOW}⚠{Colors.RESET}" if warning else ""
        print(f"  {Colors.BRIGHT_GREEN}{Colors.BOLD}[{i:2}]{Colors.RESET} {Colors.BRIGHT_WHITE}{name}{Colors.RESET} {Colors.DIM}({desc}){Colors.RESET}{indicator}{warning_icon}")

    print(f"\n  {Colors.BRIGHT_RED}{Colors.BOLD}[0]{Colors.RESET} {Colors.BRIGHT_WHITE}Back to Main Menu{Colors.RESET}")
    print(f"\n{SEPARATOR}")


# ============================================================================
# MAIN
# ============================================================================
def main():
    """Main entry point."""
    enable_ansi_colors()
    
    # Parse command line arguments
    args = sys.argv[1:]
    startup_mode = "--startup" in args
    game_optimize_mode = "--game-optimize" in args
    
    # Check for admin privileges
    if not is_admin():
        if startup_mode:
            # In startup mode, try to get admin silently
            try:
                if getattr(sys, 'frozen', False):
                    script_path = sys.executable
                else:
                    script_path = os.path.abspath(__file__)
                ctypes.windll.shell32.ShellExecuteW(
                    None, "runas", sys.executable, f'"{script_path}" --startup --game-optimize', None, 0
                )
            except Exception:
                pass
            sys.exit(0)
        else:
            # Show banner first, then request admin
            try:
                print(BANNER)
            except Exception:
                pass
            request_admin()
            return
    
    # Startup mode - run silently in background
    if startup_mode and game_optimize_mode:
        # Run game optimizer silently
        try:
            # Save current power plan
            _original_power_plan = get_current_power_plan()
            
            # Switch to Ultimate Performance
            subprocess.run(["powercfg", "/setactive", ULTIMATE_PERFORMANCE_GUID], capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
            
            # Run game optimizer in monitor mode
            game_optimizer.monitor_games(use_power_plan=True, hidden=True)
        except Exception:
            pass
        return


    # Normal interactive mode
    clear_screen()

    # Show banner with animation
    print(BANNER)
    animate_text("  Initializing Iriun...", Colors.BRIGHT_CYAN, 0.02)
    time.sleep(0.5)

    # First-time system scan
    from modules.state_tracker import is_first_run, first_run_scan
    if is_first_run():
        clear_screen()
        print(BANNER)
        first_run_scan()
        input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

    # Check for updates on startup
    try:
        from updater import check_for_update, get_current_version
        current_ver = get_current_version()
        update = check_for_update()
        if update:
            clear_screen()
            print(BANNER)
            print_header("UPDATE AVAILABLE")
            print_success(f"Current version: {current_ver}")
            print_success(f"New version: {update['version']}")
            if update.get("notes"):
                print_info("Release notes:")
                for line in update["notes"].split("\n")[:5]:
                    if line.strip():
                        print(f"    {Colors.DIM}{line.strip()}{Colors.RESET}")
            print()
            choice = input(f"  {Colors.BRIGHT_GREEN}Download and install update now? (y/n): {Colors.RESET}").strip().lower()
            if choice == 'y':
                from updater import run_update_check
                run_update_check(auto=False)
            else:
                print_info("Skipped. You can update later from the menu.")
                time.sleep(1)
    except Exception:
        pass  # Silently skip if update check fails (no internet, etc.)

    while True:
        try:
            clear_screen()
            show_menu()
            choice = input(f"  {Colors.BRIGHT_CYAN}Select an option: {Colors.RESET}").strip()
        except (EOFError, KeyboardInterrupt):
            clear_screen()
            print(f"\n  {Colors.BRIGHT_GREEN}Goodbye!{Colors.RESET}\n")
            break
        except Exception as e:
            print_error(f"Menu error: {e}")
            time.sleep(1)
            continue

        try:
            if choice == "0":
                clear_screen()
                print(f"\n  {Colors.BRIGHT_GREEN}Goodbye!{Colors.RESET}\n")
                break
            elif choice == "1":
                clear_screen()
                quick_optimize()
                input(f"\n  {Colors.DIM}Press Enter to continue...{Colors.RESET}")
            elif choice.isdigit() and 2 <= int(choice) <= len(MODULES) + 1:
                index = int(choice) - 2
                name, module = MODULES[index]
                clear_screen()

                # Special handling for game optimizer - add power plan switching
                if name == "Game Optimizer":
                    game_optimize_with_power_plan()
                else:
                    print_header(name)
                    module.run()

                input(f"\n  {Colors.DIM}Press Enter to continue...{Colors.RESET}")
            elif choice == str(len(MODULES) + 2):
                clear_screen()
                run_all()
                input(f"\n  {Colors.DIM}Press Enter to continue...{Colors.RESET}")
            elif choice == str(len(MODULES) + 3):
                clear_screen()
                run_everything()
                input(f"\n  {Colors.DIM}Press Enter to continue...{Colors.RESET}")
            elif choice == str(len(MODULES) + 4):
                clear_screen()
                import_power_plan()
                input(f"\n  {Colors.DIM}Press Enter to continue...{Colors.RESET}")
            elif choice == str(len(MODULES) + 5):
                # Fixers submenu
                while True:
                    try:
                        show_fixers_menu()
                        fixer_choice = input(f"  {Colors.BRIGHT_CYAN}Select a fixer: {Colors.RESET}").strip()
                    except (EOFError, KeyboardInterrupt):
                        break
                    except Exception as e:
                        print_error(f"Menu error: {e}")
                        time.sleep(1)
                        continue

                    if fixer_choice == "0":
                        break
                    elif fixer_choice.isdigit() and 1 <= int(fixer_choice) <= len(FIXERS):
                        idx = int(fixer_choice) - 1
                        name, func, desc, warning = FIXERS[idx]
                        clear_screen()
                        try:
                            func()
                        except Exception as e:
                            print_error(f"Fixer error: {e}")
                        input(f"\n  {Colors.DIM}Press Enter to continue...{Colors.RESET}")
                    else:
                        print_error("Invalid option!")
                        time.sleep(0.8)
            elif choice == str(len(MODULES) + 6):
                # Check for updates
                clear_screen()
                try:
                    from updater import run_update_check
                    run_update_check(auto=False)
                except Exception as e:
                    print_error(f"Update check failed: {e}")
                input(f"\n  {Colors.DIM}Press Enter to continue...{Colors.RESET}")
            else:
                print_error("Invalid option!")
                time.sleep(0.8)
        except (EOFError, KeyboardInterrupt):
            clear_screen()
            print(f"\n  {Colors.BRIGHT_GREEN}Goodbye!{Colors.RESET}\n")
            break
        except Exception as e:
            print_error(f"Error: {e}")
            input(f"\n  {Colors.DIM}Press Enter to continue...{Colors.RESET}")


if __name__ == "__main__":
    # --injector flag: run as background injector instead of optimizer UI
    if "--injector" in sys.argv:
        from modules.singleton import check_injector_singleton
        ok, singleton_mutex = check_injector_singleton()
        if not ok:
            sys.exit(0)
        import roblox_injector
        roblox_injector.main(skip_singleton=True)
        sys.exit(0)

    # Singleton check — prevent multiple optimizer instances
    from modules.singleton import check_optimizer_singleton
    ok, singleton_mutex = check_optimizer_singleton()
    if not ok:
        print(f"\n  {Colors.BRIGHT_YELLOW}IRIUN is already running!{Colors.RESET}")
        print(f"  {Colors.DIM}Close the existing window before opening a new one.{Colors.RESET}")
        input(f"\n  {Colors.DIM}Press Enter to exit...{Colors.RESET}")
        sys.exit(0)

    try:
        main()
    except Exception as e:
        # Catch any unhandled exceptions to prevent silent crash
        print(f"\n  {Colors.BRIGHT_RED}ERROR: {e}{Colors.RESET}")
        print(f"  {Colors.BRIGHT_RED}Please report this error.{Colors.RESET}")
        import traceback
        traceback.print_exc()
        input(f"\n  {Colors.DIM}Press Enter to exit...{Colors.RESET}")
    finally:
        if singleton_mutex:
            singleton_mutex.release()
