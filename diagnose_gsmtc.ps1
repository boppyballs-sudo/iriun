# DEEP DIAGNOSTIC: Why GSMTC can't detect Spotify
# Checks everything the previous fixes missed

$ErrorActionPreference = "SilentlyContinue"
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  DEEP DIAGNOSTIC - GSMTC/Spotify Detection" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

$issues = 0

# ---- 1. Windows Audio Services ----
Write-Host "[1/10] Windows Audio Services" -ForegroundColor Yellow
$audioServices = @("Audiosrv", "AudioEndpointBuilder", "AudioSrv")
foreach ($name in $audioServices) {
    $svc = Get-Service -Name $name -ErrorAction SilentlyContinue
    if ($svc) {
        if ($svc.Status -eq "Running") {
            Write-Host "  [OK] $name - Running" -ForegroundColor Green
        } else {
            Write-Host "  [!!] $name - $($svc.Status) (STARTING)" -ForegroundColor Yellow
            Start-Service -Name $name -ErrorAction SilentlyContinue
            $svc = Get-Service -Name $name -ErrorAction SilentlyContinue
            Write-Host "       After start: $($svc.Status)" -ForegroundColor $(if ($svc.Status -eq "Running") {"Green"} else {"Red"})
            if ($svc.Status -ne "Running") { $issues++ }
        }
    } else {
        Write-Host "  [FAIL] $name - NOT FOUND" -ForegroundColor Red
        $issues++
    }
}

# ---- 2. RuntimeBroker ----
Write-Host ""
Write-Host "[2/10] RuntimeBroker Process" -ForegroundColor Yellow
$rb = Get-Process -Name "RuntimeBroker" -ErrorAction SilentlyContinue
if ($rb) {
    Write-Host "  [OK] RuntimeBroker running ($($rb.Count) instances)" -ForegroundColor Green
} else {
    Write-Host "  [WARN] RuntimeBroker not running (may start on demand)" -ForegroundColor Yellow
}

# ---- 3. Background App Permissions (per-app level) ----
Write-Host ""
Write-Host "[3/10] Background App Permissions" -ForegroundColor Yellow

# Check global setting
$baa = Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications" -ErrorAction SilentlyContinue
if ($baa.GlobalUserDisabled -eq 1) {
    Write-Host "  [FAIL] GlobalUserDisabled = 1 (background apps BLOCKED)" -ForegroundColor Red
    $issues++
} else {
    Write-Host "  [OK] GlobalUserDisabled not set or = 0" -ForegroundColor Green
}

# Check if background apps are allowed via policy
$policyPath = "HKLM:\SOFTWARE\Policies\Microsoft\Windows\AppPrivacy"
if (Test-Path $policyPath) {
    $letAppsRunBg = Get-ItemProperty $policyPath -Name "LetAppsRunInBackground" -ErrorAction SilentlyContinue
    if ($letAppsRunBg -and $letAppsRunBg.LetAppsRunInBackground -eq 2) {
        Write-Host "  [FAIL] Group Policy: LetAppsRunInBackground = Force Deny" -ForegroundColor Red
        $issues++
    } else {
        Write-Host "  [OK] No group policy blocking background apps" -ForegroundColor Green
    }
} else {
    Write-Host "  [OK] No AppPrivacy policy key" -ForegroundColor Green
}

# ---- 4. Spotify specifically ----
Write-Host ""
Write-Host "[4/10] Spotify Installation & Registration" -ForegroundColor Yellow

# Check if Spotify is installed
$spotifyPaths = @(
    "$env:APPDATA\Spotify\Spotify.exe",
    "$env:LOCALAPPDATA\Microsoft\WindowsApps\Spotify.exe",
    "C:\Program Files\WindowsApps\Spotify*"
)
$spotifyFound = $false
foreach ($path in $spotifyPaths) {
    if (Test-Path $path) {
        Write-Host "  [OK] Spotify found at: $path" -ForegroundColor Green
        $spotifyFound = $true
    }
}
if (-not $spotifyFound) {
    Write-Host "  [WARN] Spotify not found in common locations" -ForegroundColor Yellow
}

# Check Spotify package registration
$spotifyPkg = Get-AppxPackage -Name "*Spotify*" -ErrorAction SilentlyContinue
if ($spotifyPkg) {
    Write-Host "  [OK] Spotify AppX package registered: $($spotifyPkg.PackageFullName)" -ForegroundColor Green
} else {
    Write-Host "  [INFO] Spotify not registered as AppX (desktop app is normal)" -ForegroundColor Gray
}

# Check if Spotify is running
$spotifyProc = Get-Process -Name "Spotify" -ErrorAction SilentlyContinue
if ($spotifyProc) {
    Write-Host "  [OK] Spotify is running ($($spotifyProc.Count) processes)" -ForegroundColor Green
} else {
    Write-Host "  [WARN] Spotify is not running - start it and play music first" -ForegroundColor Yellow
}

# ---- 5. GSMTC Test (direct) ----
Write-Host ""
Write-Host "[5/10] GSMTC Direct Test" -ForegroundColor Yellow
try {
    Add-Type -AssemblyName System.Runtime.WindowsRuntime -ErrorAction Stop
    $null = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager,Windows.Media.Control,ContentType=WindowsRuntime]
    Write-Host "  [OK] GSMTC type loaded" -ForegroundColor Green

    # Try to actually get sessions
    $asyncOp = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager]::RequestAsync()
    $sessionManager = $asyncOp.GetAwaiter().GetResult()
    if ($sessionManager) {
        Write-Host "  [OK] SessionManager obtained" -ForegroundColor Green
        $sessions = $sessionManager.GetSessions()
        Write-Host "  [INFO] Active sessions: $($sessions.Count)" -ForegroundColor Cyan
        foreach ($s in $sessions) {
            $props = $s.TryGetMediaPropertiesAsync().GetAwaiter().GetResult()
            $pb = $s.GetPlaybackInfo()
            Write-Host "    - $($s.SourceAppUserModelId): '$($props.Title)' by '$($props.Artist)' [$($pb.PlaybackStatus)]" -ForegroundColor White
        }
        if ($sessions.Count -eq 0) {
            Write-Host "  [!!] No media sessions found - Spotify may not be registering" -ForegroundColor Red
            $issues++
        }
    } else {
        Write-Host "  [FAIL] Could not get SessionManager" -ForegroundColor Red
        $issues++
    }
} catch {
    Write-Host "  [FAIL] GSMTC test failed: $($_.Exception.Message)" -ForegroundColor Red
    $issues++
}

# ---- 6. COM/WinRT Registration ----
Write-Host ""
Write-Host "[6/10] COM/WinRT Registration" -ForegroundColor Yellow

# Check if Windows.Media.Control WinRT component is registered
$winrtMedia = "HKLM:\SOFTWARE\Microsoft\WindowsRuntime\ActivatableClassId\Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager"
if (Test-Path $winrtMedia) {
    Write-Host "  [OK] GSMTC WinRT class registered in registry" -ForegroundColor Green
} else {
    Write-Host "  [FAIL] GSMTC WinRT class NOT in registry" -ForegroundColor Red
    $issues++
}

# Check Windows.Media DLLs
$mediaDlls = @(
    "$env:SystemRoot\System32\Windows.Media.dll",
    "$env:SystemRoot\System32\Windows.Media.MediaControl.dll"
)
foreach ($dll in $mediaDlls) {
    if (Test-Path $dll) {
        Write-Host "  [OK] $(Split-Path $dll -Leaf) present" -ForegroundColor Green
    } else {
        Write-Host "  [FAIL] $(Split-Path $dll -Leaf) MISSING" -ForegroundColor Red
        $issues++
    }
}

# ---- 7. DisallowedBackgroundApps (another registry block) ----
Write-Host ""
Write-Host "[7/10] Additional Background App Blocks" -ForegroundColor Yellow

$exclPath = "HKCU:\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications\Migrated"
if (Test-Path $exclPath) {
    Write-Host "  [INFO] Migrated background app list exists" -ForegroundColor Gray
}

# Check LetAppsRunInBackground per-app
$appSettings = "HKCU:\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications"
$spotifyBg = Get-ItemProperty "$appSettings\SpotifyAB.SpotifyMusic_zpdnekdrzrea0" -ErrorAction SilentlyContinue
if ($spotifyBg) {
    Write-Host "  [INFO] Spotify background setting: UserDisabled=$($spotifyBg.UserDisabled)" -ForegroundColor Gray
}

# ---- 8. Network/Loopback (GSMTC uses ALPC/COM) ----
Write-Host ""
Write-Host "[8/10] Firewall/BFE Check" -ForegroundColor Yellow
$bfe = Get-Service -Name "BFE" -ErrorAction SilentlyContinue
if ($bfe -and $bfe.Status -eq "Running") {
    Write-Host "  [OK] BFE (Base Filtering Engine) running" -ForegroundColor Green
} else {
    Write-Host "  [FAIL] BFE not running - firewall/COM may be broken" -ForegroundColor Red
    $issues++
}

# Check mpssvc (Windows Firewall)
$fw = Get-Service -Name "mpssvc" -ErrorAction SilentlyContinue
if ($fw) {
    if ($fw.Status -eq "Running") {
        Write-Host "  [OK] Windows Firewall running" -ForegroundColor Green
    } else {
        Write-Host "  [WARN] Windows Firewall not running" -ForegroundColor Yellow
    }
} else {
    Write-Host "  [!!] mpssvc (Windows Firewall) service DELETED by Process Destroyer" -ForegroundColor Red
    $issues++
}

# ---- 9. Windhawk Process Details ----
Write-Host ""
Write-Host "[9/10] Windhawk Process Details" -ForegroundColor Yellow
$wh = Get-Process -Name "windhawk*" -ErrorAction SilentlyContinue
if ($wh) {
    foreach ($p in $wh) {
        Write-Host "  PID $($p.Id): Started $($p.StartTime)" -ForegroundColor White
    }
} else {
    Write-Host "  [WARN] Windhawk not running" -ForegroundColor Yellow
}

# Check if windhawk tool-mod process exists
$whToolMod = Get-Process -Name "windhawk" -ErrorAction SilentlyContinue | Where-Object {
    try { $_.MainModule.FileName -like "*windhawk*" } catch { $false }
}
if ($whToolMod) {
    Write-Host "  [OK] Windhawk tool-mod process found" -ForegroundColor Green
}

# ---- 10. Oneclick Optimizer Registry Damage ----
Write-Host ""
Write-Host "[10/10] Oneclick Optimizer Registry Damage" -ForegroundColor Yellow

# Check background apps policy
$bgPolicy = Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications" -ErrorAction SilentlyContinue
$props = $bgPolicy.PSObject.Properties | Where-Object { $_.Name -notlike "PS*" }
foreach ($p in $props) {
    Write-Host "  $($p.Name) = $($p.Value)" -ForegroundColor White
}

# Check ContentDeliveryManager
$cdm = Get-ItemProperty "HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\ContentDeliveryManager" -ErrorAction SilentlyContinue
if ($cdm.SilentInstalledAppsEnabled -eq 0) {
    Write-Host "  [INFO] SilentInstalledAppsEnabled = 0 (may affect app registration)" -ForegroundColor Gray
}

# Check if Transparency effects are disabled (affects DWM/acrylic)
$transparency = Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize" -Name "EnableTransparency" -ErrorAction SilentlyContinue
if ($transparency -and $transparency.EnableTransparency -eq 0) {
    Write-Host "  [INFO] Transparency disabled (may affect Windhawk acrylic blur)" -ForegroundColor Gray
}

# ---- SUMMARY ----
Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
if ($issues -eq 0) {
    Write-Host "  No critical issues found!" -ForegroundColor Green
    Write-Host "  If Spotify still isn't detected:" -ForegroundColor Yellow
    Write-Host "    1. Close Spotify completely" -ForegroundColor White
    Write-Host "    2. Open Task Manager > kill all Spotify processes" -ForegroundColor White
    Write-Host "    3. Re-open Spotify and play a song" -ForegroundColor White
    Write-Host "    4. Check Windhawk logs for errors" -ForegroundColor White
} else {
    Write-Host "  Found $issues critical issues!" -ForegroundColor Red
    Write-Host "  Run the fix script to resolve them." -ForegroundColor Yellow
}
Write-Host "================================================" -ForegroundColor Cyan
