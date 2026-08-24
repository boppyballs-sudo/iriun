"""GPU Optimizer - Universal GPU optimization for NVIDIA, AMD, and Intel.

Detects the user's GPU and applies optimized profiles for gaming performance.
All changes are journaled and reversible via Undo All Changes.

Profiles:
    Safe & Reversible  - Proven safe tweaks, minimal risk
    Maximum Performance - Aggressive tweaks for highest FPS, slightly higher risk
"""

import os
import subprocess
import time

from modules import journal
from modules.ui import (
    Colors,
    print_banner,
    print_error,
    print_header,
    print_info,
    print_separator,
    print_status,
    print_success,
    print_warning,
    print_menu_item,
    animate_dots,
    loading_bar,
    spinner,
    ProgressBar,
)

_CREATE_NO_WINDOW = 0x08000000
CATEGORY = "gpu"

_DISPLAY_CLASS = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
_HAGS_KEY = r"SYSTEM\CurrentControlSet\Control\GraphicsDrivers"
_GAMEDVR_POLICIES_KEY = r"SOFTWARE\Policies\Microsoft\Windows\GameDVR"
_GAMEDVR_HKCU_KEY = r"System\GameConfigStore"
_APPCAPTURE_KEY = r"SOFTWARE\Microsoft\Windows\CurrentVersion\GameDVR"
_GAMEBAR_KEY = r"Software\Microsoft\GameBar"
_GAMECONFIG_KEY = r"System\GameConfigStore"

_NVIDIA_TELEMETRY_TASK_NAMES = [
    "NvTmMon",
    "NvTmRep",
    "NvTmRepOnLogon",
]


# ============================================================================
# DETECTION
# ============================================================================

def _detect_vendor(name):
    n = name.lower()
    if "nvidia" in n or "geforce" in n or "quadro" in n or "rtx" in n or "gtx" in n:
        return "nvidia"
    if "amd" in n or "radeon" in n or "rx " in n:
        return "amd"
    if "intel" in n:
        return "intel"
    return "unknown"


def _read_vram_mb(key):
    """Best-effort VRAM read from HardwareInformation.qwMemorySize."""
    try:
        import winreg
        raw, vtype = winreg.QueryValueEx(key, "HardwareInformation.qwMemorySize")
        if isinstance(raw, int):
            size = raw
        elif isinstance(raw, bytes) and len(raw) >= 8:
            size = int.from_bytes(raw[:8], "little")
        else:
            return None
        return max(0, int(size / (1024 * 1024)))
    except (FileNotFoundError, OSError):
        pass
    return None


def detect_gpus():
    """Enumerate display adapters. Returns list of dicts sorted primary-first."""
    import winreg
    gpus = []
    try:
        access = winreg.KEY_READ | winreg.KEY_WOW64_64KEY
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, _DISPLAY_CLASS, 0, access) as cls:
            count = winreg.QueryInfoKey(cls)[0]
            for i in range(count):
                try:
                    sub = winreg.EnumKey(cls, i)
                except OSError:
                    continue
                try:
                    with winreg.OpenKey(cls, sub, 0, access) as k:
                        desc, _ = winreg.QueryValueEx(k, "DriverDesc")
                        vram = _read_vram_mb(k)
                        try:
                            drv, _ = winreg.QueryValueEx(k, "DriverVersion")
                        except FileNotFoundError:
                            drv = "?"
                        gpus.append({
                            "name": desc,
                            "vendor": _detect_vendor(desc),
                            "driver": drv,
                            "vram_mb": vram,
                        })
                except (FileNotFoundError, OSError):
                    continue
    except (FileNotFoundError, OSError):
        pass
    discrete_first = {"nvidia": 0, "amd": 1, "unknown": 2, "intel": 3}
    gpus.sort(key=lambda g: (discrete_first.get(g["vendor"], 2), g["name"]))
    return gpus


def get_primary_gpu():
    gpus = detect_gpus()
    return gpus[0] if gpus else None


def find_nvidia_smi():
    """Locate nvidia-smi.exe if an NVIDIA driver is installed."""
    candidates = [
        r"C:\Windows\System32\nvidia-smi.exe",
        r"C:\Program Files\NVIDIA Corporation\NVSMI\nvidia-smi.exe",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    which = subprocess.run(
        ["where", "nvidia-smi"], capture_output=True, text=True,
        timeout=10, creationflags=_CREATE_NO_WINDOW,
    )
    if which.returncode == 0 and which.stdout.strip():
        return which.stdout.strip().splitlines()[0]
    return None


def get_hags_state():
    res = journal.get_registry_value("HKLM", _HAGS_KEY, "HwSchMode")
    if res["exists"]:
        return res["data"] == 2
    return None


# ============================================================================
# TWEAK FUNCTIONS (all journaled)
# ============================================================================

def set_hags(enabled):
    """Hardware-accelerated GPU scheduling. Requires WDDM 2.7+; restart to apply."""
    value = 2 if enabled else 1
    res = journal.set_registry_value(CATEGORY, "HKLM", _HAGS_KEY, "HwSchMode", value, "REG_DWORD")
    if res["ok"] and res["changed"]:
        res["message"] = f"HAGS {'enabled' if enabled else 'disabled'} (restart required)"
    return res


def set_gamedvr_disabled(disable=True):
    """Disable Game DVR background recording (frees GPU encoder + VRAM)."""
    out = []
    if disable:
        out.append(journal.set_registry_value(CATEGORY, "HKCU", _GAMEDVR_HKCU_KEY, "GameDVR_Enabled", 0, "REG_DWORD"))
        out.append(journal.delete_registry_value(CATEGORY, "HKCU", _APPCAPTURE_KEY, "AppCaptureEnabled"))
        out.append(journal.set_registry_value(CATEGORY, "HKLM", _GAMEDVR_POLICIES_KEY, "AllowGameDVR", 0, "REG_DWORD"))
    else:
        out.append(journal.set_registry_value(CATEGORY, "HKCU", _GAMEDVR_HKCU_KEY, "GameDVR_Enabled", 1, "REG_DWORD"))
        out.append(journal.set_registry_value(CATEGORY, "HKCU", _APPCAPTURE_KEY, "AppCaptureEnabled", 1, "REG_DWORD"))
        out.append(journal.set_registry_value(CATEGORY, "HKLM", _GAMEDVR_POLICIES_KEY, "AllowGameDVR", 1, "REG_DWORD"))
    ok = all(r["ok"] for r in out)
    changed = any(r["changed"] for r in out)
    verb = "disabled" if disable else "restored"
    return journal.result(ok=ok, changed=changed, message=f"Game DVR {verb}")


def disable_nvidia_telemetry():
    """Disable NVIDIA telemetry scheduled tasks (safe; driver keeps working)."""
    changed_any = False
    for task in _NVIDIA_TELEMETRY_TASK_NAMES:
        res = journal.disable_scheduled_task(CATEGORY, task)
        if res["ok"] and res["changed"]:
            changed_any = True
    return journal.result(ok=True, changed=changed_any, message="NVIDIA telemetry check done")


def set_gpu_power_management():
    """Set GPU power management to Prefer Maximum Performance (all vendors).

    This tells Windows not to throttle the GPU to save power.
    Works via the DirectX UserGpuPreferences registry key.
    """
    res = journal.set_registry_value(
        CATEGORY, "HKCU",
        r"Software\Microsoft\DirectX\UserGpuPreferences",
        "DirectXUserGlobalSettings", "GpuPreference=2;", "REG_SZ",
    )
    if res["ok"] and res["changed"]:
        res["message"] = "GPU power management set to Maximum Performance"
    return res


def disable_fullscreen_optimizations():
    """Disable fullscreen optimizations globally (reduces DWM overhead in games).

    When disabled, games get exclusive fullscreen access which bypasses the
    Desktop Window Manager compositor, reducing input lag and improving FPS.
    """
    out = []
    out.append(journal.set_registry_value(
        CATEGORY, "HKCU", _GAMECONFIG_KEY,
        "GameDVR_FSEBehaviorMode", 2, "REG_DWORD",
    ))
    out.append(journal.set_registry_value(
        CATEGORY, "HKCU", _GAMECONFIG_KEY,
        "GameDVR_HonorUserFSEBehaviorMode", 1, "REG_DWORD",
    ))
    out.append(journal.set_registry_value(
        CATEGORY, "HKCU", _GAMECONFIG_KEY,
        "GameDVR_DXGIHonorFSEWindowsCompatible", 1, "REG_DWORD",
    ))
    out.append(journal.set_registry_value(
        CATEGORY, "HKCU", _GAMECONFIG_KEY,
        "GameDVR_EFSEFeatureFlags", 0, "REG_DWORD",
    ))
    ok = all(r["ok"] for r in out)
    changed = any(r["changed"] for r in out)
    return journal.result(ok=ok, changed=changed, message="Fullscreen optimizations disabled")


SHADER_CACHE_OPTIONS = {
    "512": {"mb": 512, "label": "512 MB", "desc": "Minimal - for very small SSDs"},
    "1024": {"mb": 1024, "label": "1 GB", "desc": "Light - casual gaming"},
    "4096": {"mb": 4096, "label": "4 GB", "desc": "Medium - most users"},
    "10240": {"mb": 10240, "label": "10 GB", "desc": "Recommended - heavy gaming"},
    "unlimited": {"mb": 0, "label": "Unlimited", "desc": "No limit - uses all available disk space"},
}


def set_shader_cache_size(size_mb=10240):
    """Set NVIDIA shader cache size (in MB). Larger cache = fewer stutters.

    Default is 256 MB which is too small for modern games.
    Pass 0 for unlimited (no cap on disk usage).
    Only affects NVIDIA GPUs.
    """
    import winreg
    try:
        access = winreg.KEY_READ | winreg.KEY_WOW64_64KEY
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, _DISPLAY_CLASS, 0, access) as cls:
            count = winreg.QueryInfoKey(cls)[0]
            for i in range(count):
                try:
                    sub = winreg.EnumKey(cls, i)
                except OSError:
                    continue
                try:
                    with winreg.OpenKey(cls, sub, 0, access) as k:
                        desc, _ = winreg.QueryValueEx(k, "DriverDesc")
                        if _detect_vendor(desc) == "nvidia":
                            key_path = f"{_DISPLAY_CLASS}\\{sub}"
                            if size_mb == 0:
                                # Unlimited: set to max DWORD value
                                res = journal.set_registry_value(
                                    CATEGORY, "HKLM", key_path,
                                    "ShaderCacheSize", 0xFFFFFFFF, "REG_DWORD",
                                )
                                label = "Unlimited"
                            else:
                                res = journal.set_registry_value(
                                    CATEGORY, "HKLM", key_path,
                                    "ShaderCacheSize", size_mb, "REG_DWORD",
                                )
                                label = f"{size_mb} MB"
                            if res["ok"]:
                                return journal.result(
                                    ok=True, changed=res["changed"],
                                    message=f"NVIDIA shader cache set to {label}",
                                )
                except (FileNotFoundError, OSError):
                    continue
    except (FileNotFoundError, OSError):
        pass
    return journal.result(ok=False, message="No NVIDIA GPU found for shader cache")


def set_nvidia_low_latency():
    """Enable NVIDIA Low Latency Mode via registry (Ultra setting).

    Reduces render queue length to 1 frame, minimizing input lag.
    Only affects NVIDIA GPUs with recent drivers.
    """
    # Set via the NVIDIA driver registry path
    import winreg
    try:
        access = winreg.KEY_READ | winreg.KEY_WOW64_64KEY
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, _DISPLAY_CLASS, 0, access) as cls:
            count = winreg.QueryInfoKey(cls)[0]
            for i in range(count):
                try:
                    sub = winreg.EnumKey(cls, i)
                except OSError:
                    continue
                try:
                    with winreg.OpenKey(cls, sub, 0, access) as k:
                        desc, _ = winreg.QueryValueEx(k, "DriverDesc")
                        if _detect_vendor(desc) == "nvidia":
                            key_path = f"{_DISPLAY_CLASS}\\{sub}"
                            # Low Latency Mode: 0=Off, 1=On, 2=Ultra
                            res = journal.set_registry_value(
                                CATEGORY, "HKLM", key_path,
                                "LowLatencyMode", 2, "REG_DWORD",
                            )
                            if res["ok"]:
                                return journal.result(
                                    ok=True, changed=res["changed"],
                                    message="NVIDIA Low Latency Mode set to Ultra",
                                )
                except (FileNotFoundError, OSError):
                    continue
    except (FileNotFoundError, OSError):
        pass
    return journal.result(ok=False, message="No NVIDIA GPU found for low latency")


def set_nvidia_performance_pref():
    """Set NVIDIA power management to Prefer Maximum Performance globally.

    Prevents the GPU from downclocking during games.
    """
    import winreg
    try:
        access = winreg.KEY_READ | winreg.KEY_WOW64_64KEY
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, _DISPLAY_CLASS, 0, access) as cls:
            count = winreg.QueryInfoKey(cls)[0]
            for i in range(count):
                try:
                    sub = winreg.EnumKey(cls, i)
                except OSError:
                    continue
                try:
                    with winreg.OpenKey(cls, sub, 0, access) as k:
                        desc, _ = winreg.QueryValueEx(k, "DriverDesc")
                        if _detect_vendor(desc) == "nvidia":
                            key_path = f"{_DISPLAY_CLASS}\\{sub}"
                            # PerfLevelSrc: 0x2222 = prefer max performance
                            res = journal.set_registry_value(
                                CATEGORY, "HKLM", key_path,
                                "PerfLevelSrc", 0x2222, "REG_DWORD",
                            )
                            # PowerMizerEnable: 1 = enabled
                            journal.set_registry_value(
                                CATEGORY, "HKLM", key_path,
                                "PowerMizerEnable", 1, "REG_DWORD",
                            )
                            # PowerMizerLevel: 1 = max performance
                            journal.set_registry_value(
                                CATEGORY, "HKLM", key_path,
                                "PowerMizerLevel", 1, "REG_DWORD",
                            )
                            if res["ok"]:
                                return journal.result(
                                    ok=True, changed=res["changed"],
                                    message="NVIDIA power management set to Maximum Performance",
                                )
                except (FileNotFoundError, OSError):
                    continue
    except (FileNotFoundError, OSError):
        pass
    return journal.result(ok=False, message="No NVIDIA GPU found for power management")


def enable_msi_mode():
    """Enable Message-Signaled Interrupts (MSI) mode for the GPU.

    MSI mode reduces interrupt latency by allowing the GPU to send
    interrupts directly to any CPU core instead of being limited to core 0.
    This can significantly reduce DPC latency and frame time spikes.

    WARNING: Rare compatibility issues on some older systems.
    """
    import winreg
    try:
        access = winreg.KEY_READ | winreg.KEY_WOW64_64KEY
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, _DISPLAY_CLASS, 0, access) as cls:
            count = winreg.QueryInfoKey(cls)[0]
            for i in range(count):
                try:
                    sub = winreg.EnumKey(cls, i)
                except OSError:
                    continue
                try:
                    with winreg.OpenKey(cls, sub, 0, access) as k:
                        desc, _ = winreg.QueryValueEx(k, "DriverDesc")
                        if _detect_vendor(desc) in ("nvidia", "amd"):
                            # Check if MSI is already enabled
                            try:
                                msi_key_path = f"{_DISPLAY_CLASS}\\{sub}"
                                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, msi_key_path + "\\Interrupt Management", 0, access) as msi_k:
                                    try:
                                        aff, _ = winreg.QueryValueEx(msi_k, "MSISupported")
                                        if aff == 1:
                                            return journal.result(
                                                ok=True, changed=False,
                                                message="MSI mode already enabled",
                                            )
                                    except FileNotFoundError:
                                        pass
                            except FileNotFoundError:
                                pass

                            # Enable MSI mode
                            msi_path = f"{_DISPLAY_CLASS}\\{sub}\\Interrupt Management"
                            res = journal.set_registry_value(
                                CATEGORY, "HKLM", msi_path,
                                "MSISupported", 1, "REG_DWORD",
                            )
                            if res["ok"]:
                                return journal.result(
                                    ok=True, changed=res["changed"],
                                    message=f"MSI mode enabled for {desc} (restart required)",
                                )
                except (FileNotFoundError, OSError):
                    continue
    except (FileNotFoundError, OSError):
        pass
    return journal.result(ok=False, message="No discrete GPU found for MSI mode")


def set_tdr_delay(delay=10):
    """Set TDR (Timeout Detection and Recovery) delay.

    Default is 2 seconds. Increasing to 10 prevents GPU timeout crashes
    during heavy shader compilation (common in new game launches).
    """
    res = journal.set_registry_value(
        CATEGORY, "HKLM",
        r"SYSTEM\CurrentControlSet\Control\GraphicsDrivers",
        "TdrDelay", delay, "REG_DWORD",
    )
    if res["ok"] and res["changed"]:
        res["message"] = f"TDR delay set to {delay}s (prevents timeout crashes)"
    return res


def set_timer_resolution():
    """Set Windows timer resolution to 0.5ms for lower latency.

    Reduces system timer granularity from 15.6ms to 0.5ms.
    Improves frame pacing and input responsiveness.
    """
    res = journal.set_registry_value(
        CATEGORY, "HKLM",
        r"SYSTEM\CurrentControlSet\Control\Session Manager\kernel",
        "GlobalTimerResolutionRequests", 1, "REG_DWORD",
    )
    if res["ok"] and res["changed"]:
        res["message"] = "Timer resolution set to 0.5ms (lower latency)"
    return res


def disable_mpo():
    """Disable Multi-Plane Overlay (MPO) to fix stuttering.

    MPO can cause frame pacing issues and stuttering on some GPU/driver
    combinations. Disabling it forces all rendering through the DWM
    compositor which is more predictable.
    """
    res = journal.set_registry_value(
        CATEGORY, "HKLM",
        r"SOFTWARE\Microsoft\Windows\Dwm",
        "OverlayTestMode", 5, "REG_DWORD",
    )
    if res["ok"] and res["changed"]:
        res["message"] = "MPO disabled (may fix stuttering, restart required)"
    return res


def set_amd_anti_lag():
    """Enable AMD Anti-Lag via registry.

    Reduces input lag by limiting CPU frame queuing.
    Only affects AMD GPUs.
    """
    import winreg
    try:
        access = winreg.KEY_READ | winreg.KEY_WOW64_64KEY
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, _DISPLAY_CLASS, 0, access) as cls:
            count = winreg.QueryInfoKey(cls)[0]
            for i in range(count):
                try:
                    sub = winreg.EnumKey(cls, i)
                except OSError:
                    continue
                try:
                    with winreg.OpenKey(cls, sub, 0, access) as k:
                        desc, _ = winreg.QueryValueEx(k, "DriverDesc")
                        if _detect_vendor(desc) == "amd":
                            key_path = f"{_DISPLAY_CLASS}\\{sub}"
                            res = journal.set_registry_value(
                                CATEGORY, "HKLM", key_path,
                                "KMD_EnableAntiLag", 1, "REG_DWORD",
                            )
                            if res["ok"]:
                                return journal.result(
                                    ok=True, changed=res["changed"],
                                    message="AMD Anti-Lag enabled",
                                )
                except (FileNotFoundError, OSError):
                    continue
    except (FileNotFoundError, OSError):
        pass
    return journal.result(ok=False, message="No AMD GPU found for Anti-Lag")


def set_gpu_interrupt_affinity():
    """Set GPU interrupt affinity to avoid core 0 (reduces latency).

    By default, hardware interrupts are handled on CPU core 0 which
    competes with game threads. Moving GPU interrupts to a dedicated
    high-numbered core reduces contention.
    """
    import winreg
    try:
        access = winreg.KEY_READ | winreg.KEY_WOW64_64KEY
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, _DISPLAY_CLASS, 0, access) as cls:
            count = winreg.QueryInfoKey(cls)[0]
            for i in range(count):
                try:
                    sub = winreg.EnumKey(cls, i)
                except OSError:
                    continue
                try:
                    with winreg.OpenKey(cls, sub, 0, access) as k:
                        desc, _ = winreg.QueryValueEx(k, "DriverDesc")
                        if _detect_vendor(desc) in ("nvidia", "amd"):
                            # Set interrupt affinity policy
                            msi_path = f"{_DISPLAY_CLASS}\\{sub}\\Interrupt Management\\Affinity Policy"
                            # DevicePolicy: 4 = IrqPolicySpecifiedProcessors
                            out = []
                            out.append(journal.set_registry_value(
                                CATEGORY, "HKLM", msi_path,
                                "DevicePolicy", 4, "REG_DWORD",
                            ))
                            # AssignmentSetMapping: bitmask for cores to use
                            # 0xFE = cores 1-7 (avoid core 0)
                            out.append(journal.set_registry_value(
                                CATEGORY, "HKLM", msi_path,
                                "AssignmentSetMapping", 0xFE, "REG_QWORD",
                            ))
                            ok = all(r["ok"] for r in out)
                            changed = any(r["changed"] for r in out)
                            if ok:
                                return journal.result(
                                    ok=True, changed=changed,
                                    message=f"GPU interrupt affinity set to cores 1-7 for {desc}",
                                )
                except (FileNotFoundError, OSError):
                    continue
    except (FileNotFoundError, OSError):
        pass
    return journal.result(ok=False, message="No discrete GPU found for interrupt affinity")


# ============================================================================
# PROFILES
# ============================================================================

def _apply_safe_profile(gpu):
    """Apply the Safe & Reversible profile. All changes are journaled."""
    steps = []
    vendor = gpu["vendor"]

    steps.append(("Game DVR off", lambda: set_gamedvr_disabled(True)))
    steps.append(("HAGS on", lambda: set_hags(True)))
    steps.append(("Fullscreen optimizations off", lambda: disable_fullscreen_optimizations()))
    steps.append(("GPU power management max", lambda: set_gpu_power_management()))

    if vendor == "nvidia":
        steps.append(("NVIDIA telemetry off", lambda: disable_nvidia_telemetry()))
        steps.append(("NVIDIA shader cache 10GB", lambda: set_shader_cache_size(10240)))

    if vendor == "amd":
        steps.append(("AMD Anti-Lag on", lambda: set_amd_anti_lag()))

    return steps


def _apply_max_profile(gpu):
    """Apply the Maximum Performance profile. Includes safe + aggressive tweaks."""
    steps = _apply_safe_profile(gpu)
    vendor = gpu["vendor"]

    steps.append(("MSI mode for GPU", lambda: enable_msi_mode()))
    steps.append(("TDR delay 10s", lambda: set_tdr_delay(10)))
    steps.append(("Timer resolution 0.5ms", lambda: set_timer_resolution()))
    steps.append(("GPU interrupt affinity", lambda: set_gpu_interrupt_affinity()))

    if vendor == "nvidia":
        steps.append(("NVIDIA Low Latency Ultra", lambda: set_nvidia_low_latency()))
        steps.append(("NVIDIA max performance pref", lambda: set_nvidia_performance_pref()))

    # MPO disable - helps some systems, can hurt others
    steps.append(("MPO disable (anti-stutter)", lambda: disable_mpo()))

    return steps


# ============================================================================
# DISPLAY
# ============================================================================

def show_report():
    """Show GPU detection report with current settings."""
    gpus = detect_gpus()
    if not gpus:
        print_warning("No display adapters detected")
        return None

    hags = get_hags_state()
    smi = find_nvidia_smi() if any(g["vendor"] == "nvidia" for g in gpus) else None

    print_separator("=", 60, Colors.BRIGHT_CYAN)
    for idx, g in enumerate(gpus):
        kind = {"nvidia": "NVIDIA", "amd": "AMD", "intel": "Intel"}.get(g["vendor"], "Unknown")
        vram = f"{g['vram_mb']} MB VRAM" if g["vram_mb"] else "VRAM n/a"
        print(f"  {Colors.BRIGHT_WHITE}[{idx}]{Colors.RESET} {Colors.BRIGHT_CYAN}{kind}{Colors.RESET}: {g['name']}")
        print(f"      {Colors.DIM}{vram} | driver {g['driver']}{Colors.RESET}")

    print()
    hags_text = 'ON' if hags else ('OFF' if hags is not None else 'not set (default OFF)')
    hags_color = Colors.BRIGHT_GREEN if hags else Colors.BRIGHT_YELLOW
    print(f"  {Colors.BRIGHT_WHITE}HAGS:{Colors.RESET} {hags_color}{hags_text}{Colors.RESET}")

    if smi:
        print(f"  {Colors.BRIGHT_WHITE}nvidia-smi:{Colors.RESET} {Colors.BRIGHT_GREEN}found{Colors.RESET} ({smi})")

    # Show what's currently applied from journal
    pending = journal.pending_changes(categories=[CATEGORY])
    if pending:
        print(f"\n  {Colors.BRIGHT_GREEN}Applied GPU tweaks:{Colors.RESET}")
        for entry in pending:
            print(f"    {Colors.BRIGHT_GREEN}*{Colors.RESET} {entry.get('label', entry['key'])}")

    print_separator("=", 60, Colors.BRIGHT_CYAN)
    return gpus


def _show_profile_preview(profile_name, steps):
    """Show what a profile will change before applying."""
    print(f"\n  {Colors.BRIGHT_WHITE}{Colors.BOLD}{profile_name}{Colors.RESET}")
    print_separator("-", 50, Colors.DIM)
    for i, (label, _) in enumerate(steps, 1):
        print(f"    {Colors.BRIGHT_CYAN}[{i}]{Colors.RESET} {label}")
    print()


def _run_profile(gpu, profile_name, steps):
    """Apply a profile with progress display."""
    print_header(f"APPLYING: {profile_name}")

    progress = ProgressBar(len(steps))
    results = []
    for label, func in steps:
        progress.update(label)
        try:
            res = func()
            results.append((label, res))
        except Exception as e:
            results.append((label, journal.result(ok=False, message=str(e))))

    print()
    success = 0
    for label, res in results:
        if res["ok"]:
            if res["changed"]:
                print_success(f"{label}: {res['message']}")
            else:
                print_info(f"{label}: {res['message']}")
            success += 1
        else:
            print_error(f"{label}: {res['message']}")

    print()
    print_success(f"{success}/{len(steps)} tweaks applied successfully")
    print_warning("A restart is recommended for all changes to take effect")
    print_info("All changes are reversible via Undo All Changes")


# ============================================================================
# RECOMMENDATIONS
# ============================================================================

def recommendations(gpu):
    """Vendor-aware manual tuning advice."""
    vendor = gpu["vendor"]
    print(f"\n  {Colors.BRIGHT_WHITE}{Colors.BOLD}MANUAL SETTINGS (not automated - do these in GPU control panel):{Colors.RESET}")
    print_separator("-", 50, Colors.DIM)

    if vendor == "nvidia":
        recs = [
            ("NVIDIA Control Panel > Manage 3D Settings:", ""),
            ("  Power management mode", "Prefer maximum performance (per game)"),
            ("  Low Latency Mode", "On/Ultra (for competitive games)"),
            ("  Shader Cache Size", "10 GB+ (reduces stuttering)"),
            ("  Texture Filtering Quality", "High performance"),
            ("  Threaded Optimization", "On"),
            ("  Vertical Sync", "Off (unless you have G-Sync)"),
            ("  Keep drivers current", "GeForce Experience > Check for updates"),
        ]
    elif vendor == "amd":
        recs = [
            ("AMD Software > Adrenalin > Graphics:", ""),
            ("  Anti-Lag", "On for competitive games"),
            ("  Radeon Boost", "Off (reduces resolution dynamically)"),
            ("  Radeon Chill", "Off for competitive, On for casual"),
            ("  Surface Format Optimization", "On"),
            ("  Wait for Vertical Refresh", "Off (unless FreeSync)"),
            ("  Tessellation Mode", "Override to 64x or Off"),
            ("  Keep drivers current", "AMD Software > Check for updates"),
        ]
    elif vendor == "intel":
        recs = [
            ("Intel Graphics Software:", ""),
            ("  Use presets per game", "Performance preset for competitive"),
            ("  Shared GPU memory", "Increase in BIOS if RAM is ample"),
            ("  Dual-channel RAM", "Critical for iGPU performance"),
            ("  Keep drivers current", "Intel Driver & Support Assistant"),
        ]
    else:
        recs = [("Unrecognized GPU vendor", "Manual tuning recommended")]

    for setting, value in recs:
        if not value:
            print(f"  {Colors.BRIGHT_CYAN}{setting}{Colors.RESET}")
        else:
            print(f"    {Colors.BRIGHT_WHITE}{setting}{Colors.RESET}: {Colors.BRIGHT_GREEN}{value}{Colors.RESET}")
    print()


# ============================================================================
# MAIN RUN FUNCTIONS
# ============================================================================

def run_all():
    """Non-interactive: apply the safe baseline profile for the primary GPU."""
    gpu = get_primary_gpu()
    if not gpu:
        print("  GPU Optimizer: no GPU detected, skipping.")
        return

    print(f"\n  {Colors.BRIGHT_CYAN}GPU Optimizer ({gpu['vendor'].upper()}: {gpu['name']}){Colors.RESET}")
    steps = _apply_safe_profile(gpu)
    _run_profile(gpu, "Safe & Reversible", steps)


def run():
    """Interactive GPU optimizer menu."""
    while True:
        print_header("GPU OPTIMIZER")
        gpus = show_report()
        if gpus is None:
            input(f"\n  {Colors.DIM}Press Enter to continue...{Colors.RESET}")
            return

        primary = gpus[0]
        vendor = primary["vendor"]
        vendor_name = {"nvidia": "NVIDIA", "amd": "AMD", "intel": "Intel"}.get(vendor, "Unknown")

        print(f"\n  {Colors.BRIGHT_WHITE}{Colors.BOLD}OPTIMIZATION PROFILES{Colors.RESET}")
        print_separator("-", 50, Colors.DIM)
        print_menu_item(1, "Safe & Reversible", "Proven safe tweaks, all journaled for undo", Colors.BRIGHT_GREEN)
        print_menu_item(2, "Maximum Performance", "Aggressive tweaks for highest FPS", Colors.BRIGHT_YELLOW)

        print(f"\n  {Colors.BRIGHT_WHITE}{Colors.BOLD}INDIVIDUAL TWEAKS{Colors.RESET}")
        print_separator("-", 50, Colors.DIM)
        print_menu_item(3, "Toggle HAGS", "Hardware-Accelerated GPU Scheduling", Colors.BRIGHT_CYAN)
        print_menu_item(4, "Disable Game DVR", "Free GPU encoder + VRAM", Colors.BRIGHT_CYAN)
        if vendor == "nvidia":
            print_menu_item(5, "Disable NVIDIA Telemetry", "Stop background data collection", Colors.BRIGHT_CYAN)
            print_menu_item(10, "Set Shader Cache Size", "Choose: 512MB / 1GB / 4GB / 10GB / Unlimited", Colors.BRIGHT_CYAN)
        print_menu_item(6, "Enable MSI Mode", "Reduce interrupt latency (advanced)", Colors.BRIGHT_YELLOW)
        print_menu_item(7, "Disable MPO", "Fix stuttering from Multi-Plane Overlays", Colors.BRIGHT_YELLOW)

        print(f"\n  {Colors.BRIGHT_WHITE}{Colors.BOLD}INFO & UNDO{Colors.RESET}")
        print_separator("-", 50, Colors.DIM)
        print_menu_item(8, "Show Manual Recommendations", f"Best {vendor_name} control panel settings", Colors.BRIGHT_BLUE)
        print_menu_item(9, "Undo ALL GPU Changes", "Revert everything this optimizer changed", Colors.BRIGHT_RED)
        print_menu_item("b", "Back to Main Menu", "", Colors.BRIGHT_RED)

        choice = input(f"\n  {Colors.BRIGHT_CYAN}Select an option: {Colors.RESET}").strip().lower()

        if choice == "b":
            break
        elif choice == "1":
            steps = _apply_safe_profile(primary)
            _show_profile_preview("Safe & Reversible Profile", steps)
            confirm = input(f"  {Colors.BRIGHT_YELLOW}Apply this profile? (y/n): {Colors.RESET}").strip().lower()
            if confirm == "y":
                _run_profile(primary, "Safe & Reversible", steps)
        elif choice == "2":
            steps = _apply_max_profile(primary)
            _show_profile_preview("Maximum Performance Profile", steps)
            print(f"  {Colors.BRIGHT_YELLOW}WARNING: This includes advanced tweaks (MSI mode, interrupt affinity, MPO disable).{Colors.RESET}")
            confirm = input(f"  {Colors.BRIGHT_YELLOW}Apply this profile? (y/n): {Colors.RESET}").strip().lower()
            if confirm == "y":
                _run_profile(primary, "Maximum Performance", steps)
        elif choice == "3":
            cur = get_hags_state()
            target = not (cur is True)
            res = set_hags(target)
            print_status(res["message"], "SUCCESS" if res["ok"] else "ERROR")
            print_warning("Restart required")
        elif choice == "4":
            res = set_gamedvr_disabled(True)
            print_status(res["message"], "SUCCESS" if res["ok"] else "ERROR")
        elif choice == "5" and vendor == "nvidia":
            disable_nvidia_telemetry()
        elif choice == "6":
            res = enable_msi_mode()
            print_status(res["message"], "SUCCESS" if res["ok"] else "ERROR")
            if res["changed"]:
                print_warning("Restart required for MSI mode")
        elif choice == "7":
            res = disable_mpo()
            print_status(res["message"], "SUCCESS" if res["ok"] else "ERROR")
            if res["changed"]:
                print_warning("Restart required for MPO disable")
        elif choice == "8":
            recommendations(primary)
        elif choice == "10" and vendor == "nvidia":
            print(f"\n  {Colors.BRIGHT_WHITE}{Colors.BOLD}SHADER CACHE SIZE{Colors.RESET}")
            print_separator("-", 50, Colors.DIM)
            for key, opt in SHADER_CACHE_OPTIONS.items():
                print(f"    {Colors.BRIGHT_CYAN}[{key}]{Colors.RESET} {Colors.BRIGHT_WHITE}{opt['label']}{Colors.RESET} - {Colors.DIM}{opt['desc']}{Colors.RESET}")
            print()
            cache_choice = input(f"  {Colors.BRIGHT_CYAN}Select size: {Colors.RESET}").strip().lower()
            if cache_choice in SHADER_CACHE_OPTIONS:
                opt = SHADER_CACHE_OPTIONS[cache_choice]
                res = set_shader_cache_size(opt["mb"])
                print_status(res["message"], "SUCCESS" if res["ok"] else "ERROR")
            else:
                print_error("Invalid option")
        elif choice == "9":
            print()
            report = journal.revert_all(categories=[CATEGORY])
            for line in report["restored"]:
                print(f"  {Colors.BRIGHT_GREEN}*{Colors.RESET} {line}")
            for line in report["failed"]:
                print(f"  {Colors.BRIGHT_RED}*{Colors.RESET} {line}")
            if report["restored"]:
                print_success(f"{len(report['restored'])} change(s) reverted")
            else:
                print_info("No GPU changes to revert")
        else:
            print_error("Invalid option")

        input(f"\n  {Colors.DIM}Press Enter to continue...{Colors.RESET}")
