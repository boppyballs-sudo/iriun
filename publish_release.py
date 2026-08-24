"""Publish a new IRIUN release to GitHub.

Usage:
  python publish_release.py 1.0.0

This will:
1. Build the exe (if build.ps1 exists)
2. Create a GitHub Release with the tag
3. Upload Iriun.exe as the release asset

Requires: GitHub Personal Access Token set as GITHUB_TOKEN env var
  Get one at: https://github.com/settings/tokens
  Scope needed: repo (full control of private repos)
"""

import os
import sys
import json
import subprocess
import urllib.request

GITHUB_OWNER = "boppyballs-sudo"
GITHUB_REPO = "iriun"
API_BASE = f"https://api.github.com/repos/{GITHUB_OWNER}/{GITHUB_REPO}"


def get_token():
    token = os.environ.get("GITHUB_TOKEN", "")
    if not token:
        print("ERROR: GITHUB_TOKEN not set!")
        print()
        print("To create a token:")
        print("1. Go to https://github.com/settings/tokens")
        print("2. Click 'Generate new token (classic)'")
        print("3. Check the 'repo' scope")
        print("4. Copy the token")
        print()
        print("Then set it:")
        print('  $env:GITHUB_TOKEN = "ghp_your_token_here"')
        print()
        sys.exit(1)
    return token


def api_request(method, path, token, data=None, headers=None):
    """Make a GitHub API request."""
    url = API_BASE + path
    hdrs = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "IRIUN-Publisher",
    }
    if headers:
        hdrs.update(headers)

    body = json.dumps(data).encode() if data else None
    req = urllib.request.Request(url, data=body, headers=hdrs, method=method)

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        error_body = e.read().decode() if e.fp else ""
        print(f"API Error {e.code}: {error_body}")
        return None


def upload_asset(upload_url, file_path, token):
    """Upload a file as a release asset."""
    filename = os.path.basename(file_path)
    file_size = os.path.getsize(file_path)

    # The upload_url has a {?name,label} template — replace it
    url = upload_url.split("{")[0] + f"?name={filename}"

    with open(file_path, "rb") as f:
        file_data = f.read()

    req = urllib.request.Request(url, data=file_data, method="POST", headers={
        "Authorization": f"token {token}",
        "Content-Type": "application/octet-stream",
        "Content-Length": str(file_size),
        "User-Agent": "IRIUN-Publisher",
    })

    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            result = json.loads(resp.read().decode())
            print(f"  Uploaded: {result.get('name')} ({result.get('size', 0) // 1024}KB)")
            return True
    except urllib.error.HTTPError as e:
        print(f"  Upload failed: {e.code} {e.read().decode()}")
        return False


def update_version_file(version):
    """Update version.json with the new version."""
    version_data = {
        "version": version,
        "name": "IRIUN - PC Optimizer"
    }
    if getattr(sys, 'frozen', False):
        base = os.path.dirname(sys.executable)
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(base, "version.json")
    with open(path, "w") as f:
        json.dump(version_data, f, indent=2)
    print(f"  Updated {path}")


def main():
    if len(sys.argv) < 2:
        print("Usage: python publish_release.py <version>")
        print("Example: python publish_release.py 1.0.0")
        sys.exit(1)

    version = sys.argv[1].lstrip("v").strip()
    tag = f"v{version}"

    print(f"=" * 50)
    print(f"  IRIUN Release Publisher")
    print(f"=" * 50)
    print()
    print(f"  Version: {tag}")
    print(f"  Repo: {GITHUB_OWNER}/{GITHUB_REPO}")
    print()

    token = get_token()

    # Step 1: Update version.json
    print("[1/4] Updating version.json...")
    update_version_file(version)

    # Step 2: Build exe (optional)
    print()
    print("[2/4] Building exe...")
    base = os.path.dirname(os.path.abspath(__file__))
    build_script = os.path.join(base, "build.ps1")
    exe_path = os.path.join(base, "dist", "Iriun.exe")

    if os.path.exists(build_script):
        print("  Running build.ps1...")
        result = subprocess.run(
            ["powershell", "-ExecutionPolicy", "Bypass", "-File", build_script],
            cwd=base, timeout=300
        )
        if result.returncode != 0:
            print("  Build failed! Continuing with existing exe...")
    else:
        print("  No build.ps1 found, using existing exe")

    if not os.path.exists(exe_path):
        print(f"  ERROR: {exe_path} not found!")
        print("  Build the exe first or place it in dist/")
        sys.exit(1)

    exe_size = os.path.getsize(exe_path) // 1024
    print(f"  Found: {exe_path} ({exe_size}KB)")

    # Step 3: Create release
    print()
    print("[3/4] Creating GitHub Release...")
    release_data = {
        "tag_name": tag,
        "name": f"IRIUN {tag}",
        "body": f"## IRIUN {tag}\n\nRelease {tag} of IRIUN - PC Optimizer.\n\nSee README for details.",
        "draft": False,
        "prerelease": False,
    }

    # Check if release already exists
    existing = api_request("GET", f"/releases/tags/{tag}", token)
    if existing and "id" in existing:
        print(f"  Release {tag} already exists, uploading asset to it...")
        release = existing
    else:
        release = api_request("POST", "/releases", token, release_data)
        if not release:
            print("  Failed to create release!")
            sys.exit(1)
        print(f"  Created release: {release.get('html_url')}")

    # Step 4: Upload exe
    print()
    print("[4/4] Uploading Iriun.exe...")
    upload_url = release.get("upload_url", "")
    if not upload_url:
        print("  No upload URL found!")
        sys.exit(1)

    if upload_asset(upload_url, exe_path, token):
        print()
        print("=" * 50)
        print(f"  Release {tag} published successfully!")
        print(f"  URL: {release.get('html_url')}")
        print("=" * 50)
        print()
        print("Users can now click 'Check for Updates' in IRIUN")
        print("to download this version automatically.")
    else:
        print()
        print("  Upload failed! Try uploading manually at:")
        print(f"  {release.get('html_url')}")


if __name__ == "__main__":
    main()
