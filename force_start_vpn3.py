"""Force-start VPN services using Windows API - v3 with proper handle types."""
import ctypes
import ctypes.wintypes as wt
import subprocess
import sys

# Constants
SC_MANAGER_ALL_ACCESS = 0xF003F
SERVICE_CHANGE_CONFIG = 0x0002
SERVICE_START = 0x0010
SERVICE_QUERY_STATUS = 0x0004
SERVICE_ALL_ACCESS = 0xF01FF
SERVICE_AUTO_START = 0x2
SERVICE_DEMAND_START = 0x3
SERVICE_NO_CHANGE = 0xFFFFFFFF
ERROR_SERVICE_ALREADY_RUNNING = 1056
ERROR_SERVICE_DISABLED = 1058

advapi32 = ctypes.windll.advapi32
kernel32 = ctypes.windll.kernel32

# Set argtypes and restype for proper handle handling
advapi32.OpenSCManagerW.argtypes = [wt.LPCWSTR, wt.LPCWSTR, wt.DWORD]
advapi32.OpenSCManagerW.restype = wt.HANDLE
advapi32.OpenServiceW.argtypes = [wt.HANDLE, wt.LPCWSTR, wt.DWORD]
advapi32.OpenServiceW.restype = wt.HANDLE
advapi32.ChangeServiceConfigW.argtypes = [
    wt.HANDLE, wt.DWORD, wt.DWORD, wt.DWORD,
    wt.LPCWSTR, wt.LPCWSTR, wt.LPVOID,
    wt.LPCWSTR, wt.LPCWSTR, wt.LPCWSTR, wt.LPCWSTR
]
advapi32.ChangeServiceConfigW.restype = wt.BOOL
advapi32.StartServiceW.argtypes = [wt.HANDLE, wt.DWORD, wt.LPVOID]
advapi32.StartServiceW.restype = wt.BOOL
advapi32.CloseServiceHandle.argtypes = [wt.HANDLE]
advapi32.CloseServiceHandle.restype = wt.BOOL

def main():
    print("\n=== FORCE-STARTING VPN SERVICES (Windows API v3) ===\n")
    
    hscm = advapi32.OpenSCManagerW(None, None, SC_MANAGER_ALL_ACCESS)
    if not hscm:
        err = kernel32.GetLastError()
        print(f"  [ERROR] OpenSCManager failed: error {err}")
        return
    print(f"  [OK] SCM handle: {hscm}")
    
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
        
        hs = advapi32.OpenServiceW(hscm, svc_name, SERVICE_ALL_ACCESS)
        if not hs:
            err = kernel32.GetLastError()
            print(f"  [ERROR] OpenService failed: error {err}")
            # Try with minimal access
            hs = advapi32.OpenServiceW(hscm, svc_name, SERVICE_CHANGE_CONFIG | SERVICE_START)
            if not hs:
                err = kernel32.GetLastError()
                print(f"  [ERROR] OpenService (minimal) failed: error {err}")
                continue
        
        print(f"  [OK] Service handle: {hs}")
        
        # Change start type
        result = advapi32.ChangeServiceConfigW(
            hs, SERVICE_NO_CHANGE, desired_start, SERVICE_NO_CHANGE,
            None, None, None, None, None, None, None
        )
        if result:
            type_name = "Automatic" if desired_start == SERVICE_AUTO_START else "Manual"
            print(f"  [OK] Start type -> {type_name}")
        else:
            err = kernel32.GetLastError()
            print(f"  [WARN] ChangeServiceConfig: error {err}")
        
        # Start the service
        result = advapi32.StartServiceW(hs, 0, None)
        if result:
            print(f"  [OK] {svc_name} STARTED!")
        else:
            err = kernel32.GetLastError()
            if err == ERROR_SERVICE_ALREADY_RUNNING:
                print(f"  [OK] {svc_name} already running")
            elif err == ERROR_SERVICE_DISABLED:
                print(f"  [BLOCKED] {svc_name} disabled in SCM cache")
            else:
                print(f"  [FAIL] StartService error: {err}")
        
        advapi32.CloseServiceHandle(hs)
    
    advapi32.CloseServiceHandle(hscm)
    
    # Alternative: use sc.exe to try starting
    print("\n\n=== TRYING SC.EXE START ===\n")
    for svc_name, _ in services:
        r = subprocess.run(f"sc.exe start {svc_name}", shell=True, capture_output=True, text=True, timeout=10)
        out = r.stdout.strip() + " " + r.stderr.strip()
        if "1058" in out:
            print(f"  [BLOCKED] {svc_name} - disabled (needs reboot)")
        elif "1056" in out:
            print(f"  [OK] {svc_name} already running")
        elif r.returncode == 0:
            print(f"  [OK] {svc_name} started!")
        else:
            print(f"  [INFO] {svc_name}: {out[:80]}")
    
    # Create scheduled task to start services on boot (guarantees they start after reboot)
    print("\n\n=== CREATING BOOT TASK (ensures services start after reboot) ===\n")
    for svc_name, _ in services:
        task_name = f"VPNFix_{svc_name}"
        cmd = f'schtasks /create /tn "{task_name}" /tr "net start {svc_name}" /sc onstart /ru SYSTEM /rl HIGHEST /f'
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10)
        if r.returncode == 0:
            print(f"  [OK] Boot task created for {svc_name}")
        else:
            print(f"  [INFO] {svc_name}: {r.stdout.strip()[:60]}")
    
    # Final check
    print("\n\n=== FINAL STATUS ===\n")
    r = subprocess.run(
        ["powershell", "-Command", "Get-Service BFE, RasMan, IKEEXT, PolicyAgent, Eaphost, mpssvc | Select-Object Name, Status, StartType | Format-Table -AutoSize"],
        capture_output=True, text=True, timeout=15
    )
    print(r.stdout)

if __name__ == "__main__":
    main()
