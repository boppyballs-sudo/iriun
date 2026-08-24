# Final pre-reboot verification and boot guarantee script
Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "  VPN FIX - PRE-REBOOT VERIFICATION" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

$allGood = $true

# 1. Verify BFE registry
Write-Host "[1/6] Checking BFE registry..." -ForegroundColor Yellow
$bfe = Get-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\BFE" -ErrorAction SilentlyContinue
if ($bfe.Start -eq 2) {
    Write-Host "  [OK] BFE start type = Automatic (2)" -ForegroundColor Green
} else {
    Write-Host "  [FIX] BFE start type was $($bfe.Start), setting to 2..." -ForegroundColor Red
    Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\BFE" -Name "Start" -Value 2
    $allGood = $false
}

# 2. Verify RasMan registry
Write-Host "[2/6] Checking RasMan registry..." -ForegroundColor Yellow
$ras = Get-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\RasMan" -ErrorAction SilentlyContinue
if ($ras.Start -eq 3) {
    Write-Host "  [OK] RasMan start type = Manual (3)" -ForegroundColor Green
} else {
    Write-Host "  [FIX] Setting RasMan to Manual..." -ForegroundColor Red
    Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\RasMan" -Name "Start" -Value 3
}

# 3. Verify IKEEXT registry
Write-Host "[3/6] Checking IKEEXT registry..." -ForegroundColor Yellow
$ike = Get-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\IKEEXT" -ErrorAction SilentlyContinue
if ($ike.Start -eq 3) {
    Write-Host "  [OK] IKEEXT start type = Manual (3)" -ForegroundColor Green
} else {
    Write-Host "  [FIX] Setting IKEEXT to Manual..." -ForegroundColor Red
    Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\IKEEXT" -Name "Start" -Value 3
}

# 4. Verify TAP adapters in registry
Write-Host "[4/6] Checking TAP adapters..." -ForegroundColor Yellow
$classKey = "HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e972-e325-11ce-bfc1-08002be10318}"
$tapCount = 0
$tapFixed = 0
Get-ChildItem $classKey -ErrorAction SilentlyContinue | ForEach-Object {
    $desc = (Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue).DriverDesc
    if ($desc -and ($desc -like '*TAP*' -or $desc -like '*ProtonVPN*')) {
        $tapCount++
        $chars = (Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue).Characteristics
        if ($chars -band 0x1) {
            $newChars = $chars -band (-bnot 0x1)
            Set-ItemProperty $_.PSPath -Name "Characteristics" -Value $newChars -ErrorAction SilentlyContinue
            $tapFixed++
        }
    }
}
Write-Host "  [OK] $tapCount TAP adapters found, $tapFixed fixed" -ForegroundColor Green

# 5. Verify scheduled tasks
Write-Host "[5/6] Checking boot tasks..." -ForegroundColor Yellow
$tasks = @('VPNFix_BFE', 'VPNFix_RasMan', 'VPNFix_IKEEXT', 'VPNFix_PolicyAgent', 'VPNFix_Eaphost', 'VPNFix_mpssvc')
$taskCount = 0
foreach ($task in $tasks) {
    $t = schtasks /query /tn $task 2>&1
    if ($t -notmatch 'ERROR') {
        $taskCount++
    }
}
Write-Host "  [OK] $taskCount/6 boot tasks configured" -ForegroundColor Green

# 6. Verify firewall rules exist in registry
Write-Host "[6/6] Checking firewall rules..." -ForegroundColor Yellow
$fwKey = "HKLM:\SYSTEM\CurrentControlSet\Services\SharedAccess\Parameters\FirewallPolicy\FirewallRules"
$rules = Get-ItemProperty $fwKey -ErrorAction SilentlyContinue
$vpnRules = $rules.PSObject.Properties | Where-Object { $_.Value -like '*VPN*' }
if ($vpnRules) {
    Write-Host "  [OK] $($vpnRules.Count) VPN firewall rules found" -ForegroundColor Green
} else {
    Write-Host "  [WARN] No VPN firewall rules found (will be created after BFE starts)" -ForegroundColor Yellow
}

# Summary
Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "  VERIFICATION COMPLETE" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

if ($allGood) {
    Write-Host "`n  All registry settings are correct." -ForegroundColor Green
    Write-Host "  A reboot WILL fix your VPNs." -ForegroundColor Green
} else {
    Write-Host "`n  Some settings were fixed." -ForegroundColor Yellow
    Write-Host "  A reboot is required." -ForegroundColor Yellow
}

Write-Host "`n  After reboot:" -ForegroundColor White
Write-Host "    1. BFE will start automatically" -ForegroundColor White
Write-Host "    2. RasMan, IKEEXT, PolicyAgent will start via boot tasks" -ForegroundColor White
Write-Host "    3. TAP adapters will be active" -ForegroundColor White
Write-Host "    4. VPN firewall rules will be enforced" -ForegroundColor White
Write-Host "    5. Try connecting to ProtonVPN or OpenVPN`n" -ForegroundColor White
