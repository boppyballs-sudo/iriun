Write-Host "=== Deep System Check for Windhawk/Overlay ===" -ForegroundColor Cyan
Write-Host ""

# 1. Check for renamed executables (Oneclick/Process Destroyer tactic)
Write-Host "[1] Renamed System Executables:" -ForegroundColor Yellow
$exes = @(
    "C:\Windows\System32\ctfmon.exe",
    "C:\Windows\System32\backgroundTaskHost.exe",
    "C:\Windows\System32\RuntimeBroker.exe",
    "C:\Windows\System32\dllhost.exe",
    "C:\Windows\System32\sihost.exe",
    "C:\Windows\System32\taskhostw.exe"
)
foreach ($exe in $exes) {
    $renamed = $exe + "e"
    if (Test-Path $renamed) {
        Write-Host "  [!!] RENAMED: $(Split-Path $exe -Leaf) -> $(Split-Path $renamed -Leaf)" -ForegroundColor Red
    } elseif (Test-Path $exe) {
        Write-Host "  [OK] $(Split-Path $exe -Leaf) - present" -ForegroundColor Green
    } else {
        Write-Host "  [WARN] $(Split-Path $exe -Leaf) - not found" -ForegroundColor Yellow
    }
}

Write-Host ""

# 2. DWM (Desktop Window Manager) check
Write-Host "[2] Desktop Window Manager:" -ForegroundColor Yellow
$dwm = Get-Process -Name "dwm" -ErrorAction SilentlyContinue
if ($dwm) {
    Write-Host "  [OK] DWM running (PID: $($dwm.Id))" -ForegroundColor Green
} else {
    Write-Host "  [FAIL] DWM NOT running" -ForegroundColor Red
}

Write-Host ""

# 3. RuntimeBroker check
Write-Host "[3] RuntimeBroker:" -ForegroundColor Yellow
$rb = Get-Process -Name "RuntimeBroker" -ErrorAction SilentlyContinue
if ($rb) {
    Write-Host "  [OK] RuntimeBroker running ($($rb.Count) instances)" -ForegroundColor Green
} else {
    Write-Host "  [WARN] RuntimeBroker not running" -ForegroundColor Yellow
}

Write-Host ""

# 4. Shell Experience Host
Write-Host "[4] Shell Experience Host:" -ForegroundColor Yellow
$seh = Get-Process -Name "ShellExperienceHost" -ErrorAction SilentlyContinue
if ($seh) {
    Write-Host "  [OK] ShellExperienceHost running" -ForegroundColor Green
} else {
    Write-Host "  [WARN] ShellExperienceHost not running" -ForegroundColor Yellow
}

Write-Host ""

# 5. Transparency/Acrylic settings
Write-Host "[5] Visual Effects:" -ForegroundColor Yellow
$transparency = Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize" -ErrorAction SilentlyContinue
Write-Host "  EnableTransparency = $($transparency.EnableTransparency)"
Write-Host "  SystemUsesLightTheme = $($transparency.SystemUsesLightTheme)"
Write-Host "  AppsUseLightTheme = $($transparency.AppsUseLightTheme)"

Write-Host ""

# 6. Animation settings
Write-Host "[6] Animation Settings:" -ForegroundColor Yellow
$anim = Get-ItemProperty "HKCU:\Control Panel\Desktop\WindowMetrics" -ErrorAction SilentlyContinue
$access = Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Accessibility" -ErrorAction SilentlyContinue
Write-Host "  MinAnimate = $($anim.MinAnimate)"

# Check if animations are disabled
$easeOfAccess = Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize" -ErrorAction SilentlyContinue
if ($easeOfAccess.EnableTransparency -eq 0) {
    Write-Host "  [WARN] Transparency disabled - may affect overlay" -ForegroundColor Yellow
}

Write-Host ""

# 7. Check for overlay-blocking settings
Write-Host "[7] Overlay Blocking:" -ForegroundColor Yellow
$gameBar = Get-ItemProperty "HKCU:\Software\Microsoft\GameBar" -ErrorAction SilentlyContinue
if ($gameBar.AllowAutoGameMode -eq 0) {
    Write-Host "  Game Mode disabled" -ForegroundColor Gray
}

# Check topmost window restrictions
$desktopPolicy = Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Policies\Explorer" -ErrorAction SilentlyContinue
if ($desktopPolicy.NoActiveDesktop -eq 1) {
    Write-Host "  [INFO] Active Desktop disabled" -ForegroundColor Gray
}

Write-Host ""

# 8. Check UWP app permissions
Write-Host "[8] UWP/App Permissions:" -ForegroundColor Yellow
$regPath = "HKCU:\Software\Classes\Local Settings\Software\Microsoft\Windows\CurrentVersion\AppContainer\Mappings"
if (Test-Path $regPath) {
    $count = (Get-ChildItem $regPath -ErrorAction SilentlyContinue).Count
    Write-Host "  AppContainer entries: $count" -ForegroundColor Gray
}

Write-Host ""

# 9. COM/DCOM permissions
Write-Host "[9] COM/DCOM:" -ForegroundColor Yellow
$dcom = Get-Service -Name "DcomLaunch" -ErrorAction SilentlyContinue
if ($dcom -and $dcom.Status -eq "Running") {
    Write-Host "  [OK] DCOM Server Process Launcher running" -ForegroundColor Green
} else {
    Write-Host "  [FAIL] DCOM not running" -ForegroundColor Red
}

Write-Host ""

# 10. Check if Windhawk can inject into explorer
Write-Host "[10] Explorer Process:" -ForegroundColor Yellow
$explorer = Get-Process -Name "explorer" -ErrorAction SilentlyContinue
if ($explorer) {
    Write-Host "  [OK] Explorer running (PID: $($explorer.Id))" -ForegroundColor Green
    Write-Host "  StartTime: $($explorer.StartTime)" -ForegroundColor Gray
} else {
    Write-Host "  [FAIL] Explorer NOT running" -ForegroundColor Red
}

Write-Host ""
Write-Host "=== Deep Check Complete ===" -ForegroundColor Cyan
