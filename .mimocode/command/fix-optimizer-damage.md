---
description: "Diagnose and repair Windows features broken by the PC optimizer (Iriun). Re-enables protected services, re-registers apps, runs DISM/SFC, and verifies recovery."
---

# Fix Optimizer Damage

The user ran the PC optimizer (Iriun) and something broke. Diagnose and repair.

## Context

The optimizer disables Windows services, removes apps, and tweaks registry. Some of these break critical Windows features. The following services and apps are **NEVER supposed to be touched** but sometimes get caught by aggressive optimization passes.

## Protected Services (never disable)

These must be running and set to their correct start types:

| Service | Display Name | Correct Start |
|---------|-------------|---------------|
| `NVDisplay.ContainerLocalSystem` | NVIDIA Display Container | auto |
| `NvContainerLocalSystem` | NVIDIA LocalSystem Container | auto |
| `FvSVC` | NVIDIA FrameView SDK | auto |
| `cbdhsvc` | Clipboard User Service | demand |
| `FrameServer` | Windows Camera Frame Server | demand |
| `FrameServerMonitor` | Frame Server Monitor | demand |
| `WSearch` | Windows Search | delayed-auto |
| `SecurityHealthService` | Windows Security | auto |
| `ClipSVC` | Client License Service | demand |
| `BITS` | Background Intelligent Transfer | auto |
| `AppReadiness` | App Readiness | demand |
| `TokenBroker` | Token Broker | demand |
| `InstallService` | Microsoft Store Install Service | demand |
| `AppXSvc` | AppX Deployment Service | demand |
| `DoSvc` | Delivery Optimization | auto |
| `StorSvc` | Storage Service | auto |
| `wuauserv` | Windows Update | demand |
| `Schedule` | Task Scheduler | auto |
| `msiserver` | Windows Installer | demand |
| `TrustedInstaller` | Windows Modules Installer | demand |
| `sppsvc` | Software Protection | auto |

## Protected Apps (never remove)

- `Microsoft.ScreenSketch` (Snipping Tool)
- `Microsoft.WindowsStore` (Microsoft Store)
- `Microsoft.StorePurchaseApp`
- `Microsoft.DesktopAppInstaller`

## Diagnostic Procedure

1. **Check all protected services:**
   ```powershell
   Get-Service NVDisplay.ContainerLocalSystem, NvContainerLocalSystem, cbdhsvc, FrameServer, WSearch, SecurityHealthService, ClipSVC, BITS, AppReadiness, TokenBroker, InstallService, AppXSvc, DoSvc, StorSvc, wuauserv, Schedule, msiserver, TrustedInstaller, sppsvc -ErrorAction SilentlyContinue | Format-Table Name, Status, StartType -AutoSize
   ```

2. **Check registry start values for broken services:**
   ```powershell
   reg query "HKLM\SYSTEM\CurrentControlSet\Services\<ServiceName>" /v Start
   ```
   Start values: 0=boot, 1=system, 2=auto, 3=demand, 4=disabled

3. **Check if Store/Snipping Tool are installed:**
   ```powershell
   Get-AppxPackage -AllUsers *Microsoft.WindowsStore* | Select Name, Status
   Get-AppxPackage -AllUsers *Microsoft.ScreenSketch* | Select Name, Status
   ```

4. **Check for IFEO (Image File Execution Options) overrides** that may block search or other services:
   ```powershell
   reg query "HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Image File Execution Options" /s
   ```

## Repair Procedure

Run repairs in order. Each step needs admin (use `Start-Process powershell -Verb RunAs` or write a `.ps1`/`.bat` and elevate).

### Step 1: Re-enable protected services
```powershell
# For each disabled/broken service, set correct start type and start it
sc.exe config WSearch start=delayed-auto
sc.exe config SecurityHealthService start=auto
sc.exe config ClipSVC start=demand
sc.exe config BITS start=auto
sc.exe config AppReadiness start=demand
sc.exe config TokenBroker start=demand
sc.exe config InstallService start=demand
sc.exe config AppXSvc start=demand
sc.exe config DoSvc start=auto
sc.exe config StorSvc start=auto
sc.exe config wuauserv start=demand
sc.exe config Schedule start=auto
sc.exe config msiserver start=demand
sc.exe config TrustedInstaller start=demand
sc.exe config sppsvc start=auto

# Start critical services
sc.exe start WSearch
sc.exe start SecurityHealthService
sc.exe start ClipSVC
sc.exe start BITS
sc.exe start AppXSvc
sc.exe start wuauserv
```

### Step 2: Re-register Microsoft Store and Snipping Tool
```powershell
Get-AppxPackage -AllUsers *Microsoft.WindowsStore* | ForEach-Object { Add-AppxPackage -Register -DisableDevelopmentMode -ForceApplicationShutdown $_.InstallLocation }
Get-AppxPackage -AllUsers *Microsoft.ScreenSketch* | ForEach-Object { Add-AppxPackage -Register -DisableDevelopmentMode -ForceApplicationShutdown $_.InstallLocation }
```

### Step 3: Fix registry tweaks that break features
```powershell
# Re-enable background apps (needed for Store)
reg delete "HKLM\SOFTWARE\Policies\Microsoft\Windows\CloudContent" /v DisableWindowsConsumerFeatures /f 2>$null
reg add "HKCU\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications" /v GlobalUserDisabled /t REG_DWORD /d 0 /f

# Re-enable clipboard
reg add "HKCU\Software\Microsoft\Windows\CurrentVersion\Clipboard" /v EnableClipboardHistory /t REG_DWORD /d 1 /f

# Re-enable Windows Search web results (if broken)
reg delete "HKCU\Software\Policies\Microsoft\Windows\Explorer" /v DisableSearchBoxSuggestions /f 2>$null
```

### Step 4: System file repair
```powershell
Dism /Online /Cleanup-Image /RestoreHealth
sfc /scannow
```

### Step 5: Verify
Re-run the diagnostic from Step 1 and confirm all services show correct Status and StartType. Test that Store opens and Snipping Tool (Win+Shift+S) works.

## Output

Report to the user:
- Which services were broken (disabled/not running)
- Which apps were missing
- What was fixed
- Any services that could not be re-enabled (may need reboot or DISM first)

## Notes

- If the user also ran `Oneclick-V8.4.bat`, check `aggressive_optimizer.py` module too — it has its own service disable list.
- If `WSearch` won't start, check for IFEO overrides on `SearchIndexer.exe`.
- If Store won't install apps after re-enabling, run `wsreset` as admin.
- Some fixes require a reboot to take effect.
- NEVER touch NVIDIA services — the user explicitly confirmed these must never be changed.
- Use `.bat` with OEM codepage 437 encoding if creating a persistent fix script (not UTF-8).
