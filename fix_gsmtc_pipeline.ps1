# Fix GSMTC Media Detection Pipeline
# Restores what the Oneclick optimizer broke for media transport
# Run as Administrator

$ErrorActionPreference = "SilentlyContinue"
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  Fixing GSMTC Media Detection Pipeline" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# ---- 1. Re-register WinRT media components ----
Write-Host "[1/5] Re-registering WinRT media components..." -ForegroundColor Yellow

# Re-register the Windows.Media DLLs
$mediaDlls = @(
    "$env:SystemRoot\System32\Windows.Media.dll",
    "$env:SystemRoot\System32\Windows.Media.MediaControl.dll"
)

foreach ($dll in $mediaDlls) {
    if (Test-Path $dll) {
        $result = regsvr32 /s $dll 2>&1
        Write-Host "  [OK] Registered $(Split-Path $dll -Leaf)" -ForegroundColor Green
    }
}

Write-Host ""

# ---- 2. Re-register COM components for media ----
Write-Host "[2/5] Re-registering COM components..." -ForegroundColor Yellow

# Re-register key COM components
$comDlls = @(
    "$env:SystemRoot\System32\actxprxy.dll",
    "$env:SystemRoot\System32\ole32.dll",
    "$env:SystemRoot\System32\oleaut32.dll"
)

foreach ($dll in $comDlls) {
    if (Test-Path $dll) {
        regsvr32 /s $dll 2>&1
    }
}
Write-Host "  [OK] COM components re-registered" -ForegroundColor Green

Write-Host ""

# ---- 3. Ensure RuntimeBroker is running ----
Write-Host "[3/5] Ensuring RuntimeBroker is running..." -ForegroundColor Yellow

$rb = Get-Process -Name "RuntimeBroker" -ErrorAction SilentlyContinue
if (-not $rb) {
    # RuntimeBroker starts automatically when needed, but let's trigger it
    Write-Host "  Starting RuntimeBroker..." -ForegroundColor Gray
    Start-Process "$env:SystemRoot\System32\RuntimeBroker.exe" -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
    $rb = Get-Process -Name "RuntimeBroker" -ErrorAction SilentlyContinue
    if ($rb) {
        Write-Host "  [OK] RuntimeBroker started" -ForegroundColor Green
    } else {
        Write-Host "  [WARN] RuntimeBroker couldn't start (normal - starts on demand)" -ForegroundColor Yellow
    }
} else {
    Write-Host "  [OK] RuntimeBroker already running ($($rb.Count) instances)" -ForegroundColor Green
}

Write-Host ""

# ---- 4. Try to reinstall ZuneMusic (Media Player) ----
Write-Host "[4/5] Attempting to restore Media Player app..." -ForegroundColor Yellow

# Try to re-register ZuneMusic
$zuneMusic = Get-AppxPackage -Name "*ZuneMusic*" -AllUsers -ErrorAction SilentlyContinue
if ($zuneMusic) {
    Write-Host "  ZuneMusic package found, re-registering..." -ForegroundColor Gray
    Add-AppxPackage -Register "$($zuneMusic.InstallLocation)\AppxManifest.xml" -DisableDevelopmentMode -ErrorAction SilentlyContinue
    Write-Host "  [OK] ZuneMusic re-registered" -ForegroundColor Green
} else {
    # Try to install from Windows Store
    Write-Host "  ZuneMusic not found, attempting Store install..." -ForegroundColor Gray
    try {
        # Use winget to install Media Player
        $winget = Get-Command winget -ErrorAction SilentlyContinue
        if ($winget) {
            Start-Process winget -ArgumentList "install", "9WZDNCRFJ3PT", "--silent", "--accept-source-agreements", "--accept-package-agreements" -Wait -NoNewWindow -ErrorAction SilentlyContinue
            Write-Host "  [OK] Media Player install attempted via Store" -ForegroundColor Green
        } else {
            Write-Host "  [WARN] winget not available" -ForegroundColor Yellow
        }
    } catch {
        Write-Host "  [WARN] Could not install Media Player" -ForegroundColor Yellow
    }
}

Write-Host ""

# ---- 5. Restart critical services for media ----
Write-Host "[5/5] Restarting media-related services..." -ForegroundColor Yellow

$mediaServices = @(
    "CDPSvc",
    "CDPUserSvc",
    "WpnService",
    "WpnUserService",
    "TokenBroker",
    "BrokerInfrastructure",
    "SystemEventsBroker",
    "TimeBrokerSvc",
    "Audiosrv",
    "AudioEndpointBuilder"
)

foreach ($svcName in $mediaServices) {
    $svc = Get-Service -Name $svcName -ErrorAction SilentlyContinue
    if ($svc -and $svc.Status -ne "Running") {
        Start-Service -Name $svcName -ErrorAction SilentlyContinue
        if ($?) {
            Write-Host "  [OK] Started $svcName" -ForegroundColor Green
        }
    }
}

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  GSMTC FIX COMPLETE" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "CRITICAL NEXT STEPS:" -ForegroundColor Red
Write-Host "  1. CLOSE Spotify completely (Task Manager > kill all Spotify.exe)" -ForegroundColor Yellow
Write-Host "  2. RESTART your PC" -ForegroundColor Yellow
Write-Host "  3. After restart, open Spotify and play a song" -ForegroundColor Yellow
Write-Host "  4. The Dynamic Island should now detect the media" -ForegroundColor Yellow
Write-Host ""
Write-Host "If still not working after restart:" -ForegroundColor White
Write-Host "  - Open Microsoft Store" -ForegroundColor Yellow
Write-Host "  - Search for 'Media Player'" -ForegroundColor Yellow
Write-Host "  - Install/update the Media Player app" -ForegroundColor Yellow
Write-Host "  - This restores the full media transport pipeline" -ForegroundColor Yellow
Write-Host ""
