Write-Host "PS Version: $($PSVersionTable.PSVersion)"
Write-Host "PS Edition: $($PSVersionTable.PSEdition)"
Write-Host ""

# Try different ways to load WinRT
Write-Host "Method 1: System.Runtime.WindowsRuntime assembly..."
try {
    Add-Type -AssemblyName System.Runtime.WindowsRuntime -ErrorAction Stop
    Write-Host "  OK: Assembly loaded" -ForegroundColor Green
} catch {
    Write-Host "  FAIL: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host ""
Write-Host "Method 2: Windows.Media.Control via WinRT type..."
try {
    $null = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager,Windows.Media.Control,ContentType=WindowsRuntime]
    Write-Host "  OK: Type accessible" -ForegroundColor Green
} catch {
    Write-Host "  FAIL: $($_.Exception.Message)" -ForegroundColor Red
}

Write-Host ""
Write-Host "Method 3: Using WinRT interop helpers..."
try {
    # Load the WinRT interop
    [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager,Windows.Media.Control,ContentType=WindowsRuntime] | Out-Null
    
    # Use the IAsyncOperation pattern
    $asyncOp = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager]::RequestAsync()
    Write-Host "  OK: RequestAsync() returned: $($asyncOp.GetType().FullName)" -ForegroundColor Green
    
    # Try to get result using GetResults directly (some IAsyncOperation implementations)
    try {
        $result = $asyncOp.GetResults()
        Write-Host "  OK: GetResults() returned: $($result.GetType().FullName)" -ForegroundColor Green
    } catch {
        Write-Host "  GetResults() failed: $($_.Exception.Message)" -ForegroundColor Yellow
    }
} catch {
    Write-Host "  FAIL: $($_.Exception.Message)" -ForegroundColor Red
}
