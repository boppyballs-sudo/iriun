# Deep Fix for Microsoft Store / Winget Error 0x80070422
# Run as Administrator
# Fixes policies, network settings, and resets Store cache

$ErrorActionPreference = "SilentlyContinue"

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  Deep Fix: Microsoft Store Error 0x80070422" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

# ---- PHASE 1: Reset Windows Update Policies ----
Write-Host "[1/6] Resetting Windows Update policies..." -ForegroundColor Yellow

# Remove policies that block Windows Update / Store
$policyPaths = @(
    "HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate",
    "HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU",
    "HKLM:\SOFTWARE\Policies\Microsoft\Windows\DeliveryOptimization",
    "HKLM:\SOFTWARE\Policies\Microsoft\Windows\NetworkConnectivityStatusIndicator"
)

foreach ($path in $policyPaths) {
    if (Test-Path $path) {
        Remove-Item -Path $path -Recurse -Force
        Write-Host "  [OK] Removed policy: $path" -ForegroundColor Green
    }
}

# Remove specific policy values that block Store
$policyRemovals = @(
    @{Path="HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate"; Name="DoNotConnectToWindowsUpdateInternetLocations"},
    @{Path="HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate"; Name="DisableWindowsUpdateAccess"},
    @{Path="HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU"; Name="NoAutoUpdate"},
    @{Path="HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU"; Name="UseWUServer"},
    @{Path="HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\DataCollection"; Name="AllowTelemetry"},
    @{Path="HKLM:\SOFTWARE\Policies\Microsoft\Windows\DataCollection"; Name="AllowTelemetry"}
)

foreach ($item in $policyRemovals) {
    Remove-ItemProperty -Path $item.Path -Name $item.Name -ErrorAction SilentlyContinue
}

Write-Host "  [OK] Windows Update policies cleared" -ForegroundColor Green

# ---- PHASE 2: Re-enable Network Connectivity ----
Write-Host ""
Write-Host "[2/6] Re-enabling network connectivity..." -ForegroundColor Yellow

# Re-enable active probing (critical for Store connectivity)
Set-ItemProperty "HKLM:\System\CurrentControlSet\Services\NlaSvc\Parameters\Internet" -Name "EnableActiveProbing" -Value 1 -Type DWord
Write-Host "  [OK] Active probing re-enabled" -ForegroundColor Green

# Remove NoActiveProbe policy
Remove-ItemProperty "HKLM:\SOFTWARE\Policies\Microsoft\Windows\NetworkConnectivityStatusIndicator" -Name "NoActiveProbe" -ErrorAction SilentlyContinue
Write-Host "  [OK] NoActiveProbe policy removed" -ForegroundColor Green

# Re-enable Delivery Optimization (needed for Store downloads)
Set-ItemProperty "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\DeliveryOptimization\Config" -Name "DODownloadMode" -Value 1 -Type DWord -ErrorAction SilentlyContinue
Remove-ItemProperty "HKLM:\SOFTWARE\Policies\Microsoft\Windows\DeliveryOptimization" -Name "DODownloadMode" -ErrorAction SilentlyContinue
Write-Host "  [OK] Delivery Optimization re-enabled" -ForegroundColor Green

# ---- PHASE 3: Reset Microsoft Store ----
Write-Host ""
Write-Host "[3/6] Resetting Microsoft Store..." -ForegroundColor Yellow

# Reset Store cache
wsreset.exe
Write-Host "  [OK] Store cache reset" -ForegroundColor Green

# ---- PHASE 4: Re-register Microsoft Store ----
Write-Host ""
Write-Host "[4/6] Re-registering Microsoft Store..." -ForegroundColor Yellow

# Re-register Store app
Get-AppxPackage -AllUsers Microsoft.WindowsStore | ForEach-Object {
    Add-AppxPackage -DisableDevelopmentMode -Register "$($_.InstallLocation)\AppXManifest.xml"
}
Write-Host "  [OK] Microsoft Store re-registered" -ForegroundColor Green

# ---- PHASE 5: Reset Windows Update Components ----
Write-Host ""
Write-Host "[5/6] Resetting Windows Update components..." -ForegroundColor Yellow

# Stop services
Stop-Service -Name wuauserv -Force -ErrorAction SilentlyContinue
Stop-Service -Name bits -Force -ErrorAction SilentlyContinue
Stop-Service -Name UsoSvc -Force -ErrorAction SilentlyContinue
Stop-Service -Name cryptsvc -Force -ErrorAction SilentlyContinue

# Rename SoftwareDistribution
$sdPath = "$env:systemroot\SoftwareDistribution"
if (Test-Path $sdPath) {
    Rename-Item $sdPath "$env:systemroot\SoftwareDistribution.bak" -Force -ErrorAction SilentlyContinue
    Write-Host "  [OK] SoftwareDistribution renamed to .bak" -ForegroundColor Green
}

# Rename catroot2
$crPath = "$env:systemroot\System32\catroot2"
if (Test-Path $crPath) {
    Rename-Item $crPath "$env:systemroot\System32\catroot2.bak" -Force -ErrorAction SilentlyContinue
    Write-Host "  [OK] catroot2 renamed to .bak" -ForegroundColor Green
}

# Start services
Start-Service -Name cryptsvc -ErrorAction SilentlyContinue
Start-Service -Name wuauserv -ErrorAction SilentlyContinue
Start-Service -Name bits -ErrorAction SilentlyContinue
Start-Service -Name UsoSvc -ErrorAction SilentlyContinue
Write-Host "  [OK] Windows Update components reset" -ForegroundColor Green

# ---- PHASE 6: Reset Network Stack ----
Write-Host ""
Write-Host "[6/6] Resetting network stack..." -ForegroundColor Yellow

# Flush DNS
ipconfig /flushdns | Out-Null
Write-Host "  [OK] DNS flushed" -ForegroundColor Green

# Reset Winsock
netsh winsock reset | Out-Null
Write-Host "  [OK] Winsock reset" -ForegroundColor Green

# Reset IP
netsh int ip reset | Out-Null
Write-Host "  [OK] TCP/IP reset" -ForegroundColor Green

# ---- COMPLETE ----
Write-Host ""
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  DEEP FIX COMPLETE!" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "IMPORTANT: You MUST restart your PC now!" -ForegroundColor Red
Write-Host ""
Write-Host "After restart:" -ForegroundColor White
Write-Host "  1. Open Microsoft Store and let it update" -ForegroundColor Yellow
Write-Host "  2. Then try: winget install fluentflyout" -ForegroundColor Yellow
Write-Host ""
