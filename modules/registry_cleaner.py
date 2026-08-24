"""Registry Cleaner - Clean invalid registry entries."""

import os
import winreg


def check_admin():
    """Check if running with admin privileges."""
    try:
        import ctypes
        return ctypes.windll.shell32.IsUserAnAdmin()
    except Exception:
        return False


def scan_app_paths():
    """Scan HKCU App Paths for entries pointing to non-existent files."""
    issues = []
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\App Paths", 0, winreg.KEY_READ)
        count = winreg.QueryInfoKey(key)[0]
        for i in range(count):
            try:
                subkey_name = winreg.EnumKey(key, i)
                subkey = winreg.OpenKey(key, subkey_name, 0, winreg.KEY_READ)
                try:
                    default_val, _ = winreg.QueryValueEx(subkey, "")
                    if default_val and os.path.isabs(default_val) and not os.path.isfile(default_val):
                        issues.append({
                            "hive": "HKCU",
                            "key": f"Software\\Microsoft\\Windows\\CurrentVersion\\App Paths\\{subkey_name}",
                            "name": subkey_name,
                            "value": default_val,
                            "reason": "Target file does not exist",
                        })
                except FileNotFoundError:
                    pass
                winreg.CloseKey(subkey)
            except OSError:
                continue
        winreg.CloseKey(key)
    except FileNotFoundError:
        pass
    return issues


def scan_startup_entries():
    """Scan Run keys for entries pointing to non-existent files."""
    issues = []
    locations = [
        (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run"),
        (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\RunOnce"),
        (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Run"),
        (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\RunOnce"),
    ]
    for hive, path in locations:
        try:
            key = winreg.OpenKey(hive, path, 0, winreg.KEY_READ)
            count = winreg.QueryInfoKey(key)[1]
            for i in range(count):
                try:
                    name, value, _ = winreg.EnumValue(key, i)
                    if value and os.path.isabs(value):
                        exe_path = value.split("/")[0].split('"')[0].strip()
                        if not os.path.isfile(exe_path):
                            hive_name = "HKCU" if hive == winreg.HKEY_CURRENT_USER else "HKLM"
                            issues.append({
                                "hive": hive_name,
                                "key": path,
                                "name": name,
                                "value": value,
                                "reason": "Target executable does not exist",
                            })
                except OSError:
                    continue
            winreg.CloseKey(key)
        except FileNotFoundError:
            continue
    return issues


def scan_uninstall_entries():
    """Scan Uninstall keys for entries with missing DisplayIcon or InstallLocation."""
    issues = []
    locations = [
        (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_LOCAL_MACHINE, r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
    ]
    for hive, path in locations:
        try:
            key = winreg.OpenKey(hive, path, 0, winreg.KEY_READ)
            count = winreg.QueryInfoKey(key)[0]
            for i in range(count):
                try:
                    subkey_name = winreg.EnumKey(key, i)
                    subkey = winreg.OpenKey(key, subkey_name, 0, winreg.KEY_READ)
                    try:
                        display_icon, _ = winreg.QueryValueEx(subkey, "DisplayIcon")
                        if display_icon and os.path.isabs(display_icon) and not os.path.isfile(display_icon):
                            hive_name = "HKCU" if hive == winreg.HKEY_CURRENT_USER else "HKLM"
                            issues.append({
                                "hive": hive_name,
                                "key": f"{path}\\{subkey_name}",
                                "name": subkey_name,
                                "value": display_icon,
                                "reason": "DisplayIcon points to missing file",
                            })
                    except FileNotFoundError:
                        pass
                    winreg.CloseKey(subkey)
                except OSError:
                    continue
            winreg.CloseKey(key)
        except FileNotFoundError:
            continue
    return issues


def scan_file_extensions():
    """Scan file extension associations for orphaned handlers."""
    issues = []
    try:
        key = winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, "", 0, winreg.KEY_READ)
        count = winreg.QueryInfoKey(key)[0]
        for i in range(count):
            try:
                ext_name = winreg.EnumKey(key, i)
                if not ext_name.startswith("."):
                    continue
                ext_key = winreg.OpenKey(key, ext_name, 0, winreg.KEY_READ)
                try:
                    prog_id, _ = winreg.QueryValueEx(ext_key, "")
                    if prog_id:
                        try:
                            handler_key = winreg.OpenKey(key, prog_id, 0, winreg.KEY_READ)
                            try:
                                command, _ = winreg.QueryValueEx(handler_key, r"shell\open\command")
                                if command and os.path.isabs(command):
                                    exe_path = command.split("/")[0].split('"')[0].strip()
                                    if not os.path.isfile(exe_path):
                                        issues.append({
                                            "hive": "HKCR",
                                            "key": ext_name,
                                            "name": prog_id,
                                            "value": exe_path,
                                            "reason": "Handler executable not found",
                                        })
                            except FileNotFoundError:
                                pass
                            winreg.CloseKey(handler_key)
                        except FileNotFoundError:
                            pass
                except FileNotFoundError:
                    pass
                winreg.CloseKey(ext_key)
            except OSError:
                continue
        winreg.CloseKey(key)
    except FileNotFoundError:
        pass
    return issues


def scan_all():
    """Run all scans and return combined issues."""
    all_issues = []
    all_issues.extend(scan_app_paths())
    all_issues.extend(scan_startup_entries())
    all_issues.extend(scan_uninstall_entries())
    all_issues.extend(scan_file_extensions())
    return all_issues


def display_issues(issues):
    """Display found issues in a formatted table."""
    if not issues:
        print("  No invalid registry entries found.")
        return
    print(f"\n  Found {len(issues)} invalid registry entries:\n")
    print(f"  {'#':>4}  {'Hive':<6}  {'Name':<30}  {'Reason'}")
    print("  " + "-" * 70)
    for i, issue in enumerate(issues, 1):
        name = issue["name"][:28]
        print(f"  {i:>4}  {issue['hive']:<6}  {name:<30}  {issue['reason']}")


def clean_issues(issues):
    """Remove identified invalid registry entries."""
    removed = 0
    for issue in issues:
        try:
            hive_map = {
                "HKCU": winreg.HKEY_CURRENT_USER,
                "HKLM": winreg.HKEY_LOCAL_MACHINE,
                "HKCR": winreg.HKEY_CLASSES_ROOT,
            }
            hive = hive_map.get(issue["hive"])
            if hive is None:
                continue
            if issue["hive"] == "HKCR":
                key_path = issue["key"]
            else:
                key_path = issue["key"]
            key = winreg.OpenKey(hive, key_path, 0, winreg.KEY_WRITE)
            winreg.DeleteValue(key, issue["name"])
            winreg.CloseKey(key)
            print(f"  Removed: {issue['hive']}\\{issue['key']}\\{issue['name']}")
            removed += 1
        except PermissionError:
            print(f"  Permission denied: {issue['name']} (run as admin)")
        except FileNotFoundError:
            print(f"  Already removed: {issue['name']}")
        except OSError as e:
            print(f"  Error removing {issue['name']}: {e}")
    return removed


def run():
    """Run the registry cleaner module."""
    print("\n--- Registry Cleaner ---\n")

    if not check_admin():
        print("  Warning: Not running as administrator.")
        print("  Some registry keys may not be accessible.\n")

    print("Scanning registry for invalid entries...")
    issues = scan_all()
    display_issues(issues)

    if not issues:
        print("\nRegistry is clean!")
        return

    print(f"\nOptions:")
    print("  [c] Clean all invalid entries")
    print("  [b] Back to main menu")
    choice = input("Choice: ").strip().lower()

    if choice == "c":
        if not check_admin():
            print("\n  Admin privileges required to modify registry.")
            print("  Please restart the application as administrator.")
            return
        removed = clean_issues(issues)
        print(f"\n  Cleaned {removed} invalid registry entries.")
    elif choice == "b":
        return
    else:
        print("  Unknown option.")


def run_all():
    """Non-interactive: scan and display registry issues (read-only)."""
    print("Scanning registry for invalid entries...")
    issues = scan_all()
    display_issues(issues)
    if issues:
        print(f"\n  Found {len(issues)} issues. Run interactively to clean them.")
    else:
        print("\n  Registry is clean!")
