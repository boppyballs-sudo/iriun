Write-Host "=== Fix Template Service Start Types ===" -ForegroundColor Cyan
Write-Host ""

# The per-user services inherit from template services
# We need to fix the TEMPLATE start types, not just the instances

$templateServices = @(
    "DevicesFlowUserSvc",
    "DeviceAssociationBrokerSvc",
    "ConsentUxUserSvc",
    "AarSvc",
    "CloudBackupRestoreSvc",
    "CredentialEnrollmentManagerUserSvc",
    "DevicePickerUserSvc",
    "MessagingService",
    "NPSMSvc",
    "OneSyncSvc",
    "P9RdrService",
    "PenService",
    "PimIndexMaintenanceSvc",
    "UnistoreSvc",
    "UserDataSvc",
    "webthreatdefusersvc",
    "CDPUserSvc",
    "WpnUserService",
    "cbdhsvc",
    "CaptureService",
    "BluetoothUserService",
    "PrintWorkflowUserSvc",
    "BcastDVRUserService"
)

$fixed = 0

foreach ($svcName in $templateServices) {
    $regPath = "HKLM:\SYSTEM\CurrentControlSet\Services\$svcName"
    if (Test-Path $regPath) {
        $currentStart = (Get-ItemProperty $regPath -Name "Start" -ErrorAction SilentlyContinue).Start
        if ($currentStart -eq 4) {
            # Disabled - change to 3 (Manual/Demand)
            Set-ItemProperty $regPath -Name "Start" -Value 3 -Type DWord
            Write-Host "  [FIXED] ${svcName} - Disabled->Manual" -ForegroundColor Green
            $fixed++
        } elseif ($currentStart -eq 3) {
            Write-Host "  [OK] ${svcName} - already Manual" -ForegroundColor Gray
        } elseif ($currentStart -eq 2) {
            Write-Host "  [OK] ${svcName} - Automatic" -ForegroundColor Gray
        } else {
            Write-Host "  [??] ${svcName} - Start=$currentStart" -ForegroundColor Yellow
        }
    } else {
        Write-Host "  [SKIP] ${svcName} - not found" -ForegroundColor Gray
    }
}

# Also fix the per-user instances
Write-Host ""
Write-Host "Fixing per-user instances..." -ForegroundColor Yellow

$instanceServices = Get-Service -Name "*_dc3e5" -ErrorAction SilentlyContinue
foreach ($svc in $instanceServices) {
    $regPath = "HKLM:\SYSTEM\CurrentControlSet\Services\$($svc.Name)"
    if (Test-Path $regPath) {
        $currentStart = (Get-ItemProperty $regPath -Name "Start" -ErrorAction SilentlyContinue).Start
        if ($currentStart -eq 4) {
            Set-ItemProperty $regPath -Name "Start" -Value 3 -Type DWord
            Write-Host "  [FIXED] $($svc.Name): 4 -> 3" -ForegroundColor Green
            $fixed++
        }
    }
}

Write-Host ""
Write-Host "Fixed $fixed services" -ForegroundColor Green
Write-Host ""

# Restart the services that were disabled
Write-Host "Starting previously disabled services..." -ForegroundColor Yellow

$toStart = @(
    "DevicesFlowUserSvc_dc3e5",
    "DeviceAssociationBrokerSvc_dc3e5",
    "ConsentUxUserSvc_dc3e5",
    "AarSvc_dc3e5",
    "webthreatdefusersvc_dc3e5"
)

foreach ($svcName in $toStart) {
    sc.exe start $svcName 2>&1 | Out-Null
    Start-Sleep -Seconds 1
    $svc = Get-Service -Name $svcName -ErrorAction SilentlyContinue
    if ($svc) {
        Write-Host "  $svcName : $($svc.Status)" -ForegroundColor $(if ($svc.Status -eq "Running") {"Green"} else {"Yellow"})
    }
}

Write-Host ""

# Test GSMTC
Write-Host "Testing GSMTC..." -ForegroundColor Yellow
dotnet run --project "C:\Users\chris\Desktop\pc optimizer\gsmtc_test" 2>&1

Write-Host ""
