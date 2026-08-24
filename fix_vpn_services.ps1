# VPN Service Fixer Script
# Fixes VPN services broken by PC optimizer

Write-Host "`n=== VPN SERVICE FIXER ===" -ForegroundColor Cyan
Write-Host "Fixing VPN services...`n" -ForegroundColor Yellow

# Fix service startup types
$services = @(
    @{Name='RasMan'; Start='Manual'},
    @{Name='RasAuto'; Start='Manual'},
    @{Name='IKEEXT'; Start='Manual'},
    @{Name='PolicyAgent'; Start='Manual'},
    @{Name='Eaphost'; Start='Manual'},
    @{Name='SstpSvc'; Start='Manual'},
    @{Name='WinHttpAutoProxySvc'; Start='Manual'},
    @{Name='Dnscache'; Start='Automatic'},
    @{Name='NlaSvc'; Start='Automatic'},
    @{Name='Netman'; Start='Manual'},
    @{Name='netprofm'; Start='Manual'},
    @{Name='Wcmsvc'; Start='Automatic'},
    @{Name='Dhcp'; Start='Automatic'},
    @{Name='nsi'; Start='Automatic'},
    @{Name='WwanSvc'; Start='Manual'},
    @{Name='WlanSvc'; Start='Automatic'}
)

foreach ($svc in $services) {
    try {
        Set-Service -Name $svc.Name -StartupType $svc.Start -ErrorAction Stop
        Write-Host "  [OK] $($svc.Name) -> $($svc.Start)" -ForegroundColor Green
    } catch {
        Write-Host "  [SKIP] $($svc.Name) - $($_.Exception.Message)" -ForegroundColor Yellow
    }
}

# Start critical VPN services
Write-Host "`nStarting critical VPN services..." -ForegroundColor Yellow
$criticalServices = @('RasMan', 'IKEEXT', 'PolicyAgent', 'Eaphost', 'BFE')
foreach ($svc in $criticalServices) {
    try {
        Start-Service -Name $svc -ErrorAction Stop
        Write-Host "  [STARTED] $svc" -ForegroundColor Green
    } catch {
        Write-Host "  [NEEDS REBOOT] $svc - $($_.Exception.Message)" -ForegroundColor Red
    }
}

# Fix registry settings
Write-Host "`nFixing registry settings..." -ForegroundColor Yellow
$regCommands = @(
    'reg add "HKLM\SYSTEM\CurrentControlSet\Services\IKEEXT\Parameters" /v "DisabledComponents" /t REG_DWORD /d 0 /f',
    'reg add "HKLM\SYSTEM\CurrentControlSet\Services\RasMan" /v "Start" /t REG_DWORD /d 3 /f',
    'reg add "HKLM\SYSTEM\CurrentControlSet\Services\RasMan\Parameters" /v "ServiceDll" /t REG_EXPAND_SZ /d "%SystemRoot%\System32\rasman.dll" /f',
    'reg add "HKLM\SYSTEM\CurrentControlSet\Services\RasMan\Parameters" /v "ServiceDllUnloadOnStop" /t REG_DWORD /d 1 /f',
    'reg add "HKLM\SYSTEM\CurrentControlSet\Services\IKEEXT\Parameters" /v "Start" /t REG_DWORD /d 3 /f',
    'reg add "HKLM\SYSTEM\CurrentControlSet\Services\PolicyAgent" /v "Start" /t REG_DWORD /d 3 /f',
    'reg add "HKLM\SYSTEM\CurrentControlSet\Services\NlaSvc\Parameters\Internet" /v "EnableActiveProbing" /t REG_DWORD /d 1 /f',
    'reg add "HKCU\Software\Microsoft\Windows\CurrentVersion\Internet Settings" /v "ProxyEnable" /t REG_DWORD /d 0 /f',
    'reg add "HKLM\SYSTEM\CurrentControlSet\Services\Tcpip6\Parameters" /v "DisabledComponents" /t REG_DWORD /d 0 /f'
)

foreach ($cmd in $regCommands) {
    try {
        Invoke-Expression $cmd | Out-Null
        Write-Host "  [OK] Registry fix applied" -ForegroundColor Green
    } catch {
        Write-Host "  [SKIP] $($_.Exception.Message)" -ForegroundColor Yellow
    }
}

# Fix firewall rules
Write-Host "`nAdding firewall rules for VPN protocols..." -ForegroundColor Yellow
$firewallCommands = @(
    'netsh advfirewall firewall add rule name="VPN IKEv2 (UDP 500)" dir=in action=allow protocol=udp localport=500',
    'netsh advfirewall firewall add rule name="VPN IKEv2 (UDP 4500)" dir=in action=allow protocol=udp localport=4500',
    'netsh advfirewall firewall add rule name="VPN L2TP (UDP 1701)" dir=in action=allow protocol=udp localport=1701',
    'netsh advfirewall firewall add rule name="VPN PPTP (TCP 1723)" dir=in action=allow protocol=tcp localport=1723',
    'netsh advfirewall firewall add rule name="VPN SSTP (TCP 443)" dir=in action=allow protocol=tcp localport=443',
    'netsh advfirewall firewall add rule name="VPN WireGuard (UDP 51820)" dir=in action=allow protocol=udp localport=51820',
    'netsh advfirewall firewall add rule name="VPN OpenVPN (UDP 1194)" dir=in action=allow protocol=udp localport=1194',
    'netsh advfirewall firewall add rule name="VPN GRE Protocol" dir=in action=allow protocol=47'
)

foreach ($cmd in $firewallCommands) {
    try {
        Invoke-Expression $cmd | Out-Null
        Write-Host "  [OK] Firewall rule added" -ForegroundColor Green
    } catch {
        Write-Host "  [SKIP] $($_.Exception.Message)" -ForegroundColor Yellow
    }
}

# Reset network stack
Write-Host "`nResetting network stack..." -ForegroundColor Yellow
$netCommands = @(
    'ipconfig /flushdns',
    'ipconfig /registerdns',
    'netsh winsock reset',
    'netsh int ip reset'
)

foreach ($cmd in $netCommands) {
    try {
        Invoke-Expression $cmd | Out-Null
        Write-Host "  [OK] $cmd" -ForegroundColor Green
    } catch {
        Write-Host "  [SKIP] $($_.Exception.Message)" -ForegroundColor Yellow
    }
}

Write-Host "`n=== VPN FIX COMPLETE ===" -ForegroundColor Cyan
Write-Host "A restart is REQUIRED for BFE and other services to start properly." -ForegroundColor Red
Write-Host "After restart, try connecting to your VPN again.`n" -ForegroundColor Yellow
