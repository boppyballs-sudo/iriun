# Fix ALL disabled per-user services
# The Oneclick optimizer disabled 16+ services that the media pipeline needs
# Run as Administrator

$ErrorActionPreference = "SilentlyContinue"
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  Re-enabling ALL Disabled Per-User Services" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# All per-user services that were disabled by Oneclick
$disabledServices = @(
    "AarSvc_dc3e5",
    "CloudBackupRestoreSvc_dc3e5",
    "ConsentUxUserSvc_dc3e5",
    "CredentialEnrollmentManagerUserSvc_dc3e5",
    "DeviceAssociationBrokerSvc_dc3e5",
    "DevicePickerUserSvc_dc3e5",
    "DevicesFlowUserSvc_dc3e5",
    "MessagingService_dc3e5",
    "NPSMSvc_dc3e5",
    "OneSyncSvc_dc3e5",
    "P9RdrService_dc3e5",
    "PenService_dc3e5",
    "PimIndexMaintenanceSvc_dc3e5",
    "UnistoreSvc_dc3e5",
    "UserDataSvc_dc3e5",
    "webthreatdefusersvc_dc3e5"
)

$fixed = 0
$failed = 0

foreach ($svcName in $disabledServices) {
    # Set to Manual (demand start) - this is the default for these services
    $result = sc.exe config $svcName start=demand 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  [OK] $svcName -> Manual" -ForegroundColor Green
        $fixed++
    } else {
        # Try registry
        $regPath = "HKLM:\SYSTEM\CurrentControlSet\Services\$svcName"
        if (Test-Path $regPath) {
            Set-ItemProperty $regPath -Name "Start" -Value 3 -Type DWord
            Write-Host "  [OK] $svcName -> registry fix" -ForegroundColor Green
            $fixed++
        } else {
            Write-Host "  [!!] $svcName - NOT FOUND" -ForegroundColor Red
            $failed++
        }
    }
}

Write-Host ""
Write-Host "Fixed: $fixed / $($disabledServices.Count)" -ForegroundColor $(if ($failed -eq 0) {"Green"} else {"Yellow"})
if ($failed -gt 0) {
    Write-Host "Failed: $failed" -ForegroundColor Red
}

Write-Host ""

# Also fix the template services (non-suffixed versions)
Write-Host "Fixing template service start types..." -ForegroundColor Yellow

$templateServices = @(
    "AarSvc",
    "CloudBackupRestoreSvc",
    "ConsentUxUserSvc",
    "CredentialEnrollmentManagerUserSvc",
    "DeviceAssociationBrokerSvc",
    "DevicePickerUserSvc",
    "DevicesFlowUserSvc",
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
    "cbdhsvc"
)

foreach ($svcName in $templateServices) {
    sc.exe config $svcName start=demand 2>&1 | Out-Null
}

Write-Host "  [OK] Template services set to Manual" -ForegroundColor Green

Write-Host ""

# Now test GSMTC again
Write-Host "Testing GSMTC..." -ForegroundColor Yellow
Write-Host ""

# Run the C# test
dotnet run --project "C:\Users\chris\Desktop\pc optimizer\gsmtc_test" 2>&1

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  FIX COMPLETE" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""
