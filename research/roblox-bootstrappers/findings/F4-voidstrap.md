# F4: Voidstrap — FastFlag Injection & Bootstrapper Source Code Analysis

**Repository**: https://github.com/KloBraticc/Voidstrap
**Language**: C# / .NET (WPF)
**License**: MIT (fork of Bloxstrap by pizzaboxer)
**Status**: Active (v1.1.0.5)
**Stars**: 28 | **Forks**: 7

---

## 1. FastFlagManager — Core Injection System

### Claim: FastFlags are injected via `ClientAppSettings.json` in the Roblox version directory

**Exact source** (`Bloxstrap/FastFlagManager.cs`):
```csharp
public class FastFlagManager : JsonManager<Dictionary<string, object>>
{
    public override string FileLocation => Path.Combine(Paths.Mods, "ClientSettings\\ClientAppSettings.json");

    public bool Changed => !OriginalProp.SequenceEqual(Prop);

    public void SetValue(string key, object? value)
    {
        if (value is null)
        {
            if (Prop.ContainsKey(key))
                App.Logger.WriteLine(LOG_IDENT, $"Deletion of '{key}' is pending");
            Prop.Remove(key);
        }
        else
        {
            Prop[key] = value.ToString()!;
        }
    }

    public string? GetValue(string key)
    {
        if (Prop.TryGetValue(key, out object? value) && value is not null)
            return value.ToString();
        return null;
    }

    public void SetPreset(string prefix, object? value)
    {
        foreach (var pair in PresetFlags.Where(x => x.Key.StartsWith(prefix)))
            SetValue(pair.Value, value);
    }
}
```

**URL**: https://raw.githubusercontent.com/KloBraticc/Voidstrap/main/Bloxstrap/FastFlagManager.cs
**Confidence**: HIGH

**How it works**: FastFlags are stored as a `Dictionary<string, object>` and serialized to `ClientSettings/ClientAppSettings.json` inside the Roblox mods folder. During `ApplyModifications()`, this file is copied into the active Roblox version directory, overwriting Roblox's own settings.

---

### Claim: The FastFlag file is copied into Roblox during the `ApplyModifications()` phase

**Exact source** (`Bloxstrap/Bootstrapper.cs` → `ApplyModifications()`):
```csharp
foreach (string file in Directory.GetFiles(Paths.Mods, "*.*", SearchOption.AllDirectories))
{
    string rel = file.Substring(Paths.Mods.Length + 1);

    if (!App.Settings.Prop.UseFastFlagManager &&
        string.Equals(rel, "ClientSettings\\ClientAppSettings.json",
            StringComparison.OrdinalIgnoreCase)) continue;

    modFolderFiles.Add(rel);
    string src = Path.Combine(Paths.Mods, rel);
    string dest = Path.Combine(_latestVersionDirectory, rel);

    if (File.Exists(dest) && MD5Hash.FromFile(src) == MD5Hash.FromFile(dest))
        continue;

    Directory.CreateDirectory(Path.GetDirectoryName(dest)!);
    Filesystem.AssertReadOnly(dest);
    File.Copy(src, dest, true);
}
```

**URL**: https://raw.githubusercontent.com/KloBraticc/Voidstrap/main/Bloxstrap/Bootstrapper.cs
**Confidence**: HIGH

---

## 2. Performance-Related FastFlag Presets

### Claim: Voidstrap has 200+ mapped FastFlag presets covering rendering, networking, CPU, memory, and telemetry

**Exact source** (`Bloxstrap/FastFlagManager.cs` → `PresetFlags` dictionary):

Key performance categories:

#### CPU/Core Threading Flags
```csharp
// Hyper Threading
{ "Hyper.Threading1", "FFlagDebugCheckRenderThreading" },
{ "Hyper.Threading2", "FFlagRenderDebugCheckThreading2" },

// Cpu Threads
{ "Rendering.CpuThreads", "DFIntRuntimeConcurrency" },

// Force Logical Processors
{ "System.CpuCore1", "DFIntInterpolationNumParallelTasks" },
{ "System.CpuCore2", "DFIntMegaReplicatorNumParallelTasks" },
{ "System.CpuCore3", "DFIntNetworkClusterPacketCacheNumParallelTasks" },
{ "System.CpuCore4", "DFIntReplicationDataCacheNumParallelTasks" },
{ "System.CpuCore5", "FIntLuaGcParallelMinMultiTasks" },
{ "System.CpuCore6", "FIntSmoothClusterTaskQueueMaxParallelTasks" },
{ "System.CpuCore7", "DFIntPhysicsReceiveNumParallelTasks" },
{ "System.CpuCore8", "FIntTaskSchedulerAutoThreadLimit" },
{ "System.CpuCore9", "FIntSimWorldTaskQueueParallelTasks" },
{ "System.CpuThreads", "DFIntRuntimeConcurrency" },
{ "System.CpuCoreMinThreadCount", "FIntTaskSchedulerAsyncTasksMinimumThreadCount" },
```

#### GPU Culling Flags
```csharp
{ "System.GpuCulling", "FFlagFastGPULightCulling3" },
{ "System.CpuCulling", "FFlagDebugForceFSMCPULightCulling" },
```

#### Rendering Optimization Flags
```csharp
// Task Scheduler Avoid sleep
{ "Rendering.AvoidSleep", "DFFlagTaskSchedulerAvoidSleep" },

// Limit Framerate
{ "Rendering.LimitFramerate", "FFlagTaskSchedulerLimitTargetFpsTo2402" },
{ "Rendering.Framerate", "DFIntTaskSchedulerTargetFps" },

// Disable PostFX
{ "Rendering.DisablePostFX", "FFlagDisablePostFx" },

// No Shadows
{ "Rendering.Pause.Voxelizer", "DFFlagDebugPauseVoxelizer" },
{ "Rendering.ShadowIntensity", "FIntRenderShadowIntensity" },

// Prerender
{ "Rendering.Prerender", "FFlagMovePrerender" },
{ "Rendering.PrerenderV2", "FFlagMovePrerenderV2" },

// Minimal Rendering
{ "Rendering.MinimalRendering", "FFlagDebugRenderingSetDeterministic" },

// Dynamic Resolution
{ "Rendering.Dynamic.Resolution", "DFIntDebugDynamicRenderKiloPixels" },
```

#### Memory & GC Flags
```csharp
{ "Memory.Probe", "DFFlagPerformanceControlEnableMemoryProbing3" },

// Optimize CFrame updates
{ "OptimizeCFrameUpdates", "FFlagOptimizeCFrameUpdates4" },
{ "OptimizeCFrameUpdatesIC", "FFlagOptimizeCFrameUpdatesIC4" },
```

#### Network Optimization Flags
```csharp
// Less lag spikes
{ "Network.DefaultBps", "DFIntBandwidthManagerApplicationDefaultBps" },
{ "Network.MaxWorkCatchupMs", "DFIntBandwidthManagerDataSenderMaxWorkCatchupMs" },

// Load Faster (Preloading)
{ "Network.MeshPreloadding", "DFFlagEnableMeshPreloading2" },
{ "Network.MaxAssetPreload", "DFIntNumAssetsMaxToPreload" },

// Better Packet Sending
{ "Network.BetterPacketSending1", "DFIntNetworkStopProducingPacketsToProcessThresholdMs" },
{ "Network.BetterPacketSending2", "DFIntMaxWaitTimeBeforeForcePacketProcessMS" },
{ "Network.BetterPacketSending3", "DFIntClientPacketMaxDelayMs" },
{ "Network.BetterPacketSending4", "DFIntClientPacketMinMicroseconds" },
{ "Network.BetterPacketSending5", "DFIntClientPacketExcessMicroseconds" },
{ "Network.BetterPacketSending6", "DFIntClientPacketMaxFrameMicroseconds" },

// MTU Size
{ "Network.Mtusize", "DFIntConnectionMTUSize" },

// Large Replicator
{ "Network.EnableLargeReplicator", "FFlagLargeReplicatorEnabled7" },
{ "Network.LargeReplicatorWrite", "FFlagLargeReplicatorWrite5" },
{ "Network.LargeReplicatorRead", "FFlagLargeReplicatorRead5" },
```

#### Texture Quality Flags
```csharp
{ "Rendering.TextureQuality.Level", "DFIntTextureQualityOverride" },
{ "Rendering.TextureQuality.OverrideEnabled", "DFFlagTextureQualityOverrideEnabled" },
{ "Rendering.TextureSkipping.Skips", "FIntDebugTextureManagerSkipMips" },
{ "Rendering.TerrainTextureQuality", "FIntTerrainArraySliceSize" },
{ "Rendering.RemoveTexture1", "FFlagTextureUseACR3" },
{ "Rendering.RemoveTexture2", "FIntTextureUseACRHundredthPercent" },
```

#### Telemetry Disabling Flags
```csharp
{ "Telemetry.GraphicsQualityUsage", "DFFlagGraphicsQualityUsageTelemetry" },
{ "Telemetry.GpuVsCpuBound", "DFFlagGpuVsCpuBoundTelemetry" },
{ "Telemetry.V2FrameRateMetrics", "DFFlagEnableTelemetryV2FRMStats" },
// ... 40+ telemetry flags total
```

**URL**: https://raw.githubusercontent.com/KloBraticc/Voidstrap/main/Bloxstrap/FastFlagManager.cs
**Confidence**: HIGH

---

## 3. CPU Core Limiter (Voidstrap-Unique)

### Claim: Voidstrap has a dedicated `CpuCoreLimiter` class for setting process CPU affinity

**Exact source** (`Bloxstrap/CpuCoreLimiter.cs`):
```csharp
public static class CpuCoreLimiter
{
    public static void SetCpuCoreLimit(int coreCount)
    {
        if (!RuntimeInformation.IsOSPlatform(OSPlatform.Windows))
        {
            Console.WriteLine("CPU affinity setting is only supported on Windows.");
            return;
        }

        int maxCores = Environment.ProcessorCount;
        if (coreCount < 1) coreCount = 1;
        else if (coreCount > maxCores) coreCount = maxCores;

        try
        {
            long affinityMask = 0;
            for (int i = 0; i < coreCount; i++)
            {
                affinityMask |= 1L << i;
            }

            Process currentProcess = Process.GetCurrentProcess();
            currentProcess.ProcessorAffinity = (IntPtr)affinityMask;
        }
        catch (Exception ex)
        {
            Console.WriteLine("Failed to set CPU affinity.");
            Console.WriteLine($"Error: {ex.Message}");
        }
    }
}
```

**URL**: https://raw.githubusercontent.com/KloBraticc/Voidstrap/main/Bloxstrap/CpuCoreLimiter.cs
**Confidence**: HIGH

**Difference from Bloxstrap**: Bloxstrap does NOT have a `CpuCoreLimiter.cs` file. This is a Voidstrap-specific addition.

---

## 4. Process Priority Management

### Claim: Voidstrap sets Roblox process priority based on user config, supporting Realtime/High/AboveNormal/Normal/BelowNormal/Idle

**Exact source** (`Bloxstrap/Bootstrapper.cs` → `TryApplyPriorityAsync()`):
```csharp
private static async Task TryApplyPriorityAsync(
    Process proc, string logIdent, CancellationToken ct)
{
    await Task.Delay(1100, ct).ConfigureAwait(false);
    proc.Refresh();
    if (proc.HasExited) return;

    string pname = App.Settings.Prop?.PriorityLimit ?? "Normal";
    var newPriority = pname switch
    {
        "Realtime" => ProcessPriorityClass.RealTime,
        "High" => ProcessPriorityClass.High,
        "Above Normal" => ProcessPriorityClass.AboveNormal,
        "Below Normal" => ProcessPriorityClass.BelowNormal,
        "Low" => ProcessPriorityClass.Idle,
        _ => ProcessPriorityClass.Normal
    };

    proc.PriorityClass = newPriority;
}
```

**URL**: https://raw.githubusercontent.com/KloBraticc/Voidstrap/main/Bloxstrap/Bootstrapper.cs
**Confidence**: HIGH

---

## 5. Runtime CPU Monitoring & Dynamic Priority Boosting

### Claim: Voidstrap monitors CPU usage per-process and boosts priority when CPU exceeds 80% threshold

**Exact source** (`Bloxstrap/Bootstrapper.cs` → `MonitorProcessCpu()`):
```csharp
private const float CpuHighThreshold = 80f;

private static async Task MonitorProcessCpu(
    Process process,
    Dictionary<int, PerformanceCounter> cpuCounters,
    CancellationToken token)
{
    process.Refresh();

    if (!cpuCounters.ContainsKey(process.Id))
    {
        var ctr = new PerformanceCounter(
            "Process", "% Processor Time", process.ProcessName, true);
        ctr.NextValue();
        cpuCounters[process.Id] = ctr;
    }

    await Task.Delay(300, token);

    float cpu = cpuCounters[process.Id].NextValue() / Environment.ProcessorCount;
    if (cpu > CpuHighThreshold)
        process.PriorityClass = ProcessPriorityClass.AboveNormal;

    try { process.PriorityBoostEnabled = true; } catch { }
    SetPriorityClass(process.Handle, PROCESS_MODE_BACKGROUND_END);
}
```

**URL**: https://raw.githubusercontent.com/KloBraticc/Voidstrap/main/Bloxstrap/Bootstrapper.cs
**Confidence**: HIGH

---

## 6. Runtime Working Set & Affinity Optimization

### Claim: Voidstrap applies runtime optimizations including CPU affinity mask and working set size management

**Exact source** (`Bloxstrap/Bootstrapper.cs` → `ApplyRuntimeOptimizations()`):
```csharp
private const int MinWorkingSetMB = 50;

[DllImport("kernel32.dll", SetLastError = true)]
private static extern bool SetProcessWorkingSetSize(IntPtr handle, IntPtr min, IntPtr max);

private static void ApplyRuntimeOptimizations(Process process)
{
    int cores = Environment.ProcessorCount;
    long affinityMask = cores >= 64 ? -1L : (1L << cores) - 1;

    process.ProcessorAffinity = (IntPtr)affinityMask;

    ulong totalMem = new ComputerInfo().TotalPhysicalMemory;
    long maxWS = totalMem switch
    {
        var t when t > 64UL * 1024 * 1024 * 1024 => 32L * 1024 * 1024 * 1024,
        var t when t > 32UL * 1024 * 1024 * 1024 => 16L * 1024 * 1024 * 1024,
        var t when t > 16UL * 1024 * 1024 * 1024 => 8L * 1024 * 1024 * 1024,
        var t when t > 8UL * 1024 * 1024 * 1024  => 4L * 1024 * 1024 * 1024,
        _ => 2L * 1024 * 1024 * 1024
    };

    process.MaxWorkingSet = new IntPtr(Math.Min(maxWS, (long)IntPtr.MaxValue));
    process.MinWorkingSet = new IntPtr(MinWorkingSetMB * 1024 * 1024);
}
```

**URL**: https://raw.githubusercontent.com/KloBraticc/Voidstrap/main/Bloxstrap/Bootstrapper.cs
**Confidence**: HIGH

---

## 7. CPU Core Limit Watcher

### Claim: Voidstrap watches and enforces CPU core limits on the Roblox process in real-time

**Exact source** (`Bloxstrap/Bootstrapper.cs` → `StartCpuLimitWatcherIfNeeded()`):
```csharp
private void StartCpuLimitWatcherIfNeeded()
{
    var priority = App.Settings.Prop?.SelectedCpuPriority;
    if (string.IsNullOrEmpty(priority) ||
        priority.Equals("Automatic", StringComparison.OrdinalIgnoreCase)) return;

    _cpuWatcherCts?.Cancel();
    _cpuWatcherCts = new CancellationTokenSource();
    var token = _cpuWatcherCts.Token;

    Task.Run(async () =>
    {
        var seenPids = new HashSet<int>();
        while (!token.IsCancellationRequested)
        {
            var parts = App.Settings.Prop.SelectedCpuPriority.Split(' ');
            if (int.TryParse(parts[0], out int coreCount) && coreCount > 0)
            {
                int total = Environment.ProcessorCount;
                coreCount = Math.Clamp(coreCount, 1, total);
                long mask = (1L << coreCount) - 1;

                foreach (var proc in Process.GetProcessesByName(ProcRobloxPlayer))
                {
                    try
                    {
                        if (!seenPids.Contains(proc.Id) && !proc.HasExited)
                        {
                            proc.ProcessorAffinity = (IntPtr)mask;
                            seenPids.Add(proc.Id);
                        }
                    }
                    catch (Exception ex) { /* log */ }
                    finally { proc.Dispose(); }
                }
            }
            await Task.Delay(5000, token);
        }
    }, token);
}
```

**URL**: https://raw.githubusercontent.com/KloBraticc/Voidstrap/main/Bloxstrap/Bootstrapper.cs
**Confidence**: HIGH

---

## 8. Background Mode & Memory Cleaner

### Claim: Voidstrap uses Windows background mode APIs and periodic memory cleaning

**Exact source** (`Bloxstrap/Bootstrapper.cs`):
```csharp
private const uint PROCESS_MODE_BACKGROUND_BEGIN = 0x00100000;
private const uint PROCESS_MODE_BACKGROUND_END   = 0x00200000;

[DllImport("kernel32.dll", SetLastError = true)]
private static extern bool SetPriorityClass(IntPtr handle, uint priorityClass);

// In MonitorProcessCpu:
SetPriorityClass(process.Handle, PROCESS_MODE_BACKGROUND_END);
```

**Memory Cleaner** (`Bootstrapper.cs`):
```csharp
private void RestartMemoryCleanerFromSettings()
{
    var settings = VoidstrapRobloxSettingsManager.Load();
    int seconds = settings.MemoryCleanerIntervalSeconds;

    _memoryCleanerTimer = new DispatcherTimer { Interval = TimeSpan.FromSeconds(seconds) };
    _memoryCleanerTimer.Tick += (_, __) =>
    {
        RobloxMemoryCleaner.CleanAllRobloxMemory();
    };
    _memoryCleanerTimer.Start();
}
```

**Working set trim in optimizer loop**:
```csharp
SetProcessWorkingSetSize(proc.Handle, (IntPtr)(-1), (IntPtr)(-1));
```

**URL**: https://raw.githubusercontent.com/KloBraticc/Voidstrap/main/Bloxstrap/Bootstrapper.cs
**Confidence**: HIGH

---

## 9. NVIDIA Profile Integration

### Claim: Voidstrap can modify NVIDIA driver profiles for Roblox-specific GPU settings

**Exact source** (`Bloxstrap/Integrations/NvidiaProfileHelpers.cs`):
```csharp
internal static class NvidiaProfileHelpers
{
    public static string GetEnum(
        List<NvidiaEditorEntry> entries,
        uint settingId,
        IList<string> uiValues,
        IList<int> driverValues,
        int defaultIndex)
    {
        var entry = Find(entries, settingId);
        if (entry == null) return uiValues[defaultIndex];
        if (!int.TryParse(entry.Value, out var raw)) return uiValues[defaultIndex];
        int index = driverValues.IndexOf(raw);
        return index >= 0 ? uiValues[index] : uiValues[defaultIndex];
    }

    public static void SetEnum(...)
    public static bool GetBool(List<NvidiaEditorEntry> entries, uint settingId)
    public static void SetBool(List<NvidiaEditorEntry> entries, uint settingId, bool value)
}
```

**Model** (`Bloxstrap/Models/NvidiaProfileSettings.cs`):
```csharp
public class NvidiaEditorEntry : INotifyPropertyChanged
{
    public string Name { get; set; } = "";
    public string SettingId { get; set; } = "";  // e.g. "0x10941234"
    public string Value { get; set; } = "";
    public string ValueType { get; set; } = "Dword";
}
```

**URL**: https://raw.githubusercontent.com/KloBraticc/Voidstrap/main/Bloxstrap/Integrations/NvidiaProfileHelpers.cs
**Confidence**: HIGH

---

## 10. Lighting FX Overlay System (Voidstrap-Unique)

### Claim: Voidstrap has a custom GPU-accelerated lighting overlay with glow, vignette, auto-exposure, film grain, FXAA, and dynamic resolution

**Exact source** (`Bloxstrap/Extensions/ProgramGrafics.cs`):
```csharp
public class FxSettings
{
    public bool Glow, Vignette, AutoExposure;
    public bool FilmGrain, FXAA = true;
    public bool PerformanceMode, DynamicResolution = true;
    public int MinScale = 1;
    public int MaxScale = 3;
    public double GlowAmt = 1.2;
    public double VigAmt = 0.9;
    public double ExposureMin = 0.8;
    public double ExposureMax = 2.2;
    public double FilmGrainStrength = 0.12;
    public double GameBrightness = 1.0;
    public double FpsSmoothStrength = 0.12;
}

// Dynamic resolution based on motion
void UpdateDynamicResolution(FxSettings s)
{
    if (smoothMotion > 0.25 && dynamicScale < s.MaxScale)
        dynamicScale++;
    else if (smoothMotion < 0.05 && dynamicScale > s.MinScale)
        dynamicScale--;
    dynamicScale = Math.Clamp(dynamicScale, s.MinScale, s.MaxScale);
}

// Auto-exposure based on average luminance
if (s.AutoExposure)
{
    exposure = Math.Clamp(
        exposure * (1 - s.FpsSmoothStrength) +
        (0.6 / Math.Max(0.08, avgLum / 255.0)) * s.FpsSmoothStrength,
        s.ExposureMin, s.ExposureMax);
}

// FXAA anti-aliasing pass
unsafe void ApplyFXAA(WriteableBitmap bmp, int w, int h)
{
    for (int y = 1; y < h - 1; y++)
        for (int x = 1; x < w - 1; x++)
        {
            int edge = Math.Abs(p[i] - p[i + 4]) + Math.Abs(p[i] - p[i + stride]);
            if (edge > 48) { /* blend neighbors */ }
        }
}
```

**URL**: https://raw.githubusercontent.com/KloBraticc/Voidstrap/main/Bloxstrap/Extensions/ProgramGrafics.cs
**Confidence**: HIGH

---

## 11. Motion Blur Overlay (Voidstrap-Unique)

### Claim: Voidstrap implements camera-motion-aware motion blur via screen capture and temporal blending

**Exact source** (`Bloxstrap/Extensions/ProgramBlur.cs` → `TemporalSmoother`):
```csharp
internal sealed class TemporalSmoother
{
    private WriteableBitmap _previous;
    private readonly float _alpha;  // 0.78 default

    public WriteableBitmap Smooth(WriteableBitmap current)
    {
        if (_previous == null) { _previous = new WriteableBitmap(current); return current; }
        Blend(current, _previous, _alpha);
        _previous = new WriteableBitmap(current);
        return current;
    }

    private unsafe void Blend(WriteableBitmap cur, WriteableBitmap prev, float alpha)
    {
        int bytes = cur.PixelHeight * cur.BackBufferStride;
        byte* c = (byte*)cur.BackBuffer;
        byte* p = (byte*)prev.BackBuffer;
        for (int i = 0; i < bytes; i++)
            c[i] = (byte)(c[i] * (1f - alpha) + p[i] * alpha);
    }
}
```

**Motion Blur Effect** (`Bloxstrap/Extensions/MotionBlur.cs`):
```csharp
public sealed class MotionBlurEffect : IDisposable
{
    public unsafe void Apply(WriteableBitmap frame, double dirX, double dirY, double strength)
    {
        double keep = Math.Clamp(1.0 - strength, 0.1, 0.9);
        for (int y = 0; y < h; y++)
            for (int x = 0; x < w * 4; x += 4)
            {
                cRow[x] = (byte)(hRow[x] * keep + cRow[x] * (1 - keep));
                cRow[x + 1] = (byte)(hRow[x + 1] * keep + cRow[x + 1] * (1 - keep));
                cRow[x + 2] = (byte)(hRow[x + 2] * keep + cRow[x + 2] * (1 - keep));
            }
        Buffer.MemoryCopy(cur, hist, stride * h, stride * h);
    }
}
```

**URL**: https://raw.githubusercontent.com/KloBraticc/Voidstrap/main/Bloxstrap/Extensions/ProgramBlur.cs
**Confidence**: HIGH

---

## 12. WPF Software Rendering Mode

### Claim: Voidstrap can disable WPF hardware acceleration for the UI to reduce GPU contention with Roblox

**Exact source** (`Bloxstrap/App.xaml.cs`):
```csharp
if (Settings?.Prop?.WPFSoftwareRender == true)
{
    HardwareAcceleration.DisableAllAnimations();
    HardwareAcceleration.FreeMemory();
    HardwareAcceleration.OptimizeVisualRendering();
    HardwareAcceleration.DisableTransparencyEffects();
    HardwareAcceleration.MinimizeMemoryFootprint();
}
```

**URL**: https://raw.githubusercontent.com/KloBraticc/Voidstrap/main/Bloxstrap/App.xaml.cs
**Confidence**: HIGH

---

## 13. GC Memory Trimming Timer

### Claim: Voidstrap runs periodic GC.Collect() with LOH compaction every 5 seconds

**Exact source** (`Bloxstrap/App.xaml.cs` → `TrimTimer()`):
```csharp
private void TrimTimer()
{
    _memoryTrimCts = new CancellationTokenSource();
    CancellationToken token = _memoryTrimCts.Token;

    Task.Run(async () =>
    {
        while (!token.IsCancellationRequested)
        {
            if (DiscordClient != null)
            {
                GC.Collect();
                GC.WaitForPendingFinalizers();
                GC.Collect();
#if NET5_0_OR_GREATER
                System.Runtime.GCSettings.LargeObjectHeapCompactionMode =
                    System.Runtime.GCLargeObjectHeapCompactionMode.CompactOnce;
                GC.Collect();
#endif
            }
            await Task.Delay(TimeSpan.FromSeconds(5), token);
        }
    }, token);
}
```

**URL**: https://raw.githubusercontent.com/KloBraticc/Voidstrap/main/Bloxstrap/App.xaml.cs
**Confidence**: HIGH

---

## 14. AppSettings — Performance Configuration Properties

### Claim: Voidstrap exposes performance knobs through AppSettings with CPU priority, core limits, and optimization flags

**Exact source** (`Bloxstrap/Models/Persistable/AppSettings.cs`):
```csharp
public class AppSettings
{
    public string SelectedCpuPriority { get; set; } = "Automatic";
    public int MaxCpuCores { get; set; } = Environment.ProcessorCount;
    public int CpuCoreLimit { get; set; } = Environment.ProcessorCount;
    public string PriorityLimit { get; set; } = "Normal";
    public bool OptimizeRoblox { get; set; } = false;
    public bool OverClockCPU { get; set; } = false;
    public bool OverClockGPU { get; set; } = false;
    public bool WPFSoftwareRender { get; set; } = false;
    public bool ExclusiveFullscreen { get; set; } = false;
    public bool Fullbright { get; set; } = false;
    public bool MotionBlurOverlay { get; set; } = false;
    public bool DarkTextures { get; set; } = false;
    public bool DisableCrash { get; set; } = false;
    public bool DisableSplashScreen { get; set; } = true;
}
```

**URL**: https://raw.githubusercontent.com/KloBraticc/Voidstrap/main/Bloxstrap/Models/Persistable/AppSettings.cs
**Confidence**: HIGH

---

## 15. Multi-Segment Parallel Downloads

### Claim: Bootstrapper uses multi-part parallel downloads with ArrayPool for package fetching

**Exact source** (`Bloxstrap/Bootstrapper.cs` → `DownloadPackage()`):
```csharp
var tasks = Enumerable.Range(0, segs).Select(i =>
{
    long start = i * segSize;
    long end = i == segs - 1 ? contentLength - 1 : start + segSize - 1;

    return Task.Run(async () =>
    {
        var req = new HttpRequestMessage(HttpMethod.Get, url)
        {
            Headers = { Range = new RangeHeaderValue(start, end) }
        };
        using var res = await App.HttpClient.SendAsync(req, ...);

        byte[] buf = ArrayPool<byte>.Shared.Rent(bufferSize);
        try {
            int read;
            while ((read = await net.ReadAsync(buf.AsMemory(0, bufferSize), token)) > 0)
            {
                lock (fileLock) { fs.Position = pos; fs.Write(buf, 0, read); }
                pos += read;
                Interlocked.Add(ref totalRead, read);
            }
        }
        finally { ArrayPool<byte>.Shared.Return(buf); }
    }, token);
}).ToList();

await Task.WhenAll(tasks);
```

**URL**: https://raw.githubusercontent.com/KloBraticc/Voidstrap/main/Bloxstrap/Bootstrapper.cs
**Confidence**: HIGH

---

## 16. Voidstrap vs Bloxstrap — Key Differences

| Feature | Bloxstrap | Voidstrap |
|---------|-----------|-----------|
| CpuCoreLimiter class | No | Yes |
| Lighting FX Overlay (glow/vignette/FXAA) | No | Yes (`ProgramGrafics.cs`) |
| Motion Blur Overlay | No | Yes (`ProgramBlur.cs`, `MotionBlur.cs`) |
| CPU affinity watcher | Basic | Full `StartCpuLimitWatcherIfNeeded()` |
| Runtime optimizer loop | No | Yes (`OptimizerLoop` with CPU monitoring) |
| Working set management | No | Yes (`ApplyRuntimeOptimizations`) |
| PROCESS_MODE_BACKGROUND APIs | No | Yes |
| WPF Software Rendering mode | No | Yes (`HardwareAcceleration`) |
| GC LOH compaction timer | No | Yes (`TrimTimer`) |
| FastFlag preset count | ~100 | 200+ |
| Skybox system | No | Yes (auto-download skybox packs) |
| Fullbright toggle | No | Yes (BRDF texture patch) |
| Telemetry disable flags | Partial | Comprehensive (40+ flags) |
| NVIDIA profile editor | No | Yes (`NvidiaProfileHelpers`) |
| Crash handler disable | No | Yes |
| Process rename (EuroTrucks2) | No | Yes (anti-detection) |

---

## Summary of Anti-Stutter & Performance Techniques

1. **FastFlag injection** via `ClientAppSettings.json` — modifies 200+ engine flags at boot
2. **CPU affinity control** — limits/enforces which cores Roblox uses
3. **Process priority management** — sets Realtime/High/AboveNormal etc.
4. **Dynamic CPU boost** — auto-bumps to AboveNormal when CPU > 80%
5. **Working set management** — controls min/max working set sizes based on system RAM
6. **Background mode APIs** — uses `PROCESS_MODE_BACKGROUND_END` for priority elevation
7. **Memory cleaner timer** — periodic `RobloxMemoryCleaner.CleanAllRobloxMemory()`
8. **GC compaction** — 5-second GC.Collect with LOH compaction
9. **WPF software rendering** — prevents GPU contention between UI and game
10. **TaskScheduler sleep avoidance** — `DFFlagTaskSchedulerAvoidSleep`
11. **Dynamic resolution overlay** — scales rendering resolution based on motion
12. **Telemetry disabling** — 40+ flags to reduce background data collection
13. **Asset preloading** — mesh/sound/texture/font preloading flags
14. **Packet optimization** — fine-tuned network packet timing flags
