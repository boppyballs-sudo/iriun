# C# based GSMTC test - runs properly in .NET async context
Add-Type -ReferencedAssemblies System.Runtime.WindowsRuntime -Language CSharp @"
using System;
using System.Threading.Tasks;
using Windows.Media.Control;

public class GsmtcTest {
    public static string Test() {
        try {
            var task = Task.Run(async () => {
                var manager = await GlobalSystemMediaTransportControlsSessionManager.RequestAsync();
                if (manager == null) return "FAIL: manager is null";
                
                var sessions = manager.GetSessions();
                string result = $"OK: {sessions.Count} session(s)\n";
                
                if (sessions.Count == 0) {
                    result += "NO SESSIONS FOUND\n";
                    // Check if we can get current session
                    var current = manager.GetCurrentSession();
                    if (current != null) {
                        result += $"Current session: {current.SourceAppUserModelId}\n";
                    } else {
                        result += "No current session either\n";
                    }
                } else {
                    for (int i = 0; i < sessions.Count; i++) {
                        var s = sessions[i];
                        var info = s.GetPlaybackInfo();
                        var status = info != null ? info.PlaybackStatus.ToString() : "unknown";
                        try {
                            var props = await s.TryGetMediaPropertiesAsync();
                            result += $"[{i}] {s.SourceAppUserModelId}: '{props.Title}' by '{props.Artist}' [{status}]\n";
                        } catch (Exception ex) {
                            result += $"[{i}] {s.SourceAppUserModelId}: props error: {ex.Message} [{status}]\n";
                        }
                    }
                }
                return result;
            });
            task.Wait(5000);
            return task.Result;
        } catch (Exception ex) {
            return $"EXCEPTION: {ex.Message}\nInner: {ex.InnerException?.Message}";
        }
    }
}
"@ -ErrorAction SilentlyContinue

Write-Host "=== GSMTC C# Test ===" -ForegroundColor Cyan
$result = [GsmtcTest]::Test()
Write-Host $result
