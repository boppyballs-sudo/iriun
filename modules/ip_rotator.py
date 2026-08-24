"""Rotating IP - Changes your IP address on each restart.

Uses Windows Task Scheduler to run a script on boot that releases and
renews the DHCP lease, effectively getting a new IP from your router.

How it works:
1. Creates a batch script that runs ipconfig /release + /renew
2. Registers a Task Scheduler task to run it on startup
3. On each restart, the script runs before login, getting a new IP

Requirements:
- DHCP must be enabled on your network adapter (most home networks use DHCP)
- Your router must assign dynamic IPs (not static)
- Admin privileges for Task Scheduler

Note: This changes your LOCAL IP (192.168.x.x), not your public IP.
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
    """Get the directory for storing the rotation script."""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _get_batch_path():
    """Get the path to the IP rotation batch script."""
    return os.path.join(_get_script_dir(), "iriuun_ip_rotate.bat")


def _get_adapter_name():
    """Get the name of the active network adapter."""
    try:
        result = subprocess.run(
            ["powershell", "-Command",
             "(Get-NetAdapter | Where-Object {$_.Status -eq 'Up'} | Select-Object -First 1).Name"],
            capture_output=True, text=True, timeout=15,
            creationflags=_CREATE_NO_WINDOW,
        )
        adapter = result.stdout.strip().strip('"')
        if adapter:
            return adapter
    except Exception:
        pass
    return None


def _is_dhcp_enabled():
    """Check if DHCP is enabled on the active adapter."""
    try:
        result = subprocess.run(
            ["powershell", "-Command",
             "(Get-NetIPInterface -AddressFamily IPv4 | Where-Object {$_.Dhcp -eq 'Enabled'} | Measure-Object).Count"],
            capture_output=True, text=True, timeout=15,
            creationflags=_CREATE_NO_WINDOW,
        )
        count = result.stdout.strip()
        return count.isdigit() and int(count) > 0
    except Exception:
        pass
    return False


def get_current_ip():
    """Get the current local IP address."""
    try:
        result = subprocess.run(
            ["powershell", "-Command",
             "(Get-NetIPAddress -AddressFamily IPv4 | Where-Object {$_.IPAddress -notlike '127.*'} | Select-Object -First 1).IPAddress"],
            capture_output=True, text=True, timeout=15,
            creationflags=_CREATE_NO_WINDOW,
        )
        ip = result.stdout.strip()
        if ip:
            return ip
    except Exception:
        pass
    return "Unknown"


def show_status():
    """Show current IP rotation status."""
    print_header("ROTATING IP STATUS")

    current_ip = get_current_ip()
    print_info(f"Current local IP: {Colors.BRIGHT_WHITE}{current_ip}{Colors.RESET}")

    adapter = _get_adapter_name()
    if adapter:
        print_info(f"Active adapter: {Colors.BRIGHT_WHITE}{adapter}{Colors.RESET}")
    else:
        print_warning("No active network adapter found")

    dhcp = _is_dhcp_enabled()
    if dhcp:
        print_success("DHCP: Enabled (IP rotation will work)")
    else:
        print_warning("DHCP: Not detected (IP rotation may not work)")
        print_info("Your network may use static IPs - rotation requires DHCP")

    # Check if task exists
    try:
        result = subprocess.run(
            ["schtasks", "/Query", "/TN", TASK_NAME],
            capture_output=True, text=True, timeout=10,
            creationflags=_CREATE_NO_WINDOW,
        )
        if result.returncode == 0:
            print_success(f"Rotation task: Active (runs on every restart)")
        else:
            print_info("Rotation task: Not installed")
    except Exception:
        print_info("Rotation task: Unknown")

    # Check if batch script exists
    batch_path = _get_batch_path()
    if os.path.exists(batch_path):
        print_success(f"Rotation script: {batch_path}")
    else:
        print_info("Rotation script: Not created yet")


def enable_rotation():
    """Enable IP rotation on restart."""
    print_header("ENABLE IP ROTATION")

    # Check DHCP
    if not _is_dhcp_enabled():
        print_warning("DHCP not detected on any adapter!")
        print_info("IP rotation requires DHCP (dynamic IP assignment).")
        print_info("If your router uses static IPs, this won't work.")
        confirm = input(f"\n  {Colors.BRIGHT_YELLOW}Continue anyway? (y/n): {Colors.RESET}").strip().lower()
        if confirm != 'y':
            print_info("Cancelled.")
            return

    # Get current IP
    current_ip = get_current_ip()
    print_info(f"Current IP: {Colors.BRIGHT_WHITE}{current_ip}{Colors.RESET}")
    print()

    # Create the batch script
    batch_path = _get_batch_path()
    adapter = _get_adapter_name()

    if adapter:
        # Target specific adapter
        batch_content = f"""@echo off
:: Iriun IP Rotator - Changes IP on each restart
:: Generated by Iriun PC Optimizer
:: Adapter: {adapter}

:: Wait for network to initialize
timeout /t 5 /nobreak >nul

:: Release current IP
ipconfig /release "{adapter}" >nul 2>&1

:: Wait a moment
timeout /t 2 /nobreak >nul

:: Renew IP (gets a new one from DHCP)
ipconfig /renew "{adapter}" >nul 2>&1

:: Flush DNS for clean start
ipconfig /flushdns >nul 2>&1
"""
    else:
        # Release/renew all adapters
        batch_content = """@echo off
:: Iriun IP Rotator - Changes IP on each restart
:: Generated by Iriun PC Optimizer

:: Wait for network to initialize
timeout /t 5 /nobreak >nul

:: Release all IPs
ipconfig /release >nul 2>&1

:: Wait a moment
timeout /t 2 /nobreak >nul

:: Renew all IPs
ipconfig /renew >nul 2>&1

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
    # Delete existing task if present
    subprocess.run(
        ["schtasks", "/Delete", "/TN", TASK_NAME, "/F"],
        capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW,
    )

    # Create new task - runs at startup with admin privileges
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
        print_info("On each restart, your IP will be released and renewed")
        print_info(f"Current IP: {current_ip}")
        print_info("After restart, you'll get a different IP from your router")
        print()
        print_warning("Note: This changes your LOCAL IP (192.168.x.x)")
        print_warning("For public IP changes, use a VPN")
        journal.record_change(CATEGORY, "generic", "ip_rotation", "IP Rotation",
                              {"enabled": False}, {"enabled": True})
    else:
        print_error(f"Failed to create task: {result.stderr}")
        print_info("Make sure Task Scheduler is running")


def disable_rotation():
    """Disable IP rotation."""
    print_header("DISABLE IP ROTATION")

    # Delete the task
    result = subprocess.run(
        ["schtasks", "/Delete", "/TN", TASK_NAME, "/F"],
        capture_output=True, text=True, timeout=10,
        creationflags=_CREATE_NO_WINDOW,
    )

    if result.returncode == 0:
        print_success("Rotation task removed")
    else:
        print_info("No rotation task found (already disabled)")

    # Remove the batch script
    batch_path = _get_batch_path()
    if os.path.exists(batch_path):
        try:
            os.remove(batch_path)
            print_success("Rotation script removed")
        except Exception as e:
            print_warning(f"Could not remove script: {e}")

    print_success("IP rotation disabled")
    journal.record_change(CATEGORY, "generic", "ip_rotation", "IP Rotation",
                          {"enabled": True}, {"enabled": False})


def rotate_now():
    """Manually rotate IP right now."""
    print_header("ROTATE IP NOW")

    old_ip = get_current_ip()
    print_info(f"Current IP: {Colors.BRIGHT_WHITE}{old_ip}{Colors.RESET}")

    adapter = _get_adapter_name()
    print_status("Releasing IP...")

    if adapter:
        subprocess.run(
            ["ipconfig", "/release", adapter],
            capture_output=True, timeout=15, creationflags=_CREATE_NO_WINDOW,
        )
    else:
        subprocess.run(
            ["ipconfig", "/release"],
            capture_output=True, timeout=15, creationflags=_CREATE_NO_WINDOW,
        )

    time.sleep(2)

    print_status("Renewing IP...")
    if adapter:
        subprocess.run(
            ["ipconfig", "/renew", adapter],
            capture_output=True, timeout=30, creationflags=_CREATE_NO_WINDOW,
        )
    else:
        subprocess.run(
            ["ipconfig", "/renew"],
            capture_output=True, timeout=30, creationflags=_CREATE_NO_WINDOW,
        )

    # Flush DNS
    subprocess.run(
        ["ipconfig", "/flushdns"],
        capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW,
    )

    new_ip = get_current_ip()
    print()
    print_info(f"Old IP: {Colors.BRIGHT_WHITE}{old_ip}{Colors.RESET}")
    print_info(f"New IP: {Colors.BRIGHT_WHITE}{new_ip}{Colors.RESET}")

    if old_ip != new_ip:
        print_success("IP changed successfully!")
    else:
        print_warning("IP didn't change - your router may have reassigned the same IP")
        print_info("Try again in a few seconds, or restart your router")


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
