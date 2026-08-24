Write-Host "=== GSMTC/Spotify Diagnostic ===" -ForegroundColor Cyan
Write-Host ""

# 1. Background Apps
Write-Host "[1] Background Apps:" -ForegroundColor Yellow
$baa = Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications' -ErrorAction SilentlyContinue
if ($baa.GlobalUserDisabled -eq 1) {
    Write-Host "  FAIL: GlobalUserDisabled = 1" -ForegroundColor Red
} else {
    Write-Host "  OK: GlobalUserDisabled not set" -ForegroundColor Green
}

Write-Host ""

# 2. Critical Services
Write-Host "[2] Critical Services:" -ForegroundColor Yellow
$svcs = @(
    'BFE','EventLog','EventSystem','SENS','CryptSvc','RpcSs','DcomLaunch',
    'BrokerInfrastructure','SystemEventsBroker','TimeBrokerSvc',
    'CDPSvc','CDPUserSvc','WpnService','WpnUserService','TokenBroker',
    'Themes','FontCache','DPS','Schedule','Audiosrv','AudioEndpointBuilder',
    'cbdhsvc','ClipSVC','AppXSvc','InstallService'
)
foreach ($s in $svcs) {
    $svc = Get-Service -Name $s -ErrorAction SilentlyContinue
    if ($svc) {
        if ($svc.Status -eq 'Running') {
            Write-Host "  [OK] $s - Running" -ForegroundColor Green
        } elseif ($svc.StartType -eq 'Disabled') {
            Write-Host "  [!!] $s - DISABLED" -ForegroundColor Red
        } else {
            Write-Host "  [--] $s - $($svc.Status) ($($svc.StartType))" -ForegroundColor Yellow
        }
    } else {
        Write-Host "  [FAIL] $s - NOT FOUND" -ForegroundColor Red
    }
}

Write-Host ""

# 3. Spotify Process
Write-Host "[3] Spotify Process:" -ForegroundColor Yellow
$sp = Get-Process -Name 'Spotify' -ErrorAction SilentlyContinue
if ($sp) {
    Write-Host "  Spotify running ($($sp.Count) processes)" -ForegroundColor Green
} else {
    Write-Host "  Spotify NOT running" -ForegroundColor Yellow
}

Write-Host ""

# 4. Windhawk Process
Write-Host "[4] Windhawk Process:" -ForegroundColor Yellow
$wh = Get-Process -Name 'windhawk*' -ErrorAction SilentlyContinue
if ($wh) {
    Write-Host "  Windhawk running ($($wh.Count) processes)" -ForegroundColor Green
} else {
    Write-Host "  Windhawk NOT running" -ForegroundColor Yellow
}

Write-Host ""

# 5. GSMTC Test
Write-Host "[5] GSMTC Test:" -ForegroundColor Yellow
try {
    Add-Type -AssemblyName System.Runtime.WindowsRuntime -ErrorAction Stop
    $null = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager,Windows.Media.Control,ContentType=WindowsRuntime]
    Write-Host "  GSMTC type loaded" -ForegroundColor Green

    $asyncOp = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager]::RequestAsync()
    $sessionManager = $asyncOp.GetAwaiter().GetResult()
    if ($sessionManager) {
        Write-Host "  SessionManager obtained" -ForegroundColor Green
        $sessions = $sessionManager.GetSessions()
        Write-Host "  Active sessions: $($sessions.Count)" -ForegroundColor Cyan
        foreach ($sess in $sessions) {
            $props = $sess.TryGetMediaPropertiesAsync().GetAwaiter().GetResult()
            $pb = $sess.GetPlaybackInfo()
            Write-Host "    - $($sess.SourceAppUserModelId): '$($props.Title)' by '$($props.Artist)' [$($pb.PlaybackStatus)]" -ForegroundColor White
        }
        if ($sessions.Count -eq 0) {
            Write-Host "  No media sessions found" -ForegroundColor Red
        }
    } else {
        Write-Host "  Could not get SessionManager" -ForegroundColor Red
    }
} catch {
    Write-Host "  GSMTC test failed: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host ""

# 6. Renamed Executables
Write-Host "[6] Renamed Executables:" -ForegroundColor Yellow
$exes = @(
    @{Path="C:\Windows\System32\ctfmon.exe"; Renamed="C:\Windows\System32\ctfmon.exee"},
    @{Path="C:\Windows\System32\backgroundTaskHost.exe"; Renamed="C:\Windows\System32\backgroundTaskHost.exee"},
    @{Path="C:\Windows\SystemApps\MicrosoftWindows.Client.CBS_cw5n1h2txyewy\TextInputHost.exe"; Renamed="C:\Windows\SystemApps\MicrosoftWindows.Client.CBS_cw5n1h2txyewy\TextInputHost.exee"}
)
foreach ($item in $exes) {
    if (Test-Path $item.Renamed) {
        Write-Host "  [!!] $(Split-Path $item.Renamed -Leaf) - STILL RENAMED" -ForegroundColor Red
    } elseif (Test-Path $item.Path) {
        Write-Host "  [OK] $(Split-Path $item.Path -Leaf) - present" -ForegroundColor Green
    } else {
        Write-Host "  [WARN] $(Split-Path $item.Path -Leaf) - not found" -ForegroundColor Yellow
    }
}

Write-Host ""
Write-Host "=== Diagnostic Complete ===" -ForegroundColor Cyan
