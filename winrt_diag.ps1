Write-Host "=== WinRT Activation Chain Diagnostic ===" -ForegroundColor Cyan
Write-Host ""

# 1. Check ALL per-user services
Write-Host "[1] Per-User Services:" -ForegroundColor Yellow
Get-Service -Name "*_*" -ErrorAction SilentlyContinue | Where-Object { $_.Name -match "_[a-f0-9]{5}$" } | ForEach-Object {
    $color = if ($_.Status -eq "Running") {"Green"} else {"Yellow"}
    Write-Host "  $($_.Name): $($_.Status) ($($_.StartType))" -ForegroundColor $color
}

Write-Host ""

# 2. Check RuntimeBroker
Write-Host "[2] RuntimeBroker:" -ForegroundColor Yellow
$rb = Get-Process -Name "RuntimeBroker" -ErrorAction SilentlyContinue
if ($rb) {
    Write-Host "  Running ($($rb.Count) instances)" -ForegroundColor Green
    foreach ($p in $rb) {
        Write-Host "    PID $($p.Id)" -ForegroundColor Gray
    }
} else {
    Write-Host "  NOT running - this is critical!" -ForegroundColor Red
    Write-Host "  Starting RuntimeBroker..." -ForegroundColor Yellow
    Start-Process "$env:SystemRoot\System32\RuntimeBroker.exe" -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
    $rb = Get-Process -Name "RuntimeBroker" -ErrorAction SilentlyContinue
    if ($rb) {
        Write-Host "  Started: PID $($rb.Id)" -ForegroundColor Green
    }
}

Write-Host ""

# 3. Check WinRT activation registry
Write-Host "[3] WinRT Media Registry:" -ForegroundColor Yellow
$classes = @(
    "HKLM:\SOFTWARE\Microsoft\WindowsRuntime\ActivatableClassId\Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager",
    "HKLM:\SOFTWARE\Microsoft\WindowsRuntime\ActivatableClassId\Windows.Media.Control.GlobalSystemMediaTransportControlsSession",
    "HKLM:\SOFTWARE\Microsoft\WindowsRuntime\ActivatableClassId\Windows.Media.SystemMediaTransportControls"
)

foreach ($cls in $classes) {
    if (Test-Path $cls) {
        $name = Split-Path $cls -Leaf
        $dll = Get-ItemProperty $cls -Name "DllPath" -ErrorAction SilentlyContinue
        $actType = Get-ItemProperty $cls -Name "ActivationType" -ErrorAction SilentlyContinue
        Write-Host "  [OK] $name" -ForegroundColor Green
        Write-Host "    DllPath: $($dll.DllPath)" -ForegroundColor Gray
        Write-Host "    ActivationType: $($actType.ActivationType)" -ForegroundColor Gray
        
        # Check if DLL exists
        if ($dll.DllPath -and (Test-Path $dll.DllPath)) {
            Write-Host "    DLL exists: YES" -ForegroundColor Green
        } else {
            Write-Host "    DLL exists: NO" -ForegroundColor Red
        }
    } else {
        Write-Host "  [FAIL] $(Split-Path $cls -Leaf) NOT registered" -ForegroundColor Red
    }
}

Write-Host ""

# 4. Check DCOM permissions
Write-Host "[4] DCOM Configuration:" -ForegroundColor Yellow
$dcom = Get-Service -Name "DcomLaunch" -ErrorAction SilentlyContinue
Write-Host "  DcomLaunch: $($dcom.Status) ($($dcom.StartType))" -ForegroundColor $(if ($dcom.Status -eq "Running") {"Green"} else {"Red"})

Write-Host ""

# 5. Check for broken COM registration
Write-Host "[5] COM Registration:" -ForegroundColor Yellow
$comDlls = @(
    "$env:SystemRoot\System32\actxprxy.dll",
    "$env:SystemRoot\System32\combase.dll",
    "$env:SystemRoot\System32\rpcss.dll"
)
foreach ($dll in $comDlls) {
    if (Test-Path $dll) {
        Write-Host "  [OK] $(Split-Path $dll -Leaf)" -ForegroundColor Green
    } else {
        Write-Host "  [FAIL] $(Split-Path $dll -Leaf) MISSING" -ForegroundColor Red
    }
}

Write-Host ""

# 6. Try direct WinRT activation
Write-Host "[6] Direct WinRT Activation Test:" -ForegroundColor Yellow

# Check if we can create the WinRT object directly
$winrtDll = "$env:SystemRoot\System32\Windows.Media.MediaControl.dll"
if (Test-Path $winrtDll) {
    Write-Host "  Windows.Media.MediaControl.dll exists" -ForegroundColor Green
    
    # Try to load the DLL
    try {
        $bytes = [System.IO.File]::ReadAllBytes($winrtDll)
        Write-Host "  DLL size: $($bytes.Length) bytes" -ForegroundColor Gray
    } catch {
        Write-Host "  Cannot read DLL: $($_.Exception.Message)" -ForegroundColor Red
    }
} else {
    Write-Host "  Windows.Media.MediaControl.dll MISSING" -ForegroundColor Red
}

Write-Host ""

# 7. Check for broken AppX packages
Write-Host "[7] Media AppX Packages:" -ForegroundColor Yellow
$mediaPackages = Get-AppxPackage -Name "*Media*" -ErrorAction SilentlyContinue
foreach ($pkg in $mediaPackages) {
    Write-Host "  $($pkg.Name) v$($pkg.Version) - $($pkg.Status)" -ForegroundColor $(if ($pkg.Status -eq "Ok") {"Green"} else {"Yellow"})
}

Write-Host ""

# 8. Check if Oneclick broke the COM+ Event System
Write-Host "[8] COM+ Event System:" -ForegroundColor Yellow
$es = Get-Service -Name "EventSystem" -ErrorAction SilentlyContinue
$sens = Get-Service -Name "SENS" -ErrorAction SilentlyContinue
Write-Host "  EventSystem: $($es.Status) ($($es.StartType))" -ForegroundColor $(if ($es.Status -eq "Running") {"Green"} else {"Red"})
Write-Host "  SENS: $($sens.Status) ($($sens.StartType))" -ForegroundColor $(if ($sens.Status -eq "Running") {"Green"} else {"Red"})

Write-Host ""

# 9. Check the actual error by trying to activate the class
Write-Host "[9] Activation Test:" -ForegroundColor Yellow
$testCode = @"
using System;
using Windows.Media.Control;

class Test {
    static void Main() {
        try {
            var op = GlobalSystemMediaTransportControlsSessionManager.RequestAsync();
            var task = op.AsTask();
            task.Wait();
            var manager = task.Result;
            Console.WriteLine("SUCCESS: Manager obtained");
            var sessions = manager.GetSessions();
            Console.WriteLine("Sessions: " + sessions.Count);
            foreach (var s in sessions) {
                Console.WriteLine("  " + s.SourceAppUserModelId);
            }
        } catch (Exception ex) {
            Console.WriteLine("ERROR: " + ex.Message);
            Console.WriteLine("HRESULT: 0x" + ex.HResult.ToString("X8"));
        }
    }
}
"@

Write-Host "  (See C# test output above)" -ForegroundColor Gray

Write-Host ""
Write-Host "=== Diagnostic Complete ===" -ForegroundColor Cyan
