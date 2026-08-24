# Check and fix VPN adapters
Write-Host "`n=== VPN ADAPTER CHECK ===" -ForegroundColor Cyan

# Check for VPN-related adapters
$vpnAdapters = Get-WmiObject Win32_NetworkAdapter | Where-Object {
    $_.Name -like '*VPN*' -or 
    $_.Name -like '*RAS*' -or 
    $_.Name -like '*PPP*' -or 
    $_.Name -like '*WAN*' -or 
    $_.Name -like '*Tunnel*' -or 
    $_.Name -like '*TAP*' -or 
    $_.Name -like '*WireGuard*' -or
    $_.Name -like '*IKEv2*' -or
    $_.Name -like '*L2TP*' -or
    $_.Name -like '*PPTP*' -or
    $_.Name -like '*SSTP*' -or
    $_.Name -like '*OpenVPN*'
}

if ($vpnAdapters) {
    Write-Host "`nFound VPN adapters:" -ForegroundColor Yellow
    foreach ($adapter in $vpnAdapters) {
        $status = if ($adapter.NetEnabled) { "Enabled" } else { "Disabled" }
        Write-Host "  $($adapter.Name) - $status" -ForegroundColor $(if ($adapter.NetEnabled) { "Green" } else { "Red" })
        
        # Try to enable disabled adapters
        if (-not $adapter.NetEnabled) {
            try {
                $adapter.Enable() | Out-Null
                Write-Host "    [FIXED] Enabled adapter" -ForegroundColor Green
            } catch {
                Write-Host "    [SKIP] Could not enable - $($_.Exception.Message)" -ForegroundColor Yellow
            }
        }
    }
} else {
    Write-Host "`nNo VPN adapters found (they may appear after reboot)" -ForegroundColor Yellow
}

# Check WAN Miniport adapters
Write-Host "`nChecking WAN Miniport adapters..." -ForegroundColor Yellow
$wanAdapters = Get-WmiObject Win32_NetworkAdapter | Where-Object {
    $_.InterfaceDescription -like '*WAN Miniport*'
}

if ($wanAdapters) {
    foreach ($adapter in $wanAdapters) {
        $status = if ($adapter.NetEnabled) { "Enabled" } else { "Disabled" }
        Write-Host "  $($adapter.Name) ($($adapter.InterfaceDescription)) - $status" -ForegroundColor $(if ($adapter.NetEnabled) { "Green" } else { "Red" })
    }
} else {
    Write-Host "  No WAN Miniport adapters found" -ForegroundColor Yellow
}

Write-Host "`n=== ADAPTER CHECK COMPLETE ===" -ForegroundColor Cyan
