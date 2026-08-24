"""IRIUN Auto-Updater.

Checks GitHub Releases for new versions and updates automatically.
Free, no server needed — just upload new builds to GitHub Releases.

Setup:
1. Create a GitHub repo (e.g. github.com/you/iriun)
2. Upload Iriun.exe as a release asset
3. Set VERSION_URL below to your repo's releases API endpoint
"""

import os
import sys
import json
import urllib.request
import tempfile
import shutil
import subprocess
import time

# ============================================================================
# CONFIG — Change these for your repo
# ============================================================================
GITHUB_OWNER = "boppyballs-sudo"     # Your GitHub username
GITHUB_REPO = "iriun"                # Your repo name
VERSION_FILE = "version.json"        # Version file bundled with the exe
# ============================================================================

API_URL = f"https://api.github.com/repos/{GITHUB_OWNER}/{GITHUB_REPO}/releases/latest"
DOWNLOAD_DIR = tempfile.gettempdir()


def get_current_version():
    """Get the current version from the bundled version.json."""
    # In frozen exe, check exe directory first, then sys._MEIPASS (temp extract)
    if getattr(sys, 'frozen', False):
        exe_dir = os.path.dirname(sys.executable)
        # Check exe directory first (where updater writes it)
        vpath = os.path.join(exe_dir, VERSION_FILE)
        if os.path.exists(vpath):
            try:
                with open(vpath, "r") as f:
                    return json.load(f).get("version", "0.0.0")
            except (json.JSONDecodeError, IOError):
                pass
        # Fallback: check bundled data (sys._MEIPASS)
        meipass = getattr(sys, '_MEIPASS', exe_dir)
        vpath = os.path.join(meipass, VERSION_FILE)
        if os.path.exists(vpath):
            try:
                with open(vpath, "r") as f:
                    return json.load(f).get("version", "0.0.0")
            except (json.JSONDecodeError, IOError):
                pass
    else:
        base = os.path.dirname(os.path.abspath(__file__))
        vpath = os.path.join(base, VERSION_FILE)
        if os.path.exists(vpath):
            try:
                with open(vpath, "r") as f:
                    return json.load(f).get("version", "0.0.0")
            except (json.JSONDecodeError, IOError):
                pass
    return "0.0.0"


def parse_version(v):
    """Parse version string into tuple for comparison."""
    try:
        return tuple(int(x) for x in v.strip().split("."))
    except (ValueError, AttributeError):
        return (0, 0, 0)


def check_for_update():
    """Check GitHub for the latest release. Returns (new_version, download_url) or None."""
    try:
        req = urllib.request.Request(API_URL, headers={
            "User-Agent": "IRIUN-Updater",
            "Accept": "application/vnd.github.v3+json"
        })
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())

        tag = data.get("tag_name", "")
        latest_version = tag.lstrip("v").strip()

        if not latest_version:
            return None

        current = parse_version(get_current_version())
        latest = parse_version(latest_version)

        if latest <= current:
            return None

        # Find the exe asset
        assets = data.get("assets", [])
        download_url = None
        for asset in assets:
            name = asset.get("name", "")
            if name.lower().endswith(".exe"):
                download_url = asset.get("browser_download_url")
                break

        if not download_url:
            return None

        return {"version": latest_version, "url": download_url, "notes": data.get("body", "")}

    except Exception as e:
        print(f"  Update check failed: {e}")
        return None


def download_update(url, dest_path):
    """Download the update to dest_path."""
    try:
        print(f"  Downloading update...")
        req = urllib.request.Request(url, headers={"User-Agent": "IRIUN-Updater"})
        with urllib.request.urlopen(req, timeout=120) as resp:
            total = int(resp.headers.get("Content-Length", 0))
            downloaded = 0
            with open(dest_path, "wb") as f:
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
        return True
    except Exception as e:
        print(f"  Download failed: {e}")
        return False


def apply_update(new_exe_path, new_version=None):
    """Replace the current exe with the downloaded one.

    Uses a .bat script to handle the file replacement since the exe can't
    replace itself while running. Updates version.json and restarts the app.
    """
    if getattr(sys, 'frozen', False):
        current_exe = sys.executable
    else:
        print("  Cannot apply update in dev mode")
        return False

    base_dir = os.path.dirname(current_exe)
    backup_path = current_exe + ".old"
    updater_bat = os.path.join(base_dir, "_update.bat")
    version_path = os.path.join(base_dir, VERSION_FILE)

    # Write the new version.json so it's ready after update
    if new_version:
        try:
            with open(version_path, "w") as f:
                json.dump({"version": new_version, "name": "IRIUN - PC Optimizer"}, f, indent=2)
        except IOError:
            pass

    # Write the updater batch script
    bat_content = f"""@echo off
echo IRIUN Updater - Applying update...
echo.

:: Wait for the old exe to close
timeout /t 4 /nobreak >nul

:: Backup old exe
if exist "{current_exe}" (
    move /y "{current_exe}" "{backup_path}" >nul 2>&1
)

:: Move new exe into place
move /y "{new_exe_path}" "{current_exe}" >nul 2>&1

:: Clean up backup
if exist "{backup_path}" del /f "{backup_path}" >nul 2>&1

:: Clean up temp files
del /f "{new_exe_path}" >nul 2>&1

:: Restart the app
echo Update complete! Restarting...
start "" "{current_exe}"

:: Delete this script
del /f "%~f0" >nul 2>&1
"""

    try:
        with open(updater_bat, "w") as f:
            f.write(bat_content)
        return updater_bat
    except IOError as e:
        print(f"  Failed to create updater script: {e}")
        return False


def run_update_check(auto=False):
    """Main update flow. If auto=True, only notifies; if auto=False, prompts and applies."""
    current = get_current_version()
    if not auto:
        print(f"  Current version: {current}")
        print(f"  Checking for updates...")

    update = check_for_update()

    if not update:
        if not auto:
            print("  Already up to date!")
        return False

    print(f"  New version available: {update['version']}")
    if update.get("notes"):
        # Show first 3 lines of release notes
        for line in update["notes"].split("\n")[:3]:
            if line.strip():
                print(f"    {line.strip()}")

    if auto:
        # In auto mode, just notify — don't force update
        return True

    # Prompt user
    print()
    choice = input("  Download and apply update? (y/n): ").strip().lower()
    if choice != "y":
        return False

    # Download
    new_exe = os.path.join(DOWNLOAD_DIR, f"Iriun_update_{update['version']}.exe")
    if not download_update(update["url"], new_exe):
        return False

    # Verify download
    if os.path.getsize(new_exe) < 10000:
        print("  Downloaded file seems too small — update aborted")
        os.remove(new_exe)
        return False

    print(f"  Download complete! ({os.path.getsize(new_exe) // 1024}KB)")

    # Apply
    updater_bat = apply_update(new_exe, update["version"])
    if not updater_bat:
        return False

    print()
    print("  Update will be applied when Iriun restarts.")
    print("  Iriun will close and reopen automatically.")
    print()

    # Launch the updater script and exit
    subprocess.Popen(
        ["cmd", "/c", updater_bat],
        creationflags=subprocess.CREATE_NO_WINDOW,
        close_fds=True
    )
    time.sleep(1)
    sys.exit(0)


def create_version_file(version):
    """Create a version.json file."""
    data = {
        "version": version,
        "name": "IRIUN - PC Optimizer"
    }
    if getattr(sys, 'frozen', False):
        path = os.path.join(os.path.dirname(sys.executable), VERSION_FILE)
    else:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), VERSION_FILE)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    print(f"  Created {path} with version {version}")


def main():
    """CLI entry point."""
    print("=" * 60)
    print("  IRIUN - AUTO UPDATER")
    print("=" * 60)
    print()

    if len(sys.argv) > 1 and sys.argv[1] == "--check":
        # Silent check mode — for background use
        update = check_for_update()
        if update:
            print(f"UPDATE:{update['version']}")
            sys.exit(0)
        else:
            sys.exit(1)
    elif len(sys.argv) > 1 and sys.argv[1] == "--set-version":
        if len(sys.argv) > 2:
            create_version_file(sys.argv[2])
        else:
            print("  Usage: updater.py --set-version 1.0.0")
    else:
        run_update_check(auto=False)

    if len(sys.argv) <= 1:
        input("\nPress Enter to continue...")


if __name__ == "__main__":
    main()
