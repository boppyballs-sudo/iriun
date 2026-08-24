# Fix ProtonVPN WireGuard tunnel and TAP issues
Write-Host "`n=== PROTONVPN COMPREHENSIVE FIX ===" -ForegroundColor Cyan

# 1. Check WireGuard tunnel
Write-Host "`n[1] Checking WireGuard tunnel..." -ForegroundColor Yellow
$wgService = Get-Service -Name "ProtonVPN WireGuard" -ErrorAction SilentlyContinue
if ($wgService) {
    Write-Host "  ProtonVPN WireGuard service: $($wgService.Status)" -ForegroundColor White
    if ($wgService.Status -ne 'Running') {
        Write-Host "  Starting WireGuard service..." -ForegroundColor Yellow
        Start-Service -Name "ProtonVPN WireGuard" -ErrorAction SilentlyContinue
        Start-Sleep -Seconds 2
        $wgService = Get-Service -Name "ProtonVPN WireGuard"
        Write-Host "  Status: $($wgService.Status)" -ForegroundColor $(if ($wgService.Status -eq 'Running') { "Green" } else { "Red" })
    }
}

# 2. Check for WireGuard tunnel adapter
Write-Host "`n[2] Checking WireGuard tunnel adapter..." -ForegroundColor Yellow
$wgAdapters = Get-WmiObject Win32_NetworkAdapter | Where-Object {
    $_.Name -like '*WireGuard*' -or $_.Name -like '*wg*' -or $_.InterfaceDescription -like '*WireGuard*'
}
if ($wgAdapters) {
    foreach ($adapter in $wgAdapters) {
        Write-Host "  $($adapter.Name): NetEnabled=$($adapter.NetEnabled), Status=$($adapter.NetConnectionStatus)" -ForegroundColor White
    }
} else {
    Write-Host "  No WireGuard adapter found" -ForegroundColor Yellow
}

# 3. Check WinTUN driver (used by ProtonVPN WireGuard)
Write-Host "`n[3] Checking WinTUN driver..." -ForegroundColor Yellow
$wintun = Get-WmiObject Win32_SystemDriver | Where-Object { $_.Name -like '*wintun*' }
if ($wintun) {
    Write-Host "  WinTUN: $($wintun.State) ($($wintun.StartMode))" -ForegroundColor White
    if ($wintun.State -ne 'Running') {
        Write-Host "  Starting WinTUN..." -ForegroundColor Yellow
        $wintun.StartService() | Out-Null
    }
} else {
    Write-Host "  WinTUN driver not found" -ForegroundColor Yellow
}

# 4. Reset ProtonVPN network configuration
Write-Host "`n[4] Resetting ProtonVPN network config..." -ForegroundColor Yellow

# Flush DNS
ipconfig /flushdns | Out-Null
Write-Host "  [OK] DNS flushed" -ForegroundColor Green

# Reset Winsock (if not already done)
# netsh winsock reset | Out-Null

# 5. Check if ProtonVPN is configured to use OpenVPN or WireGuard
Write-Host "`n[5] Checking ProtonVPN configuration..." -ForegroundColor Yellow
$configPaths = @(
    "$env:LOCALAPPDATA\ProtonVPN",
    "$env:APPDATA\ProtonVPN",
    "$env:PROGRAMDATA\ProtonVPN"
)
foreach ($path in $configPaths) {
    if (Test-Path $path) {
        Write-Host "  Scanning: $path" -ForegroundColor White
        Get-ChildItem $path -Recurse -File -ErrorAction SilentlyContinue | 
            Where-Object { $_.Extension -in '.json', '.xml', '.cfg', '.conf', '.ini', '.log' } |
            ForEach-Object {
                $content = Get-Content $_.FullName -Raw -ErrorAction SilentlyContinue
                if ($content -and ($content -match 'protocol|wireguard|openvpn|tap|adapter')) {
                    Write-Host "    $($_.Name): contains VPN config" -ForegroundColor Green
                }
            }
    }
}

# 6. Kill and restart ProtonVPN
Write-Host "`n[6] Restarting ProtonVPN..." -ForegroundColor Yellow
Get-Process -Name "ProtonVPN*" -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2

# Find ProtonVPN executable
$protonExe = @(
    "$env:PROGRAMFILES\ProtonVPN\ProtonVPN.exe",
    "$env:PROGRAMFILES(X86)\ProtonVPN\ProtonVPN.exe",
    "$env:LOCALAPPDATA\ProtonVPN\ProtonVPN.exe"
)
foreach ($exe in $protonExe) {
    if (Test-Path $exe) {
        Write-Host "  Starting: $exe" -ForegroundColor Green
        Start-Process $exe -ErrorAction SilentlyContinue
        break
    }
}

# 7. Remove duplicate TAP adapters (keep only 1-2)
Write-Host "`n[7] Checking for duplicate TAP adapters..." -ForegroundColor Yellow
$classKey = "HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e972-e325-11ce-bfc1-08002be10318}"
$protonTaps = @()
Get-ChildItem $classKey -ErrorAction SilentlyContinue | ForEach-Object {
    $props = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
    if ($props.DriverDesc -like '*ProtonVPN*') {
        $protonTaps += $_
    }
}
Write-Host "  Found $($protonTaps.Count) ProtonVPN TAP adapters" -ForegroundColor White
if ($protonTaps.Count -gt 2) {
    Write-Host "  [WARN] Too many TAP adapters may cause conflicts" -ForegroundColor Yellow
    Write-Host "  Consider removing extras via Device Manager" -ForegroundColor Yellow
}

# 8. Final service check
Write-Host "`n[8] Final service status:" -ForegroundColor Yellow
Get-Service BFE, RasMan, IKEEXT, PolicyAgent, Eaphost, mpssvc, 'ProtonVPN*' | 
    Select-Object Name, Status, StartType | Format-Table -AutoSize

Write-Host "`n=== FIX COMPLETE ===" -ForegroundColor Cyan
Write-Host "Try connecting to ProtonVPN now." -ForegroundColor Green
Write-Host "If it still fails:" -ForegroundColor Yellow
Write-Host "  1. Open ProtonVPN Settings" -ForegroundColor White
Write-Host "  2. Go to Connection > VPN Protocol" -ForegroundColor White
Write-Host "  3. Try switching between WireGuard and OpenVPN (UDP)" -ForegroundColor White
Write-Host "  4. Try connecting again" -ForegroundColor White
