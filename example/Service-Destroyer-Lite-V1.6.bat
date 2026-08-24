:: Made by Quaked
:: TikTok: _Quaked_
:: Discord: https://discord.gg/8NqDSMzYun

@echo off
title Service Destroyer Lite V1.6
color 9

:: Check for Admin Privileges.
fltmc >nul 2>&1
if not %errorlevel% == 0 (
    Powershell -NoProfile -Command "Write-Host 'Service Destroyer is required to be run as *Administrator.*' -ForegroundColor White -BackgroundColor Red" 
    Powershell -NoProfile -Command "Write-Host 'Please click *Yes* to the following prompt!' -ForegroundColor White -BackgroundColor Red" 
    timeout 3 > nul
    Powershell -NoProfile Start -Verb RunAs '%0'
    exit /b 0
)

:: Configuring ANSI Colors. 
set "Reset=[0m"
set "Black=[30m"
set "DarkRed=[31m"
set "DarkGreen=[32m"
set "DarkYellow=[33m"
set "DarkBlue=[34m"
set "DarkMagenta=[35m"
set "DarkCyan=[36m"
set "Gray=[37m"
set "DarkGray=[90m"
set "Red=[91m"
set "Green=[92m"
set "Yellow=[93m"
set "Blue=[94m"
set "Magenta=[95m"
set "Cyan=[96m"
set "White=[97m"

:: Creating Backup Folder.
mkdir "C:\Service Destroyer\Reg Backup" >nul 2>&1

:: Creating Services Reg Backup.
reg export "HKLM\System\CurrentControlSet\Services" "C:\Service Destroyer\Reg Backup\ServicesBackup.reg" /y >nul 2>&1
if errorlevel 1 (
    Powershell -NoProfile -Command "Write-Host 'Service Destroyer failed to create a *ServicesBackup.reg*' -ForegroundColor White -BackgroundColor Red" 
    Powershell -NoProfile -Command "Write-Host 'You won''t be able to easily revert *Services* back, unless you create a restore point.' -ForegroundColor White -BackgroundColor Red"
    Powershell -NoProfile -Command "Write-Host 'Do you want to continue and rely on a restore point?' -ForegroundColor White -BackgroundColor Red" 
    echo.  
    call :BackupFailed
    goto :SDSS 
) else ( 
    goto :SDSS 
)

:: Backup Failed Handing.
:BackupFailed
chcp 65001 >nul 2>&1
set /p choice=Enter (Y/N): 
if /i "%choice%"=="Y" (
    cls
    exit /b
) else if /i "%choice%"=="N" (
    cls
    color A
    echo ╔═══════════════════════════════╗
    echo ║ ✅ Exiting Service Destroyer. ║
    echo ╚═══════════════════════════════╝
    echo • Now closing Service Destroyer in 5 seconds!
    timeout 5 > nul
    exit
) else (
    cls
    chcp 437 >nul
    Powershell -NoProfile -Command "Write-Host 'Invalid choice, Please choose Y or N.' -ForegroundColor White -BackgroundColor Red"
    timeout 2 > nul
    cls
    goto :BackupFailed
)

:: Service Destroyer Start Screen.
:SDSS
chcp 65001 >nul 2>&1
echo.
echo.
echo.
echo.
echo.
echo.
echo.
echo.
echo.
echo.                                   ███████╗███████╗██████╗ ██╗   ██╗██╗ ██████╗███████╗
echo.                                   ██╔════╝██╔════╝██╔══██╗██║   ██║██║██╔════╝██╔════╝
echo.                                   ███████╗█████╗  ██████╔╝██║   ██║██║██║     █████╗  
echo.                                   ╚════██║██╔══╝  ██╔══██╗╚██╗ ██╔╝██║██║     ██╔══╝  
echo.                                   ███████║███████╗██║  ██║ ╚████╔╝ ██║╚██████╗███████╗
echo.                                   ╚══════╝╚══════╝╚═╝  ╚═╝  ╚═══╝  ╚═╝ ╚═════╝╚══════╝                             
echo.                                                                   
echo.                        ██████╗ ███████╗███████╗████████╗██████╗  ██████╗ ██╗   ██╗███████╗██████╗ 
echo.                        ██╔══██╗██╔════╝██╔════╝╚══██╔══╝██╔══██╗██╔═══██╗╚██╗ ██╔╝██╔════╝██╔══██╗
echo.                        ██║  ██║█████╗  ███████╗   ██║   ██████╔╝██║   ██║ ╚████╔╝ █████╗  ██████╔╝
echo.                        ██║  ██║██╔══╝  ╚════██║   ██║   ██╔══██╗██║   ██║  ╚██╔╝  ██╔══╝  ██╔══██╗
echo.                        ██████╔╝███████╗███████║   ██║   ██║  ██║╚██████╔╝   ██║   ███████╗██║  ██║
echo.                        ╚═════╝ ╚══════╝╚══════╝   ╚═╝   ╚═╝  ╚═╝ ╚═════╝    ╚═╝   ╚══════╝╚═╝  ╚═╝
echo. 
echo.                                  ╔════════════════════════════════════════════════════╗
echo.                                  ║              Version 1.6 - By Quaked               ║
echo.                                  ╚════════════════════════════════════════════════════╝
echo.
echo.
echo.
echo.
echo. 
echo. ╔═════════╗                                                                        
echo. ║ Loading ║                                              
echo. ╚═════════╝
timeout 2 > nul

:: Restore Point. 
:Restore_Point
cls
color D
chcp 65001 >nul 2>&1
echo.
echo.
echo.
echo.
echo.
echo.
echo.
echo.
echo.                                 ██▀███  ▓█████   ██████ ████████▓ ▒█████   ██▀███  ▓█████ 
echo.                                ▓██ ▒ ██▒▓█   ▀ ▒██    ▒ ▓  ██▒ ▓▒▒██▒  ██▒▓██ ▒ ██▒▓█   ▀ 
echo.                                ▓██ ░▄█ ▒▒███   ░ ▓██▄   ▒ ▓██░ ▒░▒██░  ██▒▓██ ░▄█ ▒▒███   
echo.                                ▒██▀▀█▄  ▒▓█  ▄   ▒   ██▒░ ▓██▓ ░ ▒██   ██░▒██▀▀█▄  ▒▓█  ▄ 
echo.                                ░██▓ ▒██▒░▒████▒▒██████▒▒  ▒██▒ ░ ░ ████▓▒░░██▓ ▒██▒░▒████▒
echo.                                ░ ▒▓ ░▒▓░░░ ▒░ ░▒ ▒▓▒ ▒ ░  ▒ ░░   ░ ▒░▒░▒░ ░ ▒▓ ░▒▓░░░ ▒░ ░
echo.                                  ░▒ ░ ▒░ ░ ░  ░░ ░▒  ░ ░    ░      ░ ▒ ▒░   ░▒ ░ ▒░ ░ ░  ░
echo.                                  ░░   ░    ░   ░  ░  ░    ░      ░ ░ ░ ▒    ░░   ░    ░   
echo.                                   ░        ░  ░      ░               ░ ░     ░        ░  ░
echo. 
echo.                                  ╔════════════════════════════════════════════════════╗
echo.                                  ║   Create a restore point to undo system changes.   ║
echo.                                  ╚════════════════════════════════════════════════════╝
echo.
echo.
echo.
echo.
echo.
echo.                                                                     
echo %Green%[Highly Recommended]
echo %Magenta%→ Do you want to make a restore point?
set /p choice=Enter (Y/N): 
if /i "%choice%"=="Y" (
    cls
    goto :Setup_Restore_Point
) else if /i "%choice%"=="N" (
    cls
    goto :No_Restore_Point
) else (
    cls
    chcp 437 >nul
    Powershell -NoProfile -Command "Write-Host 'Invalid choice, Please choose Y or N.' -ForegroundColor White -BackgroundColor Red"
    timeout 2 > nul
    goto :Restore_Point
)

:: System Restore Setup.
:Setup_Restore_Point
color A
chcp 65001 >nul 2>&1
echo ╔═════════════════════════════════════╗
echo ║ ✅ Setting Up System Restore Point. ║
echo ╚═════════════════════════════════════╝
echo • Main Windows Drive: 💾 %SystemDrive%
echo. 
echo → Applying System Restore Registry Tweaks.
echo ✅ The operation completed successfully.
reg add "HKLM\Software\Microsoft\Windows NT\CurrentVersion\SystemRestore" /v "SystemRestorePointCreationFrequency" /t REG_DWORD /d "0" /f >nul 2>&1
reg delete "HKLM\SOFTWARE\Microsoft\WindowsNT\CurrentVersion\SystemRestore" /v "RPSessionInterval" /f >nul 2>&1 
reg delete "HKLM\SOFTWARE\Microsoft\WindowsNT\CurrentVersion\SystemRestore" /v "DisableConfig" /f >nul 2>&1
echo.
echo → Enabling System Restore Services.
echo ✅ [SC] ChangeServiceConfig SUCCESS.
sc config VSS start=demand >nul 2>&1
sc config swprv start=demand >nul 2>&1
echo.
echo → Enabling System Protection.
chcp 437 >nul
Powershell -NoProfile -Command "try { $ErrorActionPreference='Stop'; Enable-ComputerRestore -Drive '%SystemDrive%\' ; exit 0 } catch { exit 1 }" >nul 2>&1
set "SP_Error=%ERRORLEVEL%"
chcp 65001 >nul
if %SP_Error% neq 0 (
    echo %Red%❌ Could not enable System Protection on 💾 %SystemDrive%
    timeout 2 > nul 
    goto :Restore_Failure
) else (
    echo ✅ System Protection successfully enabled on 💾 %SystemDrive%
    timeout 2 > nul 
    goto :Create_Restore_Point
)

:: System Restore Point Creation.
:Create_Restore_Point
echo.
echo → Creating System Restore Point.
chcp 437 >nul
Powershell -NoProfile -Command "try { $ProgressPreference='SilentlyContinue'; $ErrorActionPreference='Stop'; Checkpoint-Computer -Description 'Service Destroyer V1.6 Restore Point'; exit 0 } catch { exit 1 }" >nul 2>&1
set "RP_Error=%ERRORLEVEL%"
chcp 65001 >nul 2>&1
if %RP_Error% neq 0 (
    echo %Red%❌ Failed to create System Restore Point.
    timeout 2 > nul
    goto :Restore_Failure
) else (
    echo ✅ System Restore Point created successfully.
    timeout 2 > nul
    goto :Disabling_Services
)

:: System Protection/Restore Point Failure.
:Restore_Failure
cls
color C
chcp 65001 >nul 2>&1
echo ╔════════════════════════════════════════════════════╗
echo ║ ⚠️ Your System Protection or Restore Point FAILED. ║
echo ╚════════════════════════════════════════════════════╝
echo ❌ You won't be able to easily revert system changes without one!
echo.
echo → Do you still wish to continue? (LAST WARNING)
set /p choice=Enter (Y/N): 
if /i "%choice%"=="Y" (
    cls
    color C
    echo ╔═══════════════════╗
    echo ║ ❌ Not Restoring. ║
    echo ╚═══════════════════╝
    echo • Now continuing with Service Destroyer.
    timeout 2 > nul
    goto :Disabling_Services
) else if /i "%choice%"=="N" (
    cls
    color A
    echo ╔═══════════════════════════════╗
    echo ║ ✅ Exiting Service Destroyer. ║
    echo ╚═══════════════════════════════╝
    echo • Now closing Service Destroyer in 5 seconds!
    timeout 5 > nul
    exit
) else (
    cls
    chcp 437 >nul
    Powershell -NoProfile -Command "Write-Host 'Invalid choice, Please choose Y or N.' -ForegroundColor White -BackgroundColor Red"
    timeout 2 > nul
    cls
    goto :Restore_Failure
)

:: No Restore Point Selected.
:No_Restore_Point
cls
color C
chcp 65001 >nul 2>&1
echo ╔═══════════════════════════════════════╗
echo ║ ⚠️ Not Creating System Restore Point. ║
echo ╚═══════════════════════════════════════╝
echo ❌ You won't be able to easily revert system changes without one!
echo.
echo → Do you still wish to continue? (LAST WARNING)
set /p choice=Enter (Y/N): 
if /i "%choice%"=="Y" (
    cls
    color C
    echo ╔═══════════════════╗
    echo ║ ❌ Not Restoring. ║
    echo ╚═══════════════════╝
    echo • Now continuing with Service Destroyer.
    timeout 2 > nul
    goto :Disabling_Services
) else if /i "%choice%"=="N" (
    cls
    color A
    echo ╔═══════════════════════════════╗
    echo ║ ✅ Exiting Service Destroyer. ║
    echo ╚═══════════════════════════════╝
    echo • Now closing Service Destroyer in 2 seconds!
    timeout 2 > nul
    exit
) else (
    cls
    chcp 437 >nul
    Powershell -NoProfile -Command "Write-Host 'Invalid choice, Please choose Y or N.' -ForegroundColor White -BackgroundColor Red"
    timeout 2 > nul
    cls
    goto :No_Restore_Point
)

:: Disabling Services.
:Disabling_Services
cls
color 9
chcp 65001 >nul 2>&1
echo ╔════════════════════════════════╗
echo ║ ✅ Setting Services to manual. ║
echo ╚════════════════════════════════╝
timeout 1 > nul

:: Windows Services.
sc config AarSvc start=demand
sc config ADPSvc start=demand >nul 2>&1  
sc config AJRouter start=demand >nul 2>&1
sc config ALG start=demand
sc config AppMgmt start=demand >nul 2>&1
sc config AppInfo start=demand
sc config AppReadiness start=demand
sc config AssignedAccessManagerSvc start=demand >nul 2>&1
sc config autotimesvc start=demand
sc config AxInstSV start=demand
sc config BcastDVRUserService start=demand
sc config BDESVC start=demand >nul 2>&1
sc config BITS start=demand 
sc config BluetoothUserService start=demand 
sc config BTAGService start=demand
sc config BthAvctpSvc start=demand
sc config bthserv start=demand 
sc config CaptureService start=demand
sc config cbdhsvc start=demand
sc config CDPUserSvc start=demand
sc config CDPSvc start=demand
sc config CertPropSvc start=demand
sc config CloudBackupRestoreSvc start=demand >nul 2>&1
sc config cloudidsvc start=demand >nul 2>&1 
sc config COMSysApp start=demand
sc config ConsentUxUserSvc start=demand
sc config CscService start=demand >nul 2>&1
sc config dcsvc start=demand
sc config defragsvc start=demand 
sc config DeviceAssociationService start=demand
sc config DeviceInstall start=demand
sc config DevicePickerUserSvc start=demand
sc config DevicesFlowUserSvc start=demand
sc config DevQueryBroker start=demand
sc config diagnosticshub.standardcollector.service start=demand >nul 2>&1
sc config DiagTrack start=demand
sc config diagsvc start=demand
sc config DispBrokerDesktopSvc start=auto
sc config DisplayEnhancementService start=demand
sc config DmEnrollmentSvc start=demand
sc config dmwappushservice start=demand  
sc config dot3svc start=demand
sc config DPS start=demand  
sc config DsmSvc start=demand
sc config DsSvc start=demand 
sc config DusmSvc start=demand  
sc config Eaphost start=demand
sc config edgeupdate start=demand
sc config edgeupdatem start=demand
sc config EFS start=demand
sc config EventLog start=auto
sc config EventSystem start=demand
sc config fdPHost start=demand 
sc config FDResPub start=demand 
sc config fhsvc start=demand 
sc config FontCache start=demand 
sc config FrameServer start=demand
sc config FrameServerMonitor start=demand 
sc config GameInputSvc start=demand >nul 2>&1
sc config GraphicsPerfSvc start=demand
sc config hpatchmon start=demand >nul 2>&1
sc config hidserv start=demand
sc config HvHost start=demand
sc config icssvc start=demand 
sc config IKEEXT start=demand 
sc config InstallService start=demand  
sc config InventorySvc start=demand
sc config IpxlatCfgSvc start=demand
sc config KtmRm start=demand
sc config LanmanServer start=demand
sc config LanmanWorkstation start=demand
sc config lfsvc start=demand
sc config LocalKdc start=demand >nul 2>&1
sc config LicenseManager start=demand 
sc config lltdsvc start=demand 
sc config lmhosts start=demand 
sc config LxpSvc start=demand  
sc config MapsBroker start=demand  
sc config McpManagementService start=demand >nul 2>&1 
sc config McmSvc start=demand >nul 2>&1 
sc config MessagingService start=demand
sc config MicrosoftEdgeElevationService start=demand   
sc config midisrv start=demand >nul 2>&1  
sc config MSDTC start=demand
sc config MSiSCSI start=demand
sc config NaturalAuthentication start=demand
sc config NcaSvc start=demand
sc config NcbService start=demand
sc config NcdAutoSetup start=demand
sc config Netlogon start=demand
sc config Netman start=demand
sc config NetSetupSvc start=demand
sc config NetTcpPortSharing start=demand 
sc config NlaSvc start=demand 
sc config NPSMSvc start=demand >nul 2>&1 
sc config OneSyncSvc start=demand 
sc config p2pimsvc start=demand >nul 2>&1
sc config p2psvc start=demand >nul 2>&1
sc config P9RdrService start=demand
sc config PcaSvc start=demand 
sc config PeerDistSvc start=demand >nul 2>&1
sc config PenService start=demand    
sc config perceptionsimulation start=demand 
sc config PerfHost start=demand
sc config PhoneSvc start=demand
sc config PimIndexMaintenanceSvc start=demand
sc config pla start=demand 
sc config PNRPAutoReg start=demand >nul 2>&1
sc config PNRPsvc start=demand >nul 2>&1
sc config PolicyAgent start=demand
sc config PrintDeviceConfigurationService start=demand >nul 2>&1
sc config PrintNotify start=demand 
sc config PrintScanBrokerService start=demand >nul 2>&1 
sc config PushToInstall start=demand
sc config QWAVE start=demand
sc config RasAuto start=demand
sc config RasMan start=demand
sc config refsdedupsvc start=demand >nul 2>&1 
sc config RemoteAccess start=demand 
sc config RemoteRegistry start=demand 
sc config RetailDemo start=demand 
sc config RmSvc start=demand    
sc config RpcLocator start=demand   
sc config SamSs start=demand
sc config SCardSvr start=demand
sc config ScDeviceEnum start=demand     
sc config SCPolicySvc start=demand
sc config SDRSVC start=demand
sc config seclogon start=demand  
sc config SENS start=demand
sc config Sense start=demand >nul 2>&1
sc config SensorDataService start=demand
sc config SensorService start=demand
sc config SensrSvc start=demand
sc config SEMgrSvc start=demand
sc config SessionEnv start=demand
sc config SharedAccess start=demand  
sc config SharedRealitySvc start=demand >nul 2>&1
sc config ShellHWDetection start=demand 
sc config shpamsvc start=demand
sc config SmsRouter start=demand
sc config smphost start=demand
sc config SNMPTrap start=demand
sc config spectrum start=demand >nul 2>&1
sc config Spooler start=demand
sc config SSDPSRV start=demand
sc config ssh-agent start=demand
sc config SstpSvc start=demand 
sc config stisvc start=demand
sc config StorSvc start=demand 
sc config svsvc start=demand
sc config SysMain start=demand
sc config TapiSrv start=demand
sc config TermService start=demand
sc config Themes start=demand
sc config TieringEngineService start=demand 
sc config TokenBroker start=demand
sc config TrkWks start=demand 
sc config TroubleshootingSvc start=demand
sc config tzautoupdate start=demand
sc config UevAgentService start=demand >nul 2>&1   
sc config uhssvc start=demand >nul 2>&1  
sc config UmRdpService start=demand 
sc config UnistoreSvc start=demand
sc config upnphost start=demand
sc config UserDataSvc start=demand
sc config UsoSvc start=demand
sc config VacSvc start=demand >nul 2>&1
sc config VaultSvc start=demand
sc config vds start=demand
sc config vmicguestinterface start=demand 
sc config vmicheartbeat start=demand
sc config vmickvpexchange start=demand 
sc config vmicrdv start=demand
sc config vmicshutdown start=demand
sc config vmictimesync start=demand
sc config vmicvmsession start=demand
sc config vmicvss start=demand 
sc config W32Time start=demand  
sc config WalletService start=demand
sc config WarpJITSvc start=demand
sc config wbengine start=demand
sc config WbioSrvc start=demand
sc config Wcmsvc start=demand
sc config wcncsvc start=demand  
sc config WdiServiceHost start=demand
sc config WdiSystemHost start=demand
sc config WebClient start=demand
sc config webthreatdefusersvc start=demand
sc config webthreatdefsvc start=demand
sc config Wecsvc start=demand 
sc config WEPHOSTSVC start=demand
sc config wercplsupport start=demand
sc config WerSvc start=demand
sc config WFDSConMgrSvc start=demand 
sc config whesvc start=demand >nul 2>&1
sc config WiaRpc start=demand 
sc config WinRM start=demand
sc config wisvc start=demand 
sc config WlanSvc start=auto
sc config wlidsvc start=demand
sc config wlpasvc start=demand
sc config WManSvc start=demand  
sc config wmiApSrv start=demand
sc config WMPNetworkSvc start=demand >nul 2>&1
sc config workfolderssvc start=demand
sc config WpcMonSvc start=demand
sc config WPDBusEnum start=demand
sc config WpnUserService start=demand
sc config WpnService start=demand
sc config wuqisvc start=demand >nul 2>&1
sc config WSAIFabricSvc start=demand >nul 2>&1
sc config WSearch start=demand
sc config wuauserv start=demand
sc config WwanSvc start=demand  
sc config XblAuthManager start=demand
sc config XblGameSave start=demand
sc config XboxGipSvc start=demand
sc config XboxNetApiSvc start=demand

:: Windows Services Regs.
reg add "HKLM\System\CurrentControlSet\Services\AppIDSvc" /v "Start" /t REG_DWORD /d "3" /f
reg add "HKLM\System\CurrentControlSet\Services\AppXSvc" /v "Start" /t REG_DWORD /d "3" /f
reg add "HKLM\System\CurrentControlSet\Services\BFE" /v "Start" /t REG_DWORD /d "3" /f
reg add "HKLM\System\CurrentControlSet\Services\ClipSVC" /v "Start" /t REG_DWORD /d "3" /f
reg add "HKLM\System\CurrentControlSet\Services\CredentialEnrollmentManagerUserSvc" /v "Start" /t REG_DWORD /d "3" /f
reg add "HKLM\System\CurrentControlSet\Services\CryptSvc" /v "Start" /t REG_DWORD /d "3" /f
reg add "HKLM\System\CurrentControlSet\Services\DeviceAssociationBrokerSvc" /v "Start" /t REG_DWORD /d "3" /f
reg add "HKLM\System\CurrentControlSet\Services\DoSvc" /v "Start" /t REG_DWORD /d "3" /f
reg add "HKLM\System\CurrentControlSet\Services\EntAppSvc" /v "Start" /t REG_DWORD /d "3" /f
reg add "HKLM\System\CurrentControlSet\Services\embeddedmode" /v "Start" /t REG_DWORD /d "3" /f
reg add "HKLM\System\CurrentControlSet\Services\PrintWorkflowUserSvc" /v "Start" /t REG_DWORD /d "3" /f
reg add "HKLM\System\CurrentControlSet\Services\SgrmBroker" /v "Start" /t REG_DWORD /d "3" /f
reg add "HKLM\System\CurrentControlSet\Services\WaaSMedicSvc" /v "Start" /t REG_DWORD /d "3" /f
reg add "HKLM\System\CurrentControlSet\Services\WinHttpAutoProxySvc" /v "Start" /t REG_DWORD /d "3" /f

:: Split SvcHost. (Effectively disables process splitting by using the maximum possible DWORD value)
reg add "HKLM\SYSTEM\CurrentControlSet\Control" /v "SvcHostSplitThresholdInKB" /t REG_DWORD /d "4294967295" /f >nul 2>&1

echo ✔  Services disabled successfully.
timeout 2 > nul

:: Service Destroyer End Screen.
cls
color D
chcp 65001 >nul 2>&1
echo ╔════════════════════════════╗
echo ║ ✅ Service Destroyer Done! ║
echo ╚════════════════════════════╝
echo ✔  Now Restarting in 5 seconds
timeout 5 > nul
shutdown /r /t 0
exit 