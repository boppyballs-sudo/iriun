Write-Host "=== GSMTC Media Session Test ===" -ForegroundColor Cyan
Write-Host ""

# Try to detect media sessions using a C# approach via PowerShell
Write-Host "Testing GSMTC media session detection..." -ForegroundColor Yellow
Write-Host ""

$code = @'
using System;
using System.Threading.Tasks;
using Windows.Media.Control;
using Windows.Media.Control;

namespace MediaTest {
    public class Program {
        public static async Task<string> TestMedia() {
            try {
                var manager = await GlobalSystemMediaTransportControlsSessionManager.RequestAsync();
                if (manager == null) return "ERROR: Could not get session manager";
                
                var sessions = manager.GetSessions();
                if (sessions.Count == 0) return "NO_SESSIONS: No media sessions found";
                
                string result = "";
                foreach (var session in sessions) {
                    try {
                        var props = await session.TryGetMediaPropertiesAsync();
                        var playback = session.GetPlaybackInfo();
                        result += $"Session: {session.SourceAppUserModelId}\n";
                        result += $"  Title: {props.Title}\n";
                        result += $"  Artist: {props.Artist}\n";
                        result += $"  Status: {playback.PlaybackStatus}\n";
                        result += "\n";
                    } catch (Exception ex) {
                        result += $"Session error: {ex.Message}\n";
                    }
                }
                return result;
            } catch (Exception ex) {
                return $"ERROR: {ex.Message}";
            }
        }
    }
}
'@

try {
    Add-Type -AssemblyName System.Runtime.WindowsRuntime -ErrorAction Stop
    
    # Load WinRT types
    $asr = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager, Windows.Media.Control, ContentType=WindowsRuntime]
    
    # Get the async operation
    $op = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager]::RequestAsync()
    
    # Use GetAwaiter pattern
    $task = $op.AsTask()
    $task.Wait()
    $manager = $task.Result
    
    if ($manager) {
        Write-Host "  [OK] SessionManager obtained" -ForegroundColor Green
        
        $sessions = $manager.GetSessions()
        Write-Host "  Active sessions: $($sessions.Count)" -ForegroundColor Cyan
        
        if ($sessions.Count -eq 0) {
            Write-Host "  [!!] No media sessions found" -ForegroundColor Red
            Write-Host "  Spotify is playing but not registering with GSMTC" -ForegroundColor Yellow
        } else {
            for ($i = 0; $i -lt $sessions.Count; $i++) {
                $session = $sessions[$i]
                Write-Host ""
                Write-Host "  Session $($i+1):" -ForegroundColor Yellow
                
                $propsTask = $session.TryGetMediaPropertiesAsync().AsTask()
                $propsTask.Wait()
                $props = $propsTask.Result
                
                $playback = $session.GetPlaybackInfo()
                
                Write-Host "    Source: $($session.SourceAppUserModelId)" -ForegroundColor White
                Write-Host "    Title: $($props.Title)" -ForegroundColor White
                Write-Host "    Artist: $($props.Artist)" -ForegroundColor White
                Write-Host "    Status: $($playback.PlaybackStatus)" -ForegroundColor White
            }
        }
    } else {
        Write-Host "  [FAIL] Could not get SessionManager" -ForegroundColor Red
    }
} catch {
    Write-Host "  [FAIL] GSMTC test error: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "  Full error: $($_.Exception)" -ForegroundColor Gray
}

Write-Host ""
Write-Host "=== Test Complete ===" -ForegroundColor Cyan
