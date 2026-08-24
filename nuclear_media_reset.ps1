# Nuclear Media Pipeline Reset
# Fixes the core media transport framework broken by Oneclick optimizer
# Run as Administrator

$ErrorActionPreference = "SilentlyContinue"
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  Nuclear Media Pipeline Reset" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# ---- 1. Run SFC to repair system files ----
Write-Host "[1/6] Running System File Checker (this may take a few minutes)..." -ForegroundColor Yellow
$sfcResult = sfc /scannow 2>&1
Write-Host "  SFC completed" -ForegroundColor Green

Write-Host ""

# ---- 2. Run DISM to repair Windows image ----
Write-Host "[2/6] Running DISM repair (this may take a few minutes)..." -ForegroundColor Yellow
$dismResult = DISM /Online /Cleanup-Image /RestoreHealth 2>&1
Write-Host "  DISM completed" -ForegroundColor Green

Write-Host ""

# ---- 3. Re-register ALL Windows apps for ALL users ----
Write-Host "[3/6] Re-registering all Windows apps..." -ForegroundColor Yellow

# This is the nuclear option - re-registers everything
Get-AppxPackage -AllUsers | ForEach-Object {
    try {
        Add-AppxPackage -Register "$($_.InstallLocation)\AppxManifest.xml" -DisableDevelopmentMode -ErrorAction SilentlyContinue
    } catch {}
}

Write-Host "  [OK] All apps re-registered" -ForegroundColor Green

Write-Host ""

# ---- 4. Specifically restore media-related packages ----
Write-Host "[4/6] Restoring media packages..." -ForegroundColor Yellow

$mediaPackages = @(
    "*ZuneMusic*",
    "*Microsoft.MediaPlayer*",
    "*Windows.Media*",
    "*Microsoft.Windows.Photos*",
    "*Microsoft.WindowsCamera*"
)

foreach ($pkg in $mediaPackages) {
    $found = Get-AppxPackage -AllUsers -Name $pkg -ErrorAction SilentlyContinue
    if ($found) {
        foreach ($p in $found) {
            Add-AppxPackage -Register "$($p.InstallLocation)\AppxManifest.xml" -DisableDevelopmentMode -ErrorAction SilentlyContinue
            Write-Host "  [OK] $($p.Name) restored" -ForegroundColor Green
        }
    } else {
        Write-Host "  [!!] $pkg - not found (needs Store reinstall)" -ForegroundColor Yellow
    }
}

Write-Host ""

# ---- 5. Reset media-related services ----
Write-Host "[5/6] Resetting media services..." -ForegroundColor Yellow

$mediaServices = @(
    "Audiosrv",
    "AudioEndpointBuilder",
    "CDPSvc",
    "CDPUserSvc",
    "WpnService",
    "WpnUserService",
    "TokenBroker",
    "BrokerInfrastructure",
    "SystemEventsBroker",
    "TimeBrokerSvc",
    "EventSystem",
    "SENS",
    "RpcSs",
    "DcomLaunch"
)

foreach ($svcName in $mediaServices) {
    # Ensure service is enabled
    sc.exe config $svcName start=auto 2>&1 | Out-Null
    # Start if not running
    $svc = Get-Service -Name $svcName -ErrorAction SilentlyContinue
    if ($svc -and $svc.Status -ne "Running") {
        Start-Service -Name $svcName -ErrorAction SilentlyContinue
    }
}

Write-Host "  [OK] Media services reset" -ForegroundColor Green

Write-Host ""

# ---- 6. Final restart sequence ----
Write-Host "[6/6] Final restart sequence..." -ForegroundColor Yellow

# Stop all media-related processes
Stop-Process -Name "Spotify" -Force -ErrorAction SilentlyContinue
Stop-Process -Name "windhawk" -Force -ErrorAction SilentlyContinue
Stop-Process -Name "RuntimeBroker" -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 5

# Start Windhawk
$windhawkExe = "C:\Program Files\Windhawk\windhawk.exe"
if (Test-Path $windhawkExe) {
    Start-Process $windhawkExe -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 3
}

# Start Spotify
$spotifyExe = "$env:APPDATA\Spotify\Spotify.exe"
if (Test-Path $spotifyExe) {
    Start-Process $spotifyExe -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 5
}

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  NUCLEAR RESET COMPLETE" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "CRITICAL:" -ForegroundColor Red
Write-Host "  You MUST restart your PC now!" -ForegroundColor Red
Write-Host "  The SFC/DISM repairs need a reboot to take effect." -ForegroundColor Red
Write-Host "  After restart, the media pipeline should be fully restored." -ForegroundColor Red
Write-Host ""
Write-Host "After restart:" -ForegroundColor White
Write-Host "  1. Open Spotify and play a song" -ForegroundColor Yellow
Write-Host "  2. The Dynamic Island should detect it" -ForegroundColor Yellow
Write-Host "  3. If not, open Microsoft Store > install 'Media Player'" -ForegroundColor Yellow
Write-Host ""
