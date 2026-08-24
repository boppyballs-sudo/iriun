# build.ps1 - Build script for PC Optimizer
# Compiles Python project into Iriun.exe using PyInstaller

param(
    [switch]$Clean,
    [switch]$Help
)

if ($Help) {
    Write-Host "PC Optimizer Build Script"
    Write-Host ""
    Write-Host "Usage: .\build.ps1 [options]"
    Write-Host ""
    Write-Host "Options:"
    Write-Host "  -Clean    Remove build artifacts before building"
    Write-Host "  -Help     Show this help message"
    exit 0
}

$ErrorActionPreference = "Stop"

# Use Python 3.11 (PyInstaller requires it - Python 3.14 is too new)
$python = "py"
$pythonArgs = "-3.11"

# Check if PyInstaller is installed
try {
    $pyinstallerVersion = & $python $pythonArgs -m PyInstaller --version 2>&1
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller not found" }
    Write-Host "PyInstaller version: $pyinstallerVersion" -ForegroundColor Gray
} catch {
    Write-Error "PyInstaller not found. Install it with: py -3.11 -m pip install pyinstaller"
    exit 1
}

# Clean if requested
if ($Clean) {
    Write-Host "Cleaning build artifacts..." -ForegroundColor Yellow
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue build
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue dist
    Remove-Item -Force -ErrorAction SilentlyContinue *.spec.bak
}

# Build the exe
Write-Host "Building Iriun.exe..." -ForegroundColor Cyan
& $python $pythonArgs -m PyInstaller Iriun.spec --noconfirm

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "Build successful!" -ForegroundColor Green
    Write-Host "Output: dist\Iriun.exe" -ForegroundColor Green
} else {
    Write-Error "Build failed with exit code $LASTEXITCODE"
    exit $LASTEXITCODE
}
