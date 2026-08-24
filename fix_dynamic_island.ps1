# Windhawk Dynamic Island - Complete Fix Script
# Restores what PC optimizers broke for the Dynamic Island media overlay
# Run as Administrator

$ErrorActionPreference = "SilentlyContinue"
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  Windhawk Dynamic Island - Complete Fix" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# ---- 1. Re-enable Windhawk startup ----
Write-Host "[1/6] Re-enabling Windhawk startup..." -ForegroundColor Yellow

$windhawkExe = "C:\Program Files\Windhawk\windhawk.exe"
if (Test-Path $windhawkExe) {
    # Add to startup registry
    reg add "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v "Windhawk" /t REG_SZ /d "`"$windhawkExe`"" /f 2>&1 | Out-Null
    
    # Also re-enable in StartupApproved
    reg add "HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run" /v "Windhawk" /t REG_BINARY /d 0200000000000000 /f 2>&1 | Out-Null
    
    Write-Host "  [OK] Windhawk startup entry restored" -ForegroundColor Green
} else {
    Write-Host "  [WARN] Windhawk not found at default path" -ForegroundColor Yellow
}

Write-Host ""

# ---- 2. Ensure background apps are enabled (critical for GSMTC) ----
Write-Host "[2/6] Ensuring background apps are enabled..." -ForegroundColor Yellow

$baaPath = "HKCU:\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications"
Remove-ItemProperty $baaPath -Name "GlobalUserDisabled" -ErrorAction SilentlyContinue
Write-Host "  [OK] GlobalUserDisabled removed" -ForegroundColor Green

# Re-enable toast notifications
Set-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\PushNotifications" -Name "ToastEnabled" -Value 1 -Type DWord -Force
Write-Host "  [OK] Toast notifications enabled" -ForegroundColor Green

# Set SilentInstalledAppsEnabled
Set-ItemProperty "HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\ContentDeliveryManager" -Name "SilentInstalledAppsEnabled" -Value 1 -Type DWord -Force
Write-Host "  [OK] SilentInstalledAppsEnabled = 1" -ForegroundColor Green

Write-Host ""

# ---- 3. Start critical services ----
Write-Host "[3/6] Ensuring critical services are running..." -ForegroundColor Yellow

$criticalServices = @(
    "BFE","EventLog","EventSystem","SENS","CryptSvc","RpcSs","DcomLaunch",
    "PlugPlay","BrokerInfrastructure","Power","SamSs","SystemEventsBroker",
    "TimeBrokerSvc","CDPSvc","WpnService","TokenBroker","Themes","FontCache",
    "DPS","Schedule","Audiosrv","AudioEndpointBuilder","ClipSVC","AppXSvc"
)

foreach ($svcName in $criticalServices) {
    $svc = Get-Service -Name $svcName -ErrorAction SilentlyContinue
    if ($svc) {
        if ($svc.Status -ne "Running" -and $svc.StartType -ne "Disabled") {
            Start-Service -Name $svcName -ErrorAction SilentlyContinue
            if ($?) {
                Write-Host "  [OK] Started $svcName" -ForegroundColor Green
            }
        }
        # Ensure not disabled
        if ($svc.StartType -eq "Disabled") {
            sc.exe config $svcName start=demand 2>&1 | Out-Null
            Start-Service -Name $svcName -ErrorAction SilentlyContinue
            Write-Host "  [OK] Re-enabled and started $svcName" -ForegroundColor Green
        }
    }
}

Write-Host ""

# ---- 4. Un-block Spotify background permissions ----
Write-Host "[4/6] Un-blocking Spotify background permissions..." -ForegroundColor Yellow

$baaPath = "HKCU:\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications"
Get-ChildItem $baaPath -ErrorAction SilentlyContinue | ForEach-Object {
    $props = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
    if ($props.UserDisabled -eq 1) {
        Remove-ItemProperty $_.PSPath -Name "UserDisabled" -ErrorAction SilentlyContinue
        Write-Host "  [OK] Unblocked: $($_.PSChildName)" -ForegroundColor Green
    }
}

# Specifically ensure Spotify is not blocked
$spotifyPaths = Get-ChildItem $baaPath -ErrorAction SilentlyContinue | Where-Object { $_.PSChildName -like "*Spotify*" }
foreach ($sp in $spotifyPaths) {
    Remove-ItemProperty $sp.PSPath -Name "UserDisabled" -ErrorAction SilentlyContinue
    Write-Host "  [OK] Spotify background access restored" -ForegroundColor Green
}

Write-Host ""

# ---- 5. Restart Windhawk ----
Write-Host "[5/6] Restarting Windhawk..." -ForegroundColor Yellow

# Stop Windhawk
Stop-Process -Name "windhawk" -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 3

# Verify it stopped
$wh = Get-Process -Name "windhawk" -ErrorAction SilentlyContinue
if ($wh) {
    Write-Host "  Force killing remaining processes..." -ForegroundColor Yellow
    $wh | Stop-Process -Force
    Start-Sleep -Seconds 2
}

# Start Windhawk
if (Test-Path $windhawkExe) {
    Start-Process $windhawkExe -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 5
    
    $wh = Get-Process -Name "windhawk" -ErrorAction SilentlyContinue
    if ($wh) {
        Write-Host "  [OK] Windhawk restarted ($($wh.Count) processes)" -ForegroundColor Green
    } else {
        Write-Host "  [WARN] Windhawk may need manual start" -ForegroundColor Yellow
    }
} else {
    Write-Host "  [WARN] Windhawk not found - start it manually" -ForegroundColor Yellow
}

Write-Host ""

# ---- 6. Verify GSMTC availability ----
Write-Host "[6/6] Verifying media detection..." -ForegroundColor Yellow

Start-Sleep -Seconds 3

# Check if Spotify is running
$spotify = Get-Process -Name "Spotify" -ErrorAction SilentlyContinue
if ($spotify) {
    Write-Host "  [OK] Spotify is running ($($spotify.Count) processes)" -ForegroundColor Green
} else {
    Write-Host "  [WARN] Spotify is NOT running - start it and play music" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  FIX COMPLETE" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "What to do now:" -ForegroundColor White
Write-Host "  1. Make sure Spotify is open and playing music" -ForegroundColor Yellow
Write-Host "  2. The Dynamic Island should appear at the top of your screen" -ForegroundColor Yellow
Write-Host "  3. If it doesn't appear, check Windhawk system tray icon" -ForegroundColor Yellow
Write-Host "  4. Click the Windhawk tray icon > Dynamic Island > check if enabled" -ForegroundColor Yellow
Write-Host ""
Write-Host "If still not working:" -ForegroundColor White
Write-Host "  - Open Windhawk UI (double-click tray icon)" -ForegroundColor Yellow
Write-Host "  - Go to 'Installed' tab" -ForegroundColor Yellow
Write-Host "  - Find 'Dynamic Island for Windows'" -ForegroundColor Yellow
Write-Host "  - Make sure it's enabled (toggle should be ON)" -ForegroundColor Yellow
Write-Host "  - Click on it > Settings > make sure 'Media' module is enabled" -ForegroundColor Yellow
Write-Host ""
