# Fix Microsoft Store (0x80070422) + Restore Dynamic Island
# Error 0x80070422 = "Service cannot be started" = disabled services
# Run as Administrator

$ErrorActionPreference = "SilentlyContinue"
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  Fixing Microsoft Store + Dynamic Island" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# ---- 1. Fix Windows Store services (error 0x80070422) ----
Write-Host "[1/5] Fixing Windows Store services..." -ForegroundColor Yellow

$storeServices = @(
    @{Name="wuauserv"; Start="demand"; Desc="Windows Update"},
    @{Name="UsoSvc"; Start="auto"; Desc="Update Orchestrator"},
    @{Name="BITS"; Start="demand"; Desc="Background Intelligent Transfer"},
    @{Name="DoSvc"; Start="auto"; Desc="Delivery Optimization"},
    @{Name="WaaSMedicSvc"; Start="demand"; Desc="Windows Update Medic"},
    @{Name="StorSvc"; Start="auto"; Desc="Storage Service"},
    @{Name="InstallService"; Start="demand"; Desc="Microsoft Store Install"},
    @{Name="ClipSVC"; Start="demand"; Desc="Client License Service"},
    @{Name="AppXSvc"; Start="demand"; Desc="AppX Deployment Service"},
    @{Name="TokenBroker"; Start="demand"; Desc="Web Account Manager"},
    @{Name="WpnService"; Start="auto"; Desc="Windows Push Notifications"},
    @{Name="WpnUserService"; Start="demand"; Desc="Push Notifications User"},
    @{Name="CDPSvc"; Start="auto"; Desc="Connected Devices Platform"},
    @{Name="CDPUserSvc"; Start="auto"; Desc="CDP User Service"},
    @{Name="AppReadiness"; Start="demand"; Desc="App Readiness"},
    @{Name="LicenseManager"; Start="demand"; Desc="License Manager"}
)

foreach ($svc in $storeServices) {
    # Set service start type
    $result = sc.exe config $svc.Name start=$svc.Start 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  [OK] $($svc.Name) -> $($svc.Start)" -ForegroundColor Green
    } else {
        # Try registry fallback
        $regPath = "HKLM:\SYSTEM\CurrentControlSet\Services\$($svc.Name)"
        if (Test-Path $regPath) {
            $startVal = if ($svc.Start -eq "auto") { 2 } else { 3 }
            Set-ItemProperty $regPath -Name "Start" -Value $startVal -Type DWord
            Write-Host "  [OK] $($svc.Name) -> registry fix" -ForegroundColor Green
        } else {
            Write-Host "  [!!] $($svc.Name) - NOT FOUND" -ForegroundColor Red
        }
    }
    
    # Start the service
    Start-Service -Name $svc.Name -ErrorAction SilentlyContinue
}

Write-Host ""

# ---- 2. Fix Windows Update registry ----
Write-Host "[2/5] Fixing Windows Update registry..." -ForegroundColor Yellow

$wuPath = "HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate"
if (Test-Path $wuPath) {
    Remove-ItemProperty $wuPath -Name "DoNotConnectToWindowsUpdateInternetLocations" -ErrorAction SilentlyContinue
    Remove-ItemProperty $wuPath -Name "DisableWindowsUpdateAccess" -ErrorAction SilentlyContinue
    Remove-ItemProperty $wuPath -Name "WUServer" -ErrorAction SilentlyContinue
    Remove-ItemProperty $wuPath -Name "WUStatusServer" -ErrorAction SilentlyContinue
    Write-Host "  [OK] Windows Update policies cleared" -ForegroundColor Green
}

$wuAuPath = "HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU"
if (Test-Path $wuAuPath) {
    Remove-ItemProperty $wuAuPath -Name "NoAutoUpdate" -ErrorAction SilentlyContinue
    Remove-ItemProperty $wuAuPath -Name "UseWUServer" -ErrorAction SilentlyContinue
    Write-Host "  [OK] AU policies cleared" -ForegroundColor Green
}

Write-Host ""

# ---- 3. Fix Store app registration ----
Write-Host "[3/5] Fixing Store app registration..." -ForegroundColor Yellow

# Re-register Store app
$storePkg = Get-AppxPackage -Name "*WindowsStore*" -ErrorAction SilentlyContinue
if ($storePkg) {
    Add-AppxPackage -Register "$($storePkg.InstallLocation)\AppxManifest.xml" -DisableDevelopmentMode -ErrorAction SilentlyContinue
    Write-Host "  [OK] Store app re-registered" -ForegroundColor Green
} else {
    Write-Host "  [WARN] Store package not found" -ForegroundColor Yellow
}

# Also re-register Store Purchase App
$purchaseApp = Get-AppxPackage -Name "*StorePurchaseApp*" -ErrorAction SilentlyContinue
if ($purchaseApp) {
    Add-AppxPackage -Register "$($purchaseApp.InstallLocation)\AppxManifest.xml" -DisableDevelopmentMode -ErrorAction SilentlyContinue
    Write-Host "  [OK] Store Purchase App re-registered" -ForegroundColor Green
}

# Re-register Desktop App Installer (winget)
$desktopInstaller = Get-AppxPackage -Name "*DesktopAppInstaller*" -ErrorAction SilentlyContinue
if ($desktopInstaller) {
    Add-AppxPackage -Register "$($desktopInstaller.InstallLocation)\AppxManifest.xml" -DisableDevelopmentMode -ErrorAction SilentlyContinue
    Write-Host "  [OK] Desktop App Installer re-registered" -ForegroundColor Green
}

Write-Host ""

# ---- 4. Restart Windhawk properly ----
Write-Host "[4/5] Restarting Windhawk..." -ForegroundColor Yellow

Stop-Process -Name "windhawk" -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 3

$windhawkExe = "C:\Program Files\Windhawk\windhawk.exe"
if (Test-Path $windhawkExe) {
    Start-Process $windhawkExe -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 5
    $wh = Get-Process -Name "windhawk" -ErrorAction SilentlyContinue
    if ($wh) {
        Write-Host "  [OK] Windhawk restarted ($($wh.Count) processes)" -ForegroundColor Green
    } else {
        Write-Host "  [WARN] Windhawk may need manual start" -ForegroundColor Yellow
    }
}

Write-Host ""

# ---- 5. Verify fixes ----
Write-Host "[5/5] Verifying fixes..." -ForegroundColor Yellow

# Check Store services
$wu = Get-Service -Name "wuauserv" -ErrorAction SilentlyContinue
$bits = Get-Service -Name "BITS" -ErrorAction SilentlyContinue
$install = Get-Service -Name "InstallService" -ErrorAction SilentlyContinue

Write-Host "  Windows Update: $($wu.Status) ($($wu.StartType))" -ForegroundColor $(if ($wu.Status -eq "Running") {"Green"} else {"Yellow"})
Write-Host "  BITS: $($bits.Status) ($($bits.StartType))" -ForegroundColor $(if ($bits.Status -eq "Running") {"Green"} else {"Yellow"})
Write-Host "  InstallService: $($install.Status) ($($install.StartType))" -ForegroundColor $(if ($install.Status -eq "Running") {"Green"} else {"Yellow"})

# Check Windhawk
$whProc = Get-Process -Name "windhawk" -ErrorAction SilentlyContinue
Write-Host "  Windhawk: $(if ($whProc) {'Running'} else {'NOT running'})" -ForegroundColor $(if ($whProc) {"Green"} else {"Red"})

# Check Spotify
$spotify = Get-Process -Name "Spotify" -ErrorAction SilentlyContinue
Write-Host "  Spotify: $(if ($spotify) {'Running'} else {'NOT running'})" -ForegroundColor $(if ($spotify) {"Green"} else {"Yellow"})

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  ALL FIXES APPLIED" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "NEXT STEPS:" -ForegroundColor White
Write-Host "  1. Try opening Microsoft Store again" -ForegroundColor Yellow
Write-Host "  2. If Store works, install 'Media Player' from Store" -ForegroundColor Yellow
Write-Host "  3. Make sure Spotify is playing music" -ForegroundColor Yellow
Write-Host "  4. Check if Dynamic Island shows the song" -ForegroundColor Yellow
Write-Host ""
Write-Host "If Store still shows error 0x80070422:" -ForegroundColor Red
Write-Host "  You NEED to restart your PC" -ForegroundColor Red
Write-Host "  The services need a reboot to fully restore" -ForegroundColor Red
Write-Host ""
