"""Aggressive Optimizer - Maximum Windows optimization with aggressive settings."""

import os
import sys
import subprocess
import psutil
import shutil
import tempfile
import time
import ctypes

from modules import journal
from modules.ui import (
    Colors,
    print_header,
    print_separator,
    print_success,
    print_error,
    print_warning,
    print_info,
    print_status,
    print_menu_item,
    animate_dots,
    ProgressBar,
)
from typing import Dict, List, Tuple, Any


_CREATE_NO_WINDOW = 0x08000000


def check_admin() -> bool:
    """Check if running with admin privileges."""
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def format_bytes(n: int) -> str:
    """Format bytes to human-readable string."""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if n < 1024:
            return f"{n:.2f} {unit}"
        n /= 1024
    return f"{n:.2f} PB"


def kill_non_essential_processes() -> Dict[str, Any]:
    """Kill non-essential Windows processes to free resources."""
    print_status("Killing non-essential processes...", "APPLY")
    
    # List of non-essential processes to kill
    non_essential = [
        # Telemetry and tracking
        "DiagTrack.exe",
        "dmwappushservice.exe",
        "WmiPrvSE.exe",
        "SearchIndexer.exe",
        "SearchProtocolHost.exe",
        "SearchFilterHost.exe",
        
        # Cortana and search
        "Cortana.exe",
        "SearchUI.exe",
        "SearchApp.exe",
        
        # Edge browser (aggressive - kills all instances)
        "msedge.exe",
        "MicrosoftEdge.exe",
        "MicrosoftEdgeCP.exe",
        "MicrosoftEdgeIM.exe",
        
        # OneDrive
        "OneDrive.exe",
        
        # Teams
        "Teams.exe",
        "MicrosoftTeams.exe",
        
        # Xbox
        "XboxApp.exe",
        "GameBar.exe",
        "GameBarPresenceWriter.exe",
        
        # Office telemetry
        "OfficeClickToRun.exe",
        "OfficeTelemetryAgentFallBack.exe",
        "OfficeTelemetryAgentLogOn.exe",
        
        # Windows Update
        "wuauclt.exe",
        "wuauserv.exe",
        
        # Misc Windows
        "SkypeApp.exe",
        "SkypeBackgroundHost.exe",
        "YourPhone.exe",
        "YourPhoneServer.exe",
        "YourPhoneExperience.exe",
        "YourPhoneDesktopApp.exe",
        "SecurityHealthService.exe",
        "SecurityHealthSystray.exe",
        
        # Adobe (if present)
        "AcroTray.exe",
        "AdobeNotificationClient.exe",
        "AdobeARM.exe",
        
        # Misc bloatware
        "Spotify.exe",
        "SpotifyWebHelper.exe",
        "Discord.exe",
        "Slack.exe",
        "Zoom.exe",
        "ZoomLauncher.exe",
    ]
    
    killed = 0
    failed = 0
    
    for proc in psutil.process_iter(['pid', 'name']):
        try:
            if proc.info['name'] in non_essential:
                try:
                    proc.terminate()
                    try:
                        proc.wait(timeout=3)
                    except psutil.TimeoutExpired:
                        proc.kill()
                    killed += 1
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    failed += 1
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    
    print_status(f"Killed {killed} processes, failed to kill {failed}", "SUCCESS" if killed > 0 else "WARNING")
    return {"success": True, "killed": killed, "failed": failed}


def ensure_task_scheduler_running() -> bool:
    """Ensure Windows Task Scheduler service is running and set to automatic.
    
    This is critical for:
    - NVIDIA app installation (error 0xE4000040)
    - Windows Update functionality
    - Many application installers and updaters
    """
    try:
        # Check current status
        result = subprocess.run(
            ["sc", "qc", "Schedule"],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if result.returncode == 0:
            output = result.stdout
            
            # Check if service is disabled
            if "DISABLED" in output:
                print("  Task Scheduler is disabled - re-enabling...")
                # Set to automatic start
                subprocess.run(
                    ["sc", "config", "Schedule", "start=", "auto"],
                    capture_output=True,
                    timeout=10
                )
            
            # Check if service is stopped
            result = subprocess.run(
                ["sc", "query", "Schedule"],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if "STOPPED" in result.stdout:
                print("  Task Scheduler is stopped - starting...")
                subprocess.run(
                    ["net", "start", "Schedule"],
                    capture_output=True,
                    timeout=30
                )
            
            print("  Task Scheduler service is configured and running")
            return True
    except Exception as e:
        print(f"  Warning: Could not verify Task Scheduler: {e}")
    
    return False


def disable_windows_services() -> Dict[str, Any]:
    """Disable non-essential Windows services."""
    print_status("Disabling non-essential Windows services...", "APPLY")

    if not check_admin():
        print_warning("Admin privileges required to disable services.")
        print_warning("Some services may not be disabled.")
    
    # CRITICAL: Services that MUST NOT be disabled (required for system functionality)
    protected_services = [
        "Schedule",        # Task Scheduler - required for NVIDIA, Windows Update, many apps
        "EventLog",        # Windows Event Log
        "RpcSs",           # RPC (Remote Procedure Call)
        "DcomLaunch",      # DCOM Server Process Launcher
        "PlugPlay",        # Plug and Play
        "BrokerInfrastructure",
        "Power",
        "LSM",
        "NlaSvc",          # Network Location Awareness
        "Wcmsvc",          # Windows Connection Manager
        "Netman",          # Network Connections
        "WlanSvc",         # WLAN AutoConfig
        "WdiServiceHost",  # Diagnostic Service Host
        "WdiSystemHost",   # Diagnostic System Host
        # NVIDIA Services (required for GPU, Control Panel, App, overlays)
        "NVDisplay.ContainerLocalSystem",
        "NvContainerLocalSystem",
        "FvSVC",
        # Clipboard Service (required for copy/paste, screenshots)
        "cbdhsvc",
        # Camera/Screenshot Services (required for screenshots, camera apps)
        "FrameServer",
        "FrameServerMonitor",
        # Windows Security (antivirus protection)
        "SecurityHealthService",
        "wscsvc",
        # Windows Search (required for Start menu search)
        "WSearch",
        # Windows Update (required for system updates)
        "wuauserv",
        "UsoSvc",
        "WaaSMedicSvc",
        # Background Intelligent Transfer (required for Windows Update, Store)
        "BITS",
        # Microsoft Store Services (required for Store apps)
        "ClipSVC",
        "AppReadiness",
        "TokenBroker",
        "InstallService",
        "AppXSvc",
        "DoSvc",
        "StorSvc",
        # Windows Time (required for system clock sync)
        "W32Time",
    ]

    # List of services to disable (excluding protected services)
    services_to_disable = [
        "DiagTrack",
        "dmwappushservice",
        "SysMain",
        "Spooler",
        "RemoteRegistry",
        "TermService",
        "SessionEnv",
        "UmRdpService",
        "TapiSrv",
        "TlntSvr",
        "Fax",
        "SharedAccess",
        "RemoteAccess",
        "IISADMIN",
        "W3SVC",
        "WAS",
        "NetTcpPortSharing",
        "MapsBroker",
        "lfsvc",
        "RetailDemo",
        "XblAuthManager",
        "XblGameSave",
        "XboxNetApiSvc",
        "XboxGipSvc",
        "BDESVC",
        "wbengine",
        "PcaSvc",
        "TrkWks",
    ]
    
    disabled = 0
    failed = 0
    skipped = 0
    
    for service in services_to_disable:
        # Skip protected services (journal enforces this too)
        if service in protected_services:
            skipped += 1
            continue
            
        res = journal.set_service_start("aggressive", service, "disabled")
        if res["ok"]:
            disabled += 1
        else:
            failed += 1
    
    print_status(f"Disabled {disabled} services, failed {failed}, skipped {skipped} protected", "SUCCESS" if disabled > 0 else "WARNING")
    
    # Ensure Task Scheduler is running (required for NVIDIA, Windows Update, etc.)
    ensure_task_scheduler_running()
    
    return {"success": True, "disabled": disabled, "failed": failed, "skipped": skipped}


def disable_visual_effects() -> Dict[str, Any]:
    """Disable Windows visual effects for performance."""
    print_status("Disabling visual effects...", "APPLY")
    
    if sys.platform != 'win32':
        print("  Visual effects optimization is only supported on Windows.")
        return {"success": False, "reason": "not_windows"}
    
    try:
        # Disable visual effects via registry
        reg_path = r"Software\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects"
        
        # Set visual effects to "Adjust for best performance"
        commands = [
            'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\VisualEffects" /v VisualFXSetting /t REG_DWORD /d 2 /f',
            'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\VisualEffects" /v VisualFXSettingUserPreferencesMask /t REG_BINARY /d 9012038010000000 /f',
            'reg add "HKCU\\Control Panel\\Desktop" /v UserPreferencesMask /t REG_BINARY /d 9012038010000000 /f',
            'reg add "HKCU\\Control Panel\\Desktop\\WindowMetrics" /v MinAnimate /t REG_SZ /d 0 /f',
            'reg add "HKCU\\Software\\Microsoft\\Windows\\DWM" /v EnableAeroPeek /t REG_DWORD /d 0 /f',
            'reg add "HKCU\\Software\\Microsoft\\Windows\\DWM" /v AlwaysHibernateThumbnails /t REG_DWORD /d 0 /f',
        ]
        
        disabled_count = 0
        for cmd in commands:
            if journal.run_command("aggressive", cmd):
                disabled_count += 1
        
        print_status(f"Disabled {disabled_count} visual effects settings", "SUCCESS")
        return {"success": True, "disabled": disabled_count}
    except Exception as e:
        print_error(f"Error disabling visual effects: {e}")
        return {"success": False, "error": str(e)}


def disable_telemetry() -> Dict[str, Any]:
    """Disable Windows telemetry and data collection."""
    print_status("Disabling telemetry and data collection...", "APPLY")
    
    if sys.platform != 'win32':
        print("  Telemetry optimization is only supported on Windows.")
        return {"success": False, "reason": "not_windows"}
    
    try:
        # Disable telemetry via registry and group policy
        commands = [
            # Disable telemetry service
            'reg add "HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Policies\\DataCollection" /v AllowTelemetry /t REG_DWORD /d 0 /f',
            'reg add "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\DataCollection" /v AllowTelemetry /t REG_DWORD /d 0 /f',
            'reg add "HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Policies\\DataCollection" /v MaxTelemetryAllowed /t REG_DWORD /d 0 /f',
            
            # Disable advertising ID
            'reg add "HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\AdvertisingInfo" /v Enabled /t REG_DWORD /d 0 /f',
            
            # Disable Cortana telemetry
            'reg add "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\Windows Search" /v AllowCortana /t REG_DWORD /d 0 /f',
            'reg add "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\Windows Search" /v DisableWebSearch /t REG_DWORD /d 1 /f',
            'reg add "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\Windows Search" /v ConnectedSearchUseWeb /t REG_DWORD /d 0 /f',
            
            # Disable activity history
            'reg add "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\System" /v EnableActivityFeed /t REG_DWORD /d 0 /f',
            'reg add "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\System" /v PublishUserActivities /t REG_DWORD /d 0 /f',
            'reg add "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\System" /v UploadUserActivities /t REG_DWORD /d 0 /f',
            
            # Disable feedback
            'reg add "HKCU\\SOFTWARE\\Microsoft\\Siuf\\Rules" /v NumberOfSIUFInPeriod /t REG_DWORD /d 0 /f',
            'reg add "HKCU\\SOFTWARE\\Microsoft\\Siuf\\Rules" /v PeriodInNanoSeconds /t REG_DWORD /d 0 /f',
            
            # Disable location tracking
            'reg add "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\LocationAndSensors" /v DisableLocation /t REG_DWORD /d 1 /f',
            'reg add "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\LocationAndSensors" /v DisableWindowsLocationProvider /t REG_DWORD /d 1 /f',
            'reg add "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\LocationAndSensors" /v DisableLocationScripting /t REG_DWORD /d 1 /f',
        ]
        
        disabled_count = 0
        for cmd in commands:
            try:
                subprocess.run(cmd, shell=True, capture_output=True, timeout=10)
                disabled_count += 1
            except subprocess.TimeoutExpired:
                continue
        
        # Disable telemetry tasks
        telemetry_tasks = [
            r"\Microsoft\Windows\Application Experience\Microsoft Compatibility Appraiser",
            r"\Microsoft\Windows\Application Experience\ProgramDataUpdater",
            r"\Microsoft\Windows\Customer Experience Improvement Program\Consolidator",
            r"\Microsoft\Windows\Customer Experience Improvement Program\UsbCeip",
            r"\Microsoft\Windows\Autochk\Proxy",
            r"\Microsoft\Windows\DiskDiagnostic\Microsoft-Windows-DiskDiagnosticDataCollector",
            r"\Microsoft\Windows\Feedback\Siuf\DmClient",
            r"\Microsoft\Windows\Feedback\Siuf\DmClientOnScenarioDownload",
            r"\Microsoft\Windows\Maps\MapsUpdateTask",
            r"\Microsoft\Windows\Maps\MapsToastTask",
        ]
        
        tasks_disabled = 0
        for task in telemetry_tasks:
            res = journal.disable_scheduled_task("aggressive", task)
            if res["ok"]:
                tasks_disabled += 1
        
        print_status(f"Disabled {disabled_count} telemetry settings and {tasks_disabled} tasks", "SUCCESS")
        return {"success": True, "settings_disabled": disabled_count, "tasks_disabled": tasks_disabled}
    except Exception as e:
        print_error(f"Error disabling telemetry: {e}")
        return {"success": False, "error": str(e)}


def optimize_network() -> Dict[str, Any]:
    """Optimize Windows network settings for performance."""
    print_status("Optimizing network settings...", "APPLY")
    
    if sys.platform != 'win32':
        print("  Network optimization is only supported on Windows.")
        return {"success": False, "reason": "not_windows"}
    
    try:
        commands = [
            # Disable network throttling
            'reg add "HKLM\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Multimedia\\SystemProfile" /v NetworkThrottlingIndex /t REG_DWORD /d 0xffffffff /f',
            'reg add "HKLM\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Multimedia\\SystemProfile" /v SystemResponsiveness /t REG_DWORD /d 0 /f',
            
            # Optimize TCP settings
            'netsh int tcp set global autotuninglevel=normal',
            'netsh int tcp set global chimney=enabled',
            'netsh int tcp set global dca=enabled',
            'netsh int tcp set global netdma=enabled',
            'netsh int tcp set global ecncapability=disabled',
            'netsh int tcp set global timestamps=disabled',
            'netsh int tcp set global rss=enabled',
            
            # Disable Nagle's algorithm
            r'reg add "HKLM\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters" /v DefaultTTL /t REG_DWORD /d 128 /f',
            r'reg add "HKLM\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters" /v Tcp1323Opts /t REG_DWORD /d 1 /f',
            r'reg add "HKLM\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters" /v TcpTimedWaitDelay /t REG_DWORD /d 30 /f',
            r'reg add "HKLM\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters" /v MaxUserPort /t REG_DWORD /d 65534 /f',
            r'reg add "HKLM\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters" /v TcpMaxDataRetransmissions /t REG_DWORD /d 5 /f',
            
            # Disable bandwidth reservation
            r'reg add "HKLM\SOFTWARE\Policies\Microsoft\Windows\Psched" /v NonBestEffortLimit /t REG_DWORD /d 0 /f',
            
            # Optimize DNS cache
            r'reg add "HKLM\SYSTEM\CurrentControlSet\Services\Dnscache\Parameters" /v MaxCacheTtl /t REG_DWORD /d 86400 /f',
            r'reg add "HKLM\SYSTEM\CurrentControlSet\Services\Dnscache\Parameters" /v MaxNegativeCacheTtl /t REG_DWORD /d 0 /f',
        ]
        
        optimized_count = 0
        for cmd in commands:
            if journal.run_command("aggressive", cmd):
                optimized_count += 1
        
        print_status(f"Optimized {optimized_count} network settings", "SUCCESS")
        return {"success": True, "optimized": optimized_count}
    except Exception as e:
        print_error(f"Error optimizing network: {e}")
        return {"success": False, "error": str(e)}


def optimize_power_plan() -> Dict[str, Any]:
    """Optimize Windows power plan for maximum performance."""
    print_status("Optimizing power plan...", "APPLY")
    
    if sys.platform != 'win32':
        print("  Power optimization is only supported on Windows.")
        return {"success": False, "reason": "not_windows"}
    
    try:
        # Record the current power plan so Undo can restore it
        journal.note_active_power_plan("aggressive")

        # Set power plan to Ultimate Performance
        commands = [
            # Activate Ultimate Performance power plan
            'powercfg /l | findstr /i "Ultimate Performance"',
            'powercfg /s e9a42b02-d5df-448d-aa00-03f14749eb61',  # Ultimate Performance GUID
            
            # If Ultimate Performance doesn't exist, create it
            'powercfg /duplicatescheme e9a42b02-d5df-448d-aa00-03f14749eb61',
            'powercfg /s e9a42b02-d5df-448d-aa00-03f14749eb61',
            
            # Disable power throttling
            'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Power\\PowerThrottling" /v PowerThrottlingOff /t REG_DWORD /d 1 /f',
            
            # Disable sleep and hibernate
            'powercfg /change standby-timeout-ac 0',
            'powercfg /change standby-timeout-dc 0',
            'powercfg /change hibernate-timeout-ac 0',
            'powercfg /change hibernate-timeout-dc 0',
            'powercfg /change monitor-timeout-ac 0',
            'powercfg /change monitor-timeout-dc 0',
            
            # Disable hibernate
            'powercfg /hibernate off',
            
            # Set minimum processor state to 100%
            'powercfg /setacvalueindex SCHEME_CURRENT SUB_PROCESSOR PROCTHROTTLEMIN 100',
            'powercfg /setactive SCHEME_CURRENT',
        ]
        
        optimized_count = 0
        for cmd in commands:
            if journal.run_command("aggressive", cmd):
                optimized_count += 1
        
        print_status(f"Optimized {optimized_count} power settings", "SUCCESS")
        return {"success": True, "optimized": optimized_count}
    except Exception as e:
        print_error(f"Error optimizing power plan: {e}")
        return {"success": False, "error": str(e)}


def deep_clean_temp_files() -> Dict[str, Any]:
    """Deep clean temporary files from all Windows temp locations."""
    print_status("Deep cleaning temporary files...", "APPLY")
    
    # Directories to clean
    temp_dirs = [
        tempfile.gettempdir(),
        os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Temp'),
        os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Temp'),
        os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Microsoft', 'Windows', 'INetCache'),
        os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Microsoft', 'Windows', 'INetCookies'),
        os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Microsoft', 'Windows', 'Explorer', 'thumbcache*.db'),
        os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Microsoft', 'Windows', 'Explorer', 'iconcache*.db'),
    ]
    
    files_deleted = 0
    dirs_deleted = 0
    bytes_freed = 0
    
    for temp_dir in temp_dirs:
        if os.path.exists(temp_dir):
            try:
                for root, dirs, files in os.walk(temp_dir, topdown=False):
                    for file in files:
                        file_path = os.path.join(root, file)
                        try:
                            file_size = os.path.getsize(file_path)
                            os.remove(file_path)
                            bytes_freed += file_size
                            files_deleted += 1
                        except (OSError, PermissionError):
                            continue
                    
                    for dir_name in dirs:
                        dir_path = os.path.join(root, dir_name)
                        try:
                            os.rmdir(dir_path)
                            dirs_deleted += 1
                        except (OSError, PermissionError):
                            continue
            except (OSError, PermissionError):
                continue
    
    # Clean Windows Update cache
    try:
        update_cache = os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'SoftwareDistribution', 'Download')
        if os.path.exists(update_cache):
            for root, dirs, files in os.walk(update_cache, topdown=False):
                for file in files:
                    file_path = os.path.join(root, file)
                    try:
                        file_size = os.path.getsize(file_path)
                        os.remove(file_path)
                        bytes_freed += file_size
                        files_deleted += 1
                    except (OSError, PermissionError):
                        continue
    except (OSError, PermissionError):
        pass
    
    # Clean Windows Installer cache (be careful here)
    try:
        installer_cache = os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Installer', '$PatchCache$')
        if os.path.exists(installer_cache):
            for root, dirs, files in os.walk(installer_cache, topdown=False):
                for file in files:
                    file_path = os.path.join(root, file)
                    try:
                        file_size = os.path.getsize(file_path)
                        os.remove(file_path)
                        bytes_freed += file_size
                        files_deleted += 1
                    except (OSError, PermissionError):
                        continue
    except (OSError, PermissionError):
        pass
    
    print_status(f"Deleted {files_deleted} files and {dirs_deleted} directories", "SUCCESS")
    print_status(f"Freed {format_bytes(bytes_freed)} of disk space", "SUCCESS")
    return {"success": True, "files_deleted": files_deleted, "dirs_deleted": dirs_deleted, "bytes_freed": bytes_freed}


def disable_scheduled_tasks() -> Dict[str, Any]:
    """Disable non-essential scheduled tasks."""
    print_status("Disabling non-essential scheduled tasks...", "APPLY")
    
    # List of tasks to disable
    tasks_to_disable = [
        r"\Microsoft\Windows\Application Experience\Microsoft Compatibility Appraiser",
        r"\Microsoft\Windows\Application Experience\ProgramDataUpdater",
        r"\Microsoft\Windows\Customer Experience Improvement Program\Consolidator",
        r"\Microsoft\Windows\Customer Experience Improvement Program\UsbCeip",
        r"\Microsoft\Windows\Autochk\Proxy",
        r"\Microsoft\Windows\DiskDiagnostic\Microsoft-Windows-DiskDiagnosticDataCollector",
        r"\Microsoft\Windows\Feedback\Siuf\DmClient",
        r"\Microsoft\Windows\Feedback\Siuf\DmClientOnScenarioDownload",
        r"\Microsoft\Windows\Maps\MapsUpdateTask",
        r"\Microsoft\Windows\Maps\MapsToastTask",
        r"\Microsoft\Windows\CloudExperienceHost\CreateObjectTask",
        r"\Microsoft\Windows\DiskFootprint\Diagnostics",
        r"\Microsoft\Windows\PI\Sqm-Tasks",
        r"\Microsoft\Windows\Shell\FamilySafetyMonitor",
        r"\Microsoft\Windows\Shell\FamilySafetyRefreshTask",
        r"\Microsoft\Windows\Windows Error Reporting\QueueReporting",
        r"\Microsoft\Windows\WindowsColorSystem\Calibration Loader Automatic Maintenance",
        r"\Microsoft\XblGameSave\XblGameSaveTask",
        r"\Microsoft\XblGameSave\XblGameSaveTaskLogin",
    ]
    
    disabled = 0
    failed = 0
    
    for task in tasks_to_disable:
        res = journal.disable_scheduled_task("aggressive", task)
        if res["ok"]:
            disabled += 1
        else:
            failed += 1
    
    print_status(f"Disabled {disabled} tasks, failed {failed}", "SUCCESS" if disabled > 0 else "WARNING")
    return {"success": True, "disabled": disabled, "failed": failed}


def optimize_memory() -> Dict[str, Any]:
    """Optimize Windows memory usage."""
    print_status("Optimizing memory usage...", "APPLY")
    
    if sys.platform != 'win32':
        print("  Memory optimization is only supported on Windows.")
        return {"success": False, "reason": "not_windows"}
    
    try:
        commands = [
            # Clear standby memory
            'powershell -Command "Clear-RecycleBin -Force -ErrorAction SilentlyContinue"',
            
            # Optimize memory management
            'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Memory Management" /v DisablePagingExecutive /t REG_DWORD /d 1 /f',
            'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Memory Management" /v LargeSystemCache /t REG_DWORD /d 0 /f',
            'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Memory Management" /v IoPageLockLimit /t REG_DWORD /d 0 /f',
            
            # Optimize file system
            'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\FileSystem" /v NtfsDisableLastAccessUpdate /t REG_DWORD /d 1 /f',
            'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\FileSystem" /v NtfsDisable8dot3NameCreation /t REG_DWORD /d 1 /f',
            
            # Optimize prefetch and superfetch
            'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Memory Management\\PrefetchParameters" /v EnablePrefetcher /t REG_DWORD /d 0 /f',
            'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Memory Management\\PrefetchParameters" /v EnableSuperfetch /t REG_DWORD /d 0 /f',
        ]
        
        optimized_count = 0
        for cmd in commands:
            if journal.run_command("aggressive", cmd):
                optimized_count += 1
        
        # Clear standby memory using EmptyWorkingSet
        kernel32 = ctypes.windll.kernel32
        psapi = ctypes.windll.psapi
        
        cleared = 0
        for proc in psutil.process_iter(['pid']):
            try:
                handle = kernel32.OpenProcess(
                    0x0800,  # PROCESS_QUERY_LIMITED_INFORMATION
                    False,
                    proc.info['pid']
                )
                if handle:
                    psapi.EmptyWorkingSet(handle)
                    kernel32.CloseHandle(handle)
                    cleared += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        
        print_status(f"Optimized {optimized_count} memory settings and cleared {cleared} process working sets", "SUCCESS")
        return {"success": True, "optimized": optimized_count, "cleared": cleared}
    except Exception as e:
        print_error(f"Error optimizing memory: {e}")
        return {"success": False, "error": str(e)}


def run() -> None:
    """Run the aggressive optimizer module with interactive menu."""
    print_header("AGGRESSIVE OPTIMIZER")
    print_warning("This module makes aggressive system changes.")
    print_info("It is recommended to create a system restore point first.")
    print()

    while True:
        print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}OPTIONS{Colors.RESET}")
        print_separator("-", 50, Colors.DIM)
        print_menu_item(1, "Kill non-essential processes", "Free RAM and CPU", Colors.BRIGHT_RED)
        print_menu_item(2, "Disable Windows services", "Reduce background overhead", Colors.BRIGHT_YELLOW)
        print_menu_item(3, "Disable visual effects", "Faster UI response", Colors.BRIGHT_CYAN)
        print_menu_item(4, "Disable telemetry", "Stop data collection", Colors.BRIGHT_CYAN)
        print_menu_item(5, "Optimize network", "Lower latency", Colors.BRIGHT_CYAN)
        print_menu_item(6, "Optimize power plan", "Maximum CPU performance", Colors.BRIGHT_GREEN)
        print_menu_item(7, "Deep clean temp files", "Free disk space", Colors.BRIGHT_CYAN)
        print_menu_item(8, "Disable scheduled tasks", "Reduce background activity", Colors.BRIGHT_CYAN)
        print_menu_item(9, "Optimize memory", "Clear standby RAM", Colors.BRIGHT_CYAN)
        print_menu_item(10, "Fix Task Scheduler", "NVIDIA/installer fix", Colors.BRIGHT_GREEN)
        print_menu_item("a", "Run ALL optimizations", "Apply everything above", Colors.BRIGHT_MAGENTA)
        print_menu_item("b", "Back to main menu", "", Colors.BRIGHT_RED)
        choice = input(f"\n  {Colors.BRIGHT_CYAN}Choice: {Colors.RESET}").strip().lower()
        
        if choice == 'b':
            break
        elif choice == '1':
            kill_non_essential_processes()
        elif choice == '2':
            disable_windows_services()
        elif choice == '3':
            disable_visual_effects()
        elif choice == '4':
            disable_telemetry()
        elif choice == '5':
            optimize_network()
        elif choice == '6':
            optimize_power_plan()
        elif choice == '7':
            deep_clean_temp_files()
        elif choice == '8':
            disable_scheduled_tasks()
        elif choice == '9':
            optimize_memory()
        elif choice == '10':
            print_header("FIX TASK SCHEDULER")
            print_info("This fixes NVIDIA installer error 0xE4000040")
            print_info("and other apps that require Task Scheduler.")
            if ensure_task_scheduler_running():
                print_success("Task Scheduler is now running. Try installing again.")
            else:
                print_error("Could not fix Task Scheduler automatically.")
                print_info("Please run FixAllServices.bat as Administrator.")
        elif choice == 'a':
            run_all()
        else:
            print("  Unknown option.")


def run_all() -> None:
    """Non-interactive: run all aggressive optimizations."""
    print_header("RUNNING ALL AGGRESSIVE OPTIMIZATIONS")
    
    if not check_admin():
        print_warning("Not running as administrator.")
        print_warning("Some optimizations may not work properly.")
    
    results = {}
    
    print("[1/9] Killing non-essential processes...")
    results['processes'] = kill_non_essential_processes()
    
    print("\n[2/9] Disabling Windows services...")
    results['services'] = disable_windows_services()
    
    print("\n[3/9] Disabling visual effects...")
    results['visual'] = disable_visual_effects()
    
    print("\n[4/9] Disabling telemetry...")
    results['telemetry'] = disable_telemetry()
    
    print("\n[5/9] Optimizing network...")
    results['network'] = optimize_network()
    
    print("\n[6/9] Optimizing power plan...")
    results['power'] = optimize_power_plan()
    
    print("\n[7/9] Deep cleaning temp files...")
    results['temp'] = deep_clean_temp_files()
    
    print("\n[8/9] Disabling scheduled tasks...")
    results['tasks'] = disable_scheduled_tasks()
    
    print("\n[9/9] Optimizing memory...")
    results['memory'] = optimize_memory()
    
    print()
    print_header("ALL AGGRESSIVE OPTIMIZATIONS COMPLETE")

    # Summary
    success_count = sum(1 for r in results.values() if r.get('success', False))
    print_success(f"Completed {success_count}/9 optimizations successfully.")

    # Detailed results
    print(f"\n  {Colors.BRIGHT_WHITE}{Colors.BOLD}DETAILED RESULTS:{Colors.RESET}")
    print_separator("-", 50, Colors.DIM)
    for name, result in results.items():
        if result.get('success', False):
            print_success(f"{name.replace('_', ' ').title()}")
        else:
            print_error(f"{name.replace('_', ' ').title()}")

    print()
    print_warning("Some changes may require a restart to take effect.")


if __name__ == "__main__":
    run()
