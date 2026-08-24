Write-Host "=== GSMTC Media Detection Deep Test ===" -ForegroundColor Cyan
Write-Host ""

# 1. Check if Spotify is using media controls
Write-Host "[1] Spotify Process Details:" -ForegroundColor Yellow
$spotify = Get-Process -Name "Spotify" -ErrorAction SilentlyContinue
if ($spotify) {
    foreach ($p in $spotify) {
        try {
            Write-Host "  PID $($p.Id): $($p.MainModule.FileName)" -ForegroundColor White
        } catch {
            Write-Host "  PID $($p.Id): (access denied)" -ForegroundColor Gray
        }
    }
}

Write-Host ""

# 2. Check media-related registry settings
Write-Host "[2] Media Registry Settings:" -ForegroundColor Yellow

# Check if media transport is enabled
$mediaPath = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Media"
if (Test-Path $mediaPath) {
    Get-ItemProperty $mediaPath -ErrorAction SilentlyContinue | ForEach-Object {
        $_.PSObject.Properties | Where-Object { $_.Name -notlike "PS*" } | ForEach-Object {
            Write-Host "  $($_.Name) = $($_.Value)"
        }
    }
}

# Check media player settings
$mediaPlayerPath = "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\MediaPlayer"
if (Test-Path $mediaPlayerPath) {
    Write-Host "  MediaPlayer registry exists" -ForegroundColor Gray
}

Write-Host ""

# 3. Check Windows.Media DLLs
Write-Host "[3] Windows.Media DLLs:" -ForegroundColor Yellow
$mediaDlls = @(
    "$env:SystemRoot\System32\Windows.Media.dll",
    "$env:SystemRoot\System32\Windows.Media.MediaControl.dll",
    "$env:SystemRoot\System32\Windows.Media.Devices.dll",
    "$env:SystemRoot\System32\Windows.Media.SpeechSynthesis.dll"
)
foreach ($dll in $mediaDlls) {
    if (Test-Path $dll) {
        $ver = (Get-Item $dll).VersionInfo.FileVersion
        Write-Host "  [OK] $(Split-Path $dll -Leaf) ($ver)" -ForegroundColor Green
    } else {
        Write-Host "  [FAIL] $(Split-Path $dll -Leaf) - MISSING" -ForegroundColor Red
    }
}

Write-Host ""

# 4. Check WinRT activation
Write-Host "[4] WinRT Media Activation:" -ForegroundColor Yellow
$winrtClasses = @(
    "HKLM:\SOFTWARE\Microsoft\WindowsRuntime\ActivatableClassId\Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager",
    "HKLM:\SOFTWARE\Microsoft\WindowsRuntime\ActivatableClassId\Windows.Media.Control.GlobalSystemMediaTransportControlsSession",
    "HKLM:\SOFTWARE\Microsoft\WindowsRuntime\ActivatableClassId\Windows.Media.SystemMediaTransportControls"
)
foreach ($cls in $winrtClasses) {
    if (Test-Path $cls) {
        $className = Split-Path $cls -Leaf
        Write-Host "  [OK] $className registered" -ForegroundColor Green
    } else {
        Write-Host "  [FAIL] $(Split-Path $cls -Leaf) NOT registered" -ForegroundColor Red
    }
}

Write-Host ""

# 5. Check for ZuneMusic (media player app) - Oneclick removes it
Write-Host "[5] Media Player App:" -ForegroundColor Yellow
$zuneMusic = Get-AppxPackage -Name "*ZuneMusic*" -ErrorAction SilentlyContinue
if ($zuneMusic) {
    Write-Host "  [OK] ZuneMusic installed: $($zuneMusic.PackageFullName)" -ForegroundColor Green
} else {
    Write-Host "  [!!] ZuneMusic REMOVED by optimizer" -ForegroundColor Red
    Write-Host "       This may affect media transport controls" -ForegroundColor Red
}

$mediaPlayer = Get-AppxPackage -Name "*Microsoft.MediaPlayer*" -ErrorAction SilentlyContinue
if ($mediaPlayer) {
    Write-Host "  [OK] MediaPlayer installed" -ForegroundColor Green
}

Write-Host ""

# 6. Check media-related services
Write-Host "[6] Media Services:" -ForegroundColor Yellow
$mediaServices = @("WMPNetworkSvc", "stisvc", "FrameServer", "WiaRpc", "midisrv")
foreach ($ms in $mediaServices) {
    $svc = Get-Service -Name $ms -ErrorAction SilentlyContinue
    if ($svc) {
        Write-Host "  $ms : $($svc.Status) ($($svc.StartType))" -ForegroundColor $(if ($svc.Status -eq "Running") {"Green"} else {"Gray"})
    }
}

Write-Host ""

# 7. Test if Spotify registers as a media session
Write-Host "[7] Spotify Media Session Test:" -ForegroundColor Yellow
Write-Host "  Attempting to detect Spotify via WinRT..." -ForegroundColor Gray

# Use a different approach - check if there are any media-related windows
$spotifyWindows = Get-Process -Name "Spotify" -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 }
if ($spotifyWindows) {
    foreach ($w in $spotifyWindows) {
        Write-Host "  Spotify window: PID=$($w.Id), Title='$($w.MainWindowTitle)'" -ForegroundColor White
    }
} else {
    Write-Host "  No Spotify windows with visible handles" -ForegroundColor Yellow
}

Write-Host ""

# 8. Check for media-related COM objects
Write-Host "[8] COM Media Objects:" -ForegroundColor Yellow
$comMedia = "HKLM:\SOFTWARE\Classes\CLSID"
$mediaClsids = @(
    "{2B9F6A40-B2CE-4B5B-8BEB-B4C3B4B7B4B4}"  # MediaSession
)
foreach ($clsid in $mediaClsids) {
    $path = "$comMedia\$clsid"
    if (Test-Path $path) {
        Write-Host "  [OK] $clsid registered" -ForegroundColor Green
    }
}

Write-Host ""

# 9. Check if background apps are truly enabled
Write-Host "[9] Background App Status (detailed):" -ForegroundColor Yellow
$baa = Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications" -ErrorAction SilentlyContinue
Write-Host "  GlobalUserDisabled = $($baa.GlobalUserDisabled) (should be empty or 0)"

# Check Migrated key
$migrated = Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications\Migrated" -ErrorAction SilentlyContinue
if ($migrated) {
    Write-Host "  Migrated key exists with values:" -ForegroundColor Gray
    $migrated.PSObject.Properties | Where-Object { $_.Name -notlike "PS*" } | ForEach-Object {
        Write-Host "    $($_.Name) = $($_.Value)"
    }
}

Write-Host ""

# 10. Check Group Policy for background apps
Write-Host "[10] Group Policy Background Apps:" -ForegroundColor Yellow
$gpPath = "HKLM:\SOFTWARE\Policies\Microsoft\Windows\AppPrivacy"
if (Test-Path $gpPath) {
    $letBg = Get-ItemProperty $gpPath -Name "LetAppsRunInBackground" -ErrorAction SilentlyContinue
    if ($letBg) {
        Write-Host "  LetAppsRunInBackground = $($letBg.LetAppsRunInBackground)" -ForegroundColor $(if ($letBg.LetAppsRunInBackground -eq 2) {"Red"} else {"Green"})
    } else {
        Write-Host "  No background app policy set" -ForegroundColor Green
    }
} else {
    Write-Host "  No AppPrivacy policy key" -ForegroundColor Green
}

Write-Host ""
Write-Host "=== Deep Test Complete ===" -ForegroundColor Cyan
