# F1: Bloxstrap FastFlag Injection Mechanism — Source Code Analysis

**Date**: 2026-08-10
**Source**: GitHub `bloxstraplabs/bloxstrap` (main branch, commit `02db760`)
**Repository**: https://github.com/bloxstraplabs/bloxstrap

---

## 1. FastFlagManager — Core Class

**Claim**: Bloxstrap stores FastFlags as a `Dictionary<string, object>` serialized to `ClientAppSettings.json` in the Bloxstrap Modifications folder (NOT directly in the Roblox version directory).

**Source**: `Bloxstrap/FastFlagManager.cs`
**URL**: https://raw.githubusercontent.com/bloxstraplabs/bloxstrap/main/Bloxstrap/FastFlagManager.cs

```csharp
public class FastFlagManager : JsonManager<Dictionary<string, object>>
{
    private Dictionary<string, object> OriginalProp = new();

    public override string ClassName => nameof(FastFlagManager);
    public override string FileName => "ClientAppSettings.json";
    public override string FileLocation => Path.Combine(Paths.Modifications, "ClientSettings", FileName);

    public bool Changed => !OriginalProp.SequenceEqual(Prop);

    public static IReadOnlyDictionary<string, string> PresetFlags = new Dictionary<string, string>
    {
        { "Rendering.ManualFullscreen", "FFlagHandleAltEnterFullscreenManually" },
        { "Rendering.DisableScaling", "DFFlagDisableDPIScale" },
        { "Rendering.MSAA", "FIntDebugForceMSAASamples" },
        { "Rendering.TextureQuality.OverrideEnabled", "DFFlagTextureQualityOverrideEnabled" },
        { "Rendering.TextureQuality.Level", "DFIntTextureQualityOverride" },
    };
```

**Key insight**: `FileLocation` = `{Bloxstrap_Base_Dir}/Modifications/ClientSettings/ClientAppSettings.json`. This is Bloxstrap's staging area — the file gets COPIED to the actual Roblox version directory during boot.

**Confidence**: HIGH

---

## 2. FastFlag SetValue / GetValue — How Flags Are Stored

**Claim**: All FastFlag values are stored as strings. Setting a value to `null` deletes it.

**Source**: `Bloxstrap/FastFlagManager.cs`

```csharp
// all fflags are stored as strings
// to delete a flag, set the value as null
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

public string? GetValue(string key)
{
    if (Prop.TryGetValue(key, out object? value) && value is not null)
        return value.ToString();
    return null;
}
```

**Confidence**: HIGH

---

## 3. FastFlag Preset System — Built-in Rendering Flags

**Claim**: Bloxstrap has a preset system that maps UI-friendly names to actual Roblox FastFlag names. Only 5 presets are built in.

**Source**: `Bloxstrap/FastFlagManager.cs`

```csharp
public static IReadOnlyDictionary<string, string> PresetFlags = new Dictionary<string, string>
{
    { "Rendering.ManualFullscreen", "FFlagHandleAltEnterFullscreenManually" },
    { "Rendering.DisableScaling", "DFFlagDisableDPIScale" },
    { "Rendering.MSAA", "FIntDebugForceMSAASamples" },
    { "Rendering.TextureQuality.OverrideEnabled", "DFFlagTextureQualityOverrideEnabled" },
    { "Rendering.TextureQuality.Level", "DFIntTextureQualityOverride" },
};

public static IReadOnlyDictionary<MSAAMode, string?> MSAAModes => new Dictionary<MSAAMode, string?>
{
    { MSAAMode.Default, null },
    { MSAAMode.x1, "1" },
    { MSAAMode.x2, "2" },
    { MSAAMode.x4, "4" }
};

public static IReadOnlyDictionary<TextureQuality, string?> TextureQualityLevels => new Dictionary<TextureQuality, string?>
{
    { TextureQuality.Default, null },
    { TextureQuality.Level0, "0" },
    { TextureQuality.Level1, "1" },
    { TextureQuality.Level2, "2" },
    { TextureQuality.Level3, "3" },
};
```

**Key insight**: Bloxstrap does NOT set any "anti-stutter" or FPS-unlocking flags by default. The presets are only: manual fullscreen, DPI scaling disable, MSAA samples, and texture quality override. Users must manually add other FastFlags.

**Confidence**: HIGH

---

## 4. JsonManager — Base Persistence Layer

**Claim**: FastFlagManager inherits from `JsonManager<Dictionary<string, object>>` which handles JSON serialization/deserialization with file hashing for change detection.

**Source**: `Bloxstrap/JsonManager.cs`
**URL**: https://raw.githubusercontent.com/bloxstraplabs/bloxstrap/main/Bloxstrap/JsonManager.cs

```csharp
public class JsonManager<T> where T : class, new()
{
    protected T _prop = new();
    public string? LastFileHash { get; private set; }
    public bool Loaded { get; protected set; } = false;

    public virtual bool Load(bool alertFailure = true)
    {
        // ...
        if (File.Exists(FileLocation))
        {
            string contents = File.ReadAllText(FileLocation);
            T? settings = JsonSerializer.Deserialize<T>(contents);
            _prop = settings;
            Loaded = true;
            LastFileHash = MD5Hash.FromString(contents);
            return true;
        }
        // ...
    }

    public virtual void Save()
    {
        Directory.CreateDirectory(Path.GetDirectoryName(FileLocation)!);
        string contents = JsonSerializer.Serialize(Prop, new JsonSerializerOptions { WriteIndented = true });
        File.WriteAllText(FileLocation, contents);
        LastFileHash = MD5Hash.FromString(contents);
    }

    public bool HasFileOnDiskChanged()
    {
        if (string.IsNullOrEmpty(LastFileHash) && File.Exists(FileLocation))
            return true;
        return LastFileHash != MD5Hash.FromFile(FileLocation);
    }
}
```

**Confidence**: HIGH

---

## 5. ClientAppSettings.json Path Resolution

**Claim**: The target path for ClientAppSettings.json is `{Roblox_Versions_Dir}/{VersionGUID}/ClientSettings/ClientAppSettings.json`. Bloxstrap stages files in `{Bloxstrap_Base}/Modifications/` and copies them during boot.

**Source**: `Bloxstrap/Paths.cs` + `Bloxstrap/AppData/CommonAppData.cs`
**URL**: https://raw.githubusercontent.com/bloxstraplabs/bloxstrap/main/Bloxstrap/Paths.cs

```csharp
// Paths.cs
static class Paths
{
    public static string LocalAppData => Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
    public static string Base { get; private set; } = "";      // Bloxstrap's own install dir
    public static string Versions { get; private set; } = "";   // {Base}/Versions
    public static string Modifications { get; private set; } = ""; // {Base}/Modifications

    public static void Initialize(string baseDirectory)
    {
        Base = baseDirectory;
        Versions = Path.Combine(Base, "Versions");
        Modifications = Path.Combine(Base, "Modifications");
    }
}

// CommonAppData.cs
public abstract class CommonAppData
{
    public string Directory => Path.Combine(Paths.Versions, DistributionState.VersionGuid);
    public string ExecutablePath => Path.Combine(Directory, ExecutableName);
}
```

**Actual Roblox path**: `%LocalAppData%\Roblox\Versions\{VersionGUID}\ClientSettings\ClientAppSettings.json`
**Bloxstrap staging path**: `{BloxstrapBase}\Modifications\ClientSettings\ClientAppSettings.json`

**Confidence**: HIGH

---

## 6. Bootstrapper.Run() — Full Sequence of Operations

**Claim**: The bootstrapper follows this exact sequence: Connect → Check Updates → Mutex → Get Version Info → Cleanup → Download/Upgrade → ApplyModifications → Register → Launch.

**Source**: `Bloxstrap/Bootstrapper.cs` (Run method, ~line 185-313)
**URL**: https://raw.githubusercontent.com/bloxstraplabs/bloxstrap/main/Bloxstrap/Bootstrapper.cs

```csharp
public async Task Run()
{
    // 1. Initialize connectivity check
    SetStatus(Strings.Bootstrapper_Status_Connecting);
    var connectionResult = await Deployment.InitializeConnectivity();

    // 2. Check for Bloxstrap self-updates
    if (App.Settings.Prop.CheckForUpdates && !App.LaunchSettings.UpgradeFlag.Active)
    {
        bool updatePresent = await CheckForUpdates();
        if (updatePresent) return;
    }

    // 3. Determine launch mode (Player vs Studio)
    if (_launchMode == LaunchMode.Unknown)
    {
        await SafeGetLatestVersionInfo();
        if (_launchMode == LaunchMode.Unknown)
            throw new ApplicationException("Failed to deduce launch type");
    }

    // 4. Mutex — ensure single instance
    bool mutexExists = Utilities.DoesMutexExist(MutexName);
    await using var mutex = new AsyncMutex(false, MutexName);
    await mutex.AcquireAsync(_cancelTokenSource.Token);

    // 5. Get latest version info (channel, version GUID, package manifest)
    await SafeGetLatestVersionInfo();

    // 6. Cleanup old versions
    CleanupVersionsFolder();

    // 7. Download/upgrade Roblox if needed
    if (!_noConnection)
    {
        if (AppData.DistributionState.VersionGuid != _latestVersionGuid || _mustUpgrade)
        {
            if (IsEligibleForBackgroundUpdate())
                StartBackgroundUpdater();
            else
                await UpgradeRoblox();
        }

        // 8. APPLY MODIFICATIONS (FastFlags + file mods)
        allModificationsApplied = await ApplyModifications();
    }

    // 9. Register in Windows registry
    if (IsStudioLaunch)
        WindowsRegistry.RegisterStudio();
    else
        WindowsRegistry.RegisterPlayer();

    // 10. Launch Roblox
    if (!App.LaunchSettings.NoLaunchFlag.Active && !_cancelTokenSource.IsCancellationRequested)
        StartRoblox();
}
```

**Confidence**: HIGH

---

## 7. ApplyModifications — How FastFlags Get Injected

**Claim**: `ApplyModifications()` copies ALL files from `{BloxstrapBase}/Modifications/` to the Roblox version directory, INCLUDING `ClientSettings/ClientAppSettings.json`. This is how FastFlags reach Roblox.

**Source**: `Bloxstrap/Bootstrapper.cs` (ApplyModifications method, ~line 1257-1453)

```csharp
private async Task<bool> ApplyModifications()
{
    List<string> modFolderFiles = new();
    Directory.CreateDirectory(Paths.Modifications);

    // ... font handling omitted for brevity ...

    foreach (string file in Directory.GetFiles(Paths.Modifications, "*.*", SearchOption.AllDirectories))
    {
        string relativeFile = file.Substring(Paths.Modifications.Length + 1);

        // CRITICAL: If UseFastFlagManager is false, SKIP ClientAppSettings.json
        if (!App.Settings.Prop.UseFastFlagManager &&
            String.Equals(relativeFile, "ClientSettings\\ClientAppSettings.json", StringComparison.OrdinalIgnoreCase))
            continue;

        if (relativeFile.EndsWith(".lock"))
            continue;

        modFolderFiles.Add(relativeFile);

        string fileModFolder = Path.Combine(Paths.Modifications, relativeFile);
        string fileVersionFolder = Path.Combine(_latestVersionDirectory, relativeFile);

        // Skip if file already exists and MD5 matches
        if (File.Exists(fileVersionFolder) && MD5Hash.FromFile(fileModFolder) == MD5Hash.FromFile(fileVersionFolder))
            continue;

        Directory.CreateDirectory(Path.GetDirectoryName(fileVersionFolder)!);

        Filesystem.AssertReadOnly(fileVersionFolder);
        try
        {
            File.Copy(fileModFolder, fileVersionFolder, true);
            Filesystem.AssertReadOnly(fileVersionFolder);
        }
        catch (Exception ex)
        {
            success = false;
        }
    }

    // Handle deleted mods — restore originals from packages
    var fileRestoreMap = new Dictionary<string, List<string>>();
    foreach (string fileLocation in AppData.DistributionState.ModManifest)
    {
        if (modFolderFiles.Contains(fileLocation))
            continue;
        // ... restore logic ...
    }

    // Save manifest
    if (App.LaunchSettings.BackgroundUpdaterFlag.Active || !AppData.DistributionStateManager.HasFileOnDiskChanged())
    {
        AppData.DistributionState.ModManifest = modFolderFiles;
        AppData.DistributionStateManager.Save();
    }

    return success;
}
```

**Key injection flow**:
1. FastFlagManager.Save() → writes to `{BloxstrapBase}/Modifications/ClientSettings/ClientAppSettings.json`
2. Bootstrapper.ApplyModifications() → copies from Modifications/ to `{Versions}/{VersionGUID}/`
3. Roblox reads `{Versions}/{VersionGUID}/ClientSettings/ClientAppSettings.json` at startup

**Confidence**: HIGH

---

## 8. StartRoblox — Process Launch Details

**Claim**: Bloxstrap launches Roblox as a normal process (no explicit process priority modification). It does NOT set PriorityClass.

**Source**: `Bloxstrap/Bootstrapper.cs` (StartRoblox method, ~line 558-650)

```csharp
private void StartRoblox()
{
    SetStatus(Strings.Bootstrapper_Status_Starting);

    var startInfo = new ProcessStartInfo()
    {
        FileName = AppData.ExecutablePath,
        Arguments = _launchCommandLine,
        WorkingDirectory = AppData.Directory
    };

    if (_launchMode == LaunchMode.Player && ShouldRunAsAdmin())
    {
        startInfo.Verb = "runas";
        startInfo.UseShellExecute = true;
    }

    // Launch process
    try
    {
        using var process = Process.Start(startInfo)!;
        _appPid = process.Id;
    }
    catch (Win32Exception ex) when (ex.NativeErrorCode == 1223)
    {
        return; // UAC cancelled
    }

    // Wait for log file to appear
    logCreatedEvent.WaitOne(TimeSpan.FromSeconds(15));

    // Launch custom integrations
    foreach (var integration in App.Settings.Prop.CustomIntegrations)
    {
        // ... launch each integration ...
    }

    // Start activity watcher if enabled
    if (App.Settings.Prop.EnableActivityTracking || ...)
    {
        Process.Start(Paths.Process, args); // launches watcher
    }
}
```

**Key insight**: NO `Process.PriorityClass` is set. Bloxstrap does NOT modify Roblox's process priority. It launches Roblox as a normal process.

**Confidence**: HIGH

---

## 9. Default FastFlagManager Setting

**Claim**: `UseFastFlagManager` defaults to `true` in Bloxstrap settings, meaning ClientAppSettings.json is always copied by default.

**Source**: `Bloxstrap/Models/Persistable/Settings.cs`
**URL**: https://raw.githubusercontent.com/bloxstraplabs/bloxstrap/main/Bloxstrap/Models/Persistable/Settings.cs

```csharp
public class Settings
{
    public bool UseFastFlagManager { get; set; } = true;
    // ... other settings ...
}
```

**Confidence**: HIGH

---

## 10. Embedded AppSettings.xml

**Claim**: Bloxstrap writes a static `AppSettings.xml` to the Roblox directory containing content folder and base URL configuration.

**Source**: `Bloxstrap/Bootstrapper.cs` (constant, ~line 38-43)

```csharp
private const string AppSettings =
    "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\r\n" +
    "<Settings>\r\n" +
    "	<ContentFolder>content</ContentFolder>\r\n" +
    "	<BaseUrl>http://www.roblox.com</BaseUrl>\r\n" +
    "</Settings>\r\n";
```

**Confidence**: HIGH

---

## 11. Roblox Version Directory Structure

**Claim**: The Roblox executable path is `{BloxstrapBase}/Versions/{VersionGUID}/RobloxPlayerBeta.exe`

**Source**: `Bloxstrap/AppData/RobloxPlayerData.cs` + `Bloxstrap/AppData/CommonAppData.cs`
**URL**: https://raw.githubusercontent.com/bloxstraplabs/bloxstrap/main/Bloxstrap/AppData/RobloxPlayerData.cs

```csharp
public class RobloxPlayerData : CommonAppData, IAppData
{
    public string ProductName => "Roblox";
    public string BinaryType => "WindowsPlayer";
    public string ProcessName => "RobloxPlayerBeta";
    public override string ExecutableName => "RobloxPlayerBeta.exe";
}

// CommonAppData.cs
public string Directory => Path.Combine(Paths.Versions, DistributionState.VersionGuid);
public string ExecutablePath => Path.Combine(Directory, ExecutableName);
```

**Actual path**: `{BloxstrapBase}/Versions/{VersionGUID}/RobloxPlayerBeta.exe`
**Note**: This is NOT `%LocalAppData%\Roblox\` — Bloxstrap manages its own version directories.

**Confidence**: HIGH

---

## 12. Compatibility Flags Migration

**Claim**: Bloxstrap migrates Windows AppCompat flags (like RUNASADMIN) when Roblox updates to a new version directory.

**Source**: `Bloxstrap/Bootstrapper.cs` (MigrateCompatibilityFlags, ~line 938-955)

```csharp
private void MigrateCompatibilityFlags()
{
    string oldClientLocation = Path.Combine(Paths.Versions, AppData.DistributionState.VersionGuid, AppData.ExecutableName);
    string newClientLocation = Path.Combine(_latestVersionDirectory, AppData.ExecutableName);

    using RegistryKey appFlagsKey = Registry.CurrentUser.CreateSubKey(
        $"SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\AppCompatFlags\\Layers");
    string? appFlags = appFlagsKey.GetValue(oldClientLocation) as string;

    if (appFlags is not null)
    {
        appFlagsKey.SetValueSafe(newClientLocation, appFlags);
        appFlagsKey.DeleteValueSafe(oldClientLocation);
    }
}
```

**Confidence**: HIGH

---

## Summary of Key Architectural Facts

| Aspect | Detail |
|--------|--------|
| **Storage format** | `Dictionary<string, object>` → JSON (`ClientAppSettings.json`) |
| **Staging directory** | `{BloxstrapBase}/Modifications/ClientSettings/` |
| **Target directory** | `{BloxstrapBase}/Versions/{VersionGUID}/ClientSettings/` |
| **Injection method** | File copy during `ApplyModifications()` |
| **Default FastFlags set** | NONE (only presets available: MSAA, texture quality, DPI scaling, fullscreen) |
| **Process priority** | NOT modified by Bloxstrap |
| **Anti-stutter flags** | NOT set by default |
| **FPS unlock** | NOT included — users must add manually |
| **Update resilience** | Mods are re-applied every boot via manifest tracking |
| **UseFastFlagManager** | Defaults to `true` — gates whether `ClientAppSettings.json` is copied |

---

## What This Means for Our Optimizer

1. **ClientAppSettings.json is the injection target** — write a JSON file with `{"FlagName": "Value"}` entries
2. **Path**: `%LocalAppData%\Roblox\Versions\{version}\ClientSettings\ClientAppSettings.json` (stock Roblox) or via Bloxstrap's staging folder
3. **Bloxstrap re-applies mods every launch** — our optimizer should either integrate with Bloxstrap's mod system or write directly to the version directory
4. **No default performance flags** — Bloxstrap doesn't set any FPS/stutter/latency flags by default, leaving room for our optimizer to add value
5. **Process priority is NOT handled** — our optimizer can differentiate by setting process priority after launch
