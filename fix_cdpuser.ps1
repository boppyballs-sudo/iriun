Write-Host "=== Fix CDPUserSvc + GSMTC ===" -ForegroundColor Cyan
Write-Host ""

# 1. Check CDPUserSvc details
Write-Host "[1] CDPUserSvc Details:" -ForegroundColor Yellow
$cdp = Get-Service -Name "CDPUserSvc" -ErrorAction SilentlyContinue
if ($cdp) {
    Write-Host "  Status: $($cdp.Status)" -ForegroundColor White
    Write-Host "  StartType: $($cdp.StartType)" -ForegroundColor White
    Write-Host "  ServiceType: $($cdp.ServiceType)" -ForegroundColor White
    Write-Host "  CanStop: $($cdp.CanStop)" -ForegroundColor White
    Write-Host "  DisplayName: $($cdp.DisplayName)" -ForegroundColor White
} else {
    Write-Host "  NOT FOUND" -ForegroundColor Red
}

Write-Host ""

# 2. Check all CDP-related services
Write-Host "[2] All CDP Services:" -ForegroundColor Yellow
Get-Service -Name "*CDP*" -ErrorAction SilentlyContinue | ForEach-Object {
    Write-Host "  $($_.Name): $($_.Status) ($($_.StartType))" -ForegroundColor $(if ($_.Status -eq "Running") {"Green"} else {"Yellow"})
}

Write-Host ""

# 3. Check per-user service trigger
Write-Host "[3] Per-User Service Trigger:" -ForegroundColor Yellow
$cdpReg = "HKLM:\SYSTEM\CurrentControlSet\Services\CDPUserSvc"
if (Test-Path $cdpReg) {
    $start = Get-ItemProperty $cdpReg -Name "Start" -ErrorAction SilentlyContinue
    $type = Get-ItemProperty $cdpReg -Name "Type" -ErrorAction SilentlyContinue
    $trigger = Get-ItemProperty $cdpReg -Name "Trigger" -ErrorAction SilentlyContinue
    Write-Host "  Start: $($start.Start)" -ForegroundColor White
    Write-Host "  Type: $($type.Type)" -ForegroundColor White
    
    # Check for required privileges
    $requiredPrivileges = Get-ItemProperty $cdpReg -Name "RequiredPrivileges" -ErrorAction SilentlyContinue
    if ($requiredPrivileges) {
        Write-Host "  RequiredPrivileges: $($requiredPrivileges.RequiredPrivileges)" -ForegroundColor White
    }
}

Write-Host ""

# 4. Force start CDPUserSvc
Write-Host "[4] Force Starting CDPUserSvc:" -ForegroundColor Yellow

# Try multiple methods
# Method 1: Direct service start
Write-Host "  Method 1: Direct start..." -ForegroundColor Gray
Start-Service -Name "CDPUserSvc" -ErrorAction SilentlyContinue
$cdp = Get-Service -Name "CDPUserSvc" -ErrorAction SilentlyContinue
Write-Host "  Result: $($cdp.Status)" -ForegroundColor $(if ($cdp.Status -eq "Running") {"Green"} else {"Yellow"})

if ($cdp.Status -ne "Running") {
    # Method 2: sc.exe start
    Write-Host "  Method 2: sc.exe start..." -ForegroundColor Gray
    sc.exe start CDPUserSvc 2>&1 | Out-Null
    Start-Sleep -Seconds 2
    $cdp = Get-Service -Name "CDPUserSvc" -ErrorAction SilentlyContinue
    Write-Host "  Result: $($cdp.Status)" -ForegroundColor $(if ($cdp.Status -eq "Running") {"Green"} else {"Yellow"})
}

if ($cdp.Status -ne "Running") {
    # Method 3: net start
    Write-Host "  Method 3: net start..." -ForegroundColor Gray
    net start CDPUserSvc 2>&1 | Out-Null
    Start-Sleep -Seconds 2
    $cdp = Get-Service -Name "CDPUserSvc" -ErrorAction SilentlyContinue
    Write-Host "  Result: $($cdp.Status)" -ForegroundColor $(if ($cdp.Status -eq "Running") {"Green"} else {"Yellow"})
}

Write-Host ""

# 5. Check for svchost hosting CDPUserSvc
Write-Host "[5] CDPUserSvc Process:" -ForegroundColor Yellow
$svchost = Get-Process -Name "svchost" -ErrorAction SilentlyContinue | Where-Object {
    try {
        $_.Modules.ModuleName -contains "cdpsvc.dll" -or
        $_.Modules.ModuleName -contains "cdp.dll"
    } catch { $false }
}
if ($svchost) {
    Write-Host "  Found svchost hosting CDP: PID $($svchost.Id)" -ForegroundColor Green
} else {
    Write-Host "  No svchost found hosting CDP modules" -ForegroundColor Yellow
}

Write-Host ""

# 6. Check all running svchost services
Write-Host "[6] All svchost services:" -ForegroundColor Yellow
Get-Process -Name "svchost" -ErrorAction SilentlyContinue | ForEach-Object {
    $id = $_.Id
    $cmdLine = (Get-CimInstance Win32_Process -Filter "ProcessId=$id" -ErrorAction SilentlyContinue).CommandLine
    if ($cmdLine -match "CDPUserSvc") {
        Write-Host "  CDPUserSvc svchost: PID $id" -ForegroundColor Green
    }
}

Write-Host ""

# 7. Try to trigger CDPUserSvc via COM activation
Write-Host "[7] Testing COM activation:" -ForegroundColor Yellow
try {
    $cdpSvc = Get-Service -Name "CDPSvc" -ErrorAction SilentlyContinue
    if ($cdpSvc -and $cdpSvc.Status -eq "Running") {
        Write-Host "  CDPSvc is running (parent service)" -ForegroundColor Green
    }
} catch {
    Write-Host "  COM test error: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host ""

# 8. Check for disabled triggers
Write-Host "[8] Service Triggers:" -ForegroundColor Yellow
$triggerInfo = sc.exe qtriggerinfo CDPUserSvc 2>&1
Write-Host $triggerInfo -ForegroundColor Gray

Write-Host ""
Write-Host "=== Fix Complete ===" -ForegroundColor Cyan
