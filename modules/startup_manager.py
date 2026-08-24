"""Startup Manager - Manage startup programs."""

import os
import winreg
import shutil


def check_admin():
    """Check if running with admin privileges."""
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def get_startup_folder():
    """Get the user's Startup folder path."""
    return os.path.join(os.environ['APPDATA'], 
                       r"Microsoft\Windows\Start Menu\Programs\Startup")


def get_common_startup_folder():
    """Get the common Startup folder path."""
    return os.path.join(os.environ['ProgramData'],
                       r"Microsoft\Windows\Start Menu\Programs\Startup")


def scan_registry_startup():
    """Scan Windows registry for startup entries."""
    entries = []
    locations = [
        (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", "HKCU\\Run"),
        (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\RunOnce", "HKCU\\RunOnce"),
        (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Run", "HKLM\\Run"),
        (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\RunOnce", "HKLM\\RunOnce"),
    ]
    
    for hive, path, location_name in locations:
        try:
            key = winreg.OpenKey(hive, path, 0, winreg.KEY_READ)
            count = winreg.QueryInfoKey(key)[1]  # Get number of values
            for i in range(count):
                try:
                    name, value, _ = winreg.EnumValue(key, i)
                    # Extract executable path from command
                    exe_path = value
                    if '"' in value:
                        exe_path = value.split('"')[1]
                    else:
                        exe_path = value.split('/')[0].split(' ')[0]
                    
                    entries.append({
                        'name': name,
                        'command': value,
                        'path': exe_path,
                        'source': location_name,
                        'type': 'registry',
                        'enabled': True
                    })
                except OSError:
                    continue
            winreg.CloseKey(key)
        except FileNotFoundError:
            continue
    
    return entries


def scan_startup_folders():
    """Scan Startup folders for startup programs."""
    entries = []
    folders = [
        (get_startup_folder(), "User Startup"),
        (get_common_startup_folder(), "Common Startup")
    ]
    
    for folder, location_name in folders:
        if not os.path.exists(folder):
            continue
            
        for item in os.listdir(folder):
            item_path = os.path.join(folder, item)
            if os.path.isfile(item_path) or os.path.islink(item_path):
                entries.append({
                    'name': os.path.splitext(item)[0],
                    'command': item_path,
                    'path': item_path,
                    'source': location_name,
                    'type': 'folder',
                    'enabled': True
                })
    
    return entries


def scan_all_startup():
    """Scan all startup locations and return combined entries."""
    entries = []
    entries.extend(scan_registry_startup())
    entries.extend(scan_startup_folders())
    return entries


def display_startup_entries(entries):
    """Display startup entries in a formatted table."""
    if not entries:
        print("\n  No startup programs found.")
        return
    
    print(f"\n  Found {len(entries)} startup programs:\n")
    print(f"  {'#':>4}  {'Name':<30}  {'Source':<20}  {'Command'}")
    print("  " + "-" * 90)
    
    for i, entry in enumerate(entries, 1):
        name = entry['name'][:28]
        source = entry['source'][:18]
        command = entry['command']
        if len(command) > 40:
            command = command[:37] + "..."
        print(f"  {i:>4}  {name:<30}  {source:<20}  {command}")


def disable_startup_entry(entry):
    """Disable a startup entry by removing it from registry or startup folder."""
    try:
        if entry['type'] == 'registry':
            # Parse the source to get hive and path
            source = entry['source']
            hive_name, reg_path = source.split('\\', 1)
            
            hive_map = {
                "HKCU": winreg.HKEY_CURRENT_USER,
                "HKLM": winreg.HKEY_LOCAL_MACHINE,
            }
            
            hive = hive_map.get(hive_name)
            if hive is None:
                print(f"  Unknown hive: {hive_name}")
                return False
            
            # Check admin rights for HKLM
            if hive == winreg.HKEY_LOCAL_MACHINE and not check_admin():
                print("  Admin privileges required to modify HKLM registry keys.")
                print("  Please restart the application as administrator.")
                return False
            
            from modules import journal
            res = journal.delete_registry_value(
                "startup_manager", hive_name.upper(), reg_path, entry['name']
            )
            if not res["ok"]:
                print(f"  Error disabling {entry['name']}: {res['message']}")
                return False
            if not res["changed"]:
                print(f"  Entry not found: {entry['name']}")
                return False
            print(f"  Disabled: {entry['name']} (removed from {entry['source']})")
            return True
            
        elif entry['type'] == 'folder':
            # Move file to a backup location or delete
            file_path = entry['path']
            backup_dir = os.path.join(os.path.expanduser('~'), 'Desktop', 'Startup Backup')
            os.makedirs(backup_dir, exist_ok=True)
            
            backup_path = os.path.join(backup_dir, os.path.basename(file_path))
            shutil.move(file_path, backup_path)
            print(f"  Disabled: {entry['name']} (moved to {backup_path})")
            return True
            
    except PermissionError:
        print(f"  Permission denied: {entry['name']} (run as admin)")
        return False
    except FileNotFoundError:
        print(f"  Entry not found: {entry['name']}")
        return False
    except OSError as e:
        print(f"  Error disabling {entry['name']}: {e}")
        return False
    
    return False


def enable_startup_entry(entry):
    """Enable a startup entry by re-adding it to registry or startup folder."""
    try:
        if entry['type'] == 'registry':
            # Parse the source to get hive and path
            source = entry['source']
            hive_name, reg_path = source.split('\\', 1)
            
            hive_map = {
                "HKCU": winreg.HKEY_CURRENT_USER,
                "HKLM": winreg.HKEY_LOCAL_MACHINE,
            }
            
            hive = hive_map.get(hive_name)
            if hive is None:
                print(f"  Unknown hive: {hive_name}")
                return False
            
            # Check admin rights for HKLM
            if hive == winreg.HKEY_LOCAL_MACHINE and not check_admin():
                print("  Admin privileges required to modify HKLM registry keys.")
                print("  Please restart the application as administrator.")
                return False
            
            from modules import journal
            command = entry.get('command', '')
            if not command:
                # Entry dict lost its command - recover it from the change journal
                key_id = f"{hive_name.upper()}\\{reg_path}\\{entry['name']}"
                jentry = journal._load()["changes"].get(f"registry:{key_id}")
                if jentry and jentry.get("original", {}).get("exists"):
                    command = journal._decode_reg(jentry["original"]["data"])
            
            res = journal.set_registry_value(
                "startup_manager", hive_name.upper(), reg_path,
                entry['name'], command, "REG_SZ",
            )
            if not res["ok"]:
                print(f"  Error enabling {entry['name']}: {res['message']}")
                return False
            print(f"  Enabled: {entry['name']} (added to {entry['source']})")
            return True
            
        elif entry['type'] == 'folder':
            # Move file back from backup
            backup_dir = os.path.join(os.path.expanduser('~'), 'Desktop', 'Startup Backup')
            backup_path = os.path.join(backup_dir, os.path.basename(entry['path']))
            
            if not os.path.exists(backup_path):
                print(f"  Backup not found: {backup_path}")
                return False
            
            shutil.move(backup_path, entry['path'])
            print(f"  Enabled: {entry['name']} (restored to startup folder)")
            return True
            
    except PermissionError:
        print(f"  Permission denied: {entry['name']} (run as admin)")
        return False
    except FileNotFoundError:
        print(f"  Entry not found: {entry['name']}")
        return False
    except OSError as e:
        print(f"  Error enabling {entry['name']}: {e}")
        return False
    
    return False


def run():
    """Run the startup manager module."""
    print("\n--- Startup Manager ---\n")
    
    if not check_admin():
        print("  Warning: Not running as administrator.")
        print("  Some startup entries may not be modifiable.\n")
    
    while True:
        print("\nOptions:")
        print("  [v] View all startup programs")
        print("  [d] Disable a startup program")
        print("  [e] Enable a startup program")
        print("  [b] Back to main menu")
        choice = input("Choice: ").strip().lower()
        
        if choice == 'b':
            break
        elif choice == 'v':
            entries = scan_all_startup()
            display_startup_entries(entries)
        elif choice == 'd':
            entries = scan_all_startup()
            if not entries:
                print("\n  No startup programs found.")
                continue
            display_startup_entries(entries)
            
            num_input = input("\nEnter number to disable (or 'c' to cancel): ").strip()
            if num_input.lower() == 'c':
                continue
            if num_input.isdigit():
                idx = int(num_input) - 1
                if 0 <= idx < len(entries):
                    disable_startup_entry(entries[idx])
                else:
                    print("  Invalid number.")
            else:
                print("  Invalid input.")
        elif choice == 'e':
            entries = scan_all_startup()
            if not entries:
                print("\n  No startup programs found.")
                continue
            display_startup_entries(entries)
            
            num_input = input("\nEnter number to enable (or 'c' to cancel): ").strip()
            if num_input.lower() == 'c':
                continue
            if num_input.isdigit():
                idx = int(num_input) - 1
                if 0 <= idx < len(entries):
                    enable_startup_entry(entries[idx])
                else:
                    print("  Invalid number.")
            else:
                print("  Invalid input.")
        else:
            print("  Unknown option.")


def run_all():
    """Non-interactive: display all startup entries."""
    entries = scan_all_startup()
    display_startup_entries(entries)
