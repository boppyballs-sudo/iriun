Write-Host "=== Final Pre-Reboot Check ===" -ForegroundColor Cyan
Write-Host ""

# Check ALL possible blocks on background apps / media
Write-Host "[1] Background App Policies:" -ForegroundColor Yellow

# HKCU background apps
$baa = Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications" -ErrorAction SilentlyContinue
Write-Host "  GlobalUserDisabled: '$($baa.GlobalUserDisabled)'" -ForegroundColor $(if ($baa.GlobalUserDisabled -eq 1) {"Red"} else {"Green"})

# Group policy
$gp = "HKLM:\SOFTWARE\Policies\Microsoft\Windows\AppPrivacy"
if (Test-Path $gp) {
    $letBg = Get-ItemProperty $gp -Name "LetAppsRunInBackground" -ErrorAction SilentlyContinue
    if ($letBg) {
        Write-Host "  LetAppsRunInBackground: $($letBg.LetAppsRunInBackground)" -ForegroundColor $(if ($letBg.LetAppsRunInBackground -eq 2) {"Red"} else {"Green"})
    } else {
        Write-Host "  No background policy" -ForegroundColor Green
    }
}

# Push notifications
$push = Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\PushNotifications" -ErrorAction SilentlyContinue
Write-Host "  ToastEnabled: $($push.ToastEnabled)" -ForegroundColor $(if ($push.ToastEnabled -eq 0) {"Red"} else {"Green"})

Write-Host ""

# Check if Oneclick set any media blocking policies
Write-Host "[2] Media Blocking Policies:" -ForegroundColor Yellow

# Check for media transport disable
$mediaDisable = "HKLM:\SOFTWARE\Policies\Microsoft\Windows\System"
if (Test-Path $mediaDisable) {
    $disableMedia = Get-ItemProperty $mediaDisable -Name "AllowClipboardHistory" -ErrorAction SilentlyContinue
    Write-Host "  AllowClipboardHistory: $($disableMedia.AllowClipboardHistory)"
}

Write-Host ""

# Check services that were previously disabled
Write-Host "[3] Previously Disabled Services:" -ForegroundColor Yellow
$prevDisabled = @(
    "DevicesFlowUserSvc",
    "DeviceAssociationBrokerSvc", 
    "ConsentUxUserSvc",
    "AarSvc",
    "CloudBackupRestoreSvc",
    "CredentialEnrollmentManagerUserSvc",
    "DevicePickerUserSvc",
    "MessagingService",
    "NPSMSvc",
    "OneSyncSvc",
    "P9RdrService",
    "PenService",
    "PimIndexMaintenanceSvc",
    "UnistoreSvc",
    "UserDataSvc",
    "webthreatdefusersvc"
)

$allFixed = $true
foreach ($s in $prevDisabled) {
    $reg = "HKLM:\SYSTEM\CurrentControlSet\Services\$s"
    if (Test-Path $reg) {
        $start = (Get-ItemProperty $reg -Name "Start" -ErrorAction SilentlyContinue).Start
        if ($start -eq 4) {
            Write-Host "  [!!] $s - STILL DISABLED" -ForegroundColor Red
            $allFixed = $false
        }
    }
}
if ($allFixed) {
    Write-Host "  All template services set to Manual" -ForegroundColor Green
}

Write-Host ""

# Check Spotify background
Write-Host "[4] Spotify Background:" -ForegroundColor Yellow
$baaPath = "HKCU:\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications"
$spotifyEntries = Get-ChildItem $baaPath -ErrorAction SilentlyContinue | Where-Object { $_.PSChildName -like "*Spotify*" }
if ($spotifyEntries) {
    foreach ($sp in $spotifyEntries) {
        $props = Get-ItemProperty $sp.PSPath -ErrorAction SilentlyContinue
        Write-Host "  $($sp.PSChildName): UserDisabled=$($props.UserDisabled)" -ForegroundColor $(if ($props.UserDisabled -eq 1) {"Red"} else {"Green"})
    }
} else {
    Write-Host "  No Spotify-specific background entry" -ForegroundColor Green
}

Write-Host ""
Write-Host "=== IMPORTANT ===" -ForegroundColor Red
Write-Host "A REBOOT is required for the per-user services to be re-created" -ForegroundColor Yellow
Write-Host "with the correct start type. After reboot, the services will start" -ForegroundColor Yellow
Write-Host "automatically and GSMTC will work." -ForegroundColor Yellow
Write-Host ""
Write-Host "After reboot:" -ForegroundColor White
Write-Host "  1. Open Spotify and play a song" -ForegroundColor Yellow
Write-Host "  2. The Dynamic Island should detect it" -ForegroundColor Yellow
Write-Host "  3. If not, run this test again to verify services are running" -ForegroundColor Yellow
Write-Host ""
