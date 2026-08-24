"""IRIUN Auto-Injector Setup.

Uses Windows Task Scheduler for reliable startup:
- Starts IMMEDIATELY when enabled (no restart needed)
- Runs at every user logon automatically
- Runs hidden in the background
- Survives Windows updates that clear startup folder
"""

import os
import sys
import subprocess
import json
import ctypes

# Hide all subprocess windows
_CREATE_NO_WINDOW = 0x08000000

TASK_NAME = "IRIUN_Roblox_Injector"


def _get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def _get_injector_paths():
    """Get the injector exe/script path and python path."""
    base = _get_base_dir()
    if getattr(sys, 'frozen', False):
        # PyInstaller build — injector is a separate exe or we use the main exe with --injector flag
        injector_exe = os.path.join(base, "IriunInjector.exe")
        if os.path.exists(injector_exe):
            return injector_exe, []
        # Fallback: use main exe
        return sys.executable, ["--injector"]
    else:
        # Dev mode — use pythonw + script
        injector_script = os.path.join(base, "roblox_injector.py")
        pythonw = sys.executable.replace("python.exe", "pythonw.exe")
        if not os.path.exists(pythonw):
            pythonw = sys.executable
        return pythonw, [injector_script]


def _is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except Exception:
        return False


def _run_schtasks(args):
    """Run schtasks.exe with the given arguments."""
    cmd = ["schtasks.exe"] + args
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=15, creationflags=_CREATE_NO_WINDOW)
        return result.returncode == 0, result.stdout + result.stderr
    except Exception as e:
        return False, str(e)


def _is_injector_running():
    """Check if the injector is already running."""
    try:
        result = subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq pythonw.exe", "/FO", "CSV", "/NH"],
            capture_output=True, text=True, timeout=5
, creationflags=_CREATE_NO_WINDOW)
        if "roblox_injector" in result.stdout.lower():
            return True
        # Also check for IriunInjector.exe
        result = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq IriunInjector.exe", "/FO", "CSV", "/NH"],
            capture_output=True, text=True, timeout=5
, creationflags=_CREATE_NO_WINDOW)
        if "IriunInjector" in result.stdout:
            return True
    except Exception:
        pass
    return False


def _kill_injector():
    """Kill any running injector instances."""
    for name in ["pythonw.exe", "IriunInjector.exe"]:
        try:
            subprocess.run(
                ["taskkill", "/F", "/IM", name],
                capture_output=True, timeout=5
, creationflags=_CREATE_NO_WINDOW)
        except Exception:
            pass


def _launch_injector():
    """Launch the injector now."""
    exe, args = _get_injector_paths()
    try:
        subprocess.Popen(
            [exe] + args,
            creationflags=subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS,
            close_fds=True
        )
        return True
    except Exception as e:
        print(f"  Failed to launch: {e}")
        return False


def enable_injector():
    """Enable auto-injector via Task Scheduler and start it immediately."""
    exe, args = _get_injector_paths()
    exe_dir = os.path.dirname(exe)

    # Build the task action
    if args:
        action_args = " ".join(f'"{a}"' for a in args)
        task_cmd = f'"{exe}" {action_args}'
    else:
        task_cmd = f'"{exe}"'

    # Create the task via XML for full control
    xml_content = f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>IRIUN Roblox Auto-Injector - automatically optimizes Roblox on launch</Description>
  </RegistrationInfo>
  <Triggers>
    <LogonTrigger>
      <Enabled>true</Enabled>
      <Delay>PT10S</Delay>
    </LogonTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author">
      <LogonType>InteractiveToken</LogonType>
      <RunLevel>LeastPrivilege</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <AllowHardTerminate>true</AllowHardTerminate>
    <StartWhenAvailable>true</StartWhenAvailable>
    <RunOnlyIfNetworkAvailable>false</RunOnlyIfNetworkAvailable>
    <AllowStartOnDemand>true</AllowStartOnDemand>
    <Enabled>true</Enabled>
    <Hidden>false</Hidden>
    <RunOnlyIfIdle>false</RunOnlyIfIdle>
    <WakeToRun>false</WakeToRun>
    <ExecutionTimeLimit>PT0S</ExecutionTimeLimit>
    <Priority>7</Priority>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>{exe}</Command>
      <Arguments>{" ".join(args) if args else ""}</Arguments>
      <WorkingDirectory>{exe_dir}</WorkingDirectory>
    </Exec>
  </Actions>
</Task>"""

    # Write temp XML file
    xml_path = os.path.join(exe_dir, "_task.xml")
    try:
        with open(xml_path, "w", encoding="utf-16") as f:
            f.write(xml_content)
    except IOError as e:
        print(f"  Failed to write task XML: {e}")
        return False

    # Delete existing task if any
    _run_schtasks(["/Delete", "/TN", TASK_NAME, "/F"])

    # Create the task
    ok, output = _run_schtasks(["/Create", "/TN", TASK_NAME, "/XML", xml_path, "/F"])

    # Clean up temp XML
    try:
        os.remove(xml_path)
    except Exception:
        pass

    if not ok:
        print(f"  Failed to create scheduled task: {output}")
        print("  Trying alternative method...")
        return _enable_via_registry_fallback(exe, args)

    print(f"  Scheduled task '{TASK_NAME}' created successfully")
    print("  Auto-injector will start on every Windows logon")

    # Start it NOW
    _kill_injector()
    import time
    time.sleep(1)
    if _launch_injector():
        print("  Injector started NOW")
    else:
        # Try starting via schtasks
        _run_schtasks(["/Run", "/TN", TASK_NAME])
        print("  Injector started via Task Scheduler")

    return True


def _enable_via_registry_fallback(exe, args):
    """Fallback: add to registry Run key if Task Scheduler fails."""
    import winreg
    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0, winreg.KEY_SET_VALUE
        )
        cmd = f'"{exe}"'
        if args:
            cmd += " " + " ".join(f'"{a}"' for a in args)
        winreg.SetValueEx(key, "IRIUN_Injector", 0, winreg.REG_SZ, cmd)
        winreg.CloseKey(key)
        print("  Added to registry startup (HKCU Run key)")
        print("  Auto-injector will start on every Windows logon")

        # Start it NOW
        _kill_injector()
        import time
        time.sleep(1)
        if _launch_injector():
            print("  Injector started NOW")
        return True
    except Exception as e:
        print(f"  Registry fallback failed: {e}")
        return False


def disable_injector():
    """Remove auto-injector from startup and stop it."""
    removed = False

    # Remove Task Scheduler task
    ok, _ = _run_schtasks(["/Delete", "/TN", TASK_NAME, "/F"])
    if ok:
        print(f"  Removed scheduled task '{TASK_NAME}'")
        removed = True

    # Remove registry key
    try:
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0, winreg.KEY_SET_VALUE
        )
        winreg.DeleteValue(key, "IRIUN_Injector")
        winreg.CloseKey(key)
        print("  Removed registry startup entry")
        removed = True
    except FileNotFoundError:
        pass
    except Exception:
        pass

    # Remove old startup folder entries
    startup_folder = os.path.join(
        os.environ.get("APPDATA", ""),
        "Microsoft", "Windows", "Start Menu", "Programs", "Startup"
    )
    for name in ["Iriun_Injector.vbs", "Iriun_Injector.bat"]:
        path = os.path.join(startup_folder, name)
        if os.path.exists(path):
            try:
                os.remove(path)
                print(f"  Removed {name}")
                removed = True
            except Exception:
                pass

    # Stop running injector
    _kill_injector()
    print("  Stopped running injector")

    if not removed:
        print("  No auto-injector entry found")
    return removed


def get_status():
    """Check if auto-injector is enabled and running."""
    # Check Task Scheduler
    ok, output = _run_schtasks(["/Query", "/TN", TASK_NAME, "/FO", "LIST"])
    task_exists = ok and TASK_NAME in output

    # Check registry
    reg_exists = False
    try:
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Run",
            0, winreg.KEY_READ
        )
        try:
            winreg.QueryValueEx(key, "IRIUN_Injector")
            reg_exists = True
        except FileNotFoundError:
            pass
        winreg.CloseKey(key)
    except Exception:
        pass

    # Check startup folder
    startup_folder = os.path.join(
        os.environ.get("APPDATA", ""),
        "Microsoft", "Windows", "Start Menu", "Programs", "Startup"
    )
    vbs_exists = os.path.exists(os.path.join(startup_folder, "Iriun_Injector.vbs"))
    bat_exists = os.path.exists(os.path.join(startup_folder, "Iriun_Injector.bat"))

    enabled = task_exists or reg_exists or vbs_exists or bat_exists
    running = _is_injector_running()

    return {
        "enabled": enabled,
        "running": running,
        "task_scheduler": task_exists,
        "registry": reg_exists,
        "startup_vbs": vbs_exists,
        "startup_bat": bat_exists,
    }


def main():
    """Main entry point with menu."""
    print("=" * 60)
    print("  IRIUN - ROBLOX INJECTOR SETUP")
    print("=" * 60)
    print()

    # Show current status
    status = get_status()
    if status["enabled"]:
        methods = []
        if status["task_scheduler"]:
            methods.append("Task Scheduler")
        if status["registry"]:
            methods.append("Registry")
        if status["startup_vbs"]:
            methods.append("Startup VBS")
        if status["startup_bat"]:
            methods.append("Startup BAT")
        print(f"  Status: ENABLED ({', '.join(methods)})")
    else:
        print("  Status: DISABLED")

    if status["running"]:
        print("  Injector: RUNNING")
    else:
        print("  Injector: NOT RUNNING")
    print()

    print("This will set up automatic Roblox optimization.")
    print("When Roblox starts, the injector will automatically:")
    print("  - Apply your saved FFlags to ALL Roblox installs")
    print("  - Set process priority to High")
    print("  - Force dedicated GPU")
    print("  - Disable fullscreen optimizations")
    print("  - Kill crash handler (frees CPU/memory)")
    print("  - Periodic memory trimming (prevents leaks)")
    print("  - Auto-detect bootstrappers (Froststrap, Bloxstrap, etc.)")
    print()
    print("[1] Enable Auto-Injector (start now + auto-start on logon)")
    print("[2] Disable Auto-Injector (stop + remove from startup)")
    print("[3] Exit")
    print()

    choice = input("Select option: ").strip()

    if choice == "1":
        print()
        enable_injector()
    elif choice == "2":
        print()
        disable_injector()
    elif choice == "3":
        print("Goodbye!")
    else:
        print("Invalid option")

    input("\nPress Enter to continue...")


if __name__ == "__main__":
    main()
