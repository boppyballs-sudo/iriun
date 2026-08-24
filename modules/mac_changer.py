"""MAC Address Changer - Spoofs your network adapter's MAC address.

Similar to Technitium MAC Address Changer but built into Iriun.
Changes the MAC address of your network adapter via registry.

How it works:
1. Reads the current MAC address of your adapter
2. Generates a random MAC address (or you provide one)
3. Sets it in the adapter's registry (NetworkAddress value)
4. Restarts the adapter to apply the change

Safety:
- All changes are journaled and reversible
- Original MAC is saved before any change
- Random MACs use the locally-administered bit (safe for networking)
- Can restore original MAC at any time
"""

import os
import sys
import subprocess
import random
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
CATEGORY = "network"
ADAPTER_CLASS = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e972-e325-11ce-bfc1-08002be10318}"


def _generate_random_mac():
    """Generate a random locally-administered MAC address.

    The first byte's second-least-significant bit is set to 1
    (locally-administered) and the least-significant bit is 0
    (unicast). This ensures the MAC is valid and won't conflict
    with real manufacturer MACs.
    """
    # First byte: 0x02 (locally-administered, unicast)
    # Remaining 5 bytes: random
    first_byte = 0x02
    rest = [random.randint(0x00, 0xFF) for _ in range(5)]
    mac_bytes = [first_byte] + rest
    return ''.join(f'{b:02X}' for b in mac_bytes)


def _format_mac(mac):
    """Format MAC address with dashes (Windows format)."""
    if not mac or len(mac) != 12:
        return mac
    return '-'.join(mac[i:i+2] for i in range(0, 12, 2))


def _format_mac_colon(mac):
    """Format MAC address with colons (standard format)."""
    if not mac or len(mac) != 12:
        return mac
    return ':'.join(mac[i:i+2] for i in range(0, 12, 2))


def get_network_adapters():
    """Get all network adapters with their MAC addresses."""
    import winreg
    adapters = []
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

                        # Get original MAC
                        try:
                            mac, _ = winreg.QueryValueEx(k, "NetworkAddress")
                            current_mac = mac.replace('-', '').replace(':', '').upper()
                        except FileNotFoundError:
                            current_mac = None

                        # Get permanent MAC from registry
                        try:
                            perm_mac, _ = winreg.QueryValueEx(k, "PermanentAddress")
                            if isinstance(perm_mac, str):
                                original_mac = perm_mac.replace('-', '').replace(':', '').upper()
                            else:
                                original_mac = None
                        except FileNotFoundError:
                            original_mac = None

                        # Check if adapter is virtual/loopback
                        try:
                            characteristics, _ = winreg.QueryValueEx(k, "Characteristics")
                            is_virtual = bool(characteristics & 0x1)  # NCF_VIRTUAL
                        except (FileNotFoundError, OSError):
                            is_virtual = False

                        # Check if it's a WAN/VPN/Bluetooth adapter (skip these)
                        skip_keywords = [
                            "wan miniport", "bluetooth", "vpn", "tunnel",
                            "teredo", "isatap", "loopback", "miniport",
                            "debug", "ras", "pppoe", "pptp", "l2tp",
                        ]
                        is_skip = any(kw in desc.lower() for kw in skip_keywords)

                        adapters.append({
                            "index": sub,
                            "name": desc,
                            "current_mac": current_mac,
                            "original_mac": original_mac,
                            "is_virtual": is_virtual,
                            "is_skip": is_skip,
                            "key_path": f"{ADAPTER_CLASS}\\{sub}",
                        })
                except (FileNotFoundError, OSError):
                    continue
    except (FileNotFoundError, OSError):
        pass
    return adapters


def get_active_adapters():
    """Get only physical, active network adapters."""
    all_adapters = get_network_adapters()
    return [a for a in all_adapters if not a["is_virtual"] and not a["is_skip"]]


def set_mac_address(adapter, new_mac):
    """Set a new MAC address for an adapter.

    Args:
        adapter: dict from get_network_adapters()
        new_mac: 12-character hex string (no separators)

    Returns:
        dict with ok, changed, message
    """
    new_mac = new_mac.replace('-', '').replace(':', '').upper()

    if len(new_mac) != 12:
        return journal.result(ok=False, message="Invalid MAC address (must be 12 hex characters)")

    # Validate hex
    try:
        int(new_mac, 16)
    except ValueError:
        return journal.result(ok=False, message="Invalid MAC address (not valid hex)")

    # Save original for undo
    original = {"mac": adapter.get("current_mac"), "adapter": adapter["name"]}

    # Set via registry
    key_path = adapter["key_path"]
    res = journal.set_registry_value(
        CATEGORY, "HKLM", key_path,
        "NetworkAddress", new_mac, "REG_SZ",
    )

    if res["ok"]:
        # Restart the adapter to apply
        _restart_adapter(adapter["name"])
        formatted = _format_mac(new_mac)
        return journal.result(
            ok=True, changed=res["changed"],
            message=f"MAC changed to {formatted} on {adapter['name']}",
        )
    return res


def restore_mac(adapter):
    """Restore the original MAC address for an adapter."""
    original_mac = adapter.get("original_mac")
    if not original_mac:
        # Try to delete the NetworkAddress value to restore default
        key_path = adapter["key_path"]
        res = journal.delete_registry_value(CATEGORY, "HKLM", key_path, "NetworkAddress")
        if res["ok"]:
            _restart_adapter(adapter["name"])
            return journal.result(ok=True, changed=res["changed"],
                                 message=f"MAC restored to default on {adapter['name']}")
        return res

    return set_mac_address(adapter, original_mac)


def _restart_adapter(adapter_name):
    """Restart a network adapter to apply MAC change.

    Uses netsh interface commands which work even when Get-NetAdapter is broken.
    """
    try:
        # Find the interface name from ipconfig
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
            time.sleep(2)
    except Exception:
        pass


def show_adapters():
    """Display all network adapters with their MAC addresses."""
    adapters = get_active_adapters()
    if not adapters:
        print_warning("No network adapters found")
        return adapters

    print(f"\n  {Colors.BRIGHT_WHITE}{Colors.BOLD}NETWORK ADAPTERS{Colors.RESET}")
    print_separator("=", 60, Colors.BRIGHT_CYAN)

    for i, adapter in enumerate(adapters):
        current = _format_mac_colon(adapter["current_mac"]) if adapter["current_mac"] else "N/A"
        original = _format_mac_colon(adapter["original_mac"]) if adapter["original_mac"] else "N/A"

        # Check if MAC is spoofed
        is_spoofed = (adapter["current_mac"] and adapter["original_mac"] and
                      adapter["current_mac"] != adapter["original_mac"])

        status = f"{Colors.BRIGHT_YELLOW}[SPOOFED]{Colors.RESET}" if is_spoofed else f"{Colors.BRIGHT_GREEN}[ORIGINAL]{Colors.RESET}"

        print(f"  {Colors.BRIGHT_WHITE}[{i}]{Colors.RESET} {adapter['name']} {status}")
        print(f"      Current:  {Colors.BRIGHT_CYAN}{current}{Colors.RESET}")
        if adapter["original_mac"]:
            print(f"      Original: {Colors.DIM}{original}{Colors.RESET}")

    print_separator("=", 60, Colors.BRIGHT_CYAN)
    return adapters


def run():
    """Interactive MAC address changer menu."""
    while True:
        print_header("MAC ADDRESS CHANGER")
        adapters = show_adapters()

        if not adapters:
            input(f"\n  {Colors.DIM}Press Enter to continue...{Colors.RESET}")
            return

        print(f"\n  {Colors.BRIGHT_WHITE}{Colors.BOLD}OPTIONS{Colors.RESET}")
        print_separator("-", 50, Colors.DIM)
        print_menu_item(1, "Random MAC", "Generate and apply a random MAC address", Colors.BRIGHT_GREEN)
        print_menu_item(2, "Custom MAC", "Enter a specific MAC address", Colors.BRIGHT_CYAN)
        print_menu_item(3, "Restore Original", "Restore the factory MAC address", Colors.BRIGHT_YELLOW)
        print_menu_item(4, "Restore All", "Restore all adapters to original MACs", Colors.BRIGHT_YELLOW)
        print_menu_item("b", "Back to Main Menu", "", Colors.BRIGHT_RED)

        choice = input(f"\n  {Colors.BRIGHT_CYAN}Select option: {Colors.RESET}").strip().lower()

        if choice == "b":
            break
        elif choice == "1":
            # Random MAC
            if len(adapters) == 1:
                adapter = adapters[0]
            else:
                print()
                idx_str = input(f"  {Colors.BRIGHT_WHITE}Adapter index [0]: {Colors.RESET}").strip()
                idx = int(idx_str) if idx_str.isdigit() else 0
                if idx < 0 or idx >= len(adapters):
                    print_error("Invalid adapter index")
                    input(f"\n  {Colors.DIM}Press Enter to continue...{Colors.RESET}")
                    continue
                adapter = adapters[idx]

            new_mac = _generate_random_mac()
            print_info(f"Generated random MAC: {Colors.BRIGHT_WHITE}{_format_mac_colon(new_mac)}{Colors.RESET}")
            confirm = input(f"  {Colors.BRIGHT_YELLOW}Apply to {adapter['name']}? (y/n): {Colors.RESET}").strip().lower()
            if confirm == 'y':
                res = set_mac_address(adapter, new_mac)
                print_status(res["message"], "SUCCESS" if res["ok"] else "ERROR")
                if res["changed"]:
                    print_warning("You may need to restart your network connection or PC")

        elif choice == "2":
            # Custom MAC
            if len(adapters) == 1:
                adapter = adapters[0]
            else:
                print()
                idx_str = input(f"  {Colors.BRIGHT_WHITE}Adapter index [0]: {Colors.RESET}").strip()
                idx = int(idx_str) if idx_str.isdigit() else 0
                if idx < 0 or idx >= len(adapters):
                    print_error("Invalid adapter index")
                    input(f"\n  {Colors.DIM}Press Enter to continue...{Colors.RESET}")
                    continue
                adapter = adapters[idx]

            print()
            print_info("Enter MAC address (e.g., 02-AB-CD-EF-12-34 or 02ABCDEF1234)")
            custom_mac = input(f"  {Colors.BRIGHT_WHITE}MAC address: {Colors.RESET}").strip()
            if custom_mac:
                res = set_mac_address(adapter, custom_mac)
                print_status(res["message"], "SUCCESS" if res["ok"] else "ERROR")
                if res["changed"]:
                    print_warning("You may need to restart your network connection or PC")

        elif choice == "3":
            # Restore one adapter
            if len(adapters) == 1:
                adapter = adapters[0]
            else:
                print()
                idx_str = input(f"  {Colors.BRIGHT_WHITE}Adapter index [0]: {Colors.RESET}").strip()
                idx = int(idx_str) if idx_str.isdigit() else 0
                if idx < 0 or idx >= len(adapters):
                    print_error("Invalid adapter index")
                    input(f"\n  {Colors.DIM}Press Enter to continue...{Colors.RESET}")
                    continue
                adapter = adapters[idx]

            res = restore_mac(adapter)
            print_status(res["message"], "SUCCESS" if res["ok"] else "ERROR")
            if res["changed"]:
                print_warning("You may need to restart your network connection or PC")

        elif choice == "4":
            # Restore all
            print()
            for adapter in adapters:
                if adapter["current_mac"] and adapter["original_mac"] and adapter["current_mac"] != adapter["original_mac"]:
                    res = restore_mac(adapter)
                    print_status(res["message"], "SUCCESS" if res["ok"] else "ERROR")
                elif adapter["current_mac"] and not adapter["original_mac"]:
                    # Check if NetworkAddress is set
                    res = restore_mac(adapter)
                    if res["changed"]:
                        print_status(res["message"], "SUCCESS")
            print_success("All adapters restored")
            print_warning("You may need to restart your PC")

        else:
            print_error("Invalid option")

        input(f"\n  {Colors.DIM}Press Enter to continue...{Colors.RESET}")


def run_all():
    """Non-interactive: show adapter status."""
    show_adapters()
