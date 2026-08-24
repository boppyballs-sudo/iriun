# Quick status check after Windhawk restart
Write-Host "=== Post-Restart Status ===" -ForegroundColor Cyan
Write-Host ""

# Check zombie services
Write-Host "Per-User Services:" -ForegroundColor Yellow
$zombies = @("CDPUserSvc", "cbdhsvc", "WpnUserService", "PimIndexMaintenanceSvc", "OneSyncSvc")
foreach ($name in $zombies) {
    $query = sc.exe query $name 2>&1 | Out-String
    if ($query -match "1077") {
        Write-Host "  [!!] $name - STILL zombie (1077)" -ForegroundColor Red
    } elseif ($query -match "RUNNING") {
        Write-Host "  [OK] $name - RUNNING" -ForegroundColor Green
    } elseif ($query -match "STOPPED") {
        Write-Host "  [OK] $name - Stopped (OK)" -ForegroundColor Green
    } else {
        Write-Host "  [??] $name - $query" -ForegroundColor Gray
    }
}

Write-Host ""
Write-Host "Spotify:" -ForegroundColor Yellow
$spotify = Get-Process -Name "Spotify" -ErrorAction SilentlyContinue
if ($spotify) {
    Write-Host "  Running ($($spotify.Count) processes)" -ForegroundColor Green
} else {
    Write-Host "  Not running - start it and play music" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Windhawk:" -ForegroundColor Yellow
$wh = Get-Process -Name "windhawk" -ErrorAction SilentlyContinue
if ($wh) {
    Write-Host "  Running ($($wh.Count) processes)" -ForegroundColor Green
} else {
    Write-Host "  Not running" -ForegroundColor Red
}
