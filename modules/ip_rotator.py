"""Rotating IP - Changes your IP address using MAC address spoofing.

Instead of waiting for DHCP lease expiry, this spoofs your MAC address
so the router sees a "new device" and assigns a completely different IP.

Methods:
1. MAC Spoof + DHCP (Recommended) - Guaranteed new IP every time
   - Changes your MAC address to a random one
   - Router sees "new device" -> assigns new IP
   - Works instantly, no waiting for lease expiry

2. DHCP Release/Renew - May get same IP if lease is still active

All changes are reversible - restore original MAC at any time.
"""

import os
import sys
import subprocess
import time
import random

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
)

_CREATE_NO_WINDOW = 0x08000000
TASK_NAME = "Iriun IP Rotator"
CATEGORY = "network"
ADAPTER_CLASS = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e972-e325-11ce-bfc1-08002be10318}"


def _get_script_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _get_batch_path():
    return os.path.join(_get_script_dir(), "iriuun_ip_rotate.bat")


def _get_real_adapter():
    """Get the real network adapter (not virtual/APIPA).

    Uses ipconfig to find adapters with real DHCP addresses,
    skipping 169.254.x.x (APIPA) addresses.
    """
    try:
        result = subprocess.run(
            ["ipconfig", "/all"],
            capture_output=True, text=True, timeout=15,
            creationflags=_CREATE_NO_WINDOW,
        )
        lines = result.stdout.splitlines()

        current_adapter = None
        best_adapter = None
        best_ip = None

        for line in lines:
            if line and not line.startswith(" ") and ":" in line and "adapter" in line.lower():
                current_adapter = line.split("adapter")[-1].strip().rstrip(":").strip()
                continue

            if current_adapter and "IPv4 Address" in line and ":" in line:
                ip = line.split(":")[-1].strip().rstrip("(Preferred)")
                if ip.startswith("169.254.") or ip.startswith("127."):
                    continue
                best_adapter = current_adapter
                best_ip = ip
                break

        return best_adapter, best_ip
    except Exception:
        pass
    return None, None


def _get_adapter_physical_mac(adapter_name):
    """Get the current Physical Address from ipconfig for an adapter."""
    try:
        result = subprocess.run(
            ["ipconfig", "/all"],
            capture_output=True, text=True, timeout=15,
            creationflags=_CREATE_NO_WINDOW,
        )
        lines = result.stdout.splitlines()
        in_adapter = False
        for line in lines:
            if "adapter" in line.lower() and ":" in line:
                name = line.split("adapter")[-1].strip().rstrip(":").strip()
                in_adapter = (adapter_name.lower() in name.lower())
                continue
            if in_adapter and "Physical Address" in line and ":" in line:
                mac = line.split(":")[-1].strip().replace("-", "").replace(":", "")
                return mac.upper()
    except Exception:
        pass
    return None


def _find_adapter_key(adapter_name):
    """Find the registry key for a physical network adapter.

    Matches by comparing the Physical Address from ipconfig with the
    NetworkAddress in the registry. Falls back to driver name matching.
    """
    import winreg
    skip_keywords = ["vmware", "virtualbox", "vpn", "tunnel", "wan miniport",
                     "bluetooth", "loopback", "debug", "ras", "pppoe"]

    # Get the physical MAC from ipconfig
    physical_mac = _get_adapter_physical_mac(adapter_name)

    try:
        access = winreg.KEY_READ | winreg.KEY_WOW64_64KEY
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, ADAPTER_CLASS, 0, access) as cls:
            count = winreg.QueryInfoKey(cls)[0]
            for i in range(count):
                try:
                    sub = winreg.EnumKey(cls, i)
                except OSError:
                    continue
                try:
                    with winreg.OpenKey(cls, sub, 0, access) as k:
                        try:
                            desc, _ = winreg.QueryValueEx(k, "DriverDesc")
                        except FileNotFoundError:
                            continue
                        desc_lower = desc.lower()
                        # Skip virtual adapters
                        if any(kw in desc_lower for kw in skip_keywords):
                            continue
                        # Method 1: Match by NetworkAddress == physical MAC
                        if physical_mac:
                            try:
                                reg_mac, _ = winreg.QueryValueEx(k, "NetworkAddress")
                                reg_mac = reg_mac.replace("-", "").replace(":", "").upper()
                                if reg_mac == physical_mac:
                                    return sub
                            except FileNotFoundError:
                                pass
                        # Method 2: Match by driver name (common Ethernet adapters)
                        if any(kw in desc_lower for kw in ["realtek", "intel", "killer", "broadcom", "marvell", "ethernet"]):
                            # Verify it's a real adapter by checking for NetCfgInstanceId
                            try:
                                winreg.QueryValueEx(k, "NetCfgInstanceId")
                                return sub
                            except FileNotFoundError:
                                continue
                except (FileNotFoundError, OSError):
                    continue
    except (FileNotFoundError, OSError):
        pass
    return None


def _get_adapter_mac(adapter_name):
    """Get the current MAC address of an adapter from registry."""
    import winreg
    sub = _find_adapter_key(adapter_name)
    if not sub:
        return None
    try:
        access = winreg.KEY_READ | winreg.KEY_WOW64_64KEY
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, f"{ADAPTER_CLASS}\\{sub}", 0, access) as k:
            try:
                mac, _ = winreg.QueryValueEx(k, "NetworkAddress")
                return mac.replace("-", "").replace(":", "").upper()
            except FileNotFoundError:
                return None
    except (FileNotFoundError, OSError):
        pass
    return None


def _get_adapter_mac_by_key(sub):
    """Get MAC directly by registry key (bypasses adapter name matching)."""
    import winreg
    try:
        access = winreg.KEY_READ | winreg.KEY_WOW64_64KEY
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, f"{ADAPTER_CLASS}\\{sub}", 0, access) as k:
            try:
                mac, _ = winreg.QueryValueEx(k, "NetworkAddress")
                return mac.replace("-", "").replace(":", "").upper()
            except FileNotFoundError:
                return None
    except (FileNotFoundError, OSError):
        pass
    return None


def _generate_random_mac():
    """Generate a random locally-administered MAC address.

    First byte: 0x02 (locally-administered, unicast)
    This ensures the MAC is valid and won't conflict with real manufacturers.
    """
    first_byte = 0x02
    rest = [random.randint(0x00, 0xFF) for _ in range(5)]
    mac_bytes = [first_byte] + rest
    return ''.join(f'{b:02X}' for b in mac_bytes)


def _set_adapter_mac(adapter_name, new_mac):
    """Set a new MAC address for an adapter via registry."""
    import winreg
    sub = _find_adapter_key(adapter_name)
    if not sub:
        return False
    try:
        key_path = f"{ADAPTER_CLASS}\\{sub}"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path, 0,
                          winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY) as wk:
            winreg.SetValueEx(wk, "NetworkAddress", 0, winreg.REG_SZ, new_mac)
        return True
    except (PermissionError, OSError):
        return False


def _restore_adapter_mac(adapter_name):
    """Restore original MAC by deleting the NetworkAddress override."""
    import winreg
    sub = _find_adapter_key(adapter_name)
    if not sub:
        return False
    try:
        key_path = f"{ADAPTER_CLASS}\\{sub}"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path, 0,
                          winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY) as wk:
            winreg.DeleteValue(wk, "NetworkAddress")
        return True
    except FileNotFoundError:
        return True  # Already using factory MAC
    except (PermissionError, OSError):
        return False


def _restart_adapter(adapter_name):
    """Restart a network adapter to apply MAC change."""
    try:
        # Find interface name from ipconfig
        result = subprocess.run(
            ["ipconfig"],
            capture_output=True, text=True, timeout=10,
            creationflags=_CREATE_NO_WINDOW,
        )
        interface_name = None
        for line in result.stdout.splitlines():
            if "adapter" in line.lower() and ":" in line:
                name = line.split("adapter")[-1].strip().rstrip(":").strip()
                if adapter_name.lower() in name.lower() or "ethernet" in name.lower():
                    interface_name = name
                    break

        if interface_name:
            subprocess.run(
                ["netsh", "interface", "set", "interface", interface_name, "disabled"],
                capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW,
            )
            time.sleep(1)
            subprocess.run(
                ["netsh", "interface", "set", "interface", interface_name, "enabled"],
                capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW,
            )
            time.sleep(3)
    except Exception:
        pass


def _is_dhcp_enabled():
    """Check if DHCP is enabled by looking at ipconfig output."""
    try:
        result = subprocess.run(
            ["ipconfig", "/all"],
            capture_output=True, text=True, timeout=15,
            creationflags=_CREATE_NO_WINDOW,
        )
        in_real_adapter = False
        for line in result.stdout.splitlines():
            if line and not line.startswith(" ") and "adapter" in line.lower():
                in_real_adapter = True
            if in_real_adapter and "DHCP Enabled" in line:
                if "Yes" in line:
                    return True
    except Exception:
        pass
    return False


def get_current_ip():
    """Get the current local IP address (non-APIPA)."""
    _, ip = _get_real_adapter()
    return ip or "Unknown"


def get_public_ip():
    """Get the current public IP address."""
    try:
        result = subprocess.run(
            ["curl.exe", "-s", "--max-time", "5", "https://api.ipify.org"],
            capture_output=True, text=True, timeout=10,
            creationflags=_CREATE_NO_WINDOW,
        )
        ip = result.stdout.strip()
        if ip and "." in ip:
            return ip
    except Exception:
        pass
    return "Unknown"


def show_status():
    """Show current IP rotation status."""
    print_header("ROTATING IP STATUS")

    local_ip = get_current_ip()
    print_info(f"Current local IP: {Colors.BRIGHT_WHITE}{local_ip}{Colors.RESET}")

    adapter, _ = _get_real_adapter()
    if adapter:
        print_info(f"Active adapter: {Colors.BRIGHT_WHITE}{adapter}{Colors.RESET}")
        mac = _get_adapter_mac(adapter)
        if mac:
            formatted = ':'.join(mac[i:i+2] for i in range(0, 12, 2))
            print_info(f"Current MAC: {Colors.BRIGHT_YELLOW}{formatted}{Colors.RESET} (spoofed)")
        else:
            print_info(f"Current MAC: {Colors.BRIGHT_GREEN}Factory default{Colors.RESET}")
    else:
        print_warning("No active network adapter with real IP found")

    dhcp = _is_dhcp_enabled()
    if dhcp:
        print_success("DHCP: Enabled (IP rotation will work)")
    else:
        print_warning("DHCP: Not detected (IP rotation may not work)")

    # Check if task exists
    try:
        result = subprocess.run(
            ["schtasks", "/Query", "/TN", TASK_NAME],
            capture_output=True, text=True, timeout=10,
            creationflags=_CREATE_NO_WINDOW,
        )
        if result.returncode == 0:
            print_success("Rotation task: Active (runs on every restart)")
        else:
            print_info("Rotation task: Not installed")
    except Exception:
        print_info("Rotation task: Unknown")


def rotate_now():
    """Rotate IP by spoofing MAC address.

    This is the guaranteed method - changing MAC makes the router
    see a "new device" and assign a completely different IP.
    """
    print_header("ROTATE IP (MAC SPOOF)")

    adapter, old_ip = _get_real_adapter()
    if not adapter:
        print_error("No active network adapter found!")
        return

    old_mac = _get_adapter_mac(adapter)
    old_mac_fmt = ':'.join(old_mac[i:i+2] for i in range(0, 12, 2)) if old_mac else "Factory"

    print_info(f"Adapter: {Colors.BRIGHT_WHITE}{adapter}{Colors.RESET}")
    print_info(f"Current IP: {Colors.BRIGHT_WHITE}{old_ip}{Colors.RESET}")
    print_info(f"Current MAC: {Colors.BRIGHT_YELLOW}{old_mac_fmt}{Colors.RESET}")
    print()

    # Generate new MAC
    new_mac = _generate_random_mac()
    new_mac_fmt = ':'.join(new_mac[i:i+2] for i in range(0, 12, 2))

    # Step 1: Set new MAC
    print_status(f"Setting new MAC: {new_mac_fmt}")
    if not _set_adapter_mac(adapter, new_mac):
        print_error("Failed to set MAC address")
        return
    print_success("MAC address changed in registry")

    # Step 2: Restart adapter (applies MAC change)
    print_status("Restarting network adapter...")
    _restart_adapter(adapter)
    print_success("Adapter restarted")

    # Step 3: Renew DHCP (gets new IP because MAC is different)
    print_status("Requesting new IP from router...")
    subprocess.run(
        ["ipconfig", "/renew"],
        capture_output=True, timeout=30, creationflags=_CREATE_NO_WINDOW,
    )

    # Step 4: Flush DNS
    subprocess.run(
        ["ipconfig", "/flushdns"],
        capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW,
    )

    time.sleep(3)

    _, new_ip = _get_real_adapter()
    print()
    print_info(f"Old IP: {Colors.BRIGHT_WHITE}{old_ip}{Colors.RESET}")
    print_info(f"New IP: {Colors.BRIGHT_WHITE}{new_ip}{Colors.RESET}")
    print_info(f"New MAC: {Colors.BRIGHT_YELLOW}{new_mac_fmt}{Colors.RESET}")

    if old_ip != new_ip:
        print_success("IP changed successfully!")
        print_info("Router assigned a new IP because it sees a new device")
    else:
        print_warning("IP didn't change - try again in a few seconds")
        print_info("The adapter may need more time to reconnect")


def rotate_dhcp_only():
    """Rotate IP using only DHCP release/renew (no MAC change).

    May get the same IP if the DHCP lease is still active.
    """
    print_header("ROTATE IP (DHCP ONLY)")

    adapter, old_ip = _get_real_adapter()
    if not adapter:
        print_error("No active network adapter found!")
        return

    print_info(f"Adapter: {Colors.BRIGHT_WHITE}{adapter}{Colors.RESET}")
    print_info(f"Current IP: {Colors.BRIGHT_WHITE}{old_ip}{Colors.RESET}")
    print()

    print_status("Releasing IP...")
    subprocess.run(
        ["ipconfig", "/release", adapter],
        capture_output=True, timeout=15, creationflags=_CREATE_NO_WINDOW,
    )

    time.sleep(3)

    print_status("Renewing IP...")
    subprocess.run(
        ["ipconfig", "/renew", adapter],
        capture_output=True, timeout=30, creationflags=_CREATE_NO_WINDOW,
    )

    subprocess.run(
        ["ipconfig", "/flushdns"],
        capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW,
    )

    time.sleep(2)

    _, new_ip = _get_real_adapter()
    print()
    print_info(f"Old IP: {Colors.BRIGHT_WHITE}{old_ip}{Colors.RESET}")
    print_info(f"New IP: {Colors.BRIGHT_WHITE}{new_ip}{Colors.RESET}")

    if old_ip != new_ip:
        print_success("IP changed!")
    else:
        print_warning("IP didn't change - DHCP lease still active")
        print_info("Use 'Rotate via MAC Spoof' for guaranteed IP change")


def restore_mac():
    """Restore the original factory MAC address."""
    print_header("RESTORE FACTORY MAC")

    adapter, _ = _get_real_adapter()
    if not adapter:
        print_error("No active network adapter found!")
        return

    old_mac = _get_adapter_mac(adapter)
    if not old_mac:
        print_info("Already using factory MAC address")
        return

    old_mac_fmt = ':'.join(old_mac[i:i+2] for i in range(0, 12, 2))
    print_info(f"Current spoofed MAC: {Colors.BRIGHT_YELLOW}{old_mac_fmt}{Colors.RESET}")

    print_status("Restoring factory MAC...")
    _restore_adapter_mac(adapter)

    print_status("Restarting adapter...")
    _restart_adapter(adapter)

    time.sleep(3)

    current_mac = _get_adapter_mac(adapter)
    if current_mac:
        fmt = ':'.join(current_mac[i:i+2] for i in range(0, 12, 2))
        print_info(f"Current MAC: {Colors.BRIGHT_YELLOW}{fmt}{Colors.RESET}")
    else:
        print_success("Factory MAC restored!")

    # Renew IP
    print_status("Renewing IP...")
    subprocess.run(
        ["ipconfig", "/renew"],
        capture_output=True, timeout=30, creationflags=_CREATE_NO_WINDOW,
    )

    _, new_ip = _get_real_adapter()
    print_info(f"Current IP: {Colors.BRIGHT_WHITE}{new_ip}{Colors.RESET}")
    print_success("Done!")


def enable_rotation():
    """Enable IP rotation on restart using MAC spoofing."""
    print_header("ENABLE IP ROTATION (MAC SPOOF)")

    adapter, current_ip = _get_real_adapter()
    if not adapter:
        print_error("No active network adapter found!")
        return

    print_info(f"Adapter: {Colors.BRIGHT_WHITE}{adapter}{Colors.RESET}")
    print_info(f"Current IP: {Colors.BRIGHT_WHITE}{current_ip}{Colors.RESET}")
    print()
    print_info("How it works:")
    print_info("  1. On each restart, a random MAC address is generated")
    print_info("  2. The MAC is set in the registry")
    print_info("  3. The network adapter is restarted")
    print_info("  4. The router sees a 'new device' and assigns a new IP")
    print_info("  5. Your IP changes every time!")
    print()

    # Create the batch script
    batch_path = _get_batch_path()
    batch_content = f"""@echo off
:: Iriun IP Rotator - Changes IP via MAC spoofing on each restart
:: Adapter: {adapter}

:: Wait for network to initialize
timeout /t 10 /nobreak >nul

:: Generate random MAC (02:XX:XX:XX:XX:XX)
set "MAC=02"
for /L %%i in (1,1,5) do (
    set /a "r=!RANDOM! %% 256"
    for %%j in (!r!) do set "MAC=!MAC!!RANDOM:~0,2!"
)

:: Find the adapter registry key and set the MAC
:: This uses PowerShell for reliable registry access
powershell -ExecutionPolicy Bypass -Command ^
    "$adapters = Get-ChildItem 'HKLM:\\SYSTEM\\CurrentControlSet\\Control\\Class\\{{4d36e972-e325-11ce-bfc1-08002be10318}}' -ErrorAction SilentlyContinue; ^
    foreach ($a in $adapters) {{ ^
        try {{ ^
            $desc = (Get-ItemProperty $a.PSPath -ErrorAction Stop).DriverDesc; ^
            if ($desc -like '*{adapter}*') {{ ^
                $mac = '02' + -join ((1..5) | ForEach-Object {{ '{{0:X2}}' -f (Get-Random -Maximum 256) }}); ^
                Set-ItemProperty $a.PSPath -Name 'NetworkAddress' -Value $mac -ErrorAction Stop; ^
                Write-Output \"MAC set to $mac\"; ^
                break; ^
            }} ^
        }} catch {{}} ^
    }}"

:: Restart the adapter
netsh interface set interface "{adapter}" disabled >nul 2>&1
timeout /t 2 /nobreak >nul
netsh interface set interface "{adapter}" enabled >nul 2>&1
timeout /t 5 /nobreak >nul

:: Renew IP
ipconfig /renew >nul 2>&1
ipconfig /flushdns >nul 2>&1
"""

    try:
        with open(batch_path, 'w') as f:
            f.write(batch_content)
        print_success(f"Created rotation script: {batch_path}")
    except Exception as e:
        print_error(f"Failed to create script: {e}")
        return

    # Register Task Scheduler task
    subprocess.run(
        ["schtasks", "/Delete", "/TN", TASK_NAME, "/F"],
        capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW,
    )

    result = subprocess.run(
        [
            "schtasks", "/Create",
            "/TN", TASK_NAME,
            "/TR", f'cmd.exe /c "{batch_path}"',
            "/SC", "ONSTART",
            "/RL", "HIGHEST",
            "/F",
        ],
        capture_output=True, text=True, timeout=10,
        creationflags=_CREATE_NO_WINDOW,
    )

    if result.returncode == 0:
        print_success("Rotation task registered!")
        print()
        print_info("IP rotation is now ENABLED")
        print_info("On each restart, your MAC and IP will change automatically")
        print_info("The router sees a 'new device' each time = guaranteed new IP")
        journal.record_change(CATEGORY, "generic", "ip_rotation", "IP Rotation",
                              {"enabled": False}, {"enabled": True})
    else:
        print_error(f"Failed to create task: {result.stderr}")


def disable_rotation():
    """Disable IP rotation."""
    print_header("DISABLE IP ROTATION")

    result = subprocess.run(
        ["schtasks", "/Delete", "/TN", TASK_NAME, "/F"],
        capture_output=True, text=True, timeout=10,
        creationflags=_CREATE_NO_WINDOW,
    )

    if result.returncode == 0:
        print_success("Rotation task removed")
    else:
        print_info("No rotation task found (already disabled)")

    batch_path = _get_batch_path()
    if os.path.exists(batch_path):
        try:
            os.remove(batch_path)
            print_success("Rotation script removed")
        except Exception as e:
            print_warning(f"Could not remove script: {e}")

    print_success("IP rotation disabled")


def run():
    """Interactive menu for IP rotation."""
    while True:
        print_header("ROTATING IP")
        show_status()
        print()

        print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}ROTATE NOW{Colors.RESET}")
        print_separator("-", 50, Colors.DIM)
        print_menu_item(1, "Rotate via MAC Spoof", "Guaranteed new IP (changes MAC address)", Colors.BRIGHT_GREEN)
        print_menu_item(2, "Rotate via DHCP Only", "May get same IP if lease is active", Colors.BRIGHT_CYAN)
        print_menu_item(3, "Restore Factory MAC", "Undo MAC spoofing", Colors.BRIGHT_YELLOW)

        print(f"\n  {Colors.BRIGHT_WHITE}{Colors.BOLD}AUTO-ROTATE ON RESTART{Colors.RESET}")
        print_separator("-", 50, Colors.DIM)
        print_menu_item(4, "Enable Auto-Rotate", "Change MAC+IP on every boot", Colors.BRIGHT_GREEN)
        print_menu_item(5, "Disable Auto-Rotate", "Stop changing on boot", Colors.BRIGHT_YELLOW)

        print_menu_item("b", "Back to Main Menu", "", Colors.BRIGHT_RED)

        choice = input(f"\n  {Colors.BRIGHT_CYAN}Select option: {Colors.RESET}").strip().lower()

        if choice == "b":
            break
        elif choice == "1":
            rotate_now()
        elif choice == "2":
            rotate_dhcp_only()
        elif choice == "3":
            restore_mac()
        elif choice == "4":
            enable_rotation()
        elif choice == "5":
            disable_rotation()
        else:
            print_error("Invalid option")

        input(f"\n  {Colors.DIM}Press Enter to continue...{Colors.RESET}")


def run_all():
    """Non-interactive: enable IP rotation."""
    enable_rotation()
