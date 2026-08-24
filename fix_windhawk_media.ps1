# FIX: Restore services needed for Windhawk Media Lounge + GSMTC
# Run as Administrator, then restart

$ErrorActionPreference = "SilentlyContinue"

Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  Fixing Windhawk Media Lounge Dependencies" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# ---- 1. Re-enable background apps (CRITICAL for GSMTC) ----
Write-Host "[1/4] Re-enabling background apps..." -ForegroundColor Yellow
Remove-ItemProperty "HKCU\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications" -Name "GlobalUserDisabled" -ErrorAction SilentlyContinue
Write-Host "  [OK] Background apps re-enabled" -ForegroundColor Green

# ---- 2. Re-enable WinRT/COM services ----
Write-Host ""
Write-Host "[2/4] Re-enabling WinRT/COM services..." -ForegroundColor Yellow

$winrtServices = @(
    @{Name="cbdhsvc";     Start="demand";  Desc="Clipboard User Service"},
    @{Name="CDPUserSvc";  Start="auto";    Desc="Connected Devices Platform User"},
    @{Name="CDPSvc";      Start="auto";    Desc="Connected Devices Platform"},
    @{Name="TokenBroker"; Start="demand";  Desc="Web Account Manager"},
    @{Name="ConsentUxUserSvc"; Start="demand"; Desc="Consent UX"},
    @{Name="WpnService";  Start="auto";    Desc="Windows Push Notifications"},
    @{Name="WpnUserService"; Start="demand"; Desc="Push Notifications User"},
    @{Name="Themes";      Start="auto";    Desc="Themes"},
    @{Name="FontCache";   Start="auto";    Desc="Windows Font Cache"},
    @{Name="DPS";         Start="auto";    Desc="Diagnostic Policy Service"},
    @{Name="EventSystem"; Start="auto";    Desc="COM+ Event System"},
    @{Name="SENS";        Start="auto";    Desc="System Event Notification"},
    @{Name="AppReadiness"; Start="demand"; Desc="App Readiness"},
    @{Name="AppXSvc";     Start="demand";  Desc="AppX Deployment Service"},
    @{Name="ClipSVC";     Start="demand";  Desc="Client License Service"},
    @{Name="InstallService"; Start="demand"; Desc="MS Store Install Service"},
    @{Name="BFE";         Start="auto";    Desc="Base Filtering Engine"},
    @{Name="EventLog";    Start="auto";    Desc="Windows Event Log"},
    @{Name="Schedule";    Start="auto";    Desc="Task Scheduler"},
    @{Name="CryptSvc";    Start="auto";    Desc="Cryptographic Services"},
    @{Name="RpcSs";       Start="auto";    Desc="RPC"},
    @{Name="DcomLaunch";  Start="auto";    Desc="DCOM Server Process Launcher"},
    @{Name="PlugPlay";    Start="auto";    Desc="Plug and Play"},
    @{Name="BrokerInfrastructure"; Start="auto"; Desc="Background Tasks Infrastructure"},
    @{Name="Power";       Start="auto";    Desc="Power"},
    @{Name="SamSs";       Start="auto";    Desc="Security Accounts Manager"},
    @{Name="SystemEventsBroker"; Start="auto"; Desc="System Events Broker"},
    @{Name="TimeBrokerSvc"; Start="auto";  Desc="Time Broker"}
)

foreach ($svc in $winrtServices) {
    $result = sc.exe config $svc.Name start=$svc.Start 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  [OK] $($svc.Name) ($($svc.Desc)) -> $($svc.Start)" -ForegroundColor Green
    } else {
        # Try registry fallback
        $regPath = "HKLM:\SYSTEM\CurrentControlSet\Services\$($svc.Name)"
        if (Test-Path $regPath) {
            $startVal = if ($svc.Start -eq "auto") { 2 } else { 3 }
            Set-ItemProperty $regPath -Name "Start" -Value $startVal -Type DWord
            Write-Host "  [OK] $($svc.Name) -> registry fix" -ForegroundColor Green
        } else {
            Write-Host "  [!!] $($svc.Name) - NOT FOUND (deleted by Process Destroyer)" -ForegroundColor Red
        }
    }
}

# ---- 3. Start critical services ----
Write-Host ""
Write-Host "[3/4] Starting critical services..." -ForegroundColor Yellow

$toStart = @(
    "BFE","EventLog","EventSystem","SENS","CryptSvc","RpcSs","DcomLaunch",
    "PlugPlay","BrokerInfrastructure","Power","SamSs","SystemEventsBroker",
    "TimeBrokerSvc","CDPUserSvc","CDPSvc","WpnService","WpnUserService",
    "TokenBroker","DPS","Themes","FontCache","Schedule"
)

foreach ($svc in $toStart) {
    $svcObj = Get-Service -Name $svc -ErrorAction SilentlyContinue
    if ($svcObj -and $svcObj.Status -ne "Running") {
        Start-Service -Name $svc -ErrorAction SilentlyContinue
        if ($?) {
            Write-Host "  [OK] Started $svc" -ForegroundColor Green
        } else {
            Write-Host "  [--] $svc - could not start (restart may fix)" -ForegroundColor Yellow
        }
    } elseif ($svcObj -and $svcObj.Status -eq "Running") {
        Write-Host "  [OK] $svc already running" -ForegroundColor Green
    }
}

# ---- 4. Verify GSMTC is available ----
Write-Host ""
Write-Host "[4/4] Verifying GSMTC availability..." -ForegroundColor Yellow

$testResult = powershell -NoProfile -Command "try { Add-Type -AssemblyName System.Runtime.WindowsRuntime; [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager,Windows.Media.Control,ContentType=WindowsRuntime] | Out-Null; Write-Host '  [OK] GSMTC WinRT type accessible' -ForegroundColor Green } catch { Write-Host '  [!!] GSMTC not available - restart required' -ForegroundColor Red }"

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  DONE - RESTART YOUR PC NOW" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "After restart:" -ForegroundColor White
Write-Host "  1. Start Windhawk from system tray" -ForegroundColor Yellow
Write-Host "  2. Enable 'Taskbar Music Lounge' mod" -ForegroundColor Yellow
Write-Host "  3. Play music in Spotify/Chrome/etc" -ForegroundColor Yellow
Write-Host "  4. Media info should appear on taskbar" -ForegroundColor Yellow
Write-Host ""
Write-Host "If it still doesn't work, check Windhawk logs:" -ForegroundColor White
Write-Host "  Windhawk > Taskbar Music Lounge > Logs" -ForegroundColor Yellow
Write-Host ""
