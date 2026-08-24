# Deep ProtonVPN diagnostic
Write-Host "`n=== PROTONVPN DEEP DIAGNOSTIC ===" -ForegroundColor Cyan

# 1. Check ProtonVPN log files
Write-Host "`n[1] ProtonVPN Log Files:" -ForegroundColor Yellow
$logPaths = @(
    "$env:LOCALAPPDATA\ProtonVPN\Logs",
    "$env:APPDATA\ProtonVPN\Logs",
    "$env:PROGRAMDATA\ProtonVPN\Logs",
    "$env:LOCALAPPDATA\ProtonVPN",
    "$env:APPDATA\ProtonVPN"
)
foreach ($path in $logPaths) {
    if (Test-Path $path) {
        Write-Host "  Found: $path" -ForegroundColor Green
        Get-ChildItem $path -Recurse -File -ErrorAction SilentlyContinue | 
            Where-Object { $_.Name -like '*.log' -or $_.Name -like '*.txt' } |
            Sort-Object LastWriteTime -Descending |
            Select-Object -First 5 |
            ForEach-Object {
                Write-Host "    $($_.FullName) ($($_.LastWriteTime))" -ForegroundColor White
                Get-Content $_.FullName -Tail 20 -ErrorAction SilentlyContinue | ForEach-Object {
                    Write-Host "      $_" -ForegroundColor Gray
                }
            }
    }
}

# 2. Check ProtonVPN processes
Write-Host "`n[2] ProtonVPN Processes:" -ForegroundColor Yellow
Get-Process | Where-Object { $_.ProcessName -like '*ProtonVPN*' -or $_.ProcessName -like '*proton*' } |
    Select-Object ProcessName, Id, StartTime | Format-Table -AutoSize

# 3. Check TAP adapter status in detail
Write-Host "`n[3] TAP Adapter Details:" -ForegroundColor Yellow
$classKey = "HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e972-e325-11ce-bfc1-08002be10318}"
Get-ChildItem $classKey -ErrorAction SilentlyContinue | ForEach-Object {
    $props = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
    $desc = $props.DriverDesc
    if ($desc -and ($desc -like '*TAP*' -or $desc -like '*ProtonVPN*')) {
        $chars = $props.Characteristics
        $disabled = $chars -band 0x1
        $status = if ($disabled) { "DISABLED" } else { "ENABLED" }
        Write-Host "  [$status] $desc" -ForegroundColor $(if ($disabled) { "Red" } else { "Green" })
        Write-Host "    Characteristics: $chars" -ForegroundColor Gray
        Write-Host "    Driver: $($props.DriverDate) $($props.DriverVersion)" -ForegroundColor Gray
        Write-Host "    ComponentId: $($props.ComponentId)" -ForegroundColor Gray
        Write-Host "    NetCfgInstanceId: $($props.NetCfgInstanceId)" -ForegroundColor Gray
    }
}

# 4. Check network adapters via WMI
Write-Host "`n[4] Network Adapters (WMI):" -ForegroundColor Yellow
Get-WmiObject Win32_NetworkAdapter | Where-Object {
    $_.Name -like '*TAP*' -or $_.Name -like '*ProtonVPN*' -or $_.Name -like '*VPN*'
} | Select-Object Name, NetConnectionStatus, NetEnabled | Format-Table -AutoSize

# 5. Check ProtonVPN service dependencies
Write-Host "`n[5] ProtonVPN Service Dependencies:" -ForegroundColor Yellow
Get-Service 'ProtonVPN*' | ForEach-Object {
    Write-Host "  $($_.Name): $($_.Status)" -ForegroundColor White
    $deps = Get-Service -Name $_.Name -DependentServices -ErrorAction SilentlyContinue
    if ($deps) {
        foreach ($dep in $deps) {
            Write-Host "    -> $($dep.Name): $($dep.Status)" -ForegroundColor Gray
        }
    }
    $reqs = Get-Service -Name $_.Name -RequiredServices -ErrorAction SilentlyContinue
    if ($reqs) {
        foreach ($req in $reqs) {
            Write-Host "    <- $($req.Name): $($req.Status)" -ForegroundColor Gray
        }
    }
}

# 6. Check if TAP adapter is actually bound to TCP/IP
Write-Host "`n[6] TAP Adapter Bindings:" -ForegroundColor Yellow
$tapAdapters = Get-WmiObject Win32_NetworkAdapter | Where-Object {
    $_.Name -like '*ProtonVPN*' -and $_.NetEnabled
}
foreach ($adapter in $tapAdapters) {
    $config = Get-WmiObject Win32_NetworkAdapterConfiguration | Where-Object { $_.Index -eq $adapter.Index }
    if ($config) {
        Write-Host "  $($adapter.Name):" -ForegroundColor White
        Write-Host "    IP: $($config.IPAddress)" -ForegroundColor Gray
        Write-Host "    DHCP: $($config.DHCPEnabled)" -ForegroundColor Gray
        Write-Host "    Description: $($config.Description)" -ForegroundColor Gray
    }
}

# 7. Check Windows Firewall state
Write-Host "`n[7] Windows Firewall State:" -ForegroundColor Yellow
$fw = Get-NetFirewallProfile -ErrorAction SilentlyContinue
if ($fw) {
    $fw | Select-Object Name, Enabled | Format-Table -AutoSize
} else {
    Write-Host "  Cannot query firewall (BFE may be restarting)" -ForegroundColor Yellow
}

# 8. Check for any VPN-blocking policies
Write-Host "`n[8] VPN-Blocking Policies:" -ForegroundColor Yellow
$policyKeys = @(
    "HKLM:\SOFTWARE\Policies\Microsoft\Windows\IPSec",
    "HKLM:\SYSTEM\CurrentControlSet\Services\IPSEC",
    "HKLM:\SOFTWARE\Policies\Microsoft\Windows\NetworkConnections"
)
foreach ($key in $policyKeys) {
    if (Test-Path $key) {
        Write-Host "  Found policy: $key" -ForegroundColor Yellow
        Get-ItemProperty $key -ErrorAction SilentlyContinue | Format-List
    }
}

Write-Host "`n=== DIAGNOSTIC COMPLETE ===" -ForegroundColor Cyan
