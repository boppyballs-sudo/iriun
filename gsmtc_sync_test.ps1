# GSMTC test - synchronous, returns results as output
$ErrorActionPreference = "Stop"

Write-Host "=== GSMTC Direct Test ===" -ForegroundColor Cyan
Write-Host ""

try {
    Add-Type -AssemblyName System.Runtime.WindowsRuntime -ErrorAction Stop
    
    # Get the AsTask helper
    $asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { 
        $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' 
    })[0]
    
    function Await($WinRtTask, $ResultType) {
        $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
        $netTask = $asTask.Invoke($null, @($WinRtTask))
        $netTask.Wait(-1) | Out-Null
        $netTask.Result
    }
    
    Write-Host "Getting GSMTC SessionManager..."
    $sessionManager = Await ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager]::RequestAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager])
    
    if ($sessionManager -eq $null) {
        Write-Host "FAIL: SessionManager is null" -ForegroundColor Red
    } else {
        Write-Host "OK: Got SessionManager" -ForegroundColor Green
        
        $sessions = $sessionManager.GetSessions()
        Write-Host "Sessions found: $($sessions.Count)" -ForegroundColor $(if ($sessions.Count -gt 0) {"Green"} else {"Yellow"})
        
        if ($sessions.Count -eq 0) {
            Write-Host ""
            Write-Host "No sessions - checking current session..." -ForegroundColor Yellow
            $current = $sessionManager.GetCurrentSession()
            if ($current) {
                Write-Host "  Current session ID: $($current.SourceAppUserModelId)" -ForegroundColor White
                $info = $current.GetPlaybackInfo()
                if ($info) {
                    Write-Host "  Status: $($info.PlaybackStatus)" -ForegroundColor White
                }
            } else {
                Write-Host "  No current session either" -ForegroundColor Red
            }
        } else {
            Write-Host ""
            for ($i = 0; $i -lt $sessions.Count; $i++) {
                $s = $sessions[$i]
                $info = $s.GetPlaybackInfo()
                $status = if ($info) { $info.PlaybackStatus.ToString() } else { "unknown" }
                try {
                    $props = Await ($s.TryGetMediaPropertiesAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties])
                    Write-Host "  [$i] $($s.SourceAppUserModelId)" -ForegroundColor White
                    Write-Host "      Title:  $($props.Title)" -ForegroundColor White
                    Write-Host "      Artist: $($props.Artist)" -ForegroundColor White
                    Write-Host "      Status: $status" -ForegroundColor White
                } catch {
                    Write-Host "  [$i] $($s.SourceAppUserModelId) - error: $($_.Exception.Message)" -ForegroundColor Yellow
                }
            }
        }
    }
} catch {
    Write-Host "EXCEPTION: $($_.Exception.Message)" -ForegroundColor Red
    if ($_.Exception.InnerException) {
        Write-Host "Inner: $($_.Exception.InnerException.Message)" -ForegroundColor Red
    }
}
