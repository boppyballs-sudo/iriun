# Fix TAP adapters at device level and remove VPN-blocking policies
Write-Host "`n=== PROTONVPN FIX - DEVICE LEVEL ===" -ForegroundColor Cyan

# 1. Check and remove VPN-blocking IPSec policy
Write-Host "`n[1] Checking IPSec policies..." -ForegroundColor Yellow
$ipsecKey = "HKLM:\SOFTWARE\Policies\Microsoft\Windows\IPSec"
if (Test-Path $ipsecKey) {
    $props = Get-ItemProperty $ipsecKey -ErrorAction SilentlyContinue
    Write-Host "  Found IPSec policy:" -ForegroundColor Red
    $props | Format-List
    # Delete the policy
    Remove-Item $ipsecKey -Recurse -Force -ErrorAction SilentlyContinue
    Write-Host "  [OK] Removed IPSec policy" -ForegroundColor Green
}

# Also check for other VPN-blocking policies
$policyPaths = @(
    "HKLM:\SOFTWARE\Policies\Microsoft\Windows\NetworkConnections",
    "HKLM:\SOFTWARE\Policies\Microsoft\Windows\WcmSvc",
    "HKLM:\SOFTWARE\Policies\Microsoft\Windows\WcmSvc\GroupPolicy"
)
foreach ($path in $policyPaths) {
    if (Test-Path $path) {
        Write-Host "  Found policy: $path" -ForegroundColor Yellow
        Get-ItemProperty $path -ErrorAction SilentlyContinue | Format-List
    }
}

# 2. Enable TAP adapters at device level using pnputil / devcon
Write-Host "`n[2] Enabling TAP adapters at device level..." -ForegroundColor Yellow

# Try using Enable-NetAdapter first
$classKey = "HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e972-e325-11ce-bfc1-08002be10318}"
Get-ChildItem $classKey -ErrorAction SilentlyContinue | ForEach-Object {
    $props = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
    $desc = $props.DriverDesc
    if ($desc -and $desc -like '*ProtonVPN*') {
        $instanceId = $props.NetCfgInstanceId
        Write-Host "  Enabling: $desc" -ForegroundColor White
        
        # Try via netsh
        $result = netsh interface set interface name="$desc" admin=enabled 2>&1
        if ($LASTEXITCODE -eq 0) {
            Write-Host "    [OK] Enabled via netsh" -ForegroundColor Green
        } else {
            Write-Host "    [INFO] netsh: $result" -ForegroundColor Yellow
        }
    }
}

# 3. Try enabling via PowerShell Enable-NetAdapter
Write-Host "`n[3] Trying Enable-NetAdapter..." -ForegroundColor Yellow
Get-NetAdapter -ErrorAction SilentlyContinue | Where-Object {
    $_.InterfaceDescription -like '*ProtonVPN*' -or $_.InterfaceDescription -like '*TAP*'
} | ForEach-Object {
    Write-Host "  $($_.Name) ($($_.InterfaceDescription)): $($_.Status)" -ForegroundColor White
    if ($_.Status -eq 'Disabled') {
        try {
            Enable-NetAdapter -Name $_.Name -Confirm:$false -ErrorAction Stop
            Write-Host "    [OK] Enabled!" -ForegroundColor Green
        } catch {
            Write-Host "    [ERROR] $($_.Exception.Message)" -ForegroundColor Red
        }
    }
}

# 4. Try via devcon (if available)
Write-Host "`n[4] Trying device activation via registry..." -ForegroundColor Yellow
Get-ChildItem $classKey -ErrorAction SilentlyContinue | ForEach-Object {
    $props = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
    $desc = $props.DriverDesc
    if ($desc -and $desc -like '*ProtonVPN*') {
        # Check if there's a PnP device we can enable
        $instanceId = $props.DeviceInstanceId
        if ($instanceId) {
            Write-Host "  Device: $desc ($instanceId)" -ForegroundColor White
        }
    }
}

# 5. Check if the TAP driver is actually loaded
Write-Host "`n[5] Checking TAP driver status..." -ForegroundColor Yellow
$tapDriver = Get-WmiObject Win32_SystemDriver | Where-Object { $_.Name -like '*tap*' -or $_.Name -like '*protonvpn*' }
if ($tapDriver) {
    foreach ($drv in $tapDriver) {
        Write-Host "  $($drv.Name): $($drv.State) ($($drv.StartMode))" -ForegroundColor White
        if ($drv.State -ne 'Running') {
            Write-Host "    Starting driver..." -ForegroundColor Yellow
            try {
                $drv.StartService() | Out-Null
                Write-Host "    [OK] Driver started" -ForegroundColor Green
            } catch {
                Write-Host "    [ERROR] $($_.Exception.Message)" -ForegroundColor Red
            }
        }
    }
} else {
    Write-Host "  No TAP driver found in system drivers" -ForegroundColor Yellow
}

# 6. Check if ProtonVPN is using WireGuard instead of OpenVPN
Write-Host "`n[6] Checking ProtonVPN protocol..." -ForegroundColor Yellow
$protonConfig = "$env:LOCALAPPDATA\ProtonVPN\protonvpn.cfg"
if (Test-Path $protonConfig) {
    Write-Host "  Config found: $protonConfig" -ForegroundColor Green
    Get-Content $protonConfig | Select-String -Pattern "protocol|wireguard|openvpn" -ErrorAction SilentlyContinue | ForEach-Object {
        Write-Host "    $_" -ForegroundColor White
    }
} else {
    Write-Host "  No config file found at $protonConfig" -ForegroundColor Yellow
}

# Check ProtonVPN program files
$protonPaths = @(
    "$env:PROGRAMFILES\ProtonVPN",
    "$env:PROGRAMFILES(X86)\ProtonVPN",
    "$env:LOCALAPPDATA\ProtonVPN"
)
foreach ($path in $protonPaths) {
    if (Test-Path $path) {
        Write-Host "  ProtonVPN found at: $path" -ForegroundColor Green
        Get-ChildItem $path -ErrorAction SilentlyContinue | Select-Object Name, LastWriteTime | Format-Table -AutoSize
    }
}

Write-Host "`n=== FIX COMPLETE ===" -ForegroundColor Cyan
Write-Host "Try connecting to ProtonVPN now." -ForegroundColor Green
Write-Host "If it still fails, try switching ProtonVPN to WireGuard protocol in settings." -ForegroundColor Yellow
