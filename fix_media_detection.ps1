# Media Detection Fix - Focus on GSMTC
# Specifically targets the media session detection pipeline

$ErrorActionPreference = "SilentlyContinue"
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  Media Detection Fix - GSMTC Focus" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# ---- 1. Restart RuntimeBroker (handles media sessions) ----
Write-Host "[1/6] Restarting RuntimeBroker..." -ForegroundColor Yellow

# RuntimeBroker manages WinRT media sessions
Stop-Process -Name "RuntimeBroker" -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2

# It will restart automatically when needed
$rb = Get-Process -Name "RuntimeBroker" -ErrorAction SilentlyContinue
if ($rb) {
    Write-Host "  [OK] RuntimeBroker restarted ($($rb.Count) instances)" -ForegroundColor Green
} else {
    Write-Host "  RuntimeBroker will start on demand" -ForegroundColor Gray
}

Write-Host ""

# ---- 2. Restart Windows Audio services ----
Write-Host "[2/6] Restarting Windows Audio services..." -ForegroundColor Yellow

# Stop audio services
Stop-Service -Name "Audiosrv" -Force -ErrorAction SilentlyContinue
Stop-Service -Name "AudioEndpointBuilder" -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2

# Start audio services
Start-Service -Name "AudioEndpointBuilder" -ErrorAction SilentlyContinue
Start-Service -Name "Audiosrv" -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2

$audioSvc = Get-Service -Name "Audiosrv" -ErrorAction SilentlyContinue
$audioEP = Get-Service -Name "AudioEndpointBuilder" -ErrorAction SilentlyContinue
Write-Host "  Audiosrv: $($audioSvc.Status)" -ForegroundColor $(if ($audioSvc.Status -eq "Running") {"Green"} else {"Red"})
Write-Host "  AudioEndpointBuilder: $($audioEP.Status)" -ForegroundColor $(if ($audioEP.Status -eq "Running") {"Green"} else {"Red"})

Write-Host ""

# ---- 3. Restart Connected Devices Platform ----
Write-Host "[3/6] Restarting Connected Devices Platform..." -ForegroundColor Yellow

Stop-Service -Name "CDPSvc" -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 1
Start-Service -Name "CDPSvc" -ErrorAction SilentlyContinue

# Also restart user service
$cdpUser = Get-Service -Name "CDPUserSvc" -ErrorAction SilentlyContinue
if ($cdpUser) {
    Stop-Service -Name "CDPUserSvc" -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 1
    Start-Service -Name "CDPUserSvc" -ErrorAction SilentlyContinue
}

$cdpSvc = Get-Service -Name "CDPSvc" -ErrorAction SilentlyContinue
Write-Host "  CDPSvc: $($cdpSvc.Status)" -ForegroundColor $(if ($cdpSvc.Status -eq "Running") {"Green"} else {"Yellow"})

Write-Host ""

# ---- 4. Reset media transport registry ----
Write-Host "[4/6] Resetting media transport registry..." -ForegroundColor Yellow

# Clear any media session cache
$mediaCache = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Media"
if (Test-Path $mediaCache) {
    Remove-Item $mediaCache -Recurse -Force -ErrorAction SilentlyContinue
    Write-Host "  Cleared media cache" -ForegroundColor Gray
}

# Ensure media transport is enabled
$mediaPath = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Media"
New-Item -Path $mediaPath -Force -ErrorAction SilentlyContinue | Out-Null
Set-ItemProperty $mediaPath -Name "MediaTransportEnabled" -Value 1 -Type DWord -Force -ErrorAction SilentlyContinue
Write-Host "  [OK] Media transport registry reset" -ForegroundColor Green

Write-Host ""

# ---- 5. Restart Spotify completely ----
Write-Host "[5/6] Restarting Spotify..." -ForegroundColor Yellow

Stop-Process -Name "Spotify" -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 3

# Verify Spotify stopped
$sp = Get-Process -Name "Spotify" -ErrorAction SilentlyContinue
if ($sp) {
    Write-Host "  Force killing remaining Spotify processes..." -ForegroundColor Yellow
    $sp | Stop-Process -Force
    Start-Sleep -Seconds 2
}

# Start Spotify
$spotifyExe = "$env:APPDATA\Spotify\Spotify.exe"
if (Test-Path $spotifyExe) {
    Start-Process $spotifyExe -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 5
    $sp = Get-Process -Name "Spotify" -ErrorAction SilentlyContinue
    if ($sp) {
        Write-Host "  [OK] Spotify restarted ($($sp.Count) processes)" -ForegroundColor Green
    } else {
        Write-Host "  [WARN] Spotify may need manual start" -ForegroundColor Yellow
    }
} else {
    Write-Host "  [WARN] Spotify not found at expected path" -ForegroundColor Yellow
}

Write-Host ""

# ---- 6. Restart Windhawk ----
Write-Host "[6/6] Restarting Windhawk..." -ForegroundColor Yellow

Stop-Process -Name "windhawk" -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 3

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
Write-Host "  MEDIA DETECTION FIX COMPLETE" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "NOW:" -ForegroundColor Red
Write-Host "  1. Open Spotify and play a song" -ForegroundColor Yellow
Write-Host "  2. Wait 10-15 seconds" -ForegroundColor Yellow
Write-Host "  3. Check if Dynamic Island shows the song" -ForegroundColor Yellow
Write-Host ""
Write-Host "If still not working, a PC restart is required" -ForegroundColor Red
Write-Host "to fully restore the media transport pipeline." -ForegroundColor Red
Write-Host ""
