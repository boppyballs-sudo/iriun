# Roblox Bootstrapper FFlag Injection & Performance Optimization — Source Code Analysis

**Date**: 2026-08-10
**Sources**: bloxstraplabs/bloxstrap, Froststrap/Froststrap, collector-king/fishstrap, KloBraticc/Voidstrap, catb0x/Roblox-Potato-FFlags, Dantezz025/Roblox-Fast-Flags, Firebladedoge229 gist, Roblox DevForum Allowlist

---

## CRITICAL: Roblox Fast Flag Allowlist (Sep 29, 2025)

As of September 29, 2025, Roblox enforces an **official Fast Flag Allowlist**. Only 18 flags are recognized. Non-allowlisted flags are **silently ignored**. Bloxstrap v2.10.0+ disabled its Fast Flag Editor. Flags marked `[ALLOWLISTED]` below are confirmed safe.

---

## 1. FFlag Injection Mechanism — How All Four Bootstrappers Work

All four bootstrappers (Bloxstrap, Fishstrap, Froststrap, Voidstrap) use the **same core injection pattern**: write a JSON dictionary to `ClientAppSettings.json`, then copy it into the Roblox version directory during boot.

### 1.1 Storage Format

All flags stored as `Dictionary<string, object>`, serialized to JSON. All values normalized to strings. `null` = delete.

**Bloxstrap** (`FastFlagManager.cs`):
```csharp
public class FastFlagManager : JsonManager<Dictionary<string, object>>
{
    public override string FileName => "ClientAppSettings.json";
    public override string FileLocation => Path.Combine(Paths.Modifications, "ClientSettings", FileName);

    public void SetValue(string key, object? value)
    {
        if (value is null) { Prop.Remove(key); }
        else { Prop[key] = value.ToString()!; }
    }
}
```

**Froststrap** (`FastFlagManager.cs`):
```csharp
public override string FileLocation => Path.Combine(Paths.Base, "ClientSettings", FileName);
```

**Fishstrap** (`FastFlagManager.cs`):
```csharp
public override string FileLocation => Path.Combine(Paths.Modifications, "ClientSettings\\ClientAppSettings.json");
```

**Voidstrap** (`FastFlagManager.cs`):
```csharp
public override string FileLocation => Path.Combine(Paths.Mods, "ClientSettings\\ClientAppSettings.json");
```

### 1.2 Injection Path Resolution

| Bootstrapper | Staging Path | Target Path |
|---|---|---|
| **Bloxstrap** | `{Base}/Modifications/ClientSettings/ClientAppSettings.json` | `{Base}/Versions/{VersionGUID}/ClientSettings/ClientAppSettings.json` |
| **Froststrap** | `{Base}/ClientSettings/ClientAppSettings.json` | `{VersionDir}/ClientSettings/ClientAppSettings.json` |
| **Fishstrap** | `{Base}/Modifications/ClientSettings/ClientAppSettings.json` | `{VersionDir}/ClientSettings/ClientAppSettings.json` |
| **Voidstrap** | `{Base}/Mods/ClientSettings/ClientAppSettings.json` | `{VersionDir}/ClientSettings/ClientAppSettings.json` |

**Stock Roblox path** (no bootstrapper): `%LocalAppData%\Roblox\Versions\{version}\ClientSettings\ClientAppSettings.json`

### 1.3 ApplyModifications — The Copy Step

All bootstrappers copy files from their staging folder to the Roblox version directory during `ApplyModifications()`. The `UseFastFlagManager` setting (default: `true`) gates whether `ClientAppSettings.json` is copied.

**Bloxstrap** (`Bootstrapper.cs`):
```csharp
foreach (string file in Directory.GetFiles(Paths.Modifications, "*.*", SearchOption.AllDirectories))
{
    string relativeFile = file.Substring(Paths.Modifications.Length + 1);
    if (!App.Settings.Prop.UseFastFlagManager &&
        String.Equals(relativeFile, "ClientSettings\\ClientAppSettings.json", StringComparison.OrdinalIgnoreCase))
        continue;
    // ... MD5 hash comparison to skip unchanged files ...
    File.Copy(fileModFolder, fileVersionFolder, true);
}
```

**Froststrap** adds MD5 hash comparison to avoid redundant copies:
```csharp
bool match = File.Exists(dest) && (await Task.Run(() => MD5Hash.FromFile(source)) == await Task.Run(() => MD5Hash.FromFile(dest)));
if (!match) { File.Copy(source, dest, true); }
```

### 1.4 Update Resilience

All bootstrappers re-apply mods on every launch. Bloxstrap tracks a `ModManifest` to detect deleted mods and restore originals from packages. Froststrap/Voidstrap use similar manifest systems.

---

## 2. Bootstrapper Flow — Sequence of Operations

All four follow essentially the same flow (Bloxstrap is the canonical reference):

```
1. Initialize connectivity check
2. Check for bootstrapper self-updates
3. Determine launch mode (Player vs Studio)
4. Acquire mutex (single instance)
5. Get latest version info (channel, version GUID, package manifest)
6. Cleanup old versions
7. Download/upgrade Roblox if needed (background update if eligible)
8. ApplyModifications() ← THIS IS WHERE FFLAGS ARE INJECTED
9. Register in Windows registry
10. Launch Roblox process
11. [Post-launch] Set process priority, kill crash handler, start optimizer loop
```

**Background update eligibility** (Fishstrap): must be same or one version behind, 3GB+ free disk space.

---

## 3. Preset FastFlag Comparison

### Bloxstrap (5 presets)
```csharp
{ "Rendering.ManualFullscreen", "FFlagHandleAltEnterFullscreenManually" },
{ "Rendering.DisableScaling", "DFFlagDisableDPIScale" },
{ "Rendering.MSAA", "FIntDebugForceMSAASamples" },
{ "Rendering.TextureQuality.OverrideEnabled", "DFFlagTextureQualityOverrideEnabled" },
{ "Rendering.TextureQuality.Level", "DFIntTextureQualityOverride" },
```

### Fishstrap (16 presets) — adds rendering modes + LOD
```csharp
{ "Rendering.FRMQualityOverride", "DFIntDebugFRMQualityLevelOverride" },
{ "Rendering.Mode.DisableD3D11", "FFlagDebugGraphicsDisableDirect3D11" },
{ "Rendering.Mode.D3D11", "FFlagDebugGraphicsPreferD3D11" },
{ "Rendering.Mode.Vulkan", "FFlagDebugGraphicsPreferVulkan" },
{ "Rendering.Mode.OpenGL", "FFlagDebugGraphicsPreferOpenGL" },
{ "Geometry.MeshLOD.Static", "DFIntCSGLevelOfDetailSwitchingDistanceStatic" },
{ "Geometry.MeshLOD.L0", "DFIntCSGLevelOfDetailSwitchingDistance" },
{ "Geometry.MeshLOD.L12", "DFIntCSGLevelOfDetailSwitchingDistanceL12" },
{ "Geometry.MeshLOD.L23", "DFIntCSGLevelOfDetailSwitchingDistanceL23" },
{ "Geometry.MeshLOD.L34", "DFIntCSGLevelOfDetailSwitchingDistanceL34" },
```

### Froststrap (20 presets) — adds grass removal + voxelizer pause
```csharp
{ "Rendering.PauseVoxerlizer", "DFFlagDebugPauseVoxelizer" },
{ "Graphic.GraySky", "FFlagDebugSkyGray" },
{ "Rendering.RemoveGrass1", "FIntFRMMinGrassDistance" },
{ "Rendering.RemoveGrass2", "FIntFRMMaxGrassDistance" },
{ "Rendering.RemoveGrass3", "FIntGrassMovementReducedMotionFactor" },
// + all Fishstrap presets except D3D11 disable
```

### Voidstrap (200+ presets) — adds CPU, memory, network, telemetry
```csharp
// CPU Threading (9 parallel task flags)
{ "Hyper.Threading1", "FFlagDebugCheckRenderThreading" },
{ "Hyper.Threading2", "FFlagRenderDebugCheckThreading2" },
{ "Rendering.CpuThreads", "DFIntRuntimeConcurrency" },
{ "System.CpuCore1", "DFIntInterpolationNumParallelTasks" },
{ "System.CpuCore2", "DFIntMegaReplicatorNumParallelTasks" },
{ "System.CpuCore3", "DFIntNetworkClusterPacketCacheNumParallelTasks" },
{ "System.CpuCore4", "DFIntReplicationDataCacheNumParallelTasks" },
{ "System.CpuCore5", "FIntLuaGcParallelMinMultiTasks" },
{ "System.CpuCore6", "FIntSmoothClusterTaskQueueMaxParallelTasks" },
{ "System.CpuCore7", "DFIntPhysicsReceiveNumParallelTasks" },
{ "System.CpuCore8", "FIntTaskSchedulerAutoThreadLimit" },
{ "System.CpuCore9", "FIntSimWorldTaskQueueParallelTasks" },

// Frame Pacing
{ "Rendering.AvoidSleep", "DFFlagTaskSchedulerAvoidSleep" },
{ "Rendering.LimitFramerate", "FFlagTaskSchedulerLimitTargetFpsTo2402" },
{ "Rendering.Framerate", "DFIntTaskSchedulerTargetFps" },
{ "Rendering.DisablePostFX", "FFlagDisablePostFx" },
{ "Rendering.ShadowIntensity", "FIntRenderShadowIntensity" },
{ "Rendering.Prerender", "FFlagMovePrerender" },
{ "Rendering.PrerenderV2", "FFlagMovePrerenderV2" },
{ "Rendering.MinimalRendering", "FFlagDebugRenderingSetDeterministic" },
{ "Rendering.Dynamic.Resolution", "DFIntDebugDynamicRenderKiloPixels" },

// Memory & GC
{ "Memory.Probe", "DFFlagPerformanceControlEnableMemoryProbing3" },
{ "OptimizeCFrameUpdates", "FFlagOptimizeCFrameUpdates4" },
{ "OptimizeCFrameUpdatesIC", "FFlagOptimizeCFrameUpdatesIC4" },

// Asset Preloading
{ "Network.MeshPreloadding", "DFFlagEnableMeshPreloading2" },
{ "Network.MaxAssetPreload", "DFIntNumAssetsMaxToPreload" },

// Network Packet Optimization
{ "Network.DefaultBps", "DFIntBandwidthManagerApplicationDefaultBps" },
{ "Network.MaxWorkCatchupMs", "DFIntBandwidthManagerDataSenderMaxWorkCatchupMs" },
{ "Network.BetterPacketSending1", "DFIntNetworkStopProducingPacketsToProcessThresholdMs" },
{ "Network.BetterPacketSending2", "DFIntMaxWaitTimeBeforeForcePacketProcessMS" },
{ "Network.BetterPacketSending3", "DFIntClientPacketMaxDelayMs" },
{ "Network.BetterPacketSending4", "DFIntClientPacketMinMicroseconds" },
{ "Network.BetterPacketSending5", "DFIntClientPacketExcessMicroseconds" },
{ "Network.BetterPacketSending6", "DFIntClientPacketMaxFrameMicroseconds" },
{ "Network.Mtusize", "DFIntConnectionMTUSize" },
{ "Network.EnableLargeReplicator", "FFlagLargeReplicatorEnabled7" },

// Telemetry (40+ flags)
{ "Telemetry.GraphicsQualityUsage", "DFFlagGraphicsQualityUsageTelemetry" },
{ "Telemetry.GpuVsCpuBound", "DFFlagGpuVsCpuBoundTelemetry" },
{ "Telemetry.V2FrameRateMetrics", "DFFlagEnableTelemetryV2FRMStats" },
```

---

## 4. Anti-Stutter Techniques

### 4.1 Frame Pacing Flags

| Flag | Optimized Value | Effect | Source |
|---|---|---|---|
| `DFIntTaskSchedulerTargetFps` | `9999` | Uncaps FPS | [NOT ALLOWLISTED] |
| `FFlagTaskSchedulerLimitTargetFpsTo2402` | `False` | Removes 240 FPS cap | [NOT ALLOWLISTED] |
| `DFIntMaxFrameBufferSize` | `4` | Reduces frame buffer queue (default 10). Values 1-3 cause laggy movement for other players | Dantezz025 |
| `DFFlagTaskSchedulerAvoidSleep` | `True` | Prevents task scheduler from sleeping, reducing frame drops | Voidstrap |
| `DFIntTimestepArbiterThresholdCFLThou` | `300` | Fixes stuttery animation (0 crashes Roblox) | Dantezz025 |
| `DFIntGraphicsOptimizationModeMaxFrameTimeTargetMs` | `20` | Target frame time in ms for graphics optimization | Firebladedoge229 |
| `DFIntRenderingThrottleDelayInMS` | `1` | Minimum delay between render frames | Firebladedoge229 |
| `FFlagEnableReducedLatency` | `True` | Enables reduced latency mode | Voidstrap.org |
| `DFFlagDebugPerfMode` | `True` | Debug performance mode | Firebladedoge229 |
| `FFlagHandleAltEnterFullscreenManually` | `False` | Enables exclusive fullscreen (lower input latency, no vsync) | [ALLOWLISTED] |

### 4.2 GC Tuning Flags

| Flag | Optimized Value | Effect | Source |
|---|---|---|---|
| `DFIntGCJobFrequencyMs` | `250` | GC frequency in ms (lower = more frequent, less spike) | Voidstrap.org |
| `DFFlagPerformanceControlEnableMemoryProbing3` | `True` | Enables memory probing for perf control | Firebladedoge229 |
| `DFFlagHttpCacheCleanBasedOnMemory` | `True` | Cleans HTTP cache based on memory pressure | Firebladedoge229 |
| `FIntLuaGcParallelMinMultiTasks` | (core count) | Parallel GC tasks | Voidstrap |
| `FFlagLuaAppEnableLowMemoryMode` | `True` | Low memory mode | Voidstrap.org |

### 4.3 Asset Preloading Flags

| Flag | Optimized Value | Effect | Source |
|---|---|---|---|
| `DFFlagEnableMeshPreloading2` | `True` | Aggressive mesh preloading | Voidstrap |
| `DFIntNumAssetsMaxToPreload` | `2147483647` | Max assets to preload | Firebladedoge229 |
| `DFIntAssetPreloading` | `2147483647` | Max preloading aggressiveness | Firebladedoge229 |
| `FIntMeshContentProviderForceCacheSize` | `536870912` | 512MB mesh cache | Firebladedoge229 |
| `FIntDefaultMeshCacheSizeMB` | `1024` | 1GB default mesh cache | Firebladedoge229 |

### 4.4 Render Thread Flags

| Flag | Optimized Value | Effect | Source |
|---|---|---|---|
| `FFlagDebugCheckRenderThreading` | `True` | Enables multi-threaded rendering | Voidstrap |
| `FFlagRenderDebugCheckThreading2` | `True` | Additional render threading | Voidstrap |
| `DFIntRuntimeConcurrency` | (core count) | Controls engine thread count | Voidstrap |
| `FIntRuntimeMaxNumOfThreads` | `2400` | Max runtime threads | Dantezz025 |
| `FIntTaskSchedulerThreadMin` | `3` | Min task scheduler threads | Dantezz025 |
| `FIntTaskSchedulerAutoThreadLimit` | `8` | Max task scheduler threads | Voidstrap |
| `DFIntExtraThreadsAmountC/G/R` | `8` each | Extra compute/graphics/render threads | Firebladedoge229 |
| `FFlagMultiThreadedPhysics2` | `True` | Multi-threaded physics | Firebladedoge229 |

### 4.5 Voidstrap's Runtime Optimizer Loop

Voidstrap is the **only** bootstrapper with a runtime optimizer that monitors and adjusts Roblox while it runs:

```csharp
// CPU monitoring with auto-priority boost
private const float CpuHighThreshold = 80f;
private static async Task MonitorProcessCpu(Process process, ...)
{
    float cpu = cpuCounters[process.Id].NextValue() / Environment.ProcessorCount;
    if (cpu > CpuHighThreshold)
        process.PriorityClass = ProcessPriorityClass.AboveNormal;
    SetPriorityClass(process.Handle, PROCESS_MODE_BACKGROUND_END);
}
```

**Working set management** (scales by system RAM):
```csharp
long maxWS = totalMem switch
{
    > 64GB => 32GB, > 32GB => 16GB, > 16GB => 8GB, > 8GB => 4GB, _ => 2GB
};
process.MaxWorkingSet = new IntPtr(maxWS);
process.MinWorkingSet = new IntPtr(50 * 1024 * 1024); // 50MB minimum
```

**GC compaction timer** (every 5 seconds):
```csharp
GC.Collect();
GC.WaitForPendingFinalizers();
GC.Collect();
GCSettings.LargeObjectHeapCompactionMode = GCLargeObjectHeapCompactionMode.CompactOnce;
GC.Collect();
```

---

## 5. Process Priority / Affinity

| Bootstrapper | Priority | Affinity | Timing |
|---|---|---|---|
| **Bloxstrap** | NOT set | NOT set | — |
| **Fishstrap** | NOT set | NOT set | — |
| **Froststrap** | 6 levels (Idle→RealTime) | NOT set | 20-second post-launch delay |
| **Voidstrap** | 6 levels + dynamic boost | Full bitmask control | 1.1s post-launch + runtime watcher |

**Froststrap** (`LaunchHandler.cs`):
```csharp
await Task.Delay(20000);  // 20-second delay
ProcessPriorityClass priorityClass = App.Settings.Prop.SelectedProcessPriority switch
{
    ProcessPriorityOption.Low => ProcessPriorityClass.Idle,
    ProcessPriorityOption.BelowNormal => ProcessPriorityClass.BelowNormal,
    ProcessPriorityOption.AboveNormal => ProcessPriorityClass.AboveNormal,
    ProcessPriorityOption.High => ProcessPriorityClass.High,
    ProcessPriorityOption.RealTime => ProcessPriorityClass.RealTime,
    _ => ProcessPriorityClass.Normal
};
proc.PriorityClass = priorityClass;
```

**Voidstrap** (`CpuCoreLimiter.cs`):
```csharp
public static void SetCpuCoreLimit(int coreCount)
{
    long affinityMask = 0;
    for (int i = 0; i < coreCount; i++)
        affinityMask |= 1L << i;
    Process.GetCurrentProcess().ProcessorAffinity = (IntPtr)affinityMask;
}
```

**Voidstrap** also uses `PROCESS_MODE_BACKGROUND_END` (0x00200000) kernel32 API:
```csharp
SetPriorityClass(process.Handle, PROCESS_MODE_BACKGROUND_END);
```

---

## 6. Content Modding

### 6.1 File-Based Modding (All Bootstrappers)
All bootstrappers copy files from their `Modifications/` (or `Mods/`) folder to the Roblox version directory. This replaces any file in the Roblox installation — textures, sounds, fonts, etc.

### 6.2 GBSEditor (Fishstrap, Froststrap)
Edits `GlobalBasicSettings_13.xml` via XPath for settings not controlled by FastFlags:
```csharp
{ "Rendering.FramerateCap", "{UserSettings}/int[@name='FramerateCap']" },
{ "Rendering.SavedQualityLevel", "{UserSettings}/token[@name='SavedQualityLevel']" },
{ "User.MouseSensitivity", "{UserSettings}/float[@name='MouseSensitivity']" },
{ "UI.Transparency", "{UserSettings}/float[@name='PreferredTransparency']" },
{ "UI.ReducedMotion", "{UserSettings}/bool[@name='ReducedMotion']" },
```

### 6.3 Voidstrap-Unique Content Mods
- **Skybox system**: Auto-downloads skybox packs
- **Fullbright toggle**: BRDF texture patch
- **Dark textures**: Texture replacement
- **Lighting FX overlay**: GPU-accelerated glow/vignette/FXAA/auto-exposure/dynamic resolution
- **Motion blur overlay**: Camera-motion-aware temporal blending
- **NVIDIA profile editor**: Modifies driver-level GPU settings for Roblox

---

## 7. Compiled "Potato Mode" Preset (Maximum Performance)

```json
{
  "DFIntTaskSchedulerTargetFps": "9999",
  "FFlagTaskSchedulerLimitTargetFpsTo2402": "False",
  "FFlagGameBasicSettingsFramerateCap5": "False",
  "FFlagHandleAltEnterFullscreenManually": "False",
  "FFlagDebugGraphicsPreferD3D11": "True",
  "DFFlagTextureQualityOverrideEnabled": "True",
  "DFIntTextureQualityOverride": "0",
  "DFIntTextureCompositorActiveJobs": "0",
  "FIntDebugTextureManagerSkipMips": "-1",
  "FStringPartTexturePackTablePre2022": "",
  "FStringPartTexturePackTable2022": "",
  "FStringTerrainMaterialTablePre2022": "",
  "FStringTerrainMaterialTable2022": "",
  "FIntTerrainArraySliceSize": "0",
  "DFIntCSGLevelOfDetailSwitchingDistance": "0",
  "DFIntCSGLevelOfDetailSwitchingDistanceL12": "0",
  "DFIntCSGLevelOfDetailSwitchingDistanceL23": "0",
  "DFIntCSGLevelOfDetailSwitchingDistanceL34": "0",
  "DFFlagDebugRenderForceTechnologyVoxel": "True",
  "DFFlagDebugPauseVoxelizer": "True",
  "FIntRenderShadowIntensity": "0",
  "FIntRenderLocalLightUpdatesMax": "1",
  "FIntRenderLocalLightUpdatesMin": "1",
  "FIntRenderLocalLightFadeInMs": "0",
  "FFlagNewLightAttenuation": "False",
  "FFlagDisablePostFx": "True",
  "FIntDebugForceMSAASamples": "0",
  "FFlagDebugSSAOForce": "False",
  "DFIntDebugFRMQualityLevelOverride": "1",
  "FIntRomarkStartWithGraphicQualityLevel": "1",
  "FIntFRMMinGrassDistance": "0",
  "FIntFRMMaxGrassDistance": "0",
  "FIntRenderGrassDetailStrands": "0",
  "FIntRenderGrassHeightScaler": "0",
  "FFlagGlobalWindActivated": "False",
  "FFlagGlobalWindRendering": "False",
  "FFlagDebugSkyGray": "True",
  "FIntRobloxGuiBlurIntensity": "0",
  "FFlagCoreGuiTypeSelfViewPresent": "False",
  "FFlagDebugDisableTelemetryEphemeralCounter": "True",
  "FFlagDebugDisableTelemetryEphemeralStat": "True",
  "FFlagDebugDisableTelemetryEventIngest": "True",
  "FFlagDebugDisableTelemetryPoint": "True",
  "FFlagDebugDisableTelemetryV2Counter": "True",
  "FFlagDebugDisableTelemetryV2Event": "True",
  "FFlagDebugDisableTelemetryV2Stat": "True",
  "FFlagAdServiceEnabled": "False",
  "DFIntAnimationLodFacsDistanceMin": "0",
  "DFIntAnimationLodFacsDistanceMax": "0",
  "DFIntAnimationLodFacsVisibilityDenominator": "0"
}
```

### Allowlisted-Only Subset (18 flags, safe to use)
```json
{
  "FFlagHandleAltEnterFullscreenManually": "False",
  "DFFlagTextureQualityOverrideEnabled": "True",
  "DFIntTextureQualityOverride": "0",
  "FIntDebugForceMSAASamples": "0",
  "DFFlagDisableDPIScale": "True",
  "FFlagDebugGraphicsPreferD3D11": "True",
  "FFlagDebugSkyGray": "True",
  "DFFlagDebugPauseVoxelizer": "True",
  "DFIntDebugFRMQualityLevelOverride": "1",
  "FIntFRMMaxGrassDistance": "0",
  "FIntFRMMinGrassDistance": "0",
  "FFlagDebugGraphicsPreferVulkan": "True",
  "FFlagDebugGraphicsPreferOpenGL": "True",
  "DFIntCSGLevelOfDetailSwitchingDistance": "0",
  "DFIntCSGLevelOfDetailSwitchingDistanceL12": "0",
  "DFIntCSGLevelOfDetailSwitchingDistanceL23": "0",
  "DFIntCSGLevelOfDetailSwitchingDistanceL34": "0",
  "FIntGrassMovementReducedMotionFactor": "0"
}
```

---

## Sources

| Source | URL |
|--------|-----|
| bloxstraplabs/bloxstrap | https://github.com/bloxstraplabs/bloxstrap |
| Froststrap/Froststrap | https://github.com/Froststrap/Froststrap |
| collector-king/fishstrap | https://github.com/collector-king/fishstrap |
| KloBraticc/Voidstrap | https://github.com/KloBraticc/Voidstrap |
| catb0x/Roblox-Potato-FFlags | https://github.com/catb0x/Roblox-Potato-FFlags |
| Dantezz025/Roblox-Fast-Flags | https://github.com/Dantezz025/Roblox-Fast-Flags |
| Firebladedoge229 Performance Gist | https://gist.github.com/Firebladedoge229/917827fdd94bbec986b503fafb7fb8ba |
| Roblox DevForum Allowlist | https://devforum.roblox.com/t/allowlist-for-local-client-configuration-via-fast-flags/3966569 |
