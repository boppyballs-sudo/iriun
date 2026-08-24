# GSMTC test using PowerShell runspace with proper async
$ErrorActionPreference = "Stop"

Write-Host "=== GSMTC Runspace Test ===" -ForegroundColor Cyan
Write-Host ""

# Create a runspace that can handle WinRT async
$runspace = [runspacefactory]::CreateRunspace()
$runspace.Open()

$ps = [powershell]::Create()
$ps.Runspace = $runspace

$ps.AddScript({
    # Load WinRT
    Add-Type -AssemblyName System.Runtime.WindowsRuntime
    
    # Helper: Convert WinRT async to .NET Task
    $asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { 
        $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' 
    })[0]
    
    function Await($WinRtTask, $ResultType) {
        $asTask = $asTaskGeneric.MakeGenericMethod($ResultType)
        $netTask = $asTask.Invoke($null, @($WinRtTask))
        $netTask.Wait(-1) | Out-Null
        $netTask.Result
    }
    
    try {
        Write-Host "Getting GSMTC SessionManager..."
        $sessionManager = Await ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager]::RequestAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager])
        
        if ($null -eq $sessionManager) {
            Write-Host "FAIL: SessionManager is null"
            return
        }
        
        Write-Host "OK: Got SessionManager"
        
        $sessions = $sessionManager.GetSessions()
        Write-Host "Sessions found: $($sessions.Count)"
        
        if ($sessions.Count -eq 0) {
            Write-Host "WARNING: No media sessions detected"
            Write-Host ""
            Write-Host "Trying GetCurrentSession..."
            $current = $sessionManager.GetCurrentSession()
            if ($current) {
                Write-Host "Current session: $($current.SourceAppUserModelId)"
                $info = $current.GetPlaybackInfo()
                if ($info) {
                    Write-Host "Playback status: $($info.PlaybackStatus)"
                }
            } else {
                Write-Host "No current session"
            }
        } else {
            for ($i = 0; $i -lt $sessions.Count; $i++) {
                $s = $sessions[$i]
                $info = $s.GetPlaybackInfo()
                $status = if ($info) { $info.PlaybackStatus.ToString() } else { "unknown" }
                try {
                    $props = Await ($s.TryGetMediaPropertiesAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties])
                    Write-Host "  [$i] $($s.SourceAppUserModelId): '$($props.Title)' by '$($props.Artist)' [$status]"
                } catch {
                    Write-Host "  [$i] $($s.SourceAppUserModelId): [error reading props] [$status]"
                }
            }
        }
    } catch {
        Write-Host "EXCEPTION: $($_.Exception.Message)"
        if ($_.Exception.InnerException) { Write-Host "Inner: $($_.Exception.InnerException.Message)" }
    }
})

$output = $ps.BeginInvoke()

# Wait for result
Start-Sleep -Seconds 5
if ($output.IsCompleted) {
    $ps.EndInvoke($output)
} else {
    Write-Host "Timed out waiting for GSMTC test"
    $ps.Stop()
}

$ps.Dispose()
$runspace.Dispose()
