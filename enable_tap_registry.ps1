# Enable TAP adapters via registry
Write-Host "`n=== ENABLING TAP ADAPTERS VIA REGISTRY ===" -ForegroundColor Cyan

$classKey = "HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e972-e325-11ce-bfc1-08002be10318}"
$adapters = Get-ChildItem $classKey -ErrorAction SilentlyContinue | Where-Object {
    $desc = (Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue).DriverDesc
    $desc -and ($desc -like '*TAP*' -or $desc -like '*ProtonVPN*' -or $desc -like '*OpenVPN*')
}

foreach ($adapter in $adapters) {
    $props = Get-ItemProperty $adapter.PSPath -ErrorAction SilentlyContinue
    $desc = $props.DriverDesc
    $chars = $props.Characteristics
    
    if ($chars -band 0x1) {
        Write-Host "  Fixing: $desc" -ForegroundColor Yellow
        $newChars = $chars -band (-bnot 0x1)
        try {
            Set-ItemProperty $adapter.PSPath -Name "Characteristics" -Value $newChars -ErrorAction Stop
            Write-Host "    [OK] Enabled in registry" -ForegroundColor Green
        } catch {
            Write-Host "    [ERROR] $($_.Exception.Message)" -ForegroundColor Red
            # Try via reg.exe
            $regPath = $adapter.PSPath -replace 'HKLM:\\', 'HKLM\'
            $result = & reg add $regPath /v Characteristics /t REG_DWORD /d $newChars /f 2>&1
            if ($LASTEXITCODE -eq 0) {
                Write-Host "    [OK] Fixed via reg.exe" -ForegroundColor Green
            } else {
                Write-Host "    [FAIL] $result" -ForegroundColor Red
            }
        }
    } else {
        Write-Host "  [OK] $desc already enabled" -ForegroundColor Green
    }
}

# Also check the network adapter bindings
Write-Host "`nChecking network adapter bindings..." -ForegroundColor Yellow
$netKey = "HKLM:\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces"
Get-ChildItem $netKey -ErrorAction SilentlyContinue | ForEach-Object {
    $props = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
    if ($props.DhcpIPAddress -or $props.IPAddress) {
        # This is an active interface
    }
}

Write-Host "`nDone. A reboot is required for changes to take effect." -ForegroundColor Yellow
