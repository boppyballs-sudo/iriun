# NUCLEAR FIX - Re-enable ALL services disabled by Process Destroyer
# Run as Administrator
$ErrorActionPreference = "SilentlyContinue"

Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  NUCLEAR FIX - Restoring ALL Disabled Services" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# ALL services that need to be re-enabled (from Process Destroyer + Oneclick)
$allServices = @(
    # Critical system services
    @{Name="BFE"; Start="auto"},
    @{Name="EventLog"; Start="auto"},
    @{Name="EventSystem"; Start="auto"},
    @{Name="SENS"; Start="auto"},
    @{Name="Schedule"; Start="auto"},
    @{Name="CryptSvc"; Start="auto"},
    @{Name="RpcSs"; Start="auto"},
    @{Name="DcomLaunch"; Start="auto"},
    @{Name="PlugPlay"; Start="auto"},
    @{Name="BrokerInfrastructure"; Start="auto"},
    @{Name="Power"; Start="auto"},
    @{Name="LSM"; Start="auto"},
    @{Name="SamSs"; Start="auto"},
    @{Name="SystemEventsBroker"; Start="auto"},
    @{Name="TimeBrokerSvc"; Start="auto"},
    
    # Microsoft Store services
    @{Name="InstallService"; Start="demand"},
    @{Name="ClipSVC"; Start="demand"},
    @{Name="AppXSvc"; Start="demand"},
    @{Name="AppReadiness"; Start="demand"},
    @{Name="TokenBroker"; Start="demand"},
    @{Name="StorSvc"; Start="auto"},
    
    # Windows Update services
    @{Name="wuauserv"; Start="demand"},
    @{Name="UsoSvc"; Start="auto"},
    @{Name="WaaSMedicSvc"; Start="demand"},
    @{Name="DoSvc"; Start="auto"},
    @{Name="BITS"; Start="demand"},
    
    # Network services
    @{Name="NlaSvc"; Start="auto"},
    @{Name="Netman"; Start="auto"},
    @{Name="WlanSvc"; Start="auto"},
    @{Name="Wcmsvc"; Start="auto"},
    @{Name="WwanSvc"; Start="auto"},
    @{Name="NcbService"; Start="auto"},
    @{Name="Dnscache"; Start="auto"},
    @{Name="Dhcp"; Start="auto"},
    @{Name="LanmanWorkstation"; Start="auto"},
    @{Name="LanmanServer"; Start="auto"},
    @{Name="lmhosts"; Start="auto"},
    @{Name="NcdAutoSetup"; Start="demand"},
    @{Name="Netlogon"; Start="demand"},
    @{Name="NetSetupSvc"; Start="demand"},
    @{Name="RasAuto"; Start="demand"},
    @{Name="RasMan"; Start="demand"},
    @{Name="RmSvc"; Start="auto"},
    @{Name="wcncsvc"; Start="demand"},
    @{Name="SSDPSRV"; Start="demand"},
    @{Name="upnphost"; Start="demand"},
    @{Name="WinHttpAutoProxySvc"; Start="demand"},
    @{Name="WebClient"; Start="demand"},
    
    # Security services
    @{Name="SecurityHealthService"; Start="auto"},
    @{Name="wscsvc"; Start="auto"},
    @{Name="WinDefend"; Start="auto"},
    @{Name="WdNisSvc"; Start="demand"},
    @{Name="Sense"; Start="demand"},
    @{Name="AppIDSvc"; Start="demand"},
    @{Name="Keyiso"; Start="demand"},
    @{Name="VaultSvc"; Start="demand"},
    @{Name="seclogon"; Start="demand"},
    @{Name="SCardSvr"; Start="demand"},
    @{Name="ScDeviceEnum"; Start="demand"},
    @{Name="SCPolicySvc"; Start="demand"},
    
    # Media services
    @{Name="WMPNetworkSvc"; Start="demand"},
    @{Name="stisvc"; Start="auto"},
    @{Name="FrameServer"; Start="demand"},
    @{Name="FrameServerMonitor"; Start="demand"},
    @{Name="WiaRpc"; Start="demand"},
    @{Name="midisrv"; Start="demand"},
    @{Name="perceptionsimulation"; Start="demand"},
    
    # Bluetooth services
    @{Name="BluetoothUserService"; Start="demand"},
    @{Name="BTAGService"; Start="demand"},
    @{Name="BthAvctpSvc"; Start="demand"},
    @{Name="bthserv"; Start="demand"},
    
    # Clipboard/Snipping
    @{Name="cbdhsvc"; Start="demand"},
    @{Name="CaptureService"; Start="demand"},
    
    # Push notifications
    @{Name="WpnService"; Start="auto"},
    @{Name="WpnUserService"; Start="demand"},
    
    # Scheduled tasks / diagnostics
    @{Name="Schedule"; Start="auto"},
    @{Name="DPS"; Start="auto"},
    @{Name="WdiServiceHost"; Start="demand"},
    @{Name="WdiSystemHost"; Start="demand"},
    @{Name="diagsvc"; Start="demand"},
    @{Name="DiagTrack"; Start="auto"},
    @{Name="TroubleshootingSvc"; Start="demand"},
    @{Name="WerSvc"; Start="demand"},
    @{Name="wercplsupport"; Start="demand"},
    
    # Display/Graphics
    @{Name="DisplayEnhancementService"; Start="demand"},
    @{Name="GraphicsPerfSvc"; Start="demand"},
    @{Name="Themes"; Start="auto"},
    @{Name="FontCache"; Start="auto"},
    
    # Biometric
    @{Name="WbioSrvc"; Start="demand"},
    
    # Xbox
    @{Name="XblAuthManager"; Start="demand"},
    @{Name="XblGameSave"; Start="demand"},
    @{Name="XboxGipSvc"; Start="demand"},
    @{Name="XboxNetApiSvc"; Start="demand"},
    @{Name="BcastDVRUserService"; Start="demand"},
    @{Name="GameInputSvc"; Start="demand"},
    
    # BitLocker
    @{Name="BDESVC"; Start="demand"},
    @{Name="SDRSVC"; Start="demand"},
    @{Name="wbengine"; Start="demand"},
    
    # Print
    @{Name="Spooler"; Start="auto"},
    @{Name="PrintNotify"; Start="demand"},
    @{Name="PrintDeviceConfigurationService"; Start="demand"},
    @{Name="PrintScanBrokerService"; Start="demand"},
    @{Name="PrintWorkflowUserSvc"; Start="demand"},
    
    # Fax
    @{Name="TapiSrv"; Start="demand"},
    @{Name="PhoneSvc"; Start="demand"},
    
    # Remote
    @{Name="TermService"; Start="demand"},
    @{Name="SessionEnv"; Start="demand"},
    @{Name="UmRdpService"; Start="demand"},
    @{Name="RemoteAccess"; Start="demand"},
    @{Name="RemoteRegistry"; Start="demand"},
    
    # Storage
    @{Name="defragsvc"; Start="demand"},
    @{Name="vds"; Start="demand"},
    @{Name="SDRSVC"; Start="demand"},
    
    # Misc system
    @{Name="COMSysApp"; Start="demand"},
    @{Name="MSDTC"; Start="demand"},
    @{Name="MSiSCSI"; Start="demand"},
    @{Name="RpcLocator"; Start="demand"},
    @{Name="svsvc"; Start="demand"},
    @{Name="TieringEngineService"; Start="demand"},
    @{Name="TrkWks"; Start="demand"},
    @{Name="WalletService"; Start="demand"},
    @{Name="WarpJITSvc"; Start="demand"},
    @{Name="whesvc"; Start="demand"},
    @{Name="WinRM"; Start="demand"},
    @{Name="wisvc"; Start="demand"},
    @{Name="WSearch"; Start="auto"},
    @{Name="workfolderssvc"; Start="demand"},
    @{Name="WpcMonSvc"; Start="demand"},
    @{Name="WPDBusEnum"; Start="demand"},
    @{Name="wmiApSrv"; Start="demand"},
    @{Name="WManSvc"; Start="demand"},
    
    # User services
    @{Name="CDPUserSvc"; Start="auto"},
    @{Name="CDPSvc"; Start="auto"},
    @{Name="ConsentUxUserSvc"; Start="demand"},
    @{Name="CredentialEnrollmentManagerUserSvc"; Start="demand"},
    @{Name="DevicePickerUserSvc"; Start="demand"},
    @{Name="DevicesFlowUserSvc"; Start="demand"},
    @{Name="DevQueryBroker"; Start="demand"},
    @{Name="DsSvc"; Start="demand"},
    @{Name="DusmSvc"; Start="demand"},
    @{Name="LxpSvc"; Start="demand"},
    @{Name="McpManagementService"; Start="demand"},
    @{Name="McmSvc"; Start="demand"},
    @{Name="MessagingService"; Start="demand"},
    @{Name="NPSMSvc"; Start="demand"},
    @{Name="OneSyncSvc"; Start="demand"},
    @{Name="P9RdrService"; Start="demand"},
    @{Name="PenService"; Start="demand"},
    @{Name="PimIndexMaintenanceSvc"; Start="demand"},
    @{Name="UnistoreSvc"; Start="demand"},
    @{Name="UserDataSvc"; Start="demand"},
    @{Name="VacSvc"; Start="demand"},
    @{Name="wlidsvc"; Start="demand"},
    @{Name="wlpasvc"; Start="demand"},
    @{Name="wuqisvc"; Start="demand"},
    @{Name="WSAIFabricSvc"; Start="demand"},
    @{Name="UdkUserSvc"; Start="demand"},
    
    # Misc services
    @{Name="AarSvc"; Start="demand"},
    @{Name="ADPSvc"; Start="demand"},
    @{Name="AJRouter"; Start="demand"},
    @{Name="ALG"; Start="demand"},
    @{Name="AppMgmt"; Start="demand"},
    @{Name="AppInfo"; Start="demand"},
    @{Name="AssignedAccessManagerSvc"; Start="demand"},
    @{Name="autotimesvc"; Start="demand"},
    @{Name="AxInstSV"; Start="demand"},
    @{Name="CertPropSvc"; Start="demand"},
    @{Name="CloudBackupRestoreSvc"; Start="demand"},
    @{Name="cloudidsvc"; Start="demand"},
    @{Name="CscService"; Start="demand"},
    @{Name="dcsvc"; Start="demand"},
    @{Name="DeviceAssociationBrokerSvc"; Start="demand"},
    @{Name="DeviceAssociationService"; Start="demand"},
    @{Name="DmEnrollmentSvc"; Start="demand"},
    @{Name="dmwappushservice"; Start="demand"},
    @{Name="dot3svc"; Start="demand"},
    @{Name="DsmSvc"; Start="demand"},
    @{Name="Eaphost"; Start="demand"},
    @{Name="EFS"; Start="demand"},
    @{Name="embeddedmode"; Start="demand"},
    @{Name="EntAppSvc"; Start="demand"},
    @{Name="fdPHost"; Start="demand"},
    @{Name="FDResPub"; Start="demand"},
    @{Name="fhsvc"; Start="demand"},
    @{Name="hidserv"; Start="demand"},
    @{Name="hpatchmon"; Start="demand"},
    @{Name="HvHost"; Start="demand"},
    @{Name="icssvc"; Start="demand"},
    @{Name="IKEEXT"; Start="demand"},
    @{Name="InventorySvc"; Start="demand"},
    @{Name="IpxlatCfgSvc"; Start="demand"},
    @{Name="KtmRm"; Start="demand"},
    @{Name="lfsvc"; Start="demand"},
    @{Name="LocalKdc"; Start="demand"},
    @{Name="LicenseManager"; Start="demand"},
    @{Name="lltdsvc"; Start="demand"},
    @{Name="MapsBroker"; Start="demand"},
    @{Name="NaturalAuthentication"; Start="demand"},
    @{Name="NcaSvc"; Start="demand"},
    @{Name="PcaSvc"; Start="demand"},
    @{Name="pla"; Start="demand"},
    @{Name="PushToInstall"; Start="demand"},
    @{Name="QWAVE"; Start="demand"},
    @{Name="refsdedupsvc"; Start="demand"},
    @{Name="RetailDemo"; Start="demand"},
    @{Name="SensorDataService"; Start="demand"},
    @{Name="SensorService"; Start="demand"},
    @{Name="SensrSvc"; Start="demand"},
    @{Name="SEMgrSvc"; Start="demand"},
    @{Name="SgrmBroker"; Start="demand"},
    @{Name="SharedAccess"; Start="demand"},
    @{Name="ShellHWDetection"; Start="auto"},
    @{Name="shpamsvc"; Start="demand"},
    @{Name="SmsRouter"; Start="demand"},
    @{Name="smphost"; Start="demand"},
    @{Name="SNMPTrap"; Start="demand"},
    @{Name="Spectrum"; Start="demand"},
    @{Name="SstpSvc"; Start="demand"},
    @{Name="TapiSrv"; Start="demand"},
    @{Name="tzautoupdate"; Start="demand"},
    @{Name="UevAgentService"; Start="demand"},
    @{Name="uhssvc"; Start="demand"},
    @{Name="vmicguestinterface"; Start="demand"},
    @{Name="vmicheartbeat"; Start="demand"},
    @{Name="vmickvpexchange"; Start="demand"},
    @{Name="vmicrdv"; Start="demand"},
    @{Name="vmicshutdown"; Start="demand"},
    @{Name="vmictimesync"; Start="demand"},
    @{Name="vmicvmsession"; Start="demand"},
    @{Name="vmicvss"; Start="demand"},
    @{Name="W32Time"; Start="auto"},
    @{Name="webthreatdefusersvc"; Start="demand"},
    @{Name="webthreatdefsvc"; Start="demand"},
    @{Name="Wecsvc"; Start="demand"},
    @{Name="WEPHOSTSVC"; Start="demand"},
    @{Name="WFDSConMgrSvc"; Start="demand"},
    @{Name="WiaRpc"; Start="demand"},
    @{Name="XblAuthManager"; Start="demand"},
    @{Name="XblGameSave"; Start="demand"},
    @{Name="XboxGipSvc"; Start="demand"},
    @{Name="XboxNetApiSvc"; Start="demand"}
)

# De-duplicate
$uniqueServices = $allServices | Group-Object Name | ForEach-Object { $_.Group[0] }

$total = $uniqueServices.Count
$fixed = 0
$failed = 0

Write-Host "Fixing $total services..." -ForegroundColor Yellow
Write-Host ""

foreach ($svc in $uniqueServices) {
    # Try sc.exe first (works even if service key was deleted but service exists in Windows)
    $result = sc.exe config $svc.Name start=$svc.Start 2>&1
    if ($LASTEXITCODE -eq 0) {
        $fixed++
    } else {
        # Try registry
        $regPath = "HKLM:\SYSTEM\CurrentControlSet\Services\$($svc.Name)"
        if (Test-Path $regPath) {
            $startVal = if ($svc.Start -eq "auto") { 2 } else { 3 }
            Set-ItemProperty $regPath -Name "Start" -Value $startVal -Type DWord
            $fixed++
        } else {
            $failed++
        }
    }
}

Write-Host ""
Write-Host "=== Results ===" -ForegroundColor Cyan
Write-Host "Fixed: $fixed / $total" -ForegroundColor Green
Write-Host "Failed: $failed (services completely deleted)" -ForegroundColor Red

# Now start critical services
Write-Host ""
Write-Host "Starting critical services..." -ForegroundColor Yellow

$toStart = @(
    "BFE","EventLog","EventSystem","SENS","CryptSvc","RpcSs","DcomLaunch",
    "PlugPlay","BrokerInfrastructure","Power","LSM","SamSs","SystemEventsBroker",
    "TimeBrokerSvc","NlaSvc","Wcmsvc","Netman","WlanSvc","NcbService",
    "WpnService","WpnUserService","TokenBroker","InstallService","ClipSVC",
    "AppXSvc","StorSvc","DoSvc","BITS","UsoSvc","WSearch","Themes","FontCache",
    "ShellHWDetection","W32Time","CDPUserSvc","CDPSvc","DPS","Schedule"
)

foreach ($svc in $toStart) {
    $svcObj = Get-Service -Name $svc -ErrorAction SilentlyContinue
    if ($svcObj -and $svcObj.Status -ne "Running") {
        Start-Service -Name $svc -ErrorAction SilentlyContinue
    }
}

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  NUCLEAR FIX COMPLETE - RESTART REQUIRED" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "After restart, FluentFlyout should work." -ForegroundColor White
Write-Host ""
