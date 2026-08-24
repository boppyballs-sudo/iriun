#Requires -RunAsAdministrator
# Logitech Complete Cleanup Script
# Run this in an ELEVATED PowerShell window (Run as Administrator)

$ErrorActionPreference = "Continue"
$logFile = "C:\Users\chris\Desktop\tools\logitech_cleanup_log.txt"
Start-Transcript -Path $logFile -Force

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Logitech Complete Cleanup Script" -ForegroundColor Cyan
Write-Host "  $(Get-Date)" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# ============================================
# STEP 1: Stop and remove Logitech services
# ============================================
Write-Host "[1/6] Stopping and removing Logitech services..." -ForegroundColor Yellow
$services = @("LGHUBUpdaterService", "LogiRegistryService", "logi_joy_bus_enum", "logi_joy_vir_hid")
foreach ($svc in $services) {
    $s = Get-Service -Name $svc -ErrorAction SilentlyContinue
    if ($s) {
        Write-Host "  Stopping service: $svc"
        Stop-Service -Name $svc -Force -ErrorAction SilentlyContinue
        & sc.exe delete $svc 2>&1 | Out-Null
        Write-Host "  Deleted service: $svc" -ForegroundColor Green
    }
}
Write-Host ""

# ============================================
# STEP 2: Kill Logitech processes
# ============================================
Write-Host "[2/6] Killing Logitech processes..." -ForegroundColor Yellow
$procs = @("lghub", "lghub_agent", "lghub_updater", "lghub_system_tray", "lghub_software_manager")
foreach ($p in $procs) {
    Get-Process -Name $p -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
}
Write-Host "  Done." -ForegroundColor Green
Write-Host ""

# ============================================
# STEP 3: Remove Logitech G HUB via uninstaller
# ============================================
Write-Host "[3/6] Attempting G HUB uninstall..." -ForegroundColor Yellow
$uninstaller = "C:\Program Files\LGHUB\lghub_software_manager.exe"
if (Test-Path $uninstaller) {
    Write-Host "  Running uninstaller: $uninstaller"
    Start-Process -FilePath $uninstaller -ArgumentList "--silent" -Wait -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 5
    Write-Host "  Uninstaller completed." -ForegroundColor Green
} else {
    Write-Host "  Uninstaller not found, will clean up manually." -ForegroundColor DarkYellow
}
Write-Host ""

# ============================================
# STEP 4: Remove Logitech drivers via pnputil
# ============================================
Write-Host "[4/6] Removing Logitech drivers..." -ForegroundColor Yellow
$drivers = @("oem29.inf", "oem62.inf", "oem3.inf", "oem115.inf")
foreach ($d in $drivers) {
    Write-Host "  Removing driver: $d"
    & pnputil /delete-driver $d /force 2>&1 | Write-Host
}
Write-Host ""

# ============================================
# STEP 5: Remove Logitech registry keys
# ============================================
Write-Host "[5/6] Removing Logitech registry keys..." -ForegroundColor Yellow

# Main Logitech keys
$regKeys = @(
    "HKLM:\SOFTWARE\Logitech",
    "HKLM:\SOFTWARE\WOW6432Node\Logitech",
    "HKCU:\SOFTWARE\Logitech",
    "HKLM:\SOFTWARE\LGHUB",
    "HKLM:\SOFTWARE\WOW6432Node\LGHUB",
    "HKCU:\SOFTWARE\LGHUB",
    # Service keys
    "HKLM:\SYSTEM\CurrentControlSet\Services\logi_joy_bus_enum",
    "HKLM:\SYSTEM\CurrentControlSet\Services\logi_joy_hid",
    "HKLM:\SYSTEM\CurrentControlSet\Services\logi_joy_vir_hid",
    "HKLM:\SYSTEM\CurrentControlSet\Services\logi_lamparray",
    "HKLM:\SYSTEM\CurrentControlSet\Services\LGHUBUpdaterService",
    "HKLM:\SYSTEM\CurrentControlSet\Services\LogiRegistryService",
    # Enum keys
    "HKLM:\SYSTEM\CurrentControlSet\Enum\HID\VID_046D"
)

foreach ($key in $regKeys) {
    if (Test-Path $key) {
        Remove-Item -Path $key -Recurse -Force -ErrorAction SilentlyContinue
        Write-Host "  Removed: $key" -ForegroundColor Green
    }
}

# Remove startup entry
$startupKey = "HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Run"
if (Get-ItemProperty -Path $startupKey -Name "LGHUB" -ErrorAction SilentlyContinue) {
    Remove-ItemProperty -Path $startupKey -Name "LGHUB" -Force -ErrorAction SilentlyContinue
    Write-Host "  Removed startup entry: LGHUB" -ForegroundColor Green
}

# Clean uninstall registry entries
$uninstallKeys = @(
    "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
    "HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall",
    "HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"
)
foreach ($uk in $uninstallKeys) {
    Get-ChildItem $uk -ErrorAction SilentlyContinue | ForEach-Object {
        $dn = (Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue).DisplayName
        if ($dn -match "logitech|Logitech|lghub|LGHub|G HUB") {
            Remove-Item $_.PSPath -Recurse -Force -ErrorAction SilentlyContinue
            Write-Host "  Removed uninstall entry: $dn" -ForegroundColor Green
        }
    }
}
Write-Host ""

# ============================================
# STEP 6: Remove Logitech files and folders
# ============================================
Write-Host "[6/6] Removing Logitech files and folders..." -ForegroundColor Yellow

$folders = @(
    "C:\Program Files\LGHUB",
    "C:\Program Files\Logitech",
    "C:\Program Files (x86)\Logitech",
    "C:\ProgramData\LGHUB",
    "C:\ProgramData\Logitech",
    "$env:LOCALAPPDATA\LGHUB",
    "$env:LOCALAPPDATA\Logitech",
    "$env:APPDATA\LGHUB",
    "$env:APPDATA\Logitech"
)

foreach ($folder in $folders) {
    if (Test-Path $folder) {
        Write-Host "  Removing: $folder"
        Remove-Item -Path $folder -Recurse -Force -ErrorAction SilentlyContinue
        if (Test-Path $folder) {
            Write-Host "    WARNING: Could not fully remove $folder (files in use)" -ForegroundColor Red
        } else {
            Write-Host "    Removed." -ForegroundColor Green
        }
    }
}

# Remove driver store files
Write-Host "  Cleaning driver store..."
$driverStore = "C:\Windows\System32\DriverStore\FileRepository"
Get-ChildItem $driverStore -Filter "logi_*" -Directory -ErrorAction SilentlyContinue | ForEach-Object {
    Write-Host "  Removing driver store: $($_.Name)"
    Remove-Item $_.FullName -Recurse -Force -ErrorAction SilentlyContinue
}

# Remove INF files from Windows\INF
$infDir = "C:\Windows\INF"
Get-ChildItem $infDir -Filter "oem*.inf" -ErrorAction SilentlyContinue | ForEach-Object {
    $content = Get-Content $_.FullName -First 5 -ErrorAction SilentlyContinue
    if ($content -match "Logitech") {
        Write-Host "  Removing INF: $($_.Name)"
        Remove-Item $_.FullName -Force -ErrorAction SilentlyContinue
    }
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Cleanup Complete!" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Please REBOOT your computer for all changes to take effect." -ForegroundColor Yellow
Write-Host "After reboot, plug in your G923 and Windows should install the correct driver." -ForegroundColor Yellow
Write-Host ""
Write-Host "Log saved to: $logFile" -ForegroundColor Gray

Stop-Transcript
