# Force-enable all VPN adapters
Write-Host "`n=== ENABLING VPN ADAPTERS ===" -ForegroundColor Cyan

$adapters = Get-WmiObject Win32_NetworkAdapter | Where-Object {
    $_.Name -like '*TAP*' -or $_.Name -like '*ProtonVPN*' -or $_.Name -like '*OpenVPN*'
}

foreach ($adapter in $adapters) {
    if (-not $adapter.NetEnabled) {
        Write-Host "  Enabling: $($adapter.Name)..." -ForegroundColor Yellow
        try {
            $result = $adapter.Enable()
            if ($result.ReturnValue -eq 0) {
                Write-Host "    [OK] Enabled!" -ForegroundColor Green
            } else {
                Write-Host "    [WARN] ReturnValue: $($result.ReturnValue)" -ForegroundColor Yellow
            }
        } catch {
            Write-Host "    [ERROR] $($_.Exception.Message)" -ForegroundColor Red
        }
    } else {
        Write-Host "  [OK] $($adapter.Name) already enabled" -ForegroundColor Green
    }
}

# Also try via netsh
Write-Host "`nTrying netsh approach..." -ForegroundColor Yellow
$netAdapters = Get-NetAdapter | Where-Object {
    $_.InterfaceDescription -like '*TAP*' -or $_.InterfaceDescription -like '*ProtonVPN*' -or $_.InterfaceDescription -like '*OpenVPN*'
} -ErrorAction SilentlyContinue

if ($netAdapters) {
    foreach ($na in $netAdapters) {
        if ($na.Status -eq 'Disabled') {
            Write-Host "  Enabling via netsh: $($na.Name)..." -ForegroundColor Yellow
            try {
                Enable-NetAdapter -Name $na.Name -Confirm:$false -ErrorAction Stop
                Write-Host "    [OK] Enabled!" -ForegroundColor Green
            } catch {
                Write-Host "    [ERROR] $($_.Exception.Message)" -ForegroundColor Red
            }
        }
    }
}

# Verify
Write-Host "`n=== VERIFICATION ===" -ForegroundColor Cyan
$adapters = Get-WmiObject Win32_NetworkAdapter | Where-Object {
    $_.Name -like '*TAP*' -or $_.Name -like '*ProtonVPN*' -or $_.Name -like '*OpenVPN*'
}
foreach ($a in $adapters) {
    $status = if ($a.NetEnabled) { "ENABLED" } else { "DISABLED" }
    $color = if ($a.NetEnabled) { "Green" } else { "Red" }
    Write-Host "  $($a.Name) - $status" -ForegroundColor $color
}
