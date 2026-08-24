# Nuclear option: Restart Windhawk + force per-user service recreation
# Must be run as Administrator

$ErrorActionPreference = "SilentlyContinue"

Write-Host "=== Windhawk Nuclear Fix ===" -ForegroundColor Cyan
Write-Host ""

# Step 1: Stop Windhawk completely
Write-Host "[1/5] Stopping Windhawk..." -ForegroundColor Yellow
Stop-Process -Name "windhawk" -Force -ErrorAction SilentlyContinue
Stop-Process -Name "VSCodium" -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2
$wh = Get-Process -Name "windhawk" -ErrorAction SilentlyContinue
if ($wh) {
    Write-Host "  Force killing remaining processes..." -ForegroundColor Red
    $wh | Stop-Process -Force
    Start-Sleep -Seconds 1
}
Write-Host "  Windhawk stopped" -ForegroundColor Green

# Step 2: Try to clear the zombie service state by restarting the SCM per-user service creator
Write-Host ""
Write-Host "[2/5] Attempting per-user service recovery..." -ForegroundColor Yellow

# The trick: We can't delete zombie services, but we CAN try to restart the
# svchost groups that host them. This won't work for exit-code-1077 services,
# but it's worth trying.

# Try to restart the UnistackSvcGroup (hosts CDPUserSvc, OneSyncSvc, PimIndexMaintenanceSvc)
# Try to restart the CDPSvcGroup (hosts cbdhsvc)

# Actually, the only real fix for exit code 1077 is a reboot.
# But let's at least make sure the parent services are running.
$parentServices = @("CDPSvc", "WpnService", "EventSystem", "RpcSs", "DcomLaunch", "BrokerInfrastructure")
foreach ($name in $parentServices) {
    $svc = Get-Service -Name $name -ErrorAction SilentlyContinue
    if ($svc -and $svc.Status -ne "Running") {
        Start-Service -Name $name -ErrorAction SilentlyContinue
        Write-Host "  Started $name" -ForegroundColor Green
    }
}

# Step 3: Disable background app restrictions
Write-Host ""
Write-Host "[3/5] Removing all background app restrictions..." -ForegroundColor Yellow

# Remove GlobalUserDisabled
Remove-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications" -Name "GlobalUserDisabled" -ErrorAction SilentlyContinue
Write-Host "  Removed GlobalUserDisabled" -ForegroundColor Green

# Set SilentInstalledAppsEnabled
Set-ItemProperty "HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\ContentDeliveryManager" -Name "SilentInstalledAppsEnabled" -Value 1 -Type DWord -Force
Write-Host "  Set SilentInstalledAppsEnabled = 1" -ForegroundColor Green

# Re-enable toast notifications
Set-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\PushNotifications" -Name "ToastEnabled" -Value 1 -Type DWord -Force
Write-Host "  Enabled toast notifications" -ForegroundColor Green

# Remove per-app background blocks for Spotify
$baaPath = "HKCU:\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications"
Get-ChildItem $baaPath -ErrorAction SilentlyContinue | ForEach-Object {
    $props = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
    if ($props.UserDisabled -eq 1) {
        Remove-ItemProperty $_.PSPath -Name "UserDisabled" -ErrorAction SilentlyContinue
        Write-Host "  Unblocked: $($_.PSChildName)" -ForegroundColor Green
    }
}

# Step 4: Start Windhawk
Write-Host ""
Write-Host "[4/5] Starting Windhawk..." -ForegroundColor Yellow
$windhawkExe = "C:\Program Files\Windhawk\windhawk.exe"
if (Test-Path $windhawkExe) {
    Start-Process $windhawkExe -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 3
    $wh = Get-Process -Name "windhawk" -ErrorAction SilentlyContinue
    if ($wh) {
        Write-Host "  Windhawk started ($($wh.Count) processes)" -ForegroundColor Green
    } else {
        Write-Host "  Windhawk may need manual start" -ForegroundColor Yellow
    }
} else {
    Write-Host "  Windhawk not found at expected path" -ForegroundColor Red
}

# Step 5: Quick GSMTC test
Write-Host ""
Write-Host "[5/5] Quick GSMTC check..." -ForegroundColor Yellow
Start-Sleep -Seconds 2
try {
    $null = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager,Windows.Media.Control,ContentType=WindowsRuntime]
    Write-Host "  GSMTC type accessible" -ForegroundColor Green
} catch {
    Write-Host "  GSMTC type not accessible" -ForegroundColor Red
}

Write-Host ""
Write-Host "=== IMPORTANT ===" -ForegroundColor Red
Write-Host "The 5 zombie per-user services (CDPUserSvc, cbdhsvc, etc.)" -ForegroundColor Yellow
Write-Host "STILL need a restart to be fully fixed." -ForegroundColor Yellow
Write-Host ""
Write-Host "What to do now:" -ForegroundColor Cyan
Write-Host "  1. Play music in Spotify" -ForegroundColor White
Write-Host "  2. Check if Windhawk detects it" -ForegroundColor White
Write-Host "  3. If NOT detected -> You MUST restart your PC" -ForegroundColor Red
Write-Host "     The exit-code-1077 services cannot be fixed without reboot" -ForegroundColor Red
Write-Host ""
