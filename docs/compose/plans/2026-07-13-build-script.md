# Build Script Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use compose:subagent (recommended) or compose:execute to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create a PowerShell build script that compiles the PC optimizer Python project into an exe using PyInstaller.

**Architecture:** A single `build.ps1` script that wraps PyInstaller with the existing `Iriun.spec` file, with options for clean builds and output location.

**Tech Stack:** PowerShell, PyInstaller

## Global Constraints

- Must use existing `Iriun.spec` file for build configuration
- Output exe should be named `Iriun.exe` (as configured in spec)
- Script should work on Windows with Python and PyInstaller installed

---

### Task 1: Create Build Script

**Covers:** Build goal

**Files:**
- Create: `build.ps1`

**Interfaces:**
- Consumes: `Iriun.spec` (existing PyInstaller spec file)
- Produces: `dist/Iriun.exe` (built executable)

- [ ] **Step 1: Create the build script**

```powershell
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

# Check if PyInstaller is installed
try {
    pyinstaller --version | Out-Null
} catch {
    Write-Error "PyInstaller not found. Install it with: pip install pyinstaller"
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
pyinstaller Iriun.spec

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "Build successful!" -ForegroundColor Green
    Write-Host "Output: dist\Iriun.exe" -ForegroundColor Green
} else {
    Write-Error "Build failed with exit code $LASTEXITCODE"
    exit $LASTEXITCODE
}
```

- [ ] **Step 2: Verify script runs**

Run: `.\build.ps1 -Help`
Expected: Displays help text

- [ ] **Step 3: Commit**

```bash
git add build.ps1
git commit -m "feat: add PowerShell build script"
```
