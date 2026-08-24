# Post-Restart Verification Script
# Run this after restarting your PC to verify the media pipeline fix

Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  Post-Restart Verification" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

$issues = 0

# 1. Check critical services
Write-Host "[1/5] Critical Services:" -ForegroundColor Yellow
$critical = @("BFE","EventLog","EventSystem","SENS","RpcSs","DcomLaunch","BrokerInfrastructure","SystemEventsBroker","TimeBrokerSvc","CDPSvc","WpnService","Audiosrv","AudioEndpointBuilder")
foreach ($s in $critical) {
    $svc = Get-Service -Name $s -ErrorAction SilentlyContinue
    if ($svc -and $svc.Status -eq "Running") {
        Write-Host "  [OK] $s" -ForegroundColor Green
    } elseif ($svc) {
        Write-Host "  [--] $s - $($svc.Status)" -ForegroundColor Yellow
        $issues++
    } else {
        Write-Host "  [FAIL] $s - NOT FOUND" -ForegroundColor Red
        $issues++
    }
}

Write-Host ""

# 2. Check Windhawk
Write-Host "[2/5] Windhawk:" -ForegroundColor Yellow
$wh = Get-Process -Name "windhawk" -ErrorAction SilentlyContinue
if ($wh) {
    Write-Host "  [OK] Windhawk running ($($wh.Count) processes)" -ForegroundColor Green
} else {
    Write-Host "  [!!] Windhawk NOT running - start it!" -ForegroundColor Red
    $issues++
}

Write-Host ""

# 3. Check Spotify
Write-Host "[3/5] Spotify:" -ForegroundColor Yellow
$sp = Get-Process -Name "Spotify" -ErrorAction SilentlyContinue
if ($sp) {
    Write-Host "  [OK] Spotify running" -ForegroundColor Green
    # Check window title for media info
    $titles = $sp | Where-Object { $_.MainWindowTitle -ne "" } | Select-Object MainWindowTitle
    if ($titles) {
        foreach ($t in $titles) {
            Write-Host "  Now playing: $($t.MainWindowTitle)" -ForegroundColor Cyan
        }
    }
} else {
    Write-Host "  [!!] Spotify NOT running - open it and play music!" -ForegroundColor Yellow
}

Write-Host ""

# 4. Check Media Player app
Write-Host "[4/5] Media Player App:" -ForegroundColor Yellow
$zuneMusic = Get-AppxPackage -Name "*ZuneMusic*" -ErrorAction SilentlyContinue
if ($zuneMusic) {
    Write-Host "  [OK] Media Player installed: $($zuneMusic.Version)" -ForegroundColor Green
} else {
    Write-Host "  [!!] Media Player NOT installed" -ForegroundColor Red
    Write-Host "  Install from Microsoft Store: search 'Media Player'" -ForegroundColor Yellow
    $issues++
}

Write-Host ""

# 5. Check background apps
Write-Host "[5/5] Background Apps:" -ForegroundColor Yellow
$baa = Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications" -ErrorAction SilentlyContinue
if ($baa.GlobalUserDisabled -eq 1) {
    Write-Host "  [FAIL] Background apps BLOCKED" -ForegroundColor Red
    $issues++
} else {
    Write-Host "  [OK] Background apps enabled" -ForegroundColor Green
}

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
if ($issues -eq 0) {
    Write-Host "  ALL CHECKS PASSED!" -ForegroundColor Green
    Write-Host "  The Dynamic Island should now detect Spotify." -ForegroundColor Green
    Write-Host "  Play a song and wait 10-15 seconds." -ForegroundColor Green
} else {
    Write-Host "  Found $issues issues" -ForegroundColor Red
    Write-Host "  Some fixes may still be needed." -ForegroundColor Yellow
}
Write-Host "================================================" -ForegroundColor Cyan
