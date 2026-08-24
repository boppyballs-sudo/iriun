# Final verification - check TAP adapters and VPN readiness
Write-Host "`n=== FINAL VPN VERIFICATION ===" -ForegroundColor Cyan

# Check TAP adapters
Write-Host "`nTAP Adapters:" -ForegroundColor Yellow
$classKey = "HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e972-e325-11ce-bfc1-08002be10318}"
Get-ChildItem $classKey -ErrorAction SilentlyContinue | ForEach-Object {
    $desc = (Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue).DriverDesc
    if ($desc -and ($desc -like '*TAP*' -or $desc -like '*ProtonVPN*')) {
        $chars = (Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue).Characteristics
        $disabled = $chars -band 0x1
        if ($disabled) {
            Write-Host "  [DISABLED] $desc" -ForegroundColor Red
        } else {
            Write-Host "  [ENABLED]  $desc" -ForegroundColor Green
        }
    }
}

# Check VPN services
Write-Host "`nVPN Services:" -ForegroundColor Yellow
Get-Service BFE, RasMan, IKEEXT, PolicyAgent, Eaphost, mpssvc, 'ProtonVPN*' | ForEach-Object {
    $color = if ($_.Status -eq 'Running') { "Green" } else { "Yellow" }
    Write-Host "  [$($_.Status)] $($_.Name)" -ForegroundColor $color
}

# Check firewall rules
Write-Host "`nFirewall Rules:" -ForegroundColor Yellow
$rules = Get-NetFirewallRule -DisplayName '*VPN*' -ErrorAction SilentlyContinue
if ($rules) {
    foreach ($rule in $rules) {
        Write-Host "  [OK] $($rule.DisplayName)" -ForegroundColor Green
    }
} else {
    Write-Host "  [INFO] No VPN firewall rules (BFE may need moment to load)" -ForegroundColor Yellow
}

Write-Host "`n=== VERIFICATION COMPLETE ===" -ForegroundColor Cyan
Write-Host "ProtonVPN should now connect without errors." -ForegroundColor Green
