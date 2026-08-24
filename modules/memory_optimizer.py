"""Memory Optimizer - Optimize RAM usage and manage page file."""

import ctypes
import subprocess
import sys
import psutil

from modules.ui import (
    Colors,
    print_header,
    print_separator,
    print_success,
    print_error,
    print_warning,
    print_info,
    print_status,
    print_menu_item,
)


def format_bytes(n):
    """Format bytes to human-readable string."""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if n < 1024:
            return f"{n:.2f} {unit}"
        n /= 1024
    return f"{n:.2f} PB"


def get_memory_stats():
    """Get detailed memory statistics."""
    mem = psutil.virtual_memory()
    swap = psutil.swap_memory()
    return {
        'total': mem.total,
        'used': mem.used,
        'available': mem.available,
        'percent': mem.percent,
        'buffers': getattr(mem, 'buffers', 0),
        'cached': getattr(mem, 'cached', 0),
        'swap_total': swap.total,
        'swap_used': swap.used,
        'swap_free': swap.free,
        'swap_percent': swap.percent,
    }


def display_memory_stats(stats):
    """Display memory statistics in a formatted view."""
    print_header("MEMORY STATISTICS")

    print(f"  {Colors.BRIGHT_WHITE}{Colors.BOLD}Physical Memory{Colors.RESET}")
    print_separator("-", 40, Colors.DIM)
    print(f"    Total:     {Colors.BRIGHT_CYAN}{format_bytes(stats['total'])}{Colors.RESET}")
    print(f"    Used:      {Colors.BRIGHT_YELLOW}{format_bytes(stats['used'])}{Colors.RESET}")
    print(f"    Available: {Colors.BRIGHT_GREEN}{format_bytes(stats['available'])}{Colors.RESET}")
    print(f"    Usage:     {Colors.BRIGHT_WHITE}{stats['percent']:.1f}%{Colors.RESET}")
    if stats['buffers'] > 0:
        print(f"    Buffers:   {format_bytes(stats['buffers'])}")
    if stats['cached'] > 0:
        print(f"    Cached:    {format_bytes(stats['cached'])}")

    if stats['swap_total'] > 0:
        print(f"\n  {Colors.BRIGHT_WHITE}{Colors.BOLD}Swap / Page File{Colors.RESET}")
        print_separator("-", 40, Colors.DIM)
        print(f"    Total:     {Colors.BRIGHT_CYAN}{format_bytes(stats['swap_total'])}{Colors.RESET}")
        print(f"    Used:      {Colors.BRIGHT_YELLOW}{format_bytes(stats['swap_used'])}{Colors.RESET}")
        print(f"    Free:      {Colors.BRIGHT_GREEN}{format_bytes(stats['swap_free'])}{Colors.RESET}")
        print(f"    Usage:     {Colors.BRIGHT_WHITE}{stats['swap_percent']:.1f}%{Colors.RESET}")

    print()


def clear_standby_memory():
    """Clear standby memory on Windows by emptying process working sets."""
    if sys.platform != 'win32':
        print("  Standby memory clearing is only supported on Windows.")
        return False

    kernel32 = ctypes.windll.kernel32
    psapi = ctypes.windll.psapi

    cleared = 0
    errors = 0

    for proc in psutil.process_iter(['pid', 'name']):
        try:
            handle = kernel32.OpenProcess(
                0x0800,  # PROCESS_QUERY_LIMITED_INFORMATION
                False,
                proc.info['pid']
            )
            if handle:
                psapi.EmptyWorkingSet(handle)
                kernel32.CloseHandle(handle)
                cleared += 1
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            errors += 1
        except Exception:
            errors += 1

    print(f"  Cleared working sets for {cleared} processes.")
    if errors > 0:
        print(f"  Skipped {errors} processes (access denied or not found).")
    return True


def get_page_file_info():
    """Get current page file configuration via WMI."""
    if sys.platform != 'win32':
        return None

    try:
        result = subprocess.run(
            ['powershell', '-Command',
             'Get-CimInstance -ClassName Win32_PageFileSetting | '
             'Select-Object Name, InitialSize, MaximumSize | Format-List'],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        pass
    return None


def suggest_page_file_size():
    """Suggest optimal page file size based on installed RAM."""
    mem = psutil.virtual_memory()
    ram_gb = mem.total / (1024 ** 3)

    if ram_gb <= 4:
        initial = int(ram_gb * 1024)
        maximum = int(ram_gb * 1024 * 1.5)
    elif ram_gb <= 8:
        initial = int(ram_gb * 1024)
        maximum = int(ram_gb * 1024 * 1.5)
    elif ram_gb <= 16:
        initial = int(4 * 1024)
        maximum = int(8 * 1024)
    else:
        initial = int(4 * 1024)
        maximum = int(8 * 1024)

    return {
        'ram_gb': round(ram_gb, 1),
        'initial_mb': initial,
        'maximum_mb': maximum,
    }


def display_page_file_info():
    """Display current page file info and suggestions."""
    print("\n===== Page File Settings =====\n")

    current = get_page_file_info()
    if current:
        print("  Current Configuration:")
        for line in current.split('\n'):
            print(f"    {line.strip()}")
    else:
        print("  Current Configuration: Unable to retrieve (may need admin).")

    suggestion = suggest_page_file_size()
    print(f"\n  Based on {suggestion['ram_gb']} GB RAM:")
    print(f"    Suggested Initial Size: {suggestion['initial_mb']} MB")
    print(f"    Suggested Maximum Size: {suggestion['maximum_mb']} MB")

    print("\n  To modify, run as Administrator and use:")
    print("    System Properties > Advanced > Performance Settings > Advanced > Virtual Memory")
    print("\n===============================")


def optimize_memory():
    """Run all memory optimization steps."""
    print("\n--- Memory Optimizer ---\n")

    print("[1/3] Current Memory Stats")
    stats = get_memory_stats()
    display_memory_stats(stats)

    print("[2/3] Clearing Standby Memory...")
    clear_standby_memory()

    print("\n[3/3] Page File Settings")
    display_page_file_info()

    print("\nMemory optimization complete.")


def run():
    """Run the memory optimizer module."""
    while True:
        print_header("MEMORY OPTIMIZER")
        print_menu_item("s", "Show memory stats", "View current RAM usage", Colors.BRIGHT_CYAN)
        print_menu_item("c", "Clear standby memory", "Free cached RAM", Colors.BRIGHT_GREEN)
        print_menu_item("p", "Page file settings", "View/configure swap", Colors.BRIGHT_CYAN)
        print_menu_item("o", "Full optimization", "All steps above", Colors.BRIGHT_MAGENTA)
        print_menu_item("b", "Back to main menu", "", Colors.BRIGHT_RED)
        choice = input(f"\n  {Colors.BRIGHT_CYAN}Choice: {Colors.RESET}").strip().lower()

        if choice == 'b':
            break
        elif choice == 's':
            stats = get_memory_stats()
            display_memory_stats(stats)
        elif choice == 'c':
            clear_standby_memory()
        elif choice == 'p':
            display_page_file_info()
        elif choice == 'o':
            optimize_memory()
        else:
            print("  Unknown option.")


def run_all():
    """Non-interactive: run full memory optimization."""
    optimize_memory()
