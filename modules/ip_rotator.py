"""Rotating IP - Changes your IP address on each restart.

Uses Windows Task Scheduler to run a script on boot that releases and
renews the DHCP lease, effectively getting a new IP from your router.

Requirements:
- DHCP must be enabled on your network adapter (most home networks use DHCP)
- Your router must assign dynamic IPs (not static)
- Admin privileges for Task Scheduler

Note: This changes your LOCAL IP (e.g. 10.0.0.x), not your public IP.
For public IP rotation, use a VPN.
"""

import os
import sys
import subprocess
import time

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
            # Detect adapter header (ends with colon, not indented much)
            if line and not line.startswith(" ") and ":" in line and "adapter" in line.lower():
                current_adapter = line.split("adapter")[-1].strip().rstrip(":").strip()
                continue

            # Look for IPv4 address
            if current_adapter and "IPv4 Address" in line and ":" in line:
                ip = line.split(":")[-1].strip().rstrip("(Preferred)")
                # Skip APIPA addresses (169.254.x.x)
                if ip.startswith("169.254."):
                    continue
                # Skip loopback
                if ip.startswith("127."):
                    continue
                # This is a real adapter with a real IP
                best_adapter = current_adapter
                best_ip = ip
                break  # First real adapter is usually the primary

        return best_adapter, best_ip
    except Exception:
        pass
    return None, None


def _is_dhcp_enabled():
    """Check if DHCP is enabled by looking at ipconfig output."""
    try:
        result = subprocess.run(
            ["ipconfig", "/all"],
            capture_output=True, text=True, timeout=15,
            creationflags=_CREATE_NO_WINDOW,
        )
        # Look for "DHCP Enabled: Yes" in the output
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
            ["powershell", "-Command",
             "(Invoke-WebRequest -Uri 'https://api.ipify.org' -UseBasicParsing -TimeoutSec 5).Content"],
            capture_output=True, text=True, timeout=10,
            creationflags=_CREATE_NO_WINDOW,
        )
        ip = result.stdout.strip()
        if ip and "." in ip:
            return ip
    except Exception:
        pass
    try:
        result = subprocess.run(
            ["powershell", "-Command",
             "(Invoke-WebRequest -Uri 'https://ifconfig.me' -UseBasicParsing -TimeoutSec 5).Content"],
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


def enable_rotation():
    """Enable IP rotation on restart."""
    print_header("ENABLE IP ROTATION")

    adapter, current_ip = _get_real_adapter()
    if not adapter:
        print_error("No active network adapter found!")
        print_info("Make sure you're connected to a network.")
        return

    if not _is_dhcp_enabled():
        print_warning("DHCP not detected!")
        print_info("IP rotation requires DHCP (dynamic IP from your router).")
        confirm = input(f"\n  {Colors.BRIGHT_YELLOW}Continue anyway? (y/n): {Colors.RESET}").strip().lower()
        if confirm != 'y':
            print_info("Cancelled.")
            return

    print_info(f"Adapter: {Colors.BRIGHT_WHITE}{adapter}{Colors.RESET}")
    print_info(f"Current IP: {Colors.BRIGHT_WHITE}{current_ip}{Colors.RESET}")
    print()

    # Create the batch script targeting the specific adapter
    batch_path = _get_batch_path()
    batch_content = f"""@echo off
:: Iriun IP Rotator - Changes IP on each restart
:: Adapter: {adapter}

:: Wait for network to initialize
timeout /t 8 /nobreak >nul

:: Release current IP on the specific adapter
ipconfig /release "{adapter}" >nul 2>&1

:: Wait a moment
timeout /t 3 /nobreak >nul

:: Renew IP (gets a new one from DHCP)
ipconfig /renew "{adapter}" >nul 2>&1

:: Flush DNS for clean start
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
        print_success("Rotation task registered in Task Scheduler")
        print()
        print_info("IP rotation is now ENABLED")
        print_info(f"Target adapter: {adapter}")
        print_info(f"Current IP: {current_ip}")
        print_info("On each restart, your IP will be released and renewed")
        print()
        print_warning("Note: This changes your LOCAL IP (e.g. 10.0.0.x)")
        print_warning("Your router assigns the new IP - it may give the same one")
        print_warning("For public IP changes, use a VPN")
        journal.record_change(CATEGORY, "generic", "ip_rotation", "IP Rotation",
                              {"enabled": False}, {"enabled": True})
    else:
        print_error(f"Failed to create task: {result.stderr}")
        print_info("Make sure Task Scheduler is running")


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


def rotate_now():
    """Manually rotate IP right now."""
    print_header("ROTATE IP NOW")

    adapter, old_ip = _get_real_adapter()
    if not adapter:
        print_error("No active network adapter found!")
        return

    print_info(f"Adapter: {Colors.BRIGHT_WHITE}{adapter}{Colors.RESET}")
    print_info(f"Current IP: {Colors.BRIGHT_WHITE}{old_ip}{Colors.RESET}")
    print()

    # Release
    print_status("Releasing IP...")
    subprocess.run(
        ["ipconfig", "/release", adapter],
        capture_output=True, timeout=15, creationflags=_CREATE_NO_WINDOW,
    )

    time.sleep(3)

    # Renew
    print_status("Renewing IP (requesting new address from router)...")
    subprocess.run(
        ["ipconfig", "/renew", adapter],
        capture_output=True, timeout=30, creationflags=_CREATE_NO_WINDOW,
    )

    # Flush DNS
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
        print_success("IP changed successfully!")
    else:
        print_warning("IP didn't change")
        print_info("Your router's DHCP lease may still be active.")
        print_info("To force a new IP:")
        print_info("  1. Log into your router (usually 192.168.1.1 or 10.0.0.1)")
        print_info("  2. Find DHCP settings")
        print_info("  3. Reduce the lease time to 1 minute")
        print_info("  4. Or: release IP -> restart router -> renew IP")
        print_info("  5. Or: set a static IP different from current one")


def run():
    """Interactive menu for IP rotation."""
    while True:
        print_header("ROTATING IP")
        show_status()
        print()

        print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}OPTIONS{Colors.RESET}")
        print_separator("-", 50, Colors.DIM)
        print_menu_item(1, "Enable IP Rotation", "Change IP on every restart", Colors.BRIGHT_GREEN)
        print_menu_item(2, "Disable IP Rotation", "Stop changing IP on restart", Colors.BRIGHT_YELLOW)
        print_menu_item(3, "Rotate Now", "Release and renew IP immediately", Colors.BRIGHT_CYAN)
        print_menu_item("b", "Back to Main Menu", "", Colors.BRIGHT_RED)

        choice = input(f"\n  {Colors.BRIGHT_CYAN}Select option: {Colors.RESET}").strip().lower()

        if choice == "b":
            break
        elif choice == "1":
            enable_rotation()
        elif choice == "2":
            disable_rotation()
        elif choice == "3":
            rotate_now()
        else:
            print_error("Invalid option")

        input(f"\n  {Colors.DIM}Press Enter to continue...{Colors.RESET}")


def run_all():
    """Non-interactive: enable IP rotation."""
    enable_rotation()
