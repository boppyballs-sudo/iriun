# Force-recreate zombie per-user services and test GSMTC
$ErrorActionPreference = "SilentlyContinue"

Write-Host "=== Force-Fix Zombie Services ===" -ForegroundColor Cyan
Write-Host ""

# The 5 zombie services from Process Destroyer
$zombieServices = @(
    @{Name="CDPUserSvc"; Desc="Connected Devices Platform User"; Group="UnistackSvcGroup"},
    @{Name="cbdhsvc"; Desc="Clipboard User Service"; Group="CDPSvcGroup"},
    @{Name="WpnUserService"; Desc="Windows Push Notifications User"; Group="netsvcs"},
    @{Name="PimIndexMaintenanceSvc"; Desc="PIM Index Maintenance"; Group="UnistackSvcGroup"},
    @{Name="OneSyncSvc"; Desc="Sync Host"; Group="UnistackSvcGroup"}
)

foreach ($svc in $zombieServices) {
    Write-Host "Processing $($svc.Name) ($($svc.Desc))..." -ForegroundColor Yellow
    
    # Check current state
    $query = sc.exe query $svc.Name 2>&1 | Out-String
    
    if ($query -match "1077") {
        Write-Host "  State: Marked for deletion (1077)" -ForegroundColor Red
        
        # Try to delete the service entry from SCM database
        Write-Host "  Attempting sc.exe delete..." -ForegroundColor Gray
        $deleteResult = sc.exe delete $svc.Name 2>&1
        Write-Host "  Delete result: $deleteResult" -ForegroundColor Gray
        
        # Wait a moment
        Start-Sleep -Milliseconds 500
        
        # Check if it's gone
        $query2 = sc.exe query $svc.Name 2>&1 | Out-String
        if ($query2 -match "1060") {
            Write-Host "  Service entry removed successfully" -ForegroundColor Green
            
            # Now try to trigger recreation via sc trigger
            # Per-user services are recreated by SCM when triggered
            Write-Host "  Waiting for SCM to recreate service..." -ForegroundColor Gray
            Start-Sleep -Seconds 2
            
            $query3 = sc.exe query $svc.Name 2>&1 | Out-String
            if ($query3 -match "1060") {
                Write-Host "  Service NOT recreated (will be recreated on restart)" -ForegroundColor Yellow
            } elseif ($query3 -match "STOPPED") {
                Write-Host "  Service recreated! Status: STOPPED" -ForegroundColor Green
            } else {
                Write-Host "  Status: $query3" -ForegroundColor Gray
            }
        } elseif ($query2 -match "1077") {
            Write-Host "  Still marked for deletion (needs restart)" -ForegroundColor Red
        } else {
            Write-Host "  Status after delete: $query2" -ForegroundColor Gray
        }
    } elseif ($query -match "RUNNING") {
        Write-Host "  Already running" -ForegroundColor Green
    } elseif ($query -match "STOPPED") {
        Write-Host "  Stopped (but not zombie) - attempting start..." -ForegroundColor Yellow
        sc.exe start $svc.Name 2>&1 | Out-Null
        Write-Host "  Start result: $?" -ForegroundColor Gray
    } else {
        Write-Host "  Status: $query" -ForegroundColor Gray
    }
    Write-Host ""
}

# Now try to trigger per-user service creation via RPC
Write-Host "=== Triggering Per-User Service Creation ===" -ForegroundColor Cyan
Write-Host ""

# The SCM creates per-user services when their trigger event fires
# We can try to manually trigger the service trigger
foreach ($svc in $zombieServices) {
    $result = sc.exe triggerinfo $svc.Name 2>&1 | Out-String
    if ($result -match "START") {
        Write-Host "$($svc.Name) has trigger start" -ForegroundColor Gray
    }
}

# Try starting the parent/shared services
Write-Host ""
Write-Host "Starting parent services..." -ForegroundColor Yellow
$parentServices = @("CDPSvc", "WpnService", "EventSystem", "RpcSs", "DcomLaunch")
foreach ($name in $parentServices) {
    $svc = Get-Service -Name $name -ErrorAction SilentlyContinue
    if ($svc -and $svc.Status -ne "Running") {
        Start-Service -Name $name -ErrorAction SilentlyContinue
        $svc = Get-Service -Name $name -ErrorAction SilentlyContinue
        Write-Host "  $name : $($svc.Status)" -ForegroundColor $(if ($svc.Status -eq "Running") {"Green"} else {"Yellow"})
    } elseif ($svc) {
        Write-Host "  $name : already running" -ForegroundColor Green
    }
}

Write-Host ""
Write-Host "=== Final Status Check ===" -ForegroundColor Cyan
foreach ($svc in $zombieServices) {
    $s = Get-Service -Name $svc.Name -ErrorAction SilentlyContinue
    if ($s) {
        $query = sc.exe query $svc.Name 2>&1 | Out-String
        if ($query -match "1077") {
            Write-Host "  [!!] $($svc.Name) - STILL zombie (restart required)" -ForegroundColor Red
        } else {
            Write-Host "  [OK] $($svc.Name) - $($s.Status)" -ForegroundColor Green
        }
    } else {
        Write-Host "  [!!] $($svc.Name) - DELETED (restart required to recreate)" -ForegroundColor Red
    }
}
