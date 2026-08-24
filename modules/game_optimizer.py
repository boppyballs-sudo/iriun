"""IRIUN - Game Optimizer."""

import os
import sys
import time
import subprocess
from typing import Optional, Dict, List

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.game_detection import (
    is_fullscreen_active,
    find_fullscreen_game,
    get_foreground_process,
)
from modules.priority_manager import (
    optimize_for_gaming,
    restore_all_priorities,
    get_protected_processes,
    get_critical_processes,
    get_optimization_status,
    get_all_processes,
    get_priority_name,
)
from modules import journal
from modules.ui import (
    Colors,
    print_banner as ui_banner,
    print_header,
    print_separator,
    print_success,
    print_error,
    print_warning,
    print_info,
    print_status,
    print_menu_item,
    animate_dots,
)


# Power Plan GUIDs
BALANCED_GUID = "381b4222-f694-41f0-9685-ff5bb260df2e"
HIGH_PERFORMANCE_GUID = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"
ULTIMATE_PERFORMANCE_GUID = "e9a42b02-d5df-448d-aa00-03f14749eb61"

# Windows Graphics Preference values (HKCU UserGpuPreferences)
GPU_PREF_HIGH = "GpuPreference=2;"
GPU_PREF_SAVE_ENERGY = "GpuPreference=1;"
GPU_PREF_DEFAULT = "GpuPreference=0;"


def print_banner():
    """Print the optimizer banner using shared UI."""
    ui_banner(
        "IRIUN - GAME OPTIMIZER",
        "Auto-detect & optimize fullscreen games",
        Colors.BRIGHT_MAGENTA,
    )


def get_current_power_plan() -> str:
    """Get the current active power plan name."""
    try:
        result = subprocess.run(
            ["powercfg", "/getactivescheme"],
            capture_output=True,
            text=True,
            timeout=10,
            creationflags=0x08000000,
        )
        if result.returncode == 0:
            output = result.stdout.strip()
            if "(" in output and ")" in output:
                return output.split("(")[1].split(")")[0]
        return "Unknown"
    except Exception:
        return "Unknown"


def get_current_power_plan_guid() -> str:
    """Get the current active power plan GUID."""
    try:
        result = subprocess.run(
            ["powercfg", "/getactivescheme"],
            capture_output=True, text=True, timeout=10,
            creationflags=0x08000000,
        )
        if result.returncode == 0:
            output = result.stdout.strip()
            if "GUID:" in output:
                return output.split("GUID:")[1].split("(")[0].strip()
    except Exception:
        pass
    return BALANCED_GUID


def _get_available_plans():
    """Get all available power plans as {name_lower: guid} dict."""
    plans = {}
    try:
        result = subprocess.run(
            ["powercfg", "/list"],
            capture_output=True, text=True, timeout=10,
            creationflags=0x08000000,
        )
        if result.returncode == 0:
            for line in result.stdout.splitlines():
                if "Power Scheme GUID:" in line:
                    guid_part = line.split("Power Scheme GUID:")[1].strip()
                    guid = guid_part.split("(")[0].strip()
                    name = guid_part.split("(")[1].rstrip(")").strip().lower() if "(" in guid_part else ""
                    if name and guid:
                        plans[name] = guid
    except Exception:
        pass
    return plans


def set_power_plan(guid: str) -> bool:
    """Set the active power plan."""
    try:
        result = subprocess.run(
            ["powercfg", "/setactive", guid],
            capture_output=True, text=True, timeout=10,
            creationflags=0x08000000,
        )
        return result.returncode == 0
    except Exception:
        return False


def _find_best_performance_plan():
    """Find the best available performance plan in priority order.

    Priority:
    1. Iriun Ultimate Performance (custom imported plan)
    2. Quaked Ultimate Performance (original name from GitHub)
    3. Windows built-in Ultimate Performance
    4. Windows High Performance
    5. Current plan (no change needed)
    """
    plans = _get_available_plans()
    current_guid = get_current_power_plan_guid()

    # Priority 1: Iriun/Quaked Ultimate Performance (custom plan)
    for name, guid in plans.items():
        if "iriu" in name and "ultimate" in name and "performance" in name:
            if guid.lower() != current_guid.lower():
                return guid, "Iriun Ultimate Performance"
            return None, "Already on Iriun Ultimate Performance"

    for name, guid in plans.items():
        if "quaked" in name and "ultimate" in name and "performance" in name:
            if guid.lower() != current_guid.lower():
                return guid, "Quaked Ultimate Performance"
            return None, "Already on Quaked Ultimate Performance"

    # Priority 2: Windows built-in Ultimate Performance
    if ULTIMATE_PERFORMANCE_GUID.lower() in [g.lower() for g in plans.values()]:
        if ULTIMATE_PERFORMANCE_GUID.lower() != current_guid.lower():
            return ULTIMATE_PERFORMANCE_GUID, "Windows Ultimate Performance"
        return None, "Already on Ultimate Performance"

    # Priority 3: Try to create Ultimate Performance
    try:
        subprocess.run(
            ["powercfg", "/duplicatescheme", ULTIMATE_PERFORMANCE_GUID],
            capture_output=True, timeout=10, creationflags=0x08000000,
        )
        # Re-check after creation
        new_plans = _get_available_plans()
        if ULTIMATE_PERFORMANCE_GUID.lower() in [g.lower() for g in new_plans.values()]:
            if ULTIMATE_PERFORMANCE_GUID.lower() != current_guid.lower():
                return ULTIMATE_PERFORMANCE_GUID, "Windows Ultimate Performance (created)"
            return None, "Already on Ultimate Performance"
    except Exception:
        pass

    # Priority 4: High Performance
    if HIGH_PERFORMANCE_GUID.lower() in [g.lower() for g in plans.values()]:
        if HIGH_PERFORMANCE_GUID.lower() != current_guid.lower():
            return HIGH_PERFORMANCE_GUID, "High Performance"
        return None, "Already on High Performance"

    return None, "No better performance plan found"


def ensure_ultimate_performance() -> bool:
    """Auto-detect and switch to the best available performance power plan.

    Checks in order: Iriun Ultimate > Quaked Ultimate > Windows Ultimate > High Performance.
    If already on the best plan, does nothing.
    """
    try:
        # Record the original plan so Undo can restore it
        journal.note_active_power_plan("game")

        guid, plan_name = _find_best_performance_plan()

        if guid is None:
            print_status(f"Power plan: {plan_name}", "INFO")
            return True

        print_status(f"Switching to: {plan_name}...")
        if set_power_plan(guid):
            # Disable power throttling (journaled)
            journal.set_registry_value(
                "game", "HKLM",
                r"SYSTEM\CurrentControlSet\Control\Power\PowerThrottling",
                "PowerThrottlingOff", 1, "REG_DWORD",
            )
            print_status(f"Power plan switched to {plan_name}", "SUCCESS")
            return True

        print_status(f"Could not activate {plan_name}", "WARNING")
        return False
    except Exception as e:
        print_status(f"Error with power plan: {e}", "ERROR")
        return False


def get_original_power_plan_guid() -> Optional[str]:
    """Return the pre-optimization plan GUID recorded in the journal, if any."""
    for entry in journal.pending_changes():
        if entry["kind"] == "power" and entry.get("category") == "game":
            guid = entry.get("original", {}).get("guid")
            if guid:
                return guid
    return None


def restore_balanced_power_plan() -> bool:
    """Restore the power plan that was active before optimization."""
    original = get_original_power_plan_guid()
    if original and set_power_plan(original):
        print_status("Power plan restored to pre-optimization plan", "SUCCESS")
        return True
    print_status("Restoring Balanced power plan...")
    if set_power_plan(BALANCED_GUID):
        print_status("Power plan restored to Balanced", "SUCCESS")
        return True
    print_status("Could not restore power plan", "WARNING")
    return False


def set_game_gpu_preference(exe_name: str, pref: str = GPU_PREF_HIGH) -> bool:
    """Persistently assign a Windows Graphics preference for a game executable.

    This is the same toggle as Settings > Display > Graphics > per-app GPU
    choice. On hybrid-graphics laptops it forces the game onto the fast GPU;
    on desktops with an iGPU it prevents accidental iGPU rendering.
    Journaled + reversible via Undo All Changes.
    """
    name = os.path.basename(exe_name or "").strip()
    if not name.lower().endswith(".exe"):
        name = f"{name}.exe" if name else ""
    if not name:
        return False
    res = journal.set_registry_value(
        "game", "HKCU",
        r"Software\Microsoft\DirectX\UserGpuPreferences",
        name, pref, "REG_SZ",
    )
    if res["ok"]:
        verb = "high-performance GPU" if pref == GPU_PREF_HIGH else pref
        print_status(f"{name} -> {verb} (persistent)", "SUCCESS")
    else:
        print_status(res["message"], "ERROR")
    return res["ok"]


def display_process_list(processes: List[Dict], title: str, max_display: int = 10):
    """Display a list of processes."""
    print(f"\n  {Colors.BRIGHT_WHITE}{title}:{Colors.RESET}")
    print_separator("-", 56, Colors.DIM)
    print(f"  {Colors.DIM}{'PID':>8}  {'Priority':<15}  {'Name'}{Colors.RESET}")
    print_separator("-", 56, Colors.DIM)
    for proc in processes[:max_display]:
        print(f"  {proc['pid']:>8}  {Colors.BRIGHT_YELLOW}{get_priority_name(proc['priority']):<15}{Colors.RESET}  {proc['name']}")
    if len(processes) > max_display:
        print(f"  {Colors.DIM}... and {len(processes) - max_display} more{Colors.RESET}")


def monitor_games(use_power_plan: bool = True, hidden: bool = False):
    """Main game monitoring loop. Defaults to power plan switching ON."""
    print_banner()

    print_status("Initializing game detection system...")
    time.sleep(0.5)

    # Show current system state
    current_plan = get_current_power_plan()
    print_status(f"Current power plan: {Colors.BRIGHT_WHITE}{current_plan}{Colors.RESET}")

    stats = get_optimization_status()
    print_status(f"Total processes running: {stats['total']}")
    print_status(f"Protected apps: OBS, Discord (will stay at Normal priority)")
    print_status(f"Critical system processes: Will not be modified")

    if use_power_plan:
        print_status(f"Power plan switching: {Colors.BRIGHT_GREEN}ENABLED{Colors.RESET}")
    else:
        print_status(f"Power plan switching: {Colors.BRIGHT_YELLOW}DISABLED{Colors.RESET}")

    print()
    print_separator("=", 60, Colors.BRIGHT_CYAN)
    print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}SCANNING FOR FULLSCREEN GAMES...{Colors.RESET}")
    print(f"  {Colors.DIM}Press Ctrl+C to stop and restore all priorities{Colors.RESET}")
    print_separator("=", 60, Colors.BRIGHT_CYAN)
    print()
    
    game_detected = False
    current_game = None
    start_time = time.time()
    scan_count = 0
    
    try:
        while True:
            scan_count += 1
            
            # Show scanning indicator every 10 scans
            if scan_count % 10 == 0 and not game_detected:
                elapsed = int(time.time() - start_time)
                print_status(f"Scanning... ({elapsed}s elapsed, {scan_count} scans)", "DETECT")
            
            # Check for fullscreen application
            game_info = find_fullscreen_game()
            
            if game_info and not game_detected:
                # New game detected!
                game_detected = True
                current_game = game_info['name']

                print()
                print_separator("=", 60, Colors.BRIGHT_GREEN)
                print(f"  {Colors.BRIGHT_GREEN}{Colors.BOLD}GAME DETECTED: {current_game}{Colors.RESET}")
                print(f"  {Colors.DIM}PID: {game_info['pid']}{Colors.RESET}")
                print_separator("=", 60, Colors.BRIGHT_GREEN)
                print()
                
                # Switch power plan
                if use_power_plan:
                    ensure_ultimate_performance()
                
                # Persistently assign the high-performance GPU to this game
                set_game_gpu_preference(current_game)
                
                # Optimize process priorities
                print_status(f"Optimizing system for {current_game}...")
                result = optimize_for_gaming(current_game)
                
                print()
                print_separator("=", 60, Colors.BRIGHT_GREEN)
                print(f"  {Colors.BRIGHT_GREEN}{Colors.BOLD}OPTIMIZATION COMPLETE{Colors.RESET}")
                print_separator("=", 60, Colors.BRIGHT_GREEN)
                print_status(f"Processes set to Below Normal: {result['optimized']}", "SUCCESS")
                print_status(f"Protected apps kept at Normal: {result['skipped_protected']}", "SUCCESS")
                print_status(f"Critical processes untouched: {result['skipped_critical']}", "SUCCESS")
                print_status(f"Game ({current_game}) set to HIGH priority", "SUCCESS")
                print()
                
                # Show optimized process list
                all_procs = get_all_processes()
                below_normal = [p for p in all_procs if p['priority'] == 16384]  # BELOW_NORMAL
                if below_normal:
                    display_process_list(below_normal, "Processes set to Below Normal", 15)
                
                print()
                print_separator("=", 60, Colors.BRIGHT_CYAN)
                print(f"  {Colors.BRIGHT_CYAN}MONITORING FOR GAME EXIT...{Colors.RESET}")
                print(f"  {Colors.BRIGHT_WHITE}Game: {current_game}{Colors.RESET}")
                print_separator("=", 60, Colors.BRIGHT_CYAN)
                print()
                
                start_time = time.time()
            
            elif not game_info and game_detected:
                # Game closed
                game_detected = False
                
                print()
                print_separator("=", 60, Colors.BRIGHT_YELLOW)
                print(f"  {Colors.BRIGHT_YELLOW}GAME CLOSED: {current_game}{Colors.RESET}")
                print_separator("=", 60, Colors.BRIGHT_YELLOW)
                print()
                
                # Restore process priorities
                print_status("Restoring process priorities...")
                result = restore_all_priorities()
                print_status(f"Restored {result['restored']} processes to Normal priority", "SUCCESS")
                
                # Restore power plan
                if use_power_plan:
                    restore_balanced_power_plan()
                
                print()
                print_separator("=", 60, Colors.BRIGHT_GREEN)
                print(f"  {Colors.BRIGHT_GREEN}{Colors.BOLD}SYSTEM RESTORED TO NORMAL{Colors.RESET}")
                print_separator("=", 60, Colors.BRIGHT_GREEN)
                print()
                print_status("Continuing to scan for games...")
                print()
                
                current_game = None
                scan_count = 0
            
            elif game_detected and current_game:
                # Game still running - show periodic status
                if scan_count % 15 == 0:
                    elapsed = int(time.time() - start_time)
                    stats = get_optimization_status()
                    print_status(f"Game running: {current_game} | Time: {elapsed}s | Optimized: {stats['below_normal']} processes", "DETECT")
            
            time.sleep(2)
            
    except KeyboardInterrupt:
        print()
        print_separator("=", 60, Colors.BRIGHT_RED)
        print(f"  {Colors.BRIGHT_RED}{Colors.BOLD}STOPPING GAME OPTIMIZER{Colors.RESET}")
        print_separator("=", 60, Colors.BRIGHT_RED)
        print()
        
        if game_detected:
            print_status("Restoring priorities before exit...")
            result = restore_all_priorities()
            print_status(f"Restored {result['restored']} processes", "SUCCESS")
            
            if use_power_plan:
                restore_balanced_power_plan()
        
        print()
        print_status("Game Optimizer stopped.", "INFO")
        print()


def manual_optimize():
    """Manually optimize for current foreground process."""
    print_banner()
    print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}MANUAL OPTIMIZATION MODE{Colors.RESET}")
    print_separator("=", 60, Colors.BRIGHT_CYAN)
    print()

    proc = get_foreground_process()
    if not proc:
        print_error("No foreground process detected!")
        input(f"\n  {Colors.DIM}Press Enter to continue...{Colors.RESET}")
        return

    print_status(f"Foreground process: {Colors.BRIGHT_WHITE}{proc['name']}{Colors.RESET}")
    print_status(f"PID: {proc['pid']}")
    print()

    confirm = input(f"  {Colors.BRIGHT_YELLOW}Optimize for {proc['name']}? (y/n): {Colors.RESET}").strip().lower()
    if confirm != 'y':
        print_warning("Cancelled.")
        input(f"\n  {Colors.DIM}Press Enter to continue...{Colors.RESET}")
        return

    print()
    print_status(f"Optimizing for {proc['name']}...")
    result = optimize_for_gaming(proc['name'])

    print()
    print_separator("=", 60, Colors.BRIGHT_GREEN)
    print(f"  {Colors.BRIGHT_GREEN}{Colors.BOLD}OPTIMIZATION COMPLETE{Colors.RESET}")
    print_separator("=", 60, Colors.BRIGHT_GREEN)
    print_status(f"Processes optimized: {result['optimized']}", "SUCCESS")
    print_status(f"Protected apps: {result['skipped_protected']}", "SUCCESS")
    print_status(f"Critical processes: {result['skipped_critical']}", "SUCCESS")

    print()
    input(f"  {Colors.DIM}Press Enter to restore priorities...{Colors.RESET}")

    print()
    print_status("Restoring priorities...")
    result = restore_all_priorities()
    print_status(f"Restored {result['restored']} processes", "SUCCESS")

    print()
    input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")


def run():
    """Run the game optimizer module with menu."""
    while True:
        print_banner()

        # Show current power plan status
        current_plan = get_current_power_plan()
        print(f"  {Colors.BRIGHT_WHITE}Current Power Plan:{Colors.RESET} {Colors.BRIGHT_CYAN}{current_plan}{Colors.RESET}")
        print()

        print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}GAME DETECTION{Colors.RESET}")
        print_separator("-", 50, Colors.DIM)
        print_menu_item(1, "Start Game Monitor", "Auto-detect fullscreen games + optimize", Colors.BRIGHT_GREEN)
        print_menu_item(2, "Manual Optimize", "Optimize current foreground app", Colors.BRIGHT_CYAN)
        print_menu_item(3, "Set GPU Preference", "Force high-performance GPU for a game", Colors.BRIGHT_CYAN)

        print(f"\n  {Colors.BRIGHT_WHITE}{Colors.BOLD}RESTORE{Colors.RESET}")
        print_separator("-", 50, Colors.DIM)
        print_menu_item(4, "Restore All", "Undo priorities + power plan", Colors.BRIGHT_YELLOW)
        print_menu_item(5, "Exit", "", Colors.BRIGHT_RED)

        choice = input(f"\n  {Colors.BRIGHT_MAGENTA}Select option: {Colors.RESET}").strip()

        if choice == '1':
            monitor_games(use_power_plan=True)
        elif choice == '2':
            manual_optimize()
        elif choice == '3':
            exe = input(f"  {Colors.BRIGHT_WHITE}Game executable name (e.g. Cyberpunk2077.exe): {Colors.RESET}").strip()
            print()
            if set_game_gpu_preference(exe):
                print_status("Takes effect the next time the game starts", "INFO")
            else:
                print_status("Invalid executable name", "ERROR")
            input(f"\n  {Colors.DIM}Press Enter to continue...{Colors.RESET}")
        elif choice == '4':
            print()
            print_status("Restoring all priorities...")
            result = restore_all_priorities()
            restore_balanced_power_plan()
            print_status(f"Restored {result['restored']} processes", "SUCCESS")
            print()
            input(f"  {Colors.DIM}Press Enter to continue...{Colors.RESET}")
        elif choice == '5':
            print()
            print_status("Goodbye!", "INFO")
            break
        else:
            print_error("Invalid option!")
            time.sleep(1)


if __name__ == "__main__":
    import sys
    
    # Parse command line arguments
    args = sys.argv[1:]
    use_power_plan = "--power-plan" in args
    hidden = "--hidden" in args
    
    # Remove flags from args to get the main command
    clean_args = [a for a in args if not a.startswith("--")]
    
    if clean_args:
        command = clean_args[0]
        if command == "monitor":
            monitor_games(use_power_plan=use_power_plan, hidden=hidden)
        elif command == "manual":
            manual_optimize()
        elif command == "restore":
            result = restore_all_priorities()
            if use_power_plan:
                restore_balanced_power_plan()
            print(f"  Restored {result['restored']} processes")
        else:
            print(f"  Unknown argument: {command}")
            print("  Usage: python game_optimizer.py [monitor|manual|restore] [--power-plan] [--hidden]")
    else:
        run()
