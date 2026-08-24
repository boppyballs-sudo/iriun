Write-Host "=== Starting Key Services for GSMTC ===" -ForegroundColor Cyan
Write-Host ""

# Key services that GSMTC needs
$keyServices = @(
    "DevicesFlowUserSvc_dc3e5",
    "DeviceAssociationBrokerSvc_dc3e5",
    "CDPUserSvc_dc3e5",
    "WpnUserService_dc3e5",
    "cbdhsvc_dc3e5",
    "ConsentUxUserSvc_dc3e5",
    "AarSvc_dc3e5",
    "webthreatdefusersvc_dc3e5",
    "UdkUserSvc_dc3e5"
)

foreach ($svcName in $keyServices) {
    Write-Host "Starting $svcName..." -ForegroundColor Yellow
    $result = sc.exe start $svcName 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  [OK] Started" -ForegroundColor Green
    } else {
        Write-Host "  Result: $result" -ForegroundColor Gray
        
        # Try alternative start
        Start-Service -Name $svcName -ErrorAction SilentlyContinue
        $svc = Get-Service -Name $svcName -ErrorAction SilentlyContinue
        if ($svc) {
            Write-Host "  Status: $($svc.Status)" -ForegroundColor $(if ($svc.Status -eq "Running") {"Green"} else {"Yellow"})
        }
    }
}

Write-Host ""

# Also start the parent services
Write-Host "Starting parent services..." -ForegroundColor Yellow
$parentServices = @(
    "CDPSvc",
    "BrokerInfrastructure",
    "SystemEventsBroker",
    "TimeBrokerSvc",
    "DcomLaunch",
    "RpcSs",
    "EventSystem",
    "SENS"
)

foreach ($svcName in $parentServices) {
    $svc = Get-Service -Name $svcName -ErrorAction SilentlyContinue
    if ($svc -and $svc.Status -ne "Running") {
        Start-Service -Name $svcName -ErrorAction SilentlyContinue
        Write-Host "  Started $svcName" -ForegroundColor Green
    }
}

Write-Host ""

# Test GSMTC again
Write-Host "Testing GSMTC..." -ForegroundColor Yellow
dotnet run --project "C:\Users\chris\Desktop\pc optimizer\gsmtc_test" 2>&1

Write-Host ""
