Write-Host "=== Finding Windhawk Mod DLLs ===" -ForegroundColor Cyan

$locations = @(
    "C:\Program Files\Windhawk",
    "C:\Program Files (x86)\Windhawk",
    "$env:LOCALAPPDATA\Windhawk",
    "$env:APPDATA\Windhawk",
    "C:\ProgramData\Windhawk"
)

foreach ($loc in $locations) {
    if (Test-Path $loc) {
        Write-Host "Searching: $loc" -ForegroundColor Yellow
        Get-ChildItem $loc -Recurse -Filter "*.dll" -ErrorAction SilentlyContinue |
            Where-Object { $_.Name -like "*dynamic-island*" -or $_.Name -like "*island*" } |
            ForEach-Object {
                Write-Host "  Found: $($_.FullName) - $($_.Length) bytes" -ForegroundColor Green
            }
    }
}

Write-Host ""
Write-Host "=== All DLLs in Windhawk dirs ===" -ForegroundColor Cyan

foreach ($loc in $locations) {
    if (Test-Path $loc) {
        Get-ChildItem $loc -Recurse -Filter "*.dll" -ErrorAction SilentlyContinue |
            Select-Object -First 30 |
            ForEach-Object {
                Write-Host "  $($_.FullName) - $($_.Length) bytes"
            }
    }
}

Write-Host ""
Write-Host "=== Check Complete ===" -ForegroundColor Cyan
