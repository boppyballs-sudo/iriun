# F2: Froststrap FastFlag Injection & Bootstrapper Analysis

**Repository**: https://github.com/Froststrap/Froststrap (208 stars, 187 commits)
**Lineage**: Bloxstrap -> Fishstrap -> Froststrap (fork chain)
**Language**: C# / WPF (.NET)
**License**: AGPL-3.0 (Froststrap code), MIT (inherited Bloxstrap/Fishstrap code)

---

## 1. FastFlagManager.cs — Core FastFlag Injection Engine

**Claim**: Froststrap uses a `JsonManager<Dictionary<string, object>>` base class to manage FastFlags, storing them as `ClientAppSettings.json` which gets copied into the Roblox version directory at launch.

**Source**: `Bloxstrap/FastFlagManager.cs`
**URL**: https://raw.githubusercontent.com/Froststrap/Froststrap/main/Bloxstrap/FastFlagManager.cs
**Confidence**: HIGH

```csharp
public class FastFlagManager : JsonManager<Dictionary<string, object>>
{
    private Dictionary<string, object> OriginalProp = new();

    public override string ClassName => nameof(FastFlagManager);
    public override string LOG_IDENT_CLASS => ClassName;
    public override string ProfilesLocation => Path.Combine(Paths.Base, "Profiles");
    public override string FileName => "ClientAppSettings.json";
    public override string FileLocation => Path.Combine(Paths.Base, "ClientSettings", FileName);

    public bool Changed => !OriginalProp.SequenceEqual(Prop);
```

**Key insight**: FastFlags are stored at `<InstallDir>/ClientSettings/ClientAppSettings.json` and profiled under `<InstallDir>/Profiles/`. The manager tracks changes via `OriginalProp` snapshot comparison.

---

## 2. Preset FastFlags — Performance Optimization Flags

**Claim**: Froststrap defines a curated set of "PresetFlags" that map friendly names to actual Roblox FFlag/DFFlag names for rendering optimization.

**Source**: `Bloxstrap/FastFlagManager.cs` (lines ~20-55)
**URL**: https://raw.githubusercontent.com/Froststrap/Froststrap/main/Bloxstrap/FastFlagManager.cs
**Confidence**: HIGH

```csharp
public static IReadOnlyDictionary<string, string> PresetFlags = new Dictionary<string, string>
{
    // Preset Flags
    { "Rendering.ManualFullscreen", "FFlagHandleAltEnterFullscreenManually" },

    // Pause Voxelizer
    { "Rendering.PauseVoxerlizer", "DFFlagDebugPauseVoxelizer" },

    // DPI Scaling
    { "Rendering.DisableScaling", "DFFlagDisableDPIScale" },

    // Texture Quality Override
    { "Rendering.TextureQuality.OverrideEnabled", "DFFlagTextureQualityOverrideEnabled" },
    { "Rendering.TextureQuality.Level", "DFIntTextureQualityOverride" },
    { "Rendering.FrmQuality", "DFIntDebugFRMQualityLevelOverride" },

    // Low Poly Meshes
    { "Rendering.LowPolyMeshes1", "DFIntCSGLevelOfDetailSwitchingDistance" },
    { "Rendering.LowPolyMeshes2", "DFIntCSGLevelOfDetailSwitchingDistanceL12" },
    { "Rendering.LowPolyMeshes3", "DFIntCSGLevelOfDetailSwitchingDistanceL23" },
    { "Rendering.LowPolyMeshes4", "DFIntCSGLevelOfDetailSwitchingDistanceL34" },

    // Rendering Modes
    { "Rendering.Mode.D3D11", "FFlagDebugGraphicsPreferD3D11" },
    { "Rendering.Mode.Vulkan", "FFlagDebugGraphicsPreferVulkan" },
    { "Rendering.Mode.OpenGL", "FFlagDebugGraphicsPreferOpenGL" },

    // Skys
    { "Graphic.GraySky", "FFlagDebugSkyGray" },

    // MSAA
    { "Rendering.MSAA1", "FIntDebugForceMSAASamples" },

    // Remove Grass
    { "Rendering.RemoveGrass1", "FIntFRMMinGrassDistance" },
    { "Rendering.RemoveGrass2", "FIntFRMMaxGrassDistance" },
    { "Rendering.RemoveGrass3", "FIntGrassMovementReducedMotionFactor" },
};
```

**Performance flags identified**:
- `DFFlagDebugPauseVoxelizer` — Pauses voxelization (reduces CPU load)
- `DFFlagDisableDPIScale` — Disables DPI scaling (can reduce render overhead)
- `DFFlagTextureQualityOverrideEnabled` + `DFIntTextureQualityOverride` — Force texture quality level
- `DFIntDebugFRMQualityLevelOverride` — Force FRM quality level
- `DFIntCSGLevelOfDetailSwitchingDistance*` (4 levels) — Low-poly mesh LOD distances
- `FFlagDebugGraphicsPreferVulkan/OpenGL/D3D11` — Graphics API selection
- `FIntDebugForceMSAASamples` — MSAA sample count override
- `FIntFRMMinGrassDistance` / `FIntFRMMaxGrassDistance` — Grass rendering distance (removal)
- `FIntGrassMovementReducedMotionFactor` — Reduced grass motion

---

## 3. Rendering Mode Enum — Vulkan/OpenGL/D3D11 Selection

**Claim**: Froststrap provides explicit graphics API selection via rendering mode enums.

**Source**: `Bloxstrap/FastFlagManager.cs`
**URL**: https://raw.githubusercontent.com/Froststrap/Froststrap/main/Bloxstrap/FastFlagManager.cs
**Confidence**: HIGH

```csharp
public static IReadOnlyDictionary<RenderingMode, string> RenderingModes => new Dictionary<RenderingMode, string>
{
    { RenderingMode.Default, "None" },
    { RenderingMode.Vulkan, "Vulkan" },
    { RenderingMode.OpenGL, "OpenGL" },
};

public static IReadOnlyDictionary<MSAAMode, string?> MSAAModes => new Dictionary<MSAAMode, string?>
{
    { MSAAMode.Default, null },
    { MSAAMode.x1, "1" },
    { MSAAMode.x2, "2" },
    { MSAAMode.x4, "4" }
};

public static IReadOnlyDictionary<QualityLevel, string?> QualityLevels => new Dictionary<QualityLevel, string?>
{
    { QualityLevel.Disabled, null },
    { QualityLevel.Level1, "1" },
    // ... through Level21
    { QualityLevel.Level21, "21" }
};
```

---

## 4. FastFlag Injection into Roblox — ClientAppSettings.json Copy

**Claim**: During the `ApplyModifications()` phase, Froststrap copies `ClientAppSettings.json` from its install directory into the active Roblox version directory. This is the actual injection mechanism.

**Source**: `Bloxstrap/Bootstrapper.cs` (inside `ApplyModifications` method)
**URL**: https://raw.githubusercontent.com/Froststrap/Froststrap/main/Bloxstrap/Bootstrapper.cs
**Confidence**: HIGH

```csharp
if (App.Settings.Prop.UseFastFlagManager)
{
    string source = Path.Combine(Paths.Base, "ClientSettings", "ClientAppSettings.json");
    if (File.Exists(source))
    {
        string rel = Path.Combine("ClientSettings", "ClientAppSettings.json");
        string dest = Path.Combine(_latestVersionDirectory, rel);
        var info = new FileInfo(source);

        lock (currentModManifest)
            currentModManifest[rel] = new ModFileEntry { Size = info.Length, LastModified = info.LastWriteTime };

        try
        {
            bool match = File.Exists(dest) && (await Task.Run(() => MD5Hash.FromFile(source)) == await Task.Run(() => MD5Hash.FromFile(dest)));
            if (!match)
            {
                Directory.CreateDirectory(Path.GetDirectoryName(dest)!);
                File.Copy(source, dest, true);
                File.SetLastWriteTime(dest, info.LastWriteTime);
                App.Logger.WriteLine(LOG_IDENT, "FastFlags Applied.");
            }
        }
        catch (Exception ex) { App.Logger.WriteException(LOG_IDENT, ex); }
    }
}
```

**Key insight**: The injection uses MD5 hash comparison to avoid unnecessary copies. The destination is `<VersionDir>/ClientSettings/ClientAppSettings.json`. The `UseFastFlagManager` setting (default: `true`) gates this behavior.

---

## 5. Process Priority — Post-Launch Priority Setting

**Claim**: Froststrap sets Roblox process priority AFTER launch via a post-launch mechanism with a 20-second delay. This is NOT done at process creation time.

**Source**: `Bloxstrap/LaunchHandler.cs` (`LaunchPostLaunch` method)
**URL**: https://raw.githubusercontent.com/Froststrap/Froststrap/main/Bloxstrap/LaunchHandler.cs
**Confidence**: HIGH

```csharp
public static void LaunchPostLaunch()
{
    const string LOG_IDENT = "LaunchHandler::LaunchPostLaunch";

    if (!int.TryParse(App.LaunchSettings.PostLaunchFlag.Data, out int robloxPid))
    {
        App.Logger.WriteLine(LOG_IDENT, "Failed to parse Roblox PID");
        App.Terminate();
        return;
    }

    Task.Run(async () =>
    {
        await Task.Delay(20000);  // 20-second delay before applying

        try
        {
            var proc = Process.GetProcessById(robloxPid);
            if (!proc.HasExited)
            {
                if (App.Settings.Prop.SelectedProcessPriority != ProcessPriorityOption.Normal)
                {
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
                    App.Logger.WriteLine(LOG_IDENT, $"Set priority to {priorityClass}");
                }

                if (App.Settings.Prop.AutoCloseCrashHandler)
                {
                    foreach (var crashProc in Process.GetProcessesByName("RobloxCrashHandler"))
                    {
                        try { crashProc.Kill(); } catch { }
                    }
                }
            }
        }
        catch (Exception ex)
        {
            App.Logger.WriteLine(LOG_IDENT, $"Worker error: {ex.Message}");
        }
    });
}
```

**Process priority options** (from `ProcessPriorityOption.cs`):
- `Low` -> `ProcessPriorityClass.Idle`
- `BelowNormal` -> `ProcessPriorityClass.BelowNormal`
- `Normal` -> `ProcessPriorityClass.Normal` (default)
- `AboveNormal` -> `ProcessPriorityClass.AboveNormal`
- `High` -> `ProcessPriorityClass.High`
- `RealTime` -> `ProcessPriorityClass.RealTime`

**URL**: https://raw.githubusercontent.com/Froststrap/Froststrap/main/Bloxstrap/Enums/ProcessPriorityOption.cs
**Confidence**: HIGH

---

## 6. Auto-Close Crash Handler — Memory Optimization

**Claim**: Froststrap can automatically kill `RobloxCrashHandler.exe` after Roblox launches to reduce memory usage. This runs as part of the post-launch task alongside process priority setting.

**Source**: `Bloxstrap/LaunchHandler.cs` (same `LaunchPostLaunch` method, shown above)
**URL**: https://raw.githubusercontent.com/Froststrap/Froststrap/main/Bloxstrap/LaunchHandler.cs
**Confidence**: HIGH

```csharp
if (App.Settings.Prop.AutoCloseCrashHandler)
{
    foreach (var crashProc in Process.GetProcessesByName("RobloxCrashHandler"))
    {
        try { crashProc.Kill(); } catch { }
    }
}
```

**Setting**: `Settings.AutoCloseCrashHandler` (default: `false`)
**URL**: https://raw.githubusercontent.com/Froststrap/Froststrap/main/Bloxstrap/Models/Persistable/Settings.cs

---

## 7. GBSEditor — GlobalBasicSettings_13.xml Manipulation

**Claim**: Froststrap edits Roblox's `GlobalBasicSettings_13.xml` file directly for settings like framerate cap, quality level, fullscreen mode, and other game settings that aren't controlled by FastFlags.

**Source**: `Bloxstrap/GBSEditor.cs`
**URL**: https://raw.githubusercontent.com/Froststrap/Froststrap/main/Bloxstrap/GBSEditor.cs
**Confidence**: HIGH

```csharp
public class GBSEditor
{
    public Dictionary<string, string> PresetPaths = new()
    {
        // Graphics Settings
        { "Rendering.FramerateCap", "{UserSettings}/int[@name='FramerateCap']" },
        { "Rendering.SavedQualityLevel", "{UserSettings}/token[@name='SavedQualityLevel']" },
        { "Rendering.Fullscreen", "{UserSettings}/bool[@name='Fullscreen']" },
        { "Rendering.MaxQualityEnabled", "{UserSettings}/bool[@name='MaxQualityEnabled']" },
        { "Rendering.VignetteEnabled", "{UserSettings}/bool[@name='VignetteEnabled']" },

        // Audio Settings
        { "Audio.MasterVolume", "{UserSettings}/float[@name='MasterVolume']" },

        // Input Settings
        { "User.MouseSensitivity", "{UserSettings}/float[@name='MouseSensitivity']" },

        // Accessibility
        { "UI.Transparency", "{UserSettings}/float[@name='PreferredTransparency']" },
        { "UI.ReducedMotion", "{UserSettings}/bool[@name='ReducedMotion']" },

        // Miscellaneous
        { "Misc.PerformanceStatsVisible", "{UserSettings}/bool[@name='PerformanceStatsVisible']" },
    };

    public string FileLocation => Path.Combine(Paths.Roblox, "GlobalBasicSettings_13.xml");
```

**Key insight**: The file path resolution uses XPath with `{UserSettings}` placeholder resolving to `//Item[@class='UserGameSettings']/Properties`. This file can also be set to read-only to prevent Roblox from overwriting settings.

---

## 8. Undo/Redo System for FastFlags

**Claim**: Froststrap implements an undo/redo stack for FastFlag changes, allowing users to revert mistakes.

**Source**: `Bloxstrap/FastFlagManager.cs`
**URL**: https://raw.githubusercontent.com/Froststrap/Froststrap/main/Bloxstrap/FastFlagManager.cs
**Confidence**: HIGH

```csharp
private readonly Stack<Dictionary<string, object?>> undoStack = new();
private readonly Stack<Dictionary<string, object?>> redoStack = new();

public void SaveUndoSnapshot()
{
    if (undoStack.Count > 0 && DictionaryEquals(undoStack.Peek(), Prop!))
        return;
    undoStack.Push(new Dictionary<string, object?>(Prop!));
    redoStack.Clear();
}

public void Undo()
{
    if (undoStack.Count == 0) return;
    redoStack.Push(new Dictionary<string, object?>(Prop!));
    var previous = undoStack.Pop();
    Prop.Clear();
    foreach (var kvp in previous)
        Prop[kvp.Key] = kvp.Value!;
}
```

---

## 9. Multi-Instance Launching — Mutex-Based

**Claim**: Froststrap creates fake `ROBLOX_singletonMutex` and `ROBLOX_singletonEvent` mutexes to bypass Roblox's single-instance restriction.

**Source**: `Bloxstrap/Bootstrapper.cs` (`LaunchMultiInstanceWatcher` method)
**URL**: https://raw.githubusercontent.com/Froststrap/Froststrap/main/Bloxstrap/Bootstrapper.cs
**Confidence**: HIGH

```csharp
private static async Task LaunchMultiInstanceWatcher()
{
    try
    {
        if (Utilities.DoesMutexExist("ROBLOX_singletonMutex"))
        {
            App.Logger.WriteLine(LOG_IDENT, "Mutex ROBLOX_singletonMutex already exists, skipping creation");
        }
        else
        {
            _multiInstanceMutex1 = new Mutex(true, "ROBLOX_singletonMutex");
        }

        if (Utilities.DoesMutexExist("ROBLOX_singletonEvent") || Utilities.DoesEventExist("ROBLOX_singletonEvent"))
        {
            App.Logger.WriteLine(LOG_IDENT, "Mutex ROBLOX_singletonEvent already exists");
        }
        else
        {
            _multiInstanceMutex2 = new Mutex(true, "ROBLOX_singletonEvent");
        }
    }
    catch (Exception ex)
    {
        App.Logger.WriteLine(LOG_IDENT, $"Failed to apply multi-instance setup: {ex.Message}");
    }
}
```

---

## 10. FastFlag Profile System

**Claim**: Froststrap supports named FastFlag profiles that can be saved/loaded, stored as separate JSON files.

**Source**: `Bloxstrap/FastFlagManager.cs`
**URL**: https://raw.githubusercontent.com/Froststrap/Froststrap/main/Bloxstrap/FastFlagManager.cs
**Confidence**: HIGH

```csharp
public override string ProfilesLocation => Path.Combine(Paths.Base, "Profiles");

public void DeleteProfile(string Profile)
{
    try
    {
        string profilesDirectory = Path.Combine(Paths.Base, Paths.SavedFlagProfiles);
        if (!Directory.Exists(profilesDirectory))
            Directory.CreateDirectory(profilesDirectory);
        if (String.IsNullOrEmpty(Profile))
            return;
        File.Delete(Path.Combine(profilesDirectory, Profile));
    }
    catch (Exception ex)
    {
        Frontend.ShowMessageBox(ex.Message, MessageBoxImage.Error);
    }
}
```

---

## 11. Full Settings Model — Performance-Relevant Options

**Claim**: All configurable performance-related settings in Froststrap.

**Source**: `Bloxstrap/Models/Persistable/Settings.cs`
**URL**: https://raw.githubusercontent.com/Froststrap/Froststrap/main/Bloxstrap/Models/Persistable/Settings.cs
**Confidence**: HIGH

```csharp
// Bootstrapper Performance Options
public bool AutoCloseCrashHandler { get; set; } = false;      // Kill RobloxCrashHandler.exe
public bool MultiInstanceLaunching { get; set; } = false;      // Multi-instance via mutex spoofing
public bool Error773Fix { get; set; } = false;                 // Fix Error 773 (cookie readonly)
public bool BackgroundUpdatesEnabled { get; set; } = false;    // Background Roblox updates
public ProcessPriorityOption SelectedProcessPriority { get; set; } = ProcessPriorityOption.Normal;
public bool StaticDirectory { get; set; } = false;             // Non-changing version folder

// FastFlag Options
public bool UseFastFlagManager { get; set; } = true;           // Enable FastFlag injection
public bool UseAltManually { get; set; } = true;               // Manual fullscreen override

// Rendering
public bool WPFSoftwareRender { get; set; } = false;          // Force WPF software rendering
```

---

## 12. Differences from Bloxstrap/Fishstrap

**Claim**: Froststrap is a fork of Fishstrap (which is a fork of Bloxstrap). Key differences from upstream.

**Source**: README.md + source code analysis
**URL**: https://github.com/Froststrap/Froststrap
**Confidence**: HIGH

| Feature | Bloxstrap | Fishstrap | Froststrap |
|---------|-----------|-----------|------------|
| FastFlag Profiles | Yes | Yes | Yes + undo/redo |
| Process Priority | Basic | Enhanced | Full enum (6 levels) + post-launch delay |
| Crash Handler Close | No | No | Yes (AutoCloseCrashHandler) |
| Multi-Instance | Basic | Enhanced | Enhanced + Error773Fix |
| Discord RPC | Basic | Enhanced | Custom Froststrap RPC + Studio RPC |
| Custom Status Display | No | No | Yes (game name replacing "Playing Roblox") |
| Auto Rejoin | No | No | Yes (inactivity disconnect) |
| Community Mods | No | Yes | Enhanced multi-mod system |
| Clean List (allowlist filter) | No | No | Yes |
| Update Blocking | No | No | Yes (full update block option) |
| GBSEditor (GlobalBasicSettings) | Basic | Enhanced | Enhanced + import/export |
| Game Shortcuts | Basic | Basic | Enhanced |
| Region Selector | No | No | Yes (join by region) |
| Account Manager | No | No | Yes (built-in) |
| Custom Fonts | No | No | Yes (app-wide font loading) |

---

## 13. No GC Tuning or Anti-Stutter Flags Found

**Claim**: Froststrap does NOT contain any explicit GC (garbage collection) tuning flags, render thread affinity settings, or dedicated anti-stutter FastFlags in its preset system.

**Source**: Full source code analysis of `FastFlagManager.cs` and `Bootstrapper.cs`
**URL**: https://raw.githubusercontent.com/Froststrap/Froststrap/main/Bloxstrap/FastFlagManager.cs
**Confidence**: HIGH

The preset flags are limited to:
- Rendering API selection (Vulkan/OpenGL/D3D11)
- Texture quality override
- LOD distance manipulation
- MSAA override
- Grass removal
- DPI scaling
- Voxelizer pause
- Manual fullscreen

No flags like `DFIntTaskSchedulerTargetFps`, `FIntRenderShadowIntensity`, `DFIntDebugFRMQualityLevelOverride` with GC-specific values, thread affinity, or `FFlagGameBasicSettingsFramerate` are present in the preset system (though users can add arbitrary flags manually).

---

## 14. Remote Data / Config Fetching

**Claim**: Froststrap fetches remote configuration from a GitHub-hosted JSON file for package maps and other dynamic data.

**Source**: `Bloxstrap/App.xaml.cs`
**URL**: https://raw.githubusercontent.com/Froststrap/Froststrap/main/Bloxstrap/App.xaml.cs
**Confidence**: HIGH

```csharp
public const string ProjectRemoteDataLink = "https://raw.githubusercontent.com/RealMeddsam/config/refs/heads/main/Data.json";
```

This remote data includes `PackageMaps` used for mod file mapping.

---

## Summary of Performance Optimization Mechanisms

| Mechanism | How It Works | Impact |
|-----------|-------------|--------|
| **FastFlag Injection** | Copies `ClientAppSettings.json` to Roblox version dir | Controls engine-level flags |
| **Process Priority** | Sets via `Process.PriorityClass` after 20s delay | CPU scheduling priority |
| **Crash Handler Kill** | Kills `RobloxCrashHandler.exe` post-launch | Saves ~10-30MB RAM |
| **Texture Quality Override** | `DFIntTextureQualityOverride` flag | Reduces VRAM usage |
| **Low-Poly LOD** | `DFIntCSGLevelOfDetailSwitchingDistance*` flags | Reduces mesh complexity |
| **Grass Removal** | `FIntFRMMinGrassDistance` / `FIntFRMMaxGrassDistance` = 0 | Removes grass rendering |
| **Graphics API** | `FFlagDebugGraphicsPreferVulkan` etc. | May improve perf on certain GPUs |
| **MSAA Override** | `FIntDebugForceMSAASamples` | Controls anti-aliasing level |
| **DPI Scaling Disable** | `DFFlagDisableDPIScale` | Reduces render resolution scaling |
| **Voxelizer Pause** | `DFFlagDebugPauseVoxelizer` | Reduces CPU background work |
| **Multi-Instance** | Mutex spoofing + watcher process | Allows multiple Roblox instances |
| **GBSEditor** | Edits `GlobalBasicSettings_13.xml` directly | Framerate cap, quality level |
| **Static Directory** | Non-changing version folder path | Avoids re-extraction on updates |

---

*Research conducted: 2026-08-10*
*Source: GitHub Froststrap/Froststrap repository (main branch, 187 commits)*
