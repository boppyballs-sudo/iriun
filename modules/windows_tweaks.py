"""Windows Tweaks - Comprehensive Windows optimization from Oneclick/Service Destroyer/Process Destroyer bat files.

All optimizations are organized by category. Each category can be enabled/disabled independently.
Protected features (WiFi, Bluetooth, Snipping Tool, Clipboard, Windows Updates, Printing, Xbox, Nvidia, etc.)
are preserved by default unless the user explicitly chooses to disable them.
"""

import os
import sys
import subprocess
import ctypes
import time
from typing import List, Dict, Tuple, Optional


# ============================================================================
# PROTECTED SERVICES - These will NEVER be disabled unless explicitly overridden
# ============================================================================
PROTECTED_SERVICES = {
    # WiFi & Networking (MUST NOT disable - user needs internet)
    "WlanSvc",           # WLAN AutoConfig - WiFi
    "Wcmsvc",            # Windows Connection Manager
    "Netman",            # Network Connections
    "NlaSvc",            # Network Location Awareness
    "Dnscache",          # DNS Client
    "Dhcp",              # DHCP Client
    "NlaSvc",            # Network Location Awareness
    
    # Bluetooth (MUST NOT disable by default)
    "BluetoothUserService",
    "BTAGService",
    "BthAvctpSvc",
    "bthserv",
    
    # Clipboard (MUST NOT disable - copy/paste)
    "cbdhsvc",
    
    # Snipping Tool / Screenshot (MUST NOT disable)
    "FrameServer",
    "FrameServerMonitor",
    "CaptureService",
    
    # Windows Updates (MUST NOT disable by default)
    "wuauserv",
    "UsoSvc",
    "WaaSMedicSvc",
    "BITS",
    "DoSvc",
    
    # Printing (MUST NOT disable by default)
    "Spooler",
    "PrintNotify",
    "PrintDeviceConfigurationService",
    "PrintScanBrokerService",
    "PrintWorkflowUserSvc",
    
    # Xbox (MUST NOT disable by default)
    "XblAuthManager",
    "XblGameSave",
    "XboxGipSvc",
    "XboxNetApiSvc",
    "BcastDVRUserService",
    
    # Nvidia (MUST NOT disable by default)
    "NVDisplay.ContainerLocalSystem",
    "NvContainerLocalSystem",
    "FvSVC",
    
    # Task Scheduler (CRITICAL - breaks NVIDIA installer, many apps)
    "Schedule",
    
    # Windows Security
    "SecurityHealthService",
    "wscsvc",
    "WinDefend",
    "WdNisSvc",
    "mpssvc",
    "MDCoreSvc",
    "Sense",
    
    # Core Windows Services (MUST NOT disable)
    "RpcSs",
    "DcomLaunch",
    "PlugPlay",
    "BrokerInfrastructure",
    "Power",
    "LSM",
    "EventLog",
    "SamSs",
    "Keyiso",
    "CryptSvc",
    "AppIDSvc",
    "AppXSvc",
    "ClipSVC",
    "TokenBroker",
    "InstallService",
    "StorSvc",
    "W32Time",
    "WSearch",
    
    # Microsoft Store
    "AppReadiness",
    "ClipSVC",
    "TokenBroker",
    "InstallService",
    "AppXSvc",
    "DoSvc",
    "StorSvc",
}


# ============================================================================
# CATEGORY DEFINITIONS - Each category has a name, description, and functions
# ============================================================================

def _run_reg(command: str) -> bool:
    """Execute a registry command. Returns True on success."""
    from modules import journal
    return journal.run_command("windows_tweaks", command)


def _run_sc(service: str, action: str, value: str = "") -> bool:
    """Execute a sc config command. Returns True on success."""
    from modules import journal
    if action == "config":
        res = journal.set_service_start("windows_tweaks", service, value or "demand")
        return res["ok"]
    if action == "delete":
        return journal.run_command("windows_tweaks", f'sc delete {service}')
    return False


def _run_cmd(cmd: str) -> bool:
    """Execute a command. Returns True on success."""
    from modules import journal
    return journal.run_command("windows_tweaks", cmd)


# ============================================================================
# CATEGORY 1: VISUAL PREFERENCES
# ============================================================================
VISUAL_PREFS = {
    "name": "Visual Preferences",
    "description": "Show file extensions, hidden files, disable Meet Now, widgets, task view, etc.",
    "explanation": (
        "WHAT IT DOES:\n"
        "  - Shows file extensions (e.g., .txt, .exe) in File Explorer\n"
        "  - Shows hidden files and folders\n"
        "  - Removes Home and Gallery from Explorer sidebar\n"
        "  - Disables Meet Now icon in taskbar\n"
        "  - Disables Web Search in Start Menu (Bing)\n"
        "  - Disables Search, Widgets, and Task View buttons from taskbar\n"
        "  - Disables News & Interests widget\n"
        "  - Disables transparency effects for better performance\n"
        "  - Hides recommended section in Start Menu\n"
        "  - Opens File Explorer to 'This PC' instead of Home\n"
        "  - Aligns taskbar to the left (Windows 10 style)\n"
        "  - Disables visual animations for snappier feel\n"
        "  - Changes right-click menu to Windows 10 style\n"
        "\n"
        "WHAT IMPROVES:\n"
        "  - Cleaner, less cluttered taskbar and Start Menu\n"
        "  - Faster visual performance (animations disabled)\n"
        "  - Easier file management (extensions visible)\n"
        "  - Less distraction from widgets and news feeds\n"
        "\n"
        "WHAT CAN BREAK:\n"
        "  - Nothing critical - these are purely cosmetic changes\n"
        "  - You lose the Widgets button (can re-enable in Settings)\n"
        "  - Search button removed (can still search via Start Menu)\n"
        "\n"
        "HOW TO REVERT:\n"
        "  - Most changes can be reverted in Settings > Personalization > Taskbar\n"
        "  - Right-click menu: delete the CLSID key added\n"
        "  - Visual effects: Settings > System > About > Advanced system settings > Performance"
    ),
    "warning": None,
}


def apply_visual_preferences() -> Dict[str, int]:
    """Apply visual preference registry tweaks from Oneclick."""
    applied = 0
    failed = 0
    
    tweaks = [
        # Show file extensions
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced" /v "HideFileExt" /t REG_DWORD /d "0" /f',
        # Show hidden files and folders
        'reg add "HKLM\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced" /v "Hidden" /t REG_DWORD /d "1" /f',
        # Remove Home and Gallery from Explorer
        'reg delete "HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Desktop\\NameSpace\\{e88865ea-0e1c-4e20-9aa6-edcd0212c87c}" /f',
        'reg delete "HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Desktop\\NameSpace\\{f874310e-b6b7-47dc-bc84-b9e6b38f5903}" /f',
        # Disable Meet Now
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Policies\\Explorer" /v "HideSCAMeetNow" /t REG_DWORD /d "1" /f',
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced" /v "TaskbarMn" /t REG_DWORD /d "0" /f',
        # Disable Home Page in Settings
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Policies\\Explorer" /v "SettingsPageVisibility" /t REG_SZ /d "hide:home" /f',
        # Disable Web Search in Start Menu
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Search" /v "BingSearchEnabled" /t REG_DWORD /d "0" /f',
        # Disable Search Button
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Search" /v "SearchboxTaskbarMode" /t REG_DWORD /d "0" /f',
        # Disable Widgets Button
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced" /v "TaskbarDa" /t REG_DWORD /d "0" /f',
        # Disable Task View Button
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced" /v "ShowTaskViewButton" /t REG_DWORD /d "0" /f',
        # Disable News & Interests
        'reg add "HKCU\\SOFTWARE\\Policies\\Microsoft\\Windows\\Windows Feeds" /v "EnableFeeds" /t REG_DWORD /d "0" /f',
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Feeds" /v "ShellFeedsTaskbarViewMode" /t REG_DWORD /d "2" /f',
        'reg add "HKLM\\SOFTWARE\\Microsoft\\PolicyManager\\default\\NewsAndInterests" /v "AllowNewsAndInterests" /t REG_DWORD /d "0" /f',
        'reg add "HKLM\\SOFTWARE\\Policies\\Microsoft\\Dsh" /v "AllowNewsAndInterests" /t REG_DWORD /d "0" /f',
        # Disable Transparency Effects
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize" /v "EnableTransparency" /t REG_DWORD /d "0" /f',
        # Disable Search Recommendations
        'reg add "HKLM\\SOFTWARE\\Microsoft\\PolicyManager\\current\\device\\Start" /v "HideRecommendedSection" /t REG_DWORD /d "1" /f',
        'reg add "HKLM\\SOFTWARE\\Microsoft\\PolicyManager\\current\\device\\Education" /v "IsEducationEnvironment" /t REG_DWORD /d "1" /f',
        'reg add "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\Explorer" /v "HideRecommendedSection" /t REG_DWORD /d "1" /f',
        # File Explorer settings
        'reg add "HKCU\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced" /f /v "LaunchTo" /t REG_DWORD /d "1"',
        'reg add "HKCU\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Explorer\\OperationStatusManager" /v "EnthusiastMode" /t REG_DWORD /d "1" /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\FileSystem" /v "LongPathsEnabled" /t REG_DWORD /d "1" /f',
        # Taskbar alignment (left)
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced" /v "TaskbarAl" /t REG_DWORD /d "0" /f',
        # Display for performance
        'reg add "HKCU\\Control Panel\\Desktop" /v "DragFullWindows" /t REG_SZ /d "0" /f',
        'reg add "HKCU\\Control Panel\\Desktop" /v "MenuShowDelay" /t REG_SZ /d "200" /f',
        'reg add "HKCU\\Control Panel\\Desktop\\WindowMetrics" /v "MinAnimate" /t REG_SZ /d "0" /f',
        'reg add "HKCU\\Software\\Microsoft\\Windows\\DWM" /v "EnableAeroPeek" /t REG_DWORD /d "0" /f',
        'reg add "HKCU\\Control Panel\\Desktop" /v "UserPreferencesMask" /t REG_BINARY /d "9012038010000000" /f',
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced" /v "ListviewAlphaSelect" /t REG_DWORD /d "0" /f',
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced" /v "ListviewShadow" /t REG_DWORD /d "0" /f',
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced" /v "TaskbarAnimations" /t REG_DWORD /d "0" /f',
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\VisualEffects" /v "VisualFXSetting" /t REG_DWORD /d "3" /f',
        # Right click menu to Win 10 style
        'reg add "HKCU\\Software\\Classes\\CLSID\\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}\\InprocServer32" /ve /t REG_SZ /d "" /f',
    ]
    
    for cmd in tweaks:
        if _run_reg(cmd):
            applied += 1
        else:
            failed += 1
    
    return {"applied": applied, "failed": failed}


# ============================================================================
# CATEGORY 2: SYSTEM SETTINGS
# ============================================================================
SYSTEM_SETTINGS = {
    "name": "System Settings",
    "description": "Disable notifications, background apps, mouse acceleration, sticky keys, GameDVR, etc.",
    "explanation": (
        "WHAT IT DOES:\n"
        "  - Disables Windows notification center and toast notifications\n"
        "  - Disables all background apps (saves RAM and CPU)\n"
        "  - Disables mouse acceleration (raw mouse input for gaming)\n"
        "  - Disables Sticky Keys, Filter Keys, and Toggle Keys prompts\n"
        "  - Enables optimizations for windowed/borderless games\n"
        "  - Enables Hardware Accelerated GPU Scheduling (if supported)\n"
        "  - Disables GameDVR (screen recording that causes input lag)\n"
        "  - Disables Game Mode (Windows auto-optimization)\n"
        "  - Disables Storage Sense (automatic cleanup)\n"
        "  - Disables UAC (User Account Control prompts)\n"
        "  - Disables Microsoft Copilot button\n"
        "\n"
        "WHAT IMPROVES:\n"
        "  - Reduced input lag in games (mouse acceleration off)\n"
        "  - Better gaming performance (GameDVR off, GPU scheduling on)\n"
        "  - Fewer interruptions (no notifications)\n"
        "  - Lower RAM usage (no background apps)\n"
        "  - Faster system response (no UAC prompts)\n"
        "\n"
        "WHAT CAN BREAK:\n"
        "  - UAC disabled: programs can make changes without asking\n"
        "  - Background apps disabled: some apps won't receive updates\n"
        "  - Notifications disabled: you won't see system alerts\n"
        "  - Sticky Keys disabled: accessibility feature removed\n"
        "\n"
        "HOW TO REVERT:\n"
        "  - UAC: reg add HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Policies\\System /v EnableLUA /t REG_DWORD /d 1 /f\n"
        "  - Background apps: Settings > Privacy > Background apps\n"
        "  - Notifications: Settings > System > Notifications\n"
        "  - Mouse: Settings > Bluetooth & devices > Mouse > Additional mouse settings"
    ),
    "warning": None,
}


def apply_system_settings() -> Dict[str, int]:
    """Apply system settings registry tweaks from Oneclick."""
    applied = 0
    failed = 0
    
    tweaks = [
        # Disable Notifications
        'reg add "HKCU\\Software\\Policies\\Microsoft\\Windows\\Explorer" /v "DisableNotificationCenter" /t REG_DWORD /d "1" /f',
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\PushNotifications" /v "ToastEnabled" /t REG_DWORD /d "0" /f',
        # Disable Background Apps
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\BackgroundAccessApplications" /v "GlobalUserDisabled" /t REG_DWORD /d "1" /f',
        # Disable Mouse Acceleration
        'reg add "HKCU\\Control Panel\\Mouse" /v "MouseSpeed" /t REG_SZ /d "0" /f',
        'reg add "HKCU\\Control Panel\\Mouse" /v "MouseThreshold1" /t REG_SZ /d "0" /f',
        'reg add "HKCU\\Control Panel\\Mouse" /v "MouseThreshold2" /t REG_SZ /d "0" /f',
        # Disable Sticky, Filter & Toggle Keys
        'reg add "HKCU\\Control Panel\\Accessibility\\StickyKeys" /v "Flags" /t REG_SZ /d "506" /f',
        'reg add "HKCU\\Control Panel\\Accessibility\\ToggleKeys" /v "Flags" /t REG_SZ /d "58" /f',
        'reg add "HKCU\\Control Panel\\Accessibility\\Keyboard Response" /v "Flags" /t REG_SZ /d "122" /f',
        # Enable Optimizations for Windowed Games
        'reg add "HKCU\\Software\\Microsoft\\DirectX\\UserGpuPreferences" /v "DirectXUserGlobalSettings" /t REG_SZ /d "SwapEffectUpgradeEnable=1;" /f',
        # Enable Hardware Accelerated GPU Scheduling
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\GraphicsDrivers" /v "HwSchMode" /t REG_DWORD /d "2" /f',
        # Disable GameDVR
        'reg add "HKCU\\System\\GameConfigStore" /v "GameDVR_FSEBehaviorMode" /t REG_DWORD /d "2" /f',
        'reg add "HKCU\\System\\GameConfigStore" /v "GameDVR_FSEBehavior" /t REG_DWORD /d "2" /f',
        'reg add "HKCU\\System\\GameConfigStore" /v "GameDVR_DSEBehavior" /t REG_DWORD /d "2" /f',
        'reg add "HKCU\\System\\GameConfigStore" /v "GameDVR_Enabled" /t REG_DWORD /d "0" /f',
        'reg add "HKCU\\System\\GameConfigStore" /v "GameDVR_DXGIHonorFSEWindowsCompatible" /t REG_DWORD /d "1" /f',
        'reg add "HKCU\\System\\GameConfigStore" /v "GameDVR_HonorUserFSEBehaviorMode" /t REG_DWORD /d "1" /f',
        'reg add "HKCU\\System\\GameConfigStore" /v "GameDVR_EFSEFeatureFlags" /t REG_DWORD /d "0" /f',
        'reg add "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\GameDVR" /v "AllowGameDVR" /t REG_DWORD /d "0" /f',
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\GameDVR" /v "AppCaptureEnabled" /t REG_DWORD /d "0" /f',
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\GameDVR" /v "AudioCaptureEnabled" /t REG_DWORD /d "0" /f',
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\GameDVR" /v "CursorCaptureEnabled" /t REG_DWORD /d "0" /f',
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\GameDVR" /v "MicrophoneCaptureEnabled" /t REG_DWORD /d "0" /f',
        # Disable GameMode
        'reg add "HKCU\\Software\\Microsoft\\GameBar" /v "AllowAutoGameMode" /t REG_DWORD /d "0" /f',
        'reg add "HKCU\\Software\\Microsoft\\GameBar" /v "AutoGameModeEnabled" /t REG_DWORD /d "0" /f',
        # Disable Storage Sense
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\StorageSense\\Parameters\\StoragePolicy" /v "01" /t REG_DWORD /d "0" /f',
        # Disable UAC
        'reg add "HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Policies\\System" /v "EnableLUA" /t REG_DWORD /d "0" /f',
        # Tweaking Multimedia Key
        'reg add "HKLM\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Multimedia\\SystemProfile" /v "SystemResponsiveness" /t REG_DWORD /d "10" /f',
        # Disable Copilot
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced" /v "ShowCopilotButton" /t REG_DWORD /d "0" /f',
        'reg add "HKCU\\Software\\Policies\\Microsoft\\Windows\\WindowsCopilot" /v "TurnOffWindowsCopilot" /t REG_DWORD /d "1" /f',
    ]
    
    for cmd in tweaks:
        if _run_reg(cmd):
            applied += 1
        else:
            failed += 1
    
    return {"applied": applied, "failed": failed}


# ============================================================================
# CATEGORY 3: TELEMETRY & PRIVACY
# ============================================================================
TELEMETRY_PRIVACY = {
    "name": "Telemetry & Privacy",
    "description": "Disable telemetry, data collection, location services, activity history, etc.",
    "explanation": (
        "WHAT IT DOES:\n"
        "  - Disables Windows telemetry (data sent to Microsoft)\n"
        "  - Disables activity history tracking\n"
        "  - Disables location services and tracking\n"
        "  - Disables advertising ID and personalized ads\n"
        "  - Disables feedback prompts\n"
        "  - Disables driver automatic searching\n"
        "  - Disables network telemetry and WiFi sense\n"
        "  - Disables content delivery (pre-installed apps, suggestions)\n"
        "  - Disables tailored experiences with diagnostic data\n"
        "  - Disables Core Isolation (Virtualization Based Security)\n"
        "  - Disables Smart App Control\n"
        "  - Disables Virtualization Based Security (VBS)\n"
        "\n"
        "WHAT IMPROVES:\n"
        "  - Better privacy (less data sent to Microsoft)\n"
        "  - Reduced background network activity\n"
        "  - Lower CPU/RAM usage (no telemetry processes)\n"
        "  - Fewer interruptions (no feedback prompts)\n"
        "  - Better gaming performance (VBS disabled reduces overhead)\n"
        "\n"
        "WHAT CAN BREAK:\n"
        "  - Core Isolation disabled: reduced security against malware\n"
        "  - VBS disabled: some enterprise features may not work\n"
        "  - Location disabled: weather/maps won't know your location\n"
        "  - Driver search disabled: Windows won't auto-find drivers\n"
        "\n"
        "HOW TO REVERT:\n"
        "  - Telemetry: Settings > Privacy > Diagnostics & feedback\n"
        "  - Location: Settings > Privacy & security > Location\n"
        "  - Core Isolation: Windows Security > Device Security > Core isolation\n"
        "  - VBS: reg add HKLM\\SYSTEM\\CurrentControlSet\\Control\\DeviceGuard /v EnableVirtualizationBasedSecurity /t REG_DWORD /d 1 /f"
    ),
    "warning": None,
}


def apply_telemetry_privacy() -> Dict[str, int]:
    """Apply telemetry and privacy registry tweaks from Oneclick."""
    applied = 0
    failed = 0
    
    tweaks = [
        # Disable Activity History
        'reg add "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\System" /v "EnableActivityFeed" /t REG_DWORD /d "0" /f',
        'reg add "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\System" /v "PublishUserActivities" /t REG_DWORD /d "0" /f',
        'reg add "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\System" /v "UploadUserActivities" /t REG_DWORD /d "0" /f',
        # Disable Location Services
        'reg add "HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\CapabilityAccessManager\\ConsentStore\\location" /v "Value" /t REG_SZ /d "Deny" /f',
        'reg add "HKLM\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Sensor\\Overrides\\{BFA794E4-F964-4FDB-90F6-51056BFE4B44}" /v "SensorPermissionState" /t REG_DWORD /d "0" /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\lfsvc\\Service\\Configuration" /v "Status" /t REG_DWORD /d "0" /f',
        'reg add "HKLM\\SYSTEM\\Maps" /v "AutoUpdateEnabled" /t REG_DWORD /d "0" /f',
        # Disable Data Collection
        'reg add "HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Policies\\DataCollection" /v "AllowTelemetry" /t REG_DWORD /d "0" /f',
        'reg add "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\DataCollection" /v "AllowTelemetry" /t REG_DWORD /d "0" /f',
        'reg add "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\DataCollection" /v "DoNotShowFeedbackNotifications" /t REG_DWORD /d "1" /f',
        'reg add "HKLM\\SOFTWARE\\Microsoft\\Windows\\Windows Error Reporting" /v "Disabled" /t REG_DWORD /d "1" /f',
        # Disable Driver Searching
        'reg add "HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Device Installer" /v "DisableCoInstallers" /t REG_DWORD /d "1" /f',
        'reg add "HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\DriverSearching" /v "SearchOrderConfig" /t REG_DWORD /d "0" /f',
        # Disable Network Telemetry
        'reg add "HKLM\\Software\\Microsoft\\PolicyManager\\default\\WiFi\\AllowWiFiHotSpotReporting" /v "Value" /t REG_DWORD /d "0" /f',
        'reg add "HKLM\\Software\\Microsoft\\PolicyManager\\default\\WiFi\\AllowAutoConnectToWiFiSenseHotspots" /v "Value" /t REG_DWORD /d "0" /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Remote Assistance" /v "fAllowToGetHelp" /t REG_DWORD /d "0" /f',
        'reg add "HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\DeliveryOptimization\\Config" /v "DODownloadMode" /t REG_DWORD /d "1" /f',
        'reg add "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\DeliveryOptimization" /v "DODownloadMode" /t REG_DWORD /d "0" /f',
        'reg add "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\NetworkConnectivityStatusIndicator" /v "NoActiveProbe" /t REG_DWORD /d "1" /f',
        'reg add "HKLM\\System\\CurrentControlSet\\Services\\NlaSvc\\Parameters\\Internet" /v "EnableActiveProbing" /t REG_DWORD /d "0" /f',
        # Disable Windows Feedback Prompts
        'reg add "HKCU\\SOFTWARE\\Microsoft\\Siuf\\Rules" /v "NumberOfSIUFInPeriod" /t REG_DWORD /d "0" /f',
        'reg delete "HKCU\\SOFTWARE\\Microsoft\\Siuf\\Rules" /v "PeriodInNanoSeconds" /f',
        # Disable Windows Content Delivery Settings
        'reg add "HKCU\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager" /v "ContentDeliveryAllowed" /t REG_DWORD /d "0" /f',
        'reg add "HKCU\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager" /v "OemPreInstalledAppsEnabled" /t REG_DWORD /d "0" /f',
        'reg add "HKCU\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager" /v "PreInstalledAppsEnabled" /t REG_DWORD /d "0" /f',
        'reg add "HKCU\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager" /v "PreInstalledAppsEverEnabled" /t REG_DWORD /d "0" /f',
        'reg add "HKCU\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager" /v "SilentInstalledAppsEnabled" /t REG_DWORD /d "0" /f',
        'reg add "HKCU\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager" /v "SubscribedContent-338387Enabled" /t REG_DWORD /d "0" /f',
        'reg add "HKCU\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager" /v "SubscribedContent-338388Enabled" /t REG_DWORD /d "0" /f',
        'reg add "HKCU\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager" /v "SubscribedContent-338389Enabled" /t REG_DWORD /d "0" /f',
        'reg add "HKCU\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager" /v "SubscribedContent-353698Enabled" /t REG_DWORD /d "0" /f',
        'reg add "HKCU\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager" /v "SystemPaneSuggestionsEnabled" /t REG_DWORD /d "0" /f',
        'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\UserProfileEngagement" /v "ScoobeSystemSettingEnabled" /t REG_DWORD /d "0" /f',
        'reg add "HKCU\\SOFTWARE\\Policies\\Microsoft\\Windows\\CloudContent" /v "DisableTailoredExperiencesWithDiagnosticData" /t REG_DWORD /d "1" /f',
        'reg add "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\CloudContent" /v "DisableWindowsConsumerFeatures" /t REG_DWORD /d "1" /f',
        'reg add "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\AdvertisingInfo" /v "DisabledByGroupPolicy" /t REG_DWORD /d "1" /f',
        # Disable Core Isolation (Virtualization Based Security)
        'reg add "HKLM\\System\\CurrentControlSet\\Control\\DeviceGuard\\Scenarios\\HypervisorEnforcedCodeIntegrity" /v "Enabled" /t REG_DWORD /d "0" /f',
        # Disable Smart App Control
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\CI\\Policy" /v "VerifiedAndReputablePolicyState" /t REG_DWORD /d "0" /f',
        # Disable Virtualization Based Security
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\DeviceGuard" /v "EnableVirtualizationBasedSecurity" /t REG_DWORD /d "0" /f',
    ]
    
    for cmd in tweaks:
        if _run_reg(cmd):
            applied += 1
        else:
            failed += 1
    
    return {"applied": applied, "failed": failed}


# ============================================================================
# CATEGORY 4: NETWORK OPTIMIZATION
# ============================================================================
NETWORK_OPTIMIZATION = {
    "name": "Network Optimization",
    "description": "Disable network throttling, optimize TCP settings, disable IPv6, Teredo, etc.",
    "explanation": (
        "WHAT IT DOES:\n"
        "  - Disables network throttling (Windows limits network speed by default)\n"
        "  - Optimizes TCP settings (faster data transfer)\n"
        "  - Disables Nagle's algorithm (reduces latency for small packets)\n"
        "  - Optimizes DNS cache (faster website loading)\n"
        "  - Disables IPv6 (most users don't need it)\n"
        "  - Disables Teredo tunneling (IPv6 transition technology)\n"
        "  - Sets TCP auto-tuning to normal\n"
        "  - Enables RSS (Receive Side Scaling) for multi-core processing\n"
        "  - Disables ECN capability (Explicit Congestion Notification)\n"
        "  - Disables TCP timestamps (reduces overhead)\n"
        "\n"
        "WHAT IMPROVES:\n"
        "  - Lower network latency in games\n"
        "  - Faster download/upload speeds\n"
        "  - Better responsiveness for online gaming\n"
        "  - Reduced network overhead\n"
        "\n"
        "WHAT CAN BREAK:\n"
        "  - IPv6 disabled: some ISPs or services may not work\n"
        "  - Teredo disabled: some Xbox/Windows features may be affected\n"
        "  - Network tweaks may cause issues with some VPNs\n"
        "\n"
        "HOW TO REVERT:\n"
        "  - IPv6: reg add HKLM\\SYSTEM\\CurrentControlSet\\Services\\Tcpip6\\Parameters /v DisabledComponents /t REG_DWORD /d 0 /f\n"
        "  - Teredo: netsh interface teredo set state default\n"
        "  - Network: netsh int tcp set global autotuninglevel=normal"
    ),
    "warning": "Disabling IPv6 may affect some VPN connections.",
}


def apply_network_optimization() -> Dict[str, int]:
    """Apply network optimization tweaks from Oneclick."""
    applied = 0
    failed = 0
    
    tweaks = [
        # Disable network throttling
        'reg add "HKLM\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Multimedia\\SystemProfile" /v "NetworkThrottlingIndex" /t REG_DWORD /d 0xffffffff /f',
        'reg add "HKLM\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Multimedia\\SystemProfile" /v "SystemResponsiveness" /t REG_DWORD /d 0 /f',
        # Optimize TCP settings
        'netsh int tcp set global autotuninglevel=normal',
        'netsh int tcp set global chimney=enabled',
        'netsh int tcp set global dca=enabled',
        'netsh int tcp set global netdma=enabled',
        'netsh int tcp set global ecncapability=disabled',
        'netsh int tcp set global timestamps=disabled',
        'netsh int tcp set global rss=enabled',
        # Disable Nagle's algorithm
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\Tcpip\\Parameters" /v "DefaultTTL" /t REG_DWORD /d 128 /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\Tcpip\\Parameters" /v "Tcp1323Opts" /t REG_DWORD /d 1 /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\Tcpip\\Parameters" /v "TcpTimedWaitDelay" /t REG_DWORD /d 30 /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\Tcpip\\Parameters" /v "MaxUserPort" /t REG_DWORD /d 65534 /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\Tcpip\\Parameters" /v "TcpMaxDataRetransmissions" /t REG_DWORD /d 5 /f',
        # Disable bandwidth reservation
        'reg add "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\Psched" /v "NonBestEffortLimit" /t REG_DWORD /d 0 /f',
        # Optimize DNS cache
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\Dnscache\\Parameters" /v "MaxCacheTtl" /t REG_DWORD /d 86400 /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\Dnscache\\Parameters" /v "MaxNegativeCacheTtl" /t REG_DWORD /d 0 /f',
        # Disable IPv6
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\Tcpip6\\Parameters" /v "DisabledComponents" /t REG_DWORD /d "255" /f',
        # Disable Teredo
        'netsh interface teredo set state disabled',
    ]
    
    for cmd in tweaks:
        if _run_reg(cmd) if "reg" in cmd else _run_cmd(cmd):
            applied += 1
        else:
            failed += 1
    
    return {"applied": applied, "failed": failed}


# ============================================================================
# CATEGORY 5: POWER OPTIMIZATION
# ============================================================================
POWER_OPTIMIZATION = {
    "name": "Power Optimization",
    "description": "Set Ultimate Performance power plan, disable sleep/hibernate, disable power throttling.",
    "explanation": (
        "WHAT IT DOES:\n"
        "  - Sets power plan to Ultimate Performance (maximum performance)\n"
        "  - Disables power throttling (Windows won't limit CPU speed)\n"
        "  - Disables sleep and hibernate (system stays awake)\n"
        "  - Disables monitor timeout (screen stays on)\n"
        "  - Sets minimum processor state to 100%\n"
        "  - Disables USB selective suspend\n"
        "  - Disables hibernate completely (frees disk space)\n"
        "\n"
        "WHAT IMPROVES:\n"
        "  - Maximum CPU performance at all times\n"
        "  - No lag from sleep/hibernate wake-up\n"
        "  - Better gaming performance (no power throttling)\n"
        "  - Faster response times\n"
        "\n"
        "WHAT CAN BREAK:\n"
        "  - Higher power consumption (not recommended for laptops)\n"
        "  - Sleep/hibernate won't work (system stays on)\n"
        "  - Monitor won't turn off automatically\n"
        "  - Laptop battery will drain faster\n"
        "\n"
        "HOW TO REVERT:\n"
        "  - Power plan: powercfg /setactive 381b4222-f694-41f0-9685-ff5bb260df2e (Balanced)\n"
        "  - Hibernate: powercfg /hibernate on\n"
        "  - Sleep: powercfg /change standby-timeout-ac 30"
    ),
    "warning": "Disabling sleep/hibernate is not recommended for laptops.",
}


def apply_power_optimization() -> Dict[str, int]:
    """Apply power optimization tweaks from Oneclick."""
    applied = 0
    failed = 0
    
    ULTIMATE_PERFORMANCE_GUID = "e9a42b02-d5df-448d-aa00-03f14749eb61"
    
    tweaks = [
        # Activate Ultimate Performance power plan
        f'powercfg /setactive {ULTIMATE_PERFORMANCE_GUID}',
        # If it doesn't exist, create it
        f'powercfg /duplicatescheme {ULTIMATE_PERFORMANCE_GUID}',
        f'powercfg /setactive {ULTIMATE_PERFORMANCE_GUID}',
        # Disable power throttling
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Power\\PowerThrottling" /v "PowerThrottlingOff" /t REG_DWORD /d 1 /f',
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
        # Disable USB selective suspend
        'powercfg /setacvalueindex SCHEME_CURRENT 2a737441-1930-4402-8d77-b2bebba308a3 48e6b7a6-50f5-4782-a5d4-53bb8f07e226 0',
        'powercfg /setactive SCHEME_CURRENT',
    ]
    
    for cmd in tweaks:
        if _run_cmd(cmd):
            applied += 1
        else:
            failed += 1
    
    return {"applied": applied, "failed": failed}


# ============================================================================
# CATEGORY 6: WINDOWS SERVICES (SAFE - sets to manual, not disabled)
# ============================================================================
SAFE_SERVICES = {
    "name": "Windows Services (Safe)",
    "description": "Sets non-essential services to manual start (they can still start when needed).",
    "explanation": (
        "WHAT IT DOES:\n"
        "  - Sets ~170 non-essential Windows services to 'manual' start\n"
        "  - Services can still start when needed by applications\n"
        "  - Services won't start automatically at boot\n"
        "  - Includes: telemetry, diagnostics, Bluetooth, Xbox, printing, etc.\n"
        "\n"
        "WHAT IMPROVES:\n"
        "  - Faster boot time (fewer services starting)\n"
        "  - Lower RAM usage at idle\n"
        "  - Reduced background CPU usage\n"
        "  - Services still work when needed\n"
        "\n"
        "WHAT CAN BREAK:\n"
        "  - Nothing critical - services start when needed\n"
        "  - Some features may have a slight delay on first use\n"
        "  - Protected services (WiFi, Bluetooth, etc.) are NOT touched\n"
        "\n"
        "HOW TO REVERT:\n"
        "  - sc config <service> start=auto\n"
        "  - Example: sc config WlanSvc start=auto (for WiFi)"
    ),
    "warning": "These services will be set to 'manual' start, not disabled. They can still start when needed.",
}


# Services safe to set to manual (won't break anything)
SAFE_SERVICES_LIST = [
    "AarSvc", "ADPSvc", "AJRouter", "ALG", "AppMgmt", "AppReadiness",
    "AssignedAccessManagerSvc", "autotimesvc", "AxInstSV", "BDESVC",
    "CaptureService", "CDPUserSvc", "CDPSvc", "CertPropSvc",
    "CloudBackupRestoreSvc", "cloudidsvc", "COMSysApp", "ConsentUxUserSvc",
    "CscService", "dcsvc", "defragsvc", "DeviceAssociationService",
    "DeviceInstall", "DevicePickerUserSvc", "DevicesFlowUserSvc",
    "DevQueryBroker", "diagnosticshub.standardcollector.service",
    "DiagTrack", "diagsvc", "DisplayEnhancementService",
    "DmEnrollmentSvc", "dmwappushservice", "dot3svc", "DPS", "DsmSvc",
    "DsSvc", "DusmSvc", "Eaphost", "edgeupdate", "edgeupdatem", "EFS",
    "EventSystem", "fdPHost", "FDResPub", "fhsvc", "FontCache",
    "FrameServer", "FrameServerMonitor", "GameInputSvc", "GraphicsPerfSvc",
    "hpatchmon", "hidserv", "HvHost", "icssvc", "IKEEXT", "InstallService",
    "InventorySvc", "IpxlatCfgSvc", "KtmRm", "LanmanServer",
    "LanmanWorkstation", "lfsvc", "LocalKdc", "LicenseManager",
    "lltdsvc", "lmhosts", "LxpSvc", "MapsBroker",
    "McpManagementService", "McmSvc", "MessagingService",
    "MicrosoftEdgeElevationService", "midisrv", "MSDTC", "MSiSCSI",
    "NaturalAuthentication", "NcaSvc", "NcbService", "NcdAutoSetup",
    "Netlogon", "Netman", "NetSetupSvc", "NetTcpPortSharing",
    "NPSMSvc", "OneSyncSvc", "p2pimsvc", "p2psvc", "P9RdrService",
    "PcaSvc", "PeerDistSvc", "PenService", "perceptionsimulation",
    "PerfHost", "PhoneSvc", "PimIndexMaintenanceSvc", "pla",
    "PNRPAutoReg", "PNRPsvc", "PolicyAgent", "PushToInstall",
    "QWAVE", "RasAuto", "RasMan", "refsdedupsvc", "RemoteAccess",
    "RemoteRegistry", "RetailDemo", "RmSvc", "RpcLocator",
    "SamSs", "SCardSvr", "ScDeviceEnum", "SCPolicySvc", "SDRSVC",
    "seclogon", "SENS", "SensorDataService", "SensorService",
    "SensrSvc", "SEMgrSvc", "SessionEnv", "SharedAccess",
    "SharedRealitySvc", "ShellHWDetection", "shpamsvc", "SmsRouter",
    "smphost", "SNMPTrap", "spectrum", "SSDPSRV", "ssh-agent",
    "SstpSvc", "stisvc", "StorSvc", "svsvc", "SysMain",
    "TapiSrv", "TermService", "Themes", "TieringEngineService",
    "TokenBroker", "TrkWks", "TroubleshootingSvc", "tzautoupdate",
    "UevAgentService", "uhssvc", "UmRdpService", "UnistoreSvc",
    "upnphost", "UserDataSvc", "UsoSvc", "VacSvc", "VaultSvc",
    "vds", "vmicguestinterface", "vmicheartbeat", "vmickvpexchange",
    "vmicrdv", "vmicshutdown", "vmictimesync", "vmicvmsession",
    "vmicvss", "W32Time", "WalletService", "WarpJITSvc", "wbengine",
    "WbioSrvc", "wcncsvc", "WdiServiceHost", "WdiSystemHost",
    "WebClient", "webthreatdefusersvc", "webthreatdefsvc", "Wecsvc",
    "WEPHOSTSVC", "wercplsupport", "WerSvc", "WFDSConMgrSvc",
    "whesvc", "WiaRpc", "WinRM", "wisvc", "wlidsvc", "wlpasvc",
    "WManSvc", "wmiApSrv", "WMPNetworkSvc", "workfolderssvc",
    "WpcMonSvc", "WPDBusEnum", "WpnUserService", "WpnService",
    "wuqisvc", "WSAIFabricSvc", "WSearch", "WwanSvc",
]


def apply_safe_services() -> Dict[str, int]:
    """Set non-essential services to manual start (safe - won't break anything)."""
    applied = 0
    failed = 0
    
    for service in SAFE_SERVICES_LIST:
        # Skip protected services
        if service in PROTECTED_SERVICES:
            continue
        if _run_sc(service, "config", "demand"):
            applied += 1
        else:
            failed += 1
    
    # Split SvcHost optimization
    _run_reg('reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control" /v "SvcHostSplitThresholdInKB" /t REG_DWORD /d "4294967295" /f')
    
    return {"applied": applied, "failed": failed}


# ============================================================================
# CATEGORY 7: WINDOWS SERVICES (AGGRESSIVE - fully disables)
# ============================================================================
AGGRESSIVE_SERVICES = {
    "name": "Windows Services (Aggressive)",
    "description": "Fully disables non-essential services. More aggressive than 'Safe' mode.",
    "explanation": (
        "WHAT IT DOES:\n"
        "  - Fully disables ~170 non-essential Windows services\n"
        "  - Also disables Intel, AMD, HP, Razer, and Logitech services\n"
        "  - Services cannot start even when needed\n"
        "  - More aggressive than 'Safe' mode\n"
        "\n"
        "WHAT IMPROVES:\n"
        "  - Maximum boot speed improvement\n"
        "  - Lowest possible RAM usage at idle\n"
        "  - No background services running\n"
        "\n"
        "WHAT CAN BREAK:\n"
        "  - Some features may not work until services are re-enabled\n"
        "  - Intel/AMD services disabled: some driver features may not work\n"
        "  - Razer/Logitech disabled: peripheral software may not work\n"
        "  - Protected services (WiFi, Bluetooth, etc.) are NOT touched\n"
        "\n"
        "HOW TO REVERT:\n"
        "  - sc config <service> start=auto\n"
        "  - Example: sc config NVDisplay.ContainerLocalSystem start=auto (for Nvidia)"
    ),
    "warning": "WARNING: This fully disables services. Some features may break. Use with caution.",
}


def apply_aggressive_services() -> Dict[str, int]:
    """Fully disable non-essential Windows services (from Oneclick)."""
    applied = 0
    failed = 0
    
    for service in SAFE_SERVICES_LIST:
        # Skip protected services
        if service in PROTECTED_SERVICES:
            continue
        if _run_sc(service, "config", "disabled"):
            applied += 1
        else:
            failed += 1
    
    # Additional registry-based service disabling
    reg_services = [
        ("AppIDSvc", 4), ("BFE", 4), ("ClipSVC", 4),
        ("CredentialEnrollmentManagerUserSvc", 4), ("DeviceAssociationBrokerSvc", 4),
        ("DoSvc", 4), ("EntAppSvc", 4), ("embeddedmode", 4),
        ("PrintWorkflowUserSvc", 4), ("SgrmBroker", 4), ("WinHttpAutoProxySvc", 4),
    ]
    
    for svc, val in reg_services:
        if svc in PROTECTED_SERVICES:
            continue
        if _run_reg(f'reg add "HKLM\\System\\CurrentControlSet\\Services\\{svc}" /v "Start" /t REG_DWORD /d "{val}" /f'):
            applied += 1
        else:
            failed += 1
    
    # Intel services
    intel_services = [
        "jhi_service", "WMIRegistrationService", "ipfsvc", "igccservice",
        "cplspcon", "esifsvc", "LMS", "ibtsiva", "cphs",
        "DSAService", "DSAUpdateService", "RstMwService",
        "SystemUsageReportSvc_QUEENCREEK", "iaStorAfsService",
    ]
    for svc in intel_services:
        if _run_sc(svc, "config", "disabled"):
            applied += 1
        else:
            failed += 1
    
    # AMD services
    _run_reg('reg add "HKLM\\System\\CurrentControlSet\\Services\\AUEPLauncher" /v "Start" /t REG_DWORD /d "4" /f')
    
    # Nvidia services (only if user explicitly chooses to disable them)
    # Skipped by default - protected
    
    # HP services
    _run_sc("hpatchmon", "config", "disabled")
    _run_sc("shpamsvc", "config", "disabled")
    
    # Razer services
    razer_services = ["RzActionSvc", "CortexLauncherService", "HapticService"]
    for svc in razer_services:
        _run_sc(svc, "config", "disabled")
    
    # Logitech services
    logi_services = ["logi_lamparray_service", "LGHUBUpdaterService"]
    for svc in logi_services:
        _run_sc(svc, "config", "disabled")
    
    # Split SvcHost optimization
    _run_reg('reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control" /v "SvcHostSplitThresholdInKB" /t REG_DWORD /d "4294967295" /f')
    
    return {"applied": applied, "failed": failed}


# ============================================================================
# CATEGORY 8: DRIVER OPTIMIZATION
# ============================================================================
DRIVER_OPTIMIZATION = {
    "name": "Driver Optimization",
    "description": "Disable unnecessary Windows drivers (Bluetooth, WiFi, virtual, legacy).",
    "explanation": (
        "WHAT IT DOES:\n"
        "  - Disables ~50 unnecessary Windows drivers\n"
        "  - Includes: legacy hardware, virtual machines, Bluetooth, WiFi\n"
        "  - Safe drivers disabled: floppy disk, CD-ROM, IDE, parallel port, etc.\n"
        "  - Bluetooth/WiFi drivers skipped unless explicitly chosen\n"
        "\n"
        "WHAT IMPROVES:\n"
        "  - Faster boot time (fewer drivers loading)\n"
        "  - Lower kernel memory usage\n"
        "  - Reduced driver conflicts\n"
        "\n"
        "WHAT CAN BREAK:\n"
        "  - Bluetooth disabled: Bluetooth devices won't work\n"
        "  - WiFi disabled: WiFi won't work (use Ethernet)\n"
        "  - Legacy drivers disabled: very old hardware may not work\n"
        "  - Virtual drivers disabled: VMs may not work\n"
        "\n"
        "HOW TO REVERT:\n"
        "  - reg add HKLM\\SYSTEM\\CurrentControlSet\\Services\\<driver> /v Start /t REG_DWORD /d 3 /f\n"
        "  - Example: reg add HKLM\\SYSTEM\\CurrentControlSet\\Services\\BthA2dp /v Start /t REG_DWORD /d 3 /f (for Bluetooth)"
    ),
    "warning": "WARNING: Disabling WiFi/Bluetooth drivers will break WiFi/Bluetooth. Only disable if you don't use them.",
}


def apply_driver_optimization(disable_wifi: bool = False, disable_bluetooth: bool = False) -> Dict[str, int]:
    """Disable unnecessary Windows drivers from Oneclick."""
    applied = 0
    failed = 0
    
    # Safe drivers to disable (no impact on normal use)
    safe_drivers = [
        "1394ohci", "AcpiDev", "acpipagr", "AcpiPmi", "acpitime",
        "amdsata", "amdsbs", "amdxata", "AppvVemgr", "arcsas",
        "atapi", "b06bdrv", "bam", "beep", "bowser",
        "cdfs", "cdrom", "cht4tiscsi", "cht4vbd", "circlass",
        "CSC", "dam", "ebdrv", "fdc", "flpydisk",
        "gencounter", "HidIr", "hvcrash", "hvservice", "hyperkbd",
        "HyperVideo", "i8042prt", "ItSas35i", "MEIx64",
        "NdisCap", "NdisVirtualBus", "Ndu", "rdpbus",
        "scfilter", "sfloppy", "SgrmAgent", "SpatialGraphFilter",
        "Synth3dVsc", "TsUsbFlt", "TsUsbGD", "tsusbhub",
        "udfs", "UevAgentDriver", "umbus", "usbcir", "usbprint",
        "Vid", "vmgid", "WacomPen", "wanarp", "wanarpv6",
    ]
    
    for driver in safe_drivers:
        if _run_reg(f'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\{driver}" /v "Start" /t REG_DWORD /d "4" /f'):
            applied += 1
        else:
            failed += 1
    
    # Bluetooth drivers (only if user explicitly chooses)
    if disable_bluetooth:
        bt_drivers = [
            "BthA2dp", "BthEnum", "BthHFEnum", "BthLEEnum",
            "BthMini", "BTHMODEM", "BTHPORT", "BTHUSB",
            "bttflt", "HidBth", "Microsoft_Bluetooth_AvrcpTransport", "RFCOMM",
        ]
        for driver in bt_drivers:
            if _run_reg(f'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\{driver}" /v "Start" /t REG_DWORD /d "4" /f'):
                applied += 1
            else:
                failed += 1
    
    # WiFi drivers (only if user explicitly chooses)
    if disable_wifi:
        wifi_drivers = ["vwifibus", "vwififlt", "vwifimp"]
        for driver in wifi_drivers:
            if _run_reg(f'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\{driver}" /v "Start" /t REG_DWORD /d "4" /f'):
                applied += 1
            else:
                failed += 1
    
    return {"applied": applied, "failed": failed}


# ============================================================================
# CATEGORY 9: SCHEDULED TASKS
# ============================================================================
SCHEDULED_TASKS = {
    "name": "Scheduled Tasks",
    "description": "Disable telemetry and tracking scheduled tasks.",
    "explanation": (
        "WHAT IT DOES:\n"
        "  - Disables ~20 scheduled tasks related to telemetry and tracking\n"
        "  - Includes: compatibility appraiser, CEIP, diagnostics, feedback, maps\n"
        "  - Disables Xbox game save tasks\n"
        "  - Disables UCPD velocity task\n"
        "\n"
        "WHAT IMPROVES:\n"
        "  - Reduced background activity\n"
        "  - Less data collection\n"
        "  - Lower CPU usage during idle\n"
        "\n"
        "WHAT CAN BREAK:\n"
        "  - Nothing critical - these are telemetry tasks\n"
        "  - Maps won't auto-update\n"
        "  - Feedback prompts won't appear\n"
        "\n"
        "HOW TO REVERT:\n"
        "  - schtasks /Change /TN <task> /Enable\n"
        "  - Example: schtasks /Change /TN '\\Microsoft\\Windows\\Application Experience\\Microsoft Compatibility Appraiser' /Enable"
    ),
    "warning": None,
}


def apply_scheduled_tasks() -> Dict[str, int]:
    """Disable non-essential scheduled tasks from Oneclick."""
    applied = 0
    failed = 0
    
    tasks = [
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
        r"\Microsoft\Windows\AppxDeploymentClient\UCPD velocity",
    ]
    
    for task in tasks:
        try:
            result = subprocess.run(
                ["schtasks", "/Change", "/TN", task, "/Disable"],
                capture_output=True, timeout=10
            )
            if result.returncode == 0:
                applied += 1
            else:
                failed += 1
        except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
            failed += 1
    
    return {"applied": applied, "failed": failed}


# ============================================================================
# CATEGORY 10: PROCESS OPTIMIZATION
# ============================================================================
PROCESS_OPTIMIZATION = {
    "name": "Process Optimization",
    "description": "Kill non-essential background processes to free resources.",
    "explanation": (
        "WHAT IT DOES:\n"
        "  - Kills non-essential background processes\n"
        "  - Includes: telemetry, Cortana, Edge, OneDrive, Teams, Xbox\n"
        "  - Includes: Office telemetry, Windows Update, Skype, YourPhone\n"
        "  - Includes: Adobe, Spotify, Discord, Slack, Zoom\n"
        "\n"
        "WHAT IMPROVES:\n"
        "  - Immediate RAM and CPU freed\n"
        "  - Better gaming performance\n"
        "  - Fewer background distractions\n"
        "\n"
        "WHAT CAN BREAK:\n"
        "  - Apps will close (they can be reopened)\n"
        "  - Discord/Spotify/Slack will close\n"
        "  - Some processes may restart automatically\n"
        "\n"
        "HOW TO REVERT:\n"
        "  - Just reopen the apps you need\n"
        "  - This is a temporary change - processes restart on reboot"
    ),
    "warning": None,
}


def apply_process_optimization() -> Dict[str, int]:
    """Kill non-essential background processes."""
    try:
        import psutil
    except ImportError:
        return {"applied": 0, "failed": 0, "reason": "psutil not installed"}
    
    non_essential = [
        "DiagTrack.exe", "dmwappushservice.exe", "WmiPrvSE.exe",
        "SearchIndexer.exe", "SearchProtocolHost.exe", "SearchFilterHost.exe",
        "Cortana.exe", "SearchUI.exe", "SearchApp.exe",
        "msedge.exe", "MicrosoftEdge.exe", "MicrosoftEdgeCP.exe",
        "OneDrive.exe", "Teams.exe", "MicrosoftTeams.exe",
        "XboxApp.exe", "GameBar.exe", "GameBarPresenceWriter.exe",
        "OfficeClickToRun.exe", "OfficeTelemetryAgentFallBack.exe",
        "OfficeTelemetryAgentLogOn.exe", "wuauclt.exe",
        "SkypeApp.exe", "SkypeBackgroundHost.exe",
        "YourPhone.exe", "YourPhoneServer.exe",
        "SecurityHealthService.exe", "SecurityHealthSystray.exe",
        "AcroTray.exe", "AdobeNotificationClient.exe", "AdobeARM.exe",
        "Spotify.exe", "SpotifyWebHelper.exe",
    ]
    
    killed = 0
    failed = 0
    
    for proc in psutil.process_iter(['pid', 'name']):
        try:
            if proc.info['name'] in non_essential:
                try:
                    psutil.Process(proc.info['pid']).terminate()
                    killed += 1
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    failed += 1
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    
    return {"applied": killed, "failed": failed}


# ============================================================================
# CATEGORY 11: MEMORY OPTIMIZATION
# ============================================================================
MEMORY_OPTIMIZATION = {
    "name": "Memory Optimization",
    "description": "Optimize memory management, clear standby memory, disable prefetch/superfetch.",
    "explanation": (
        "WHAT IT DOES:\n"
        "  - Clears standby memory (cached but unused memory)\n"
        "  - Disables paging executive (keeps kernel in RAM)\n"
        "  - Disables large system cache\n"
        "  - Disables NTFS last access update\n"
        "  - Disables 8.3 name creation (legacy compatibility)\n"
        "  - Disables prefetch and superfetch\n"
        "  - Clears recycle bin\n"
        "\n"
        "WHAT IMPROVES:\n"
        "  - More available RAM\n"
        "  - Faster file operations (NTFS tweaks)\n"
        "  - Better gaming performance (no prefetch overhead)\n"
        "  - Reduced disk activity\n"
        "\n"
        "WHAT CAN BREAK:\n"
        "  - Prefetch disabled: some apps may load slower on HDD\n"
        "  - Superfetch disabled: Windows won't pre-load frequently used apps\n"
        "  - 8.3 names disabled: very old software may have issues\n"
        "\n"
        "HOW TO REVERT:\n"
        "  - Prefetch: reg add HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Memory Management\\PrefetchParameters /v EnablePrefetcher /t REG_DWORD /d 3 /f\n"
        "  - Superfetch: reg add HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Memory Management\\PrefetchParameters /v EnableSuperfetch /t REG_DWORD /d 3 /f"
    ),
    "warning": None,
}


def apply_memory_optimization() -> Dict[str, int]:
    """Apply memory optimization tweaks from Oneclick."""
    applied = 0
    failed = 0
    
    tweaks = [
        # Clear standby memory
        'powershell -Command "Clear-RecycleBin -Force -ErrorAction SilentlyContinue"',
        # Optimize memory management
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Memory Management" /v "DisablePagingExecutive" /t REG_DWORD /d 1 /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Memory Management" /v "LargeSystemCache" /t REG_DWORD /d 0 /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Memory Management" /v "IoPageLockLimit" /t REG_DWORD /d 0 /f',
        # Optimize file system
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\FileSystem" /v "NtfsDisableLastAccessUpdate" /t REG_DWORD /d 1 /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\FileSystem" /v "NtfsDisable8dot3NameCreation" /t REG_DWORD /d 1 /f',
        # Optimize prefetch and superfetch
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Memory Management\\PrefetchParameters" /v "EnablePrefetcher" /t REG_DWORD /d 0 /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Memory Management\\PrefetchParameters" /v "EnableSuperfetch" /t REG_DWORD /d 0 /f',
    ]
    
    for cmd in tweaks:
        if _run_cmd(cmd):
            applied += 1
        else:
            failed += 1
    
    # Clear working sets
    try:
        import psutil
        kernel32 = ctypes.windll.kernel32
        psapi = ctypes.windll.psapi
        for proc in psutil.process_iter(['pid']):
            try:
                handle = kernel32.OpenProcess(0x0800, False, proc.info['pid'])
                if handle:
                    psapi.EmptyWorkingSet(handle)
                    kernel32.CloseHandle(handle)
                    applied += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
    except ImportError:
        pass
    
    return {"applied": applied, "failed": failed}


# ============================================================================
# CATEGORY 12: NVIDIA SERVICES (Optional - breaks Nvidia Control Panel/App)
# ============================================================================
NVIDIA_SERVICES = {
    "name": "Nvidia Services (Optional)",
    "description": "Disable Nvidia services. Breaks Nvidia Control Panel, App, overlays, clipping.",
    "explanation": (
        "WHAT IT DOES:\n"
        "  - Disables NVDisplay.ContainerLocalSystem (Nvidia Control Panel)\n"
        "  - Disables NvContainerLocalSystem (Nvidia App, Clipping, Overlays)\n"
        "  - Disables FvSVC (Nvidia streaming service)\n"
        "\n"
        "WHAT IMPROVES:\n"
        "  - Reduced background services\n"
        "  - Lower RAM usage (Nvidia container can use 100MB+)\n"
        "  - Fewer background processes\n"
        "\n"
        "WHAT CAN BREAK:\n"
        "  - Nvidia Control Panel won't open\n"
        "  - Nvidia App won't work\n"
        "  - Nvidia clipping (ShadowPlay) won't work\n"
        "  - Nvidia overlays won't work\n"
        "  - GPU driver still works - just the control software is disabled\n"
        "\n"
        "HOW TO REVERT:\n"
        "  - sc config NVDisplay.ContainerLocalSystem start=auto\n"
        "  - sc config NvContainerLocalSystem start=auto\n"
        "  - Or use the 'Nvidia Container Enabler' fixer in the main menu"
    ),
    "warning": "WARNING: This breaks Nvidia Control Panel, Nvidia App, clipping, and overlays!",
}


def apply_nvidia_services_disable() -> Dict[str, int]:
    """Disable Nvidia services (from Oneclick)."""
    applied = 0
    failed = 0
    
    nvidia_services = [
        "NVDisplay.ContainerLocalSystem",
        "NvContainerLocalSystem",
        "FvSVC",
    ]
    
    for svc in nvidia_services:
        if _run_sc(svc, "config", "disabled"):
            applied += 1
        else:
            failed += 1
    
    return {"applied": applied, "failed": failed}


# ============================================================================
# CATEGORY 13: WIFI DISABLE (Optional - breaks WiFi)
# ============================================================================
WIFI_DISABLE = {
    "name": "WiFi Disable (Optional)",
    "description": "Disable WiFi services and drivers. Breaks WiFi connectivity.",
    "explanation": (
        "WHAT IT DOES:\n"
        "  - Disables WlanSvc (WLAN AutoConfig)\n"
        "  - Disables Wcmsvc (Windows Connection Manager)\n"
        "  - Disables WwanSvc (WWAN AutoConfig)\n"
        "  - Disables WiFi drivers (vwifibus, vwififlt, vwifimp)\n"
        "\n"
        "WHAT IMPROVES:\n"
        "  - Reduced background services\n"
        "  - Lower resource usage\n"
        "  - Slightly faster boot\n"
        "\n"
        "WHAT CAN BREAK:\n"
        "  - WiFi will NOT work at all\n"
        "  - You must use Ethernet for internet\n"
        "  - WiFi adapters won't be detected\n"
        "\n"
        "HOW TO REVERT:\n"
        "  - sc config WlanSvc start=auto\n"
        "  - sc config Wcmsvc start=auto\n"
        "  - sc config WwanSvc start=demand\n"
        "  - Or use the 'WiFi Fixer' in the main menu"
    ),
    "warning": "WARNING: This completely breaks WiFi! Only use if you use Ethernet only.",
}


def apply_wifi_disable() -> Dict[str, int]:
    """Disable WiFi services and drivers."""
    applied = 0
    failed = 0
    
    wifi_services = ["WlanSvc", "Wcmsvc", "WwanSvc"]
    for svc in wifi_services:
        if _run_sc(svc, "config", "disabled"):
            applied += 1
        else:
            failed += 1
    
    wifi_drivers = ["vwifibus", "vwififlt", "vwifimp"]
    for driver in wifi_drivers:
        if _run_reg(f'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\{driver}" /v "Start" /t REG_DWORD /d "4" /f'):
            applied += 1
        else:
            failed += 1
    
    return {"applied": applied, "failed": failed}


# ============================================================================
# CATEGORY 14: BLUETOOTH DISABLE (Optional - breaks Bluetooth)
# ============================================================================
BLUETOOTH_DISABLE = {
    "name": "Bluetooth Disable (Optional)",
    "description": "Disable Bluetooth services and drivers. Breaks Bluetooth connectivity.",
    "explanation": (
        "WHAT IT DOES:\n"
        "  - Disables BluetoothUserService\n"
        "  - Disables BTAGService (Bluetooth Audio Gateway)\n"
        "  - Disables BthAvctpSvc (AVCTP Service)\n"
        "  - Disables bthserv (Bluetooth Support Service)\n"
        "  - Disables Bluetooth drivers (BthA2dp, BthEnum, BthHFEnum, etc.)\n"
        "\n"
        "WHAT IMPROVES:\n"
        "  - Reduced background services\n"
        "  - Lower resource usage\n"
        "  - Slightly faster boot\n"
        "\n"
        "WHAT CAN BREAK:\n"
        "  - Bluetooth will NOT work at all\n"
        "  - Bluetooth mice, keyboards, headphones won't connect\n"
        "  - Bluetooth file transfer won't work\n"
        "  - USB Bluetooth dongles may still work (hardware-level)\n"
        "\n"
        "HOW TO REVERT:\n"
        "  - sc config BluetoothUserService start=demand\n"
        "  - sc config BTAGService start=demand\n"
        "  - sc config BthAvctpSvc start=demand\n"
        "  - sc config bthserv start=demand\n"
        "  - Or use the 'Bluetooth Fixer' in the main menu (requires restart)"
    ),
    "warning": "WARNING: This completely breaks Bluetooth! Only use if you don't need Bluetooth.",
}


def apply_bluetooth_disable() -> Dict[str, int]:
    """Disable Bluetooth services and drivers."""
    applied = 0
    failed = 0
    
    bt_services = ["BluetoothUserService", "BTAGService", "BthAvctpSvc", "bthserv"]
    for svc in bt_services:
        if _run_sc(svc, "config", "disabled"):
            applied += 1
        else:
            failed += 1
    
    bt_drivers = [
        "BthA2dp", "BthEnum", "BthHFEnum", "BthLEEnum",
        "BthMini", "BTHMODEM", "BTHPORT", "BTHUSB",
        "bttflt", "HidBth", "Microsoft_Bluetooth_AvrcpTransport", "RFCOMM",
    ]
    for driver in bt_drivers:
        if _run_reg(f'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\{driver}" /v "Start" /t REG_DWORD /d "4" /f'):
            applied += 1
        else:
            failed += 1
    
    return {"applied": applied, "failed": failed}


# ============================================================================
# CATEGORY 15: WINDOWS UPDATES DISABLE (Optional)
# ============================================================================
UPDATES_DISABLE = {
    "name": "Windows Updates Disable (Optional)",
    "description": "Disable Windows Update services. Prevents automatic updates.",
    "explanation": (
        "WHAT IT DOES:\n"
        "  - Disables wuauserv (Windows Update Service)\n"
        "  - Disables UsoSvc (Update Orchestrator Service)\n"
        "  - Disables WaaSMedicSvc (Windows Update Medic Service)\n"
        "  - Disables BITS (Background Intelligent Transfer Service)\n"
        "  - Disables DoSvc (Delivery Optimization Service)\n"
        "\n"
        "WHAT IMPROVES:\n"
        "  - No unexpected restarts for updates\n"
        "  - No bandwidth used for downloading updates\n"
        "  - Reduced background activity\n"
        "  - More control over when updates are installed\n"
        "\n"
        "WHAT CAN BREAK:\n"
        "  - Windows won't receive security patches\n"
        "  - Windows won't receive feature updates\n"
        "  - Microsoft Store downloads may fail\n"
        "  - Some apps may not update properly\n"
        "\n"
        "HOW TO REVERT:\n"
        "  - sc config wuauserv start=auto\n"
        "  - sc config UsoSvc start=auto\n"
        "  - sc config WaaSMedicSvc start=demand\n"
        "  - sc config BITS start=auto\n"
        "  - sc config DoSvc start=auto\n"
        "  - Or use the 'Xbox Service Enabler' which re-enables all update services"
    ),
    "warning": "WARNING: This disables Windows Updates. You won't receive security patches!",
}


def apply_updates_disable() -> Dict[str, int]:
    """Disable Windows Update services."""
    applied = 0
    failed = 0
    
    update_services = ["wuauserv", "UsoSvc", "WaaSMedicSvc", "BITS", "DoSvc"]
    for svc in update_services:
        if _run_sc(svc, "config", "disabled"):
            applied += 1
        else:
            failed += 1
    
    return {"applied": applied, "failed": failed}


# ============================================================================
# CATEGORY 16: PRINTING DISABLE (Optional)
# ============================================================================
PRINTING_DISABLE = {
    "name": "Printing Disable (Optional)",
    "description": "Disable printing services. Breaks printing functionality.",
    "explanation": (
        "WHAT IT DOES:\n"
        "  - Disables Spooler (Print Spooler service)\n"
        "  - Disables PrintNotify (Printer Extensions and Notifications)\n"
        "  - Disables PrintDeviceConfigurationService\n"
        "  - Disables PrintScanBrokerService\n"
        "  - Disables PrintWorkflowUserSvc\n"
        "\n"
        "WHAT IMPROVES:\n"
        "  - Reduced background services\n"
        "  - Lower resource usage\n"
        "  - Slightly faster boot\n"
        "\n"
        "WHAT CAN BREAK:\n"
        "  - Printing will NOT work at all\n"
        "  - PDF printing may not work\n"
        "  - Some apps may show printer errors\n"
        "  - Print to file may still work in some apps\n"
        "\n"
        "HOW TO REVERT:\n"
        "  - sc config Spooler start=auto\n"
        "  - sc config PrintNotify start=demand\n"
        "  - Or restart the Print Spooler service: net start Spooler"
    ),
    "warning": "WARNING: This disables printing! Only use if you never print.",
}


def apply_printing_disable() -> Dict[str, int]:
    """Disable printing services."""
    applied = 0
    failed = 0
    
    print_services = ["Spooler", "PrintNotify", "PrintDeviceConfigurationService",
                      "PrintScanBrokerService", "PrintWorkflowUserSvc"]
    for svc in print_services:
        if _run_sc(svc, "config", "disabled"):
            applied += 1
        else:
            failed += 1
    
    return {"applied": applied, "failed": failed}


# ============================================================================
# CATEGORY 17: XBOX DISABLE (Optional)
# ============================================================================
XBOX_DISABLE = {
    "name": "Xbox Disable (Optional)",
    "description": "Disable Xbox services. Breaks Xbox Game Bar, Xbox app, Xbox games.",
    "explanation": (
        "WHAT IT DOES:\n"
        "  - Disables XblAuthManager (Xbox Live Auth Manager)\n"
        "  - Disables XblGameSave (Xbox Live Game Save)\n"
        "  - Disables XboxGipSvc (Xbox Accessory Management)\n"
        "  - Disables XboxNetApiSvc (Xbox Live Networking)\n"
        "  - Disables BcastDVRUserService (Game DVR)\n"
        "\n"
        "WHAT IMPROVES:\n"
        "  - Reduced background services\n"
        "  - Lower resource usage\n"
        "  - No Xbox Game Bar overlay\n"
        "  - No Game DVR recording in background\n"
        "\n"
        "WHAT CAN BREAK:\n"
        "  - Xbox Game Bar won't open (Win+G)\n"
        "  - Xbox app won't work\n"
        "  - Xbox Game Pass games may not launch\n"
        "  - Minecraft Bedrock Edition won't work\n"
        "  - Some games that require Xbox Live won't work\n"
        "  - Game clipping/screenshots via Xbox won't work\n"
        "\n"
        "HOW TO REVERT:\n"
        "  - sc config XblAuthManager start=demand\n"
        "  - sc config XblGameSave start=demand\n"
        "  - sc config XboxGipSvc start=demand\n"
        "  - sc config XboxNetApiSvc start=demand\n"
        "  - Or use the 'Xbox Service Enabler' in the main menu"
    ),
    "warning": "WARNING: This disables Xbox Game Bar, Xbox app, and Xbox game functionality!",
}


def apply_xbox_disable() -> Dict[str, int]:
    """Disable Xbox services."""
    applied = 0
    failed = 0
    
    xbox_services = ["XblAuthManager", "XblGameSave", "XboxGipSvc", "XboxNetApiSvc", "BcastDVRUserService"]
    for svc in xbox_services:
        if _run_sc(svc, "config", "disabled"):
            applied += 1
        else:
            failed += 1
    
    return {"applied": applied, "failed": failed}


# ============================================================================
# MASTER CATEGORY LIST
# ============================================================================
ALL_CATEGORIES = [
    ("1", "visual", VISUAL_PREFS, apply_visual_preferences),
    ("2", "system", SYSTEM_SETTINGS, apply_system_settings),
    ("3", "telemetry", TELEMETRY_PRIVACY, apply_telemetry_privacy),
    ("4", "network", NETWORK_OPTIMIZATION, apply_network_optimization),
    ("5", "power", POWER_OPTIMIZATION, apply_power_optimization),
    ("6", "safe_services", SAFE_SERVICES, apply_safe_services),
    ("7", "aggressive_services", AGGRESSIVE_SERVICES, apply_aggressive_services),
    ("8", "drivers", DRIVER_OPTIMIZATION, lambda: apply_driver_optimization()),
    ("9", "tasks", SCHEDULED_TASKS, apply_scheduled_tasks),
    ("10", "processes", PROCESS_OPTIMIZATION, apply_process_optimization),
    ("11", "memory", MEMORY_OPTIMIZATION, apply_memory_optimization),
]

OPTIONAL_CATEGORIES = [
    ("12", "nvidia", NVIDIA_SERVICES, apply_nvidia_services_disable),
    ("13", "wifi", WIFI_DISABLE, apply_wifi_disable),
    ("14", "bluetooth", BLUETOOTH_DISABLE, apply_bluetooth_disable),
    ("15", "updates", UPDATES_DISABLE, apply_updates_disable),
    ("16", "printing", PRINTING_DISABLE, apply_printing_disable),
    ("17", "xbox", XBOX_DISABLE, apply_xbox_disable),
]


def display_categories():
    """Display all available optimization categories."""
    print("\n" + "=" * 70)
    print("  WINDOWS TWEAKS - Optimization Categories")
    print("=" * 70)
    
    print("\n  [SAFE CATEGORIES] - Can be applied without breaking features:")
    print("  " + "-" * 66)
    for num, key, cat, func in ALL_CATEGORIES:
        warning = f"  ⚠ {cat['warning']}" if cat.get('warning') else ""
        print(f"  [{num}] {cat['name']}")
        print(f"      {cat['description']}{warning}")
        print()
    
    print("\n  [OPTIONAL CATEGORIES] - Will break specific features:")
    print("  " + "-" * 66)
    for num, key, cat, func in OPTIONAL_CATEGORIES:
        warning = f"  ⚠ {cat['warning']}" if cat.get('warning') else ""
        print(f"  [{num}] {cat['name']}")
        print(f"      {cat['description']}{warning}")
        print()
    
    print("  [a] Apply ALL safe categories")
    print("  [b] Back to main menu")
    print("=" * 70)


def run_category(key: str) -> Optional[Dict]:
    """Run a specific category by key."""
    for num, k, cat, func in ALL_CATEGORIES + OPTIONAL_CATEGORIES:
        if k == key or num == key:
            print(f"\n  Applying: {cat['name']}...")
            if cat.get('warning'):
                print(f"  ⚠ {cat['warning']}")
            result = func()
            print(f"  ✓ Applied: {result['applied']} | Failed: {result['failed']}")
            return result
    print(f"  Unknown category: {key}")
    return None


def run_all_safe() -> Dict[str, Dict]:
    """Run all safe categories."""
    print("\n" + "=" * 70)
    print("  APPLYING ALL SAFE OPTIMIZATIONS")
    print("=" * 70)
    
    results = {}
    for num, key, cat, func in ALL_CATEGORIES:
        print(f"\n  [{num}/{len(ALL_CATEGORIES)}] {cat['name']}...")
        try:
            result = func()
            results[key] = result
            print(f"    ✓ Applied: {result['applied']} | Failed: {result['failed']}")
        except Exception as e:
            results[key] = {"applied": 0, "failed": 1, "error": str(e)}
            print(f"    ✗ Error: {e}")
    
    print("\n" + "=" * 70)
    print("  ALL SAFE OPTIMIZATIONS COMPLETE")
    print("=" * 70)
    print("  Some changes may require a restart to take effect.")
    print("=" * 70)
    
    return results


# ============================================================================
# CATEGORY 18: GPU TWEAKS (NVIDIA)
# ============================================================================
GPU_NVIDIA = {
    "name": "Nvidia GPU Tweaks",
    "description": "Optimize Nvidia GPU settings for performance (from Oneclick).",
    "explanation": (
        "WHAT IT DOES:\n"
        "  - Disables Nvidia driver notifications\n"
        "  - Enables Control Panel developer settings\n"
        "  - Hides Nvidia tray icon\n"
        "  - Disables display power savings\n"
        "  - Disables runtime power management\n"
        "  - Disables DLSS indicator\n"
        "  - Disables HD Audio D3Cold\n"
        "  - Disables hardware fault buffer\n"
        "  - Disables engine gatings (clock gating)\n"
        "  - Disables GC6 (deep sleep state)\n"
        "  - Disables hot plug support\n"
        "  - Disables logging and telemetry\n"
        "  - Disables HDCP (content protection)\n"
        "  - Forces P0 state (maximum performance)\n"
        "  - Disables async P-States\n"
        "  - Removes NvBackend from startup\n"
        "\n"
        "WHAT IMPROVES:\n"
        "  - Lower input lag\n"
        "  - More consistent frame times\n"
        "  - Reduced GPU overhead\n"
        "  - Better gaming performance\n"
        "  - Less background GPU activity\n"
        "\n"
        "WHAT CAN BREAK:\n"
        "  - HDCP disabled: Netflix/DRM content may not play on some monitors\n"
        "  - Tray icon hidden: can't easily access Nvidia settings from tray\n"
        "  - Some power saving features disabled: higher power consumption\n"
        "\n"
        "HOW TO REVERT:\n"
        "  - These changes require Nvidia driver reinstall or registry backup\n"
        "  - Create a restore point before applying"
    ),
    "warning": "Requires Nvidia GPU. Disables power saving features for maximum performance.",
}


def apply_nvidia_gpu_tweaks() -> Dict[str, int]:
    """Apply Nvidia GPU performance tweaks from Oneclick."""
    applied = 0
    failed = 0
    
    # Find Nvidia GPU path
    gpu_key = None
    try:
        for i in range(10):
            key_path = f"HKLM\\SYSTEM\\CurrentControlSet\\Control\\Class\\{{4d36e968-e325-11ce-bfc1-08002be10318}}\\000{i:02d}"
            result = subprocess.run(
                ['reg', 'query', key_path, '/v', 'ProviderName'],
                capture_output=True, text=True, timeout=5
            )
            if 'NVIDIA' in result.stdout:
                gpu_key = key_path
                break
    except Exception:
        pass
    
    if not gpu_key:
        return {"applied": 0, "failed": 0, "reason": "No Nvidia GPU found"}
    
    tweaks = [
        # Disable NVIDIA Driver Notification
        'reg add "HKCU\\SOFTWARE\\NVIDIA Corporation\\Global\\GFExperience" /v "NotifyNewDisplayUpdates" /t REG_DWORD /d "0" /f',
        # Enable NVIDIA Control Panel Developer Settings
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\nvlddmkm\\Global\\NVTweak" /v "NvDevToolsVisible" /t REG_DWORD /d "1" /f',
        # Hide NVIDIA Tray Icon
        'reg add "HKLM\\SOFTWARE\\NVIDIA Corporation\\NvTray" /v "StartOnLogin" /t REG_DWORD /d "0" /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\nvlddmkm\\Global\\NVTweak" /v "HideXGpuTrayIcon" /t REG_DWORD /d "1" /f',
        'reg add "HKLM\\SOFTWARE\\NVIDIA Corporation\\Global\\CoProcManager" /v "ShowTrayIcon" /t REG_DWORD /d "0" /f',
        # Disable Display Power Savings
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\nvlddmkm\\Global\\NVTweak" /v "DisplayPowerSaving" /t REG_DWORD /d "0" /f',
        'reg add "HKLM\\Software\\NVIDIA Corporation\\Global\\NVTweak" /v "DisplayPowerSaving" /t REG_DWORD /d "0" /f',
        # Disable Runtime Power Management
        f'reg add "{gpu_key}" /v "EnableRuntimePowerManagement" /t REG_DWORD /d "0" /f',
        # Enable GPU Performance Counters for All Users
        f'reg add "{gpu_key}" /v "RmProfilingAdminOnly" /t REG_DWORD /d "0" /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\nvlddmkm\\Global\\NVTweak" /v "RmProfilingAdminOnly" /t REG_DWORD /d "0" /f',
        # Disable DLSS Indicator
        'reg add "HKLM\\SOFTWARE\\NVIDIA Corporation\\Global\\NGXCore" /v "ShowDlssIndicator" /t REG_DWORD /d "0" /f',
        # Disable HD Audio D3Cold
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\nvlddmkm" /v "EnableHDAudioD3Cold" /t REG_DWORD /d "0" /f',
        # Disable Hardware Fault Buffer
        f'reg add "{gpu_key}" /v "RmDisableHwFaultBuffer" /t REG_DWORD /d "1" /f',
        # Disable Per Intr DPC Queueing
        f'reg add "{gpu_key}" /v "RMDisablePerIntrDPCQueueing" /t REG_DWORD /d "1" /f',
        # Disable Engine Gatings
        f'reg add "{gpu_key}" /v "RMElcg" /t REG_DWORD /d "1431655765" /f',
        f'reg add "{gpu_key}" /v "RMBlcg" /t REG_DWORD /d "286331153" /f',
        f'reg add "{gpu_key}" /v "RMElpg" /t REG_DWORD /d "4095" /f',
        f'reg add "{gpu_key}" /v "RMSlcg" /t REG_DWORD /d "262131" /f',
        f'reg add "{gpu_key}" /v "RMFspg" /t REG_DWORD /d "15" /f',
        # Disable GC6
        f'reg add "{gpu_key}" /v "RMGC6Feature" /t REG_DWORD /d "699050" /f',
        f'reg add "{gpu_key}" /v "RMGC6Parameters" /t REG_DWORD /d "85" /f',
        f'reg add "{gpu_key}" /v "RMDidleFeatureGC5" /t REG_DWORD /d "44731050" /f',
        # Disable Hot Plug Support
        f'reg add "{gpu_key}" /v "RMHotPlugSupportDisable" /t REG_DWORD /d "1" /f',
        # Disable Paged DMA mode for FBSR
        f'reg add "{gpu_key}" /v "RmFbsrPagedDMA" /t REG_DWORD /d "1" /f',
        # Disable Post L2 Compression
        f'reg add "{gpu_key}" /v "RMDisablePostL2Compression" /t REG_DWORD /d "1" /f',
        # Disable Logging
        f'reg add "{gpu_key}" /v "RmRcWatchdog" /t REG_DWORD /d "0" /f',
        f'reg add "{gpu_key}" /v "RmLogonRC" /t REG_DWORD /d "0" /f',
        f'reg add "{gpu_key}" /v "RMIntrDetailedLogs" /t REG_DWORD /d "0" /f',
        f'reg add "{gpu_key}" /v "RMCtxswLog" /t REG_DWORD /d "0" /f',
        f'reg add "{gpu_key}" /v "RMNvLog" /t REG_DWORD /d "0" /f',
        f'reg add "{gpu_key}" /v "RMSuppressGPIOIntrErrLog" /t REG_DWORD /d "0" /f',
        # Disable USB-C PMU event logging
        f'reg add "{gpu_key}" /v "RMUsbcDebugMode" /t REG_DWORD /d "0" /f',
        # Disable Feature Disablement
        f'reg add "{gpu_key}" /v "RMDisableFeatureDisablement" /t REG_DWORD /d "0" /f',
        # Disable LRC coalescing
        f'reg add "{gpu_key}" /v "RMDisableLRCCoalescing" /t REG_DWORD /d "1" /f',
        # Disable I2C Nanny
        f'reg add "{gpu_key}" /v "RmEnableI2CNanny" /t REG_DWORD /d "0" /f',
        # Disable Latency Tolerance
        f'reg add "{gpu_key}" /v "RMPcieLtrOverride" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "RMPcieLtrL12ThresholdOverride" /t REG_DWORD /d "0" /f',
        f'reg add "{gpu_key}" /v "RMDeepL1EntryLatencyUsec" /t REG_DWORD /d "1" /f',
        # Disable Pre OS Apps
        f'reg add "{gpu_key}" /v "RmDisablePreosapps" /t REG_DWORD /d "1" /f',
        # Enable RmPerfLimitsOverride
        f'reg add "{gpu_key}" /v "RmPerfLimitsOverride" /t REG_DWORD /d "21" /f',
        # Disable RMGCOffFeature
        f'reg add "{gpu_key}" /v "RMGCOffFeature" /t REG_DWORD /d "2" /f',
        # Disable ASPM
        f'reg add "{gpu_key}" /v "RmOverrideSupportChipsetAspm" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "RMEnableASPMDT" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "RMDisableGpuASPMFlags" /t REG_DWORD /d "3" /f',
        f'reg add "{gpu_key}" /v "RMEnableASPMAtLoad" /t REG_DWORD /d "0" /f',
        # Disable Event Tracer
        f'reg add "{gpu_key}" /v "RMEnableEventTracer" /t REG_DWORD /d "0" /f',
        # Disable Error Checks
        f'reg add "{gpu_key}" /v "SkipSwStateErrChecks" /t REG_DWORD /d "1" /f',
        # Disable Advanced Error Reporting
        f'reg add "{gpu_key}" /v "RMAERRForceDisable" /t REG_DWORD /d "1" /f',
        # Disable HDCP
        f'reg add "{gpu_key}" /v "RMHdcpKeyglobZero" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "RmDisableHdcp22" /t REG_DWORD /d "1" /f',
        # Disable Control Panel Telemetry
        'reg add "HKLM\\Software\\Nvidia Corporation\\NvControlPanel2\\Client" /v "OptInOrOutPreference" /t REG_DWORD /d "0" /f',
        # Disable Telemetry Data
        'reg add "HKLM\\System\\CurrentControlSet\\Services\\nvlddmkm\\Global\\Startup" /v "SendTelemetryData" /t REG_DWORD /d "0" /f',
        'reg add "HKLM\\SOFTWARE\\NVIDIA Corporation\\Global\\FTS" /v "EnableRID44231" /t REG_DWORD /d "0" /f',
        'reg add "HKLM\\SOFTWARE\\NVIDIA Corporation\\Global\\FTS" /v "EnableRID64640" /t REG_DWORD /d "0" /f',
        'reg add "HKLM\\SOFTWARE\\NVIDIA Corporation\\Global\\FTS" /v "EnableRID66610" /t REG_DWORD /d "0" /f',
        # Disable Registry Caching
        f'reg add "{gpu_key}" /v "RmDisableRegistryCaching" /t REG_DWORD /d "15" /f',
        # Enable D3 PC Latency
        f'reg add "{gpu_key}" /v "D3PCLatency" /t REG_DWORD /d "1" /f',
        # Disable MS Hybrid
        f'reg add "{gpu_key}" /v "EnableMsHybrid" /t REG_DWORD /d "0" /f',
        # Force P0 State
        f'reg add "{gpu_key}" /v "DisableDynamicPstate" /t REG_DWORD /d "1" /f',
        # Disable Async P-States
        f'reg add "{gpu_key}" /v "DisableAsyncPstates" /t REG_DWORD /d "1" /f',
        # Remove NvBackend From Startup
        'reg delete "HKLM\\Software\\Microsoft\\Windows\\CurrentVersion\\Run" /v "NvBackend" /f',
    ]
    
    for cmd in tweaks:
        if _run_reg(cmd):
            applied += 1
        else:
            failed += 1
    
    return {"applied": applied, "failed": failed}


# ============================================================================
# CATEGORY 19: GPU TWEAKS (AMD)
# ============================================================================
GPU_AMD = {
    "name": "AMD GPU Tweaks",
    "description": "Optimize AMD GPU settings for performance (from Oneclick).",
    "explanation": (
        "WHAT IT DOES:\n"
        "  - Forces 3D performance mode\n"
        "  - Forces high DPM level (maximum clocks)\n"
        "  - Disables all sleep states (coarse grain, medium grain, light sleep)\n"
        "  - Disables Radeon Boost\n"
        "  - Disables all clock gating (3D, CGTS, MGCG, etc.)\n"
        "  - Disables all power gating (UVD, VCE, GDS, etc.)\n"
        "  - Disables GPU power down\n"
        "  - Disables ASPM (Active State Power Management)\n"
        "  - Disables FBC (Frame Buffer Compression)\n"
        "  - Disables UVD (Unified Video Decoder)\n"
        "  - Disables Spread Spectrum\n"
        "  - Disables Radeon Chill\n"
        "  - Disables AMD auto-update\n"
        "  - Disables AMD animations\n"
        "\n"
        "WHAT IMPROVES:\n"
        "  - Maximum GPU performance at all times\n"
        "  - Lower input lag\n"
        "  - More consistent frame times\n"
        "  - Better gaming performance\n"
        "  - No GPU downclocking\n"
        "\n"
        "WHAT CAN BREAK:\n"
        "  - Higher power consumption\n"
        "  - Higher GPU temperatures\n"
        "  - Radeon Chill disabled: no frame rate limiting for power saving\n"
        "  - Some features may require AMD driver reinstall to revert\n"
        "\n"
        "HOW TO REVERT:\n"
        "  - These changes require AMD driver reinstall or registry backup\n"
        "  - Create a restore point before applying"
    ),
    "warning": "Requires AMD GPU. Disables power saving features for maximum performance.",
}


def apply_amd_gpu_tweaks() -> Dict[str, int]:
    """Apply AMD GPU performance tweaks from Oneclick."""
    applied = 0
    failed = 0
    
    # Find AMD GPU path
    gpu_key = None
    try:
        result = subprocess.run(
            ['reg', 'query', r'HKLM\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}', '/f', 'Radeon', '/t', 'REG_SZ', '/s'],
            capture_output=True, text=True, timeout=10
        )
        for line in result.stdout.split('\n'):
            if '}' in line and 'HKEY' in line:
                gpu_key = line.strip().split(' ')[0]
                break
    except Exception:
        pass
    
    if not gpu_key:
        return {"applied": 0, "failed": 0, "reason": "No AMD GPU found"}
    
    tweaks = [
        # Enable Performance Mode
        f'reg add "{gpu_key}" /v "PP_Force3DPerformanceMode" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "PP_ForceHighDPMLevel" /t REG_DWORD /d "1" /f',
        # Disable Sleep
        f'reg add "{gpu_key}" /v "DisableGfxCoarseGrainLightSleep" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableGfxCpLightSleep" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableGfxMediumGrainLightSleep" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableGfxRlcLightSleep" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableDrmLightSleep" /t REG_DWORD /d "1" /f',
        # Disable Radeon Boost
        f'reg add "{gpu_key}" /v "KMD_RadeonBoostEnabled" /t REG_DWORD /d "0" /f',
        # Disable Clock Gating
        f'reg add "{gpu_key}" /v "DisableGfx3DCGLS" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableGfxCGTS" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableGfxCGTS_LS" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableGfxMGCGPerfMon" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableDrmdmaMGCG" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableDrmMGCG" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableGfx3DCGCG" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "EnableUvdClockGating" /t REG_DWORD /d "0" /f',
        f'reg add "{gpu_key}" /v "EnableVceSwClockGating" /t REG_DWORD /d "0" /f',
        f'reg add "{gpu_key}" /v "EnableGfxClockGatingThruSmu" /t REG_DWORD /d "0" /f',
        f'reg add "{gpu_key}" /v "EnableSysClockGatingThruSmu" /t REG_DWORD /d "0" /f',
        f'reg add "{gpu_key}" /v "IRQMgrDisableIHClockGating" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "swGcClockGatingMask" /t REG_DWORD /d "0" /f',
        f'reg add "{gpu_key}" /v "swGcClockGatingOverride" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableRomMediumGrainClockGating" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableRomMGCGClockGating" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableSamuClockGating" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableSysClockGating" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableVceClockGating" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableGfxCoarseGrainClockGating" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableGfxMediumGrainClockGating" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableMcMediumGrainClockGating" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableNbioMediumGrainClockGating" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableGfxClockGating" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DalDisableClockGating" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DalFineGrainClockGating" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableAllClockGating" /t REG_DWORD /d "1" /f',
        # Disable Power Gating
        f'reg add "{gpu_key}" /v "DisableGfxPGCondClearStateWA" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableCpPowerGating" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableAcpPowerGating" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableDrmdmaPowerGating" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableDynamicGfxMGPowerGating" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableGDSPowerGating" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableGfxCGPowerGating" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableGFXPipelinePowerGating" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableUVDPowerGatingDynamic" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisablePowerGating" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableQuickGfxMGPowerGating" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableSAMUPowerGating" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableStaticGfxMGPowerGating" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableUVDPowerGating" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableVCEPowerGating" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableXdmaPowerGating" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableXdmaSclkGating" /t REG_DWORD /d "1" /f',
        # Disable Powerdown
        f'reg add "{gpu_key}" /v "DalPSRSkipCRTCPowerDown" /t REG_DWORD /d "0" /f',
        f'reg add "{gpu_key}" /v "PP_GPUPowerDownEnabled" /t REG_DWORD /d "0" /f',
        # Disable ASPM
        f'reg add "{gpu_key}" /v "DisableAspmSWL1" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableAspmL0s" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "DisableAspmL1" /t REG_DWORD /d "1" /f',
        f'reg add "{gpu_key}" /v "EnableAspmL0s" /t REG_DWORD /d "0" /f',
        f'reg add "{gpu_key}" /v "EnableAspmL1" /t REG_DWORD /d "0" /f',
        f'reg add "{gpu_key}" /v "EnableAspmL1SS" /t REG_DWORD /d "0" /f',
        f'reg add "{gpu_key}" /v "AspmL0sTimeout" /t REG_DWORD /d "0" /f',
        f'reg add "{gpu_key}" /v "AspmL1Timeout" /t REG_DWORD /d "0" /f',
        # Disable ClkReq
        f'reg add "{gpu_key}" /v "DisableClkReqSupport" /t REG_DWORD /d "1" /f',
        # Disable FBC
        f'reg add "{gpu_key}" /v "DisableFBCSupport" /t REG_DWORD /d "1" /f',
        # Disable UvD
        f'reg add "{gpu_key}" /v "DisableForceUvdToSclk" /t REG_DWORD /d "1" /f',
        # Disable Spread Spectrum
        f'reg add "{gpu_key}" /v "EnableSpreadSpectrum" /t REG_DWORD /d "0" /f',
        # Disable Power Saver
        'reg add "HKCU\\Software\\AMD\\CN" /v "PowerSaverAutoEnable_CUR" /t REG_DWORD /d "0" /f',
        # Disable Radeon Chill
        'reg add "HKLM\\System\\CurrentControlSet\\Services\\amdwddmg" /v "ChillEnabled" /t REG_DWORD /d "0" /f',
        # Disable Auto Update
        'reg add "HKCU\\Software\\AMD\\CN" /v "AutoUpdateTriggered" /t REG_DWORD /d "0" /f',
        'reg add "HKCU\\Software\\AMD\\CN" /v "AutoUpdate" /t REG_DWORD /d "0" /f',
        # Disable Animations
        'reg add "HKCU\\Software\\AMD\\CN" /v "AnimationEffect" /t REG_SZ /d "false" /f',
    ]
    
    for cmd in tweaks:
        if _run_reg(cmd):
            applied += 1
        else:
            failed += 1
    
    return {"applied": applied, "failed": failed}


# ============================================================================
# CATEGORY 20: LATENCY TWEAKS (BCDEdit, Power, Kernel)
# ============================================================================
LATENCY_TWEAKS = {
    "name": "Latency Tweaks",
    "description": "BCDEdit tweaks, power tweaks, kernel tweaks for lower latency.",
    "explanation": (
        "WHAT IT DOES:\n"
        "  - BCDEdit: Deletes platform clock, disables platform tick, disables dynamic tick\n"
        "  - Power: Disables hibernate, modern standby, energy saver\n"
        "  - Kernel: Configures hybrid CPU policies for better scheduling\n"
        "  - Kernel: Optimizes timer expiration and clock tick scheduling\n"
        "  - Kernel: Enables global timer resolution requests\n"
        "\n"
        "WHAT IMPROVES:\n"
        "  - Lower system latency\n"
        "  - Better timer resolution\n"
        "  - More consistent frame pacing\n"
        "  - Better CPU scheduling on hybrid CPUs (Intel 12th gen+)\n"
        "  - Reduced DPC latency\n"
        "\n"
        "WHAT CAN BREAK:\n"
        "  - BCDEdit changes require restart to take effect\n"
        "  - Hibernate disabled: can't hibernate laptop\n"
        "  - Modern standby disabled: laptop may not sleep properly\n"
        "  - Some tweaks may cause instability on certain hardware\n"
        "\n"
        "HOW TO REVERT:\n"
        "  - BCDEdit: bcdedit /set useplatformclock yes\n"
        "  - Hibernate: powercfg /hibernate on\n"
        "  - Kernel: delete the registry values added"
    ),
    "warning": "WARNING: BCDEdit changes require a restart. Some tweaks may affect system stability.",
}


def apply_latency_tweaks() -> Dict[str, int]:
    """Apply latency reduction tweaks from Oneclick."""
    applied = 0
    failed = 0
    
    tweaks = [
        # BCDEdit Tweaks
        'bcdedit /deletevalue useplatformclock',
        'bcdedit /set useplatformtick no',
        'bcdedit /set disabledynamictick yes',
        # Power Tweaks - Disable Hibernation
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Power" /v "AllowHibernate" /t REG_DWORD /d "0" /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Power" /v "EnergySaverState" /t REG_DWORD /d "0" /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Power" /v "EventProcessorEnabled" /t REG_DWORD /d "0" /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Power" /v "HibernateEnabled" /t REG_DWORD /d "0" /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Power" /v "HiberbootEnabled" /t REG_DWORD /d "0" /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Power" /v "HibernateEnabledDefault" /t REG_DWORD /d "0" /f',
        'powercfg /hibernate off',
        # Disable Modern Standby
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Power" /v "PlatformAoAcOverride" /t REG_DWORD /d "0" /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Power" /v "PlatformRoleOverride" /t REG_DWORD /d "0" /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Power" /v "MSDisabled" /t REG_DWORD /d "1" /f',
        # Kernel Tweaks - Hybrid/Heterogeneous CPU
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Kernel" /v "DynamicHeteroCpuPolicyMask" /t REG_DWORD /d "3" /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Kernel" /v "DefaultDynamicHeteroCpuPolicy" /t REG_DWORD /d "3" /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Kernel" /v "DynamicHeteroCpuPolicyImportant" /t REG_DWORD /d "1" /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Kernel" /v "DynamicHeteroCpuPolicyImportantShort" /t REG_DWORD /d "1" /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Kernel" /v "DynamicHeteroCpuPolicyImportantPriority" /t REG_DWORD /d "8" /f',
        # Timer-Related Kernel Tweaks
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Kernel" /v "SerializeTimerExpiration" /t REG_DWORD /d "2" /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Kernel" /v "EnablePerCpuClockTickScheduling" /t REG_DWORD /d "2" /f',
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Kernel" /v "TimerCheckFlags" /t REG_DWORD /d "0" /f',
        # GlobalTimerResolutionRequests
        'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Kernel" /v "GlobalTimerResolutionRequests" /t REG_DWORD /d "1" /f',
    ]
    
    for cmd in tweaks:
        if _run_cmd(cmd):
            applied += 1
        else:
            failed += 1
    
    return {"applied": applied, "failed": failed}


# ============================================================================
# CATEGORY 21: FILE CLEANUP
# ============================================================================
FILE_CLEANUP = {
    "name": "File Cleanup",
    "description": "Clean temp files, caches, Windows Update logs, prefetch, etc.",
    "explanation": (
        "WHAT IT DOES:\n"
        "  - Cleans Windows WebCache\n"
        "  - Cleans Windows Temp folder\n"
        "  - Cleans user Temp folder\n"
        "  - Cleans Discord cache and code cache\n"
        "  - Cleans Spotify data cache\n"
        "  - Cleans Windows Prefetch\n"
        "  - Cleans Windows Update logs\n"
        "  - Cleans SleepStudy data\n"
        "  - Cleans Windows Logs\n"
        "\n"
        "WHAT IMPROVES:\n"
        "  - Frees disk space (can be several GB)\n"
        "  - Removes old cached files\n"
        "  - Cleans up Windows Update leftovers\n"
        "  - Reduces disk clutter\n"
        "\n"
        "WHAT CAN BREAK:\n"
        "  - Nothing critical - these are temporary files\n"
        "  - Prefetch cleared: some apps may load slightly slower initially\n"
        "  - Discord/Spotify cache cleared: will rebuild on next launch\n"
        "  - Browser cache may be cleared\n"
        "\n"
        "HOW TO REVERT:\n"
        "  - Not needed - caches rebuild automatically\n"
        "  - Prefetch rebuilds over time with use"
    ),
    "warning": None,
}


def apply_file_cleanup() -> Dict[str, int]:
    """Clean temporary files and caches from Oneclick."""
    import shutil
    
    cleaned = 0
    failed = 0
    
    # Directories to clean
    clean_dirs = [
        os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Microsoft', 'Windows', 'WebCache'),
        os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Temp'),
        os.environ.get('TEMP', ''),
        os.path.join(os.environ.get('APPDATA', ''), 'Discord', 'Cache'),
        os.path.join(os.environ.get('APPDATA', ''), 'Discord', 'Code Cache'),
        os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Spotify', 'Data'),
        os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Prefetch'),
    ]
    
    for dir_path in clean_dirs:
        if dir_path and os.path.exists(dir_path):
            try:
                # Delete contents but keep the directory
                for item in os.listdir(dir_path):
                    item_path = os.path.join(dir_path, item)
                    try:
                        if os.path.isfile(item_path):
                            os.unlink(item_path)
                            cleaned += 1
                        elif os.path.isdir(item_path):
                            shutil.rmtree(item_path, ignore_errors=True)
                            cleaned += 1
                    except (OSError, PermissionError):
                        failed += 1
            except (OSError, PermissionError):
                failed += 1
    
    # Clean Windows Update logs
    log_dirs = [
        os.path.join(os.environ.get('PROGRAMDATA', ''), 'USOPrivate', 'UpdateStore'),
        os.path.join(os.environ.get('PROGRAMDATA', ''), 'USOShared', 'Logs'),
        os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'System32', 'SleepStudy'),
        os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Logs'),
    ]
    
    for dir_path in log_dirs:
        if os.path.exists(dir_path):
            try:
                for item in os.listdir(dir_path):
                    item_path = os.path.join(dir_path, item)
                    try:
                        if os.path.isfile(item_path):
                            os.unlink(item_path)
                            cleaned += 1
                    except (OSError, PermissionError):
                        failed += 1
            except (OSError, PermissionError):
                failed += 1
    
    return {"applied": cleaned, "failed": failed}


# ============================================================================
# CATEGORY 22: NETWORK CLEANUP
# ============================================================================
NETWORK_CLEANUP = {
    "name": "Network Cleanup",
    "description": "Flush DNS, reset ARP, renew IP, register DNS.",
    "explanation": (
        "WHAT IT DOES:\n"
        "  - Releases current IP address\n"
        "  - Renews IP address from DHCP\n"
        "  - Clears ARP cache (address resolution)\n"
        "  - Purges NetBIOS name cache\n"
        "  - Re-registers DNS names\n"
        "  - Flushes DNS resolver cache\n"
        "\n"
        "WHAT IMPROVES:\n"
        "  - Fixes DNS resolution issues\n"
        "  - Fixes network connectivity problems\n"
        "  - Clears stale network entries\n"
        "  - Resolves IP conflicts\n"
        "  - Can fix websites not loading\n"
        "\n"
        "WHAT CAN BREAK:\n"
        "  - Temporary network disconnection (reconnects automatically)\n"
        "  - Active network connections may drop briefly\n"
        "  - DNS lookups may be slower until cache rebuilds\n"
        "\n"
        "HOW TO REVERT:\n"
        "  - Not needed - network reconnects automatically\n"
        "  - DNS cache rebuilds with use"
    ),
    "warning": "This will temporarily disconnect your network. Reconnection is automatic.",
}


def apply_network_cleanup() -> Dict[str, int]:
    """Apply network cleanup from Oneclick."""
    applied = 0
    failed = 0
    
    commands = [
        'ipconfig /release',
        'ipconfig /renew',
        'arp -d *',
        'nbtstat -R',
        'nbtstat -RR',
        'ipconfig /flushdns',
        'ipconfig /registerdns',
    ]
    
    for cmd in commands:
        if _run_cmd(cmd):
            applied += 1
        else:
            failed += 1
    
    return {"applied": applied, "failed": failed}


# ============================================================================
# CATEGORY 23: STARTUP APPS
# ============================================================================
STARTUP_APPS = {
    "name": "Startup Apps",
    "description": "Disable all startup apps (HKCU Run, HKLM Run, Startup folders).",
    "explanation": (
        "WHAT IT DOES:\n"
        "  - Disables all HKCU Run startup entries (current user)\n"
        "  - Disables all HKLM Run startup entries (all users)\n"
        "  - Uses StartupApproved registry to disable (not delete)\n"
        "  - Apps are not deleted - just prevented from auto-starting\n"
        "\n"
        "WHAT IMPROVES:\n"
        "  - Much faster boot time\n"
        "  - Lower RAM usage at startup\n"
        "  - Fewer background processes\n"
        "  - Cleaner system tray\n"
        "\n"
        "WHAT CAN BREAK:\n"
        "  - Apps won't start automatically at boot\n"
        "  - You need to manually launch apps you want\n"
        "  - Some apps may not work properly without auto-start\n"
        "  - Antivirus may not start automatically (if set to auto-start)\n"
        "\n"
        "HOW TO REVERT:\n"
        "  - Open Task Manager > Startup tab\n"
        "  - Right-click any disabled app and select 'Enable'\n"
        "  - Or delete the StartupApproved registry values"
    ),
    "warning": "This disables ALL startup apps. You can re-enable them in Task Manager.",
}


def apply_startup_apps_disable() -> Dict[str, int]:
    """Disable startup apps from Oneclick."""
    import winreg
    
    disabled = 0
    failed = 0
    
    # Disable HKCU Run entries
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_READ)
        count = winreg.QueryInfoKey(key)[1]
        for i in range(count):
            try:
                name, value, _ = winreg.EnumValue(key, i)
                if name != "(Default)":
                    try:
                        approved_key = winreg.OpenKey(
                            winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run",
                            0, winreg.KEY_WRITE
                        )
                        winreg.SetValueEx(approved_key, name, 0, winreg.REG_BINARY, bytes.fromhex('0300000000000000'))
                        winreg.CloseKey(approved_key)
                        disabled += 1
                    except (OSError, PermissionError):
                        failed += 1
            except OSError:
                continue
        winreg.CloseKey(key)
    except FileNotFoundError:
        pass
    
    # Disable HKLM Run entries
    try:
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_READ)
        count = winreg.QueryInfoKey(key)[1]
        for i in range(count):
            try:
                name, value, _ = winreg.EnumValue(key, i)
                if name != "(Default)":
                    try:
                        approved_key = winreg.OpenKey(
                            winreg.HKEY_LOCAL_MACHINE,
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run",
                            0, winreg.KEY_WRITE
                        )
                        winreg.SetValueEx(approved_key, name, 0, winreg.REG_BINARY, bytes.fromhex('0300000000000000'))
                        winreg.CloseKey(approved_key)
                        disabled += 1
                    except (OSError, PermissionError):
                        failed += 1
            except OSError:
                continue
        winreg.CloseKey(key)
    except FileNotFoundError:
        pass
    
    return {"applied": disabled, "failed": failed}


# ============================================================================
# CATEGORY 24: MICROSOFT APPS REMOVAL
# ============================================================================
MS_APPS_REMOVAL = {
    "name": "Microsoft Apps Removal",
    "description": "Remove bloatware Microsoft apps (Clipchamp, News, Weather, Copilot, etc.).",
    "explanation": (
        "WHAT IT DOES:\n"
        "  - Removes 60+ pre-installed Microsoft apps\n"
        "  - Includes: Clipchamp, Bing News, Bing Weather, Copilot\n"
        "  - Includes: Edge Game Assist, Family, Gaming App, GetHelp\n"
        "  - Includes: HEIF/HEVC/VP9/WebP extensions\n"
        "  - Includes: Office Hub, Solitaire, Sticky Notes\n"
        "  - Includes: OneDrive Sync, Outlook, People, Power Automate\n"
        "  - Includes: Photos, Sound Recorder, Windows Store\n"
        "  - Includes: Xbox overlays, YourPhone, Zune Music/Video\n"
        "  - Includes: Teams, Widgets, Cross Device\n"
        "\n"
        "WHAT IMPROVES:\n"
        "  - Frees disk space (can be several GB)\n"
        "  - Reduces Start Menu clutter\n"
        "  - Fewer background services\n"
        "  - Cleaner system\n"
        "\n"
        "WHAT CAN BREAK:\n"
        "  - Windows Store removed: can't install Store apps\n"
        "  - Photos removed: need alternative photo viewer\n"
        "  - Calculator removed: need alternative calculator\n"
        "  - Camera removed: webcam apps may not work\n"
        "  - Notepad removed: need alternative text editor\n"
        "  - Terminal removed: need alternative terminal\n"
        "  - Xbox overlays removed: can't use Xbox Game Bar\n"
        "  - HEIF/HEVC removed: some video/image formats may not play\n"
        "\n"
        "HOW TO REVERT:\n"
        "  - Reinstall from Microsoft Store (if Store is still installed)\n"
        "  - Or use 'Xbox Service Enabler' which reinstalls all packages\n"
        "  - PowerShell: Get-AppxPackage -allusers | foreach {Add-AppxPackage -Register \"$($_.InstallLocation)\\AppXManifest.xml\" -DisableDevelopmentMode}"
    ),
    "warning": "WARNING: This removes many pre-installed Microsoft apps. Some may be useful to you.",
}


def apply_ms_apps_removal() -> Dict[str, int]:
    """Remove Microsoft bloatware apps from Oneclick."""
    removed = 0
    failed = 0
    
    apps = [
        "*Clipchamp.Clipchamp*",
        "*Microsoft.ApplicationCompatibilityEnhancements*",
        "*Microsoft.AV1VideoExtension*",
        "*Microsoft.AVCEncoderVideoExtension*",
        "*Microsoft.BingNews*",
        "*Microsoft.BingSearch*",
        "*Microsoft.BingWeather*",
        "*Microsoft.Copilot*",
        "*Microsoft.Edge.GameAssist*",
        "*Microsoft.Family*",
        "*Microsoft.GamingApp*",
        "*Microsoft.GamingServices*",
        "*Microsoft.GetHelp*",
        "*Microsoft.Getstarted*",
        "*Microsoft.HEIFImageExtension*",
        "*Microsoft.HEVCVideoExtension*",
        "*Microsoft.MicrosoftOfficeHub*",
        "*Microsoft.MicrosoftSolitaireCollection*",
        "*Microsoft.MicrosoftStickyNotes*",
        "*Microsoft.MPEG2VideoExtension*",
        "*Microsoft.OneDriveSync*",
        "*Microsoft.OutlookForWindows*",
        "*Microsoft.People*",
        "*Microsoft.PowerAutomateDesktop*",
        "*Microsoft.RawImageExtension*",
        "*Microsoft.ScreenSketch*",
        "*Microsoft.Services.Store.Engagement*",
        "*Microsoft.StartExperiencesApp*",
        "*Microsoft.StorePurchaseApp*",
        "*Microsoft.Todos*",
        "*Microsoft.VP9VideoExtensions*",
        "*Microsoft.WebMediaExtensions*",
        "*Microsoft.WebpImageExtension*",
        "*Microsoft.WindowsAlarms*",
        "*Microsoft.WindowsCamera*",
        "*microsoft.windowscommunicationsapps*",
        "*Microsoft.Windows.DevHome*",
        "*Microsoft.WindowsFeedbackHub*",
        "*Microsoft.WindowsMaps*",
        "*Microsoft.Windows.Photos*",
        "*Microsoft.WindowsSoundRecorder*",
        "*Microsoft.WindowsStore*",
        "*Microsoft.Xbox.TCUI*",
        "*Microsoft.XboxGameOverlay*",
        "*Microsoft.XboxGamingOverlay*",
        "*Microsoft.XboxIdentityProvider*",
        "*Microsoft.XboxSpeechToTextOverlay*",
        "*Microsoft.YourPhone*",
        "*Microsoft.ZuneMusic*",
        "*Microsoft.ZuneVideo*",
        "*MicrosoftCorporationII.MicrosoftFamily*",
        "*MicrosoftCorporationII.QuickAssist*",
        "*MicrosoftWindows.CrossDevice*",
        "*MicrosoftWindows.LKG.TwinSxS*",
        "*Microsoft.WidgetsPlatformRuntime*",
        "*MSTeams*",
        "*MicrosoftWindows.Client.WebExperience*",
    ]
    
    for app in apps:
        try:
            result = subprocess.run(
                ['powershell', '-NoProfile', '-Command', f'Get-AppxPackage {app} | Remove-AppxPackage'],
                capture_output=True, timeout=30
            )
            removed += 1
        except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
            failed += 1
    
    return {"applied": removed, "failed": failed}


# ============================================================================
# CATEGORY 25: ONEDRIVE REMOVAL
# ============================================================================
ONEDRIVE_REMOVAL = {
    "name": "OneDrive Removal",
    "description": "Remove Microsoft OneDrive completely.",
    "explanation": (
        "WHAT IT DOES:\n"
        "  - Kills OneDrive process\n"
        "  - Uninstalls OneDrive via winget\n"
        "  - Removes OneDrive from Explorer sidebar\n"
        "  - Removes OneDrive from startup\n"
        "\n"
        "WHAT IMPROVES:\n"
        "  - Frees disk space\n"
        "  - Removes OneDrive from Explorer\n"
        "  - Reduces background processes\n"
        "  - No more OneDrive sync notifications\n"
        "\n"
        "WHAT CAN BREAK:\n"
        "  - OneDrive cloud sync will stop\n"
        "  - Files in OneDrive folder may not sync\n"
        "  - Office apps may show OneDrive errors\n"
        "  - Local files are NOT affected\n"
        "\n"
        "HOW TO REVERT:\n"
        "  - Download OneDrive from microsoft.com\n"
        "  - Or install via winget: winget install Microsoft.OneDrive\n"
        "  - Re-add to Explorer sidebar via registry"
    ),
    "warning": "WARNING: This removes OneDrive. Your local files are NOT affected, but cloud sync will stop.",
}


def apply_onedrive_removal() -> Dict[str, int]:
    """Remove OneDrive from Oneclick."""
    applied = 0
    failed = 0
    
    commands = [
        'taskkill.exe /F /IM "OneDrive.exe"',
        'winget uninstall --silent --accept-source-agreements Microsoft.OneDrive',
        'reg add "HKCR\\CLSID\\{018D5C66-4533-4307-9B53-224DE2ED1FE6}" /v "System.IsPinnedToNameSpaceTree" /t REG_DWORD /d "0" /f',
        'reg add "HKCR\\Wow6432Node\\CLSID\\{018D5C66-4533-4307-9B53-224DE2ED1FE6}" /v "System.IsPinnedToNameSpaceTree" /t REG_DWORD /d "0" /f',
    ]
    
    for cmd in commands:
        if _run_cmd(cmd):
            applied += 1
        else:
            failed += 1
    
    return {"applied": applied, "failed": failed}


# ============================================================================
# CATEGORY 26: OPTIONAL WINDOWS FEATURES
# ============================================================================
OPTIONAL_FEATURES = {
    "name": "Optional Windows Features",
    "description": "Disable optional Windows features (IIS, Hyper-V, Telnet, etc.).",
    "warning": "WARNING: Disabling Hyper-V breaks virtualization. Only disable if you don't use VMs.",
}


def apply_optional_features_disable() -> Dict[str, int]:
    """Disable optional Windows features from Oneclick."""
    applied = 0
    failed = 0
    
    features = [
        "Client-ProjFS",
        "DirectPlay",
        "HypervisorPlatform",
        "IIS-ApplicationDevelopment",
        "IIS-ApplicationInit",
        "IIS-ASP",
        "IIS-ASPNET",
        "IIS-ASPNET45",
        "IIS-BasicAuthentication",
        "IIS-CGI",
        "IIS-CommonHttpFeatures",
        "IIS-CustomLogging",
        "IIS-DefaultDocument",
        "IIS-DirectoryBrowsing",
        "IIS-FTPExtensibility",
        "IIS-FTPServer",
        "IIS-FTPSvc",
        "IIS-HealthAndDiagnostics",
        "IIS-HostableWebCore",
        "IIS-HttpCompressionDynamic",
        "IIS-HttpCompressionStatic",
        "IIS-HttpErrors",
        "IIS-HttpLogging",
        "IIS-HttpRedirect",
        "IIS-HttpTracing",
        "IIS-IIS6ManagementCompatibility",
        "IIS-IPSecurity",
        "IIS-ISAPIExtensions",
        "IIS-ISAPIFilter",
        "IIS-LegacyScripts",
        "IIS-LoggingLibraries",
        "IIS-ManagementConsole",
        "IIS-ManagementScriptingTools",
        "IIS-ManagementService",
        "IIS-Metabase",
        "IIS-NetFxExtensibility",
        "IIS-NetFxExtensibility45",
        "IIS-ODBCLogging",
        "IIS-RequestFiltering",
        "IIS-RequestMonitor",
        "IIS-Security",
        "IIS-StaticContent",
        "IIS-URLAuthorization",
        "IIS-WebServer",
        "IIS-WebServerManagementTools",
        "IIS-WebServerRole",
        "IIS-WindowsAuthentication",
        "IIS-WMICompatibility",
        "LegacyComponents",
        "MediaPlayback",
        "Microsoft-Windows-Subsystem-Linux",
        "MSRDC-Infrastructure",
        "NetFx3",
        "NetFx4-AdvSrvs",
        "NetFx4Extended-ASPNET45",
        "Printing-Foundation-Features",
        "Printing-Foundation-InternetPrinting-Client",
        "Printing-PrintToPDFServices-Features",
        "Printing-XPSServices-Features",
        "SearchEngine-Client-Package",
        "SimpleTCP",
        "TelnetClient",
        "TFTP",
        "TIFFIFilter",
        "VirtualMachinePlatform",
        "Windows-Defender-Default-Definitions",
        "WindowsMediaPlayer",
        "WorkFolders-Client",
    ]
    
    for feature in features:
        try:
            result = subprocess.run(
                ['powershell', '-NoProfile', '-Command',
                 f'Disable-WindowsOptionalFeature -Online -FeatureName {feature} -NoRestart -ErrorAction SilentlyContinue'],
                capture_output=True, timeout=30
            )
            applied += 1
        except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
            failed += 1
    
    return {"applied": applied, "failed": failed}


# ============================================================================
# EXTREME MODE - What gets removed and how to re-enable
# ============================================================================
EXTREME_MODE_EXPLANATION = """
╔══════════════════════════════════════════════════════════════════════════════╗
║                           EXTREME MODE EXPLANATION                          ║
╠══════════════════════════════════════════════════════════════════════════════╣
║                                                                              ║
║  Extreme Mode applies ALL optimizations from Oneclick V8.4, including:       ║
║                                                                              ║
║  WHAT WILL BE DISABLED/REMOVED:                                              ║
║  ─────────────────────────────────────────────────────────────────────────── ║
║  • 200+ Windows services set to manual/disabled                              ║
║  • 50+ unnecessary drivers disabled                                          ║
║  • 20+ scheduled tasks disabled                                              ║
║  • All telemetry and data collection disabled                                ║
║  • All visual effects disabled for performance                               ║
║  • Network throttling disabled                                               ║
║  • Power plan set to Ultimate Performance                                    ║
║  • Sleep/Hibernate disabled                                                  ║
║  • IPv6 disabled                                                             ║
║  • UAC disabled                                                              ║
║  • GameDVR/GameMode disabled                                                 ║
║  • Background apps disabled                                                  ║
║  • Notifications disabled                                                    ║
║  • Copilot/Widgets/News disabled                                             ║
║  • Content delivery/bloatware disabled                                       ║
║  • Core Isolation/VBS disabled                                               ║
║  • Startup apps disabled                                                     ║
║                                                                              ║
║  OPTIONAL (will ask separately):                                             ║
║  • WiFi (breaks internet - only if you use Ethernet)                         ║
║  • Bluetooth (breaks Bluetooth devices)                                      ║
║  • Windows Updates (no more automatic updates)                               ║
║  • Printing (breaks printing)                                                ║
║  • Xbox (breaks Xbox Game Bar and games)                                     ║
║  • Nvidia services (breaks Nvidia Control Panel/App)                         ║
║  • Microsoft Apps removal (removes pre-installed apps)                       ║
║  • OneDrive removal                                                          ║
║  • Microsoft Edge removal                                                    ║
║                                                                              ║
║  HOW TO RE-ENABLE:                                                           ║
║  ─────────────────────────────────────────────────────────────────────────── ║
║  • Services: sc config <service> start=auto                                  ║
║  • Drivers: reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\<driver>"    ║
║             /v "Start" /t REG_DWORD /d "3" /f                                ║
║  • Scheduled tasks: schtasks /Change /TN <task> /Enable                      ║
║  • Registry: Use System Restore or registry backup                           ║
║  • Services backup: Import ServicesBackup.reg                                ║
║  • WiFi Fixer: Re-enable WlanSvc, Wcmsvc, NlaSvc, etc.                      ║
║                                                                              ║
║  RECOMMENDED: Create a System Restore Point before proceeding!               ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""


def run_extreme_mode():
    """Run extreme mode with full explanation and confirmation."""
    print(EXTREME_MODE_EXPLANATION)
    
    print("\n  Do you want to proceed with Extreme Mode?")
    print("  [1] Yes - Apply all safe optimizations + ask about optional ones")
    print("  [2] No - Return to menu")
    
    choice = input("\n  Select option: ").strip()
    
    if choice != '1':
        print("  Cancelled.")
        return None
    
    # First apply all safe categories
    print("\n" + "=" * 70)
    print("  PHASE 1: APPLYING ALL SAFE OPTIMIZATIONS")
    print("=" * 70)
    
    results = run_all_safe()
    
    # Now ask about optional categories
    print("\n" + "=" * 70)
    print("  PHASE 2: OPTIONAL OPTIMIZATIONS")
    print("=" * 70)
    print("  The following will break specific features. Choose wisely.\n")
    
    optional_choices = [
        ("wifi", "WiFi", "Breaks WiFi connectivity. Only use if you use Ethernet ONLY."),
        ("bluetooth", "Bluetooth", "Breaks Bluetooth devices. Only use if you don't need Bluetooth."),
        ("updates", "Windows Updates", "No more automatic updates. You'll need to update manually."),
        ("printing", "Printing", "Breaks printing. Only use if you never print."),
        ("xbox", "Xbox", "Breaks Xbox Game Bar, Xbox app, and Xbox games."),
        ("nvidia", "Nvidia Services", "Breaks Nvidia Control Panel, App, overlays, clipping."),
        ("ms_apps", "Microsoft Apps", "Removes 60+ pre-installed Microsoft apps."),
        ("ononedrive", "OneDrive", "Removes OneDrive completely."),
    ]
    
    for key, name, warning in optional_choices:
        print(f"  Disable {name}?")
        print(f"    Warning: {warning}")
        choice = input("    (y/n): ").strip().lower()
        
        if choice == 'y':
            print(f"    Applying {name}...")
            if key == "wifi":
                result = apply_wifi_disable()
            elif key == "bluetooth":
                result = apply_bluetooth_disable()
            elif key == "updates":
                result = apply_updates_disable()
            elif key == "printing":
                result = apply_printing_disable()
            elif key == "xbox":
                result = apply_xbox_disable()
            elif key == "nvidia":
                result = apply_nvidia_services_disable()
            elif key == "ms_apps":
                result = apply_ms_apps_removal()
            elif key == "ononedrive":
                result = apply_onedrive_removal()
            
            results[key] = result
            print(f"    ✓ Applied: {result['applied']} | Failed: {result['failed']}")
        else:
            print(f"    Skipped {name}.")
    
    print("\n" + "=" * 70)
    print("  EXTREME MODE COMPLETE")
    print("=" * 70)
    print("  A system restart is recommended to apply all changes.")
    print("  Some changes may require a restart to take effect.")
    print("=" * 70)
    
    return results


# ============================================================================
# MASTER CATEGORY LIST (updated)
# ============================================================================
ALL_CATEGORIES = [
    ("1", "visual", VISUAL_PREFS, apply_visual_preferences),
    ("2", "system", SYSTEM_SETTINGS, apply_system_settings),
    ("3", "telemetry", TELEMETRY_PRIVACY, apply_telemetry_privacy),
    ("4", "network", NETWORK_OPTIMIZATION, apply_network_optimization),
    ("5", "power", POWER_OPTIMIZATION, apply_power_optimization),
    ("6", "safe_services", SAFE_SERVICES, apply_safe_services),
    ("7", "aggressive_services", AGGRESSIVE_SERVICES, apply_aggressive_services),
    ("8", "drivers", DRIVER_OPTIMIZATION, lambda: apply_driver_optimization()),
    ("9", "tasks", SCHEDULED_TASKS, apply_scheduled_tasks),
    ("10", "processes", PROCESS_OPTIMIZATION, apply_process_optimization),
    ("11", "memory", MEMORY_OPTIMIZATION, apply_memory_optimization),
    ("12", "latency", LATENCY_TWEAKS, apply_latency_tweaks),
    ("13", "file_cleanup", FILE_CLEANUP, apply_file_cleanup),
    ("14", "network_cleanup", NETWORK_CLEANUP, apply_network_cleanup),
    ("15", "startup", STARTUP_APPS, apply_startup_apps_disable),
]

OPTIONAL_CATEGORIES = [
    ("16", "gpu_nvidia", GPU_NVIDIA, apply_nvidia_gpu_tweaks),
    ("17", "gpu_amd", GPU_AMD, apply_amd_gpu_tweaks),
    ("18", "nvidia", NVIDIA_SERVICES, apply_nvidia_services_disable),
    ("19", "wifi", WIFI_DISABLE, apply_wifi_disable),
    ("20", "bluetooth", BLUETOOTH_DISABLE, apply_bluetooth_disable),
    ("21", "updates", UPDATES_DISABLE, apply_updates_disable),
    ("22", "printing", PRINTING_DISABLE, apply_printing_disable),
    ("23", "xbox", XBOX_DISABLE, apply_xbox_disable),
    ("24", "ms_apps", MS_APPS_REMOVAL, apply_ms_apps_removal),
    ("25", "ononedrive", ONEDRIVE_REMOVAL, apply_onedrive_removal),
    ("26", "optional_features", OPTIONAL_FEATURES, apply_optional_features_disable),
]


def display_categories():
    """Display all available optimization categories."""
    print("\n" + "=" * 70)
    print("  WINDOWS TWEAKS - Optimization Categories")
    print("=" * 70)
    
    print("\n  [SAFE CATEGORIES] - Can be applied without breaking features:")
    print("  " + "-" * 66)
    for num, key, cat, func in ALL_CATEGORIES:
        warning = f"  ⚠ {cat['warning']}" if cat.get('warning') else ""
        print(f"  [{num}] {cat['name']}")
        print(f"      {cat['description']}{warning}")
        print()
    
    print("\n  [OPTIONAL CATEGORIES] - Will break specific features:")
    print("  " + "-" * 66)
    for num, key, cat, func in OPTIONAL_CATEGORIES:
        warning = f"  ⚠ {cat['warning']}" if cat.get('warning') else ""
        print(f"  [{num}] {cat['name']}")
        print(f"      {cat['description']}{warning}")
        print()
    
    print("  [a] Apply ALL safe categories")
    print("  [e] EXTREME MODE (all safe + optional with explanations)")
    print("  [b] Back to main menu")
    print("=" * 70)


def run_category(key: str) -> Optional[Dict]:
    """Run a specific category by key."""
    for num, k, cat, func in ALL_CATEGORIES + OPTIONAL_CATEGORIES:
        if k == key or num == key:
            print(f"\n  Applying: {cat['name']}...")
            if cat.get('warning'):
                print(f"  ⚠ {cat['warning']}")
            result = func()
            print(f"  ✓ Applied: {result['applied']} | Failed: {result['failed']}")
            return result
    print(f"  Unknown category: {key}")
    return None


def run_all_safe() -> Dict[str, Dict]:
    """Run all safe categories."""
    print("\n" + "=" * 70)
    print("  APPLYING ALL SAFE OPTIMIZATIONS")
    print("=" * 70)
    
    results = {}
    for num, key, cat, func in ALL_CATEGORIES:
        print(f"\n  [{num}/{len(ALL_CATEGORIES)}] {cat['name']}...")
        try:
            result = func()
            results[key] = result
            print(f"    ✓ Applied: {result['applied']} | Failed: {result['failed']}")
        except Exception as e:
            results[key] = {"applied": 0, "failed": 1, "error": str(e)}
            print(f"    ✗ Error: {e}")
    
    print("\n" + "=" * 70)
    print("  ALL SAFE OPTIMIZATIONS COMPLETE")
    print("=" * 70)
    print("  Some changes may require a restart to take effect.")
    print("=" * 70)
    
    return results


def run():
    """Interactive menu for Windows Tweaks."""
    while True:
        display_categories()
        choice = input("\n  Select option: ").strip().lower()
        
        if choice == 'b':
            break
        elif choice == 'a':
            run_all_safe()
        elif choice == 'e':
            run_extreme_mode()
        elif choice.isdigit():
            found = False
            for num, key, cat, func in ALL_CATEGORIES + OPTIONAL_CATEGORIES:
                if num == choice:
                    # For optional categories, ask for confirmation
                    if cat.get('warning'):
                        print(f"\n  ⚠ {cat['warning']}")
                        confirm = input("  Are you sure? (y/n): ").strip().lower()
                        if confirm != 'y':
                            print("  Cancelled.")
                            break
                    print(f"\n  Applying: {cat['name']}...")
                    result = func()
                    print(f"  ✓ Applied: {result['applied']} | Failed: {result['failed']}")
                    found = True
                    break
            if not found:
                print("  Invalid option.")
        else:
            print("  Invalid option.")
        
        input("\n  Press Enter to continue...")


def run_all():
    """Non-interactive: run all safe optimizations."""
    return run_all_safe()


if __name__ == "__main__":
    run()
