"""Game Detection - Detect fullscreen applications using Windows API."""

import ctypes
import ctypes.wintypes
import psutil
from typing import Optional, Dict

# Windows API constants
GWL_STYLE = -16
WS_MAXIMIZE = 0x01000000
SM_CXSCREEN = 0
SM_CYSCREEN = 1

# Windows API functions
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32


def get_screen_resolution() -> tuple:
    """Get primary screen resolution."""
    width = user32.GetSystemMetrics(SM_CXSCREEN)
    height = user32.GetSystemMetrics(SM_CYSCREEN)
    return width, height


def get_foreground_window() -> int:
    """Get handle of foreground window."""
    return user32.GetForegroundWindow()


def get_window_rect(hwnd: int) -> tuple:
    """Get window position and size."""
    rect = ctypes.wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    return rect.left, rect.top, rect.right, rect.bottom


def get_window_process(hwnd: int) -> Optional[Dict]:
    """Get process info for a window handle."""
    pid = ctypes.wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    
    try:
        proc = psutil.Process(pid.value)
        return {
            'pid': pid.value,
            'name': proc.name(),
            'exe': proc.exe() if proc.exe() else None,
        }
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return None


def is_window_fullscreen(hwnd: int) -> bool:
    """Check if a window is fullscreen."""
    if not hwnd:
        return False
    
    # Get window style
    style = user32.GetWindowLongW(hwnd, GWL_STYLE)
    
    # Check if window is maximized
    is_maximized = bool(style & WS_MAXIMIZE)
    
    # Get window rect
    left, top, right, bottom = get_window_rect(hwnd)
    window_width = right - left
    window_height = bottom - top
    
    # Get screen resolution
    screen_width, screen_height = get_screen_resolution()
    
    # Check if window covers entire screen (or close to it)
    # Allow small margins for window borders
    margin = 10
    covers_screen = (
        left <= margin and
        top <= margin and
        window_width >= screen_width - margin and
        window_height >= screen_height - margin
    )
    
    return covers_screen or is_maximized


def is_fullscreen_active() -> bool:
    """Check if the foreground window is fullscreen."""
    hwnd = get_foreground_window()
    return is_window_fullscreen(hwnd)


def get_foreground_process() -> Optional[Dict]:
    """Get process info of the foreground window."""
    hwnd = get_foreground_window()
    if hwnd:
        return get_window_process(hwnd)
    return None


def find_fullscreen_game() -> Optional[Dict]:
    """Find any running fullscreen application."""
    hwnd = get_foreground_window()
    if hwnd and is_window_fullscreen(hwnd):
        return get_window_process(hwnd)
    return None
