# PROPER GSMTC Test + Fix remaining issues
$ErrorActionPreference = "SilentlyContinue"

Write-Host "=== GSMTC Proper Test ===" -ForegroundColor Cyan
Write-Host ""

# Test 1: Proper async pattern for GSMTC
Write-Host "[Test 1] GSMTC Async Test (proper pattern)" -ForegroundColor Yellow
try {
    # Get the async operation type
    $type = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager,Windows.Media.Control,ContentType=WindowsRuntime]
    
    # Use the proper async pattern
    $op = $type.GetMethod("RequestAsync").Invoke($null, $null)
    
    # Wait for completion
    $awaiter = $op.GetType().GetMethod("GetAwaiter").Invoke($op, $null)
    $awaiterType = $awaiter.GetType()
    
    # Check if completed
    $isCompleted = $awaiterType.GetProperty("IsCompleted").GetValue($awaiter)
    
    if (-not $isCompleted) {
        # Register continuation
        $onCompleted = [Action]{
            # Will complete asynchronously
        }
        $awaiterType.GetMethod("OnCompleted").Invoke($awaiter, @($onCompleted))
        Start-Sleep -Milliseconds 500
    }
    
    $result = $awaiterType.GetMethod("GetResult").Invoke($awaiter, $null)
    
    if ($result) {
        Write-Host "  [OK] SessionManager obtained!" -ForegroundColor Green
        
        # Get sessions
        $sessions = $result.GetSessions()
        Write-Host "  [INFO] Active media sessions: $($sessions.Count)" -ForegroundColor Cyan
        
        if ($sessions.Count -gt 0) {
            foreach ($s in $sessions) {
                $sourceId = $s.SourceAppUserModelId
                $pb = $s.GetPlaybackInfo()
                $status = $pb.PlaybackStatus
                try {
                    $props = $s.TryGetMediaPropertiesAsync()
                    $propAwaiter = $props.GetType().GetMethod("GetAwaiter").Invoke($props, $null)
                    $propResult = $propAwaiter.GetType().GetMethod("GetResult").Invoke($propAwaiter, $null)
                    Write-Host "    - $sourceId : '$($propResult.Title)' by '$($propResult.Artist)' [$status]" -ForegroundColor White
                } catch {
                    Write-Host "    - $sourceId : [could not read props] [$status]" -ForegroundColor White
                }
            }
        } else {
            Write-Host "  [!!] No media sessions detected!" -ForegroundColor Red
            Write-Host "       This means Spotify is NOT registering with GSMTC." -ForegroundColor Red
        }
    }
} catch {
    Write-Host "  [FAIL] $($_.Exception.Message)" -ForegroundColor Red
}

# Test 2: Check Spotify's media session registration
Write-Host ""
Write-Host "[Test 2] Spotify Media Session Registration" -ForegroundColor Yellow

# Check if Spotify is using the old media keys approach vs modern GSMTC
$spotifyProc = Get-Process -Name "Spotify" -ErrorAction SilentlyContinue
if ($spotifyProc) {
    foreach ($p in $spotifyProc) {
        try {
            $modules = $p.Modules | Where-Object { $_.ModuleName -like "*media*" -or $_.ModuleName -like "*winrt*" }
            if ($modules) {
                Write-Host "  [OK] PID $($p.Id) loaded media modules: $($modules.ModuleName -join ', ')" -ForegroundColor Green
            }
        } catch {}
    }
}

# Test 3: Check if BackgroundAccessApplications has Spotify entry
Write-Host ""
Write-Host "[Test 3] Spotify Background Registration" -ForegroundColor Yellow
$baaPath = "HKCU:\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications"
$allApps = Get-ChildItem $baaPath -ErrorAction SilentlyContinue
$spotifyEntries = $allApps | Where-Object { $_.PSChildName -like "*Spotify*" -or $_.PSChildName -like "*spotify*" }
if ($spotifyEntries) {
    foreach ($entry in $spotifyEntries) {
        $props = Get-ItemProperty $entry.PSPath -ErrorAction SilentlyContinue
        Write-Host "  [INFO] $($entry.PSChildName): UserDisabled=$($props.UserDisabled)" -ForegroundColor White
    }
} else {
    Write-Host "  [INFO] No Spotify entry in BackgroundAccessApplications" -ForegroundColor Gray
    Write-Host "       This may be normal for desktop Spotify" -ForegroundColor Gray
}

# Test 4: Check for per-user service issues (CDPUserSvc)
Write-Host ""
Write-Host "[Test 4] Per-User Services" -ForegroundColor Yellow
$perUserServices = @("CDPUserSvc", "cbdhsvc", "WpnUserService", "PimIndexMaintenanceSvc", "OneSyncSvc")
foreach ($name in $perUserServices) {
    $svc = Get-Service -Name $name -ErrorAction SilentlyContinue
    if ($svc) {
        $exitCode = (sc.exe query $name 2>&1 | Select-String "WIN32_EXIT_CODE").ToString()
        if ($exitCode -match "1077") {
            Write-Host "  [WARN] $name - exit code 1077 (marked for deletion, restart fixes)" -ForegroundColor Yellow
        } else {
            Write-Host "  [OK] $name - $($svc.Status)" -ForegroundColor Green
        }
    } else {
        Write-Host "  [!!] $name - NOT FOUND" -ForegroundColor Red
    }
}

# Test 5: Check if Oneclick disabled Background Apps via another method
Write-Host ""
Write-Host "[Test 5] Additional Background App Blocks" -ForegroundColor Yellow

# Check Group Policy
$gpPath = "HKLM:\SOFTWARE\Policies\Microsoft\Windows\AppPrivacy"
if (Test-Path $gpPath) {
    $letBg = Get-ItemProperty $gpPath -Name "LetAppsRunInBackground" -ErrorAction SilentlyContinue
    if ($letBg) {
        Write-Host "  [INFO] LetAppsRunInBackground = $($letBg.LetAppsRunInBackground)" -ForegroundColor $(if ($letBg.LetAppsRunInBackground -eq 2) {"Red"} else {"Gray"})
    }
}

# Check PushNotifications
$pushPath = "HKCU:\Software\Microsoft\Windows\CurrentVersion\PushNotifications"
$push = Get-ItemProperty $pushPath -ErrorAction SilentlyContinue
if ($push -and $push.ToastEnabled -eq 0) {
    Write-Host "  [WARN] Toast notifications disabled (may affect media notifications)" -ForegroundColor Yellow
}

# Test 6: Fix SilentInstalledAppsEnabled
Write-Host ""
Write-Host "[Test 6] Fixing ContentDeliveryManager" -ForegroundColor Yellow
$cdmPath = "HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\ContentDeliveryManager"
Set-ItemProperty $cdmPath -Name "SilentInstalledAppsEnabled" -Value 1 -Type DWord -ErrorAction SilentlyContinue
Write-Host "  [OK] SilentInstalledAppsEnabled set to 1" -ForegroundColor Green

# Re-enable background apps properly
Remove-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications" -Name "GlobalUserDisabled" -ErrorAction SilentlyContinue
Write-Host "  [OK] GlobalUserDisabled removed (if it existed)" -ForegroundColor Green

# Ensure BackgroundAccessApplications allows apps
$baa = Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications" -ErrorAction SilentlyContinue
if ($baa.PSObject.Properties.Name -contains "BackgroundAccessEnabled") {
    if ($baa.BackgroundAccessEnabled -eq 0) {
        Set-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications" -Name "BackgroundAccessEnabled" -Value 1 -Type DWord
        Write-Host "  [OK] BackgroundAccessEnabled set to 1" -ForegroundColor Green
    }
}

Write-Host ""
Write-Host "=== RECOMMENDATIONS ===" -ForegroundColor Cyan
Write-Host "1. Close Spotify completely (Task Manager > kill all Spotify.exe)" -ForegroundColor White
Write-Host "2. Restart your PC (to fix CDPUserSvc 1077 state)" -ForegroundColor White
Write-Host "3. Open Spotify and play a song" -ForegroundColor White
Write-Host "4. Check Windhawk > Taskbar Music Lounge > Logs" -ForegroundColor White
Write-Host ""
Write-Host "If it STILL doesn't work after restart, the issue may be that" -ForegroundColor Yellow
Write-Host "Spotify's desktop app needs to be reinstalled to re-register" -ForegroundColor Yellow
Write-Host "its media session with Windows GSMTC." -ForegroundColor Yellow
Write-Host ""
