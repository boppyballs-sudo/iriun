# Fix TAP adapter conflict between ProtonVPN and OpenVPN Connect
Write-Host "`n=== TAP ADAPTER CONFLICT FIXER ===" -ForegroundColor Cyan
Write-Host "Fixing: OpenVPN TAP adapter blocking ProtonVPN`n" -ForegroundColor Yellow

# 1. Disable the OpenVPN Connect TAP adapter (not ProtonVPN's)
Write-Host "[1/4] Disabling conflicting OpenVPN Connect TAP adapter..." -ForegroundColor Yellow
$classKey = "HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e972-e325-11ce-bfc1-08002be10318}"
Get-ChildItem $classKey -ErrorAction SilentlyContinue | ForEach-Object {
    $desc = (Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue).DriverDesc
    if ($desc -like '*TAP-Windows Adapter V9 for OpenVPN Connect*') {
        Write-Host "  Found: $desc" -ForegroundColor White
        # Disable it by setting Characteristics bit 0
        $chars = (Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue).Characteristics
        $newChars = $chars -bor 0x1
        Set-ItemProperty $_.PSPath -Name "Characteristics" -Value $newChars -ErrorAction SilentlyContinue
        Write-Host "  [OK] Disabled OpenVPN Connect TAP adapter" -ForegroundColor Green
    }
}

# 2. Make sure ProtonVPN TAP adapters are enabled
Write-Host "`n[2/4] Ensuring ProtonVPN TAP adapters are enabled..." -ForegroundColor Yellow
Get-ChildItem $classKey -ErrorAction SilentlyContinue | ForEach-Object {
    $desc = (Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue).DriverDesc
    if ($desc -like '*ProtonVPN*') {
        $chars = (Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue).Characteristics
        if ($chars -band 0x1) {
            $newChars = $chars -band (-bnot 0x1)
            Set-ItemProperty $_.PSPath -Name "Characteristics" -Value $newChars -ErrorAction SilentlyContinue
            Write-Host "  [FIXED] $desc" -ForegroundColor Green
        } else {
            Write-Host "  [OK] $desc already enabled" -ForegroundColor Green
        }
    }
}

# 3. Stop any OpenVPN processes that might be holding the adapter
Write-Host "`n[3/4] Stopping conflicting OpenVPN processes..." -ForegroundColor Yellow
$openvpnProcs = Get-Process -Name "openvpn*" -ErrorAction SilentlyContinue
if ($openvpnProcs) {
    foreach ($proc in $openvpnProcs) {
        Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
        Write-Host "  [OK] Stopped $($proc.ProcessName) (PID: $($proc.Id))" -ForegroundColor Green
    }
} else {
    Write-Host "  [OK] No OpenVPN processes running" -ForegroundColor Green
}

# 4. Restart ProtonVPN service if it exists
Write-Host "`n[4/4] Restarting ProtonVPN service..." -ForegroundColor Yellow
$protonSvc = Get-Service -Name "ProtonVPN*" -ErrorAction SilentlyContinue
if ($protonSvc) {
    Restart-Service -Name $protonSvc.Name -Force -ErrorAction SilentlyContinue
    Write-Host "  [OK] Restarted $($protonSvc.Name)" -ForegroundColor Green
} else {
    Write-Host "  [INFO] No ProtonVPN service found (may be manual start)" -ForegroundColor Yellow
}

# Also disable the OpenVPN Connect service from auto-starting
Write-Host "`nDisabling OpenVPN Connect auto-start..." -ForegroundColor Yellow
$ovpnSvc = Get-Service -Name "OpenVPN*" -ErrorAction SilentlyContinue
if ($ovpnSvc) {
    Set-Service -Name $ovpnSvc.Name -StartupType Disabled -ErrorAction SilentlyContinue
    Stop-Service -Name $ovpnSvc.Name -Force -ErrorAction SilentlyContinue
    Write-Host "  [OK] Disabled OpenVPN Connect service" -ForegroundColor Green
}

Write-Host "`n=== TAP CONFLICT FIX COMPLETE ===" -ForegroundColor Cyan
Write-Host "ProtonVPN should now be able to connect.`n" -ForegroundColor Green
