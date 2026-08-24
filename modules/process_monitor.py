"""Process Monitor - Monitor and manage running processes."""

import psutil


def get_top_processes(n=15):
    """Get top N processes sorted by CPU usage, with memory info."""
    processes = []
    for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent', 'memory_info']):
        try:
            info = proc.info
            processes.append({
                'pid': info['pid'],
                'name': info['name'],
                'cpu': info['cpu_percent'] or 0,
                'mem': info['memory_percent'] or 0,
                'mem_mb': (info['memory_info'].rss / (1024 * 1024)) if info['memory_info'] else 0,
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    processes.sort(key=lambda p: p['cpu'], reverse=True)
    return processes[:n]


def display_processes(processes):
    """Display processes in a formatted table."""
    print(f"\n{'PID':>8}  {'CPU%':>6}  {'MEM%':>6}  {'MEM MB':>8}  {'Name'}")
    print("-" * 60)
    for p in processes:
        print(f"{p['pid']:>8}  {p['cpu']:>6.1f}  {p['mem']:>6.1f}  {p['mem_mb']:>8.1f}  {p['name']}")


def kill_process(pid):
    """Try to kill a process by PID. Returns True on success."""
    try:
        proc = psutil.Process(pid)
        name = proc.name()
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except psutil.TimeoutExpired:
            proc.kill()
        print(f"  Terminated: {name} (PID {pid})")
        return True
    except psutil.NoSuchProcess:
        print(f"  No process found with PID {pid}.")
        return False
    except psutil.AccessDenied:
        print(f"  Access denied for PID {pid}. Try running as administrator.")
        return False


def suggest_heavy_processes(processes, cpu_threshold=5.0, mem_threshold=3.0):
    """Return processes exceeding resource thresholds."""
    heavy = []
    for p in processes:
        if p['cpu'] > cpu_threshold or p['mem'] > mem_threshold:
            heavy.append(p)
    return heavy


def run():
    """Run the process monitor module."""
    print("Gathering process data (first sample may show 0% CPU)...")
    psutil.cpu_percent(interval=0.5)
    processes = get_top_processes(15)
    display_processes(processes)

    heavy = suggest_heavy_processes(processes)
    if heavy:
        print(f"\n--- Resource-heavy processes detected ({len(heavy)}) ---")
        display_processes(heavy)

    while True:
        print("\nOptions:")
        print("  [r] Refresh process list")
        print("  [k] Kill a process by PID")
        print("  [b] Back to main menu")
        choice = input("Choice: ").strip().lower()

        if choice == 'b':
            break
        elif choice == 'r':
            processes = get_top_processes(15)
            display_processes(processes)
            heavy = suggest_heavy_processes(processes)
            if heavy:
                print(f"\n--- Resource-heavy processes detected ({len(heavy)}) ---")
                display_processes(heavy)
        elif choice == 'k':
            pid_input = input("Enter PID to kill: ").strip()
            if pid_input.isdigit():
                kill_process(int(pid_input))
            else:
                print("  Invalid PID.")
        else:
            print("  Unknown option.")


def run_all():
    """Non-interactive: display top processes and highlight heavy ones."""
    psutil.cpu_percent(interval=0.5)
    processes = get_top_processes(15)
    display_processes(processes)
    heavy = suggest_heavy_processes(processes)
    if heavy:
        print(f"\n--- Resource-heavy processes detected ({len(heavy)}) ---")
        display_processes(heavy)
