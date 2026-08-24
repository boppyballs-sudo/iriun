@echo off
:: Self-elevating admin script to fix disabled services
fltmc >nul 2>&1
if not %errorlevel% == 0 (
    Powershell -NoProfile -Command "Write-Host 'Elevating to Administrator...' -ForegroundColor Yellow"
    Powershell -NoProfile -Command "Start-Verb RunAs '%0'"
    exit /b 0
)

echo ========================================================
echo   Fixing ALL Disabled Services (Admin)
echo ========================================================
echo.

echo [1] Fixing template service start types via registry...
echo.

:: Use reg.exe to modify the Start values (4=Disabled -> 3=Manual)
for %%S in (
    DevicesFlowUserSvc
    DeviceAssociationBrokerSvc
    ConsentUxUserSvc
    AarSvc
    CloudBackupRestoreSvc
    CredentialEnrollmentManagerUserSvc
    DevicePickerUserSvc
    MessagingService
    NPSMSvc
    OneSyncSvc
    P9RdrService
    PenService
    PimIndexMaintenanceSvc
    UnistoreSvc
    UserDataSvc
    webthreatdefusersvc
) do (
    reg add "HKLM\SYSTEM\CurrentControlSet\Services\%%S" /v Start /t REG_DWORD /d 3 /f >nul 2>&1
    if %errorlevel% == 0 (
        echo   [OK] %%S - Changed to Manual
    ) else (
        echo   [!!] %%S - Failed
    )
)

echo.
echo [2] Fixing per-user instance start types...
echo.

:: Fix the per-user instances too
for %%S in (
    DevicesFlowUserSvc_dc3e5
    DeviceAssociationBrokerSvc_dc3e5
    ConsentUxUserSvc_dc3e5
    AarSvc_dc3e5
    CloudBackupRestoreSvc_dc3e5
    CredentialEnrollmentManagerUserSvc_dc3e5
    DevicePickerUserSvc_dc3e5
    MessagingService_dc3e5
    NPSMSvc_dc3e5
    OneSyncSvc_dc3e5
    P9RdrService_dc3e5
    PenService_dc3e5
    PimIndexMaintenanceSvc_dc3e5
    UnistoreSvc_dc3e5
    UserDataSvc_dc3e5
    webthreatdefusersvc_dc3e5
) do (
    reg add "HKLM\SYSTEM\CurrentControlSet\Services\%%S" /v Start /t REG_DWORD /d 3 /f >nul 2>&1
    if %errorlevel% == 0 (
        echo   [OK] %%S - Changed to Manual
    ) else (
        echo   [!!] %%S - Failed
    )
)

echo.
echo [3] Starting key services...
echo.

:: Start the per-user services
for %%S in (
    DevicesFlowUserSvc_dc3e5
    DeviceAssociationBrokerSvc_dc3e5
    ConsentUxUserSvc_dc3e5
    AarSvc_dc3e5
) do (
    sc start %%S >nul 2>&1
    timeout /t 1 >nul
)

echo.
echo ========================================================
echo   DONE - RESTART YOUR PC NOW
echo ========================================================
echo.
echo After restart:
echo   1. Open Spotify and play a song
echo   2. The Dynamic Island should detect it
echo.
pause
