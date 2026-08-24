"""Force-start VPN services using Windows API directly."""
import ctypes
import ctypes.wintypes as wt
import sys

# Windows API constants
SC_MANAGER_ALL_ACCESS = 0xF003F
SERVICE_ALL_ACCESS = 0xF01FF
SERVICE_QUERY_CONFIG = 0x0001
SERVICE_CHANGE_CONFIG = 0x0002
SERVICE_QUERY_STATUS = 0x0004
SERVICE_START = 0x0010
SERVICE_STOP = 0x0020
SERVICE_ENUMERATE_DEPENDENTS = 0x0008
SERVICE_AUTO_START = 0x2
SERVICE_DEMAND_START = 0x3
SERVICE_DISABLED = 0x4
SERVICE_NO_CHANGE = 0xFFFFFFFF
SERVICE_CONFIG_DESCRIPTION = 1
ERROR_SERVICE_ALREADY_RUNNING = 1056
ERROR_SERVICE_DISABLED = 1058

advapi32 = ctypes.windll.advapi32
kernel32 = ctypes.windll.kernel32

def open_sc_manager():
    h = advapi32.OpenSCManagerW(None, None, SC_MANAGER_ALL_ACCESS)
    if not h:
        err = kernel32.GetLastError()
        print(f"  [ERROR] OpenSCManager failed: {err}")
        return None
    return h

def change_service_start(hscm, service_name, start_type):
    hs = advapi32.OpenServiceW(hscm, service_name, SERVICE_CHANGE_CONFIG | SERVICE_QUERY_CONFIG)
    if not hs:
        err = kernel32.GetLastError()
        print(f"  [ERROR] OpenService({service_name}) failed: {err}")
        return False
    result = advapi32.ChangeServiceConfigW(
        hs,
        0xFFFFFFFF,  # SERVICE_NO_CHANGE for dwServiceType
        start_type,
        0xFFFFFFFF,  # SERVICE_NO_CHANGE for dwErrorControl
        None, None, None, None, None, None, None
    )
    if not result:
        err = kernel32.GetLastError()
        print(f"  [ERROR] ChangeServiceConfig({service_name}) failed: {err}")
        advapi32.CloseServiceHandle(hs)
        return False
    advapi32.CloseServiceHandle(hs)
    return True

def start_service(hscm, service_name):
    hs = advapi32.OpenServiceW(hscm, service_name, SERVICE_START | SERVICE_QUERY_STATUS)
    if not hs:
        err = kernel32.GetLastError()
        print(f"  [ERROR] OpenService({service_name}) for start failed: {err}")
        return False
    result = advapi32.StartServiceW(hs, 0, None)
    if not result:
        err = kernel32.GetLastError()
        if err == ERROR_SERVICE_ALREADY_RUNNING:
            print(f"  [OK] {service_name} already running")
            advapi32.CloseServiceHandle(hs)
            return True
        elif err == ERROR_SERVICE_DISABLED:
            # Try to re-enable and start
            print(f"  [RETRY] {service_name} disabled, re-enabling via API...")
            advapi32.CloseServiceHandle(hs)
            # Re-enable via ChangeServiceConfig
            hs2 = advapi32.OpenServiceW(hscm, service_name, SERVICE_CHANGE_CONFIG | SERVICE_START)
            if hs2:
                advapi32.ChangeServiceConfigW(hs2, 0xFFFFFFFF, SERVICE_DEMAND_START, 0xFFFFFFFF, None, None, None, None, None, None, None)
                result2 = advapi32.StartServiceW(hs2, 0, None)
                if result2:
                    print(f"  [OK] {service_name} re-enabled and started!")
                    advapi32.CloseServiceHandle(hs2)
                    return True
                else:
                    err2 = kernel32.GetLastError()
                    print(f"  [FAIL] {service_name} still won't start: error {err2}")
                    advapi32.CloseServiceHandle(hs2)
                    return False
            return False
        else:
            print(f"  [ERROR] StartService({service_name}) failed: {err}")
            advapi32.CloseServiceHandle(hs)
            return False
    print(f"  [OK] {service_name} started!")
    advapi32.CloseServiceHandle(hs)
    return True

def main():
    print("\n=== FORCE-STARTING VPN SERVICES (Windows API) ===\n")
    
    hscm = open_sc_manager()
    if not hscm:
        print("Failed to open SCM. Run as Administrator!")
        return
    
    # Services to fix: (name, desired_start_type)
    services = [
        ("BFE", SERVICE_AUTO_START),
        ("RasMan", SERVICE_DEMAND_START),
        ("IKEEXT", SERVICE_DEMAND_START),
        ("PolicyAgent", SERVICE_DEMAND_START),
        ("Eaphost", SERVICE_DEMAND_START),
        ("mpssvc", SERVICE_AUTO_START),  # Windows Firewall
    ]
    
    for svc_name, start_type in services:
        print(f"\n  Processing {svc_name}...")
        # First change the start type
        if change_service_start(hscm, svc_name, start_type):
            type_name = "Automatic" if start_type == SERVICE_AUTO_START else "Manual"
            print(f"  [OK] {svc_name} start type -> {type_name}")
        # Then try to start
        start_service(hscm, svc_name)
    
    advapi32.CloseServiceHandle(hscm)
    
    # Verify
    print("\n=== VERIFICATION ===\n")
    import subprocess
    result = subprocess.run(
        ["powershell", "-Command", "Get-Service BFE, RasMan, IKEEXT, PolicyAgent, Eaphost, mpssvc | Select-Object Name, Status, StartType | Format-Table -AutoSize"],
        capture_output=True, text=True, timeout=15
    )
    print(result.stdout)

if __name__ == "__main__":
    main()
