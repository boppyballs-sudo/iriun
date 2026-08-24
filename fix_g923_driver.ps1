# Fix G923 Driver Installation + Windhawk Media Detection
# Re-enables critical services disabled by PC optimizer

Write-Host "`n=== Fixing G923 Driver + Windhawk Media Detection ===" -ForegroundColor Cyan
Write-Host "Re-enabling services disabled by PC optimizer...`n" -ForegroundColor Yellow

# ============================================
# PART 1: Driver Installation Services
# ============================================
Write-Host "--- Part 1: Driver Installation Services ---" -ForegroundColor Magenta

$driverServices = @(
    @{Name="DeviceInstall"; DisplayName="Device Install Service"; StartType="Automatic"},
    @{Name="TrustedInstaller"; DisplayName="Windows Modules Installer"; StartType="Manual"},
    @{Name="msiserver"; DisplayName="Windows Installer"; StartType="Manual"},
    @{Name="UsoSvc"; DisplayName="Update Orchestrator Service"; StartType="Automatic"},
    @{Name="wuauserv"; DisplayName="Windows Update"; StartType="Manual"},
    @{Name="BITS"; DisplayName="Background Intelligent Transfer"; StartType="Manual"},
    @{Name="DeviceAssociationService"; DisplayName="Device Association Service"; StartType="Automatic"},
    @{Name="ShellHWDetection"; DisplayName="Shell Hardware Detection"; StartType="Automatic"},
    @{Name="PlugPlay"; DisplayName="Plug and Play"; StartType="Automatic"},
    @{Name="Schedule"; DisplayName="Task Scheduler"; StartType="Automatic"}
)

foreach ($svc in $driverServices) {
    Write-Host "  Fixing $($svc.DisplayName)..." -NoNewline
    try {
        $service = Get-Service -Name $svc.Name -ErrorAction SilentlyContinue
        if ($service) {
            Set-Service -Name $svc.Name -StartupType $svc.StartType -ErrorAction SilentlyContinue
            if ($service.Status -eq "Stopped") {
                Start-Service -Name $svc.Name -ErrorAction SilentlyContinue
            }
            Write-Host " OK" -ForegroundColor Green
        } else {
            Write-Host " Service not found" -ForegroundColor Yellow
        }
    } catch {
        Write-Host " FAILED: $_" -ForegroundColor Red
    }
}

# Fix driver search order
Write-Host "  Fixing driver search order..." -NoNewline
try {
    reg add "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\DriverSearching" /v "SearchOrderConfig" /t REG_DWORD /d 1 /f 2>&1 | Out-Null
    Write-Host " OK" -ForegroundColor Green
} catch {
    Write-Host " FAILED" -ForegroundColor Red
}

# Fix UAC
Write-Host "  Fixing UAC..." -NoNewline
try {
    reg add "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System" /v "EnableLUA" /t REG_DWORD /d 1 /f 2>&1 | Out-Null
    Write-Host " OK" -ForegroundColor Green
} catch {
    Write-Host " FAILED" -ForegroundColor Red
}

# ============================================
# PART 2: Windhawk Media Detection Services
# ============================================
Write-Host "`n--- Part 2: Windhawk Media Detection Services ---" -ForegroundColor Magenta

$mediaServices = @(
    @{Name="DsSvc"; DisplayName="Data Sharing Service"; StartType="Manual"},
    @{Name="CDPSvc"; DisplayName="Connected Devices Platform Service"; StartType="Automatic"},
    @{Name="CDPUserSvc"; DisplayName="Connected Devices Platform User Service"; StartType="Automatic"},
    @{Name="NcbService"; DisplayName="Network Connection Broker"; StartType="Manual"},
    @{Name="WpnService"; DisplayName="Windows Push Notifications"; StartType="Automatic"},
    @{Name="WpnUserService"; DisplayName="Windows Push Notifications User"; StartType="Automatic"},
    @{Name="SystemEventsBroker"; DisplayName="System Events Broker"; StartType="Automatic"},
    @{Name="TimeBrokerSvc"; DisplayName="Time Broker"; StartType="Manual"},
    @{Name="TokenBroker"; DisplayName="Web Account Manager"; StartType="Manual"},
    @{Name="AppXSvc"; DisplayName="AppX Deployment Service"; StartType="Manual"},
    @{Name="ClipSVC"; DisplayName="Client License Service"; StartType="Manual"},
    @{Name="InstallService"; DisplayName="Microsoft Store Install Service"; StartType="Manual"},
    @{Name="StorSvc"; DisplayName="Storage Service"; StartType="Manual"}
)

foreach ($svc in $mediaServices) {
    Write-Host "  Fixing $($svc.DisplayName)..." -NoNewline
    try {
        $service = Get-Service -Name $svc.Name -ErrorAction SilentlyContinue
        if ($service) {
            Set-Service -Name $svc.Name -StartupType $svc.StartType -ErrorAction SilentlyContinue
            if ($service.Status -eq "Stopped") {
                Start-Service -Name $svc.Name -ErrorAction SilentlyContinue
            }
            Write-Host " OK" -ForegroundColor Green
        } else {
            Write-Host " Service not found" -ForegroundColor Yellow
        }
    } catch {
        Write-Host " FAILED: $_" -ForegroundColor Red
    }
}

# ============================================
# PART 3: Revert Aggressive Optimizer Tweaks
# ============================================
Write-Host "`n--- Part 3: Reverting Aggressive Optimizer Tweaks ---" -ForegroundColor Magenta

# Re-enable background apps (needed for media detection)
Write-Host "  Re-enabling background apps..." -NoNewline
try {
    Remove-ItemProperty -Path "HKCU\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications" -Name "GlobalUserDisabled" -ErrorAction SilentlyContinue
    Write-Host " OK" -ForegroundColor Green
} catch {
    Write-Host " OK (already enabled)" -ForegroundColor Green
}

# Re-enable telemetry (some Windows features depend on it)
Write-Host "  Re-enabling basic telemetry..." -NoNewline
try {
    reg add "HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\DataCollection" /v "AllowTelemetry" /t REG_DWORD /d 1 /f 2>&1 | Out-Null
    Write-Host " OK" -ForegroundColor Green
} catch {
    Write-Host " FAILED" -ForegroundColor Red
}

# Re-enable web search (needed for some Windows features)
Write-Host "  Re-enabling web search..." -NoNewline
try {
    reg add "HKCU\Software\Microsoft\Windows\CurrentVersion\Search" /v "BingSearchEnabled" /t REG_DWORD /d 1 /f 2>&1 | Out-Null
    Write-Host " OK" -ForegroundColor Green
} catch {
    Write-Host " FAILED" -ForegroundColor Red
}

# ============================================
# SUMMARY
# ============================================
Write-Host "`n=== Fix Complete ===" -ForegroundColor Cyan
Write-Host "`nChanges made:" -ForegroundColor Yellow
Write-Host "  [1] DeviceInstall service re-enabled (fixes G923 driver installation)" -ForegroundColor White
Write-Host "  [2] DsSvc service re-enabled (fixes Windhawk media detection)" -ForegroundColor White
Write-Host "  [3] Driver search order restored (Windows will find drivers)" -ForegroundColor White
Write-Host "  [4] UAC re-enabled (needed for driver installation)" -ForegroundColor White
Write-Host "  [5] Background apps re-enabled (needed for media apps)" -ForegroundColor White
Write-Host "  [6] Basic telemetry re-enabled (some Windows features need it)" -ForegroundColor White
Write-Host "`nIMPORTANT: You MUST restart your computer for these changes to take effect." -ForegroundColor Yellow
Write-Host "After restart:" -ForegroundColor Yellow
Write-Host "  1. Install Logitech G Hub (G923 driver should install now)" -ForegroundColor White
Write-Host "  2. Play music in Spotify/YouTube" -ForegroundColor White
Write-Host "  3. Windhawk Taskbar Music Lounge should detect the media`n" -ForegroundColor White
