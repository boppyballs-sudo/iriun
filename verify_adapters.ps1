# Verify TAP adapters
$adapters = Get-WmiObject Win32_NetworkAdapter | Where-Object {
    $_.Name -like '*TAP*' -or $_.Name -like '*ProtonVPN*' -or $_.Name -like '*OpenVPN*'
}
if ($adapters) {
    Write-Host "`nTAP/VPN Adapters:" -ForegroundColor Cyan
    foreach ($a in $adapters) {
        $status = if ($a.NetEnabled) { "ENABLED" } else { "DISABLED" }
        $color = if ($a.NetEnabled) { "Green" } else { "Red" }
        Write-Host "  $($a.Name) - $status" -ForegroundColor $color
    }
} else {
    Write-Host "No TAP adapters found" -ForegroundColor Yellow
}
