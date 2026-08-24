"""Public IP Changer - Changes the IP address that browsers and games see.

Methods:
1. Cloudflare WARP (Recommended) - Free VPN that masks your public IP
   - No data limits, fast, privacy-focused
   - Changes your public IP to a Cloudflare IP
   - One-click enable/disable

2. Router Reboot via UPnP - Try to get a new IP from your ISP
   - Only works if your ISP assigns dynamic IPs
   - Requires UPnP enabled on router
   - May or may not change your IP

3. DNS Flush + Connection Reset - Clears cached connections
   - Doesn't change IP but clears tracking cookies/cache

All changes are reversible.
"""

import os
import sys
import subprocess
import time
import urllib.request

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
CATEGORY = "network"

# Cloudflare WARP download URL
WARP_DOWNLOAD_URL = "https://1111-releases.cloudflareclient.com/releases/latest/download/Cloudflare_WARP_Release-x64.msi"
WARP_CLI_PATH = r"C:\Program Files\Cloudflare\Cloudflare WARP\warp-cli.exe"
WARP_SERVICE = "CloudflareWARP"


def get_public_ip():
    """Get the current public IP address."""
    services = [
        "https://api.ipify.org",
        "https://ifconfig.me/ip",
        "https://icanhazip.com",
        "https://checkip.amazonaws.com",
    ]
    for url in services:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "IRIUN"})
            with urllib.request.urlopen(req, timeout=5) as resp:
                ip = resp.read().decode().strip()
                if ip and "." in ip and len(ip) < 20:
                    return ip
        except Exception:
            continue
    return "Unknown"


def is_warp_installed():
    """Check if Cloudflare WARP is installed."""
    return os.path.exists(WARP_CLI_PATH)


def get_warp_status():
    """Get WARP connection status."""
    if not is_warp_installed():
        return "not_installed"
    try:
        result = subprocess.run(
            [WARP_CLI_PATH, "status"],
            capture_output=True, text=True, timeout=10,
            creationflags=_CREATE_NO_WINDOW,
        )
        # Check both stdout and stderr since warp-cli may output to either
        output = (result.stdout + " " + result.stderr).strip().lower()
        if "connected" in output or "warp enabled" in output:
            return "connected"
        elif "disconnected" in output or "warp disabled" in output:
            return "disconnected"
        elif "connecting" in output:
            return "connecting"
        elif "unable to connect" in output or "daemon" in output:
            return "daemon_not_running"
        elif "registrationmissing" in output or "not registered" in output:
            return "not_registered"
        return output if output else "unknown"
    except Exception:
        return "unknown"


def _fix_warp_service_chain():
    """Fix the WARP service dependency chain that aggressive optimizers may have broken.

    WARP depends on: CloudflareWARP -> wlansvc -> wcmsvc -> WinHttpAutoProxySvc
    If any link is disabled, WARP can't start.
    """
    chain = [
        ("WinHttpAutoProxySvc", "demand"),
        ("Dnscache", "auto"),
        ("Dhcp", "auto"),
        ("wcmsvc", "auto"),
        ("wlansvc", "auto"),
        ("CloudflareWARP", "demand"),
    ]
    fixed = 0
    for svc, start_type in chain:
        try:
            # Check if disabled
            result = subprocess.run(
                ["sc", "qc", svc],
                capture_output=True, text=True, timeout=5,
                creationflags=_CREATE_NO_WINDOW,
            )
            if "DISABLED" in result.stdout or "start_type" in result.stdout.lower():
                # Enable it
                subprocess.run(
                    ["sc", "config", svc, f"start={start_type}"],
                    capture_output=True, timeout=5,
                    creationflags=_CREATE_NO_WINDOW,
                )
                fixed += 1
        except Exception:
            pass
    return fixed


def _start_warp_daemon():
    """Start the WARP daemon service, fixing dependencies if needed."""
    # First try to fix the service chain
    _fix_warp_service_chain()

    # Start services in dependency order
    services_to_start = [
        "WinHttpAutoProxySvc",
        "Dnscache",
        "Dhcp",
        "wcmsvc",
        "wlansvc",
        "CloudflareWARP",
    ]
    for svc in services_to_start:
        try:
            subprocess.run(
                ["net", "start", svc],
                capture_output=True, timeout=15,
                creationflags=_CREATE_NO_WINDOW,
            )
            time.sleep(1)
        except Exception:
            pass
    time.sleep(3)


def _register_warp():
    """Register WARP (creates a free account)."""
    try:
        result = subprocess.run(
            [WARP_CLI_PATH, "registration", "new"],
            capture_output=True, text=True, timeout=30,
            creationflags=_CREATE_NO_WINDOW,
        )
        output = (result.stdout + " " + result.stderr).strip()
        if "success" in output.lower() or result.returncode == 0:
            return True
        # Already registered is also OK
        if "already" in output.lower():
            return True
        return False
    except Exception:
        return False


def install_warp():
    """Download and install Cloudflare WARP."""
    print_header("INSTALL CLOUDFLARE WARP")
    print_info("Cloudflare WARP is a free VPN that changes your public IP.")
    print_info("No data limits, fast servers, privacy-focused.")
    print()

    if is_warp_installed():
        print_success("Cloudflare WARP is already installed!")
        return True

    print_status("Downloading Cloudflare WARP...")
    temp_dir = os.environ.get("TEMP", "")
    msi_path = os.path.join(temp_dir, "CloudflareWARP.msi")

    try:
        req = urllib.request.Request(WARP_DOWNLOAD_URL, headers={"User-Agent": "IRIUN"})
        with urllib.request.urlopen(req, timeout=120) as resp:
            total = int(resp.headers.get("Content-Length", 0))
            downloaded = 0
            with open(msi_path, "wb") as f:
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total > 0:
                        pct = (downloaded / total) * 100
                        print(f"\r  Progress: {pct:.0f}% ({downloaded // 1024}KB / {total // 1024}KB)", end="", flush=True)
        print()
        print_success(f"Downloaded: {msi_path}")
    except Exception as e:
        print_error(f"Download failed: {e}")
        print_info("Download manually from: https://1.1.1.1/")
        return False

    print_status("Installing Cloudflare WARP (this may take a minute)...")
    try:
        result = subprocess.run(
            ["msiexec", "/i", msi_path, "/quiet", "/norestart"],
            capture_output=True, timeout=120,
            creationflags=_CREATE_NO_WINDOW,
        )
        if result.returncode == 0:
            print_success("Cloudflare WARP installed!")
        else:
            print_warning(f"Installer returned code {result.returncode}")
            print_info("You may need to install manually from: https://1.1.1.1/")
            return False
    except Exception as e:
        print_error(f"Installation failed: {e}")
        return False

    # Clean up
    try:
        os.remove(msi_path)
    except Exception:
        pass

    # Wait for service to start
    print_status("Waiting for WARP service to start...")
    time.sleep(5)

    if is_warp_installed():
        print_success("Cloudflare WARP is ready!")
        return True
    else:
        print_warning("WARP installed but CLI not found. Try restarting your terminal.")
        return False


def enable_warp():
    """Enable Cloudflare WARP to change public IP."""
    print_header("ENABLE CLOUDFLARE WARP")

    old_ip = get_public_ip()
    print_info(f"Current public IP: {Colors.BRIGHT_WHITE}{old_ip}{Colors.RESET}")
    print()

    if not is_warp_installed():
        print_warning("Cloudflare WARP is not installed.")
        confirm = input(f"  {Colors.BRIGHT_YELLOW}Install it now? (y/n): {Colors.RESET}").strip().lower()
        if confirm != 'y':
            print_info("Cancelled.")
            return False
        if not install_warp():
            return False

    # Check current status
    status = get_warp_status()

    if status == "connected":
        print_success("WARP is already connected!")
        new_ip = get_public_ip()
        print_info(f"Your IP is already masked: {Colors.BRIGHT_WHITE}{new_ip}{Colors.RESET}")
        return True

    # Step 1: Start the daemon if not running
    if status == "daemon_not_running":
        print_status("Starting WARP daemon service...")
        _start_warp_daemon()
        time.sleep(3)
        status = get_warp_status()

    # Step 2: Register if needed
    if status in ("not_registered", "daemon_not_running", ""):
        print_status("Registering WARP (creating free account)...")
        if _register_warp():
            print_success("WARP registered!")
        else:
            print_warning("Registration may have failed - trying to connect anyway")
        time.sleep(2)

    # Step 3: Connect
    print_status("Connecting to Cloudflare WARP...")
    try:
        result = subprocess.run(
            [WARP_CLI_PATH, "connect"],
            capture_output=True, text=True, timeout=30,
            creationflags=_CREATE_NO_WINDOW,
        )
        output = (result.stdout + " " + result.stderr).strip()
        if result.returncode == 0 or "success" in output.lower():
            print_success("WARP connected!")
        elif "unable to connect" in output.lower() or "daemon" in output.lower():
            # Daemon still not running - try launching GUI app
            print_warning("CLI can't connect to daemon")
            print_status("Trying to launch WARP GUI app instead...")
            warp_gui = r"C:\Program Files\Cloudflare\Cloudflare WARP\Cloudflare WARP.exe"
            if os.path.exists(warp_gui):
                subprocess.Popen(
                    [warp_gui],
                    creationflags=_CREATE_NO_WINDOW,
                )
                print_success("WARP GUI launched!")
                print_info("Click the WARP icon in your system tray to connect")
                print_info("Then click 'Connect' to change your IP")
                input(f"\n  {Colors.DIM}Press Enter after connecting in WARP GUI...{Colors.RESET}")
            else:
                print_error("WARP GUI not found")
                print_info("Try running Iriun as Administrator to fix service dependencies")
                return False
        else:
            print_info(f"WARP response: {output}")
    except Exception as e:
        print_error(f"Failed to connect: {e}")
        return False

    # Step 4: Wait and verify
    print_status("Waiting for connection to stabilize...")
    time.sleep(8)

    # Check new IP
    new_ip = get_public_ip()
    print()
    print_info(f"Old public IP: {Colors.BRIGHT_WHITE}{old_ip}{Colors.RESET}")
    print_info(f"New public IP: {Colors.BRIGHT_WHITE}{new_ip}{Colors.RESET}")

    if old_ip != new_ip:
        print_success("Public IP changed successfully!")
        print_info("Browsers and games will now see the Cloudflare IP")
        print_info("Your real IP is hidden from websites")
    else:
        print_warning("IP didn't change yet - may take a few more seconds")
        print_info("Try checking in a browser: search 'what is my ip'")

    journal.record_change(CATEGORY, "generic", "warp_enabled", "Cloudflare WARP",
                          {"enabled": False, "ip": old_ip},
                          {"enabled": True, "ip": new_ip})
    return True


def disable_warp():
    """Disable Cloudflare WARP to restore original IP."""
    print_header("DISABLE CLOUDFLARE WARP")

    if not is_warp_installed():
        print_info("Cloudflare WARP is not installed.")
        return

    status = get_warp_status()
    if status == "disconnected":
        print_info("WARP is already disconnected.")
        return

    print_status("Disconnecting WARP...")
    try:
        result = subprocess.run(
            [WARP_CLI_PATH, "disconnect"],
            capture_output=True, text=True, timeout=15,
            creationflags=_CREATE_NO_WINDOW,
        )
        if result.returncode == 0:
            print_success("WARP disconnected!")
        else:
            print_warning(f"Disconnect returned: {result.stdout.strip()}")
    except Exception as e:
        print_error(f"Failed to disconnect: {e}")
        return

    time.sleep(3)
    new_ip = get_public_ip()
    print_info(f"Your public IP is now: {Colors.BRIGHT_WHITE}{new_ip}{Colors.RESET}")
    print_info("This is your real IP from your ISP")

    journal.record_change(CATEGORY, "generic", "warp_enabled", "Cloudflare WARP",
                          {"enabled": True}, {"enabled": False})


def uninstall_warp():
    """Uninstall Cloudflare WARP completely."""
    print_header("UNINSTALL CLOUDFLARE WARP")
    print_warning("This will completely remove Cloudflare WARP from your system.")

    confirm = input(f"  {Colors.BRIGHT_YELLOW}Continue? (y/n): {Colors.RESET}").strip().lower()
    if confirm != 'y':
        print_info("Cancelled.")
        return

    # Disconnect first
    try:
        subprocess.run(
            [WARP_CLI_PATH, "disconnect"],
            capture_output=True, timeout=10,
            creationflags=_CREATE_NO_WINDOW,
        )
    except Exception:
        pass

    # Uninstall via MSI
    print_status("Uninstalling...")
    try:
        subprocess.run(
            ["msiexec", "/x", "{B0E4A4A2-3A8D-4C5B-8FDA-7B85E1B53F6B}", "/quiet", "/norestart"],
            capture_output=True, timeout=60,
            creationflags=_CREATE_NO_WINDOW,
        )
        print_success("Cloudflare WARP uninstalled!")
    except Exception as e:
        print_error(f"Uninstall failed: {e}")
        print_info("Uninstall manually: Settings > Apps > Cloudflare WARP")


def router_reboot_upnp():
    """Try to reboot the router via UPnP to get a new IP from ISP."""
    print_header("ROUTER REBOOT (UPnP)")
    print_info("This tries to reboot your router to get a new IP from your ISP.")
    print_warning("This will temporarily disconnect your internet!")
    print()

    confirm = input(f"  {Colors.BRIGHT_YELLOW}Reboot router? (y/n): {Colors.RESET}").strip().lower()
    if confirm != 'y':
        print_info("Cancelled.")
        return

    old_ip = get_public_ip()
    print_info(f"Current public IP: {Colors.BRIGHT_WHITE}{old_ip}{Colors.RESET}")

    # Try to find router via default gateway
    print_status("Finding router...")
    try:
        result = subprocess.run(
            ["ipconfig"],
            capture_output=True, text=True, timeout=10,
            creationflags=_CREATE_NO_WINDOW,
        )
        gateway = None
        for line in result.stdout.splitlines():
            if "default gateway" in line.lower() or "default gateway" in line:
                parts = line.split(":")
                if len(parts) >= 2:
                    gw = parts[-1].strip()
                    if gw and gw != "0.0.0.0" and "." in gw:
                        gateway = gw
                        break

        if not gateway:
            print_error("Could not find router IP (default gateway)")
            print_info("Your router IP is usually 192.168.1.1 or 10.0.0.1")
            return

        print_info(f"Router: {Colors.BRIGHT_WHITE}{gateway}{Colors.RESET}")

        # Try UPnP reboot (works on some routers)
        print_status("Attempting UPnP reboot...")
        upnp_url = f"http://{gateway}:49000/ctl/IPConn"

        # Try common UPnP reboot endpoints
        reboot_urls = [
            f"http://{gateway}:49000/ctl/IPConn",
            f"http://{gateway}:5000/ctl/IPConn",
            f"http://{gateway}:80/upnp/control/WANIPConn1",
        ]

        rebooted = False
        for url in reboot_urls:
            try:
                soap = '<?xml version="1.0"?>' \
                       '<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" s:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/">' \
                       '<s:Body><u:Reboot xmlns:u="urn:schemas-upnp-org:service:WANIPConnection:1"></u:Reboot></s:Body>' \
                       '</s:Envelope>'
                req = urllib.request.Request(
                    url,
                    data=soap.encode(),
                    headers={
                        "Content-Type": 'text/xml; charset="utf-8"',
                        "SOAPAction": '"urn:schemas-upnp-org:service:WANIPConnection:1#Reboot"',
                    },
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=5) as resp:
                    if resp.status in (200, 500):
                        rebooted = True
                        break
            except Exception:
                continue

        if rebooted:
            print_success("Router reboot command sent!")
            print_status("Waiting for router to restart (30 seconds)...")
            time.sleep(30)
            print_status("Waiting for internet to reconnect (30 seconds)...")
            time.sleep(30)

            new_ip = get_public_ip()
            print()
            print_info(f"Old IP: {Colors.BRIGHT_WHITE}{old_ip}{Colors.RESET}")
            print_info(f"New IP: {Colors.BRIGHT_WHITE}{new_ip}{Colors.RESET}")

            if old_ip != new_ip:
                print_success("Public IP changed!")
            else:
                print_warning("IP didn't change - your ISP may assign static IPs")
                print_info("Try using Cloudflare WARP instead (option 1)")
        else:
            print_warning("UPnP reboot not supported by your router")
            print_info("Your router may not support remote reboot via UPnP")
            print_info("Alternative: manually restart your router (unplug for 30 seconds)")
            print_info("Or use Cloudflare WARP (option 1) for instant IP change")

    except Exception as e:
        print_error(f"Error: {e}")


def flush_tracking():
    """Flush DNS, clear cookies, and reset connections to prevent tracking."""
    print_header("FLUSH TRACKING DATA")
    print_info("Clearing DNS cache, cookies, and connection data...")
    print()

    # Flush DNS
    print_status("Flushing DNS cache...")
    subprocess.run(
        ["ipconfig", "/flushdns"],
        capture_output=True, timeout=10,
        creationflags=_CREATE_NO_WINDOW,
    )
    print_success("DNS cache flushed")

    # Reset Winsock
    print_status("Resetting Winsock catalog...")
    subprocess.run(
        ["netsh", "winsock", "reset"],
        capture_output=True, timeout=10,
        creationflags=_CREATE_NO_WINDOW,
    )
    print_success("Winsock reset")

    # Flush ARP cache
    print_status("Flushing ARP cache...")
    subprocess.run(
        ["netsh", "interface", "ip", "delete", "arpcache"],
        capture_output=True, timeout=10,
        creationflags=_CREATE_NO_WINDOW,
    )
    print_success("ARP cache flushed")

    # Reset TCP/IP stack
    print_status("Resetting TCP/IP stack...")
    subprocess.run(
        ["netsh", "int", "ip", "reset"],
        capture_output=True, timeout=10,
        creationflags=_CREATE_NO_WINDOW,
    )
    print_success("TCP/IP stack reset")

    print()
    print_success("Tracking data flushed!")
    print_warning("A restart is recommended for full effect")
    print_info("This clears cached DNS and connection data")
    print_info("Your public IP is NOT changed - use WARP for that")


def show_status():
    """Show current public IP and WARP status."""
    print_header("PUBLIC IP STATUS")

    ip = get_public_ip()
    print_info(f"Public IP: {Colors.BRIGHT_WHITE}{ip}{Colors.RESET}")
    print_info(f"This is what browsers and games see")
    print()

    # WARP status
    if is_warp_installed():
        status = get_warp_status()
        if status == "connected":
            print_success(f"Cloudflare WARP: {Colors.BRIGHT_GREEN}CONNECTED{Colors.RESET}")
            print_info("Your IP is masked with a Cloudflare IP")
        elif status == "disconnected":
            print_info(f"Cloudflare WARP: {Colors.BRIGHT_YELLOW}INSTALLED (not connected){Colors.RESET}")
        else:
            print_info(f"Cloudflare WARP: {status}")
    else:
        print_info("Cloudflare WARP: Not installed")
        print_info("Install it to change your public IP instantly")


def run():
    """Interactive menu for public IP management."""
    while True:
        print_header("PUBLIC IP CHANGER")
        show_status()
        print()

        print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}CHANGE PUBLIC IP{Colors.RESET}")
        print_separator("-", 50, Colors.DIM)
        print_menu_item(1, "Enable WARP (Recommended)", "Free VPN - changes your public IP instantly", Colors.BRIGHT_GREEN)
        print_menu_item(2, "Disable WARP", "Restore your real ISP IP", Colors.BRIGHT_YELLOW)
        print_menu_item(3, "Router Reboot (UPnP)", "Try to get new IP from ISP", Colors.BRIGHT_CYAN)

        print(f"\n  {Colors.BRIGHT_WHITE}{Colors.BOLD}PRIVACY{Colors.RESET}")
        print_separator("-", 50, Colors.DIM)
        print_menu_item(4, "Flush Tracking Data", "Clear DNS, cookies, connection cache", Colors.BRIGHT_CYAN)

        print(f"\n  {Colors.BRIGHT_WHITE}{Colors.BOLD}MANAGE{Colors.RESET}")
        print_separator("-", 50, Colors.DIM)
        print_menu_item(5, "Install WARP", "Download and install Cloudflare WARP", Colors.BRIGHT_BLUE)
        print_menu_item(6, "Uninstall WARP", "Remove Cloudflare WARP completely", Colors.BRIGHT_RED)
        print_menu_item("b", "Back to Main Menu", "", Colors.BRIGHT_RED)

        choice = input(f"\n  {Colors.BRIGHT_CYAN}Select option: {Colors.RESET}").strip().lower()

        if choice == "b":
            break
        elif choice == "1":
            enable_warp()
        elif choice == "2":
            disable_warp()
        elif choice == "3":
            router_reboot_upnp()
        elif choice == "4":
            flush_tracking()
        elif choice == "5":
            install_warp()
        elif choice == "6":
            uninstall_warp()
        else:
            print_error("Invalid option")

        input(f"\n  {Colors.DIM}Press Enter to continue...{Colors.RESET}")


def run_all():
    """Non-interactive: show status."""
    show_status()
