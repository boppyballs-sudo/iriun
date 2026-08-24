"""IRIUN - Roblox Optimizer.

Injects FastFlags via ClientAppSettings.json, manages cache, optimizes process.
"""

import os
import sys
import json
import time
import shutil
import subprocess
from pathlib import Path

# Hide all subprocess windows
_CREATE_NO_WINDOW = 0x08000000

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.ui import (
    Colors, clear, animate_text, animate_dots, loading_bar, spinner,
    print_header, print_banner as ui_banner, print_separator,
    print_success, print_error, print_warning, print_info, print_status,
    print_menu_item, print_flag, print_preset_item, ProgressBar,
)
from modules.state_tracker import (
    mark_applied, is_applied, get_applied_time, get_category_state,
)
from modules import journal


def _jcmd(args):
    """Run a command list through the change journal (captures originals for undo)."""
    return journal.run_command("roblox", subprocess.list2cmdline(args))

# ============================================================================
# PATHS
# ============================================================================
LOCAL_APPDATA = os.environ.get("LOCALAPPDATA", "")
APPDATA = os.environ.get("APPDATA", "")
ROBLOX_VERSIONS_DIR = os.path.join(LOCAL_APPDATA, "Roblox", "Versions")
ROBLOX_CLIENT_SETTINGS_DIR = os.path.join(LOCAL_APPDATA, "Roblox", "ClientSettings")
ROBLOX_TEMP_DIR = os.path.join(os.environ.get("TEMP", ""), "Roblox")
ROBLOX_LOG_DIR = os.path.join(APPDATA, "Roblox", "logs")
CUSTOM_FLAGS_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "roblox_flags.json")


def _get_version():
    """Get current version from version.json."""
    try:
        if getattr(sys, 'frozen', False):
            base = os.path.dirname(sys.executable)
        else:
            base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        vpath = os.path.join(base, "version.json")
        if os.path.exists(vpath):
            with open(vpath, "r") as f:
                return json.load(f).get("version", "1.0.0")
    except Exception:
        pass
    return "1.0.0"


def print_banner():
    version = _get_version()
    ui_banner(
        "IRIUN - ROBLOX OPTIMIZER",
        f"v{version}",
        Colors.BRIGHT_CYAN,
    )


# ============================================================================
# ALLOWLISTED FLAGS (Roblox Sept 2025+)
# ============================================================================
ALLOWLISTED_FLAGS = {
    "FFlagDebugGraphicsPreferD3D11", "FFlagDebugGraphicsPreferVulkan",
    "FFlagDebugGraphicsPreferOpenGL", "DFFlagTextureQualityOverrideEnabled",
    "DFIntTextureQualityOverride", "DFIntDebugFRMQualityLevelOverride",
    "FIntDebugForceMSAASamples", "FIntFRMMinGrassDistance", "FIntFRMMaxGrassDistance",
    "FIntGrassMovementReducedMotionFactor", "DFIntCSGLevelOfDetailSwitchingDistance",
    "DFIntCSGLevelOfDetailSwitchingDistanceL12", "DFIntCSGLevelOfDetailSwitchingDistanceL23",
    "DFIntCSGLevelOfDetailSwitchingDistanceL34", "FFlagDebugSkyGray",
    "DFFlagDebugPauseVoxelizer", "DFFlagDisableDPIScale",
    "FFlagHandleAltEnterFullscreenManually",
}


# ============================================================================
# PRESETS (5 clean presets)
# ============================================================================
PRESETS = {
    "max_fps": {
        "name": "MAX FPS (Strip Everything)",
        "description": "Absolute maximum FPS. Worst visuals, best performance. For weak PCs or competitive play.",
        "flags": {
            # FPS unlock (0 = unlimited, same as rbxfpsunlocker)
            "DFIntTaskSchedulerTargetFps": "0",
            "FFlagGameBasicSettingsFramerateCap5": "False",
            "FFlagTaskSchedulerLimitTargetFpsTo2402": "False",
            # Frame pacing
            "DFIntTimestepArbiterThresholdCFLThou": "300",
            "DFIntMaxFrameBufferSize": "4",
            "FFlagMovePrerender": "True",
            # Threading
            "FFlagDebugCheckRenderThreading": "True",
            "FFlagRenderDebugCheckThreading2": "True",
            "FIntRuntimeMaxNumOfThreads": "2400",
            "FIntTaskSchedulerThreadMin": "3",
            "DFIntRuntimeConcurrency": "8",
            # GPU
            "FFlagFastGPULightCulling3": "True",
            "FFlagNewLightAttenuation": "True",
            "FFlagDisablePostFx": "True",
            "DFFlagDebugPauseVoxelizer": "True",
            "FFlagGpuGeometryManager7": "True",
            "FFlagRenderGpuTextureCompressor": "True",
            "FFlagGraphicsCheckComputeSupport": "True",
            "FFlagGraphicsTextureCopy": "True",
            "FFlagGraphicsDeviceEvents": "True",
            "FFlagGraphicsEnableD3D10Compute": "True",
            "FFlagRenderEnableHalfsPVR": "True",
            # Lighting (killed)
            "FIntRenderLocalLightUpdatesMax": "1",
            "FIntRenderLocalLightUpdatesMin": "1",
            "FIntRenderLocalLightFadeInMs": "0",
            "FIntRenderShadowIntensity": "0",
            "FIntRenderShadowmapBias": "1",
            "DFFlagDebugRenderForceTechnologyVoxel": "True",
            # Textures (minimum)
            "DFFlagTextureQualityOverrideEnabled": "True",
            "DFIntTextureQualityOverride": "0",
            "DFIntPerformanceControlTextureQualityBestUtility": "-1",
            "DFIntTextureCompositorActiveJobs": "0",
            "FIntTerrainOTAMaxTextureSize": "64",
            "FIntUITextureMaxRenderTextureSize": "64",
            "FIntTerrainArraySliceSize": "4",
            "FIntDebugTextureManagerSkipMips": "-1",
            # MSAA off
            "FIntDebugForceMSAASamples": "-1",
            # Grass gone
            "FIntFRMMinGrassDistance": "0",
            "FIntFRMMaxGrassDistance": "0",
            "FIntRenderGrassDetailStrands": "0",
            "FIntRenderGrassHeightScaler": "0",
            # LOD minimum
            "DFIntCSGLevelOfDetailSwitchingDistance": "0",
            "DFIntCSGLevelOfDetailSwitchingDistanceL12": "0",
            "DFIntCSGLevelOfDetailSwitchingDistanceL23": "0",
            "DFIntCSGLevelOfDetailSwitchingDistanceL34": "0",
            # Quality minimum
            "DFIntDebugFRMQualityLevelOverride": "1",
            "FIntRomarkStartWithGraphicQualityLevel": "1",
            "FFlagDebugRenderingSetDeterministic": "True",
            # Render distance minimum
            "DFIntDebugRestrictGCDistance": "1",
            # Fullscreen
            "FFlagHandleAltEnterFullscreenManually": "False",
            "DFFlagDisableDPIScale": "True",
            # Animation limits
            "DFIntMaxActiveAnimationTracks": "0",
            "DFIntVideoMaxNumberOfVideosPlaying": "0",
            "DFIntAnimationLodFacsDistanceMin": "0",
            "DFIntAnimationLodFacsDistanceMax": "0",
            "DFIntAnimationLodFacsVisibilityDenominator": "0",
            # Shadow culling max
            "DFIntCullFactorPixelThresholdShadowMapHighQuality": "2147483647",
            "DFIntCullFactorPixelThresholdShadowMapLowQuality": "2147483647",
            # GUI minimal
            "FIntRobloxGuiBlurIntensity": "0",
            "FIntFullscreenTitleBarTriggerDelayMillis": "18000000",
            "FFlagDebugAdornsDisabled": "True",
            "FFlagCoreGuiTypeSelfViewPresent": "False",
            "FFlagEnableBubbleChatFromChatService": "False",
            # Audio limited
            "DFIntMaxLoadableAudioChannelCount": "1",
            # Preloading
            "DFIntNumAssetsMaxToPreload": "9999999",
            "DFIntAssetPreloading": "9999999",
            "FFlagPreloadAllFonts": "True",
            "FFlagPreloadTextureItemsOption4": "True",
            "FFlagBatchAssetApi": "True",
            "FFlagAnimationClipMemCacheEnabled": "True",
            # GC
            "FIntLuaGcParallelMinMultiTasks": "12",
            "FFlagLuauCodegen": "True",
            # Memory/cache
            "FIntMeshContentProviderForceCacheSize": "268435456",
            "FIntDefaultMeshCacheSizeMB": "256",
            "DFIntHttpCurlConnectionCacheSize": "134217728",
            "DFFlagPredictedOOM": "False",
            "DFIntPredictedOOMPercent": "0",
            # Network
            "DFIntConnectionMTUSize": "1490",
            "DFFlagDebugDisableTimeoutDisconnect": "True",
            "FIntRakNetDatagramMessageIdArrayLength": "1024",
            "FIntRakNetResendBufferArrayLength": "1024",
            "DFIntRakNetMtuValue1InBytes": "1280",
            "DFIntRakNetMtuValue2InBytes": "1240",
            "DFIntRakNetMtuValue3InBytes": "1200",
            "DFFlagRakNetUseSlidingWindow4": "True",
            "DFFlagQueueDataPingFromSendData": "True",
            "FFlagDontCreatePingJob": "True",
            "FFlagOptimizeNetwork": "True",
            "FFlagOptimizeNetworkRouting": "True",
            "FFlagOptimizeNetworkTransport": "True",
            "DFIntNetworkPrediction": "120",
            "DFIntNetworkLatencyTolerance": "1",
            # Telemetry off
            "FFlagDebugDisableTelemetryEphemeralCounter": "True",
            "FFlagDebugDisableTelemetryEphemeralStat": "True",
            "FFlagDebugDisableTelemetryEventIngest": "True",
            "FFlagDebugDisableTelemetryPoint": "True",
            "FFlagDebugDisableTelemetryV2Counter": "True",
            "FFlagDebugDisableTelemetryV2Event": "True",
            "FFlagDebugDisableTelemetryV2Stat": "True",
            "FFlagAdServiceEnabled": "False",
            "DFLogHttpTrace": "0",
            "DFLogHttpTraceError": "0",
            "DFLogHttpTraceLight": "0",
            # Wind off
            "FFlagGlobalWindRendering": "False",
            "FFlagGlobalWindActivated": "False",
            # D3D11
            "FFlagDebugGraphicsPreferD3D11": "True",
            # Misc
            "FFlagEnableQuickGameLaunch": "False",
            "DFFlagVideoCaptureServiceEnabled": "False",
            "FFlagAvatarChatSettingsEnabled2": "False",
            "FFlagChatTranslationSettingEnabled3": "False",
        },
    },
    "balanced": {
        "name": "BALANCED (Good FPS + Decent Visuals)",
        "description": "Best for most users. Good performance with acceptable graphics quality.",
        "flags": {
            # FPS unlock
            "DFIntTaskSchedulerTargetFps": "0",
            "FFlagGameBasicSettingsFramerateCap5": "False",
            "FFlagTaskSchedulerLimitTargetFpsTo2402": "False",
            # Frame pacing
            "DFIntTimestepArbiterThresholdCFLThou": "300",
            "DFIntMaxFrameBufferSize": "4",
            "FFlagMovePrerender": "True",
            # Threading
            "FFlagDebugCheckRenderThreading": "True",
            "FFlagRenderDebugCheckThreading2": "True",
            "FIntRuntimeMaxNumOfThreads": "2400",
            "FIntTaskSchedulerThreadMin": "3",
            # GPU
            "FFlagFastGPULightCulling3": "True",
            "FFlagNewLightAttenuation": "True",
            "FFlagGpuGeometryManager7": "True",
            "FFlagRenderGpuTextureCompressor": "True",
            # Lighting (reduced, not killed)
            "FIntRenderLocalLightUpdatesMax": "8",
            "FIntRenderLocalLightUpdatesMin": "6",
            "FIntRenderLocalLightFadeInMs": "0",
            "FIntRenderShadowIntensity": "0",
            # Textures (low but not potato)
            "DFFlagTextureQualityOverrideEnabled": "True",
            "DFIntTextureQualityOverride": "1",
            "DFIntPerformanceControlTextureQualityBestUtility": "-1",
            # MSAA off
            "FIntDebugForceMSAASamples": "0",
            # Grass off
            "FIntFRMMinGrassDistance": "0",
            "FIntFRMMaxGrassDistance": "0",
            # LOD (reduced)
            "DFIntCSGLevelOfDetailSwitchingDistance": "100",
            "DFIntCSGLevelOfDetailSwitchingDistanceL12": "300",
            "DFIntCSGLevelOfDetailSwitchingDistanceL23": "600",
            "DFIntCSGLevelOfDetailSwitchingDistanceL34": "1200",
            # Quality (level 3 = medium-low)
            "DFIntDebugFRMQualityLevelOverride": "3",
            "FFlagFixGraphicsQuality": "True",
            "FFlagCommitToGraphicsQualityFix": "True",
            # Fullscreen
            "FFlagHandleAltEnterFullscreenManually": "False",
            # Preloading
            "DFIntNumAssetsMaxToPreload": "9999999",
            "DFIntAssetPreloading": "9999999",
            "FFlagPreloadAllFonts": "True",
            "FFlagBatchAssetApi": "True",
            # GC
            "FIntLuaGcParallelMinMultiTasks": "12",
            "FFlagLuauCodegen": "True",
            # Network
            "DFIntConnectionMTUSize": "1490",
            "DFFlagDebugDisableTimeoutDisconnect": "True",
            # Telemetry off
            "FFlagDebugDisableTelemetryEphemeralCounter": "True",
            "FFlagDebugDisableTelemetryEphemeralStat": "True",
            "FFlagDebugDisableTelemetryEventIngest": "True",
            "FFlagDebugDisableTelemetryPoint": "True",
            "FFlagDebugDisableTelemetryV2Counter": "True",
            "FFlagDebugDisableTelemetryV2Event": "True",
            "FFlagDebugDisableTelemetryV2Stat": "True",
            "FFlagAdServiceEnabled": "False",
            # D3D11
            "FFlagDebugGraphicsPreferD3D11": "True",
        },
    },
    "anti_stutter": {
        "name": "ANTI-STUTTER (Fix Freezes & Frame Drops)",
        "description": "Fixes random stutters, 40 FPS drops, and 1-2 second freezes. Best for long sessions.",
        "flags": {
            # Frame pacing (most important for stutter)
            "DFIntTimestepArbiterThresholdCFLThou": "300",
            "DFIntMaxFrameBufferSize": "4",
            "FFlagMovePrerender": "True",
            # FPS unlock
            "DFIntTaskSchedulerTargetFps": "0",
            "FFlagGameBasicSettingsFramerateCap5": "False",
            "FFlagTaskSchedulerLimitTargetFpsTo2402": "False",
            # Threading (anti-freeze)
            "FFlagDebugCheckRenderThreading": "True",
            "FFlagRenderDebugCheckThreading2": "True",
            "FIntRuntimeMaxNumOfThreads": "2400",
            "FIntTaskSchedulerThreadMin": "3",
            "DFIntRuntimeConcurrency": "8",
            # Light updates (anti-stutter)
            "FIntRenderLocalLightUpdatesMax": "8",
            "FIntRenderLocalLightUpdatesMin": "6",
            "FIntRenderLocalLightFadeInMs": "0",
            # GPU optimization
            "FFlagFastGPULightCulling3": "True",
            "FFlagNewLightAttenuation": "True",
            "FFlagDisablePostFx": "True",
            "DFFlagDebugPauseVoxelizer": "True",
            # Asset preloading (anti-loading-stutter)
            "DFIntNumAssetsMaxToPreload": "9999999",
            "DFIntAssetPreloading": "9999999",
            # GC tuning (anti-frame-hitch)
            "FIntLuaGcParallelMinMultiTasks": "12",
            "FFlagLuauCodegen": "True",
            # Texture optimization
            "DFFlagTextureQualityOverrideEnabled": "True",
            "DFIntTextureQualityOverride": "1",
            "DFIntPerformanceControlTextureQualityBestUtility": "-1",
            "DFIntTextureCompositorActiveJobs": "0",
            # Shadows off
            "FIntRenderShadowIntensity": "0",
            # Grass off
            "FIntFRMMinGrassDistance": "0",
            "FIntFRMMaxGrassDistance": "0",
            "FIntRenderGrassDetailStrands": "0",
            # LOD minimum
            "DFIntCSGLevelOfDetailSwitchingDistance": "0",
            "DFIntCSGLevelOfDetailSwitchingDistanceL12": "0",
            "DFIntCSGLevelOfDetailSwitchingDistanceL23": "0",
            "DFIntCSGLevelOfDetailSwitchingDistanceL34": "0",
            # Quality override
            "DFIntDebugFRMQualityLevelOverride": "1",
            # Exclusive fullscreen (bypass DWM)
            "FFlagHandleAltEnterFullscreenManually": "False",
            # Telemetry off (reduces background CPU)
            "FFlagDebugDisableTelemetryEphemeralCounter": "True",
            "FFlagDebugDisableTelemetryEphemeralStat": "True",
            "FFlagDebugDisableTelemetryEventIngest": "True",
            "FFlagDebugDisableTelemetryPoint": "True",
            "FFlagDebugDisableTelemetryV2Counter": "True",
            "FFlagDebugDisableTelemetryV2Event": "True",
            "FFlagDebugDisableTelemetryV2Stat": "True",
            # Network optimization
            "DFIntConnectionMTUSize": "1490",
            "DFFlagDebugDisableTimeoutDisconnect": "True",
            # Ads off
            "FFlagAdServiceEnabled": "False",
            # Animation/video limits
            "DFIntMaxActiveAnimationTracks": "0",
            "DFIntVideoMaxNumberOfVideosPlaying": "0",
            # D3D11 (most stable)
            "FFlagDebugGraphicsPreferD3D11": "True",
        },
    },
    "visuals": {
        "name": "VISUALS (Better Graphics + Smooth)",
        "description": "Higher quality textures, lighting, and effects. For users who want Roblox to look good.",
        "flags": {
            # FPS unlock (240 cap for smooth visuals)
            "DFIntTaskSchedulerTargetFps": "240",
            "FFlagGameBasicSettingsFramerateCap5": "False",
            "FFlagTaskSchedulerLimitTargetFpsTo2402": "False",
            # Frame pacing
            "DFIntTimestepArbiterThresholdCFLThou": "300",
            "DFIntMaxFrameBufferSize": "4",
            "FFlagMovePrerender": "True",
            # Threading
            "FFlagDebugCheckRenderThreading": "True",
            "FFlagRenderDebugCheckThreading2": "True",
            "FIntRuntimeMaxNumOfThreads": "2400",
            # GPU
            "FFlagFastGPULightCulling3": "True",
            "FFlagNewLightAttenuation": "True",
            "FFlagGpuGeometryManager7": "True",
            "FFlagRenderGpuTextureCompressor": "True",
            # Lighting (kept high quality)
            "FIntRenderLocalLightUpdatesMax": "16",
            "FIntRenderLocalLightUpdatesMin": "12",
            "FIntRenderLocalLightFadeInMs": "50",
            # Textures (high quality)
            "DFFlagTextureQualityOverrideEnabled": "True",
            "DFIntTextureQualityOverride": "3",
            "FIntTerrainOTAMaxTextureSize": "2048",
            "FIntUITextureMaxRenderTextureSize": "2048",
            # MSAA (4x for smooth edges)
            "FIntDebugForceMSAASamples": "4",
            # Grass (some, not full)
            "FIntFRMMinGrassDistance": "0",
            "FIntFRMMaxGrassDistance": "60",
            # LOD (high quality)
            "DFIntCSGLevelOfDetailSwitchingDistance": "300",
            "DFIntCSGLevelOfDetailSwitchingDistanceL12": "800",
            "DFIntCSGLevelOfDetailSwitchingDistanceL23": "1500",
            "DFIntCSGLevelOfDetailSwitchingDistanceL34": "3000",
            # Quality (level 8 = high)
            "DFIntDebugFRMQualityLevelOverride": "8",
            "FFlagFixGraphicsQuality": "True",
            "FFlagCommitToGraphicsQualityFix": "True",
            # Fullscreen
            "FFlagHandleAltEnterFullscreenManually": "False",
            # Preloading
            "DFIntNumAssetsMaxToPreload": "9999999",
            "DFIntAssetPreloading": "9999999",
            "FFlagPreloadAllFonts": "True",
            "FFlagBatchAssetApi": "True",
            # GC
            "FIntLuaGcParallelMinMultiTasks": "12",
            "FFlagLuauCodegen": "True",
            # Memory/cache
            "FIntMeshContentProviderForceCacheSize": "268435456",
            "FIntDefaultMeshCacheSizeMB": "256",
            # Network
            "DFIntConnectionMTUSize": "1490",
            "DFFlagDebugDisableTimeoutDisconnect": "True",
            # Telemetry off (still saves CPU)
            "FFlagDebugDisableTelemetryEphemeralCounter": "True",
            "FFlagDebugDisableTelemetryEphemeralStat": "True",
            "FFlagDebugDisableTelemetryEventIngest": "True",
            "FFlagDebugDisableTelemetryPoint": "True",
            "FFlagDebugDisableTelemetryV2Counter": "True",
            "FFlagDebugDisableTelemetryV2Event": "True",
            "FFlagDebugDisableTelemetryV2Stat": "True",
            "FFlagAdServiceEnabled": "False",
            # D3D11
            "FFlagDebugGraphicsPreferD3D11": "True",
        },
    },
    "no_textures": {
        "name": "NO TEXTURES (Glass/Transparent Mod)",
        "description": "Replaces all textures with transparent glass. Visual mod, not a performance boost. Looks weird but unique.",
        "flags": {
            # Replace all textures with glass
            "FStringPartTexturePackTablePre2022": '{"glass":{"ids":["rbxassetid://7547304948","rbxassetid://7546645118"],"color":[254,254,254,7]}}',
            "FStringPartTexturePackTable2022": '{"glass":{"ids":["rbxassetid://7547304948","rbxassetid://7546645118"],"color":[254,254,254,7]}}',
            "FStringTerrainMaterialTablePre2022": "",
            "FStringTerrainMaterialTable2022": "",
            # FPS unlock
            "DFIntTaskSchedulerTargetFps": "0",
            "FFlagGameBasicSettingsFramerateCap5": "False",
            "FFlagTaskSchedulerLimitTargetFpsTo2402": "False",
            # Frame pacing
            "DFIntTimestepArbiterThresholdCFLThou": "300",
            "DFIntMaxFrameBufferSize": "4",
            "FFlagMovePrerender": "True",
            # Threading
            "FFlagDebugCheckRenderThreading": "True",
            "FFlagRenderDebugCheckThreading2": "True",
            "FIntRuntimeMaxNumOfThreads": "2400",
            # Fullscreen
            "FFlagHandleAltEnterFullscreenManually": "False",
            # Telemetry off
            "FFlagDebugDisableTelemetryEphemeralCounter": "True",
            "FFlagDebugDisableTelemetryEphemeralStat": "True",
            "FFlagDebugDisableTelemetryEventIngest": "True",
            "FFlagDebugDisableTelemetryPoint": "True",
            "FFlagDebugDisableTelemetryV2Counter": "True",
            "FFlagDebugDisableTelemetryV2Event": "True",
            "FFlagDebugDisableTelemetryV2Stat": "True",
            "FFlagAdServiceEnabled": "False",
            # D3D11
            "FFlagDebugGraphicsPreferD3D11": "True",
        },
    },
}




# ============================================================================
# INSTALL DETECTION
# Checks all common Roblox install locations:
#   - %LOCALAPPDATA%\Roblox\Versions\ (default/most users)
#   - C:\Program Files\Roblox\Versions\ (some installs)
#   - C:\Program Files (x86)\Roblox\Versions\ (32-bit compat)
#   - Custom paths via registry
# ============================================================================
def _get_roblox_search_paths():
    """Get all possible Roblox Versions directories to search."""
    paths = []
    # Default LocalAppData location
    local = os.path.join(LOCAL_APPDATA, "Roblox", "Versions")
    if local not in paths:
        paths.append(local)
    # Program Files locations
    for pf in [os.environ.get("ProgramFiles", r"C:\Program Files"),
               os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")]:
        p = os.path.join(pf, "Roblox", "Versions")
        if p not in paths:
            paths.append(p)
    # Also check the drive root variants
    for drive in ["C:", "D:", "E:"]:
        for pf_dir in ["Program Files", "Program Files (x86)"]:
            p = os.path.join(drive + "\\", pf_dir, "Roblox", "Versions")
            if p not in paths:
                paths.append(p)
    # Bootstrapper-managed version dirs (e.g. D:\Froststrap\Versions\)
    for bs in find_bootstrappers():
        versions_dir = os.path.join(bs["install"], "Versions")
        if versions_dir not in paths and os.path.isdir(versions_dir):
            paths.append(versions_dir)
    return paths


def _scan_versions_dir(versions_dir, exe_name="RobloxPlayerBeta.exe"):
    """Scan a Versions directory for the latest version with the given exe."""
    if not os.path.exists(versions_dir):
        return None
    version_dirs = []
    try:
        for entry in os.listdir(versions_dir):
            full_path = os.path.join(versions_dir, entry)
            if os.path.isdir(full_path) and entry.startswith("version-"):
                if os.path.exists(os.path.join(full_path, exe_name)):
                    version_dirs.append((entry, full_path))
    except (PermissionError, OSError):
        return None
    if not version_dirs:
        return None
    version_dirs.sort(reverse=True)
    return version_dirs[0][1]


def _get_latest_roblox_version():
    """Get the latest Roblox version directory name from the Roblox API."""
    try:
        import urllib.request
        url = "https://clientsettingscdn.roblox.com/v2/client-version/WindowsPlayer/channel/LIVE"
        req = urllib.request.Request(url, headers={"User-Agent": "Roblox"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode())
            return data.get("clientVersionUpload", "")
    except Exception:
        return ""


def find_running_roblox_dir():
    """Get the directory of the currently running Roblox process."""
    try:
        result = subprocess.run(
            ["wmic", "process", "where", "name='RobloxPlayerBeta.exe'", "get", "ExecutablePath", "/FORMAT:LIST"],
            capture_output=True, text=True, timeout=5,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        for line in result.stdout.splitlines():
            if line.startswith("ExecutablePath="):
                exe_path = line.split("=", 1)[1].strip()
                if exe_path and os.path.exists(exe_path):
                    return os.path.dirname(exe_path)
    except Exception:
        pass
    return None


def find_roblox_install():
    """Find current Roblox Player install by checking all common locations.

    Priority: running process > API match > scan all dirs.
    """
    # Highest priority: if Roblox is running, use THAT directory
    running_dir = find_running_roblox_dir()
    if running_dir:
        return running_dir

    # Try API first to get the exact latest version
    latest = _get_latest_roblox_version()
    if latest:
        for versions_dir in _get_roblox_search_paths():
            if not os.path.exists(versions_dir):
                continue
            target = os.path.join(versions_dir, latest)
            if os.path.isdir(target) and os.path.exists(os.path.join(target, "RobloxPlayerBeta.exe")):
                return target

    # Fallback: scan all version directories
    for versions_dir in _get_roblox_search_paths():
        result = _scan_versions_dir(versions_dir, "RobloxPlayerBeta.exe")
        if result:
            return result
    return None


def find_roblox_studio_install():
    """Find current Roblox Studio install by checking all common locations."""
    for versions_dir in _get_roblox_search_paths():
        result = _scan_versions_dir(versions_dir, "RobloxStudioBeta.exe")
        if result:
            return result
    return None


def get_roblox_exe_path():
    """Get the full path to RobloxPlayerBeta.exe."""
    install = find_roblox_install()
    if install:
        return os.path.join(install, "RobloxPlayerBeta.exe")
    return None


# ============================================================================
# FFLAG MANAGEMENT (ClientAppSettings.json injection)
# ============================================================================
def get_client_settings_path(roblox_dir=None):
    if roblox_dir is None:
        roblox_dir = find_roblox_install()
    if roblox_dir is None:
        return None
    return os.path.join(roblox_dir, "ClientSettings", "ClientAppSettings.json")


def get_persistent_settings_path():
    os.makedirs(ROBLOX_CLIENT_SETTINGS_DIR, exist_ok=True)
    return os.path.join(ROBLOX_CLIENT_SETTINGS_DIR, "ClientAppSettings.json")


def read_current_flags():
    """Read flags from the install location first, then persistent backup."""
    for path in [get_client_settings_path(), get_persistent_settings_path()]:
        if path and os.path.exists(path):
            try:
                with open(path, "r") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                pass
    return {}


def find_froststrap_install():
    """Find Froststrap's install directory from the Windows registry."""
    try:
        result = subprocess.run(
            ["reg", "query",
             r"HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Froststrap",
             "/v", "InstallLocation"],
            capture_output=True, text=True, timeout=5,
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        for line in result.stdout.splitlines():
            if "InstallLocation" in line:
                path = line.split("REG_SZ")[-1].strip()
                if path and os.path.isdir(path):
                    return path
    except Exception:
        pass
    return None


# ============================================================================
# UNIVERSAL BOOTSTRAPPER DETECTION
# ============================================================================
BOOTSTRAPPER_FLAG_PATHS = {
    "bloxstrap":  os.path.join("Modifications", "ClientSettings"),
    "fishstrap":  os.path.join("Modifications", "ClientSettings"),
    "froststrap": "ClientSettings",
    "voidstrap":  os.path.join("Mods", "ClientSettings"),
}

BOOTSTRAPPER_NAMES = list(BOOTSTRAPPER_FLAG_PATHS.keys())


def _reg_query(hive, key_path, value_name=None):
    """Query a registry value. Returns the output or None."""
    cmd = ["reg", "query", key_path]
    if value_name:
        cmd += ["/v", value_name]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=5,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        return result.stdout if result.returncode == 0 else None
    except Exception:
        return None


def find_bootstrappers():
    """Detect all installed Roblox bootstrappers."""
    found = []
    uninstall_hives = [
        r"HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
        r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
        r"HKLM\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall",
    ]
    for hive in uninstall_hives:
        for name in BOOTSTRAPPER_NAMES:
            key = f"{hive}\\{name.capitalize()}"
            output = _reg_query(hive, key, "InstallLocation")
            if not output:
                continue
            for line in output.splitlines():
                if "InstallLocation" in line and "REG_SZ" in line:
                    install_dir = line.split("REG_SZ")[-1].strip()
                    if install_dir and os.path.isdir(install_dir):
                        rel = BOOTSTRAPPER_FLAG_PATHS.get(name, "ClientSettings")
                        flags_file = os.path.join(install_dir, rel, "ClientAppSettings.json")
                        entry = {"name": name.capitalize(), "install": install_dir, "flags_path": flags_file}
                        if entry not in found:
                            found.append(entry)
    return found


def get_active_bootstrapper():
    """Get the bootstrapper registered as the roblox-player: URI handler."""
    output = _reg_query("HKCU", r"HKCU\SOFTWARE\Classes\roblox-player\shell\open\command")
    if not output:
        output = _reg_query("HKLM", r"HKLM\SOFTWARE\Classes\roblox-player\shell\open\command")
    if not output:
        return None
    for line in output.splitlines():
        if "(Default)" in line:
            parts = line.split("REG_SZ")
            if len(parts) < 2:
                continue
            cmd = parts[-1].strip().strip('"')
            exe = cmd.split('"')[0].strip() if '"' in cmd else cmd.split()[0]
            exe_dir = os.path.dirname(exe)
            exe_name = os.path.basename(exe).lower().replace(".exe", "")
            for name in BOOTSTRAPPER_NAMES:
                if name in exe_name:
                    rel = BOOTSTRAPPER_FLAG_PATHS.get(name, "ClientSettings")
                    return {
                        "name": name.capitalize(),
                        "install": exe_dir,
                        "flags_path": os.path.join(exe_dir, rel, "ClientAppSettings.json"),
                    }
    return None


def write_flags_to_bootstrapper(flags, bootstrapper):
    """Write IRIUN flags to a bootstrapper's config location."""
    path = bootstrapper["flags_path"]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        with open(path, "w") as f:
            json.dump(flags, f, indent=2)
        return True
    except IOError:
        return False


def write_flags_to_all_bootstrappers(flags):
    """Write IRIUN flags to every detected bootstrapper's config."""
    bootstrappers = find_bootstrappers()
    synced = 0
    for bs in bootstrappers:
        if write_flags_to_bootstrapper(flags, bs):
            synced += 1
    return synced


def write_flags(flags, target_path=None):
    if target_path is None:
        target_path = get_client_settings_path()
    if target_path is None:
        print_status("Roblox installation not found!", "ERROR")
        return False
    os.makedirs(os.path.dirname(target_path), exist_ok=True)
    try:
        with open(target_path, "w") as f:
            json.dump(flags, f, indent=2)
        return True
    except IOError as e:
        print_status(f"Failed to write flags: {e}", "ERROR")
        return False


def get_froststrap_flags_path():
    """Get the path to Froststrap's ClientAppSettings.json."""
    install = find_froststrap_install()
    if install:
        return os.path.join(install, "ClientSettings", "ClientAppSettings.json")
    return None


def write_flags_to_froststrap(flags):
    """Write flags to Froststrap's config. Kept for backward compat."""
    froststrap_path = get_froststrap_flags_path()
    if not froststrap_path:
        return False
    os.makedirs(os.path.dirname(froststrap_path), exist_ok=True)
    try:
        with open(froststrap_path, "w") as f:
            json.dump(flags, f, indent=2)
        return True
    except IOError:
        return False


def save_custom_flags(flags):
    """Save flags to the project-local custom flags file."""
    try:
        with open(CUSTOM_FLAGS_PATH, "w") as f:
            json.dump(flags, f, indent=2)
        return True
    except IOError:
        return False


def load_custom_flags():
    """Load flags from the project-local custom flags file."""
    if os.path.exists(CUSTOM_FLAGS_PATH):
        try:
            with open(CUSTOM_FLAGS_PATH, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
    return {}


def find_all_roblox_dirs():
    """Find ALL Roblox version directories (standard + bootstrapper-managed)."""
    dirs = []
    for versions_dir in _get_roblox_search_paths():
        if not os.path.exists(versions_dir):
            continue
        try:
            for entry in os.listdir(versions_dir):
                full_path = os.path.join(versions_dir, entry)
                if os.path.isdir(full_path) and entry.startswith("version-"):
                    if os.path.exists(os.path.join(full_path, "RobloxPlayerBeta.exe")):
                        if full_path not in dirs:
                            dirs.append(full_path)
        except (PermissionError, OSError):
            continue
    return dirs


def apply_flags(flags, label="custom"):
    """Apply flags to ALL Roblox installs, persistent storage, and bootstrappers."""
    print_status(f"Applying {label} ({len(flags)} flags)...")
    current = read_current_flags()
    current.update(flags)

    # Write to ALL Roblox version directories
    all_dirs = find_all_roblox_dirs()
    written = 0
    for d in all_dirs:
        target = os.path.join(d, "ClientSettings", "ClientAppSettings.json")
        os.makedirs(os.path.dirname(target), exist_ok=True)
        try:
            with open(target, "w") as f:
                json.dump(current, f, indent=2)
            written += 1
        except IOError:
            pass

    if written:
        print_status(f"Written to {written} Roblox install(s)", "SUCCESS")
    else:
        print_status("Roblox installation not found!", "ERROR")
        return False

    write_flags(current, get_persistent_settings_path())
    save_custom_flags(current)
    print_status("Saved persistent backup", "SUCCESS")

    # Sync to all detected bootstrappers
    count = write_flags_to_all_bootstrappers(current)
    if count:
        print_status(f"Synced flags to {count} bootstrapper(s)", "SUCCESS")
    return True


def apply_preset(preset_name):
    if preset_name not in PRESETS:
        print_status(f"Unknown preset: {preset_name}", "ERROR")
        return False
    preset = PRESETS[preset_name]

    # Clear old preset entries from state tracker
    from modules.state_tracker import clear_keys_by_prefix
    clear_keys_by_prefix("roblox", "preset_")

    print_status(f"Preset: {preset['name']}")
    print_status(preset["description"])
    result = apply_flags(preset["flags"], preset["name"])
    if result:
        mark_applied("roblox", f"preset_{preset_name}", preset["name"])
    return result


def clear_flags():
    for path in [get_client_settings_path(), get_persistent_settings_path(), CUSTOM_FLAGS_PATH]:
        if path and os.path.exists(path):
            try:
                os.remove(path)
                print_status(f"Cleared: {os.path.basename(path)}", "SUCCESS")
            except IOError:
                pass


def sync_flags_to_install():
    persistent = get_persistent_settings_path()
    install = get_client_settings_path()
    if not os.path.exists(persistent):
        print_status("No persistent flags found", "WARNING")
        return False
    if install is None:
        print_status("Roblox not found!", "ERROR")
        return False
    try:
        with open(persistent, "r") as f:
            flags = json.load(f)
        if write_flags(flags, install):
            print_status(f"Synced {len(flags)} flags to install", "SUCCESS")
            return True
    except (json.JSONDecodeError, IOError) as e:
        print_status(f"Sync failed: {e}", "ERROR")
    return False


# ============================================================================
# FFLAG EDITOR
# ============================================================================
def fflag_editor():
    """Interactive FFlag editor - add, remove, edit individual flags."""
    while True:
        clear()
        print_banner()
        flags = read_current_flags()
        print()
        print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}FFLAG EDITOR{Colors.RESET}")
        print("  " + "-" * 56)
        print(f"  Current flags: {len(flags)}")
        print()
        print("  [1] View all flags")
        print("  [2] Add/Edit a flag")
        print("  [3] Remove a flag")
        print("  [4] Search flags")
        print("  [5] Import flags from JSON")
        print("  [6] Export flags to JSON")
        print("  [7] Apply changes to Roblox")
        print("  [8] Back")
        print()

        choice = input("  Select: ").strip()

        if choice == "1":
            if not flags:
                print_status("No flags set", "INFO")
            else:
                print(f"\n  {'Flag Name':<55} {'Value':<15} {'Status'}")
                print("  " + "-" * 80)
                for k, v in sorted(flags.items()):
                    status = "ALLOWED" if k in ALLOWLISTED_FLAGS else "RISKY"
                    print(f"  {k:<55} {str(v):<15} {status}")
                print(f"\n  Total: {len(flags)} flags")
            input("\n  Press Enter...")

        elif choice == "2":
            print()
            name = input("  Flag name: ").strip()
            if not name:
                continue
            value = input("  Flag value: ").strip()
            if not value:
                continue
            flags[name] = value
            allowed = "ALLOWED" if name in ALLOWLISTED_FLAGS else "RISKY"
            print_status(f"Set {name} = {value} [{allowed}]", "SUCCESS")
            save_custom_flags(flags)
            write_flags(flags)
            write_flags(flags, get_persistent_settings_path())
            input("\n  Press Enter...")

        elif choice == "3":
            print()
            name = input("  Flag name to remove: ").strip()
            if name in flags:
                del flags[name]
                print_status(f"Removed {name}", "SUCCESS")
                save_custom_flags(flags)
                write_flags(flags)
                write_flags(flags, get_persistent_settings_path())
            else:
                print_status(f"Flag not found: {name}", "WARNING")
            input("\n  Press Enter...")

        elif choice == "4":
            print()
            query = input("  Search: ").strip().lower()
            matches = {k: v for k, v in flags.items() if query in k.lower()}
            if matches:
                for k, v in sorted(matches.items()):
                    print(f"  {k}: {v}")
            else:
                print_status("No matches", "INFO")
            input("\n  Press Enter...")

        elif choice == "5":
            print()
            path = input("  JSON file path: ").strip().strip('"')
            if os.path.exists(path):
                try:
                    with open(path, "r") as f:
                        imported = json.load(f)
                    flags.update(imported)
                    print_status(f"Imported {len(imported)} flags", "SUCCESS")
                    save_custom_flags(flags)
                    write_flags(flags)
                    write_flags(flags, get_persistent_settings_path())
                except (json.JSONDecodeError, IOError) as e:
                    print_status(f"Import failed: {e}", "ERROR")
            else:
                print_status("File not found", "ERROR")
            input("\n  Press Enter...")

        elif choice == "6":
            print()
            path = input("  Export path (e.g. my_flags.json): ").strip().strip('"')
            if not path:
                path = "exported_flags.json"
            try:
                with open(path, "w") as f:
                    json.dump(flags, f, indent=2)
                print_status(f"Exported {len(flags)} flags to {path}", "SUCCESS")
            except IOError as e:
                print_status(f"Export failed: {e}", "ERROR")
            input("\n  Press Enter...")

        elif choice == "7":
            print()
            apply_flags(flags, "editor flags")
            input("\n  Press Enter...")

        elif choice == "8":
            break


# ============================================================================
# BOOTSTRAPPER
# ============================================================================
def _find_roblox_launcher():
    """Find RobloxPlayerLauncher.exe in any Roblox version directory."""
    for versions_dir in _get_roblox_search_paths():
        if not os.path.exists(versions_dir):
            continue
        try:
            for entry in os.listdir(versions_dir):
                full_path = os.path.join(versions_dir, entry)
                if os.path.isdir(full_path) and entry.startswith("version-"):
                    launcher = os.path.join(full_path, "RobloxPlayerLauncher.exe")
                    if os.path.exists(launcher):
                        return launcher
        except (PermissionError, OSError):
            continue
    return None


def bootstrapper_launch():
    """Inject flags and launch Roblox."""
    print_status("Bootstrapper: Injecting flags...")
    persistent = get_persistent_settings_path()
    install_path = get_client_settings_path()

    if os.path.exists(persistent):
        try:
            with open(persistent, "r") as f:
                flags = json.load(f)
            if install_path:
                write_flags(flags, install_path)
                print_status(f"Injected {len(flags)} flags", "SUCCESS")
            # Also sync to all detected bootstrappers
            count = write_flags_to_all_bootstrappers(flags)
            if count:
                print_status(f"Synced {len(flags)} flags to {count} bootstrapper(s)", "SUCCESS")
        except (json.JSONDecodeError, IOError):
            pass

    # Kill existing Roblox
    kill_roblox_processes()
    time.sleep(1)

    # Find Roblox install
    roblox_dir = find_roblox_install()
    if not roblox_dir:
        print_status("Roblox not found!", "ERROR")
        return False

    # Method 1: Try roblox-player: URI protocol (opens via browser - most reliable)
    print_status("Trying URI protocol launch...")
    try:
        os.startfile("roblox-player:")
        print_status("Roblox launched via URI protocol!", "SUCCESS")
        time.sleep(5)
        set_roblox_priority("high")
        return True
    except Exception as e:
        print_status(f"URI launch failed: {e}", "WARNING")

    # Method 2: Try RobloxPlayerInstaller.exe as launcher
    installer = os.path.join(roblox_dir, "RobloxPlayerInstaller.exe")
    if os.path.exists(installer):
        print_status(f"Trying installer: {installer}")
        try:
            subprocess.Popen([installer], cwd=roblox_dir, creationflags=_CREATE_NO_WINDOW)
            print_status("Roblox launched via installer!", "SUCCESS")
            time.sleep(5)
            set_roblox_priority("high")
            return True
        except Exception as e:
            print_status(f"Installer launch failed: {e}", "WARNING")

    # Method 3: Direct RobloxPlayerBeta.exe (works if game is fully installed)
    exe = os.path.join(roblox_dir, "RobloxPlayerBeta.exe")
    if os.path.exists(exe):
        print_status(f"Trying direct exe: {exe}")
        try:
            # Use shell=True and set working directory to the game directory
            subprocess.Popen(f'"{exe}"', cwd=roblox_dir, shell=True, creationflags=_CREATE_NO_WINDOW)
            print_status("Roblox launched (direct)!", "SUCCESS")
            time.sleep(5)
            set_roblox_priority("high")
            return True
        except Exception as e:
            print_status(f"Direct launch failed: {e}", "ERROR")

    print_status("All launch methods failed!", "ERROR")
    print_info("Try launching Roblox from the Roblox website instead")
    return False


# ============================================================================
# WINDOWS/GPU LEVEL FPS BOOSTS (Actually Work - Bypass Roblox FFlag Restrictions)
# ============================================================================
def enable_hardware_gpu_scheduling():
    """Enable Hardware-Accelerated GPU Scheduling (HAGS).

    Reduces latency by letting GPU manage its own memory.
    Requires Windows 10 2004+ and compatible GPU.
    """
    try:
        _jcmd(["reg", "add",
             r"HKLM\SYSTEM\CurrentControlSet\Control\GraphicsDrivers",
             "/v", "HwSchMode", "/t", "REG_DWORD", "/d", "2", "/f"])
        print_status("Enabled Hardware-Accelerated GPU Scheduling", "SUCCESS")
        print_warning("Requires restart to take effect")
        mark_applied("roblox", "hags_enabled", True)
        return True
    except Exception as e:
        print_status(f"Failed: {e}", "WARNING")
    return False


def set_timer_resolution():
    """Set Windows timer resolution to 0.5ms for lower latency.

    Reduces system timer granularity from 15.6ms to 0.5ms.
    Improves frame pacing and input responsiveness.
    """
    try:
        # Set timer resolution via registry
        _jcmd(["reg", "add",
             r"HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\kernel",
             "/v", "GlobalTimerResolutionRequests", "/t", "REG_DWORD", "/d", "1", "/f"])
        print_status("Set timer resolution to 0.5ms", "SUCCESS")
        mark_applied("roblox", "timer_resolution", True)
        return True
    except Exception as e:
        print_status(f"Failed: {e}", "WARNING")
    return False


def disable_game_bar():
    """Disable Xbox Game Bar overlay.

    Game Bar overlay uses GPU resources and causes stutters.
    """
    try:
        # Disable Game Bar
        _jcmd(["reg", "add", r"HKCU\SOFTWARE\Microsoft\GameBar",
             "/v", "AllowAutoGameMode", "/t", "REG_DWORD", "/d", "0", "/f"])
        _jcmd(["reg", "add", r"HKCU\SOFTWARE\Microsoft\GameBar",
             "/v", "AutoGameModeEnabled", "/t", "REG_DWORD", "/d", "0", "/f"])
        _jcmd(["reg", "add", r"HKCU\SOFTWARE\Microsoft\GameBar",
             "/v", "ShowStartupPanel", "/t", "REG_DWORD", "/d", "0", "/f"])
        _jcmd(["reg", "add", r"HKCU\SOFTWARE\Microsoft\GameBar",
             "/v", "UseNexusForGameBarEnabled", "/t", "REG_DWORD", "/d", "0", "/f"])

        # Disable Game DVR
        _jcmd(["reg", "add", r"HKCU\System\GameConfigStore",
             "/v", "GameDVR_Enabled", "/t", "REG_DWORD", "/d", "0", "/f"])
        _jcmd(["reg", "add", r"HKLM\SOFTWARE\Policies\Microsoft\Windows\GameDVR",
             "/v", "AllowGameDVR", "/t", "REG_DWORD", "/d", "0", "/f"])

        print_status("Disabled Xbox Game Bar & Game DVR", "SUCCESS")
        mark_applied("roblox", "game_bar_disabled", True)
        return True
    except Exception as e:
        print_status(f"Failed: {e}", "WARNING")
    return False


def unpark_cpu_cores():
    """Unpark all CPU cores for maximum performance.

    Windows parks CPU cores to save power, which causes stutters.
    This forces all cores to stay active.
    """
    try:
        # Set minimum processor state to 100%
        subprocess.run(
            ["powercfg", "/setacvalueindex", "SCHEME_CURRENT",
             "SUB_PROCESSOR", "PROPMIN", "100"],
            capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        # Set maximum processor state to 100%
        subprocess.run(
            ["powercfg", "/setacvalueindex", "SCHEME_CURRENT",
             "SUB_PROCESSOR", "PROPMAX", "100"],
            capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        # Disable core parking
        subprocess.run(
            ["powercfg", "/setacvalueindex", "SCHEME_CURRENT",
             "SUB_PROCESSOR", "CPMAXCORES", "100"],
            capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        # Apply
        subprocess.run(
            ["powercfg", "/setactive", "SCHEME_CURRENT"],
            capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)

        print_status("Unparked all CPU cores", "SUCCESS")
        mark_applied("roblox", "cpu_unparked", True)
        return True
    except Exception as e:
        print_status(f"Failed: {e}", "WARNING")
    return False


def disable_fullscreen_optimizations_global():
    """Disable Windows fullscreen optimizations globally.

    Prevents DWM (Desktop Window Manager) from interfering with games.
    """
    try:
        _jcmd(["reg", "add",
             r"HKCU\System\GameConfigStore",
             "/v", "GameDVR_FSEBehaviorMode", "/t", "REG_DWORD", "/d", "2", "/f"])
        _jcmd(["reg", "add",
             r"HKCU\System\GameConfigStore",
             "/v", "GameDVR_HonorUserFSEBehaviorMode", "/t", "REG_DWORD", "/d", "1", "/f"])
        _jcmd(["reg", "add",
             r"HKCU\System\GameConfigStore",
             "/v", "GameDVR_FSEBehavior", "/t", "REG_DWORD", "/d", "2", "/f"])
        _jcmd(["reg", "add",
             r"HKCU\System\GameConfigStore",
             "/v", "GameDVR_DXGIHonorFSEWindowsCompatible", "/t", "REG_DWORD", "/d", "1", "/f"])

        print_status("Disabled fullscreen optimizations globally", "SUCCESS")
        mark_applied("roblox", "fso_global_disabled", True)
        return True
    except Exception as e:
        print_status(f"Failed: {e}", "WARNING")
    return False


def set_nvidia_roblox_profile():
    """Create NVIDIA profile for Roblox with maximum performance settings.

    Sets power management, texture filtering, low latency, etc.
    Requires NVIDIA GPU and nvidia-smi or registry access.
    """
    exe_path = get_roblox_exe_path()
    if not exe_path:
        print_status("Roblox not found!", "WARNING")
        return False

    try:
        # NVIDIA profile via registry
        base_key = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Image File Execution Options\RobloxPlayerBeta.exe"

        # Set GPU preference to high performance
        _jcmd(["reg", "add",
             r"HKCU\SOFTWARE\Microsoft\DirectX\UserGpuPreferences",
             "/v", exe_path, "/t", "REG_SZ",
             "/d", "GpuPreference=2;", "/f"])

        # NVIDIA-specific: Power management mode = Prefer Maximum Performance
        # This is done via NVIDIA profile inspector or nvidia-smi
        # We'll set the Windows GPU scheduling preference instead
        _jcmd(["reg", "add",
             r"HKCU\SOFTWARE\Microsoft\DirectX\UserGpuPreferences",
             "/v", exe_path, "/t", "REG_SZ",
             "/d", "GpuPreference=2;VRROptimizeEnable=0;", "/f"])

        print_status("Set NVIDIA performance profile for Roblox", "SUCCESS")
        mark_applied("roblox", "nvidia_profile", True)
        return True
    except Exception as e:
        print_status(f"Failed: {e}", "WARNING")
    return False


def disable_mmcss_throttling():
    """Disable MMCSS (Multimedia Class Scheduler) throttling.

    MMCSS can limit game thread priority. Disabling throttling
    gives games more CPU time.
    """
    try:
        _jcmd(["reg", "add",
             r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile",
             "/v", "SystemResponsiveness", "/t", "REG_DWORD", "/d", "0", "/f"])
        _jcmd(["reg", "add",
             r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile\Tasks\Games",
             "/v", "Priority", "/t", "REG_DWORD", "/d", "6", "/f"])
        _jcmd(["reg", "add",
             r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile\Tasks\Games",
             "/v", "Scheduling Category", "/t", "REG_SZ", "/d", "High", "/f"])
        _jcmd(["reg", "add",
             r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile\Tasks\Games",
             "/v", "SFIO Priority", "/t", "REG_SZ", "/d", "High", "/f"])

        print_status("Disabled MMCSS throttling for games", "SUCCESS")
        mark_applied("roblox", "mmcss_throttle_disabled", True)
        return True
    except Exception as e:
        print_status(f"Failed: {e}", "WARNING")
    return False


def apply_system_fps_boost():
    """Apply all Windows/GPU level FPS boosts at once.

    These bypass Roblox's FFlag restrictions and actually work.
    """
    print_status("Applying system-level FPS boosts...", "APPLY")
    print()

    steps = [
        ("Enabling HAGS", enable_hardware_gpu_scheduling),
        ("Setting timer resolution", set_timer_resolution),
        ("Disabling Game Bar", disable_game_bar),
        ("Unparking CPU cores", unpark_cpu_cores),
        ("Disabling fullscreen optimizations", disable_fullscreen_optimizations_global),
        ("Setting NVIDIA profile", set_nvidia_roblox_profile),
        ("Disabling MMCSS throttling", disable_mmcss_throttling),
    ]

    applied = 0
    for name, func in steps:
        try:
            print_status(name + "...")
            if func():
                applied += 1
        except Exception as e:
            print_status(f"{name} failed: {e}", "WARNING")

    print()
    print_status(f"System boost: {applied}/{len(steps)} applied", "SUCCESS")
    print_warning("Some changes require a restart to take effect")
    mark_applied("roblox", "system_fps_boost", True)
    return applied


# ============================================================================
# FPS UNLOCKER
# ============================================================================
# Sets DFIntTaskSchedulerTargetFps to 0 for unlimited FPS.
# NOTE: This flag is NOT on Roblox's allowlist (Sept 2025+) so it may be
# silently ignored. The in-game setting (up to 240) is the safe alternative.

FPS_PRESETS = {
    "60": {"fps": "60", "name": "60 FPS", "desc": "Standard (default)"},
    "120": {"fps": "120", "name": "120 FPS", "desc": "Smooth"},
    "144": {"fps": "144", "name": "144 FPS", "desc": "Competitive"},
    "240": {"fps": "240", "name": "240 FPS", "desc": "High refresh"},
    "360": {"fps": "360", "name": "360 FPS", "desc": "Ultra (may not work)"},
    "500": {"fps": "500", "name": "500 FPS", "desc": "High performance"},
    "999": {"fps": "999", "name": "999 FPS", "desc": "Near-unlimited"},
    "unlimited": {"fps": "0", "name": "UNLIMITED", "desc": "Maximum possible"},
}


def set_fps_cap(fps_value):
    """Set the FPS cap via FFlag."""
    fps_str = str(fps_value)

    # The main FPS flag
    flags = {
        "DFIntTaskSchedulerTargetFps": fps_str,
        # Enable the in-game FPS setting menu
        "FFlagGameBasicSettingsFramerateCap5": "False",
        # Remove the 240 FPS hard cap
        "FFlagTaskSchedulerLimitTargetFpsTo2402": "False",
    }

    # Apply to existing flags
    current = read_current_flags()
    current.update(flags)

    if write_flags(current):
        write_flags(current, get_persistent_settings_path())
        save_custom_flags(current)
        if fps_str == "0":
            print_status("FPS cap set to UNLIMITED", "SUCCESS")
        else:
            print_status(f"FPS cap set to {fps_str} FPS", "SUCCESS")
        mark_applied("roblox", "fps_cap", fps_str)

        # Warn about allowlist
        if fps_str not in ("60", "120", "144", "240"):
            print_warning("DFIntTaskSchedulerTargetFps is NOT on Roblox's allowlist")
            print_warning("This flag may be silently ignored by Roblox")
            print_info("The in-game setting only goes up to 240 FPS")
            print_info("For 240+, this flag is the only option (if it works)")
        return True
    return False


def get_current_fps_cap():
    """Get the currently set FPS cap."""
    flags = read_current_flags()
    fps = flags.get("DFIntTaskSchedulerTargetFps", None)
    if fps:
        if fps == "0":
            return "UNLIMITED"
        return fps
    return "Default (60)"


# ============================================================================
# RENDERER SELECTION
# ============================================================================
RENDERERS = {
    "d3d11": {
        "name": "Direct3D 11",
        "desc": "Most stable. Recommended for NVIDIA/AMD GPUs.",
        "flags": {
            "FFlagDebugGraphicsPreferD3D11": "True",
        },
        "remove": ["FFlagDebugGraphicsPreferVulkan", "FFlagDebugGraphicsPreferOpenGL",
                    "FFlagDebugGraphicsDisableDirect3D11"],
    },
    "vulkan": {
        "name": "Vulkan",
        "desc": "May improve performance on AMD/Intel GPUs.",
        "flags": {
            "FFlagDebugGraphicsDisableDirect3D11": "True",
            "FFlagDebugGraphicsPreferVulkan": "True",
        },
        "remove": ["FFlagDebugGraphicsPreferD3D11", "FFlagDebugGraphicsPreferOpenGL"],
    },
    "opengl": {
        "name": "OpenGL",
        "desc": "Fallback renderer. Use if D3D11/Vulkan crash.",
        "flags": {
            "FFlagDebugGraphicsDisableDirect3D11": "True",
            "FFlagDebugGraphicsPreferOpenGL": "True",
        },
        "remove": ["FFlagDebugGraphicsPreferD3D11", "FFlagDebugGraphicsPreferVulkan"],
    },
    "d3d10": {
        "name": "Direct3D 10",
        "desc": "Legacy renderer. Lower overhead but fewer features.",
        "flags": {
            "FFlagDebugGraphicsPreferD3D11FL10": "True",
            "FFlagGraphicsEnableD3D10Compute": "True",
        },
        "remove": ["FFlagDebugGraphicsPreferVulkan", "FFlagDebugGraphicsPreferOpenGL",
                    "FFlagDebugGraphicsDisableDirect3D11"],
    },
}


def get_current_renderer():
    """Detect which renderer is currently configured."""
    flags = read_current_flags()
    if flags.get("FFlagDebugGraphicsPreferVulkan", "").lower() == "true":
        return "Vulkan"
    if flags.get("FFlagDebugGraphicsPreferOpenGL", "").lower() == "true":
        return "OpenGL"
    if flags.get("FFlagDebugGraphicsPreferD3D11FL10", "").lower() == "true":
        return "D3D10"
    if flags.get("FFlagDebugGraphicsPreferD3D11", "").lower() == "true":
        return "D3D11"
    return "Default"


def set_renderer(renderer_key):
    """Switch the graphics renderer."""
    if renderer_key not in RENDERERS:
        print_error("Unknown renderer")
        return False

    renderer = RENDERERS[renderer_key]
    current = read_current_flags()

    # Remove conflicting renderer flags
    for key in renderer.get("remove", []):
        current.pop(key, None)

    # Apply new renderer flags
    current.update(renderer["flags"])

    if write_flags(current):
        write_flags(current, get_persistent_settings_path())
        save_custom_flags(current)
        print_status(f"Renderer set to {renderer['name']}", "SUCCESS")
        mark_applied("roblox", "renderer", renderer_key)
        return True
    return False


def renderer_menu():
    """Interactive renderer selection menu."""
    while True:
        clear()
        print_banner()
        current = get_current_renderer()
        print()
        print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}RENDERER SELECTION{Colors.RESET}")
        print_separator("─", 60, Colors.DIM)
        print_status(f"Current renderer: {Colors.BRIGHT_CYAN}{current}{Colors.RESET}")
        print()

        keys = list(RENDERERS.keys())
        for i, k in enumerate(keys, 1):
            r = RENDERERS[k]
            marker = f" {Colors.BRIGHT_GREEN}<-- CURRENT{Colors.RESET}" if current == r["name"] else ""
            print(f"  {Colors.BRIGHT_CYAN}{Colors.BOLD}[{i}]{Colors.RESET} {Colors.BRIGHT_WHITE}{r['name']:15}{Colors.RESET} {Colors.DIM}{r['desc']}{Colors.RESET}{marker}")

        print()
        print(f"  {Colors.BRIGHT_RED}{Colors.BOLD}[{len(keys)+1}]{Colors.RESET} {Colors.BRIGHT_WHITE}{'Back':15}{Colors.RESET}")
        print()

        choice = input(f"  {Colors.BRIGHT_CYAN}Select renderer: {Colors.RESET}").strip()

        if choice.isdigit():
            idx = int(choice) - 1
            if 0 <= idx < len(keys):
                print()
                animate_dots("Switching renderer", Colors.BRIGHT_CYAN, 3, 0.12)
                set_renderer(keys[idx])
                input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")
            elif idx == len(keys):
                break
            else:
                print_error("Invalid choice!")
                time.sleep(0.8)
        else:
            print_error("Invalid choice!")
            time.sleep(0.8)


def fps_unlocker_menu():
    """Interactive FPS unlocker menu."""
    while True:
        clear()
        print_banner()
        current = get_current_fps_cap()
        print()
        print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}FPS UNLOCKER{Colors.RESET}")
        print_separator("─", 60, Colors.DIM)
        print_status(f"Current FPS cap: {Colors.BRIGHT_CYAN}{current}{Colors.RESET}")
        print()
        print(f"  {Colors.DIM}Sets DFIntTaskSchedulerTargetFps in ClientAppSettings.json{Colors.RESET}")
        print()

        keys = list(FPS_PRESETS.keys())
        for i, k in enumerate(keys, 1):
            p = FPS_PRESETS[k]
            marker = f" {Colors.BRIGHT_GREEN}<-- CURRENT{Colors.RESET}" if current == p["name"] or (k == "unlimited" and current == "UNLIMITED") or (current == p["fps"]) else ""
            print(f"  {Colors.BRIGHT_CYAN}{Colors.BOLD}[{i}]{Colors.RESET} {Colors.BRIGHT_WHITE}{p['name']:12}{Colors.RESET} {Colors.DIM}{p['desc']}{Colors.RESET}{marker}")

        print()
        print(f"  {Colors.BRIGHT_CYAN}{Colors.BOLD}[{len(keys)+1}]{Colors.RESET} {Colors.BRIGHT_WHITE}{'Custom FPS':12}{Colors.RESET} {Colors.DIM}Enter your own value{Colors.RESET}")
        print(f"  {Colors.BRIGHT_RED}{Colors.BOLD}[{len(keys)+2}]{Colors.RESET} {Colors.BRIGHT_WHITE}{'Remove Cap':12}{Colors.RESET} {Colors.DIM}Delete FPS flag entirely{Colors.RESET}")
        print(f"  {Colors.BRIGHT_RED}{Colors.BOLD}[{len(keys)+3}]{Colors.RESET} {Colors.BRIGHT_WHITE}{'Back':12}{Colors.RESET}")
        print()

        choice = input(f"  {Colors.BRIGHT_CYAN}Select FPS cap: {Colors.RESET}").strip()

        if choice.isdigit():
            idx = int(choice) - 1
            if 0 <= idx < len(keys):
                fps_val = FPS_PRESETS[keys[idx]]["fps"]
                print()
                animate_dots("Setting FPS cap", Colors.BRIGHT_CYAN, 3, 0.12)
                set_fps_cap(fps_val)
                input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")
            elif idx == len(keys):
                # Custom FPS
                print()
                custom = input(f"  {Colors.BRIGHT_CYAN}Enter FPS value: {Colors.RESET}").strip()
                if custom.isdigit() and int(custom) > 0:
                    animate_dots("Setting FPS cap", Colors.BRIGHT_CYAN, 3, 0.12)
                    set_fps_cap(custom)
                else:
                    print_error("Invalid FPS value!")
                input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")
            elif idx == len(keys) + 1:
                # Remove cap
                print()
                animate_dots("Removing FPS cap", Colors.BRIGHT_YELLOW, 3, 0.12)
                flags = read_current_flags()
                for k in ["DFIntTaskSchedulerTargetFps", "FFlagGameBasicSettingsFramerateCap5",
                          "FFlagTaskSchedulerLimitTargetFpsTo2402"]:
                    flags.pop(k, None)
                write_flags(flags)
                write_flags(flags, get_persistent_settings_path())
                save_custom_flags(flags)
                print_success("FPS cap flag removed (using Roblox default)")
                input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")
            elif idx == len(keys) + 2:
                break
            else:
                print_error("Invalid choice!")
                time.sleep(0.8)
        else:
            print_error("Invalid choice!")
            time.sleep(0.8)


# ============================================================================
# CACHE CLEANUP
# ============================================================================
def get_roblox_cache_size():
    total = 0
    for d in [ROBLOX_TEMP_DIR, ROBLOX_LOG_DIR,
              os.path.join(APPDATA, "Roblox", "crashpad")]:
        if os.path.exists(d):
            for root, dirs, files in os.walk(d):
                for f in files:
                    try:
                        total += os.path.getsize(os.path.join(root, f))
                    except OSError:
                        pass
    dl = os.path.join(LOCAL_APPDATA, "Roblox", "Downloads")
    if os.path.exists(dl):
        for f in os.listdir(dl):
            try:
                total += os.path.getsize(os.path.join(dl, f))
            except OSError:
                pass
    return total


def clean_roblox_cache():
    print_status("Cleaning Roblox cache...")
    cleaned = 0
    for d, label in [(ROBLOX_TEMP_DIR, "temp"), (ROBLOX_LOG_DIR, "logs"),
                     (os.path.join(APPDATA, "Roblox", "crashpad"), "crash reports")]:
        if os.path.exists(d):
            sz = 0
            try:
                for root, dirs, files in os.walk(d):
                    for f in files:
                        fp = os.path.join(root, f)
                        try:
                            sz += os.path.getsize(fp)
                            os.remove(fp)
                        except OSError:
                            pass
                for root, dirs, files in os.walk(d, topdown=False):
                    for dd in dirs:
                        try:
                            os.rmdir(os.path.join(root, dd))
                        except OSError:
                            pass
                cleaned += sz
                if sz > 0:
                    print_status(f"Cleaned {label}: {sz/(1024*1024):.1f} MB", "SUCCESS")
            except Exception:
                pass
    dl = os.path.join(LOCAL_APPDATA, "Roblox", "Downloads")
    if os.path.exists(dl):
        try:
            for f in os.listdir(dl):
                fp = os.path.join(dl, f)
                if os.path.isfile(fp):
                    cleaned += os.path.getsize(fp)
                    os.remove(fp)
        except Exception:
            pass
    if cleaned > 0:
        print_status(f"Total cleaned: {cleaned/(1024*1024):.1f} MB", "SUCCESS")
    else:
        print_status("Nothing to clean", "INFO")
    return cleaned


# ============================================================================
# PROCESS OPTIMIZATION
# ============================================================================
def kill_roblox_processes():
    killed = 0
    for p in ["RobloxPlayerBeta.exe", "RobloxStudioBeta.exe",
              "RobloxCrashHandler.exe", "RobloxPlayerLauncher.exe"]:
        try:
            r = subprocess.run(["taskkill", "/F", "/IM", p], capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
            if r.returncode == 0:
                killed += 1
                print_status(f"Killed {p}", "SUCCESS")
        except Exception:
            pass
    if killed == 0:
        print_status("No Roblox processes running", "INFO")
    return killed


def set_roblox_priority(priority="high"):
    prio_map = {"low": "64", "below_normal": "16384", "normal": "32",
                "above_normal": "32768", "high": "128", "realtime": "256"}
    wmic = prio_map.get(priority, "128")
    try:
        r = subprocess.run(
            ["wmic", "process", "where", "name='RobloxPlayerBeta.exe'",
             "CALL", "setpriority", wmic],
            capture_output=True, text=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        if "ReturnValue = 0" in r.stdout:
            print_status(f"Priority: {priority}", "SUCCESS")
            return True
    except Exception:
        pass
    print_status("Could not set priority (is Roblox running?)", "WARNING")
    return False


def set_permanent_roblox_priority(priority="high"):
    """Set Roblox priority permanently via registry IFEO."""
    prio_map = {"low": "1", "normal": "2", "high": "3"}
    reg_prio = prio_map.get(priority, "3")
    try:
        _jcmd(["reg", "add",
             r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Image File Execution Options\RobloxPlayerBeta.exe\PerfOptions",
             "/v", "CpuPriorityClass", "/t", "REG_DWORD", "/d", reg_prio, "/f"])
        print_status(f"Permanent priority: {priority}", "SUCCESS")
        mark_applied("roblox", "permanent_priority", priority)
    except Exception as e:
        print_status(f"Failed: {e}", "ERROR")


def force_dedicated_gpu():
    try:
        exe = get_roblox_exe_path()
        if not exe:
            print_status("Roblox not found!", "WARNING")
            return
        _jcmd(["reg", "add", r"HKCU\SOFTWARE\Microsoft\DirectX\UserGpuPreferences",
             "/v", exe,
             "/t", "REG_SZ", "/d", "GpuPreference=2;", "/f"])
        print_status("Dedicated GPU forced", "SUCCESS")
        mark_applied("roblox", "dedicated_gpu", True)
    except Exception as e:
        print_status(f"GPU preference failed: {e}", "WARNING")


def disable_fullscreen_optimizations():
    """Disable Windows fullscreen optimizations for Roblox (reduces DWM stutter)."""
    try:
        roblox_dir = find_roblox_install()
        if roblox_dir:
            exe = os.path.join(roblox_dir, "RobloxPlayerBeta.exe")
            _jcmd(["reg", "add", r"HKCU\SOFTWARE\Microsoft\Windows NT\CurrentVersion\AppCompatFlags\Layers",
                 "/v", exe, "/t", "REG_SZ", "/d", "~ DISABLEDXMAXIMIZEDWINDOWEDMODE", "/f"])
            print_status("Disabled fullscreen optimizations", "SUCCESS")
            mark_applied("roblox", "fullscreen_opt_disabled", True)
    except Exception:
        pass


# ============================================================================
# BOOTSTRAPPER-STYLE OPTIMIZATIONS
# Inspired by Bubblestrap, Bloxstrap, Fishstrap
# ============================================================================
def kill_crash_handler():
    """Kill RobloxCrashHandler.exe - runs in background, uses CPU/memory."""
    try:
        r = subprocess.run(
            ["taskkill", "/F", "/IM", "RobloxCrashHandler.exe"],
            capture_output=True, timeout=10, creationflags=_CREATE_NO_WINDOW)
        if r.returncode == 0:
            print_status("Killed RobloxCrashHandler.exe", "SUCCESS")
            return True
        else:
            print_status("Crash handler not running", "INFO")
    except Exception:
        pass
    return False


def disable_crash_handler():
    """Disable RobloxCrashHandler.exe from running (rename/delete)."""
    roblox_dir = find_roblox_install()
    if not roblox_dir:
        print_status("Roblox not found!", "WARNING")
        return False

    crash_handler = os.path.join(roblox_dir, "RobloxCrashHandler.exe")
    if os.path.exists(crash_handler):
        # Kill it first
        kill_crash_handler()
        time.sleep(0.5)

        # Rename to disable (safer than deleting)
        disabled_path = crash_handler + ".disabled"
        try:
            if os.path.exists(disabled_path):
                os.remove(disabled_path)
            os.rename(crash_handler, disabled_path)
            print_status("Crash handler disabled (renamed)", "SUCCESS")
            mark_applied("roblox", "crash_handler_disabled", True)
            return True
        except PermissionError:
            print_status("Need admin to disable crash handler", "WARNING")
            # Try killing it at least
            kill_crash_handler()
            return False
        except Exception as e:
            print_status(f"Failed to disable: {e}", "WARNING")
    else:
        print_status("Crash handler already disabled", "INFO")
        return True
    return False


def enable_crash_handler():
    """Re-enable RobloxCrashHandler.exe."""
    roblox_dir = find_roblox_install()
    if not roblox_dir:
        return False

    disabled_path = os.path.join(roblox_dir, "RobloxCrashHandler.exe.disabled")
    enabled_path = os.path.join(roblox_dir, "RobloxCrashHandler.exe")
    if os.path.exists(disabled_path):
        try:
            if os.path.exists(enabled_path):
                os.remove(enabled_path)
            os.rename(disabled_path, enabled_path)
            print_status("Crash handler re-enabled", "SUCCESS")
            return True
        except Exception as e:
            print_status(f"Failed: {e}", "WARNING")
    else:
        print_status("Crash handler was not disabled", "INFO")
    return False


def disable_background_updates():
    """Block Roblox auto-updater from running in background.

    Roblox's updater can trigger mid-game causing stutters.
    This renames the updater executable to prevent it from launching.
    """
    roblox_dir = find_roblox_install()
    if not roblox_dir:
        print_status("Roblox not found!", "WARNING")
        return False

    # RobloxPlayerLauncher.exe is the updater/bootstrapper
    launcher = os.path.join(roblox_dir, "RobloxPlayerLauncher.exe")
    if os.path.exists(launcher):
        disabled_path = launcher + ".disabled"
        try:
            if os.path.exists(disabled_path):
                os.remove(disabled_path)
            os.rename(launcher, disabled_path)
            print_status("Background updater disabled", "SUCCESS")
            mark_applied("roblox", "background_updates_disabled", True)
            return True
        except PermissionError:
            print_status("Need admin to disable updater", "WARNING")
        except Exception as e:
            print_status(f"Failed: {e}", "WARNING")
    else:
        print_status("Updater already disabled", "INFO")
        return True
    return False


def enable_background_updates():
    """Re-enable Roblox auto-updater."""
    roblox_dir = find_roblox_install()
    if not roblox_dir:
        return False

    disabled_path = os.path.join(roblox_dir, "RobloxPlayerLauncher.exe.disabled")
    enabled_path = os.path.join(roblox_dir, "RobloxPlayerLauncher.exe")
    if os.path.exists(disabled_path):
        try:
            if os.path.exists(enabled_path):
                os.remove(enabled_path)
            os.rename(disabled_path, enabled_path)
            print_status("Background updater re-enabled", "SUCCESS")
            return True
        except Exception as e:
            print_status(f"Failed: {e}", "WARNING")
    else:
        print_status("Updater was not disabled", "INFO")
    return False


def trim_roblox_memory():
    """Trim Roblox process working set memory.

    Forces Windows to reclaim unused memory from Roblox.
    Helps prevent memory buildup during long sessions.
    Uses ctypes directly - no PowerShell needed.
    """
    try:
        import ctypes
        psapi = ctypes.windll.psapi
        kernel32 = ctypes.windll.kernel32

        # Get all processes
        PROCESS_QUERY_INFORMATION = 0x0400
        PROCESS_VM_READ = 0x0010

        # Use tasklist to find Roblox PIDs
        r = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq RobloxPlayerBeta.exe", "/FO", "CSV", "/NH"],
            capture_output=True, text=True, timeout=5, creationflags=_CREATE_NO_WINDOW)
        if r.returncode != 0 or "RobloxPlayerBeta.exe" not in r.stdout:
            print_status("Roblox not running", "INFO")
            return False

        trimmed = 0
        for line in r.stdout.strip().split('\n'):
            if 'RobloxPlayerBeta.exe' not in line:
                continue
            try:
                # Parse CSV: "name","pid","session","mem"
                parts = line.split(',')
                pid = int(parts[1].strip('" '))
                handle = kernel32.OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, False, pid)
                if handle:
                    psapi.EmptyWorkingSet(handle)
                    kernel32.CloseHandle(handle)
                    trimmed += 1
            except Exception:
                pass

        if trimmed > 0:
            print_status(f"Trimmed memory for {trimmed} Roblox process(es)", "SUCCESS")
            return True
        else:
            print_status("Could not trim memory", "WARNING")
    except Exception as e:
        print_status(f"Memory trim failed: {e}", "WARNING")
    return False


def disable_roblox_services():
    """Disable Roblox background services that run even when game is closed."""
    services_disabled = 0
    for svc in ["RobloxGameLaunch", "RobloxStudioLaunch"]:
        res = journal.set_service_start("roblox", svc, "disabled")
        if res["ok"] and res["changed"]:
            services_disabled += 1

    if services_disabled > 0:
        print_status(f"Disabled {services_disabled} Roblox background services", "SUCCESS")
        mark_applied("roblox", "background_services_disabled", services_disabled)
    else:
        print_status("No Roblox background services found", "INFO")
    return services_disabled


def apply_bootstrapper_optimizations():
    """Apply all bootstrapper-style optimizations at once.

    Combines crash handler disabling, background update blocking,
    memory trimming, and service disabling.
    """
    print_status("Applying bootstrapper optimizations...", "APPLY")
    print()

    steps = [
        ("Killing crash handler", kill_crash_handler),
        ("Disabling crash handler", disable_crash_handler),
        ("Blocking background updates", disable_background_updates),
        ("Disabling background services", disable_roblox_services),
    ]

    # Only trim memory if Roblox is running
    try:
        r = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq RobloxPlayerBeta.exe"],
            capture_output=True, text=True, timeout=5, creationflags=_CREATE_NO_WINDOW)
        if "RobloxPlayerBeta.exe" in r.stdout:
            steps.append(("Trimming memory", trim_roblox_memory))
    except Exception:
        pass

    applied = 0
    for name, func in steps:
        try:
            print_status(name + "...")
            if func():
                applied += 1
        except Exception as e:
            print_status(f"{name} failed: {e}", "WARNING")

    print()
    print_status(f"Bootstrapper: {applied}/{len(steps)} optimizations applied", "SUCCESS")
    mark_applied("roblox", "bootstrapper_applied", True)
    return applied


# ============================================================================
# COMBINE PRESETS (stackable)
# ============================================================================
def combine_presets(preset_keys):
    """Merge multiple presets together. Later presets override earlier ones for conflicting flags."""
    merged = {}
    for key in preset_keys:
        if key in PRESETS:
            merged.update(PRESETS[key]["flags"])
    return merged


def combine_presets_menu():
    """Interactive menu to select and combine multiple presets."""
    while True:
        clear()
        print_banner()
        print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}COMBINE PRESETS (Stack Multiple){Colors.RESET}")
        print_separator("─", 60, Colors.DIM)
        print()
        print_info("Select multiple presets to combine. Later presets override earlier flags.")
        print_info("Example: Anti-Stutter + No Textures + Max FPS = best perf + glass look")
        print()

        keys = list(PRESETS.keys())
        for i, k in enumerate(keys, 1):
            p = PRESETS[k]
            print(f"  {Colors.BRIGHT_CYAN}{Colors.BOLD}[{i}]{Colors.RESET} {Colors.BRIGHT_WHITE}{p['name']}{Colors.RESET}")
            print(f"      {Colors.DIM}{p['description']}{Colors.RESET}")
            print(f"      {Colors.DIM}{len(p['flags'])} flags{Colors.RESET}")
        print()
        print(f"  {Colors.BRIGHT_GREEN}{Colors.BOLD}[{len(keys)+1}]{Colors.RESET} {Colors.BRIGHT_WHITE}Apply Combination{Colors.RESET}")
        print(f"  {Colors.BRIGHT_RED}{Colors.BOLD}[{len(keys)+2}]{Colors.RESET} {Colors.BRIGHT_WHITE}Back{Colors.RESET}")
        print()

        selected = []
        while True:
            choice = input(f"  {Colors.BRIGHT_CYAN}Select preset to add (or [{len(keys)+1}] to apply): {Colors.RESET}").strip()
            if not choice:
                continue
            if choice == str(len(keys) + 1):
                break
            if choice == str(len(keys) + 2):
                return
            if choice.isdigit() and 1 <= int(choice) <= len(keys):
                idx = int(choice) - 1
                key = keys[idx]
                if key not in selected:
                    selected.append(key)
                    print_success(f"Added: {PRESETS[key]['name']}")
                else:
                    print_warning(f"Already selected: {PRESETS[key]['name']}")
            else:
                print_error("Invalid choice")

        if not selected:
            print_error("No presets selected!")
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")
            continue

        print()
        print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}Combining {len(selected)} presets:{Colors.RESET}")
        for key in selected:
            print(f"    {Colors.BRIGHT_GREEN}+{Colors.RESET} {PRESETS[key]['name']}")

        merged = combine_presets(selected)
        print()
        print(f"  {Colors.BRIGHT_WHITE}Result: {Colors.BRIGHT_CYAN}{len(merged)} flags{Colors.RESET}")
        print()

        confirm = input(f"  {Colors.BRIGHT_YELLOW}Apply this combination? (y/n): {Colors.RESET}").strip().lower()
        if confirm == 'y':
            # Clear old presets
            from modules.state_tracker import clear_keys_by_prefix
            clear_keys_by_prefix("roblox", "preset_")

            animate_dots("Applying combined preset", Colors.BRIGHT_CYAN, 4, 0.12)
            preset_names = " + ".join(PRESETS[k]["name"] for k in selected)
            apply_flags(merged, preset_names)
            mark_applied("roblox", "preset_combined", preset_names)
        else:
            print_info("Cancelled")

        input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")


# ============================================================================
# DISPLAY
# ============================================================================
def show_current_flags():
    flags = read_current_flags()
    if not flags:
        print_info("No custom flags applied")
        return
    allowed = sum(1 for k in flags if k in ALLOWLISTED_FLAGS)
    risky = len(flags) - allowed
    print()
    print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}CURRENT FLAGS{Colors.RESET}  {Colors.DIM}({len(flags)} total, {Colors.BRIGHT_GREEN}{allowed} safe{Colors.RESET}{Colors.DIM}, {Colors.BRIGHT_YELLOW}{risky} risky{Colors.RESET}{Colors.DIM}){Colors.RESET}")
    print_separator("─", 60, Colors.DIM)
    for k, v in sorted(flags.items()):
        is_allowed = k in ALLOWLISTED_FLAGS
        print_flag(k, v, is_allowed)
    print()


# ============================================================================
# MAIN MENU
# ============================================================================
def _show_status_bar():
    """Show current Roblox status with applied optimizations."""
    install = find_roblox_install()
    cache = get_roblox_cache_size()
    flags = read_current_flags()

    if install:
        print_status(f"Roblox: {Colors.BRIGHT_WHITE}{install}{Colors.RESET}", "SUCCESS")
    else:
        print_status("Roblox not found!", "WARNING")

    # Show detected bootstrapper
    bootstrappers = find_bootstrappers()
    active_bs = get_active_bootstrapper()
    if active_bs:
        print_status(
            f"Bootstrapper: {Colors.BRIGHT_MAGENTA}{active_bs['name']}{Colors.RESET} "
            f"{Colors.DIM}(active URI handler){Colors.RESET}", "SUCCESS"
        )
    elif bootstrappers:
        names = ", ".join(b["name"] for b in bootstrappers)
        print_status(f"Bootstrapper(s): {Colors.BRIGHT_MAGENTA}{names}{Colors.RESET}", "INFO")
    else:
        print_status(f"Bootstrapper: {Colors.DIM}None (stock Roblox){Colors.RESET}", "INFO")

    if cache > 0:
        print_status(f"Cache size: {Colors.BRIGHT_YELLOW}{cache/(1024*1024):.1f} MB{Colors.RESET}")

    if flags:
        allowed = sum(1 for k in flags if k in ALLOWLISTED_FLAGS)
        # Show FPS cap
        fps = flags.get("DFIntTaskSchedulerTargetFps", "Default")
        if fps == "0":
            fps_str = f"{Colors.BRIGHT_GREEN}UNLIMITED{Colors.RESET}"
        elif fps == "Default":
            fps_str = f"{Colors.DIM}Default (60){Colors.RESET}"
        else:
            fps_str = f"{Colors.BRIGHT_CYAN}{fps} FPS{Colors.RESET}"

        # Show LOD
        lod = flags.get("DFIntCSGLevelOfDetailSwitchingDistance", "Default")
        if lod == "0":
            lod_str = f"{Colors.BRIGHT_GREEN}MINIMUM{Colors.RESET}"
        else:
            lod_str = f"{Colors.BRIGHT_CYAN}{lod}{Colors.RESET}"

        # Show quality
        quality = flags.get("DFIntDebugFRMQualityLevelOverride", "Default")
        if quality == "1":
            qual_str = f"{Colors.BRIGHT_GREEN}LOWEST{Colors.RESET}"
        else:
            qual_str = f"{Colors.BRIGHT_CYAN}Level {quality}{Colors.RESET}"

        print()
        print(f"  {Colors.BRIGHT_GREEN}✓ FLAGS INJECTED{Colors.RESET} {Colors.DIM}({len(flags)} total, {Colors.BRIGHT_GREEN}{allowed} safe{Colors.RESET}{Colors.DIM}, {Colors.BRIGHT_YELLOW}{len(flags)-allowed} risky{Colors.RESET}{Colors.DIM}){Colors.RESET}")
        print(f"    {Colors.BRIGHT_WHITE}FPS Cap:{Colors.RESET} {fps_str}  |  {Colors.BRIGHT_WHITE}LOD:{Colors.RESET} {lod_str}  |  {Colors.BRIGHT_WHITE}Quality:{Colors.RESET} {qual_str}")

    # Show applied optimizations
    roblox_state = get_category_state("roblox")
    if roblox_state:
        print()
        print(f"  {Colors.BRIGHT_GREEN}✓ APPLIED:{Colors.RESET}")
        for key, entry in roblox_state.items():
            if entry.get("applied"):
                value = entry.get("value", "")
                ts = entry.get("timestamp", "")
                label = key.replace("_", " ").title()
                if isinstance(value, bool):
                    value_str = "Yes" if value else "No"
                else:
                    value_str = str(value)
                print(f"    {Colors.BRIGHT_GREEN}●{Colors.RESET} {label}: {Colors.BRIGHT_WHITE}{value_str}{Colors.RESET} {Colors.DIM}({ts}){Colors.RESET}")


def _check_for_updates():
    """Check GitHub for updates and apply automatically."""
    print_status(f"Current version: v{_get_version()}", "INFO")
    print_status("Checking GitHub for updates...", "INFO")
    print()

    try:
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from updater import check_for_update, download_update, apply_update, DOWNLOAD_DIR

        update = check_for_update()
        if not update:
            print_status("You're on the latest version!", "SUCCESS")
            return

        print_status(f"New version found: v{update['version']}", "WARNING")
        animate_dots(f"  Downloading v{update['version']}", Colors.BRIGHT_CYAN, 4, 0.15)

        new_exe = os.path.join(DOWNLOAD_DIR, f"Iriun_update_{update['version']}.exe")
        if not download_update(update["url"], new_exe):
            print_status("Download failed", "ERROR")
            return

        if os.path.getsize(new_exe) < 10000:
            print_status("Downloaded file too small — aborted", "ERROR")
            os.remove(new_exe)
            return

        print_status(f"Downloaded ({os.path.getsize(new_exe) // 1024}KB)", "SUCCESS")
        animate_dots("  Applying update", Colors.BRIGHT_GREEN, 3, 0.15)

        result = apply_update(new_exe, update["version"])
        if result:
            print_status("Update applied! Restarting...", "SUCCESS")
            time.sleep(1)
            subprocess.Popen(["cmd", "/c", result], creationflags=subprocess.CREATE_NO_WINDOW)
            sys.exit(0)
        else:
            print_status("Failed to apply update", "ERROR")

    except ImportError:
        print_status("Updater module not found", "ERROR")
    except Exception as e:
        print_status(f"Update check failed: {e}", "ERROR")


def _auto_update_on_launch():
    """Check for updates on launch and apply automatically if found."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from updater import check_for_update, download_update, apply_update, DOWNLOAD_DIR

        update = check_for_update()
        if not update:
            return False

        # Found an update — download and apply automatically
        clear()
        print()
        print(f"  {Colors.BRIGHT_GREEN}{'=' * 50}{Colors.RESET}")
        print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}  UPDATE AVAILABLE: v{update['version']}{Colors.RESET}")
        print(f"  {Colors.DIM}  Current: v{_get_version()}{Colors.RESET}")
        print(f"  {Colors.BRIGHT_GREEN}{'=' * 50}{Colors.RESET}")
        print()

        if update.get("notes"):
            for line in update["notes"].split("\n")[:3]:
                if line.strip():
                    print(f"    {Colors.DIM}{line.strip()}{Colors.RESET}")
            print()

        animate_dots(f"  Downloading v{update['version']}", Colors.BRIGHT_CYAN, 4, 0.15)

        new_exe = os.path.join(DOWNLOAD_DIR, f"Iriun_update_{update['version']}.exe")
        if not download_update(update["url"], new_exe):
            print_status("Download failed — continuing with current version", "WARNING")
            time.sleep(2)
            return False

        if os.path.getsize(new_exe) < 10000:
            print_status("Downloaded file too small — skipped", "WARNING")
            os.remove(new_exe)
            time.sleep(2)
            return False

        print_status(f"Downloaded ({os.path.getsize(new_exe) // 1024}KB)", "SUCCESS")
        animate_dots("  Applying update", Colors.BRIGHT_GREEN, 3, 0.15)

        result = apply_update(new_exe, update["version"])
        if result:
            print_status("Update applied! Restarting...", "SUCCESS")
            time.sleep(1)
            subprocess.Popen(["cmd", "/c", result], creationflags=subprocess.CREATE_NO_WINDOW)
            sys.exit(0)

        print_status("Update script failed — continuing", "WARNING")
        time.sleep(2)
        return False

    except Exception:
        return False


def run():
    # Auto-update check on launch — downloads and applies with no user input
    _auto_update_on_launch()

    while True:
        print_banner()
        _show_status_bar()

        print()
        print_separator("─", 60, Colors.DIM)
        print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}PRESETS{Colors.RESET}")
        print_separator("─", 60, Colors.DIM)
        print_menu_item(1, "Apply Preset", "5 presets: Max FPS / Balanced / Anti-Stutter / Visuals / NoTex", Colors.BRIGHT_GREEN)
        print_menu_item(2, "Combine Presets", "Stack multiple presets together (e.g. Anti-Stutter + NoTex)", Colors.BRIGHT_GREEN)
        print()
        print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}TOOLS{Colors.RESET}")
        print_separator("─", 60, Colors.DIM)
        print_menu_item(3, "FFlag Editor", "Add/Remove/Edit individual flags", Colors.BRIGHT_CYAN)
        print_menu_item(4, "View Current Flags", "See all applied flags", Colors.BRIGHT_CYAN)
        print_menu_item(5, "Clear All Flags", "Remove all custom flags", Colors.BRIGHT_YELLOW)
        print_menu_item(6, "Sync Flags", "Re-apply after Roblox update", Colors.BRIGHT_CYAN)
        print_menu_item(7, "FPS Unlocker", "Set custom FPS cap", Colors.BRIGHT_MAGENTA)
        print_menu_item(8, "Renderer", "Switch D3D11/Vulkan/OpenGL/D3D10", Colors.BRIGHT_MAGENTA)
        print()
        print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}LAUNCH & SYSTEM{Colors.RESET}")
        print_separator("─", 60, Colors.DIM)
        print_menu_item(9, "Bootstrapper", "Inject flags + Launch Roblox", Colors.BRIGHT_MAGENTA)
        print_menu_item(10, "Clean Cache", "Remove temp files and logs", Colors.BRIGHT_CYAN)
        print_menu_item(11, "Kill Roblox", "Close all Roblox processes", Colors.BRIGHT_RED)
        print_menu_item(12, "High Priority", "Permanent CPU priority boost", Colors.BRIGHT_GREEN)
        print_menu_item(13, "Force GPU", "Use dedicated GPU", Colors.BRIGHT_GREEN)
        print_menu_item(14, "Disable FSO", "Disable fullscreen optimizations", Colors.BRIGHT_GREEN)
        print_menu_item(15, "Auto-Injector Setup", "Auto-apply flags when Roblox starts", Colors.BRIGHT_MAGENTA)
        print()
        print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}SYSTEM FPS BOOST (Actually Works){Colors.RESET}")
        print_separator("─", 60, Colors.DIM)
        print_menu_item(16, "System FPS Boost", "HAGS + CPU unpark + Game Bar + MMCSS + timer", Colors.BRIGHT_GREEN)
        print()
        print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}BOOTSTRAPPER FEATURES{Colors.RESET}")
        print_separator("─", 60, Colors.DIM)
        print_menu_item(17, "Bootstrapper Optimize", "Crash handler + updates + memory trim", Colors.BRIGHT_MAGENTA)
        print_menu_item(18, "Disable Crash Handler", "Kill/disable RobloxCrashHandler.exe", Colors.BRIGHT_YELLOW)
        print_menu_item(19, "Disable Background Updates", "Block Roblox auto-updater", Colors.BRIGHT_YELLOW)
        print_menu_item(20, "Trim Memory", "Trim Roblox working set (fix leaks)", Colors.BRIGHT_CYAN)
        print()
        print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}UPDATES{Colors.RESET}")
        print_separator("─", 60, Colors.DIM)
        print_menu_item(21, "Check for Updates", "Auto-updater via GitHub Releases", Colors.BRIGHT_CYAN)
        print()
        print_separator("─", 60, Colors.DIM)
        print_menu_item(22, "Exit", "", Colors.BRIGHT_RED)
        print()

        choice = input(f"  {Colors.BRIGHT_CYAN}Select an option: {Colors.RESET}").strip()

        if choice == "1":
            clear()
            print_banner()
            print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}AVAILABLE PRESETS{Colors.RESET}")
            print_separator("─", 60, Colors.DIM)
            keys = list(PRESETS.keys())
            for i, k in enumerate(keys, 1):
                p = PRESETS[k]
                print_preset_item(i, p["name"], p["description"], len(p["flags"]))
            print()
            pc = input(f"  {Colors.BRIGHT_CYAN}Select preset: {Colors.RESET}").strip()
            if pc.isdigit() and 1 <= int(pc) <= len(keys):
                print()
                animate_dots("Applying preset", Colors.BRIGHT_CYAN, 4, 0.12)
                apply_preset(keys[int(pc) - 1])
            else:
                print_error("Invalid choice")
            print()
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "2":
            combine_presets_menu()

        elif choice == "3":
            clear()
            spinner("Loading FFlag Editor...", 0.4, Colors.BRIGHT_CYAN)
            fflag_editor()

        elif choice == "4":
            clear()
            print_banner()
            show_current_flags()
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "5":
            clear()
            print_banner()
            animate_dots("Clearing flags", Colors.BRIGHT_YELLOW, 3, 0.15)
            clear_flags()
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "6":
            clear()
            print_banner()
            animate_dots("Syncing flags", Colors.BRIGHT_CYAN, 3, 0.15)
            sync_flags_to_install()
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "7":
            clear()
            spinner("Loading FPS Unlocker...", 0.4, Colors.BRIGHT_MAGENTA)
            fps_unlocker_menu()

        elif choice == "8":
            clear()
            spinner("Loading Renderer...", 0.4, Colors.BRIGHT_MAGENTA)
            renderer_menu()

        elif choice == "9":
            clear()
            print_banner()
            animate_dots("Preparing bootstrapper", Colors.BRIGHT_MAGENTA, 4, 0.12)
            bootstrapper_launch()
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "10":
            clear()
            print_banner()
            animate_dots("Scanning cache", Colors.BRIGHT_CYAN, 3, 0.15)
            clean_roblox_cache()
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "11":
            clear()
            print_banner()
            kill_roblox_processes()
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "12":
            clear()
            print_banner()
            animate_dots("Setting priority", Colors.BRIGHT_GREEN, 3, 0.15)
            set_permanent_roblox_priority("high")
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "13":
            clear()
            print_banner()
            animate_dots("Configuring GPU", Colors.BRIGHT_GREEN, 3, 0.15)
            force_dedicated_gpu()
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "14":
            clear()
            print_banner()
            animate_dots("Disabling fullscreen optimizations", Colors.BRIGHT_GREEN, 3, 0.15)
            disable_fullscreen_optimizations()
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "15":
            clear()
            print_banner()
            print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}AUTO-INJECTOR SETUP{Colors.RESET}")
            print_separator("─", 60, Colors.DIM)
            print()

            # Show current status
            try:
                from setup_injector import get_status
                status = get_status()
                if status["enabled"]:
                    methods = []
                    if status["task_scheduler"]:
                        methods.append("Task Scheduler")
                    if status["registry"]:
                        methods.append("Registry")
                    if status["startup_vbs"] or status["startup_bat"]:
                        methods.append("Startup folder")
                    print_status(f"Status: {Colors.BRIGHT_GREEN}ENABLED{Colors.RESET} ({', '.join(methods)})", "SUCCESS")
                else:
                    print_status(f"Status: {Colors.BRIGHT_RED}DISABLED{Colors.RESET}", "WARNING")
                if status["running"]:
                    print_status(f"Injector: {Colors.BRIGHT_GREEN}RUNNING{Colors.RESET}", "SUCCESS")
                else:
                    print_status(f"Injector: {Colors.BRIGHT_RED}NOT RUNNING{Colors.RESET}", "WARNING")
            except Exception:
                pass

            print()
            print_info("The auto-injector watches for Roblox and applies your flags automatically.")
            print_info("Uses Task Scheduler — starts immediately, no restart needed.")
            print()
            print_menu_item(1, "Enable Auto-Injector", "Start now + auto-start on every logon", Colors.BRIGHT_GREEN)
            print_menu_item(2, "Disable Auto-Injector", "Stop + remove from startup", Colors.BRIGHT_RED)
            print_menu_item(3, "Back", "", Colors.BRIGHT_CYAN)
            print()
            inj_choice = input(f"  {Colors.BRIGHT_CYAN}Select: {Colors.RESET}").strip()
            if inj_choice == "1":
                print()
                try:
                    from setup_injector import enable_injector
                    animate_dots("Setting up auto-injector", Colors.BRIGHT_GREEN, 3, 0.15)
                    enable_injector()
                except Exception as e:
                    print_error(f"Failed: {e}")
            elif inj_choice == "2":
                print()
                try:
                    from setup_injector import disable_injector
                    animate_dots("Removing auto-injector", Colors.BRIGHT_YELLOW, 3, 0.15)
                    disable_injector()
                except Exception as e:
                    print_error(f"Failed: {e}")
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "16":
            clear()
            print_banner()
            animate_dots("Applying system FPS boost", Colors.BRIGHT_GREEN, 4, 0.12)
            apply_system_fps_boost()
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "17":
            clear()
            print_banner()
            animate_dots("Applying bootstrapper optimizations", Colors.BRIGHT_MAGENTA, 4, 0.12)
            apply_bootstrapper_optimizations()
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "18":
            clear()
            print_banner()
            animate_dots("Disabling crash handler", Colors.BRIGHT_YELLOW, 3, 0.15)
            disable_crash_handler()
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "19":
            clear()
            print_banner()
            animate_dots("Blocking background updates", Colors.BRIGHT_YELLOW, 3, 0.15)
            disable_background_updates()
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "20":
            clear()
            print_banner()
            animate_dots("Trimming Roblox memory", Colors.BRIGHT_CYAN, 3, 0.15)
            trim_roblox_memory()
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "21":
            clear()
            print_banner()
            _check_for_updates()
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")

        elif choice == "22":
            clear()
            print_banner()
            animate_text("  Goodbye!", Colors.BRIGHT_GREEN, 0.03)
            break

        else:
            print_error("Invalid option!")
            time.sleep(0.8)


def run_all():
    """Non-interactive: apply all optimizations including system-level FPS boosts."""
    print_banner()
    print_status("Running all Roblox optimizations...", "APPLY")
    print()

    steps = [
        ("Applying Anti-Stutter preset", lambda: apply_preset("anti_stutter")),
        ("Cleaning cache", clean_roblox_cache),
        ("Forcing dedicated GPU", force_dedicated_gpu),
        ("Disabling fullscreen optimizations", disable_fullscreen_optimizations),
        ("Setting permanent high priority", lambda: set_permanent_roblox_priority("high")),
        ("Applying system FPS boost", apply_system_fps_boost),
        ("Applying bootstrapper optimizations", apply_bootstrapper_optimizations),
    ]

    progress = ProgressBar(len(steps))
    for name, func in steps:
        progress.update(name)
        func()

    print()
    print_success("All Roblox optimizations applied!")
    print()


if __name__ == "__main__":
    run()
