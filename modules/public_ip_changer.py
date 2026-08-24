"""Public IP Changer - Changes the IP that browsers and games see.

Uses TOR (The Onion Router) to route traffic through a private,
decentralized network. No tracking, no data collection, fully open source.

How it works:
1. Downloads TOR expert bundle (just the proxy, no browser)
2. Runs TOR as a local SOCKS5 proxy on 127.0.0.1:9050
3. Configures Windows proxy settings to route traffic through TOR
4. Your public IP changes to a TOR exit node IP

To revert: Disable TOR proxy and your real IP is restored.

Note: TOR adds latency (not ideal for gaming). Best for browsing privacy.
For gaming, use the MAC Changer + Local IP Rotator instead.
"""

import os
import sys
import subprocess
import time
import urllib.request
import zipfile
import shutil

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


def _setup_tor_proxy():
    """Configure socket to route through TOR SOCKS proxy."""
    import socks as socks_mod
    import socket
    socks_mod.set_default_proxy(socks_mod.SOCKS5, "127.0.0.1", TOR_SOCKS_PORT)
    socket.socket = socks_mod.socksocket


def _clear_tor_proxy():
    """Remove TOR proxy configuration from socket."""
    import socks as socks_mod
    import socket
    socks_mod.set_default_proxy(None)
    socket.socket = socket._orig_socket if hasattr(socket, '_orig_socket') else __import__('socket').socket

# TOR expert bundle URL (just the proxy, no browser)
TOR_BUNDLE_URL = "https://www.torproject.org/dist/torbrowser/15.0.20/tor-expert-bundle-windows-x86_64-15.0.20.tar.gz"
TOR_DIR = os.path.join(os.environ.get("LOCALAPPDATA", ""), "IriunTor")
TOR_EXE = os.path.join(TOR_DIR, "tor", "tor.exe")
TOR_DATA_DIR = os.path.join(TOR_DIR, "data")
TOR_SOCKS_PORT = 9050
TOR_CONTROL_PORT = 9051

# Registry paths for proxy settings
PROXY_KEY = r"Software\Microsoft\Windows\CurrentVersion\Internet Settings"


def get_public_ip():
    """Get the current public IP address.

    If TOR proxy is enabled, routes through TOR to get the TOR exit IP.
    Otherwise gets the direct IP.
    """
    tor_active = is_proxy_enabled() and is_tor_running()

    if tor_active:
        # Use curl.exe for TOR (more reliable than Python socks)
        services = [
            "https://api.ipify.org",
            "https://ifconfig.me/ip",
            "https://icanhazip.com",
        ]
        for url in services:
            try:
                result = subprocess.run(
                    ["curl.exe", "--socks5", "127.0.0.1:9050",
                     "-s", "--max-time", "15", url],
                    capture_output=True, text=True, timeout=20,
                    creationflags=_CREATE_NO_WINDOW,
                )
                ip = result.stdout.strip()
                if ip and "." in ip and len(ip) < 20:
                    return ip
            except Exception:
                continue
        return "Unknown"
    else:
        # Direct connection - use urllib
        services = [
            "https://api.ipify.org",
            "https://ifconfig.me/ip",
            "https://icanhazip.com",
        ]
        for url in services:
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "IRIUN"})
                with urllib.request.urlopen(req, timeout=10) as resp:
                    result = resp.read().decode().strip()
                    if result and "." in result and len(result) < 20:
                        return result
            except Exception:
                continue
        return "Unknown"


def get_tor_ip():
    """Get IP as seen through TOR proxy."""
    import socks
    import socket

    # Temporarily route through TOR
    old_socket = socket.socket
    try:
        socks.set_default_proxy(socks.SOCKS5, "127.0.0.1", TOR_SOCKS_PORT)
        socket.socket = socks.socksocket

        services = [
            "https://api.ipify.org",
            "https://ifconfig.me/ip",
        ]
        for url in services:
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "IRIUN"})
                with urllib.request.urlopen(req, timeout=15) as resp:
                    ip = resp.read().decode().strip()
                    if ip and "." in ip:
                        return ip
            except Exception:
                continue
    finally:
        socket.socket = old_socket
        socks.set_default_proxy(None)

    return "Unknown"


def is_tor_installed():
    """Check if TOR is installed."""
    return os.path.exists(TOR_EXE)


def is_tor_running():
    """Check if TOR process is running."""
    try:
        import psutil
        for proc in psutil.process_iter(['name']):
            if proc.info['name'] and 'tor.exe' in proc.info['name'].lower():
                return True
    except Exception:
        pass
    return False


def is_proxy_enabled():
    """Check if Windows proxy is set to TOR."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, PROXY_KEY, 0, winreg.KEY_READ) as k:
            try:
                enabled, _ = winreg.QueryValueEx(k, "ProxyEnable")
                if enabled:
                    try:
                        server, _ = winreg.QueryValueEx(k, "ProxyServer")
                        if "9050" in str(server):
                            return True
                    except FileNotFoundError:
                        pass
            except FileNotFoundError:
                pass
    except Exception:
        pass
    return False


def install_tor():
    """Download and install TOR expert bundle."""
    print_header("INSTALL TOR")
    print_info("TOR routes your traffic through a private, encrypted network.")
    print_info("No tracking, no data collection, fully open source.")
    print()

    if is_tor_installed():
        print_success("TOR is already installed!")
        return True

    print_status("Downloading TOR expert bundle...")
    os.makedirs(TOR_DIR, exist_ok=True)

    archive_path = os.path.join(TOR_DIR, "tor-bundle.tar.gz")

    try:
        req = urllib.request.Request(TOR_BUNDLE_URL, headers={"User-Agent": "IRIUN"})
        with urllib.request.urlopen(req, timeout=120) as resp:
            total = int(resp.headers.get("Content-Length", 0))
            downloaded = 0
            with open(archive_path, "wb") as f:
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total > 0:
                        pct = (downloaded / total) * 100
                        print(f"\r  Progress: {pct:.0f}% ({downloaded // 1024}KB)", end="", flush=True)
        print()
        print_success(f"Downloaded: {archive_path}")
    except Exception as e:
        print_error(f"Download failed: {e}")
        print_info("Download manually from: https://www.torproject.org/download/tor/")
        return False

    # Extract
    print_status("Extracting TOR...")
    try:
        import tarfile
        with tarfile.open(archive_path, "r:gz") as tar:
            tar.extractall(path=TOR_DIR)
        print_success("Extracted!")
    except Exception as e:
        print_error(f"Extraction failed: {e}")
        # Try with 7zip or tar command
        try:
            subprocess.run(
                ["tar", "-xzf", archive_path, "-C", TOR_DIR],
                capture_output=True, timeout=60,
                creationflags=_CREATE_NO_WINDOW,
            )
            print_success("Extracted via tar!")
        except Exception:
            print_error("Could not extract. Please install 7-Zip.")
            return False

    # Clean up archive
    try:
        os.remove(archive_path)
    except Exception:
        pass

    # Create data directory
    os.makedirs(TOR_DATA_DIR, exist_ok=True)

    if is_tor_installed():
        print_success("TOR installed successfully!")
        return True
    else:
        print_error("TOR executable not found after extraction")
        return False


def start_tor():
    """Start TOR as a background SOCKS5 proxy."""
    if not is_tor_installed():
        print_error("TOR is not installed. Run Install TOR first.")
        return False

    if is_tor_running():
        print_success("TOR is already running!")
        return True

    print_status("Starting TOR proxy...")

    # Create a minimal torrc config
    torrc_path = os.path.join(TOR_DIR, "torrc")
    torrc_content = f"""# Iriun TOR Configuration
SocksPort {TOR_SOCKS_PORT}
ControlPort {TOR_CONTROL_PORT}
DataDirectory {TOR_DATA_DIR}
Log notice stderr
ExitPolicy reject *:*
"""
    with open(torrc_path, 'w') as f:
        f.write(torrc_content)

    # Start TOR process
    try:
        subprocess.Popen(
            [TOR_EXE, "-f", torrc_path],
            cwd=TOR_DIR,
            creationflags=_CREATE_NO_WINDOW,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        print_status("Waiting for TOR to connect to the network...")
        time.sleep(15)

        if is_tor_running():
            print_success("TOR is running!")
            return True
        else:
            print_error("TOR failed to start")
            return False
    except Exception as e:
        print_error(f"Failed to start TOR: {e}")
        return False


def stop_tor():
    """Stop the TOR process."""
    if not is_tor_running():
        print_info("TOR is not running.")
        return

    print_status("Stopping TOR...")
    try:
        import psutil
        for proc in psutil.process_iter(['pid', 'name']):
            if proc.info['name'] and 'tor.exe' in proc.info['name'].lower():
                psutil.Process(proc.info['pid']).terminate()
        time.sleep(2)
        print_success("TOR stopped!")
    except Exception:
        # Fallback: taskkill
        subprocess.run(
            ["taskkill", "/F", "/IM", "tor.exe"],
            capture_output=True, timeout=10,
            creationflags=_CREATE_NO_WINDOW,
        )
        print_success("TOR stopped!")


def enable_proxy():
    """Enable Windows proxy to route through TOR."""
    import winreg

    print_status("Configuring Windows proxy settings...")

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, PROXY_KEY, 0, winreg.KEY_SET_VALUE) as k:
            # Set proxy server
            winreg.SetValueEx(k, "ProxyServer", 0, winreg.REG_SZ, f"socks=127.0.0.1:{TOR_SOCKS_PORT}")
            # Enable proxy
            winreg.SetValueEx(k, "ProxyEnable", 0, winreg.REG_DWORD, 1)
            # Set proxy override (local addresses bypass proxy)
            winreg.SetValueEx(k, "ProxyOverride", 0, winreg.REG_SZ,
                            "<local>;localhost;127.*;10.*;192.168.*;172.16.*;172.17.*;172.18.*;172.19.*;172.20.*;172.21.*;172.22.*;172.23.*;172.24.*;172.25.*;172.26.*;172.27.*;172.28.*;172.29.*;172.30.*;172.31.*")

        print_success("Proxy configured!")
        return True
    except Exception as e:
        print_error(f"Failed to configure proxy: {e}")
        return False


def disable_proxy():
    """Disable Windows proxy (restore direct connection)."""
    import winreg

    print_status("Disabling Windows proxy...")

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, PROXY_KEY, 0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, "ProxyEnable", 0, winreg.REG_DWORD, 0)
        print_success("Proxy disabled!")
        return True
    except Exception as e:
        print_error(f"Failed to disable proxy: {e}")
        return False


def enable_tor_ip():
    """Full flow: Install TOR, start it, enable proxy."""
    print_header("ENABLE TOR IP CHANGE")

    old_ip = get_public_ip()
    print_info(f"Current public IP: {Colors.BRIGHT_WHITE}{old_ip}{Colors.RESET}")
    print()

    # Install if needed
    if not is_tor_installed():
        if not install_tor():
            return False

    # Start TOR
    if not start_tor():
        return False

    # Enable proxy
    if not enable_proxy():
        return False

    # Wait and check new IP
    print_status("Waiting for TOR connection to stabilize...")
    time.sleep(10)

    new_ip = get_public_ip()
    print()
    print_info(f"Old public IP: {Colors.BRIGHT_WHITE}{old_ip}{Colors.RESET}")
    print_info(f"New public IP: {Colors.BRIGHT_WHITE}{new_ip}{Colors.RESET}")

    if old_ip != new_ip:
        print_success("Public IP changed via TOR!")
        print_info("Browsers now see a TOR exit node IP")
        print_info("Your real IP is hidden from all websites")
    else:
        print_warning("IP may take a moment to change")
        print_info("Open a browser and search 'what is my ip' to verify")

    print()
    print_warning("Note: TOR adds latency (not recommended for gaming)")
    print_info("For gaming, use MAC Changer + Local IP Rotator instead")

    journal.record_change(CATEGORY, "generic", "tor_enabled", "TOR IP Change",
                          {"enabled": False, "ip": old_ip},
                          {"enabled": True, "ip": new_ip})
    return True


def disable_tor_ip():
    """Full revert: Disable proxy, stop TOR."""
    print_header("DISABLE TOR IP CHANGE")

    disable_proxy()
    stop_tor()

    time.sleep(3)
    new_ip = get_public_ip()
    print_info(f"Your real public IP: {Colors.BRIGHT_WHITE}{new_ip}{Colors.RESET}")
    print_success("TOR IP change disabled - you're back to your real IP")

    journal.record_change(CATEGORY, "generic", "tor_enabled", "TOR IP Change",
                          {"enabled": True}, {"enabled": False})


def new_tor_circuit():
    """Get a new TOR circuit (new IP without restarting)."""
    print_header("NEW TOR CIRCUIT")

    if not is_tor_running():
        print_error("TOR is not running. Enable TOR first.")
        return

    old_ip = get_public_ip()
    print_info(f"Current IP: {Colors.BRIGHT_WHITE}{old_ip}{Colors.RESET}")

    # Send NEWNYM signal via control port
    try:
        import socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        sock.connect(("127.0.0.1", TOR_CONTROL_PORT))
        sock.send(b"AUTHENTICATE\r\n")
        response = sock.recv(1024)
        sock.send(b"SIGNAL NEWNYM\r\n")
        response = sock.recv(1024)
        sock.close()
        print_success("New TOR circuit requested!")
    except Exception:
        # Fallback: restart TOR
        print_status("Restarting TOR for new circuit...")
        stop_tor()
        time.sleep(3)
        start_tor()

    print_status("Waiting for new connection...")
    time.sleep(10)

    new_ip = get_public_ip()
    print_info(f"New IP: {Colors.BRIGHT_WHITE}{new_ip}{Colors.RESET}")

    if old_ip != new_ip:
        print_success("IP changed to new TOR exit node!")
    else:
        print_warning("IP may not have changed yet - try again in a few seconds")


def uninstall_tor():
    """Remove TOR completely."""
    print_header("UNINSTALL TOR")

    # Stop TOR first
    stop_tor()
    disable_proxy()

    # Remove files
    if os.path.exists(TOR_DIR):
        try:
            shutil.rmtree(TOR_DIR, ignore_errors=True)
            print_success("TOR files removed!")
        except Exception as e:
            print_warning(f"Could not remove all files: {e}")
    else:
        print_info("TOR directory not found")


def fix_network_services():
    """Fix network services broken by aggressive optimizer.

    Sets all VPN/networking services to correct start types.
    A restart is required for changes to take effect.
    """
    print_header("FIX NETWORK SERVICES")
    print_info("Repairing network services broken by aggressive optimizer...")
    print()

    services = [
        ("WinHttpAutoProxySvc", "demand", "WinHTTP Web Proxy"),
        ("wcmsvc", "auto", "Windows Connection Manager"),
        ("wlansvc", "auto", "WLAN AutoConfig"),
        ("WlanSvc", "auto", "WLAN AutoConfig (alt)"),
        ("Wcmsvc", "auto", "Connection Manager (alt)"),
        ("RasMan", "demand", "VPN Connection Manager"),
        ("RasAuto", "demand", "VPN Auto Connection"),
        ("SstpSvc", "demand", "SSTP VPN"),
        ("IKEEXT", "demand", "IKE/IPsec VPN"),
        ("PolicyAgent", "demand", "IPsec Policy"),
        ("Eaphost", "demand", "VPN Authentication"),
        ("Dnscache", "auto", "DNS Client"),
        ("Dhcp", "auto", "DHCP Client"),
        ("NlaSvc", "auto", "Network Location"),
        ("Netman", "demand", "Network Connections"),
        ("netprofm", "demand", "Network List"),
        ("nsi", "auto", "Network Store"),
        ("WwanSvc", "demand", "Mobile Broadband"),
        ("BFE", "auto", "Base Filtering Engine"),
        ("mpssvc", "auto", "Windows Firewall"),
    ]

    fixed = 0
    for svc, start_type, desc in services:
        try:
            result = subprocess.run(
                ["reg", "add", f"HKLM\\SYSTEM\\CurrentControlSet\\Services\\{svc}",
                 "/v", "Start", "/t", "REG_DWORD", "/d",
                 str({"auto": 2, "demand": 3, "disabled": 4}[start_type]), "/f"],
                capture_output=True, timeout=5,
                creationflags=_CREATE_NO_WINDOW,
            )
            if result.returncode == 0:
                fixed += 1
                print_success(f"{desc} ({svc}) -> {start_type}")
            else:
                print_warning(f"{desc} ({svc}) - could not set")
        except Exception:
            pass

    print()
    print_success(f"Fixed {fixed} services")
    print_warning("A RESTART IS REQUIRED for these changes to take effect")
    print_info("After restart, VPN and all network features will work again")
    print()
    print_info("Services fixed:")
    print_info("  - VPN (RasMan, IKEEXT, SSTP, IPsec)")
    print_info("  - WiFi (WLAN, Connection Manager)")
    print_info("  - Network (DNS, DHCP, Firewall)")
    print_info("  - Proxy (WinHTTP Auto-Proxy)")

    journal.record_change(CATEGORY, "generic", "network_services_fixed",
                          "Network Services Repair", {"fixed": 0}, {"fixed": fixed})


def show_status():
    """Show current TOR/proxy status."""
    print_header("PUBLIC IP STATUS")

    ip = get_public_ip()
    print_info(f"Public IP: {Colors.BRIGHT_WHITE}{ip}{Colors.RESET}")
    print_info("This is what browsers and games see right now")
    print()

    if is_tor_installed():
        print_success("TOR: Installed")
    else:
        print_info("TOR: Not installed")

    if is_tor_running():
        print_success("TOR Process: Running")
    else:
        print_info("TOR Process: Not running")

    if is_proxy_enabled():
        print_success("Proxy: Enabled (traffic routed through TOR)")
    else:
        print_info("Proxy: Disabled (direct connection)")


def run():
    """Interactive menu."""
    while True:
        print_header("PUBLIC IP CHANGER")
        show_status()
        print()

        print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}CHANGE PUBLIC IP{Colors.RESET}")
        print_separator("-", 50, Colors.DIM)
        print_menu_item(1, "Enable TOR IP Change", "Route traffic through TOR network", Colors.BRIGHT_GREEN)
        print_menu_item(2, "Disable TOR IP Change", "Restore real IP (direct connection)", Colors.BRIGHT_YELLOW)
        print_menu_item(3, "New TOR Circuit", "Get a different TOR exit IP", Colors.BRIGHT_CYAN)

        print(f"\n  {Colors.BRIGHT_WHITE}{Colors.BOLD}INSTALL / REMOVE{Colors.RESET}")
        print_separator("-", 50, Colors.DIM)
        print_menu_item(4, "Install TOR", "Download TOR expert bundle", Colors.BRIGHT_BLUE)
        print_menu_item(5, "Uninstall TOR", "Remove TOR completely", Colors.BRIGHT_RED)

        print(f"\n  {Colors.BRIGHT_WHITE}{Colors.BOLD}FIX NETWORK{Colors.RESET}")
        print_separator("-", 50, Colors.DIM)
        print_menu_item(6, "Fix Network Services", "Repair VPN/WiFi broken by optimizer", Colors.BRIGHT_MAGENTA)
        print_menu_item("b", "Back to Main Menu", "", Colors.BRIGHT_RED)

        choice = input(f"\n  {Colors.BRIGHT_CYAN}Select option: {Colors.RESET}").strip().lower()

        if choice == "b":
            break
        elif choice == "1":
            enable_tor_ip()
        elif choice == "2":
            disable_tor_ip()
        elif choice == "3":
            new_tor_circuit()
        elif choice == "4":
            install_tor()
        elif choice == "5":
            uninstall_tor()
        elif choice == "6":
            fix_network_services()
        else:
            print_error("Invalid option")

        input(f"\n  {Colors.DIM}Press Enter to continue...{Colors.RESET}")


def run_all():
    """Non-interactive: show status."""
    show_status()
