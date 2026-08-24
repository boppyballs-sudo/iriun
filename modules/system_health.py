"""System Health - Real-time CPU, RAM, and disk usage monitoring with alerts."""

import time
import psutil


def get_cpu_info():
    """Get CPU usage and core count."""
    return {
        'percent': psutil.cpu_percent(interval=0.5),
        'cores': psutil.cpu_count(logical=False),
        'threads': psutil.cpu_count(logical=True),
        'freq': psutil.cpu_freq(),
    }


def get_memory_info():
    """Get RAM usage statistics."""
    mem = psutil.virtual_memory()
    swap = psutil.swap_memory()
    return {
        'total': mem.total,
        'used': mem.used,
        'available': mem.available,
        'percent': mem.percent,
        'swap_total': swap.total,
        'swap_used': swap.used,
        'swap_percent': swap.percent,
    }


def get_disk_info():
    """Get disk usage for all partitions."""
    partitions = []
    for part in psutil.disk_partitions(all=False):
        try:
            usage = psutil.disk_usage(part.mountpoint)
            partitions.append({
                'device': part.device,
                'mountpoint': part.mountpoint,
                'fstype': part.fstype,
                'total': usage.total,
                'used': usage.used,
                'free': usage.free,
                'percent': usage.percent,
            })
        except PermissionError:
            continue
    return partitions


def get_network_info():
    """Get network I/O counters."""
    net = psutil.net_io_counters()
    return {
        'bytes_sent': net.bytes_sent,
        'bytes_recv': net.bytes_recv,
        'packets_sent': net.packets_sent,
        'packets_recv': net.packets_recv,
    }


def check_alerts(cpu_percent, mem_percent, disk_partitions, cpu_threshold=80, mem_threshold=80, disk_threshold=90):
    """Check system metrics against thresholds and return alert messages."""
    alerts = []
    if cpu_percent >= cpu_threshold:
        alerts.append(f"HIGH CPU: {cpu_percent:.1f}% (threshold: {cpu_threshold}%)")
    if mem_percent >= mem_threshold:
        alerts.append(f"HIGH MEMORY: {mem_percent:.1f}% (threshold: {mem_threshold}%)")
    for part in disk_partitions:
        if part['percent'] >= disk_threshold:
            alerts.append(f"HIGH DISK on {part['mountpoint']}: {part['percent']:.1f}% (threshold: {disk_threshold}%)")
    return alerts


def format_bytes(n):
    """Format bytes to human-readable string."""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if n < 1024:
            return f"{n:.2f} {unit}"
        n /= 1024
    return f"{n:.2f} PB"


def display_health(cpu, mem, disks, net):
    """Display system health metrics in a formatted table."""
    print("\n===== System Health Dashboard =====\n")

    # CPU
    print("  [CPU]")
    freq_str = f"{cpu['freq'].current:.0f} MHz" if cpu['freq'] else "N/A"
    print(f"    Usage:     {cpu['percent']:>6.1f}%")
    print(f"    Cores:     {cpu['cores']} physical, {cpu['threads']} logical")
    print(f"    Frequency: {freq_str}")

    # Memory
    print("\n  [Memory]")
    print(f"    RAM:       {format_bytes(mem['used'])} / {format_bytes(mem['total'])} ({mem['percent']:.1f}%)")
    if mem['swap_total'] > 0:
        print(f"    Swap:      {format_bytes(mem['swap_used'])} / {format_bytes(mem['swap_total'])} ({mem['swap_percent']:.1f}%)")

    # Disk
    print("\n  [Disk]")
    for part in disks:
        bar_len = 30
        filled = int(bar_len * part['percent'] / 100)
        bar = '#' * filled + '-' * (bar_len - filled)
        print(f"    {part['mountpoint']:<10} [{bar}] {part['percent']:>5.1f}%")
        print(f"               {format_bytes(part['used'])} used / {format_bytes(part['total'])} total ({format_bytes(part['free'])} free)")

    # Network
    print("\n  [Network]")
    print(f"    Sent:     {format_bytes(net['bytes_sent'])} ({net['packets_sent']} packets)")
    print(f"    Received: {format_bytes(net['bytes_recv'])} ({net['packets_recv']} packets)")

    # Alerts
    alerts = check_alerts(cpu['percent'], mem['percent'], disks)
    print("\n  [Alerts]")
    if alerts:
        for alert in alerts:
            print(f"    !!! {alert}")
    else:
        print("    All metrics within normal range.")

    print("\n====================================")


def run():
    """Run the system health module with continuous monitoring."""
    print("\n--- System Health ---\n")
    print("Options:")
    print("  [s] Single snapshot")
    print("  [m] Monitor continuously (updates every 2 seconds)")
    print("  [b] Back to main menu")
    choice = input("Choice: ").strip().lower()

    if choice == 'b':
        return

    if choice == 'm':
        print("\nMonitoring... Press Ctrl+C to stop.\n")
        try:
            while True:
                cpu = get_cpu_info()
                mem = get_memory_info()
                disks = get_disk_info()
                net = get_network_info()
                display_health(cpu, mem, disks, net)
                time.sleep(2)
        except KeyboardInterrupt:
            print("\nMonitoring stopped.")
    else:
        cpu = get_cpu_info()
        mem = get_memory_info()
        disks = get_disk_info()
        net = get_network_info()
        display_health(cpu, mem, disks, net)


def run_all():
    """Non-interactive: display a single system health snapshot."""
    cpu = get_cpu_info()
    mem = get_memory_info()
    disks = get_disk_info()
    net = get_network_info()
    display_health(cpu, mem, disks, net)
