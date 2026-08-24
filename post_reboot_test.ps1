Write-Host "=== POST-REBOOT GSMTC TEST ===" -ForegroundColor Cyan
Write-Host ""

# 1. Check services
Write-Host "[1] Per-User Services:" -ForegroundColor Yellow
$services = @(
    "DevicesFlowUserSvc_dc3e5",
    "DeviceAssociationBrokerSvc_dc3e5",
    "ConsentUxUserSvc_dc3e5",
    "AarSvc_dc3e5",
    "CDPUserSvc_dc3e5",
    "WpnUserService_dc3e5",
    "cbdhsvc_dc3e5"
)

foreach ($s in $services) {
    $svc = Get-Service -Name $s -ErrorAction SilentlyContinue
    if ($svc) {
        $color = if ($svc.Status -eq "Running") {"Green"} else {"Yellow"}
        Write-Host "  $s : $($svc.Status)" -ForegroundColor $color
    } else {
        Write-Host "  $s : NOT FOUND" -ForegroundColor Red
    }
}

Write-Host ""

# 2. Check Spotify
Write-Host "[2] Spotify:" -ForegroundColor Yellow
$sp = Get-Process -Name "Spotify" -ErrorAction SilentlyContinue
if ($sp) {
    Write-Host "  Running ($($sp.Count) processes)" -ForegroundColor Green
    $titles = $sp | Where-Object { $_.MainWindowTitle -ne "" }
    foreach ($t in $titles) {
        Write-Host "  Playing: $($t.MainWindowTitle)" -ForegroundColor Cyan
    }
} else {
    Write-Host "  NOT running - open Spotify and play music!" -ForegroundColor Yellow
}

Write-Host ""

# 3. Test GSMTC
Write-Host "[3] GSMTC Test:" -ForegroundColor Yellow
dotnet run --project "C:\Users\chris\Desktop\pc optimizer\gsmtc_test" 2>&1

Write-Host ""
