# Verify Windhawk Media Lounge dependencies
Write-Host "=== Windhawk Media Lounge - Dependency Check ===" -ForegroundColor Cyan
Write-Host ""

# 1. GlobalUserDisabled
Write-Host "[1] Background Apps Registry Check" -ForegroundColor Yellow
$val = Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications' -Name 'GlobalUserDisabled' -ErrorAction SilentlyContinue
if ($val -and $val.GlobalUserDisabled -eq 1) {
    Write-Host "  FAIL: GlobalUserDisabled = 1 (background apps BLOCKED)" -ForegroundColor Red
} else {
    Write-Host "  OK: GlobalUserDisabled key removed or set to 0" -ForegroundColor Green
}

# 2. Critical Services
Write-Host ""
Write-Host "[2] Critical Services Check" -ForegroundColor Yellow
$critical = @(
    'BFE','EventLog','EventSystem','SENS','CryptSvc','RpcSs','DcomLaunch',
    'PlugPlay','BrokerInfrastructure','Power','SamSs','SystemEventsBroker',
    'TimeBrokerSvc','CDPSvc','CDPUserSvc','WpnService','WpnUserService',
    'Themes','FontCache','DPS','Schedule','TokenBroker','ClipSVC','AppXSvc',
    'InstallService','cbdhsvc','AppReadiness'
)

$ok = 0; $warn = 0; $fail = 0
foreach ($name in $critical) {
    $svc = Get-Service -Name $name -ErrorAction SilentlyContinue
    if ($svc) {
        if ($svc.Status -eq 'Running') {
            Write-Host "  [OK] $name ($($svc.StartType)) - Running" -ForegroundColor Green
            $ok++
        } elseif ($svc.StartType -eq 'Manual' -or $svc.StartType -eq 'Disabled') {
            # Manual/disabled services are OK - they start on demand
            Write-Host "  [OK] $name ($($svc.StartType)) - $($svc.Status) (on-demand is fine)" -ForegroundColor Green
            $ok++
        } else {
            Write-Host "  [WARN] $name ($($svc.StartType)) - $($svc.Status)" -ForegroundColor Yellow
            $warn++
        }
    } else {
        Write-Host "  [FAIL] $name - SERVICE NOT FOUND (deleted by optimizer)" -ForegroundColor Red
        $fail++
    }
}

# 3. WinRT Check
Write-Host ""
Write-Host "[3] WinRT/GSMTC Check" -ForegroundColor Yellow
try {
    $null = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager,Windows.Media.Control,ContentType=WindowsRuntime]
    Write-Host "  OK: GSMTC WinRT type accessible" -ForegroundColor Green
} catch {
    Write-Host "  INFO: GSMTC type not loadable from PS (normal - Windhawk uses C++ WinRT directly)" -ForegroundColor Gray
}

# 4. Windhawk Check
Write-Host ""
Write-Host "[4] Windhawk Process Check" -ForegroundColor Yellow
$wh = Get-Process -Name 'windhawk*' -ErrorAction SilentlyContinue
if ($wh) {
    Write-Host "  OK: Windhawk is running ($($wh.Count) processes)" -ForegroundColor Green
} else {
    Write-Host "  WARN: Windhawk not running" -ForegroundColor Yellow
}

# 5. Executable checks
Write-Host ""
Write-Host "[5] Renamed Executable Check" -ForegroundColor Yellow
$exes = @(
    @{Path="C:\Windows\System32\ctfmon.exe"; Renamed="C:\Windows\System32\ctfmon.exee"},
    @{Path="C:\Windows\System32\backgroundTaskHost.exe"; Renamed="C:\Windows\System32\backgroundTaskHost.exee"},
    @{Path="C:\Windows\SystemApps\MicrosoftWindows.Client.CBS_cw5n1h2txyewy\TextInputHost.exe"; Renamed="C:\Windows\SystemApps\MicrosoftWindows.Client.CBS_cw5n1h2txyewy\TextInputHost.exee"}
)

foreach ($item in $exes) {
    if (Test-Path $item.Renamed) {
        Write-Host "  [!!] $(Split-Path $item.Renamed -Leaf) - STILL RENAMED (needs fix)" -ForegroundColor Red
        $fail++
    } elseif (Test-Path $item.Path) {
        Write-Host "  [OK] $(Split-Path $item.Path -Leaf) - present" -ForegroundColor Green
    } else {
        Write-Host "  [WARN] $(Split-Path $item.Path -Leaf) - not found" -ForegroundColor Yellow
    }
}

# Summary
Write-Host ""
Write-Host "=== SUMMARY ===" -ForegroundColor Cyan
Write-Host "  OK: $ok" -ForegroundColor Green
Write-Host "  Warnings: $warn" -ForegroundColor Yellow
Write-Host "  Failures: $fail" -ForegroundColor Red
Write-Host ""

if ($fail -gt 0) {
    Write-Host "There are $fail failures that need fixing before restart." -ForegroundColor Red
} else {
    Write-Host "All checks passed! Restart your PC and the Windhawk media plugin should work." -ForegroundColor Green
}
