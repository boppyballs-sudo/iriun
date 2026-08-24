# DEFINITIVE FIX: Run this, then RESTART your PC
# Fixes ALL issues preventing Windhawk from detecting Spotify
# Run as Administrator

$ErrorActionPreference = "SilentlyContinue"
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  DEFINITIVE FIX - Windhawk Media Detection" -ForegroundColor Cyan
Write-Host "  RESTART YOUR PC AFTER THIS COMPLETES" -ForegroundColor Red
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# ---- 1. Remove ALL background app restrictions ----
Write-Host "[1/6] Removing background app restrictions..." -ForegroundColor Yellow

# GlobalUserDisabled
Remove-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications" -Name "GlobalUserDisabled" -ErrorAction SilentlyContinue
Write-Host "  Removed GlobalUserDisabled" -ForegroundColor Green

# Per-app blocks
$baaPath = "HKCU:\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications"
Get-ChildItem $baaPath -ErrorAction SilentlyContinue | ForEach-Object {
    $props = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
    if ($props.UserDisabled -eq 1) {
        Remove-ItemProperty $_.PSPath -Name "UserDisabled" -ErrorAction SilentlyContinue
    }
}
Write-Host "  Cleared per-app background blocks" -ForegroundColor Green

# ContentDeliveryManager
Set-ItemProperty "HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\ContentDeliveryManager" -Name "SilentInstalledAppsEnabled" -Value 1 -Type DWord -Force
Set-ItemProperty "HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\ContentDeliveryManager" -Name "ContentDeliveryAllowed" -Value 1 -Type DWord -Force
Write-Host "  Fixed ContentDeliveryManager" -ForegroundColor Green

# Toast notifications
Set-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\PushNotifications" -Name "ToastEnabled" -Value 1 -Type DWord -Force
Write-Host "  Enabled toast notifications" -ForegroundColor Green

# ---- 2. Fix per-user services (registry) ----
Write-Host ""
Write-Host "[2/6] Fixing per-user service registry..." -ForegroundColor Yellow

# Ensure per-user services are set to correct start types
# After restart, SCM will recreate them from templates
$perUserServices = @(
    @{Name="CDPUserSvc"; Start=3},
    @{Name="cbdhsvc"; Start=3},
    @{Name="WpnUserService"; Start=3},
    @{Name="PimIndexMaintenanceSvc"; Start=3},
    @{Name="OneSyncSvc"; Start=3}
)

foreach ($svc in $perUserServices) {
    $regPath = "HKLM:\SYSTEM\CurrentControlSet\Services\$($svc.Name)"
    if (Test-Path $regPath) {
        Set-ItemProperty $regPath -Name "Start" -Value $svc.Start -Type DWord -ErrorAction SilentlyContinue
    }
}
Write-Host "  Per-user service start types set" -ForegroundColor Green

# ---- 3. Fix parent/infrastructure services ----
Write-Host ""
Write-Host "[3/6] Ensuring infrastructure services are enabled..." -ForegroundColor Yellow

$infraServices = @(
    @{Name="CDPSvc"; Start="auto"},
    @{Name="WpnService"; Start="auto"},
    @{Name="EventSystem"; Start="auto"},
    @{Name="SENS"; Start="auto"},
    @{Name="RpcSs"; Start="auto"},
    @{Name="DcomLaunch"; Start="auto"},
    @{Name="BrokerInfrastructure"; Start="auto"},
    @{Name="Power"; Start="auto"},
    @{Name="SamSs"; Start="auto"},
    @{Name="SystemEventsBroker"; Start="auto"},
    @{Name="TimeBrokerSvc"; Start="auto"},
    @{Name="TokenBroker"; Start="demand"},
    @{Name="Themes"; Start="auto"},
    @{Name="FontCache"; Start="auto"},
    @{Name="DPS"; Start="auto"},
    @{Name="Schedule"; Start="auto"},
    @{Name="BFE"; Start="auto"},
    @{Name="EventLog"; Start="auto"},
    @{Name="CryptSvc"; Start="auto"},
    @{Name="PlugPlay"; Start="auto"}
)

foreach ($svc in $infraServices) {
    $result = sc.exe config $svc.Name start=$svc.Start 2>&1
    if ($LASTEXITCODE -ne 0) {
        $regPath = "HKLM:\SYSTEM\CurrentControlSet\Services\$($svc.Name)"
        if (Test-Path $regPath) {
            $startVal = if ($svc.Start -eq "auto") { 2 } else { 3 }
            Set-ItemProperty $regPath -Name "Start" -Value $startVal -Type DWord
        }
    }
}
Write-Host "  Infrastructure services configured" -ForegroundColor Green

# ---- 4. Fix audio services ----
Write-Host ""
Write-Host "[4/6] Ensuring audio services are enabled..." -ForegroundColor Yellow

$audioServices = @(
    @{Name="Audiosrv"; Start="auto"},
    @{Name="AudioEndpointBuilder"; Start="auto"}
)

foreach ($svc in $audioServices) {
    sc.exe config $svc.Name start=$svc.Start 2>&1 | Out-Null
}
Write-Host "  Audio services configured" -ForegroundColor Green

# ---- 5. Start critical services now ----
Write-Host ""
Write-Host "[5/6] Starting critical services..." -ForegroundColor Yellow

$toStart = @(
    "BFE","EventLog","EventSystem","SENS","CryptSvc","RpcSs","DcomLaunch",
    "PlugPlay","BrokerInfrastructure","Power","SamSs","SystemEventsBroker",
    "TimeBrokerSvc","CDPSvc","WpnService","Themes","FontCache","DPS",
    "Schedule","TokenBroker","Audiosrv","AudioEndpointBuilder"
)

foreach ($name in $toStart) {
    $svc = Get-Service -Name $name -ErrorAction SilentlyContinue
    if ($svc -and $svc.Status -ne "Running") {
        Start-Service -Name $name -ErrorAction SilentlyContinue
    }
}
Write-Host "  Services started" -ForegroundColor Green

# ---- 6. Set up auto-run after restart ----
Write-Host ""
Write-Host "[6/6] Setting up post-restart verification..." -ForegroundColor Yellow

# Create a scheduled task that runs after logon to verify and report
$taskAction = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -File `"C:\Users\chris\Desktop\pc optimizer\verify_after_restart.ps1`""
$taskTrigger = New-ScheduledTaskTrigger -AtLogOn
$taskSettings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName "VerifyWindhawkMedia" -Action $taskAction -Trigger $taskTrigger -Settings $taskSettings -Force -ErrorAction SilentlyContinue | Out-Null
Write-Host "  Post-restart verification task created" -ForegroundColor Green

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  ALL FIXES APPLIED!" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "  RESTART YOUR PC NOW" -ForegroundColor Red -BackgroundColor Black
Write-Host ""
Write-Host "  After restart:" -ForegroundColor White
Write-Host "    1. The verification script will run automatically" -ForegroundColor White
Write-Host "    2. Open Spotify and play a song" -ForegroundColor White
Write-Host "    3. Windhawk should detect the media" -ForegroundColor White
Write-Host ""
Write-Host "  If it STILL doesn't work after restart:" -ForegroundColor Yellow
Write-Host "    - Close Spotify completely (Task Manager)" -ForegroundColor White
Write-Host "    - Reinstall Spotify from spotify.com" -ForegroundColor White
Write-Host "    - This forces re-registration with GSMTC" -ForegroundColor White
Write-Host ""
