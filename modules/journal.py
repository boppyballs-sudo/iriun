"""Change Journal - makes every IRIUN change reversible.

Every system mutation goes through the helpers in this module. Before
anything is changed, the ORIGINAL value is captured once and stored in
.iriun_state/journal.json. Undo restores exactly what was there before.

Kinds of tracked changes:
    service   - start type / delayed autostart / running state
    registry  - value create/modify/delete (any hive, any type)
    file      - file backup & restore (config files we overwrite)
    task      - scheduled task enable/disable state
    power     - active power plan
    generic   - informational only (cannot auto-revert)

Storage layout (.iriun_state/journal.json):
{
    "version": 1,
    "seq": <int>,                       # monotonic counter for LIFO undo
    "changes": {
        "<kind>:<key>": {
            "kind": ..., "category": ..., "label": ...,
            "original": {...},          # captured once, never overwritten
            "current": {...},           # last applied value (informational)
            "seq": <int>,
            "applied_at": "...",
            "reverted_at": null | "..."
        }, ...
    }
}

First capture wins: while an entry is live (not reverted), re-applying to the
same target updates "current" but keeps the original snapshot.
"""

import base64
import json
import os
import sys
import time

import winreg

try:
    import psutil
except ImportError:  # pragma: no cover - psutil is a hard dep in practice
    psutil = None


# ============================================================================
# STORAGE
# ============================================================================

def _get_base_dir():
    """Directory holding state files (exe dir when frozen, project root in dev)."""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


STATE_DIR = os.path.join(_get_base_dir(), ".iriun_state")
JOURNAL_FILE = os.path.join(STATE_DIR, "journal.json")
BACKUP_DIR = os.path.join(STATE_DIR, "backups")

JOURNAL_VERSION = 1


def _ensure_dirs():
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
        os.makedirs(BACKUP_DIR, exist_ok=True)
    except OSError:
        pass


def _load():
    _ensure_dirs()
    if os.path.exists(JOURNAL_FILE):
        try:
            with open(JOURNAL_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and isinstance(data.get("changes"), dict):
                return data
        except (json.JSONDecodeError, IOError, OSError):
            pass
    return {"version": JOURNAL_VERSION, "seq": 0, "changes": {}}


def _save(journal):
    _ensure_dirs()
    tmp = JOURNAL_FILE + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(journal, f, indent=2)
        if os.path.exists(JOURNAL_FILE):
            os.remove(JOURNAL_FILE)
        os.rename(tmp, JOURNAL_FILE)
    except (IOError, OSError):
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass


# ============================================================================
# CONSTANTS
# ============================================================================

HIVES = {
    "HKLM": winreg.HKEY_LOCAL_MACHINE,
    "HKCU": winreg.HKEY_CURRENT_USER,
    "HKU": winreg.HKEY_USERS,
    "HKCR": winreg.HKEY_CLASSES_ROOT,
}

VALUE_TYPES = {
    "REG_SZ": winreg.REG_SZ,
    "REG_EXPAND_SZ": winreg.REG_EXPAND_SZ,
    "REG_MULTI_SZ": winreg.REG_MULTI_SZ,
    "REG_DWORD": winreg.REG_DWORD,
    "REG_QWORD": winreg.REG_QWORD,
    "REG_BINARY": winreg.REG_BINARY,
}
TYPE_NAMES = {v: k for k, v in VALUE_TYPES.items()}

START_TYPES = {
    "boot": 0,
    "system": 1,
    "auto": 2,
    "automatic": 2,
    "demand": 3,
    "manual": 3,
    "disabled": 4,
}

SERVICES_KEY = r"SYSTEM\CurrentControlSet\Services"

# Services that must never be disabled without force=True. Disabling any of
# these historically broke VPNs, networking, Windows Update, Defender, login...
PROTECTED_SERVICES = {
    # Core RPC/system
    "RpcSs", "RpcEptMapper", "DcomLaunch", "LSM", "SamSs", "CoreMessagingRegistrar",
    "Winmgmt", "Schedule", "EventLog", "UserManager", "ProfSvc", "StateRepository",
    "AppInfo", "CryptSvc", "msiserver",
    # Networking (the VPN killer list)
    "NetSetupSvc", "Netman", "NlaSvc", "netprofm", "nsi", "Dhcp", "Dnscache",
    "BFE", "mpssvc", "Wcmsvc", "RasMan", "RasAuto", "IKEEXT", "SstpSvc",
    "PolicyAgent", "Eaphost", "WlanSvc", "WwanSvc", "Ndisuio", "nsi",
    # Device/driver installation (VPN adapters!)
    "DeviceInstall", "DsmSvc",
    # Security / update
    "wuauserv", "BITS", "TrustedInstaller", "WinDefend", "WdNisSvc", "WdFilter",
    "SecurityHealthService",
    # Audio / display / shell
    "Audiosrv", "AudioEndpointBuilder", "Themes",
}


# ============================================================================
# RESULT TYPE
# ============================================================================

def result(ok=True, changed=False, message="", detail=None):
    return {"ok": ok, "changed": changed, "message": message, "detail": detail or {}}


# ============================================================================
# RECORDING CORE
# ============================================================================

def record_change(category, kind, key, label, original, current=None):
    """Record (or update) a change entry. Returns True if original was captured now.

    While an entry is live, the original snapshot is NEVER overwritten, so
    repeated applies don't destroy undo information.
    """
    journal = _load()
    changes = journal["changes"]
    full_key = f"{kind}:{key}"

    entry = changes.get(full_key)
    captured_now = False

    if entry is None or entry.get("reverted_at"):
        journal["seq"] = int(journal.get("seq", 0)) + 1
        entry = {
            "kind": kind,
            "category": category,
            "key": key,
            "label": label,
            "original": original,
            "current": current,
            "seq": journal["seq"],
            "applied_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "reverted_at": None,
        }
        captured_now = True
    else:
        entry["current"] = current
        entry["applied_at"] = time.strftime("%Y-%m-%d %H:%M:%S")

    changes[full_key] = entry
    _save(journal)
    return captured_now


def mark_reverted(kind, key):
    journal = _load()
    full_key = f"{kind}:{key}"
    entry = journal["changes"].get(full_key)
    if not entry:
        return False
    entry["reverted_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    _save(journal)
    return True


def forget_change(kind, key):
    """Remove an entry entirely (used when restore is impossible/stale)."""
    journal = _load()
    full_key = f"{kind}:{key}"
    if full_key in journal["changes"]:
        del journal["changes"][full_key]
        _save(journal)


def pending_changes(categories=None):
    """List live (not reverted) entries, optionally filtered by category."""
    journal = _load()
    out = []
    for entry in journal["changes"].values():
        if entry.get("reverted_at"):
            continue
        if categories and entry.get("category") not in categories:
            continue
        out.append(entry)
    out.sort(key=lambda e: e.get("seq", 0))
    return out


def journal_summary():
    entries = pending_changes()
    by_cat = {}
    for e in entries:
        cat = e.get("category", "?")
        by_cat[cat] = by_cat.get(cat, 0) + 1
    return {"total": len(entries), "by_category": by_cat}


# ============================================================================
# SERVICE HELPERS
# ============================================================================

def get_service_config(name):
    """Read a service's start type from the registry.

    Returns dict: {start:int, delayed:bool, exists:bool}"""
    path = SERVICES_KEY + "\\" + name
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
            try:
                start, _ = winreg.QueryValueEx(k, "Start")
            except FileNotFoundError:
                start = 3
            delayed = False
            try:
                d, _ = winreg.QueryValueEx(k, "DelayedAutostart")
                delayed = bool(d)
            except FileNotFoundError:
                pass
            return {"exists": True, "start": start, "delayed": delayed}
    except FileNotFoundError:
        return {"exists": False, "start": None, "delayed": False}
    except PermissionError:
        return {"exists": True, "start": None, "delayed": False}


def is_service_running(name):
    """Check running state via psutil (no console flash, no sc.exe)."""
    if psutil is None:
        return None
    name_l = name.lower()
    try:
        for svc in psutil.win_service_iter():
            info = svc.as_dict()
            if info.get("name", "").lower() == name_l:
                return info.get("status") == psutil.STATUS_RUNNING
    except Exception:
        pass
    return None


def set_service_start(category, name, start_type, delayed=None, force=False):
    """Set a service's start type (journaling the original). Accepts str or int.

    Uses the ChangeServiceConfig API so the change takes effect immediately
    (raw registry writes to Start don't update the SCM until reboot).
    """
    cfg = get_service_config(name)
    if not cfg["exists"]:
        return result(ok=False, message=f"service '{name}' does not exist")

    new_start = START_TYPES.get(str(start_type).lower(), start_type)
    if not isinstance(new_start, int) or new_start not in (0, 1, 2, 3, 4):
        return result(ok=False, message=f"invalid start type '{start_type}'")

    if new_start == 4 and name in PROTECTED_SERVICES and not force:
        return result(
            ok=False,
            message=f"'{name}' is protected (would break the system); use force=True to override",
        )

    old_start = cfg["start"]
    old_delayed = cfg["delayed"]
    scm_start = get_scm_start_type(name)
    already_matches = (
        old_start == new_start
        and (delayed is None or delayed == old_delayed)
        and (scm_start is None or scm_start == new_start)
    )
    if already_matches:
        record_change(category, "service", name, f"Service {name}", cfg, cfg)
        return result(changed=False, message=f"{name} already {'disabled' if new_start == 4 else 'configured'} as requested")

    original = dict(cfg)

    adv = _scm()
    applied = False
    err = 0
    if adv is not None:
        try:
            import ctypes
            from ctypes import wintypes
            adv.ChangeServiceConfigW.restype = wintypes.BOOL
            adv.ChangeServiceConfigW.argtypes = (
                wintypes.SC_HANDLE, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
                wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.POINTER(wintypes.DWORD),
                wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.LPCWSTR,
            )
            adv.QueryServiceConfigW.restype = wintypes.BOOL
            adv.QueryServiceConfigW.argtypes = (
                wintypes.SC_HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD),
            )
            adv.ChangeServiceConfig2W.restype = wintypes.BOOL
            adv.ChangeServiceConfig2W.argtypes = (wintypes.SC_HANDLE, wintypes.DWORD, ctypes.c_void_p)
        except Exception:
            adv = None

    if adv is not None:
        try:
            import ctypes
            scm = adv.OpenSCManagerW(None, None, 0x0001 | 0x0002)  # CONNECT | CHANGE_CONFIG
            if not scm:
                err = ctypes.get_last_error()
            else:
                try:
                    handle = adv.OpenServiceW(scm, name, 0x0002 | 0x0001)  # SERVICE_CHANGE_CONFIG | SERVICE_QUERY_CONFIG
                    if not handle:
                        err = ctypes.get_last_error()
                    else:
                        try:
                            SERVICE_NO_CHANGE = 0xFFFFFFFF
                            SERVICE_CONFIG_DELAYED_AUTO_START_INFO = 3

                            class _DelayedList(ctypes.Structure):
                                _fields_ = [("fDelayedAutostart", ctypes.c_int)]

                            ok = adv.ChangeServiceConfigW(
                                handle, SERVICE_NO_CHANGE, new_start, SERVICE_NO_CHANGE,
                                None, None, None, None, None, None, None,
                            )
                            if ok:
                                applied = True
                                if new_start == 2 and delayed is not None and delayed != old_delayed:
                                    lst = _DelayedList(1 if delayed else 0)
                                    adv.ChangeServiceConfig2W(handle, SERVICE_CONFIG_DELAYED_AUTO_START_INFO, ctypes.byref(lst))
                                elif new_start != 2:
                                    lst = _DelayedList(0)
                                    adv.ChangeServiceConfig2W(handle, SERVICE_CONFIG_DELAYED_AUTO_START_INFO, ctypes.byref(lst))
                            else:
                                err = ctypes.get_last_error()
                        finally:
                            adv.CloseServiceHandle(handle)
                finally:
                    adv.CloseServiceHandle(scm)
        except Exception as e:
            return result(ok=False, message=f"failed to configure '{name}': {e}")

    if not applied:
        if err == 5:
            return result(ok=False, message=f"'{name}': access denied (admin required)")
        # Fall back to registry write (takes effect at next boot) so nothing is lost
        try:
            path = SERVICES_KEY + "\\" + name
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path, 0, winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY) as k:
                winreg.SetValueEx(k, "Start", 0, winreg.REG_DWORD, new_start)
                if delayed is not None:
                    if new_start == 2:
                        winreg.SetValueEx(k, "DelayedAutostart", 0, winreg.REG_DWORD, 1 if delayed else 0)
                    else:
                        try:
                            winreg.DeleteValue(k, "DelayedAutostart")
                        except FileNotFoundError:
                            pass
        except (PermissionError, OSError) as e:
            return result(ok=False, message=f"failed to configure '{name}': API error {err}, registry fallback failed: {e}")
        note = "" if err == 0 else f" (API error {err}; applied via registry, effective after restart)"
        new_cfg = get_service_config(name)
        record_change(category, "service", name, f"Service {name}", original, new_cfg)
        verb = {2: "automatic", 3: "manual", 4: "disabled"}.get(new_start, str(new_start))
        return result(changed=True, message=f"{name}: start type -> {verb}{note}")

    new_cfg = get_service_config(name)
    record_change(category, "service", name, f"Service {name}", original, new_cfg)
    verb = {2: "automatic", 3: "manual", 4: "disabled"}.get(new_start, str(new_start))
    return result(changed=True, message=f"{name}: start type -> {verb}")


def _scm():
    """Return advapi32 with 64-bit-safe SCM function signatures, or None on failure."""
    try:
        import ctypes
        from ctypes import wintypes
        adv = ctypes.WinDLL("advapi32", use_last_error=True)
        adv.OpenSCManagerW.restype = wintypes.SC_HANDLE
        adv.OpenSCManagerW.argtypes = (wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD)
        adv.OpenServiceW.restype = wintypes.SC_HANDLE
        adv.OpenServiceW.argtypes = (wintypes.SC_HANDLE, wintypes.LPCWSTR, wintypes.DWORD)
        adv.StartServiceW.restype = wintypes.BOOL
        adv.StartServiceW.argtypes = (wintypes.SC_HANDLE, wintypes.DWORD, ctypes.c_void_p)
        adv.CloseServiceHandle.restype = wintypes.BOOL
        adv.CloseServiceHandle.argtypes = (wintypes.SC_HANDLE,)
        return adv
    except Exception:
        return None


def get_scm_start_type(name):
    """Query the service's LIVE start type from the SCM (what's actually in effect).

    Returns int (0-4) or None if the SCM can't be queried. May differ from
    registry Start values until ChangeServiceConfig is used.
    """
    adv = _scm()
    if adv is None:
        return None
    try:
        import ctypes
        from ctypes import wintypes

        class _QSC(ctypes.Structure):
            _fields_ = [
                ("dwServiceType", wintypes.DWORD),
                ("dwStartType", wintypes.DWORD),
                ("dwErrorControl", wintypes.DWORD),
                ("lpBinaryPathName", wintypes.LPWSTR),
                ("lpLoadOrderGroup", wintypes.LPWSTR),
                ("dwTagId", wintypes.DWORD),
                ("lpDependencies", wintypes.LPWSTR),
                ("lpServiceStartName", wintypes.LPWSTR),
                ("lpDisplayName", wintypes.LPWSTR),
            ]

        adv.QueryServiceConfigW.restype = wintypes.BOOL
        adv.QueryServiceConfigW.argtypes = (
            wintypes.SC_HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD),
        )
        scm = adv.OpenSCManagerW(None, None, 0x0001)
        if not scm:
            return None
        try:
            handle = adv.OpenServiceW(scm, name, 0x0001)  # SERVICE_QUERY_CONFIG
            if not handle:
                return None
            try:
                needed = wintypes.DWORD(0)
                buf = ctypes.create_string_buffer(4096)
                if adv.QueryServiceConfigW(handle, buf, 4096, ctypes.byref(needed)):
                    qsc = ctypes.cast(buf, ctypes.POINTER(_QSC)).contents
                    return qsc.dwStartType
                return None
            finally:
                adv.CloseServiceHandle(handle)
        finally:
            adv.CloseServiceHandle(scm)
    except Exception:
        return None


def start_service_now(category, name):
    """Start a service via the SCM API (records that it wasn't running)."""
    running = is_service_running(name)
    if running:
        return result(changed=False, message=f"{name} already running")
    if running is False:
        record_change(
            category, "service_running", name, f"Service {name} running state",
            {"running": False}, {"running": True},
        )
    adv = _scm()
    if adv is None:
        return result(ok=False, message="cannot load service manager API")
    try:
        import ctypes
        from ctypes import wintypes
        scm = adv.OpenSCManagerW(None, None, 0x0001)  # SC_MANAGER_CONNECT
        if not scm:
            return result(ok=False, message=f"cannot open service manager, error {ctypes.get_last_error()}")
        try:
            handle = adv.OpenServiceW(scm, name, 0x0010 | 0x0020)  # SERVICE_START | SERVICE_QUERY_STATUS
            if not handle:
                return result(ok=False, message=f"cannot open service '{name}', error {ctypes.get_last_error()}")
            try:
                started = adv.StartServiceW(handle, 0, None)
                if not started:
                    err = ctypes.get_last_error()
                    if err == 1056:  # ERROR_SERVICE_ALREADY_RUNNING
                        return result(changed=False, message=f"{name} already running")
                    return result(ok=False, message=f"StartService('{name}') failed, error {err}")
            finally:
                adv.CloseServiceHandle(handle)
        finally:
            adv.CloseServiceHandle(scm)
    except Exception as e:
        return result(ok=False, message=f"failed to start '{name}': {e}")
    return result(changed=True, message=f"started {name}")


def stop_service(category, name, force=False):
    """Stop a running service (journaling its previous running state)."""
    if name in PROTECTED_SERVICES and not force:
        return result(ok=False, message=f"'{name}' is protected; use force=True to override")
    if not is_service_running(name):
        return result(changed=False, message=f"{name} not running")
    record_change(
        category, "service_running", name, f"Service {name} running state",
        {"running": True}, {"running": False},
    )
    import subprocess
    try:
        proc = subprocess.run(
            ["sc", "stop", name],
            capture_output=True, text=True, timeout=15, creationflags=0x08000000,
        )
        if proc.returncode != 0 and "1056" not in proc.stdout:
            return result(ok=False, message=f"stop '{name}' failed: {(proc.stdout or proc.stderr).strip()}")
    except (subprocess.TimeoutExpired, OSError) as e:
        return result(ok=False, message=f"sc stop failed for '{name}': {e}")
    return result(changed=True, message=f"stopped {name}")


# ============================================================================
# REGISTRY HELPERS
# ============================================================================

def _encode_reg(data):
    if isinstance(data, bytes):
        return {"__b64__": base64.b64encode(data).decode("ascii")}
    return data


def _decode_reg(data):
    if isinstance(data, dict) and "__b64__" in data:
        return base64.b64decode(data["__b64__"])
    return data


def get_registry_value(hive, path, name, wow64=True):
    """Read one value. Returns original-style dict {exists, key_existed, type?, data?}."""
    hkey = HIVES[hive]
    access = winreg.KEY_READ | (winreg.KEY_WOW64_64KEY if wow64 else 0)
    try:
        with winreg.OpenKey(hkey, path, 0, access) as k:
            raw, vtype = winreg.QueryValueEx(k, name)
            return {
                "exists": True,
                "key_existed": True,
                "type": TYPE_NAMES.get(vtype, vtype),
                "data": _encode_reg(raw),
            }
    except FileNotFoundError:
        key_existed = True
        try:
            winreg.OpenKey(hkey, path, 0, access).Close()
        except FileNotFoundError:
            key_existed = False
        except OSError:
            key_existed = True
        return {"exists": False, "key_existed": key_existed}
    except PermissionError:
        raise


def set_registry_value(category, hive, path, name, value, vtype="REG_DWORD", wow64=True):
    """Create/update a registry value, capturing the original first."""
    try:
        original = get_registry_value(hive, path, name, wow64=wow64)
    except PermissionError as e:
        return result(ok=False, message=f"registry read failed [{path}\\{name}]: {e}")
    reg_type = VALUE_TYPES[vtype]
    data = _decode_reg(value) if isinstance(value, dict) else value
    try:
        access = winreg.KEY_SET_VALUE | (winreg.KEY_WOW64_64KEY if wow64 else 0)
        with winreg.CreateKeyEx(HIVES[hive], path, 0, access) as k:
            winreg.SetValueEx(k, name, 0, reg_type, data)
    except (PermissionError, OSError) as e:
        return result(ok=False, message=f"registry write failed [{hive}\\{path}\\{name}]: {e}")

    key_id = f"{hive}\\{path}\\{name}"
    record_change(category, "registry", key_id, key_id, original, {"value": value, "type": vtype})
    return result(changed=True, message=f"set {key_id}")


def delete_registry_value(category, hive, path, name, wow64=True):
    """Delete a registry value, capturing the original first."""
    try:
        original = get_registry_value(hive, path, name, wow64=wow64)
    except PermissionError as e:
        return result(ok=False, message=f"registry read failed [{path}\\{name}]: {e}")
    if not original["exists"]:
        return result(changed=False, message=f"value already absent: {path}\\{name}")
    try:
        access = winreg.KEY_SET_VALUE | (winreg.KEY_WOW64_64KEY if wow64 else 0)
        with winreg.OpenKey(HIVES[hive], path, 0, access) as k:
            winreg.DeleteValue(k, name)
    except FileNotFoundError:
        return result(changed=False, message=f"value already absent: {path}\\{name}")
    except (PermissionError, OSError) as e:
        return result(ok=False, message=f"delete failed [{path}\\{name}]: {e}")

    key_id = f"{hive}\\{path}\\{name}"
    record_change(category, "registry", key_id, key_id, original, None)
    return result(changed=True, message=f"deleted {key_id}")


def delete_registry_tree_if_created(category, hive, path, wow64=True):
    """Delete an entire key ONLY if the journal shows we created it (key didn't exist before)."""
    key_id = f"{hive}\\{path}"
    prefix = f"registry:{hive}\\{path}\\"
    journal = _load()
    creator_entries = [
        e for full_key, e in journal["changes"].items()
        if full_key.startswith(prefix)
        and e.get("original", {}).get("key_existed") is False
        and not e.get("reverted_at")
    ]
    if not creator_entries:
        return result(changed=False, message="no journal evidence this key was created by IRIUN")
    try:
        winreg.DeleteKeyEx(HIVES[hive], path, winreg.KEY_WOW64_64KEY if wow64 else 0, 0)
    except (PermissionError, OSError) as e:
        return result(ok=False, message=f"delete tree failed [{path}]: {e}")
    return result(changed=True, message=f"deleted created key {key_id}")


# ============================================================================
# FILE HELPERS
# ============================================================================

def replace_file(category, key, path, content=None, src_path=None):
    """Back up a file then overwrite it with `content` text or copy from src_path."""
    existed = os.path.exists(path)
    original = {"existed": existed}

    if existed:
        safe = "".join(c if c.isalnum() or c in "._-" else "_" for c in key)
        backup_path = os.path.join(BACKUP_DIR, f"{safe}.bak")
        try:
            with open(path, "rb") as src, open(backup_path, "wb") as dst:
                dst.write(src.read())
            original["backup"] = os.path.basename(backup_path)
        except (IOError, OSError) as e:
            return result(ok=False, message=f"backup failed for {path}: {e}")

    try:
        if content is not None:
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
        elif src_path is not None:
            with open(src_path, "rb") as src, open(path, "wb") as dst:
                dst.write(src.read())
        else:
            return result(ok=False, message="nothing to write")
    except (IOError, OSError) as e:
        return result(ok=False, message=f"write failed for {path}: {e}")

    record_change(category, "file", key, path, original, {"written": True})
    return result(changed=True, message=f"updated {path} (backup kept)")


# ============================================================================
# SCHEDULED TASK HELPERS
# ============================================================================

def _query_task_enabled(task_name):
    """Return True/False enabled state, or None if the task doesn't exist."""
    import subprocess
    creation = 0x08000000  # CREATE_NO_WINDOW
    try:
        proc = subprocess.run(
            ["schtasks", "/query", "/tn", task_name, "/xml"],
            capture_output=True, text=True, timeout=15, creationflags=creation,
        )
        if proc.returncode != 0:
            return None
        for line in proc.stdout.splitlines():
            stripped = line.strip()
            if stripped.startswith("<Enabled>"):
                return stripped.replace("<Enabled>", "").replace("</Enabled>", "").strip().lower() == "true"
        return True  # element absent means default-enabled per Task Scheduler schema
    except (subprocess.TimeoutExpired, OSError):
        return None


def disable_scheduled_task(category, task_name):
    """Disable a scheduled task, recording whether it was enabled."""
    was_enabled = _query_task_enabled(task_name)
    if was_enabled is None:
        return result(ok=False, message=f"task '{task_name}' not found")
    if not was_enabled:
        return result(changed=False, message=f"task '{task_name}' already disabled")
    import subprocess
    try:
        proc = subprocess.run(
            ["schtasks", "/change", "/tn", task_name, "/disable"],
            capture_output=True, text=True, timeout=15, creationflags=0x08000000,
        )
        if proc.returncode != 0:
            return result(ok=False, message=f"disable failed for '{task_name}': {(proc.stderr or '').strip()}")
    except (subprocess.TimeoutExpired, OSError) as e:
        return result(ok=False, message=f"schtasks failed: {e}")
    record_change(
        category, "task", task_name, f"Scheduled task {task_name}",
        {"enabled": True}, {"enabled": False},
    )
    return result(changed=True, message=f"disabled task {task_name}")


# ============================================================================
# POWER PLAN HELPERS
# ============================================================================

def note_active_power_plan(category):
    """Record which power plan is active right now (call before switching plans).

    Only records once until reverted, so repeated game sessions don't stack up."""
    import subprocess
    try:
        proc = subprocess.run(
            ["powercfg", "/getactivescheme"],
            capture_output=True, text=True, timeout=10, creationflags=0x08000000,
        )
        out = proc.stdout.strip()
        guid = ""
        if "(" in out and ")" in out:
            guid = out[out.index("(") + 1: out.rindex(")")].strip().lower()
        if not guid:
            return result(ok=False, message="could not parse active power scheme")
        record_change(
            category, "power", "active_scheme", "Active power plan",
            {"guid": guid, "raw": out}, {"guid": guid},
        )
        return result(changed=False, message=f"noted power plan {guid}")
    except (subprocess.TimeoutExpired, OSError) as e:
        return result(ok=False, message=f"powercfg failed: {e}")


# ============================================================================
# JOURNALED COMMAND RUNNER
# ============================================================================

def _tokenize(cmd):
    """Windows-style tokenizer: splits on whitespace, honors double quotes."""
    tokens, cur, in_q = [], "", False
    for ch in cmd:
        if ch == '"':
            in_q = not in_q
        elif ch in " \t" and not in_q:
            if cur:
                tokens.append(cur)
                cur = ""
        else:
            cur += ch
    if cur:
        tokens.append(cur)
    return tokens


def _convert_reg_data(data, vtype):
    """Convert a reg.exe string payload into a native value."""
    vtype_u = (vtype or "REG_SZ").upper()
    if vtype_u == "REG_DWORD":
        return int(data, 0) & 0xFFFFFFFF
    if vtype_u == "REG_QWORD":
        return int(data, 0)
    if vtype_u == "REG_BINARY":
        hex_str = "".join(data.split())
        return bytes.fromhex(hex_str)
    if vtype_u == "REG_MULTI_SZ":
        return data.split("\\0")
    return data


def run_command(category, cmd, timeout=15):
    """Execute a shell command; intercepts known mutation forms and journals them.

    Recognized and journaled:
        reg add   "HIVE\\Path" [/v Name | /ve] [/t TYPE] [/d DATA] [/f]
        reg delete "HIVE\\Path" [/v Name | /ve] [/f]
        sc config <service> start=<boot|system|auto|demand|disabled|delayed-auto>
        schtasks /Change /TN <task> /Disable
    Everything else runs unchanged via subprocess.
    Returns True on success.
    """
    import subprocess

    tokens = _tokenize(cmd.strip())
    if not tokens:
        return False
    head = tokens[0].lower()
    try:
        if head == "reg" and len(tokens) >= 3:
            sub = tokens[1].lower()
            key = tokens[2].rstrip("\\")
            hive_str, sep, path = key.partition("\\")
            if hive_str.upper() in HIVES and path:
                name = None
                vtype = None
                data = None
                i = 3
                valid = True
                while i < len(tokens):
                    t = tokens[i].lower()
                    if t == "/v" and i + 1 < len(tokens):
                        name = tokens[i + 1]; i += 2
                    elif t == "/ve":
                        name = ""; i += 1
                    elif t == "/t" and i + 1 < len(tokens):
                        vtype = tokens[i + 1].upper(); i += 2
                    elif t == "/d" and i + 1 < len(tokens):
                        data = tokens[i + 1]; i += 2
                    elif t in ("/f", "/force"):
                        i += 1
                    else:
                        valid = False
                        break
                if valid:
                    if sub == "add":
                        value = _convert_reg_data(data if data is not None else "", vtype or "REG_SZ")
                        res = set_registry_value(category, hive_str.upper(), path, name,
                                                 value, vtype or "REG_SZ")
                        return res["ok"]
                    if sub == "delete" and name is not None:
                        res = delete_registry_value(category, hive_str.upper(), path, name)
                        return res["ok"]
        elif head == "sc" and len(tokens) >= 4 and tokens[1].lower() == "config":
            service = tokens[2]
            start_val = None
            delayed = None
            for tok in tokens[3:]:
                low = tok.lower()
                if low.startswith("start="):
                    raw = low.split("=", 1)[1] or "demand"
                    if raw == "delayed-auto":
                        start_val, delayed = "auto", True
                    else:
                        start_val = raw
            if start_val is not None:
                res = set_service_start(category, service, start_val, delayed=delayed)
                return res["ok"]
        elif head == "schtasks" and len(tokens) >= 5:
            parts = [t.lower() for t in tokens]
            if "change" in parts and "/tn" in parts and "/disable" in parts:
                task = tokens[parts.index("/tn") + 1]
                res = disable_scheduled_task(category, task)
                return res["ok"]
    except (ValueError, IndexError, OSError):
        pass  # fall through to plain execution

    try:
        proc = subprocess.run(cmd, shell=True, capture_output=True, timeout=timeout,
                              creationflags=0x08000000)
        return proc.returncode == 0
    except (subprocess.TimeoutExpired, OSError):
        return False


# ============================================================================
# REVERT ENGINE
# ============================================================================

def _restore_service(entry, dry_run):
    orig = entry["original"]
    name = entry["key"]
    if not orig.get("exists"):
        return f"skip {name}: did not exist originally"
    if dry_run:
        return f"would set {name} Start={orig['start']}"
    cfg = get_service_config(name)
    if cfg["exists"] and (cfg["start"] != orig["start"] or cfg["delayed"] != orig["delayed"]):
        try:
            path = SERVICES_KEY + "\\" + name
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path, 0, winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY) as k:
                winreg.SetValueEx(k, "Start", 0, winreg.REG_DWORD, orig["start"])
                if orig["delayed"]:
                    winreg.SetValueEx(k, "DelayedAutostart", 0, winreg.REG_DWORD, 1)
                else:
                    try:
                        winreg.DeleteValue(k, "DelayedAutostart")
                    except FileNotFoundError:
                        pass
        except (PermissionError, OSError):
            return None  # signal failure
    if orig.get("running") and not is_service_running(name):
        start_service_now("_revert", name)
    return f"restored {name} (start={orig['start']}{' delayed' if orig.get('delayed') else ''})"


def _restore_registry(entry, dry_run):
    key_id = entry["key"]
    hive_str, _, rest = key_id.partition("\\")
    path, _, name = rest.rpartition("\\")
    if hive_str not in HIVES or not path:
        return f"skip malformed key id: {key_id}"
    orig = entry["original"]
    if dry_run:
        return f"would restore {key_id}"
    try:
        if orig.get("exists"):
            vtype = VALUE_TYPES.get(orig.get("type"), winreg.REG_SZ)
            access = winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY
            with winreg.CreateKeyEx(HIVES[hive_str], path, 0, access) as k:
                winreg.SetValueEx(k, name, 0, vtype, _decode_reg(orig["data"]))
            return f"restored value {key_id}"
        # Value didn't exist originally -> remove it again
        try:
            access = winreg.KEY_SET_VALUE | winreg.KEY_WOW64_64KEY
            with winreg.OpenKey(HIVES[hive_str], path, 0, access) as k:
                winreg.DeleteValue(k, name)
            removed = f"removed added value {key_id}"
        except FileNotFoundError:
            removed = f"confirmed absent {key_id}"
        if orig.get("key_existed") is False:
            # whole key was created by us; prune if empty bottom-up
            cur = path
            for _ in range(8):
                try:
                    with winreg.OpenKey(HIVES[hive_str], cur, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
                        if winreg.QueryInfoKey(k)[0] > 0 or winreg.QueryInfoKey(k)[1] > 0:
                            break
                    winreg.DeleteKeyEx(HIVES[hive_str], cur, winreg.KEY_WOW64_64KEY, 0)
                except (FileNotFoundError, PermissionError, OSError):
                    break
                parent, sep, _ = cur.rpartition("\\")
                if not sep:
                    break
                cur = parent
            removed += " (pruned empty keys)"
        return removed
    except (PermissionError, OSError):
        return None


def _restore_file(entry, dry_run):
    orig = entry["original"]
    path = entry["label"]
    if dry_run:
        return f"would restore file {path}"
    try:
        if orig.get("existed") and orig.get("backup"):
            backup = os.path.join(BACKUP_DIR, orig["backup"])
            if os.path.exists(backup):
                with open(backup, "rb") as src, open(path, "wb") as dst:
                    dst.write(src.read())
                return f"restored file {path}"
            return f"MISSING BACKUP for {path} (left untouched)"
        if not orig.get("existed") and os.path.exists(path):
            os.remove(path)
            return f"removed created file {path}"
        return f"nothing to do for {path}"
    except (IOError, OSError):
        return None


def _restore_task(entry, dry_run):
    orig = entry["original"]
    task = entry["key"]
    if dry_run:
        return f"would {'enable' if orig.get('enabled') else 'disable'} task {task}"
    flag = "/enable" if orig.get("enabled") else "/disable"
    import subprocess
    try:
        proc = subprocess.run(
            ["schtasks", "/change", "/tn", task, flag],
            capture_output=True, text=True, timeout=15, creationflags=0x08000000,
        )
        if proc.returncode != 0:
            return None
        return f"restored task {task} ({'enabled' if orig.get('enabled') else 'disabled'})"
    except (subprocess.TimeoutExpired, OSError):
        return None


def _restore_power(entry, dry_run):
    guid = entry["original"].get("guid")
    if not guid:
        return "skip power plan: no GUID recorded"
    if dry_run:
        return f"would activate power plan {guid}"
    import subprocess
    try:
        subprocess.run(["powercfg", "/setactive", guid],
                       capture_output=True, timeout=10, creationflags=0x08000000)
        return "restored active power plan"
    except (subprocess.TimeoutExpired, OSError):
        return None


_RESTORE_DISPATCH = {
    "service": _restore_service,
    "service_running": lambda e, d: (
        (f"would leave {e['key']} running" if d else (start_service_now("_revert", e["key"]).get("message")))
        if e["original"].get("running") is False else f"skip {e['key']}"
    ),
    "registry": _restore_registry,
    "file": _restore_file,
    "task": _restore_task,
    "power": _restore_power,
    "generic": lambda e, d: f"MANUAL: {e.get('label', e['key'])}",
}


def revert_entry(key_with_kind, dry_run=False):
    """Undo a single change. Returns {'ok': bool, 'message': str}."""
    journal = _load()
    entry = journal["changes"].get(key_with_kind)
    if not entry:
        return result(ok=False, message=f"unknown change: {key_with_kind}")
    if entry.get("reverted_at"):
        return result(ok=False, message=f"already reverted: {key_with_kind}")
    kind = entry["kind"]
    fn = _RESTORE_DISPATCH.get(kind)
    if fn is None:
        return result(ok=False, message=f"unsupported kind: {kind}")
    outcome = fn(entry, dry_run)
    if outcome is None:
        return result(ok=False, message=f"revert FAILED: {key_with_kind}")
    if not dry_run:
        mark_reverted(kind, entry["key"])
    return result(ok=True, changed=True, message=outcome)


def revert_all(dry_run=False, categories=None):
    """Undo all live changes (newest first). Returns a report dict."""
    entries = pending_changes(categories)
    entries.reverse()  # LIFO: newest changes undone first
    restored, failed, skipped = [], [], []
    for entry in entries:
        full_key = f"{entry['kind']}:{entry['key']}"
        res = revert_entry(full_key, dry_run=dry_run)
        line = f"[{entry['category']}] {res['message']}"
        (restored if res["ok"] else failed).append(line)
        if res["ok"] and res["message"].startswith(("skip", "nothing", "confirmed")):
            skipped.append(line)
    return {
        "count": len(entries),
        "restored": restored,
        "failed": failed,
        "skipped": skipped,
        "dry_run": dry_run,
    }


if __name__ == "__main__":
    summary = journal_summary()
    print(f"Journal: {summary['total']} live change(s)")
    for cat, n in sorted(summary["by_category"].items()):
        print(f"  {cat}: {n}")
    if "--pending" in sys.argv:
        for e in pending_changes():
            print(f"  [{e['seq']}] {e['kind']}:{e['key']} <- {e['original']}")
    if "--dry-run-revert" in sys.argv:
        report = revert_all(dry_run=True)
        for line in report["restored"]:
            print(f"  DRY {line}")
        for line in report["failed"]:
            print(f"  FAIL {line}")
