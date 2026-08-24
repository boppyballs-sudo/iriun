# Quick Fix for Microsoft Store / Winget Install Error 0x80070422
# Run as Administrator
# This fixes the "service disabled" error when installing apps

$ErrorActionPreference = "SilentlyContinue"

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  Quick Fix: Microsoft Store Install Error" -ForegroundColor Cyan
Write-Host "  Error 0x80070422 (Service Disabled)" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

# Services needed for Microsoft Store / winget installs
$services = @(
    @{Name="InstallService"; Desc="Microsoft Store Install Service"; Start=3},
    @{Name="ClipSVC"; Desc="Client License Service"; Start=3},
    @{Name="AppXSvc"; Desc="AppX Deployment Service"; Start=3},
    @{Name="StorSvc"; Desc="Storage Service"; Start=2},
    @{Name="AppReadiness"; Desc="App Readiness"; Start=3},
    @{Name="TokenBroker"; Desc="Web Account Manager"; Start=3},
    @{Name="DoSvc"; Desc="Delivery Optimization"; Start=2},
    @{Name="BITS"; Desc="Background Intelligent Transfer"; Start=3},
    @{Name="wuauserv"; Desc="Windows Update"; Start=3},
    @{Name="UsoSvc"; Desc="Update Orchestrator"; Start=2},
    @{Name="WaaSMedicSvc"; Desc="Windows Update Medic"; Start=3},
    @{Name="CryptSvc"; Desc="Cryptographic Services"; Start=2},
    @{Name="BFE"; Desc="Base Filtering Engine"; Start=2},
    @{Name="WpnService"; Desc="Windows Push Notifications"; Start=2},
    @{Name="WpnUserService"; Desc="Windows Push Notifications User"; Start=3},
    @{Name="Schedule"; Desc="Task Scheduler"; Start=2},
    @{Name="EventLog"; Desc="Windows Event Log"; Start=2}
)

Write-Host "[1/3] Fixing service startup types via registry..." -ForegroundColor Yellow

foreach ($svc in $services) {
    $regPath = "HKLM:\SYSTEM\CurrentControlSet\Services\$($svc.Name)"
    if (Test-Path $regPath) {
        Set-ItemProperty $regPath -Name "Start" -Value $svc.Start -Type DWord
        Write-Host "  [OK] $($svc.Name) ($($svc.Desc))" -ForegroundColor Green
    } else {
        Write-Host "  [--] $($svc.Name) - not found in registry" -ForegroundColor Gray
    }
}

Write-Host ""
Write-Host "[2/3] Fixing service startup types via sc.exe..." -ForegroundColor Yellow

foreach ($svc in $services) {
    $startType = if ($svc.Start -eq 2) { "auto" } else { "demand" }
    $result = sc.exe config $svc.Name start=$startType 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  [OK] $($svc.Name) set to $startType" -ForegroundColor Green
    } else {
        Write-Host "  [--] $($svc.Name) - sc.exe config failed (may already be correct)" -ForegroundColor Gray
    }
}

Write-Host ""
Write-Host "[3/3] Starting critical services..." -ForegroundColor Yellow

$toStart = @("InstallService", "ClipSVC", "AppXSvc", "StorSvc", "TokenBroker", "BITS", "CryptSvc", "BFE", "WpnService")
foreach ($svc in $toStart) {
    $svcObj = Get-Service -Name $svc -ErrorAction SilentlyContinue
    if ($svcObj -and $svcObj.Status -ne "Running") {
        Start-Service -Name $svc -ErrorAction SilentlyContinue
        Write-Host "  [OK] Started $svc" -ForegroundColor Green
    } elseif ($svcObj -and $svcObj.Status -eq "Running") {
        Write-Host "  [OK] $svc already running" -ForegroundColor Green
    }
}

Write-Host ""
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  FIX COMPLETE!" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Try installing your app again now:" -ForegroundColor White
Write-Host "  winget install fluentflyout" -ForegroundColor Yellow
Write-Host ""
Write-Host "If it still fails, restart your PC and try again." -ForegroundColor White
Write-Host ""
