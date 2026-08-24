"""Process Priority Manager - Manage process priorities for gaming optimization."""

import psutil
from typing import List, Dict, Set, Optional
from enum import IntEnum


class Priority(IntEnum):
    """Windows process priority classes."""
    REALTIME = 256
    HIGH = 128
    ABOVE_NORMAL = 32768
    NORMAL = 32
    BELOW_NORMAL = 16384
    IDLE = 64


# Critical system processes that should NEVER be lowered
CRITICAL_PROCESSES = {
    'system', 'registry', 'csrss.exe', 'lsass.exe', 'lsm.exe',
    'smss.exe', 'wininit.exe', 'winlogon.exe', 'services.exe',
    'svchost.exe', 'dwm.exe', 'explorer.exe', 'taskhost.exe',
    'taskhostw.exe', 'runtimebroker.exe', 'searchui.exe',
    'shellexperiencehost.exe', 'startmenuexperiencehost.exe',
    'applicationframehost.exe', 'systemsettings.exe',
    'fontdrvhost.exe', 'sihost.exe', 'ctfmon.exe',
}

# Applications to keep at NORMAL priority during gaming
PROTECTED_APPS = {
    'obs64.exe', 'obs32.exe',  # OBS Studio
    'discord.exe', 'discordcanary.exe', 'discordptb.exe',  # Discord
    'discorddevelopment.exe', 'discordcore.exe',
}

# Store original priorities for restoration
_original_priorities: Dict[int, int] = {}


def get_priority_name(priority: int) -> str:
    """Get human-readable priority name."""
    names = {
        256: 'Realtime',
        128: 'High',
        32768: 'Above Normal',
        32: 'Normal',
        16384: 'Below Normal',
        64: 'Idle',
    }
    return names.get(priority, f'Unknown({priority})')


def is_critical_process(name: str) -> bool:
    """Check if a process is critical and should not be modified."""
    return name.lower() in CRITICAL_PROCESSES


def is_protected_app(name: str) -> bool:
    """Check if an app should stay at normal priority."""
    return name.lower() in PROTECTED_APPS


def get_all_processes() -> List[Dict]:
    """Get all running processes with their priorities."""
    processes = []
    for proc in psutil.process_iter(['pid', 'name', 'nice']):
        try:
            info = proc.info
            processes.append({
                'pid': info['pid'],
                'name': info['name'],
                'priority': info['nice'],
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return processes


def set_process_priority(pid: int, priority: int) -> bool:
    """Set process priority. Returns True on success."""
    try:
        proc = psutil.Process(pid)
        proc.nice(priority)
        return True
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return False


def optimize_for_gaming(game_name: str) -> Dict:
    """Optimize all background processes for gaming.
    
    Returns summary of changes made.
    """
    global _original_priorities
    
    processes = get_all_processes()
    optimized = 0
    skipped_critical = 0
    skipped_protected = 0
    failed = 0
    
    for proc in processes:
        pid = proc['pid']
        name = proc['name']
        current_priority = proc['priority']
        
        # Skip critical processes
        if is_critical_process(name):
            skipped_critical += 1
            continue
        
        # Skip protected apps (OBS, Discord)
        if is_protected_app(name):
            skipped_protected += 1
            continue
        
        # Skip the game itself
        if name.lower() == game_name.lower():
            # Set game to high priority
            if set_process_priority(pid, Priority.HIGH):
                _original_priorities[pid] = current_priority
            continue
        
        # Store original priority for restoration
        if pid not in _original_priorities:
            _original_priorities[pid] = current_priority
        
        # Set to below normal
        if set_process_priority(pid, Priority.BELOW_NORMAL):
            optimized += 1
        else:
            failed += 1
    
    return {
        'optimized': optimized,
        'skipped_critical': skipped_critical,
        'skipped_protected': skipped_protected,
        'failed': failed,
        'game': game_name,
    }


def restore_all_priorities() -> Dict:
    """Restore all process priorities to their original values.
    
    Returns summary of restoration.
    """
    global _original_priorities
    
    restored = 0
    failed = 0
    
    for pid, original_priority in list(_original_priorities.items()):
        if set_process_priority(pid, original_priority):
            restored += 1
        else:
            failed += 1
    
    _original_priorities.clear()
    
    return {
        'restored': restored,
        'failed': failed,
    }


def get_protected_processes() -> List[str]:
    """Get list of protected process names."""
    return sorted(PROTECTED_APPS)


def get_critical_processes() -> List[str]:
    """Get list of critical process names."""
    return sorted(CRITICAL_PROCESSES)


def get_optimization_status() -> Dict:
    """Get current optimization status."""
    processes = get_all_processes()
    
    below_normal = sum(1 for p in processes if p['priority'] == Priority.BELOW_NORMAL)
    normal = sum(1 for p in processes if p['priority'] == Priority.NORMAL)
    above_normal = sum(1 for p in processes if p['priority'] in (Priority.ABOVE_NORMAL, Priority.HIGH, Priority.REALTIME))
    
    return {
        'total': len(processes),
        'below_normal': below_normal,
        'normal': normal,
        'elevated': above_normal,
        'stored_originals': len(_original_priorities),
    }
