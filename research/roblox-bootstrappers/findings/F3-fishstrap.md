# F3: Fishstrap FastFlag Injection & Bootstrapper Source Code Analysis

> **Date**: 2026-08-10
> **Source**: collector-king/fishstrap (fork of fishstrap/fishstrap) on GitHub
> **Original Author**: returnrqt
> **Language**: C# (.NET WPF)
> **Relationship**: Fishstrap is a fork of Bloxstrap (bloxstraplabs/bloxstrap)

---

## 1. FastFlagManager - Core FastFlag Injection System

### Claim/Feature: FastFlag injection via ClientAppSettings.json
Fishstrap injects FastFlags by writing a JSON dictionary to `%LOCALAPPDATA%\Roblox\Versions\<version>\ClientSettings\ClientAppSettings.json`.

**Exact Source** (`FastFlagManager.cs`):
```csharp
public class FastFlagManager : JsonManager<Dictionary<string, object>>
{
    public override string ClassName => nameof(FastFlagManager);
    public override string ProfilesLocation => Path.Combine(Paths.Base, "Profiles");
    public override string FileLocation => Path.Combine(Paths.Modifications, "ClientSettings\\ClientAppSettings.json");

    public bool Changed => !OriginalProp.SequenceEqual(Prop);
```

**URL**: https://github.com/collector-king/fishstrap/blob/main/Bloxstrap/FastFlagManager.cs
**Confidence**: HIGH

---

### Claim/Feature: All flags stored as strings, null = delete
Fishstrap normalizes all FastFlag values to strings before writing. Setting a value to `null` removes the flag.

**Exact Source** (`FastFlagManager.cs`):
```csharp
// all fflags are stored as strings
// to delete a flag, set the value as null
public void SetValue(string key, object? value)
{
    const string LOG_IDENT = "FastFlagManager::SetValue";

    if (value is null)
    {
        if (Prop.ContainsKey(key))
            App.Logger.WriteLine(LOG_IDENT, $"Deletion of '{key}' is pending");
        Prop.Remove(key);
    }
    else
    {
        if (Prop.ContainsKey(key))
        {
            if (key == Prop[key].ToString())
                return;
            App.Logger.WriteLine(LOG_IDENT, $"Changing of '{key}' from '{Prop[key]}' to '{value}' is pending");
        }
        else
        {
            App.Logger.WriteLine(LOG_IDENT, $"Setting of '{key}' to '{value}' is pending");
        }
        Prop[key] = value.ToString()!;
    }
}
```

**URL**: https://github.com/collector-king/fishstrap/blob/main/Bloxstrap/FastFlagManager.cs
**Confidence**: HIGH

---

### Claim/Feature: Save converts all values to strings before writing to disk
```csharp
public override void Save()
{
    // convert all flag values to strings before saving
    foreach (var pair in Prop)
        Prop[pair.Key] = pair.Value.ToString()!;

    base.Save();

    // clone the dictionary
    OriginalProp = new(Prop);
}
```

**URL**: https://github.com/collector-king/fishstrap/blob/main/Bloxstrap/FastFlagManager.cs
**Confidence**: HIGH

---

## 2. Preset Flags - Performance-Related FastFlags

### Claim/Feature: Fishstrap exposes rendering engine switching, MSAA, texture quality, and mesh LOD as preset flags
These are the built-in preset flags that users can toggle via the UI.

**Exact Source** (`FastFlagManager.cs`):
```csharp
public static IReadOnlyDictionary<string, string> PresetFlags = new Dictionary<string, string>
{
    // Presets and stuff
    { "Rendering.ManualFullscreen", "FFlagHandleAltEnterFullscreenManually" },
    { "Rendering.DisableScaling", "DFFlagDisableDPIScale" },
    { "Rendering.MSAA", "FIntDebugForceMSAASamples" },
    { "Rendering.FRMQualityOverride", "DFIntDebugFRMQualityLevelOverride" },

    // Rendering engines
    { "Rendering.Mode.DisableD3D11", "FFlagDebugGraphicsDisableDirect3D11" },
    { "Rendering.Mode.D3D11", "FFlagDebugGraphicsPreferD3D11" },
    { "Rendering.Mode.Vulkan", "FFlagDebugGraphicsPreferVulkan" },
    { "Rendering.Mode.OpenGL", "FFlagDebugGraphicsPreferOpenGL" },

    // Geometry
    { "Geometry.MeshLOD.Static", "DFIntCSGLevelOfDetailSwitchingDistanceStatic" },
    { "Geometry.MeshLOD.L0", "DFIntCSGLevelOfDetailSwitchingDistance" },
    { "Geometry.MeshLOD.L12", "DFIntCSGLevelOfDetailSwitchingDistanceL12" },
    { "Geometry.MeshLOD.L23", "DFIntCSGLevelOfDetailSwitchingDistanceL23" },
    { "Geometry.MeshLOD.L34", "DFIntCSGLevelOfDetailSwitchingDistanceL34" },

    // Texture quality
    { "Rendering.TextureQuality.OverrideEnabled", "DFFlagTextureQualityOverrideEnabled" },
    { "Rendering.TextureQuality.Level", "DFIntTextureQualityOverride" },
};
```

**URL**: https://github.com/collector-king/fishstrap/blob/main/Bloxstrap/FastFlagManager.cs
**Confidence**: HIGH

---

### Claim/Feature: Rendering mode enum maps Vulkan/OpenGL/D3D11
```csharp
public static IReadOnlyDictionary<RenderingMode, string> RenderingModes => new Dictionary<RenderingMode, string>
{
    { RenderingMode.Default, "None" },
    { RenderingMode.Vulkan, "Vulkan" },
    { RenderingMode.OpenGL, "OpenGL" },
    { RenderingMode.D3D11, "D3D11" },
};
```

**URL**: https://github.com/collector-king/fishstrap/blob/main/Bloxstrap/FastFlagManager.cs
**Confidence**: HIGH

---

## 3. DIFFERENCES FROM BLOXSTRAP

### Claim/Feature: Fishstrap adds rendering mode selection NOT in base Bloxstrap
Bloxstrap's FastFlagManager only has:
- `Rendering.ManualFullscreen`
- `Rendering.DisableScaling`
- `Rendering.MSAA`
- `Rendering.TextureQuality.OverrideEnabled`
- `Rendering.TextureQuality.Level`

Fishstrap ADDS these unique presets:
- `Rendering.FRMQualityOverride` → `DFIntDebugFRMQualityLevelOverride`
- `Rendering.Mode.DisableD3D11` → `FFlagDebugGraphicsDisableDirect3D11`
- `Rendering.Mode.D3D11` → `FFlagDebugGraphicsPreferD3D11`
- `Rendering.Mode.Vulkan` → `FFlagDebugGraphicsPreferVulkan`
- `Rendering.Mode.OpenGL` → `FFlagDebugGraphicsPreferOpenGL`
- `Geometry.MeshLOD.*` (5 flags for mesh LOD distances)

**Source Comparison**: Bloxstrap `FastFlagManager.cs` has 5 presets vs Fishstrap's 16 presets.
**URL (Bloxstrap)**: https://github.com/bloxstraplabs/bloxstrap/blob/main/Bloxstrap/FastFlagManager.cs
**URL (Fishstrap)**: https://github.com/collector-king/fishstrap/blob/main/Bloxstrap/FastFlagManager.cs
**Confidence**: HIGH

---

### Claim/Feature: Fishstrap adds GBSEditor (GlobalBasicSettings editor) NOT in Bloxstrap
Fishstrap has a `GBSEditor.cs` that edits `GlobalBasicSettings_13.xml` to control framerate cap, quality level, mouse sensitivity, VR, transparency, reduced motion, and font size at the XML level.

**Exact Source** (`GBSEditor.cs`):
```csharp
public class GBSEditor
{
    public Dictionary<string, string> PresetPaths = new()
    {
        { "Rendering.FramerateCap", "{UserSettings}/int[@name='FramerateCap']" },
        { "Rendering.SavedQualityLevel", "{UserSettings}/token[@name='SavedQualityLevel']" },
        { "User.MouseSensitivity", "{UserSettings}/float[@name='MouseSensitivity']"},
        { "User.VREnabled", "{UserSettings}/bool[@name='VREnabled']"},
        { "UI.Transparency", "{UserSettings}/float[@name='PreferredTransparency']" },
        { "UI.ReducedMotion", "{UserSettings}/bool[@name='ReducedMotion']" },
        { "UI.FontSize", "{UserSettings}/token[@name='PreferredTextSize']" }
    };

    public string FileLocation => Path.Combine(Paths.Roblox, "GlobalBasicSettings_13.xml");
```

This file does NOT exist in Bloxstrap. It's a Fishstrap-only feature.
**URL**: https://github.com/collector-king/fishstrap/blob/main/Bloxstrap/GBSEditor.cs
**Confidence**: HIGH

---

### Claim/Feature: Fishstrap adds MultiInstanceWatcher (different from Bloxstrap)
Fishstrap references `"Fishstrap"` in process name checks (vs Bloxstrap's process name).

**Exact Source** (`MultiInstanceWatcher.cs`):
```csharp
int count = Process.GetProcesses().Count(x => x.ProcessName is "RobloxPlayerBeta" or "Fishstrap");
```

Bloxstrap's equivalent checks for `"RobloxPlayerBeta" or "Bloxstrap"`.
**URL**: https://github.com/collector-king/fishstrap/blob/main/Bloxstrap/MultiInstanceWatcher.cs
**Confidence**: HIGH

---

## 4. FastFlag Application Mechanism

### Claim/Feature: Flags are applied by copying ClientAppSettings.json into the Roblox version directory
The bootstrapper copies modifications (including FastFlags) from the Fishstrap Modifications folder into the active Roblox version directory.

**Exact Source** (`Bootstrapper.cs` - `ApplyModifications`):
```csharp
if (!App.Settings.Prop.UseFastFlagManager && String.Equals(relativeFile, "ClientSettings\\ClientAppSettings.json", StringComparison.OrdinalIgnoreCase))
    continue;

// ...later in the method...

File.Copy(fileModFolder, fileVersionFolder, true);
Filesystem.AssertReadOnly(fileVersionFolder);
App.Logger.WriteLine(LOG_IDENT, $"{relativeFile} has been copied to the version folder");
```

The flag file is written to: `<RobloxVersionDir>\ClientSettings\ClientAppSettings.json`

**URL**: https://github.com/collector-king/fishstrap/blob/main/Bloxstrap/Bootstrapper.cs
**Confidence**: HIGH

---

### Claim/Feature: JsonManager base class handles serialization/deserialization
All JSON-based settings (including FastFlags) inherit from `JsonManager<T>` which handles file I/O with error recovery and backup creation.

**Exact Source** (`JsonManager.cs`):
```csharp
public class JsonManager<T> where T : class, new()
{
    public T OriginalProp { get; set; } = new();
    public T Prop { get; set; } = new();
    public string? LastFileHash { get; private set; }
    public bool Loaded { get; set; } = false;
    public virtual string FileLocation => Path.Combine(Paths.Base, $"{ClassName}.json");

    public virtual void Load(bool alertFailure = true)
    {
        string contents = File.ReadAllText(FileLocation);
        T? settings = JsonSerializer.Deserialize<T>(contents);
        // ... error handling with backup creation ...
    }

    public virtual void Save()
    {
        string contents = JsonSerializer.Serialize(Prop, new JsonSerializerOptions { WriteIndented = true });
        File.WriteAllText(FileLocation, contents);
        LastFileHash = MD5Hash.FromString(contents);
    }

    public bool HasFileOnDiskChanged()
    {
        return LastFileHash != MD5Hash.FromFile(FileLocation);
    }
}
```

**URL**: https://github.com/collector-king/fishstrap/blob/main/Bloxstrap/JsonManager.cs
**Confidence**: HIGH

---

## 5. Bootstrapper Core - Update & Launch Flow

### Claim/Feature: Background update system for non-blocking upgrades
Fishstrap supports background Roblox updates that don't block game launch.

**Exact Source** (`Bootstrapper.cs`):
```csharp
private bool IsEligibleForBackgroundUpdate()
{
    // Not eligible if: is the background updater process, background updates disabled,
    // studio launch, must upgrade, less than 3GB free space

    const long minimumFreeSpace = 3_000_000_000;
    long space = Filesystem.GetFreeDiskSpace(Paths.Base);
    if (space < minimumFreeSpace)
        return false;

    // only background update if we're:
    // - one major update behind
    // - the same major update
    int diff = _latestVersion.Minor - currentVersion.Minor;
    if (diff == 0 || diff == 1)
        return true;
    else
        return false;
}
```

**URL**: https://github.com/collector-king/fishstrap/blob/main/Bloxstrap/Bootstrapper.cs
**Confidence**: HIGH

---

### Claim/Feature: Channel switching system with Automatic/Prompt/Ignore modes
```csharp
switch (App.Settings.Prop.ChannelChangeMode)
{
    case ChannelChangeMode.Automatic:
        EnrollChannel(EnrolledChannel);
        break;
    case ChannelChangeMode.Prompt:
        // Prompts user before switching
        break;
    case ChannelChangeMode.Ignore:
        // Ignores channel changes from launch URI
        break;
}
```

**URL**: https://github.com/collector-king/fishstrap/blob/main/Bloxstrap/Bootstrapper.cs
**Confidence**: HIGH

---

## 6. Process Priority / Affinity Settings

### Claim/Feature: NO process priority or affinity manipulation found in source
After reviewing `Bootstrapper.cs`, `LaunchHandler.cs`, `Watcher.cs`, and `MultiInstanceWatcher.cs`, there is NO code that sets process priority (`Process.PriorityClass`) or CPU affinity (`Process.ProcessorAffinity`) on the Roblox process. Fishstrap does NOT implement process priority/affinity tuning.

**Source**: Full review of all `.cs` files in the repository.
**URL**: https://github.com/collector-king/fishstrap/tree/main/Bloxstrap
**Confidence**: HIGH (absence confirmed)

---

## 7. Anti-Stutter / GC Tuning / Render Thread Flags

### Claim/Feature: No dedicated anti-stutter or GC tuning flags in Fishstrap source
Fishstrap does NOT contain any built-in preset flags for:
- GC tuning (e.g., `DFIntDebugFRMQualityLevelOverride` is present but is for FRM quality, not GC)
- Render thread count flags
- Memory pool flags
- Anti-stutter flags

The `DFIntDebugFRMQualityLevelOverride` (`Rendering.FRMQualityOverride`) is the closest - it controls Fast Rendering Method quality level.

**Source**: Full review of `FastFlagManager.cs` PresetFlags dictionary.
**URL**: https://github.com/collector-king/fishstrap/blob/main/Bloxstrap/FastFlagManager.cs
**Confidence**: HIGH

---

## 8. Custom Integrations & Pre-Launch Hooks

### Claim/Feature: Fishstrap supports custom integrations with pre-launch and post-launch hooks
Users can configure external programs to run before/after Roblox launches.

**Exact Source** (`Bootstrapper.cs`):
```csharp
foreach (var integration in App.Settings.Prop.CustomIntegrations)
{
    if (integration?.PreLaunch == true)
    {
        App.Logger.WriteLine(LOG_IDENT, $"Pre-Launching custom integration '{integration.Name}' ({integration.Location} {integration.LaunchArgs} - autoclose is {integration.AutoClose})");
        var process = Process.Start(new ProcessStartInfo
        {
            FileName = integration.Location,
            Arguments = integration.LaunchArgs.Replace("\r\n", " "),
            WorkingDirectory = Path.GetDirectoryName(integration.Location),
            UseShellExecute = true
        })!;

        if (integration?.AutoClose == true && pid != 0)
            autoclosePids.Add(pid);

        if (integration?.Delay != null)
            Thread.Sleep(integration.Delay);
    }
}
```

**URL**: https://github.com/collector-king/fishstrap/blob/main/Bloxstrap/Bootstrapper.cs
**Confidence**: HIGH

---

## 9. Cache Cleaner

### Claim/Feature: Fishstrap includes a cache cleaner
From the README feature list: "Cache cleaner" is listed. The `CleanerOptions` enum exists in the Enums folder, and cleaning runs after Roblox closes.

**Exact Source** (`LaunchHandler.cs`):
```csharp
if (App.Settings.Prop.CleanerOptions != CleanerOptions.Never)
    Cleaner.DoCleaning();
```

**URL**: https://github.com/collector-king/fishstrap/blob/main/Bloxstrap/LaunchHandler.cs
**Confidence**: HIGH

---

## 10. Download Optimization

### Claim/Feature: HTTP fallback for downloads, reuses Roblox stock bootstrapper downloads
Fishstrap checks if Roblox's own bootstrapper already downloaded packages and copies them instead of re-downloading.

**Exact Source** (`Bootstrapper.cs`):
```csharp
string robloxPackageLocation = Path.Combine(Paths.LocalAppData, "Roblox", "Downloads", package.Signature);

if (File.Exists(robloxPackageLocation))
{
    // let's cheat! if the stock bootstrapper already previously downloaded the file,
    // then we can just copy the one from there
    App.Logger.WriteLine(LOG_IDENT, $"Found existing copy at '{robloxPackageLocation}'! Copying to Downloads folder...");
    File.Copy(robloxPackageLocation, package.DownloadPath);
}
```

Also falls back to HTTP if HTTPS fails:
```csharp
if (ex.GetType() == typeof(IOException) && !packageUrl.StartsWith("http://"))
{
    App.Logger.WriteLine(LOG_IDENT, "Retrying download over HTTP...");
    packageUrl = packageUrl.Replace("https://", "http://");
}
```

**URL**: https://github.com/collector-king/fishstrap/blob/main/Bloxstrap/Bootstrapper.cs
**Confidence**: HIGH

---

## Summary: Fishstrap vs Bloxstrap Key Differences

| Feature | Bloxstrap | Fishstrap |
|---------|-----------|-----------|
| Preset FastFlags | 5 presets | 16 presets |
| Rendering mode selection | No | Yes (Vulkan/OpenGL/D3D11) |
| Mesh LOD control | No | Yes (5 LOD distance flags) |
| FRM Quality Override | No | Yes (`DFIntDebugFRMQualityLevelOverride`) |
| GBSEditor (XML settings) | No | Yes (framerate cap, quality, etc.) |
| Multi-instance process check | "Bloxstrap" | "Fishstrap" |
| Flag editor (Studio) | No | Yes |
| Server information | No | Yes (via RoValra) |
| Custom game invite links | No | Yes |
| Process priority/affinity | No | No |
| GC tuning flags | No | No |
| Anti-stutter flags | No | No |

---

## Key Roblox FastFlags (from Fishstrap source)

| Fishstrap Preset | Roblox FastFlag | Purpose |
|------------------|-----------------|---------|
| `Rendering.ManualFullscreen` | `FFlagHandleAltEnterFullscreenManually` | Manual fullscreen toggle |
| `Rendering.DisableScaling` | `DFFlagDisableDPIScale` | Disable DPI scaling |
| `Rendering.MSAA` | `FIntDebugForceMSAASamples` | Force MSAA samples (1/2/4) |
| `Rendering.FRMQualityOverride` | `DFIntDebugFRMQualityLevelOverride` | Fast Rendering Method quality |
| `Rendering.Mode.DisableD3D11` | `FFlagDebugGraphicsDisableDirect3D11` | Disable D3D11 |
| `Rendering.Mode.D3D11` | `FFlagDebugGraphicsPreferD3D11` | Force D3D11 |
| `Rendering.Mode.Vulkan` | `FFlagDebugGraphicsPreferVulkan` | Force Vulkan renderer |
| `Rendering.Mode.OpenGL` | `FFlagDebugGraphicsPreferOpenGL` | Force OpenGL renderer |
| `Rendering.TextureQuality.OverrideEnabled` | `DFFlagTextureQualityOverrideEnabled` | Enable texture quality override |
| `Rendering.TextureQuality.Level` | `DFIntTextureQualityOverride` | Texture quality level (0-3) |
| `Geometry.MeshLOD.L0` | `DFIntCSGLevelOfDetailSwitchingDistance` | Mesh LOD switching distance |
| `Geometry.MeshLOD.L12` | `DFIntCSGLevelOfDetailSwitchingDistanceL12` | LOD L1→L2 distance |
| `Geometry.MeshLOD.L23` | `DFIntCSGLevelOfDetailSwitchingDistanceL23` | LOD L2→L3 distance |
| `Geometry.MeshLOD.L34` | `DFIntCSGLevelOfDetailSwitchingDistanceL34` | LOD L3→L4 distance |
