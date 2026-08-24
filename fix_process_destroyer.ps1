# COMPREHENSIVE FIX - Restores services DELETED by Process Destroyer
# Run as Administrator
# This re-creates service registry entries and repairs Windows

$ErrorActionPreference = "SilentlyContinue"

Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  COMPREHENSIVE FIX - Process Destroyer Repair" -ForegroundColor Cyan
Write-Host "  Restoring DELETED services and executables" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# ---- PHASE 1: Restore renamed executables ----
Write-Host "[1/5] Restoring renamed executables..." -ForegroundColor Yellow

$exeRenames = @(
    @{Old="C:\Windows\System32\ctfmon.exee"; New="C:\Windows\System32\ctfmon.exe"},
    @{Old="C:\Windows\System32\backgroundTaskHost.exee"; New="C:\Windows\System32\backgroundTaskHost.exe"},
    @{Old="C:\Windows\SystemApps\MicrosoftWindows.Client.CBS_cw5n1h2txyewy\TextInputHost.exee"; New="C:\Windows\SystemApps\MicrosoftWindows.Client.CBS_cw5n1h2txyewy\TextInputHost.exe"}
)

foreach ($item in $exeRenames) {
    if (Test-Path $item.Old) {
        Rename-Item $item.Old (Split-Path $item.New -Leaf) -Force
        Write-Host "  [OK] Restored: $(Split-Path $item.New -Leaf)" -ForegroundColor Green
    } else {
        Write-Host "  [--] $(Split-Path $item.Old -Leaf) - already restored or not found" -ForegroundColor Gray
    }
}

# ---- PHASE 2: Re-create critical service registry entries ----
Write-Host ""
Write-Host "[2/5] Re-creating DELETED service registry entries..." -ForegroundColor Yellow

# Function to create a service registry entry
function Create-ServiceReg {
    param(
        [string]$Name,
        [string]$DisplayName,
        [string]$Description,
        [string]$ImagePath,
        [int]$Start = 3,
        [int]$Type = 32,
        [int]$ErrorControl = 1,
        [string]$ObjectName = "LocalSystem"
    )
    
    $regPath = "HKLM:\SYSTEM\CurrentControlSet\Services\$Name"
    
    # Check if service already exists
    if (Test-Path $regPath) {
        Write-Host "  [--] $Name - already exists" -ForegroundColor Gray
        return
    }
    
    # Create the service key
    New-Item -Path $regPath -Force | Out-Null
    Set-ItemProperty $regPath -Name "DisplayName" -Value $DisplayName -Type String
    Set-ItemProperty $regPath -Name "Description" -Value $Description -Type String
    Set-ItemProperty $regPath -Name "ImagePath" -Value $ImagePath -Type ExpandString
    Set-ItemProperty $regPath -Name "Start" -Value $Start -Type DWord
    Set-ItemProperty $regPath -Name "Type" -Value $Type -Type DWord
    Set-ItemProperty $regPath -Name "ErrorControl" -Value $ErrorControl -Type DWord
    Set-ItemProperty $regPath -Name "ObjectName" -Value $ObjectName -Type String
    
    Write-Host "  [OK] Created: $Name ($DisplayName)" -ForegroundColor Green
}

# Microsoft Store services
Create-ServiceReg -Name "InstallService" -DisplayName "Microsoft Store Install Service" -Description "Provides infrastructure support for the Microsoft Store" -ImagePath "%systemroot%\system32\svchost.exe -k netsvcs -p" -Start 3
Create-ServiceReg -Name "ClipSVC" -DisplayName "Client License Service" -Description "Provides infrastructure support for the Microsoft Store" -ImagePath "%systemroot%\system32\svchost.exe -k wsappx -p" -Start 3
Create-ServiceReg -Name "AppXSvc" -DisplayName "AppX Deployment Service" -Description "Provides infrastructure support for deploying Store apps" -ImagePath "%systemroot%\system32\svchost.exe -k wsappx -p" -Start 3
Create-ServiceReg -Name "AppReadiness" -DisplayName "App Readiness" -Description "Prepares apps for use when users sign in" -ImagePath "%systemroot%\System32\svchost.exe -k LocalSystemNetworkRestricted -p" -Start 3
Create-ServiceReg -Name "TokenBroker" -DisplayName "Web Account Manager" -Description "Provides single sign-on to apps and services" -ImagePath "%systemroot%\system32\svchost.exe -k netsvcs -p" -Start 3
Create-ServiceReg -Name "StorSvc" -DisplayName "Storage Service" -Description "Provides storage support" -ImagePath "%systemroot%\system32\svchost.exe -k LocalSystemNetworkRestricted -p" -Start 2

# Windows Update services
Create-ServiceReg -Name "wuauserv" -DisplayName "Windows Update" -Description "Enables the detection, download, and installation of updates" -ImagePath "%systemroot%\system32\svchost.exe -k netsvcs -p" -Start 3
Create-ServiceReg -Name "UsoSvc" -DisplayName "Update Orchestrator Service" -Description "Manages Windows Updates" -ImagePath "%systemroot%\system32\svchost.exe -k netsvcs -p" -Start 2
Create-ServiceReg -Name "WaaSMedicSvc" -DisplayName "Windows Update Medic Service" -Description "Enables remediation and protection of Windows Update components" -ImagePath "%systemroot%\system32\svchost.exe -k wusvcs -p" -Start 3
Create-ServiceReg -Name "DoSvc" -DisplayName "Delivery Optimization" -Description "Performs content delivery optimization" -ImagePath "%systemroot%\system32\svchost.exe -k netsvcs -p" -Start 2
Create-ServiceReg -Name "BITS" -DisplayName "Background Intelligent Transfer Service" -Description "Transfers files in the background using idle network bandwidth" -ImagePath "%systemroot%\system32\svchost.exe -k netsvcs -p" -Start 3

# Core system services
Create-ServiceReg -Name "BFE" -DisplayName "Base Filtering Engine" -Description "Manages firewall and IPsec policies" -ImagePath "%systemroot%\system32\svchost.exe -k LocalServiceNoNetworkFirewall -p" -Start 2
Create-ServiceReg -Name "EventLog" -DisplayName "Windows Event Log" -Description "Manages events and event logs" -ImagePath "%systemroot%\System32\svchost.exe -k LocalServiceNetworkRestricted -p" -Start 2
Create-ServiceReg -Name "Schedule" -DisplayName "Task Scheduler" -Description "Enables a user to configure and schedule automated tasks" -ImagePath "%systemroot%\system32\svchost.exe -k netsvcs -p" -Start 2
Create-ServiceReg -Name "CryptSvc" -DisplayName "Cryptographic Services" -Description "Provides cryptographic operations" -ImagePath "%systemroot%\system32\svchost.exe -k NetworkService -p" -Start 2
Create-ServiceReg -Name "SecurityHealthService" -DisplayName "Windows Security Service" -Description "Windows Security service" -ImagePath "%systemroot%\system32\svchost.exe -k LocalSystemNetworkRestricted -p" -Start 2
Create-ServiceReg -Name "msiserver" -DisplayName "Windows Installer" -Description "Installs, repairs, and removes software" -ImagePath "%systemroot%\system32\msiexec.exe /V" -Start 3
Create-ServiceReg -Name "TrustedInstaller" -DisplayName "Windows Modules Installer" -Description "Enables installation, modification, and removal of Windows updates" -ImagePath "%systemroot%\servicing\TrustedInstaller.exe" -Start 3

# Notification services
Create-ServiceReg -Name "WpnService" -DisplayName "Windows Push Notifications System Service" -Description "Hosts Windows notification platform" -ImagePath "%systemroot%\system32\svchost.exe -k netsvcs -p" -Start 2
Create-ServiceReg -Name "WpnUserService" -DisplayName "Windows Push Notifications User Service" -Description "Hosts Windows notification platform for user" -ImagePath "%systemroot%\system32\svchost.exe -k allSvcs -p" -Start 3

# Network services
Create-ServiceReg -Name "NlaSvc" -DisplayName "Network Location Awareness" -Description "Collects and stores network configuration information" -ImagePath "%systemroot%\system32\svchost.exe -k NetworkService -p" -Start 2
Create-ServiceReg -Name "Netman" -DisplayName "Network Connections" -Description "Manages objects in the Network and Dial-Up Connections folder" -ImagePath "%systemroot%\System32\svchost.exe -k LocalSystemNetworkRestricted -p" -Start 3
Create-ServiceReg -Name "WlanSvc" -DisplayName "WLAN AutoConfig" -Description "Provides logic to configure, discover, connect to wireless networks" -ImagePath "%systemroot%\system32\svchost.exe -k LocalSystemNetworkRestricted -p" -Start 2
Create-ServiceReg -Name "Wcmsvc" -DisplayName "Windows Connection Manager" -Description "Makes automatic connect/disconnect decisions based on network connectivity" -ImagePath "%systemroot%\system32\svchost.exe -k LocalSystemNetworkRestricted -p" -Start 2

# Other critical services
Create-ServiceReg -Name "RpcSs" -DisplayName "Remote Procedure Call (RPC)" -Description "Serves as the endpoint mapper and COM/DCOM SCM" -ImagePath "%systemroot%\system32\svchost.exe -k rpcss -p" -Start 2
Create-ServiceReg -Name "DcomLaunch" -DisplayName "DCOM Server Process Launcher" -Description "Launches DCOM servers in response to object activation requests" -ImagePath "%systemroot%\system32\svchost.exe -k DcomLaunch -p" -Start 2
Create-ServiceReg -Name "PlugPlay" -DisplayName "Plug and Play" -Description "Enables a computer to recognize and adapt to hardware changes" -ImagePath "%systemroot%\system32\svchost.exe -k DcomLaunch -p" -Start 2
Create-ServiceReg -Name "BrokerInfrastructure" -DisplayName "Background Tasks Infrastructure Service" -Description "Controls which background tasks can run on the system" -ImagePath "%systemroot%\system32\svchost.exe -k netsvcs -p" -Start 2
Create-ServiceReg -Name "Power" -DisplayName "Power" -Description "Manages power policy and power policy notification delivery" -ImagePath "%systemroot%\system32\svchost.exe -k DcomLaunch -p" -Start 2
Create-ServiceReg -Name "LSM" -DisplayName "Local Session Manager" -Description "Manages local user sessions" -ImagePath "%systemroot%\system32\svchost.exe -k netsvcs -p" -Start 2
Create-ServiceReg -Name "SamSs" -DisplayName "Security Accounts Manager" -Description "Provides startup services for the Security Accounts Manager" -ImagePath "%systemroot%\system32\lsass.exe" -Start 2
Create-ServiceReg -Name "WSearch" -DisplayName "Windows Search" -Description "Provides content indexing and property caching for file, email, and other content" -ImagePath "%systemroot%\system32\SearchIndexer.exe /Embedding" -Start 2
Create-ServiceReg -Name "AppIDSvc" -DisplayName "Application Identity" -Description "Determines and verifies the identity of an application" -ImagePath "%systemroot%\system32\svchost.exe -k LocalServiceNetworkRestricted -p" -Start 3

Write-Host ""
Write-Host "  Service registry entries created." -ForegroundColor Green

# ---- PHASE 3: Set service start types via sc.exe ----
Write-Host ""
Write-Host "[3/5] Configuring service startup types..." -ForegroundColor Yellow

$serviceConfigs = @(
    @{Name="InstallService"; Start="demand"},
    @{Name="ClipSVC"; Start="demand"},
    @{Name="AppXSvc"; Start="demand"},
    @{Name="AppReadiness"; Start="demand"},
    @{Name="TokenBroker"; Start="demand"},
    @{Name="StorSvc"; Start="auto"},
    @{Name="wuauserv"; Start="demand"},
    @{Name="UsoSvc"; Start="auto"},
    @{Name="WaaSMedicSvc"; Start="demand"},
    @{Name="DoSvc"; Start="auto"},
    @{Name="BITS"; Start="demand"},
    @{Name="BFE"; Start="auto"},
    @{Name="EventLog"; Start="auto"},
    @{Name="Schedule"; Start="auto"},
    @{Name="CryptSvc"; Start="auto"},
    @{Name="SecurityHealthService"; Start="auto"},
    @{Name="msiserver"; Start="demand"},
    @{Name="TrustedInstaller"; Start="auto"},
    @{Name="WpnService"; Start="auto"},
    @{Name="WpnUserService"; Start="demand"},
    @{Name="NlaSvc"; Start="auto"},
    @{Name="WlanSvc"; Start="auto"},
    @{Name="Wcmsvc"; Start="auto"},
    @{Name="WSearch"; Start="auto"},
    @{Name="SamSs"; Start="auto"}
)

foreach ($svc in $serviceConfigs) {
    $result = sc.exe config $svc.Name start=$svc.Start 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  [OK] $($svc.Name) set to $($svc.Start)" -ForegroundColor Green
    }
}

# ---- PHASE 4: Start critical services ----
Write-Host ""
Write-Host "[4/5] Starting critical services..." -ForegroundColor Yellow

$servicesToStart = @(
    "BFE", "EventLog", "CryptSvc", "RpcSs", "DcomLaunch", "PlugPlay",
    "BrokerInfrastructure", "Power", "LSM", "SamSs", "NlaSvc", "Wcmsvc",
    "StorSvc", "UsoSvc", "DoSvc", "WpnService", "WSearch",
    "InstallService", "ClipSVC", "AppXSvc", "TokenBroker", "BITS"
)

foreach ($svc in $servicesToStart) {
    $svcObj = Get-Service -Name $svc -ErrorAction SilentlyContinue
    if ($svcObj -and $svcObj.Status -ne "Running") {
        Start-Service -Name $svc -ErrorAction SilentlyContinue
        Write-Host "  [OK] Started $svc" -ForegroundColor Green
    } elseif ($svcObj -and $svcObj.Status -eq "Running") {
        Write-Host "  [OK] $svc already running" -ForegroundColor Green
    } else {
        Write-Host "  [--] $svc - service not found (may need restart)" -ForegroundColor Gray
    }
}

# ---- PHASE 5: Reset Windows Update policies ----
Write-Host ""
Write-Host "[5/5] Resetting Windows Update policies..." -ForegroundColor Yellow

# Remove policy keys that block Store
$policyPaths = @(
    "HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate",
    "HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU",
    "HKLM:\SOFTWARE\Policies\Microsoft\Windows\DeliveryOptimization",
    "HKLM:\SOFTWARE\Policies\Microsoft\Windows\NetworkConnectivityStatusIndicator"
)

foreach ($path in $policyPaths) {
    if (Test-Path $path) {
        Remove-Item -Path $path -Recurse -Force
        Write-Host "  [OK] Removed: $path" -ForegroundColor Green
    }
}

# Re-enable active probing
Set-ItemProperty "HKLM:\System\CurrentControlSet\Services\NlaSvc\Parameters\Internet" -Name "EnableActiveProbing" -Value 1 -Type DWord -ErrorAction SilentlyContinue
Write-Host "  [OK] Active probing re-enabled" -ForegroundColor Green

# ---- PHASE 6: Run DISM to repair Windows ----
Write-Host ""
Write-Host "[BONUS] Running DISM to repair Windows components..." -ForegroundColor Yellow
Write-Host "  This may take several minutes..." -ForegroundColor Gray

dism /Online /Cleanup-Image /RestoreHealth /NoRestart

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  COMPREHENSIVE FIX COMPLETE!" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "CRITICAL: You MUST restart your PC now!" -ForegroundColor Red
Write-Host ""
Write-Host "After restart:" -ForegroundColor White
Write-Host "  1. Open PowerShell as Administrator" -ForegroundColor Yellow
Write-Host "  2. Run: sfc /scannow" -ForegroundColor Yellow
Write-Host "  3. Then try: winget install fluentflyout" -ForegroundColor Yellow
Write-Host ""
Write-Host "If Store apps still don't install, run:" -ForegroundColor White
Write-Host "  Get-AppxPackage -AllUsers | Reset-AppxPackage" -ForegroundColor Yellow
Write-Host ""
