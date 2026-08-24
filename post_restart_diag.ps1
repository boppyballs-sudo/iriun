Write-Host "=== Post-Restart Diagnostics ===" -ForegroundColor Cyan
Write-Host ""

# 1. Services
Write-Host "[1] Critical Services:" -ForegroundColor Yellow
$svcs = @("wuauserv","BITS","UsoSvc","DoSvc","InstallService","ClipSVC","AppXSvc","CDPSvc","CDPUserSvc","WpnService","TokenBroker","Audiosrv","AudioEndpointBuilder","BFE","EventSystem","RpcSs","DcomLaunch")
foreach ($s in $svcs) {
    $svc = Get-Service -Name $s -ErrorAction SilentlyContinue
    if ($svc) {
        $color = if ($svc.Status -eq "Running") {"Green"} elseif ($svc.StartType -eq "Disabled") {"Red"} else {"Yellow"}
        Write-Host "  $s : $($svc.Status) ($($svc.StartType))" -ForegroundColor $color
    } else {
        Write-Host "  $s : NOT FOUND" -ForegroundColor Red
    }
}

Write-Host ""

# 2. Media Player
Write-Host "[2] Media Player App:" -ForegroundColor Yellow
$zune = Get-AppxPackage -Name "*ZuneMusic*" -ErrorAction SilentlyContinue
if ($zune) {
    Write-Host "  Name: $($zune.Name)" -ForegroundColor White
    Write-Host "  Version: $($zune.Version)" -ForegroundColor White
    Write-Host "  Status: $($zune.Status)" -ForegroundColor White
    Write-Host "  InstallLocation: $($zune.InstallLocation)" -ForegroundColor White
    
    # Check if the exe exists
    $exePath = Join-Path $zune.InstallLocation "Microsoft.Media.Player.exe"
    if (Test-Path $exePath) {
        Write-Host "  EXE exists: YES" -ForegroundColor Green
    } else {
        Write-Host "  EXE exists: NO" -ForegroundColor Red
        Get-ChildItem $zune.InstallLocation -Filter "*.exe" -ErrorAction SilentlyContinue | ForEach-Object {
            Write-Host "    Found: $($_.Name)" -ForegroundColor Gray
        }
    }
} else {
    Write-Host "  NOT INSTALLED" -ForegroundColor Red
}

Write-Host ""

# 3. Store error check
Write-Host "[3] Windows Store:" -ForegroundColor Yellow
$store = Get-AppxPackage -Name "*WindowsStore*" -ErrorAction SilentlyContinue
if ($store) {
    Write-Host "  Store installed: $($store.Version)" -ForegroundColor Green
} else {
    Write-Host "  Store NOT installed" -ForegroundColor Red
}

# Check Store services
$storeSvc = Get-Service -Name "InstallService" -ErrorAction SilentlyContinue
Write-Host "  InstallService: $($storeSvc.Status) ($($storeSvc.StartType))" -ForegroundColor $(if ($storeSvc.Status -eq "Running") {"Green"} else {"Red"})

Write-Host ""

# 4. Windhawk
Write-Host "[4] Windhawk:" -ForegroundColor Yellow
$wh = Get-Process -Name "windhawk" -ErrorAction SilentlyContinue
if ($wh) {
    Write-Host "  Running ($($wh.Count) processes)" -ForegroundColor Green
} else {
    Write-Host "  NOT running" -ForegroundColor Red
}

Write-Host ""

# 5. Spotify
Write-Host "[5] Spotify:" -ForegroundColor Yellow
$sp = Get-Process -Name "Spotify" -ErrorAction SilentlyContinue
if ($sp) {
    Write-Host "  Running ($($sp.Count) processes)" -ForegroundColor Green
    $titles = $sp | Where-Object { $_.MainWindowTitle -ne "" }
    foreach ($t in $titles) {
        Write-Host "  Playing: $($t.MainWindowTitle)" -ForegroundColor Cyan
    }
} else {
    Write-Host "  NOT running" -ForegroundColor Yellow
}

Write-Host ""

# 6. Background apps
Write-Host "[6] Background Apps:" -ForegroundColor Yellow
$baa = Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications" -ErrorAction SilentlyContinue
Write-Host "  GlobalUserDisabled: $($baa.GlobalUserDisabled)" -ForegroundColor $(if ($baa.GlobalUserDisabled -eq 1) {"Red"} else {"Green"})

Write-Host ""

# 7. AppX deployment check
Write-Host "[7] AppX Deployment:" -ForegroundColor Yellow
$appxSvc = Get-Service -Name "AppXSvc" -ErrorAction SilentlyContinue
$clipSvc = Get-Service -Name "ClipSVC" -ErrorAction SilentlyContinue
Write-Host "  AppXSvc: $($appxSvc.Status) ($($appxSvc.StartType))" -ForegroundColor $(if ($appxSvc.Status -eq "Running") {"Green"} else {"Yellow"})
Write-Host "  ClipSVC: $($clipSvc.Status) ($($clipSvc.StartType))" -ForegroundColor $(if ($clipSvc.Status -eq "Running") {"Green"} else {"Yellow"})

Write-Host ""
Write-Host "=== Diagnostics Complete ===" -ForegroundColor Cyan
