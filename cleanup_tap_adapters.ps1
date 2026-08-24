# Clean up duplicate TAP adapters and fix ProtonVPN
Write-Host "`n=== TAP ADAPTER CLEANUP ===" -ForegroundColor Cyan

# 1. List all ProtonVPN TAP adapters
Write-Host "`n[1] Current ProtonVPN TAP adapters:" -ForegroundColor Yellow
$classKey = "HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e972-e325-11ce-bfc1-08002be10318}"
$tapAdapters = @()
Get-ChildItem $classKey -ErrorAction SilentlyContinue | ForEach-Object {
    $props = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
    if ($props.DriverDesc -like '*ProtonVPN*') {
        $tapAdapters += @{
            Key = $_.PSPath
            Desc = $props.DriverDesc
            InstanceId = $props.DeviceInstanceId
            Index = $_.PSChildName
        }
    }
}
Write-Host "  Found $($tapAdapters.Count) adapters" -ForegroundColor White

# 2. Disable all but the first TAP adapter
Write-Host "`n[2] Disabling duplicate TAP adapters (keeping 1)..." -ForegroundColor Yellow
$keepFirst = $true
foreach ($tap in $tapAdapters) {
    if ($keepFirst) {
        Write-Host "  [KEEP] $($tap.Desc) [$($tap.Index)]" -ForegroundColor Green
        $keepFirst = $false
    } else {
        Write-Host "  [DISABLE] $($tap.Desc) [$($tap.Index)]" -ForegroundColor Red
        # Disable by setting Characteristics bit 0
        $chars = (Get-ItemProperty $tap.Key -ErrorAction SilentlyContinue).Characteristics
        $newChars = $chars -bor 0x1
        Set-ItemProperty $tap.Key -Name "Characteristics" -Value $newChars -ErrorAction SilentlyContinue
    }
}

# 3. Also disable the OpenVPN TAP adapter
Write-Host "`n[3] Disabling OpenVPN Connect TAP adapter..." -ForegroundColor Yellow
Get-ChildItem $classKey -ErrorAction SilentlyContinue | ForEach-Object {
    $props = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
    if ($props.DriverDesc -like '*TAP-Windows Adapter V9 for OpenVPN Connect*') {
        $chars = $props.Characteristics
        if (-not ($chars -band 0x1)) {
            $newChars = $chars -bor 0x1
            Set-ItemProperty $_.PSPath -Name "Characteristics" -Value $newChars -ErrorAction SilentlyContinue
            Write-Host "  [OK] Disabled OpenVPN Connect TAP" -ForegroundColor Green
        } else {
            Write-Host "  [OK] Already disabled" -ForegroundColor Green
        }
    }
}

# 4. Restart ProtonVPN service
Write-Host "`n[4] Restarting ProtonVPN service..." -ForegroundColor Yellow
Stop-Service -Name "ProtonVPN Service" -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2
Start-Service -Name "ProtonVPN Service" -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2
$svc = Get-Service -Name "ProtonVPN Service"
Write-Host "  ProtonVPN Service: $($svc.Status)" -ForegroundColor $(if ($svc.Status -eq 'Running') { "Green" } else { "Red" })

# 5. Start ProtonVPN app
Write-Host "`n[5] Starting ProtonVPN app..." -ForegroundColor Yellow
$protonExe = @(
    "$env:PROGRAMFILES\ProtonVPN\ProtonVPN.exe",
    "$env:PROGRAMFILES(X86)\ProtonVPN\ProtonVPN.exe",
    "$env:LOCALAPPDATA\ProtonVPN\ProtonVPN.exe"
)
foreach ($exe in $protonExe) {
    if (Test-Path $exe) {
        Write-Host "  Starting: $exe" -ForegroundColor Green
        Start-Process $exe
        break
    }
}

# 6. Final check
Write-Host "`n[6] Final status:" -ForegroundColor Yellow
Start-Sleep -Seconds 3
Get-Service BFE, 'ProtonVPN*' | Select-Object Name, Status | Format-Table -AutoSize

Write-Host "`n=== CLEANUP COMPLETE ===" -ForegroundColor Cyan
Write-Host "ProtonVPN should now be able to connect." -ForegroundColor Green
Write-Host "If it still shows the TAP error, try:" -ForegroundColor Yellow
Write-Host "  1. Open Device Manager (devmgmt.msc)" -ForegroundColor White
Write-Host "  2. Expand Network adapters" -ForegroundColor White
Write-Host "  3. Right-click each extra 'TAP-ProtonVPN' adapter > Disable" -ForegroundColor White
Write-Host "  4. Keep only ONE enabled" -ForegroundColor White
