# F5: Roblox FastFlags — Performance & Potato Optimization

> **Research Date**: 2026-08-10
> **Sources**: catb0x/Roblox-Potato-FFlags, Dantezz025/Roblox-Fast-Flags, Firebladedoge229 gist, gI0baI/fast-flags, RuskyDev/bloxstrap-optimization-flags, Voidstrap.org, Roblox DevForum Allowlist
>
> **CRITICAL NOTE**: As of **September 29, 2025**, Roblox enforces a **Fast Flag Allowlist**. Only flags on the official allowlist are recognized by the client. Non-allowlisted flags are silently ignored. Bloxstrap v2.10.0+ disabled its Fast Flag Editor. Flags marked `[ALLOWLISTED]` are confirmed safe; others may have no effect on current Roblox clients.

---

## 1. RENDERER SELECTION FLAGS

### FFlagDebugGraphicsPreferD3D11
- **Default**: `false`
- **Optimized**: `true`
- **What it does**: Forces Direct3D 11 rendering API. Better performance on modern PCs with dedicated GPUs.
- **Sources**: catb0x, Dantezz025, gI0baI, Voidstrap
- **Confidence**: high
- **[ALLOWLISTED]** (Rendering)

### FFlagDebugGraphicsDisableDirect3D11
- **Default**: `false`
- **Optimized**: `true` (when using Vulkan/OpenGL/D3D10)
- **What it does**: Disables D3D11 so alternative APIs can be used. Required as prerequisite for Vulkan/OpenGL/D3D10.
- **Sources**: Dantezz025, gI0baI
- **Confidence**: high

### FFlagDebugGraphicsPreferVulkan
- **Default**: `false`
- **Optimized**: `true`
- **What it does**: Forces Vulkan rendering API. Can improve performance on some hardware but may crash.
- **Sources**: catb0x, Dantezz025, gI0baI, Voidstrap
- **Confidence**: medium
- **[ALLOWLISTED]** (Rendering)

### FFlagDebugGraphicsPreferOpenGL
- **Default**: `false`
- **Optimized**: `true`
- **What it does**: Forces OpenGL rendering API. Requires D3D11 disabled.
- **Sources**: Dantezz025, gI0baI, Voidstrap
- **Confidence**: medium
- **[ALLOWLISTED]** (Rendering)

### FFlagDebugGraphicsPreferD3D11FL10
- **Default**: `false`
- **Optimized**: `true`
- **What it does**: Forces Direct3D 10 feature level. Better performance on older PCs without modern GPU features.
- **Sources**: catb0x, Dantezz025
- **Confidence**: high

### FFlagGraphicsEnableD3D10Compute
- **Default**: `false`
- **Optimized**: `true`
- **What it does**: Enables D3D10 compute shader support. Use with D3D11FL10 for older hardware.
- **Sources**: catb0x
- **Confidence**: medium

### FFlagDebugGraphicsPreferMetal
- **Default**: `false`
- **Optimized**: `true` (macOS only)
- **What it does**: Forces Metal rendering API on macOS. Should give performance boost on Apple hardware.
- **Sources**: catb0x, Dantezz025
- **Confidence**: medium

---

## 2. FRAME PACING & FPS FLAGS

### DFIntTaskSchedulerTargetFps
- **Default**: `0` (uses Roblox default cap)
- **Optimized**: `9999` or `2147483647` (uncapped)
- **What it does**: Sets the target FPS for the task scheduler. Setting to very high value effectively uncaps FPS.
- **Sources**: Dantezz025, Firebladedoge229, gI0baI, Voidstrap, community
- **Confidence**: high
- **[NOT ALLOWLISTED]** — Explicitly omitted from official allowlist per Roblox DevForum (Sep 2025). May have no effect on current clients.

### FFlagTaskSchedulerLimitTargetFpsTo2402
- **Default**: `true`
- **Optimized**: `false`
- **What it does**: Removes the 240 FPS cap. Required alongside DFIntTaskSchedulerTargetFps for true uncapping.
- **Sources**: Dantezz025, Firebladedoge229
- **Confidence**: high
- **[NOT ALLOWLISTED]**

### FFlagGameBasicSettingsFramerateCap5
- **Default**: `true`
- **Optimized**: `false`
- **What it does**: Disables the in-game framerate cap from basic settings. Works with FPS unlock flags.
- **Sources**: Dantezz025, community
- **Confidence**: high
- **[NOT ALLOWLISTED]**

### FFlagAllowUnboundedFPSOnline
- **Default**: `false`
- **Optimized**: `true`
- **What it does**: Allows uncapped FPS while playing online (not just studio).
- **Sources**: Firebladedoge229 gist comment
- **Confidence**: medium
- **[NOT ALLOWLISTED]**

### FFlagThrottleUnrealisticallyHighFps
- **Default**: `true`
- **Optimized**: `false`
- **What it does**: Stops Roblox from throttling FPS when it detects unrealistically high frame rates.
- **Sources**: Firebladedoge229 gist comment
- **Confidence**: medium
- **[NOT ALLOWLISTED]**

### DFIntMaxFrameBufferSize
- **Default**: `10` (typical)
- **Optimized**: `4`
- **What it does**: Controls frame buffer queue size. Value `4` is stable with better performance and less input lag than default `10`. Values `1-3` cause laggy movement for other players; `0` causes white screen.
- **Sources**: Dantezz025
- **Confidence**: high

### FIntTargetRefreshRate
- **Default**: `0` (auto-detect)
- **Optimized**: Match your monitor (e.g. `144`, `240`)
- **What it does**: Sets target refresh rate for frame pacing.
- **Sources**: Firebladedoge229 gist comment
- **Confidence**: medium
- **[NOT ALLOWLISTED]**

### FFlagHandleAltEnterFullscreenManually
- **Default**: `true`
- **Optimized**: `false`
- **What it does**: Allows exclusive fullscreen via Alt+Enter. Significantly improves performance and lowers input latency, but causes screen tearing (V-sync disabled).
- **Sources**: gI0baI, Dantezz025, Voidstrap
- **Confidence**: high
- **[ALLOWLISTED]** (Rendering)

---

## 3. ANTI-STUTTER FLAGS

### DFIntTimestepArbiterThresholdCFLThou
- **Default**: varies
- **Optimized**: `300`
- **What it does**: Fixes stuttery animation. Setting to `0` crashes Roblox; `300` smooths out animation stutter.
- **Sources**: Dantezz025
- **Confidence**: high
- **[NOT ALLOWLISTED]**

### DFIntGraphicsOptimizationModeMaxFrameTimeTargetMs
- **Default**: varies
- **Optimized**: `20`
- **What it does**: Target frame time in milliseconds for graphics optimization. Lower = more consistent frame pacing.
- **Sources**: Firebladedoge229 gist comment
- **Confidence**: medium
- **[NOT ALLOWLISTED]**

### DFIntRenderingThrottleDelayInMS
- **Default**: varies
- **Optimized**: `1`
- **What it does**: Minimum delay between render frames. `1` = minimal throttling.
- **Sources**: Firebladedoge229 gist comment
- **Confidence**: medium
- **[NOT ALLOWLISTED]**

### FFlagEnableReducedLatency
- **Default**: `false`
- **Optimized**: `true`
- **What it does**: Enables reduced latency mode for smoother gameplay.
- **Sources**: Voidstrap.org
- **Confidence**: medium
- **[NOT ALLOWLISTED]**

### DFFlagDebugPerfMode
- **Default**: `false`
- **Optimized**: `True`
- **What it does**: Enables debug performance mode — reduces rendering overhead.
- **Sources**: Firebladedoge229 gist comment
- **Confidence**: medium
- **[NOT ALLOWLISTED]`

---

## 4. SHADOW & LIGHTING QUALITY FLAGS

### FIntRenderShadowIntensity
- **Default**: `75`
- **Optimized**: `0`
- **What it does**: Disables all player and part shadows. `0` = no shadows.
- **Sources**: catb0x, Dantezz025, Firebladedoge229, gI0baI
- **Confidence**: high

### DFFlagDebugPauseVoxelizer
- **Default**: `false`
- **Optimized**: `True`
- **What it does**: Pauses the voxelizer, effectively disabling baked shadows. Only works with voxel lighting.
- **Sources**: catb0x, Dantezz025, Firebladedoge229
- **Confidence**: high
- **[ALLOWLISTED]** (Rendering)

### FIntCSGVoxelizerFadeRadius
- **Default**: varies
- **Optimized**: `0`
- **What it does**: Eliminates voxelizer fade radius — removes shadow fade transitions.
- **Sources**: Firebladedoge229
- **Confidence**: medium

### FFlagNewLightAttenuation
- **Default**: `true`
- **Optimized**: `False` (for max perf) / `True` (for better visuals)
- **What it does**: Controls new light attenuation model. Disabling saves GPU; enabling looks better.
- **Sources**: Dantezz025, Firebladedoge229
- **Confidence**: medium

### FIntRenderLocalLightUpdatesMax
- **Default**: `8`
- **Optimized**: `1`
- **What it does**: Maximum local light updates per frame. Lower = less CPU overhead from dynamic lights.
- **Sources**: catb0x, Dantezz025
- **Confidence**: high

### FIntRenderLocalLightUpdatesMin
- **Default**: `6`
- **Optimized**: `1`
- **What it does**: Minimum local light updates per frame. Set to `1` alongside max for minimal light overhead.
- **Sources**: catb0x, Dantezz025
- **Confidence**: high

### FIntRenderLocalLightFadeInMs
- **Default**: varies
- **Optimized**: `0`
- **What it does**: Disables fade-in animation on light updates. Reduces perceived stutter from lighting changes.
- **Sources**: Dantezz025
- **Confidence**: high

### DFFlagDisableShadowCaster
- **Default**: `false`
- **Optimized**: `True`
- **What it does**: Completely disables shadow casting on all objects.
- **Sources**: Firebladedoge229 gist comment
- **Confidence**: medium

### FIntRenderShadowmapBias
- **Default**: `75`
- **Optimized**: `75` (normal) or `1` (extreme removal)
- **What it does**: Shadowmap bias value. `1` virtually eliminates shadow artifacts.
- **Sources**: Dantezz025, Firebladedoge229 gist comment
- **Confidence**: medium

### FFlagDebugForceFutureIsBrightPhase2
- **Default**: `false`
- **Optimized**: `True` (for shadowmap lighting)
- **What it does**: Forces Shadowmap lighting technology (Phase 2) — future shadows with voxel lighting.
- **Sources**: Dantezz025, gI0baI
- **Confidence**: high

### FFlagDebugForceFutureIsBrightPhase3
- **Default**: `false`
- **Optimized**: `True` (for future lighting)
- **What it does**: Forces Future lighting technology (Phase 3) — full future shadows and lighting.
- **Sources**: Dantezz025, gI0baI
- **Confidence**: high

### DFFlagDebugRenderForceTechnologyVoxel
- **Default**: `false`
- **Optimized**: `True`
- **What it does**: Forces voxel lighting — the lowest quality lighting, best performance.
- **Sources**: catb0x, Dantezz025, Firebladedoge229
- **Confidence**: high

---

## 5. TEXTURE & MATERIAL QUALITY FLAGS

### DFFlagTextureQualityOverrideEnabled
- **Default**: `false`
- **Optimized**: `True`
- **What it does**: Enables texture quality override. Required to use DFIntTextureQualityOverride.
- **Sources**: catb0x, Dantezz025, Firebladedoge229, gI0baI, Voidstrap
- **Confidence**: high
- **[ALLOWLISTED]** (Rendering)

### DFIntTextureQualityOverride
- **Default**: `3` (auto)
- **Optimized**: `0` (lowest) to `3` (highest)
- **What it does**: Forces texture quality level. `0` = lowest/blurriest, `3` = highest.
- **Sources**: catb0x, Dantezz025, Firebladedoge229, gI0baI, Voidstrap
- **Confidence**: high
- **[ALLOWLISTED]** (Rendering)

### DFIntTextureCompositorActiveJobs
- **Default**: `8`
- **Optimized**: `0`
- **What it does**: Stops rendering player clothing/avatar textures. Players appear grey. Significant performance boost.
- **Sources**: catb0x, Dantezz025, Firebladedoge229, gI0baI
- **Confidence**: high

### DFIntPerformanceControlTextureQualityBestUtility
- **Default**: varies
- **Optimized**: `-1`
- **What it does**: Forces lower quality textures through the performance control system.
- **Sources**: Dantezz025
- **Confidence**: medium

### FIntDebugTextureManagerSkipMips
- **Default**: `0`
- **Optimized**: `-1`
- **What it does**: Controls mipmap skipping. `-1` skips all mip levels for lowest texture quality.
- **Sources**: Firebladedoge229, Firebladedoge229 gist comment
- **Confidence**: high

### FIntTextureCompositorLowResFactor
- **Default**: varies
- **Optimized**: `1`
- **What it does**: Low resolution factor for texture compositor. Lower = lower quality textures.
- **Sources**: Firebladedoge229
- **Confidence**: medium

### FFlagMSRefactor5
- **Default**: `true`
- **Optimized**: `False`
- **What it does**: Disables material system refactor — removes modern textures/materials.
- **Sources**: Firebladedoge229
- **Confidence**: medium

### FStringPartTexturePackTablePre2022 / FStringPartTexturePackTable2022
- **Default**: (material texture mappings)
- **Optimized**: `""` (empty string)
- **What it does**: Clears part texture pack tables, effectively removing all material textures.
- **Sources**: catb0x, Firebladedoge229
- **Confidence**: high

### FStringTerrainMaterialTablePre2022 / FStringTerrainMaterialTable2022
- **Default**: (terrain texture mappings)
- **Optimized**: `""` (empty string)
- **What it does**: Clears terrain material texture tables. Removes terrain textures.
- **Sources**: catb0x, Firebladedoge229
- **Confidence**: high

### FIntTerrainArraySliceSize
- **Default**: varies
- **Optimized**: `0` (lowest) or `4` (low)
- **What it does**: Controls terrain texture resolution. `4` for low quality, `16`/`32`/`64` for higher.
- **Sources**: Dantezz025, Firebladedoge229
- **Confidence**: high

---

## 6. GEOMETRY / LOD FLAGS

### DFIntCSGLevelOfDetailSwitchingDistance
- **Default**: `250`
- **Optimized**: `0` (max perf) or `250` (balanced)
- **What it does**: Distance at which meshes/unions switch to lowest LOD. `0` = always lowest detail.
- **Sources**: catb0x, Dantezz025, Firebladedoge229, Voidstrap
- **Confidence**: high
- **[ALLOWLISTED]** (Geometry)

### DFIntCSGLevelOfDetailSwitchingDistanceL12
- **Default**: `500`
- **Optimized**: `0` or `500`
- **What it does**: Distance for LOD level 1→2 switching.
- **Sources**: catb0x, Dantezz025, Firebladedoge229, Voidstrap
- **Confidence**: high
- **[ALLOWLISTED]** (Geometry)

### DFIntCSGLevelOfDetailSwitchingDistanceL23
- **Default**: `2000`
- **Optimized**: `0` or `750`
- **What it does**: Distance for LOD level 2→3 switching.
- **Sources**: catb0x, Dantezz025, Firebladedoge229, Voidstrap
- **Confidence**: high
- **[ALLOWLISTED]** (Geometry)

### DFIntCSGLevelOfDetailSwitchingDistanceL34
- **Default**: `3000`
- **Optimized**: `0` or `1000`
- **What it does**: Distance for LOD level 3→4 switching.
- **Sources**: catb0x, Dantezz025, Firebladedoge229, Voidstrap
- **Confidence**: high
- **[ALLOWLISTED]** (Geometry)

### DFIntCSGv2LodsToGenerate
- **Default**: varies
- **Optimized**: `0`
- **What it does**: Number of CSG v2 LODs to generate. `0` = no LODs = lowest mesh quality.
- **Sources**: Firebladedoge229
- **Confidence**: medium

### FIntRenderMeshOptimizeVertexBuffer
- **Default**: varies
- **Optimized**: `1`
- **What it does**: Optimizes vertex buffers for meshes.
- **Sources**: Firebladedoge229 gist comment
- **Confidence**: medium

---

## 7. GRASS & ENVIRONMENT FLAGS

### FIntFRMMinGrassDistance
- **Default**: varies
- **Optimized**: `0`
- **What it does**: Minimum grass rendering distance. `0` = no grass at all.
- **Sources**: catb0x, Dantezz025, Firebladedoge229, Voidstrap
- **Confidence**: high
- **[ALLOWLISTED]** (Rendering)

### FIntFRMMaxGrassDistance
- **Default**: varies
- **Optimized**: `0`
- **What it does**: Maximum grass rendering distance. `0` = no grass.
- **Sources**: catb0x, Dantezz025, Firebladedoge229, Voidstrap
- **Confidence**: high
- **[ALLOWLISTED]** (Rendering)

### FIntRenderGrassDetailStrands
- **Default**: varies
- **Optimized**: `0`
- **What it does**: Number of grass detail strands. `0` = none.
- **Sources**: catb0x, Dantezz025
- **Confidence**: high

### FIntRenderGrassHeightScaler
- **Default**: varies
- **Optimized**: `0`
- **What it does**: Grass height scaling factor. `0` = no grass.
- **Sources**: Firebladedoge229 gist comment
- **Confidence**: medium

### FIntRenderGrassDensityMax / FIntRenderGrassDensityMin
- **Default**: varies
- **Optimized**: `0`
- **What it does**: Grass density range. `0` for both = no grass.
- **Sources**: Firebladedoge229 gist comment
- **Confidence**: medium

### FFlagGlobalWindActivated / FFlagGlobalWindRendering
- **Default**: `true`
- **Optimized**: `False`
- **What it does**: Disables wind simulation and rendering. Removes wind effects on grass/particles.
- **Sources**: Dantezz025, Firebladedoge229
- **Confidence**: high

---

## 8. POST-PROCESSING & EFFECTS FLAGS

### FFlagDisablePostFx
- **Default**: `false`
- **Optimized**: `True`
- **What it does**: Disables ALL post-processing effects (bloom, depth of field, sunrays, etc.). Major performance boost.
- **Sources**: catb0x, Dantezz025, Firebladedoge229, gI0baI, Voidstrap
- **Confidence**: high

### FIntDebugForceMSAASamples
- **Default**: `0` (auto)
- **Optimized**: `0` (disabled) or `-1` (off)
- **What it does**: Forces MSAA anti-aliasing sample count. `0` = disabled, values: `0`, `1`, `2`, `4`, `8`, `16`.
- **Sources**: catb0x, Dantezz025, Firebladedoge229, gI0baI, Voidstrap
- **Confidence**: high
- **[ALLOWLISTED]** (Rendering)

### FFlagDebugSSAOForce
- **Default**: `false`
- **Optimized**: `False`
- **What it does**: Disables Screen Space Ambient Occlusion.
- **Sources**: Firebladedoge229
- **Confidence**: high

### FIntSSAOMipLevels
- **Default**: varies
- **Optimized**: `0`
- **What it does**: SSAO mipmap levels. `0` = lowest quality SSAO.
- **Sources**: Firebladedoge229, Firebladedoge229 gist comment
- **Confidence**: medium

### FIntSSAO
- **Default**: varies
- **Optimized**: `0`
- **What it does**: SSAO intensity. `0` = disabled.
- **Sources**: Firebladedoge229 gist comment
- **Confidence**: medium

---

## 9. GRAPHICS QUALITY & RENDER DISTANCE FLAGS

### DFIntDebugFRMQualityLevelOverride
- **Default**: `-1` (auto)
- **Optimized**: `1` (lowest)
- **What it does**: Forces FRM (Fast Rendering Manager) quality level. `1` = lowest quality, highest performance. Works while allowing render distance changes.
- **Sources**: catb0x, Dantezz025, Firebladedoge229, Voidstrap
- **Confidence**: high
- **[ALLOWLISTED]** (Rendering)

### FIntRomarkStartWithGraphicQualityLevel
- **Default**: `-1` (auto)
- **Optimized**: `1` (lowest)
- **What it does**: Sets the starting graphics quality level on launch. `1` = lowest.
- **Sources**: Dantezz025, Firebladedoge229, gI0baI
- **Confidence**: high

### DFIntDebugRestrictGCDistance
- **Default**: varies
- **Optimized**: `1`
- **What it does**: Restricts garbage collection distance — reduces render distance for performance.
- **Sources**: Firebladedoge229
- **Confidence**: medium

### DFIntMaxRenderDistance
- **Default**: varies
- **Optimized**: `500`
- **What it does**: Maximum render distance in studs. Lower = less to render.
- **Sources**: Firebladedoge229 gist comment
- **Confidence**: medium

### DFFlagDisableDPIScale
- **Default**: `false`
- **Optimized**: `False` (catb0x) / `True` (Dantezz025)
- **What it does**: When `True`, preserves rendering quality at high DPI (fixes blurry scaling). When `False`, uses DPI scaling for lower res = better perf.
- **Sources**: catb0x, Dantezz025, gI0baI, Voidstrap
- **Confidence**: high
- **[ALLOWLISTED]** (Rendering)

### FFlagDebugSkyGray
- **Default**: `false`
- **Optimized**: `True`
- **What it does**: Replaces sky with plain gray. Only affects games with default skybox. Reduces sky rendering.
- **Sources**: catb0x, Dantezz025, Firebladedoge229
- **Confidence**: high
- **[ALLOWLISTED]** (Rendering)

---

## 10. MEMORY & GC TUNING FLAGS

### DFIntMemoryUtilityCurveBaseHundrethsPercent
- **Default**: varies
- **Optimized**: `10000`
- **What it does**: Base memory utility curve percentage. Controls memory allocation aggressiveness.
- **Sources**: Firebladedoge229 gist comment
- **Confidence**: low

### DFIntMemoryUtilityCurveTotalMemoryReserve
- **Default**: varies
- **Optimized**: `0`
- **What it does**: Total memory reserve. `0` = no reserve, allows full memory usage.
- **Sources**: Firebladedoge229 gist comment
- **Confidence**: low

### DFIntMemoryUtilityCurveNumSegments
- **Default**: varies
- **Optimized**: `100`
- **What it does**: Number of segments in memory utility curve.
- **Sources**: Firebladedoge229 gist comment
- **Confidence**: low

### FFlagLuaAppEnableLowMemoryMode
- **Default**: `false`
- **Optimized**: `true`
- **What it does**: Enables low memory mode — reduces game quality for low-RAM PCs.
- **Sources**: Voidstrap.org
- **Confidence**: medium

### DFFlagPerformanceControlEnableMemoryProbing3
- **Default**: `false`
- **Optimized**: `True`
- **What it does**: Enables memory probing for performance control system.
- **Sources**: Firebladedoge229 gist comment
- **Confidence**: low

### DFIntGCJobFrequencyMs
- **Default**: varies
- **Optimized**: `250`
- **What it does**: Garbage collection job frequency in milliseconds. Lower = more frequent GC, less memory spike.
- **Sources**: Voidstrap.org
- **Confidence**: medium

### DFFlagHttpCacheCleanBasedOnMemory
- **Default**: `false`
- **Optimized**: `True`
- **What it does**: Cleans HTTP cache based on memory pressure. Prevents cache from eating RAM.
- **Sources**: Firebladedoge229 gist comment
- **Confidence**: low

### FIntMeshContentProviderForceCacheSize
- **Default**: varies
- **Optimized**: `536870912` (512MB)
- **What it does**: Mesh content provider cache size in bytes. Larger = fewer mesh reloads.
- **Sources**: Firebladedoge229 gist comment
- **Confidence**: low

### FIntDefaultMeshCacheSizeMB
- **Default**: varies
- **Optimized**: `1024`
- **What it does**: Default mesh cache size in MB.
- **Sources**: Firebladedoge229 gist comment
- **Confidence**: low

---

## 11. ASSET PRELOADING FLAGS

### DFIntAssetPreloading
- **Default**: varies
- **Optimized**: `2147483647`
- **What it does**: Controls asset preloading aggressiveness. Max value = preload everything possible.
- **Sources**: Firebladedoge229 gist comment
- **Confidence**: low

### DFIntNumAssetsMaxToPreload
- **Default**: varies
- **Optimized**: `2147483647`
- **What it does**: Maximum number of assets to preload. Max value = preload all.
- **Sources**: Firebladedoge229 gist comment
- **Confidence**: low

---

## 12. THREADING & CPU FLAGS

### FFlagRenderCheckThreading / FFlagDebugCheckRenderThreading / FFlagRenderDebugCheckThreading2
- **Default**: `false`
- **Optimized**: `True` (all three)
- **What it does**: Enables multi-threaded rendering checks — effectively enables hyperthreading for rendering.
- **Sources**: catb0x, Dantezz025, Firebladedoge229 gist comment
- **Confidence**: medium

### FIntRuntimeMaxNumOfThreads
- **Default**: varies
- **Optimized**: `2400` or `4000000`
- **What it does**: Maximum number of runtime threads. Higher = more parallelism.
- **Sources**: Dantezz025, Firebladedoge229 gist comment
- **Confidence**: medium

### FIntTaskSchedulerThreadMin
- **Default**: varies
- **Optimized**: `3`
- **What it does**: Minimum task scheduler threads.
- **Sources**: Dantezz025, Firebladedoge229 gist comment
- **Confidence**: medium

### FIntTaskSchedulerThreadMax / FIntTaskSchedulerAutoThreadLimit
- **Default**: varies
- **Optimized**: `8`
- **What it does**: Maximum task scheduler threads. Match to CPU core count.
- **Sources**: Firebladedoge229 gist comment
- **Confidence**: medium

### DFIntExtraThreadsAmountC / DFIntExtraThreadsAmountG / DFIntExtraThreadsAmountR
- **Default**: varies
- **Optimized**: `8` each
- **What it does**: Extra threads for compute/graphics/render workloads.
- **Sources**: Firebladedoge229 gist comment
- **Confidence**: low

### FFlagMultiThreadedPhysics2
- **Default**: `false`
- **Optimized**: `True`
- **What it does**: Enables multi-threaded physics simulation.
- **Sources**: Firebladedoge229 gist comment
- **Confidence**: medium

---

## 13. NETWORK / PING FLAGS

### DFIntConnectionMTUSize
- **Default**: `1400`
- **Optimized**: `900`-`1400` (lower = smaller packets, less fragmentation)
- **What it does**: Maximum transmission unit size. Lower values reduce packet fragmentation.
- **Sources**: Dantezz025, Voidstrap
- **Confidence**: medium

### FFlagOptimizeNetwork / FFlagOptimizeNetworkRouting / FFlagOptimizeNetworkTransport
- **Default**: `false`
- **Optimized**: `True` (all three)
- **What it does**: Enables network optimization flags. Reduces latency and improves routing.
- **Sources**: Dantezz025, Firebladedoge229 gist comment
- **Confidence**: medium

### DFIntNetworkPrediction / DFIntNetworkLatencyTolerance
- **Default**: varies
- **Optimized**: `1` / `1`
- **What it does**: Controls network prediction and latency tolerance. Lower = more responsive but may cause jitter.
- **Sources**: Dantezz025, Voidstrap
- **Confidence**: medium

### DFIntRakNetResendBufferArrayLength
- **Default**: varies
- **Optimized**: `128`
- **What it does**: RakNet resend buffer size. Higher = more reliable delivery.
- **Sources**: Dantezz025, Voidstrap
- **Confidence**: medium

### DFIntRakNetResendTimeoutMS
- **Default**: varies
- **Optimized**: `200`-`300`
- **What it does**: RakNet resend timeout in ms. Lower = faster retries.
- **Sources**: Voidstrap
- **Confidence**: medium

---

## 14. TELEMETRY & OVERHEAD FLAGS

### FFlagDebugDisableTelemetryEphemeralCounter / EphemeralStat / EventIngest / Point / V2Counter / V2Event / V2Stat
- **Default**: `false` (all)
- **Optimized**: `True` (all seven)
- **What it does**: Disables Roblox telemetry data collection. Reduces background CPU/network usage.
- **Sources**: Dantezz025, Firebladedoge229, gI0baI
- **Confidence**: high

### FFlagAdServiceEnabled
- **Default**: `true`
- **Optimized**: `False`
- **What it does**: Disables in-game advertisements and ad portals. Removes ad rendering overhead.
- **Sources**: Dantezz025, Firebladedoge229, gI0baI
- **Confidence**: high

---

## 15. UI OPTIMIZATION FLAGS

### FFlagCoreGuiTypeSelfViewPresent
- **Default**: `true`
- **Optimized**: `False`
- **What it does**: Disables the self-view (webcam avatar overlay). Reduces UI rendering.
- **Sources**: catb0x, Dantezz025
- **Confidence**: high

### FIntRobloxGuiBlurIntensity
- **Default**: `24`
- **Optimized**: `0`
- **What it does**: Disables blur effect on loading/disconnect screens.
- **Sources**: Dantezz025, Firebladedoge229, gI0baI
- **Confidence**: high

### FFlagDebugDontRenderScreenGui
- **Default**: `false`
- **Optimized**: `True`
- **What it does**: Stops rendering screen GUIs. Extreme — removes all in-game UI.
- **Sources**: Dantezz025, Firebladedoge229
- **Confidence**: high

### FFlagEnableCommandAutocomplete
- **Default**: `true`
- **Optimized**: `False`
- **What it does**: Disables command autocomplete in dev console.
- **Sources**: Dantezz025, Firebladedoge229
- **Confidence**: medium

### FIntViewportFrameMaxSize
- **Default**: varies
- **Optimized**: `0`
- **What it does**: Disables ViewportFrames (3D previews in UI). Reduces render overhead.
- **Sources**: Firebladedoge229
- **Confidence**: medium

### FIntFullscreenTitleBarTriggerDelayMillis
- **Default**: varies
- **Optimized**: `2147483647`
- **What it does**: Effectively disables the fullscreen title bar from appearing on mouse hover.
- **Sources**: Dantezz025, Firebladedoge229
- **Confidence**: high

### DFIntAnimationLodFacsDistanceMin / Max / VisibilityDenominator
- **Default**: varies
- **Optimized**: `0` (all three)
- **What it does**: Disables dynamic head/face animations. Reduces animation processing.
- **Sources**: Dantezz025, Firebladedoge229
- **Confidence**: high

---

## 16. COMPILED "POTATO MODE" PRESET (Maximum Performance)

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
  "FIntSSAOMipLevels": "0",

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

### Allowlisted-Only Subset (Safe to Use)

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

## SOURCE URLS

| Source | URL |
|--------|-----|
| catb0x/Roblox-Potato-FFlags | https://github.com/catb0x/Roblox-Potato-FFlags |
| Dantezz025/Roblox-Fast-Flags | https://github.com/Dantezz025/Roblox-Fast-Flags |
| Firebladedoge229 Performance Gist | https://gist.github.com/Firebladedoge229/917827fdd94bbec986b503fafb7fb8ba |
| gI0baI/fast-flags | https://github.com/gI0baI/fast-flags |
| RuskyDev/bloxstrap-optimization-flags | https://github.com/RuskyDev/bloxstrap-optimization-flags |
| Voidstrap Fast Flags Guide | https://voidstrap.org/fast-flags/ |
| Roblox DevForum Allowlist | https://devforum.roblox.com/t/allowlist-for-local-client-configuration-via-fast-flags/3966569 |
| MaximumADHD/Roblox-FFlag-Tracker | https://github.com/MaximumADHD/Roblox-FFlag-Tracker |
