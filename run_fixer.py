import ctypes
import sys
import os
import subprocess
import time

# Check admin
if not ctypes.windll.shell32.IsUserAnAdmin():
    print("Requesting admin privileges...")
    ctypes.windll.shell32.ShellExecuteW(
        None, "runas", sys.executable,
        f'"{os.path.abspath(__file__)}"',
        None, 1
    )
    sys.exit(0)

print("=" * 60)
print("  WINDHAWK MEDIA FIXER - Running as Administrator")
print("=" * 60)
print()

# Step 1: Fix ALL disabled per-user services
print("[1/6] Fixing disabled per-user services...")
per_user_templates = [
    "DevicesFlowUserSvc", "DeviceAssociationBrokerSvc", "ConsentUxUserSvc",
    "AarSvc", "CloudBackupRestoreSvc", "CredentialEnrollmentManagerUserSvc",
    "DevicePickerUserSvc", "MessagingService", "NPSMSvc", "OneSyncSvc",
    "P9RdrService", "PenService", "PimIndexMaintenanceSvc", "UnistoreSvc",
    "UserDataSvc", "webthreatdefusersvc", "CDPUserSvc", "WpnUserService",
    "cbdhsvc", "CaptureService", "BluetoothUserService", "BcastDVRUserService",
    "PrintWorkflowUserSvc",
]

fixed = 0

# Fix templates
for svc in per_user_templates:
    reg_path = f"HKLM\\SYSTEM\\CurrentControlSet\\Services\\{svc}"
    try:
        result = subprocess.run(
            ["reg", "query", reg_path, "/v", "Start"],
            capture_output=True, text=True, timeout=5
        )
        if result.returncode == 0 and "0x4" in result.stdout:
            subprocess.run(
                ["reg", "add", reg_path, "/v", "Start", "/t", "REG_DWORD", "/d", "3", "/f"],
                capture_output=True, timeout=5
            )
            print(f"  [FIXED] {svc}")
            fixed += 1
    except Exception:
        pass

# Fix per-user instances
import winreg
try:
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
                            )
                            if result.returncode == 0 and "0x4" in result.stdout:
                                subprocess.run(
                                    ["reg", "add", reg_path, "/v", "Start", "/t", "REG_DWORD", "/d", "3", "/f"],
                                    capture_output=True, timeout=5
                                )
                                print(f"  [FIXED] {subkey_name}")
                                fixed += 1
                        except Exception:
                            pass
            i += 1
        except OSError:
            break
    winreg.CloseKey(services_key)
except Exception:
    pass

print(f"  Fixed {fixed} services")
print()

# Step 2: Enable GSMTC services
print("[2/6] Enabling GSMTC services...")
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
        subprocess.run(cmd, capture_output=True, timeout=10)
    except Exception:
        pass
print("  Done")
print()

# Step 3: Fix registry
print("[3/6] Fixing registry...")
reg_commands = [
    'reg delete "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\BackgroundAccessApplications" /v "GlobalUserDisabled" /f',
    'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\BackgroundAccessApplications" /v "GlobalUserDisabled" /t REG_DWORD /d 0 /f',
    'reg add "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\PushNotifications" /v "ToastEnabled" /t REG_DWORD /d 1 /f',
    'reg add "HKCU\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager" /v "SilentInstalledAppsEnabled" /t REG_DWORD /d 1 /f',
    'reg delete "HKLM\\SOFTWARE\\Policies\\Microsoft\\Windows\\AppPrivacy" /v "LetAppsRunInBackground" /f',
]
for cmd in reg_commands:
    try:
        subprocess.run(cmd, shell=True, capture_output=True, timeout=10)
    except Exception:
        pass
print("  Done")
print()

# Step 4: Un-block background apps
print("[4/6] Un-blocking background apps...")
try:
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
    print(f"  Un-blocked {unblocked} apps")
except Exception as e:
    print(f"  Error: {e}")
print()

# Step 5: Start services
print("[5/6] Starting services...")
for svc in ["BFE", "EventSystem", "SENS", "CryptSvc", "DPS", "CDPSvc",
             "CDPUserSvc", "WpnService", "WpnUserService", "TokenBroker",
             "Themes", "FontCache", "Schedule", "Audiosrv", "AudioEndpointBuilder",
             "ClipSVC", "AppXSvc", "InstallService", "BrokerInfrastructure",
             "SystemEventsBroker", "TimeBrokerSvc", "DcomLaunch", "RpcSs"]:
    try:
        subprocess.run(["net", "start", svc], capture_output=True, timeout=10)
    except Exception:
        pass
print("  Done")
print()

# Step 6: Re-enable Windhawk startup
print("[6/6] Restoring Windhawk startup...")
windhawk_path = r"C:\Program Files\Windhawk\windhawk.exe"
if os.path.exists(windhawk_path):
    try:
        subprocess.run(
            ["reg", "add", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run",
             "/v", "Windhawk", "/t", "REG_SZ", "/d", f'"{windhawk_path}"', "/f"],
            capture_output=True, timeout=10
        )
        subprocess.run(
            ["reg", "add", r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run",
             "/v", "Windhawk", "/t", "REG_BINARY", "/d", "0200000000000000", "/f"],
            capture_output=True, timeout=10
        )
        print("  Windhawk startup re-enabled")
    except Exception:
        pass

# Re-register media DLLs
system_root = os.environ.get("SystemRoot", r"C:\Windows")
for dll in ["Windows.Media.dll", "Windows.Media.MediaControl.dll"]:
    dll_path = os.path.join(system_root, "System32", dll)
    if os.path.exists(dll_path):
        try:
            subprocess.run(["regsvr32", "/s", dll_path], capture_output=True, timeout=10)
        except Exception:
            pass

print()
print("=" * 60)
print("  FIX COMPLETE - RESTART YOUR PC NOW")
print("=" * 60)
print()
print("After restart:")
print("  1. Open Spotify and play a song")
print("  2. The Dynamic Island should detect it")
print("  3. If Media Player won't open, install from Microsoft Store")
print()
input("Press Enter to exit...")
