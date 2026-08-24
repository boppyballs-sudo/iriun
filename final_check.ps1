# Final verification after all fixes
Write-Host "`n=== FINAL VERIFICATION ===" -ForegroundColor Cyan

# TAP adapters
Write-Host "`nTAP Adapters:" -ForegroundColor Yellow
$classKey = "HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e972-e325-11ce-bfc1-08002be10318}"
$enabled = 0
$disabled = 0
Get-ChildItem $classKey -ErrorAction SilentlyContinue | ForEach-Object {
    $props = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
    $desc = $props.DriverDesc
    if ($desc -and ($desc -like '*TAP*' -or $desc -like '*ProtonVPN*')) {
        $chars = $props.Characteristics
        if ($chars -band 0x1) {
            $disabled++
            Write-Host "  [DISABLED] $desc" -ForegroundColor Red
        } else {
            $enabled++
            Write-Host "  [ENABLED]  $desc" -ForegroundColor Green
        }
    }
}
Write-Host "`n  Summary: $enabled enabled, $disabled disabled" -ForegroundColor White

# Services
Write-Host "`nVPN Services:" -ForegroundColor Yellow
Get-Service BFE, RasMan, IKEEXT, PolicyAgent, Eaphost, mpssvc, 'ProtonVPN*' | ForEach-Object {
    $color = if ($_.Status -eq 'Running') { "Green" } else { "Yellow" }
    Write-Host "  [$($_.Status)] $($_.Name)" -ForegroundColor $color
}

# ProtonVPN processes
Write-Host "`nProtonVPN Processes:" -ForegroundColor Yellow
Get-Process | Where-Object { $_.ProcessName -like '*ProtonVPN*' -or $_.ProcessName -like '*proton*' } |
    Select-Object ProcessName, Id | Format-Table -AutoSize

Write-Host "`n=== READY ===" -ForegroundColor Cyan
Write-Host "Try connecting to ProtonVPN now." -ForegroundColor Green
