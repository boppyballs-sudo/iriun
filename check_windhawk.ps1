Write-Host "=== Windhawk Mod Check ===" -ForegroundColor Cyan
Write-Host ""

# Find Windhawk directories
$paths = @(
    "$env:LOCALAPPDATA\Windhawk",
    "$env:APPDATA\Windhawk",
    "C:\Program Files\Windhawk",
    "C:\ProgramData\Windhawk"
)

foreach ($p in $paths) {
    if (Test-Path $p) {
        Write-Host "Found: $p" -ForegroundColor Green
        Get-ChildItem $p -Recurse -Depth 2 -ErrorAction SilentlyContinue | Select-Object -First 30 | ForEach-Object {
            Write-Host "  $($_.FullName)"
        }
        Write-Host ""
    }
}

Write-Host "=== Windhawk Logs ===" -ForegroundColor Cyan
$logPaths = @(
    "$env:LOCALAPPDATA\Windhawk\Logs",
    "$env:APPDATA\Windhawk\Logs",
    "C:\Program Files\Windhawk\Logs"
)

foreach ($lp in $logPaths) {
    if (Test-Path $lp) {
        Write-Host "Log dir: $lp" -ForegroundColor Green
        Get-ChildItem $lp -ErrorAction SilentlyContinue | Select-Object -Last 5 | ForEach-Object {
            Write-Host "  $($_.Name) - $($_.LastWriteTime)"
            Get-Content $_.FullName -Tail 30 -ErrorAction SilentlyContinue | ForEach-Object {
                Write-Host "    $_"
            }
        }
    }
}

Write-Host ""
Write-Host "=== Windhawk Registry ===" -ForegroundColor Cyan
$whReg = "HKLM:\SOFTWARE\Windhawk"
if (Test-Path $whReg) {
    Get-ChildItem $whReg -Recurse -ErrorAction SilentlyContinue | ForEach-Object {
        Write-Host "  $($_.PSPath)"
        Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue | ForEach-Object {
            $_.PSObject.Properties | Where-Object { $_.Name -notlike "PS*" } | ForEach-Object {
                Write-Host "    $($_.Name) = $($_.Value)"
            }
        }
    }
}

Write-Host ""
Write-Host "=== Check Complete ===" -ForegroundColor Cyan
