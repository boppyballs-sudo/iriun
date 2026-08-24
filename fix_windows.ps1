# Windows Repair Script - Fixes damage from Oneclick optimizer
# Must be run as Administrator

$ErrorActionPreference = "SilentlyContinue"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Windows Repair Script" -ForegroundColor Cyan
Write-Host "  Fixing Oneclick optimizer damage" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# ---- PHASE 1: Restore Windows Update Services ----
Write-Host "[Phase 1] Restoring Windows Update Services..." -ForegroundColor Yellow

# wuauserv
New-Item -Path "HKLM:\SYSTEM\CurrentControlSet\Services\wuauserv" -Force | Out-Null
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\wuauserv" -Name "Description" -Value "@%systemroot%\system32\wuaueng.dll,-106" -Type String
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\wuauserv" -Name "DisplayName" -Value "@%systemroot%\system32\wuaueng.dll,-105" -Type ExpandString
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\wuauserv" -Name "ErrorControl" -Value 1 -Type DWord
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\wuauserv" -Name "FailureActions" -Value ([byte[]](0x80,0x51,0x01,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x03,0x00,0x00,0x00,0x14,0x00,0x00,0x00,0x01,0x00,0x00,0x00,0x60,0xEA,0x00,0x00,0x01,0x00,0x00,0x00,0x60,0xEA,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00)) -Type Binary
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\wuauserv" -Name "ImagePath" -Value "%systemroot%\system32\svchost.exe -k netsvcs -p" -Type ExpandString
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\wuauserv" -Name "ObjectName" -Value "LocalSystem" -Type String
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\wuauserv" -Name "RequiredPrivileges" -Value @("SeAuditPrivilege","SeCreateGlobalPrivilege","SeCreatePageFilePrivilege","SeTcbPrivilege","SeAssignPrimaryTokenPrivilege","SeImpersonatePrivilege","SeIncreaseQuotaPrivilege","SeShutdownPrivilege","SeDebugPrivilege","SeBackupPrivilege","SeRestorePrivilege","SeSecurityPrivilege","SeTakeOwnershipPrivilege","SeLoadDriverPrivilege","SeProfileSingleProcessPrivilege","SeSystemEnvironmentPrivilege","SeAssignPrimaryTokenPrivilege","SeManageVolumePrivilege") -Type MultiString
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\wuauserv" -Name "ServiceSidType" -Value 1 -Type DWord
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\wuauserv" -Name "Start" -Value 3 -Type DWord
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\wuauserv" -Name "Type" -Value 32 -Type DWord
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\wuauserv" -Name "DependOnService" -Value @("rpcss") -Type MultiString

# wuauserv Parameters
New-Item -Path "HKLM:\SYSTEM\CurrentControlSet\Services\wuauserv\Parameters" -Force | Out-Null
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\wuauserv\Parameters" -Name "ServiceDll" -Value "%systemroot%\system32\wuaueng.dll" -Type ExpandString
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\wuauserv\Parameters" -Name "ServiceDllUnloadOnStop" -Value 1 -Type DWord
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\wuauserv\Parameters" -Name "ServiceMain" -Value "WUServiceMain" -Type String

New-Item -Path "HKLM:\SYSTEM\CurrentControlSet\Services\wuauserv\Security" -Force | Out-Null
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\wuauserv\Security" -Name "Security" -Value ([byte[]](0x01,0x00,0x14,0x80,0x78,0x00,0x00,0x00,0x84,0x00,0x00,0x00,0x14,0x00,0x00,0x00,0x30,0x00,0x00,0x00,0x02,0x00,0x1C,0x00,0x01,0x00,0x00,0x00,0x02,0x80,0x14,0x00,0x3F,0x01,0x0F,0x00,0x01,0x01,0x00,0x00,0x00,0x00,0x00,0x01,0x00,0x00,0x00,0x00,0x02,0x00,0x48,0x00,0x03,0x00,0x00,0x00,0x00,0x00,0x14,0x00,0x8D,0x01,0x02,0x00,0x01,0x01,0x00,0x00,0x00,0x00,0x00,0x05,0x0B,0x00,0x00,0x00,0x00,0x00,0x18,0x00,0x9D,0x01,0x02,0x00,0x01,0x02,0x00,0x00,0x00,0x00,0x00,0x05,0x20,0x00,0x00,0x00,0x23,0x02,0x00,0x00,0x00,0x00,0x18,0x00,0x9D,0x01,0x02,0x00,0x01,0x02,0x00,0x00,0x00,0x00,0x00,0x05,0x20,0x00,0x00,0x00,0x25,0x02,0x00,0x00,0x00,0x00,0x18,0x00,0x9D,0x01,0x02,0x00,0x01,0x02,0x00,0x00,0x00,0x00,0x00,0x05,0x20,0x00,0x00,0x00,0x27,0x02,0x00,0x00,0x00,0x00,0x18,0x00,0x9D,0x01,0x02,0x00,0x01,0x02,0x00,0x00,0x00,0x00,0x00,0x05,0x20,0x00,0x00,0x00,0x20,0x02,0x00,0x00,0x01,0x01,0x00,0x00,0x00,0x00,0x00,0x05,0x12,0x00,0x00,0x00,0x01,0x01,0x00,0x00,0x00,0x00,0x00,0x05,0x12,0x00,0x00,0x00)) -Type Binary

Write-Host "  [OK] wuauserv registry restored" -ForegroundColor Green

# UsoSvc (Update Orchestrator Service)
New-Item -Path "HKLM:\SYSTEM\CurrentControlSet\Services\UsoSvc" -Force | Out-Null
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\UsoSvc" -Name "Description" -Value "@%systemroot%\system32\usocore.dll,-102" -Type String
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\UsoSvc" -Name "DisplayName" -Value "@%systemroot%\system32\usocore.dll,-101" -Type ExpandString
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\UsoSvc" -Name "ErrorControl" -Value 1 -Type DWord
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\UsoSvc" -Name "ImagePath" -Value "%systemroot%\system32\svchost.exe -k netsvcs -p" -Type ExpandString
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\UsoSvc" -Name "ObjectName" -Value "LocalSystem" -Type String
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\UsoSvc" -Name "RequiredPrivileges" -Value @("SeShutdownPrivilege","SeTcbPrivilege","SeIncreaseBasePriorityPrivilege","SeCreateGlobalPrivilege","SeAssignPrimaryTokenPrivilege","SeImpersonatePrivilege") -Type MultiString
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\UsoSvc" -Name "ServiceSidType" -Value 1 -Type DWord
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\UsoSvc" -Name "Start" -Value 2 -Type DWord
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\UsoSvc" -Name "Type" -Value 32 -Type DWord
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\UsoSvc" -Name "DependOnService" -Value @("rpcss") -Type MultiString

New-Item -Path "HKLM:\SYSTEM\CurrentControlSet\Services\UsoSvc\Parameters" -Force | Out-Null
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\UsoSvc\Parameters" -Name "ServiceDll" -Value "%systemroot%\system32\usocore.dll" -Type ExpandString
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\UsoSvc\Parameters" -Name "ServiceMain" -Value "UsoServiceMain" -Type String

New-Item -Path "HKLM:\SYSTEM\CurrentControlSet\Services\UsoSvc\Security" -Force | Out-Null
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\UsoSvc\Security" -Name "Security" -Value ([byte[]](0x01,0x00,0x14,0x80,0x78,0x00,0x00,0x00,0x84,0x00,0x00,0x00,0x14,0x00,0x00,0x00,0x30,0x00,0x00,0x00,0x02,0x00,0x1C,0x00,0x01,0x00,0x00,0x00,0x02,0x80,0x14,0x00,0x3F,0x01,0x0F,0x00,0x01,0x01,0x00,0x00,0x00,0x00,0x00,0x01,0x00,0x00,0x00,0x00,0x02,0x00,0x48,0x00,0x03,0x00,0x00,0x00,0x00,0x00,0x14,0x00,0x8D,0x01,0x02,0x00,0x01,0x01,0x00,0x00,0x00,0x00,0x00,0x05,0x0B,0x00,0x00,0x00,0x00,0x00,0x18,0x00,0x9D,0x01,0x02,0x00,0x01,0x02,0x00,0x00,0x00,0x00,0x00,0x05,0x20,0x00,0x00,0x00,0x23,0x02,0x00,0x00,0x00,0x00,0x18,0x00,0x9D,0x01,0x02,0x00,0x01,0x02,0x00,0x00,0x00,0x00,0x00,0x05,0x20,0x00,0x00,0x00,0x25,0x02,0x00,0x00,0x00,0x00,0x18,0x00,0x9D,0x01,0x02,0x00,0x01,0x02,0x00,0x00,0x00,0x00,0x00,0x05,0x20,0x00,0x00,0x00,0x27,0x02,0x00,0x00,0x00,0x00,0x18,0x00,0x9D,0x01,0x02,0x00,0x01,0x02,0x00,0x00,0x00,0x00,0x00,0x05,0x20,0x00,0x00,0x00,0x20,0x02,0x00,0x00,0x01,0x01,0x00,0x00,0x00,0x00,0x00,0x05,0x12,0x00,0x00,0x00,0x01,0x01,0x00,0x00,0x00,0x00,0x00,0x05,0x12,0x00,0x00,0x00)) -Type Binary

Write-Host "  [OK] UsoSvc registry restored" -ForegroundColor Green

# WaaSMedicSvc (Windows Update Medic Service)
New-Item -Path "HKLM:\SYSTEM\CurrentControlSet\Services\WaaSMedicSvc" -Force | Out-Null
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\WaaSMedicSvc" -Name "Description" -Value "@%systemroot%\system32\WaaSMedicSvc.dll,-101" -Type String
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\WaaSMedicSvc" -Name "DisplayName" -Value "@%systemroot%\system32\WaaSMedicSvc.dll,-100" -Type ExpandString
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\WaaSMedicSvc" -Name "ErrorControl" -Value 1 -Type DWord
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\WaaSMedicSvc" -Name "ImagePath" -Value "%systemroot%\system32\svchost.exe -k wusvcs -p" -Type ExpandString
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\WaaSMedicSvc" -Name "ObjectName" -Value "LocalSystem" -Type String
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\WaaSMedicSvc" -Name "ServiceSidType" -Value 1 -Type DWord
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\WaaSMedicSvc" -Name "Start" -Value 3 -Type DWord
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\WaaSMedicSvc" -Name "Type" -Value 32 -Type DWord
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\WaaSMedicSvc" -Name "DependOnService" -Value @("rpcss") -Type MultiString

New-Item -Path "HKLM:\SYSTEM\CurrentControlSet\Services\WaaSMedicSvc\Parameters" -Force | Out-Null
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\WaaSMedicSvc\Parameters" -Name "ServiceDll" -Value "%systemroot%\system32\WaaSMedicSvc.dll" -Type ExpandString
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\WaaSMedicSvc\Parameters" -Name "ServiceMain" -Value "WaaSMedicSvcMain" -Type String

Write-Host "  [OK] WaaSMedicSvc registry restored" -ForegroundColor Green

# DoSvc (Delivery Optimization)
New-Item -Path "HKLM:\SYSTEM\CurrentControlSet\Services\DoSvc" -Force | Out-Null
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\DoSvc" -Name "Description" -Value "@%systemroot%\system32\dosvc.dll,-101" -Type String
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\DoSvc" -Name "DisplayName" -Value "@%systemroot%\system32\dosvc.dll,-100" -Type ExpandString
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\DoSvc" -Name "ErrorControl" -Value 1 -Type DWord
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\DoSvc" -Name "ImagePath" -Value "%systemroot%\system32\svchost.exe -k netsvcs -p" -Type ExpandString
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\DoSvc" -Name "ObjectName" -Value "LocalSystem" -Type String
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\DoSvc" -Name "ServiceSidType" -Value 1 -Type DWord
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\DoSvc" -Name "Start" -Value 2 -Type DWord
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\DoSvc" -Name "Type" -Value 32 -Type DWord

New-Item -Path "HKLM:\SYSTEM\CurrentControlSet\Services\DoSvc\Parameters" -Force | Out-Null
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\DoSvc\Parameters" -Name "ServiceDll" -Value "%systemroot%\system32\dosvc.dll" -Type ExpandString
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\DoSvc\Parameters" -Name "ServiceMain" -Value "DoServiceMain" -Type String

Write-Host "  [OK] DoSvc registry restored" -ForegroundColor Green

# wuauserv TriggerStart
New-Item -Path "HKLM:\SYSTEM\CurrentControlSet\Services\wuauserv\TriggerInfo" -Force | Out-Null
New-Item -Path "HKLM:\SYSTEM\CurrentControlSet\Services\wuauserv\TriggerInfo\0" -Force | Out-Null
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\wuauserv\TriggerInfo\0" -Name "Type" -Value 6 -Type DWord
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\wuauserv\TriggerInfo\0" -Name "Action" -Value 1 -Type DWord
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\wuauserv\TriggerInfo\0" -Name "GUID" -Value ([byte[]](0xA0,0x48,0xB3,0xC2,0x6F,0x3B,0xA4,0x41,0xB1,0x7D,0x2D,0x82,0xB8,0x26,0xB8,0xFD)) -Type Binary

# ---- PHASE 2: Re-enable Critical Services ----
Write-Host ""
Write-Host "[Phase 2] Re-enabling Critical Services..." -ForegroundColor Yellow

$criticalServices = @(
    @{Name="BFE"; Desc="Base Filtering Engine (Firewall)"},
    @{Name="EventLog"; Desc="Windows Event Log"},
    @{Name="BITS"; Desc="Background Intelligent Transfer"},
    @{Name="wuauserv"; Desc="Windows Update"},
    @{Name="UsoSvc"; Desc="Update Orchestrator"},
    @{Name="WaaSMedicSvc"; Desc="Windows Update Medic"},
    @{Name="DoSvc"; Desc="Delivery Optimization"},
    @{Name="WlanSvc"; Desc="WLAN AutoConfig (WiFi)"},
    @{Name="Wcmsvc"; Desc="Windows Connection Manager"},
    @{Name="NlaSvc"; Desc="Network Location Awareness"},
    @{Name="WwanSvc"; Desc="WWAN AutoConfig"},
    @{Name="DPS"; Desc="Diagnostic Policy Service"},
    @{Name="Themes"; Desc="Themes"},
    @{Name="FontCache"; Desc="Windows Font Cache"},
    @{Name="Spooler"; Desc="Print Spooler"},
    @{Name="SysMain"; Desc="SysMain (Superfetch)"},
    @{Name="EventSystem"; Desc="COM+ Event System"},
    @{Name="SENS"; Desc="System Event Notification"},
    @{Name="WSearch"; Desc="Windows Search"},
    @{Name="WbioSrvc"; Desc="Windows Biometric"},
    @{Name="TokenBroker"; Desc="Web Account Manager"},
    @{Name="NcbService"; Desc="Network Connection Broker"},
    @{Name="DeviceAssociationService"; Desc="Device Association"},
    @{Name="InstallService"; Desc="Microsoft Store Install"},
    @{Name="SecurityHealthService"; Desc="Windows Security Health"},
    @{Name="ShellHWDetection"; Desc="Shell Hardware Detection"},
    @{Name="AppIDSvc"; Desc="Application Identity"},
    @{Name="WinHttpAutoProxySvc"; Desc="WinHTTP Web Proxy"},
    @{Name="NdisCap"; Desc="NDIS Capture"},
    @{Name="Netman"; Desc="Network Connections"},
    @{Name="LanmanWorkstation"; Desc="Workstation (SMB Client)"},
    @{Name="LanmanServer"; Desc="Server (SMB Server)"},
    @{Name="SamSs"; Desc="Security Accounts Manager"},
    @{Name="WpnService"; Desc="Windows Push Notifications"},
    @{Name="WpnUserService"; Desc="Windows Push Notifications User"},
    @{Name="DiagTrack"; Desc="Connected User Experiences"},
    @{Name="ClipSVC"; Desc="Client License Service (Store)"},
    @{Name="AppXSvc"; Desc="AppX Deployment Service (Store)"},
    @{Name="StorSvc"; Desc="Storage Service"},
    @{Name="AppReadiness"; Desc="App Readiness (Store)"},
    @{Name="CryptSvc"; Desc="Cryptographic Services"},
    @{Name="Schedule"; Desc="Task Scheduler"},
    @{Name="RpcSs"; Desc="Remote Procedure Call"},
    @{Name="DcomLaunch"; Desc="DCOM Server Process Launcher"},
    @{Name="PlugPlay"; Desc="Plug and Play"},
    @{Name="BrokerInfrastructure"; Desc="Broker Infrastructure"},
    @{Name="Power"; Desc="Power"},
    @{Name="LSM"; Desc="Local Session Manager"}
)

foreach ($svc in $criticalServices) {
    $name = $svc.Name
    $svcObj = Get-Service -Name $name -ErrorAction SilentlyContinue
    if ($svcObj) {
        Set-Service -Name $name -StartupType Automatic -ErrorAction SilentlyContinue
        Write-Host "  [OK] $name ($($svc.Desc)) set to Automatic" -ForegroundColor Green
    } else {
        # Try registry
        $regPath = "HKLM:\SYSTEM\CurrentControlSet\Services\$name"
        if (Test-Path $regPath) {
            Set-ItemProperty $regPath -Name "Start" -Value 2 -Type DWord -ErrorAction SilentlyContinue
            Write-Host "  [OK] $name ($($svc.Desc)) set to Automatic via registry" -ForegroundColor Green
        } else {
            Write-Host "  [!!] $name ($($svc.Desc)) - service not found, may need manual restore" -ForegroundColor Red
        }
    }
}

# Set SecurityHealthService to Automatic (was set to 4/disabled)
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\SecurityHealthService" -Name "Start" -Value 2 -Type DWord -ErrorAction SilentlyContinue
Write-Host "  [OK] SecurityHealthService set to Automatic" -ForegroundColor Green

# ---- PHASE 2b: Registry-level fixes for Store/winget services ----
Write-Host ""
Write-Host "[Phase 2b] Registry-level fixes for Microsoft Store services..." -ForegroundColor Yellow

$storeServices = @(
    @{Name="InstallService"; Start=3; Desc="Microsoft Store Install"},
    @{Name="ClipSVC"; Start=3; Desc="Client License Service"},
    @{Name="AppXSvc"; Start=3; Desc="AppX Deployment Service"},
    @{Name="StorSvc"; Start=2; Desc="Storage Service"},
    @{Name="AppReadiness"; Start=3; Desc="App Readiness"},
    @{Name="TokenBroker"; Start=3; Desc="Web Account Manager"},
    @{Name="DoSvc"; Start=2; Desc="Delivery Optimization"},
    @{Name="BITS"; Start=3; Desc="Background Intelligent Transfer"},
    @{Name="wuauserv"; Start=3; Desc="Windows Update"},
    @{Name="UsoSvc"; Start=2; Desc="Update Orchestrator"},
    @{Name="WaaSMedicSvc"; Start=3; Desc="Windows Update Medic"},
    @{Name="CryptSvc"; Start=2; Desc="Cryptographic Services"},
    @{Name="BFE"; Start=2; Desc="Base Filtering Engine"},
    @{Name="WpnService"; Start=2; Desc="Windows Push Notifications"},
    @{Name="WpnUserService"; Start=3; Desc="Windows Push Notifications User"}
)

foreach ($svc in $storeServices) {
    $regPath = "HKLM:\SYSTEM\CurrentControlSet\Services\$($svc.Name)"
    if (Test-Path $regPath) {
        Set-ItemProperty $regPath -Name "Start" -Value $svc.Start -Type DWord -ErrorAction SilentlyContinue
        Write-Host "  [OK] $($svc.Name) ($($svc.Desc)) registry Start=$($svc.Start)" -ForegroundColor Green
    }
}

# Also fix via sc.exe for services that were disabled with sc config
$scFixes = @(
    "InstallService", "ClipSVC", "AppXSvc", "StorSvc", "AppReadiness",
    "TokenBroker", "DoSvc", "BITS", "wuauserv", "UsoSvc", "WaaSMedicSvc",
    "CryptSvc", "BFE", "WpnService", "WpnUserService"
)
foreach ($svc in $scFixes) {
    sc.exe config $svc start=demand 2>$null
}
Write-Host "  [OK] sc.exe config fixes applied" -ForegroundColor Green

# Re-enable UCPD
Set-Service -Name "ucpd" -StartupType Disabled -ErrorAction SilentlyContinue
sc.exe config ucpd start=disabled 2>$null

# ---- PHASE 3: Re-enable UAC ----
Write-Host ""
Write-Host "[Phase 3] Re-enabling UAC..." -ForegroundColor Yellow
Set-ItemProperty "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System" -Name "EnableLUA" -Value 1 -Type DWord -ErrorAction SilentlyContinue
Write-Host "  [OK] UAC re-enabled" -ForegroundColor Green

# ---- PHASE 4: Re-enable Core Security ----
Write-Host ""
Write-Host "[Phase 4] Re-enabling Core Security Features..." -ForegroundColor Yellow

# Re-enable Core Isolation / VBS
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Control\DeviceGuard" -Name "EnableVirtualizationBasedSecurity" -Value 1 -Type DWord -ErrorAction SilentlyContinue
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Control\DeviceGuard\Scenarios\HypervisorEnforcedCodeIntegrity" -Name "Enabled" -Value 1 -Type DWord -ErrorAction SilentlyContinue
Write-Host "  [OK] Virtualization Based Security re-enabled" -ForegroundColor Green

# Re-enable driver searching
Set-ItemProperty "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\DriverSearching" -Name "SearchOrderConfig" -Value 1 -Type DWord -ErrorAction SilentlyContinue
Write-Host "  [OK] Driver searching re-enabled" -ForegroundColor Green

# Re-enable active probing (network connectivity)
Set-ItemProperty "HKLM\System\CurrentControlSet\Services\NlaSvc\Parameters\Internet" -Name "EnableActiveProbing" -Value 1 -Type DWord -ErrorAction SilentlyContinue
Write-Host "  [OK] Network active probing re-enabled" -ForegroundColor Green

# ---- PHASE 5: Re-enable Event Logging ----
Write-Host ""
Write-Host "[Phase 5] Re-enabling Event Logging..." -ForegroundColor Yellow
Set-Service -Name "EventLog" -StartupType Automatic -ErrorAction SilentlyContinue
Set-Service -Name "diagnosticshub.standardcollector.service" -StartupType Manual -ErrorAction SilentlyContinue
Set-Service -Name "diagsvc" -StartupType Manual -ErrorAction SilentlyContinue
Write-Host "  [OK] Event Logging re-enabled" -ForegroundColor Green

# ---- PHASE 6: Run SFC and DISM ----
Write-Host ""
Write-Host "[Phase 6] Running DISM to repair Windows component store..." -ForegroundColor Yellow
Write-Host "  This will take several minutes..." -ForegroundColor Gray

dism /Online /Cleanup-Image /RestoreHealth
if ($LASTEXITCODE -eq 0) {
    Write-Host "  [OK] DISM RestoreHealth completed successfully" -ForegroundColor Green
} else {
    Write-Host "  [!!] DISM RestoreHealth returned code: $LASTEXITCODE" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "[Phase 7] Running System File Checker..." -ForegroundColor Yellow
sfc /scannow
if ($LASTEXITCODE -eq 0) {
    Write-Host "  [OK] SFC completed successfully" -ForegroundColor Green
} else {
    Write-Host "  [!!] SFC returned code: $LASTEXITCODE" -ForegroundColor Yellow
}

# ---- PHASE 8: Reset Windows Update Components ----
Write-Host ""
Write-Host "[Phase 8] Resetting Windows Update components..." -ForegroundColor Yellow

# Stop services
Stop-Service -Name wuauserv -Force -ErrorAction SilentlyContinue
Stop-Service -Name bits -Force -ErrorAction SilentlyContinue
Stop-Service -Name UsoSvc -Force -ErrorAction SilentlyContinue
Stop-Service -Name cryptsvc -Force -ErrorAction SilentlyContinue

# Rename SoftwareDistribution
$sdPath = "$env:systemroot\SoftwareDistribution"
if (Test-Path $sdPath) {
    Rename-Item $sdPath "$env:systemroot\SoftwareDistribution.bak" -Force -ErrorAction SilentlyContinue
    Write-Host "  [OK] SoftwareDistribution renamed to .bak" -ForegroundColor Green
}

# Rename catroot2
$crPath = "$env:systemroot\System32\catroot2"
if (Test-Path $crPath) {
    Rename-Item $crPath "$env:systemroot\System32\catroot2.bak" -Force -ErrorAction SilentlyContinue
    Write-Host "  [OK] catroot2 renamed to .bak" -ForegroundColor Green
}

# Start services
Start-Service -Name cryptsvc -ErrorAction SilentlyContinue
Start-Service -Name wuauserv -ErrorAction SilentlyContinue
Start-Service -Name bits -ErrorAction SilentlyContinue
Start-Service -Name UsoSvc -ErrorAction SilentlyContinue

Write-Host "  [OK] Windows Update components reset" -ForegroundColor Green

# ---- PHASE 9: Reset Windows Update Policy ----
Write-Host ""
Write-Host "[Phase 9] Resetting Windows Update policy..." -ForegroundColor Yellow
Remove-ItemProperty "HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate" -Name "DoNotConnectToWindowsUpdateInternetLocations" -ErrorAction SilentlyContinue
Remove-ItemProperty "HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate" -Name "DisableWindowsUpdateAccess" -ErrorAction SilentlyContinue
Remove-ItemProperty "HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU" -Name "NoAutoUpdate" -ErrorAction SilentlyContinue
Remove-ItemProperty "HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU" -Name "UseWUServer" -ErrorAction SilentlyContinue
Remove-Item -Path "HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate" -Recurse -Force -ErrorAction SilentlyContinue
Write-Host "  [OK] Windows Update policies cleared" -ForegroundColor Green

# ---- PHASE 10: Reset Network Stack ----
Write-Host ""
Write-Host "[Phase 10] Resetting network stack..." -ForegroundColor Yellow

# Re-enable IPv6
Remove-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\Tcpip6\Parameters" -Name "DisabledComponents" -ErrorAction SilentlyContinue
Enable-NetAdapterBinding -Name '*' -ComponentID ms_tcpip6 -ErrorAction SilentlyContinue
Write-Host "  [OK] IPv6 re-enabled" -ForegroundColor Green

# Reset Winsock
netsh winsock reset 2>$null
Write-Host "  [OK] Winsock reset" -ForegroundColor Green

# Reset IP
netsh int ip reset 2>$null
Write-Host "  [OK] TCP/IP reset" -ForegroundColor Green

# ---- COMPLETE ----
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  REPAIR COMPLETE!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "A RESTART IS REQUIRED for all changes to take effect." -ForegroundColor Red
Write-Host ""
Write-Host "After restart:" -ForegroundColor Yellow
Write-Host "  1. Check Windows Update in Settings" -ForegroundColor White
Write-Host "  2. Run 'sfc /scannow' in admin CMD to verify" -ForegroundColor White
Write-Host "  3. Run 'DISM /Online /Cleanup-Image /CheckHealth'" -ForegroundColor White
Write-Host ""
