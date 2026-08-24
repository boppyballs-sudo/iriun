using System;
using System.Threading.Tasks;
using Windows.Media.Control;

Console.WriteLine("=== GSMTC Media Session Test ===");
Console.WriteLine();

try
{
    Console.WriteLine("Requesting session manager...");
    var manager = await GlobalSystemMediaTransportControlsSessionManager.RequestAsync();
    
    if (manager == null)
    {
        Console.WriteLine("ERROR: Could not get session manager");
        return;
    }

    Console.WriteLine("[OK] SessionManager obtained");
    Console.WriteLine();

    var sessions = manager.GetSessions();
    Console.WriteLine($"Active sessions: {sessions.Count}");
    Console.WriteLine();

    if (sessions.Count == 0)
    {
        Console.WriteLine("[!!] No media sessions found");
        Console.WriteLine("Spotify is playing but not registering with GSMTC");
        return;
    }

    for (int i = 0; i < sessions.Count; i++)
    {
        var session = sessions[i];
        Console.WriteLine($"Session {i + 1}:");

        try
        {
            var props = await session.TryGetMediaPropertiesAsync();
            var playback = session.GetPlaybackInfo();
            var timeline = session.GetTimelineProperties();

            Console.WriteLine($"  Source: {session.SourceAppUserModelId}");
            Console.WriteLine($"  Title: {props.Title}");
            Console.WriteLine($"  Artist: {props.Artist}");
            Console.WriteLine($"  Status: {playback.PlaybackStatus}");
            Console.WriteLine($"  Position: {timeline.Position}");
            Console.WriteLine($"  Duration: {timeline.EndTime}");
        }
        catch (Exception ex)
        {
            Console.WriteLine($"  Error getting properties: {ex.Message}");
        }

        Console.WriteLine();
    }
}
catch (Exception ex)
{
    Console.WriteLine($"ERROR: {ex.Message}");
    Console.WriteLine($"Type: {ex.GetType().FullName}");
    Console.WriteLine($"Stack: {ex.StackTrace}");
}

Console.WriteLine("=== Test Complete ===");
