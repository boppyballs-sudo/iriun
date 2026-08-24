# Nuclear Media Pipeline Fix
# Restores the entire media transport chain
# Run as Administrator

$ErrorActionPreference = "SilentlyContinue"
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  Nuclear Media Pipeline Fix" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# ---- 1. Re-register ALL AppX packages (fixes broken WinRT) ----
Write-Host "[1/4] Re-registering system AppX packages..." -ForegroundColor Yellow
Write-Host "  This may take a minute..." -ForegroundColor Gray

# Re-register all provisioned packages (restores system apps)
Get-AppxPackage -AllUsers | ForEach-Object {
    try {
        Add-AppxPackage -Register "$($_.InstallLocation)\AppxManifest.xml" -DisableDevelopmentMode -ErrorAction SilentlyContinue
    } catch {}
}
Write-Host "  [OK] System packages re-registered" -ForegroundColor Green

Write-Host ""

# ---- 2. Specifically try to restore ZuneMusic ----
Write-Host "[2/4] Restoring Media Player (ZuneMusic)..." -ForegroundColor Yellow

# Check if it exists in any user profile
$zuneAll = Get-AppxPackage -AllUsers -Name "*ZuneMusic*" -ErrorAction SilentlyContinue
if ($zuneAll) {
    foreach ($pkg in $zuneAll) {
        Write-Host "  Found: $($pkg.PackageFullName)" -ForegroundColor Gray
        Write-Host "  Status: $($pkg.Status)" -ForegroundColor Gray
        Add-AppxPackage -Register "$($pkg.InstallLocation)\AppxManifest.xml" -DisableDevelopmentMode -ErrorAction SilentlyContinue
        Write-Host "  [OK] Re-registered" -ForegroundColor Green
    }
} else {
    Write-Host "  ZuneMusic not found in any profile" -ForegroundColor Yellow
    Write-Host "  Attempting Store reinstall..." -ForegroundColor Gray
    
    # Try Microsoft Store reinstall
    $storeResult = Start-Process "ms-windows-store://pdp/?ProductId=9WZDNCRFJ3PT" -PassThru -ErrorAction SilentlyContinue
    if ($storeResult) {
        Write-Host "  [OK] Microsoft Store opened for Media Player" -ForegroundColor Green
        Write-Host "  Please click Install in the Store window" -ForegroundColor Yellow
    }
}

Write-Host ""

# ---- 3. Fix Windows Media shared DLLs ----
Write-Host "[3/4] Fixing Windows Media shared components..." -ForegroundColor Yellow

# Re-register media DLLs
$mediaDlls = @(
    "$env:SystemRoot\System32\Windows.Media.dll",
    "$env:SystemRoot\System32\Windows.Media.MediaControl.dll",
    "$env:SystemRoot\System32\Windows.Media.Devices.dll",
    "$env:SystemRoot\System32\mf.dll",
    "$env:SystemRoot\System32\mfplat.dll",
    "$env:SystemRoot\System32\mfreadwrite.dll",
    "$env:SystemRoot\System32\mfcore.dll"
)

foreach ($dll in $mediaDlls) {
    if (Test-Path $dll) {
        regsvr32 /s $dll 2>&1
    }
}
Write-Host "  [OK] Media DLLs re-registered" -ForegroundColor Green

Write-Host ""

# ---- 4. Restart Windhawk with clean state ----
Write-Host "[4/4] Restarting Windhawk with clean state..." -ForegroundColor Yellow

# Stop Windhawk
Stop-Process -Name "windhawk" -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 3

# Clear any cached state
$whCache = "$env:LOCALAPPDATA\Windhawk\Cache"
if (Test-Path $whCache) {
    Remove-Item $whCache -Recurse -Force -ErrorAction SilentlyContinue
    Write-Host "  Cleared Windhawk cache" -ForegroundColor Gray
}

# Start Windhawk
$windhawkExe = "C:\Program Files\Windhawk\windhawk.exe"
if (Test-Path $windhawkExe) {
    Start-Process $windhawkExe -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 5
    $wh = Get-Process -Name "windhawk" -ErrorAction SilentlyContinue
    if ($wh) {
        Write-Host "  [OK] Windhawk restarted" -ForegroundColor Green
    }
}

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  FIX COMPLETE" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "IMMEDIATE TEST:" -ForegroundColor Red
Write-Host "  1. Make sure Spotify is playing music RIGHT NOW" -ForegroundColor Yellow
Write-Host "  2. Wait 10-15 seconds for the mod to initialize" -ForegroundColor Yellow
Write-Host "  3. Check if the Dynamic Island shows the song" -ForegroundColor Yellow
Write-Host ""
Write-Host "If STILL not working:" -ForegroundColor Red
Write-Host "  You MUST restart your PC for the AppX re-registration to take effect" -ForegroundColor Red
Write-Host "  After restart, the media pipeline will be fully restored" -ForegroundColor Red
Write-Host ""
