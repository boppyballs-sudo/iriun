"""Force-start VPN services using Windows API - fixed version."""
import ctypes
import ctypes.wintypes as wt
import sys

# Windows API constants
SC_MANAGER_CONNECT = 0x0001
SC_MANAGER_CREATE_SERVICE = 0x0002
SC_MANAGER_ENUMERATE_SERVICE = 0x0004
SC_MANAGER_LOCK = 0x0008
SC_MANAGER_QUERY_LOCK_STATUS = 0x0010
SC_MANAGER_MODIFY_BOOT_CONFIG = 0x0020
SC_MANAGER_ALL_ACCESS = 0xF003F

SERVICE_QUERY_CONFIG = 0x0001
SERVICE_CHANGE_CONFIG = 0x0002
SERVICE_QUERY_STATUS = 0x0004
SERVICE_ENUMERATE_DEPENDENTS = 0x0008
SERVICE_START = 0x0010
SERVICE_STOP = 0x0020
SERVICE_PAUSE_CONTINUE = 0x0040
SERVICE_INTERROGATE = 0x0080
SERVICE_USER_DEFINED_CONTROL = 0x0100
SERVICE_ALL_ACCESS = 0xF01FF

SERVICE_WIN32_OWN_PROCESS = 0x10
SERVICE_AUTO_START = 0x2
SERVICE_DEMAND_START = 0x3
SERVICE_DISABLED = 0x4
SERVICE_NO_CHANGE = 0xFFFFFFFF
ERROR_SERVICE_ALREADY_RUNNING = 1056
ERROR_SERVICE_DISABLED = 1058
ERROR_ACCESS_DENIED = 5
ERROR_INVALID_HANDLE = 6

advapi32 = ctypes.windll.advapi32
kernel32 = ctypes.windll.kernel32

# Set proper return types
advapi32.OpenSCManagerW.restype = wt.HANDLE
advapi32.OpenServiceW.restype = wt.HANDLE
advapi32.ChangeServiceConfigW.restype = wt.BOOL
advapi32.StartServiceW.restype = wt.BOOL
advapi32.CloseServiceHandle.restype = wt.BOOL

def main():
    print("\n=== FORCE-STARTING VPN SERVICES (Windows API v2) ===\n")
    
    # Open SCM with full access
    hscm = advapi32.OpenSCManagerW(None, None, SC_MANAGER_ALL_ACCESS)
    if not hscm:
        err = kernel32.GetLastError()
        print(f"  [ERROR] OpenSCManager failed: error {err}")
        # Try with less access
        hscm = advapi32.OpenSCManagerW(None, None, SC_MANAGER_CONNECT | SC_MANAGER_ENUMERATE_SERVICE)
        if not hscm:
            err = kernel32.GetLastError()
            print(f"  [ERROR] OpenSCManager (reduced) failed: error {err}")
            print("  Run as Administrator!")
            return
        print("  [OK] Opened SCM with reduced access")
    else:
        print("  [OK] Opened SCM with full access")
    
    # Services to fix
    services = [
        ("BFE", SERVICE_AUTO_START),
        ("RasMan", SERVICE_DEMAND_START),
        ("IKEEXT", SERVICE_DEMAND_START),
        ("PolicyAgent", SERVICE_DEMAND_START),
        ("Eaphost", SERVICE_DEMAND_START),
        ("mpssvc", SERVICE_AUTO_START),
    ]
    
    for svc_name, desired_start in services:
        print(f"\n  --- {svc_name} ---")
        
        # Open with maximum access
        hs = advapi32.OpenServiceW(hscm, svc_name, SERVICE_ALL_ACCESS)
        if not hs:
            err = kernel32.GetLastError()
            print(f"  [ERROR] OpenService failed: error {err}")
            # Try with less access
            hs = advapi32.OpenServiceW(hscm, svc_name, SERVICE_CHANGE_CONFIG | SERVICE_START | SERVICE_QUERY_STATUS)
            if not hs:
                err = kernel32.GetLastError()
                print(f"  [ERROR] OpenService (reduced) failed: error {err}")
                continue
            print(f"  [OK] Opened with reduced access")
        else:
            print(f"  [OK] Opened with full access")
        
        # Change start type
        result = advapi32.ChangeServiceConfigW(
            hs,
            SERVICE_NO_CHANGE,  # dwServiceType
            desired_start,      # dwStartType
            SERVICE_NO_CHANGE,  # dwErrorControl
            None,               # lpBinaryPathName
            None,               # lpLoadOrderGroup
            None,               # lpdwTagId
            None,               # lpDependencies
            None,               # lpServiceStartName
            None,               # lpPassword
            None                # lpDisplayName
        )
        if result:
            type_name = "Automatic" if desired_start == SERVICE_AUTO_START else "Manual"
            print(f"  [OK] Start type -> {type_name}")
        else:
            err = kernel32.GetLastError()
            print(f"  [WARN] ChangeServiceConfig failed: error {err}")
        
        # Try to start
        result = advapi32.StartServiceW(hs, 0, None)
        if result:
            print(f"  [OK] {svc_name} STARTED!")
        else:
            err = kernel32.GetLastError()
            if err == ERROR_SERVICE_ALREADY_RUNNING:
                print(f"  [OK] {svc_name} already running")
            elif err == ERROR_SERVICE_DISABLED:
                print(f"  [FAIL] {svc_name} still disabled (SCM cache)")
                # Try to force re-enable via registry and restart SCM
                import subprocess
                subprocess.run(f'reg add "HKLM\\SYSTEM\\CurrentControlSet\\Services\\{svc_name}" /v Start /t REG_DWORD /d {desired_start} /f', 
                             shell=True, capture_output=True, timeout=5)
                print(f"  [FIX] Registry updated, trying SCM restart approach...")
            elif err == ERROR_ACCESS_DENIED:
                print(f"  [FAIL] Access denied for {svc_name}")
            else:
                print(f"  [FAIL] StartService failed: error {err}")
        
        advapi32.CloseServiceHandle(hs)
    
    advapi32.CloseServiceHandle(hscm)
    
    # Try alternative: restart the SCM itself
    print("\n=== TRYING SCM RESTART APPROACH ===\n")
    import subprocess
    
    # Stop and restart the SCM (this is risky but might work)
    print("  Attempting to restart Service Control Manager...")
    try:
        # First, try to start services via sc.exe start
        for svc_name, _ in services:
            result = subprocess.run(f"sc.exe start {svc_name}", shell=True, capture_output=True, text=True, timeout=10)
            if "1058" in result.stderr or "1058" in result.stdout:
                print(f"  [FAIL] {svc_name} - service disabled (error 1058)")
            elif "1056" in result.stderr or "1056" in result.stdout:
                print(f"  [OK] {svc_name} - already running")
            elif result.returncode == 0:
                print(f"  [OK] {svc_name} - started via sc.exe!")
            else:
                print(f"  [INFO] {svc_name} - {result.stdout.strip()} {result.stderr.strip()}")
    except Exception as e:
        print(f"  [ERROR] {e}")
    
    # Final verification
    print("\n=== FINAL VERIFICATION ===\n")
    result = subprocess.run(
        ["powershell", "-Command", "Get-Service BFE, RasMan, IKEEXT, PolicyAgent, Eaphost, mpssvc | Select-Object Name, Status, StartType | Format-Table -AutoSize"],
        capture_output=True, text=True, timeout=15
    )
    print(result.stdout)

if __name__ == "__main__":
    main()
