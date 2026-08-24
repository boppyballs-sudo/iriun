Write-Host "=== Additional Checks ===" -ForegroundColor Cyan
Write-Host ""

# 1. Background App Policy
Write-Host "[1] Background App Policy:" -ForegroundColor Yellow
$policyPath = "HKLM:\SOFTWARE\Policies\Microsoft\Windows\AppPrivacy"
if (Test-Path $policyPath) {
    $letBg = Get-ItemProperty $policyPath -Name "LetAppsRunInBackground" -ErrorAction SilentlyContinue
    if ($letBg -and $letBg.LetAppsRunInBackground -eq 2) {
        Write-Host "  FAIL: Group Policy Force Deny background apps" -ForegroundColor Red
    } else {
        Write-Host "  OK: No policy blocking" -ForegroundColor Green
    }
} else {
    Write-Host "  OK: No AppPrivacy policy key" -ForegroundColor Green
}

Write-Host ""

# 2. Spotify Background Permission
Write-Host "[2] Spotify Background Permission:" -ForegroundColor Yellow
$baaPath = "HKCU:\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications"
Get-ChildItem $baaPath -ErrorAction SilentlyContinue | ForEach-Object {
    $props = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
    if ($props.UserDisabled -eq 1) {
        Write-Host "  BLOCKED: $($_.PSChildName)" -ForegroundColor Red
    }
}
$spotifyBg = Get-ItemProperty "$baaPath\SpotifyAB.SpotifyMusic_zpdnekdrzrea0" -ErrorAction SilentlyContinue
if ($spotifyBg) {
    Write-Host "  Spotify setting: UserDisabled=$($spotifyBg.UserDisabled)"
} else {
    Write-Host "  No per-app Spotify background entry found"
}

Write-Host ""

# 3. Toast Notifications
Write-Host "[3] Toast Notifications:" -ForegroundColor Yellow
$push = Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\PushNotifications" -ErrorAction SilentlyContinue
if ($push.ToastEnabled -eq 0) {
    Write-Host "  FAIL: ToastEnabled = 0" -ForegroundColor Red
} else {
    Write-Host "  OK: ToastEnabled = 1 or not set" -ForegroundColor Green
}

Write-Host ""

# 4. Connected Devices Platform
Write-Host "[4] Connected Devices Platform:" -ForegroundColor Yellow
$cdpSvc = Get-Service -Name "CDPSvc" -ErrorAction SilentlyContinue
if ($cdpSvc) {
    Write-Host "  CDPSvc: $($cdpSvc.Status) ($($cdpSvc.StartType))"
}
$cdpUser = Get-Service -Name "CDPUserSvc" -ErrorAction SilentlyContinue
if ($cdpUser) {
    Write-Host "  CDPUserSvc: $($cdpUser.Status) ($($cdpUser.StartType))"
}

Write-Host ""

# 5. Media Registry
Write-Host "[5] Media Registry:" -ForegroundColor Yellow
$winrtMedia = "HKLM:\SOFTWARE\Microsoft\WindowsRuntime\ActivatableClassId\Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager"
if (Test-Path $winrtMedia) {
    Write-Host "  GSMTC WinRT class registered" -ForegroundColor Green
} else {
    Write-Host "  GSMTC WinRT class NOT registered" -ForegroundColor Red
}

Write-Host ""

# 6. Windhawk Mod Status
Write-Host "[6] Windhawk Mod Status:" -ForegroundColor Yellow
$whPath = "C:\Program Files\Windhawk"
if (Test-Path $whPath) {
    Write-Host "  Windhawk installed at $whPath"
    $modsPath = Join-Path $whPath "mods"
    if (Test-Path $modsPath) {
        Get-ChildItem $modsPath -ErrorAction SilentlyContinue | ForEach-Object {
            Write-Host "  Mod: $($_.Name)"
        }
    } else {
        Write-Host "  No mods directory found"
    }
} else {
    Write-Host "  Windhawk not found at default path"
}

Write-Host ""

# 7. Content Delivery Manager
Write-Host "[7] Content Delivery Manager:" -ForegroundColor Yellow
$cdm = Get-ItemProperty "HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\ContentDeliveryManager" -ErrorAction SilentlyContinue
Write-Host "  SilentInstalledAppsEnabled = $($cdm.SilentInstalledAppsEnabled)"

Write-Host ""

# 8. Check for Oneclick registry damage
Write-Host "[8] Oneclick Registry Damage:" -ForegroundColor Yellow
$bgProps = Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications" -ErrorAction SilentlyContinue
$allProps = $bgProps.PSObject.Properties | Where-Object { $_.Name -notlike "PS*" }
foreach ($p in $allProps) {
    Write-Host "  $($p.Name) = $($p.Value)"
}

Write-Host ""
Write-Host "=== Additional Checks Complete ===" -ForegroundColor Cyan
