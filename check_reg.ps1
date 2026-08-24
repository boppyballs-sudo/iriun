Write-Host "=== Check Service Registry ===" -ForegroundColor Cyan
$svcs = @(
    "DevicesFlowUserSvc",
    "DeviceAssociationBrokerSvc", 
    "ConsentUxUserSvc",
    "AarSvc",
    "DevicesFlowUserSvc_dc3e5",
    "DeviceAssociationBrokerSvc_dc3e5",
    "ConsentUxUserSvc_dc3e5",
    "AarSvc_dc3e5"
)
foreach ($s in $svcs) {
    $reg = "HKLM:\SYSTEM\CurrentControlSet\Services\$s"
    if (Test-Path $reg) {
        $start = (Get-ItemProperty $reg -Name "Start" -ErrorAction SilentlyContinue).Start
        $type = switch ($start) { 2 {"Auto"} 3 {"Manual"} 4 {"Disabled"} default {"$start"} }
        $color = if ($start -eq 4) {"Red"} else {"Green"}
        Write-Host "  $s : $type ($start)" -ForegroundColor $color
    }
}

# Test GSMTC
Write-Host ""
Write-Host "Testing GSMTC..." -ForegroundColor Yellow
dotnet run --project "C:\Users\chris\Desktop\pc optimizer\gsmtc_test" 2>&1
