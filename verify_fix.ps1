Write-Host "=== Verify Service Fix ===" -ForegroundColor Cyan
Write-Host ""

# Check the key services
$keyServices = @(
    "DevicesFlowUserSvc",
    "DeviceAssociationBrokerSvc",
    "ConsentUxUserSvc",
    "AarSvc",
    "DevicesFlowUserSvc_dc3e5",
    "DeviceAssociationBrokerSvc_dc3e5",
    "ConsentUxUserSvc_dc3e5",
    "AarSvc_dc3e5"
)

Write-Host "Service Start Types:" -ForegroundColor Yellow
foreach ($s in $keyServices) {
    $regPath = "HKLM:\SYSTEM\CurrentControlSet\Services\$s"
    if (Test-Path $regPath) {
        $start = (Get-ItemProperty $regPath -Name "Start" -ErrorAction SilentlyContinue).Start
        $color = if ($start -eq 4) {"Red"} elseif ($start -eq 3) {"Green"} elseif ($start -eq 2) {"Green"} else {"Yellow"}
        $type = switch ($start) { 2 {"Automatic"} 3 {"Manual"} 4 {"Disabled"} default {"$start"} }
        Write-Host "  $s : $type ($start)" -ForegroundColor $color
    }
}

Write-Host ""

# Try to start the services
Write-Host "Starting services..." -ForegroundColor Yellow
$toStart = @("DevicesFlowUserSvc_dc3e5","DeviceAssociationBrokerSvc_dc3e5","ConsentUxUserSvc_dc3e5","AarSvc_dc3e5")
foreach ($s in $toStart) {
    sc.exe start $s 2>&1 | Out-Null
    Start-Sleep -Seconds 1
    $svc = Get-Service -Name $s -ErrorAction SilentlyContinue
    if ($svc) {
        Write-Host "  $s : $($svc.Status)" -ForegroundColor $(if ($svc.Status -eq "Running") {"Green"} else {"Yellow"})
    }
}

Write-Host ""

# Test GSMTC
Write-Host "Testing GSMTC..." -ForegroundColor Yellow
dotnet run --project "C:\Users\chris\Desktop\pc optimizer\gsmtc_test" 2>&1

Write-Host ""
