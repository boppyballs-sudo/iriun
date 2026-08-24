Write-Host "=== Dynamic Island Mod Status ===" -ForegroundColor Cyan

$modPath = "HKLM:\SOFTWARE\Windhawk\Engine\Mods\dynamic-island-for-windows"
if (Test-Path $modPath) {
    $mod = Get-ItemProperty $modPath -ErrorAction SilentlyContinue
    Write-Host "Disabled = $($mod.Disabled)"
    Write-Host "Version = $($mod.Version)"
    Write-Host "LibraryFileName = $($mod.LibraryFileName)"
    Write-Host "Include = $($mod.Include)"
    Write-Host ""
    Write-Host "Settings:" -ForegroundColor Yellow
    Get-ItemProperty "$modPath\Settings" -ErrorAction SilentlyContinue | ForEach-Object {
        $_.PSObject.Properties | Where-Object { $_.Name -notlike "PS*" } | ForEach-Object {
            Write-Host "  $($_.Name) = $($_.Value)"
        }
    }
} else {
    Write-Host "Mod NOT found in registry" -ForegroundColor Red
}

Write-Host ""
Write-Host "=== Checking DLL exists ===" -ForegroundColor Cyan
$modDir = "C:\Program Files\Windhawk\Mods\dynamic-island-for-windows"
if (Test-Path $modDir) {
    Get-ChildItem $modDir -ErrorAction SilentlyContinue | ForEach-Object {
        Write-Host "  $($_.Name) - $($_.Length) bytes"
    }
} else {
    Write-Host "  Mod directory not found at: $modDir" -ForegroundColor Yellow
    
    # Check alternative locations
    $altPaths = @(
        "$env:LOCALAPPDATA\Windhawk\Mods\dynamic-island-for-windows",
        "$env:APPDATA\Windhawk\Mods\dynamic-island-for-windows"
    )
    foreach ($p in $altPaths) {
        if (Test-Path $p) {
            Write-Host "  Found at: $p" -ForegroundColor Green
            Get-ChildItem $p -ErrorAction SilentlyContinue | ForEach-Object {
                Write-Host "    $($_.Name) - $($_.Length) bytes"
            }
        }
    }
}

Write-Host ""
Write-Host "=== All Windhawk Mod DLLs ===" -ForegroundColor Cyan
$whMods = "C:\Program Files\Windhawk\Mods"
if (Test-Path $whMods) {
    Get-ChildItem $whMods -Directory -ErrorAction SilentlyContinue | ForEach-Object {
        $dllFiles = Get-ChildItem $_.FullName -Filter "*.dll" -ErrorAction SilentlyContinue
        if ($dllFiles) {
            foreach ($dll in $dllFiles) {
                Write-Host "  $($_.Name)/$($dll.Name) - $($dll.Length) bytes"
            }
        } else {
            Write-Host "  $($_.Name) - NO DLL" -ForegroundColor Yellow
        }
    }
}

Write-Host ""
Write-Host "=== Check Complete ===" -ForegroundColor Cyan
