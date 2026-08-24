"""Shared UI utilities - Colors, animations, styled output.

Used by all modules for consistent, polished terminal output.
"""

import os
import sys
import time
import ctypes


# ============================================================================
# ANSI COLOR CODES
# ============================================================================
class Colors:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    UNDERLINE = "\033[4m"

    BLACK = "\033[30m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"

    BRIGHT_RED = "\033[91m"
    BRIGHT_GREEN = "\033[92m"
    BRIGHT_YELLOW = "\033[93m"
    BRIGHT_BLUE = "\033[94m"
    BRIGHT_MAGENTA = "\033[95m"
    BRIGHT_CYAN = "\033[96m"
    BRIGHT_WHITE = "\033[97m"

    BG_BLACK = "\033[40m"
    BG_RED = "\033[41m"
    BG_GREEN = "\033[42m"
    BG_YELLOW = "\033[43m"
    BG_BLUE = "\033[44m"
    BG_MAGENTA = "\033[45m"
    BG_CYAN = "\033[46m"
    BG_WHITE = "\033[47m"


# ============================================================================
# TERMINAL SETUP
# ============================================================================
def enable_ansi():
    """Enable ANSI color support on Windows."""
    if sys.platform == "win32":
        try:
            kernel32 = ctypes.windll.kernel32
            kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)
        except Exception:
            pass


def clear():
    """Clear the terminal screen."""
    os.system("cls" if os.name == "nt" else "clear")


# ============================================================================
# ANIMATIONS
# ============================================================================
def animate_text(text, color=Colors.BRIGHT_CYAN, delay=0.02):
    """Print text with a typing animation."""
    for char in text:
        print(f"{color}{char}{Colors.RESET}", end="", flush=True)
        time.sleep(delay)
    print()


def animate_dots(text, color=Colors.BRIGHT_CYAN, count=3, delay=0.15):
    """Print text followed by animated dots."""
    print(f"  {color}{text}{Colors.RESET}", end="", flush=True)
    for _ in range(count):
        time.sleep(delay)
        print(".", end="", flush=True)
    print()


def loading_bar(text, duration=1.0, width=30, color=Colors.BRIGHT_CYAN):
    """Show a loading bar animation."""
    print(f"  {color}{text}{Colors.RESET}")
    for i in range(width + 1):
        filled = "█" * i + "░" * (width - i)
        pct = int((i / width) * 100)
        print(f"\r  {Colors.BRIGHT_GREEN}[{filled}] {pct}%{Colors.RESET}", end="", flush=True)
        time.sleep(duration / width)
    print()


def spinner(text, duration=1.0, color=Colors.BRIGHT_CYAN):
    """Show a spinning animation."""
    frames = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
    end_time = time.time() + duration
    i = 0
    while time.time() < end_time:
        print(f"\r  {color}{frames[i % len(frames)]} {text}{Colors.RESET}", end="", flush=True)
        time.sleep(0.08)
        i += 1
    print(f"\r  {Colors.BRIGHT_GREEN}✓ {text}{Colors.RESET}")


# ============================================================================
# STYLED PRINT FUNCTIONS
# ============================================================================
def print_header(text, color=Colors.BRIGHT_CYAN):
    """Print a styled header with box drawing."""
    width = max(len(text) + 4, 40)
    border = "═" * width
    padding = " " * ((width - len(text) - 2) // 2)
    remainder = width - len(text) - 2 - len(padding)
    padding_r = " " * remainder
    print()
    print(f"  {color}╔{border}╗")
    print(f"  ║{padding}{Colors.BRIGHT_WHITE}{Colors.BOLD} {text} {Colors.RESET}{color}{padding_r}║")
    print(f"  ╚{border}╝{Colors.RESET}")
    print()


def print_banner(title, subtitle=None, color=Colors.BRIGHT_CYAN):
    """Print a full banner with title and optional subtitle."""
    width = 60
    border = "═" * width
    print()
    print(f"  {color}╔{border}╗")
    print(f"  ║{' ' * width}║")
    # Title centered
    title_pad = (width - len(title)) // 2
    title_r = width - len(title) - title_pad
    print(f"  ║{' ' * title_pad}{Colors.BRIGHT_WHITE}{Colors.BOLD}{title}{Colors.RESET}{color}{' ' * title_r}║")
    if subtitle:
        sub_pad = (width - len(subtitle)) // 2
        sub_r = width - len(subtitle) - sub_pad
        print(f"  ║{' ' * sub_pad}{Colors.DIM}{subtitle}{Colors.RESET}{color}{' ' * sub_r}║")
    print(f"  ║{' ' * width}║")
    print(f"  ╚{border}╝{Colors.RESET}")
    print()


def print_separator(char="─", width=60, color=Colors.DIM):
    """Print a styled separator line."""
    print(f"  {color}{char * width}{Colors.RESET}")


def print_success(text):
    """Print a success message."""
    print(f"  {Colors.BRIGHT_GREEN}✓ {text}{Colors.RESET}")


def print_error(text):
    """Print an error message."""
    print(f"  {Colors.BRIGHT_RED}✗ {text}{Colors.RESET}")


def print_warning(text):
    """Print a warning message."""
    print(f"  {Colors.BRIGHT_YELLOW}⚠ {text}{Colors.RESET}")


def print_info(text):
    """Print an info message."""
    print(f"  {Colors.BRIGHT_CYAN}ℹ {text}{Colors.RESET}")


def print_status(text, level="INFO"):
    """Print a status message with timestamp and level icon."""
    ts = time.strftime("%H:%M:%S")
    icons = {
        "INFO": (Colors.BRIGHT_CYAN, "●"),
        "SUCCESS": (Colors.BRIGHT_GREEN, "✓"),
        "WARNING": (Colors.BRIGHT_YELLOW, "⚠"),
        "ERROR": (Colors.BRIGHT_RED, "✗"),
        "DETECT": (Colors.BRIGHT_MAGENTA, "◎"),
        "APPLY": (Colors.BRIGHT_BLUE, "→"),
    }
    color, icon = icons.get(level, (Colors.DIM, "·"))
    print(f"  {Colors.DIM}{ts}{Colors.RESET} {color}{icon}{Colors.RESET} {text}")


def print_menu_item(number, label, description="", color=Colors.BRIGHT_CYAN):
    """Print a styled menu item."""
    desc_part = f" {Colors.DIM}({description}){Colors.RESET}" if description else ""
    print(f"  {color}{Colors.BOLD}[{number}]{Colors.RESET} {Colors.BRIGHT_WHITE}{label}{Colors.RESET}{desc_part}")


def print_flag(name, value, allowed=True):
    """Print a styled flag entry."""
    tag_color = Colors.BRIGHT_GREEN if allowed else Colors.BRIGHT_YELLOW
    tag_text = "OK" if allowed else "STUDIO"
    print(f"  {tag_color}[{tag_text:>6}]{Colors.RESET} {Colors.BRIGHT_WHITE}{name}{Colors.RESET}: {Colors.BRIGHT_CYAN}{value}{Colors.RESET}")


def print_preset_item(number, name, description, flag_count):
    """Print a styled preset menu item."""
    print(f"  {Colors.BRIGHT_CYAN}{Colors.BOLD}[{number}]{Colors.RESET} {Colors.BRIGHT_WHITE}{name}{Colors.RESET}")
    print(f"      {Colors.DIM}{description}{Colors.RESET}")
    print(f"      {Colors.BRIGHT_MAGENTA}{flag_count} flags{Colors.RESET}")


# ============================================================================
# PROGRESS BAR
# ============================================================================
class ProgressBar:
    """Animated progress bar with percentage and message."""

    def __init__(self, total_steps):
        self.total = total_steps
        self.current = 0

    def update(self, message):
        """Advance one step and display progress."""
        self.current += 1
        pct = int((self.current / self.total) * 100)
        bar_len = 35
        filled = int(bar_len * self.current / self.total)
        bar = f"{Colors.BRIGHT_GREEN}{'█' * filled}{Colors.DIM}{'░' * (bar_len - filled)}{Colors.RESET}"
        print(f"\r  {bar} {Colors.BRIGHT_CYAN}{pct:3d}%{Colors.RESET} {Colors.BRIGHT_WHITE}{message}{Colors.RESET}", end="", flush=True)
        if self.current == self.total:
            print()


# ============================================================================
# ANIMATED BACKGROUND EFFECTS
# ============================================================================
import random


def matrix_rain(duration=2.0, density=0.3, color=Colors.BRIGHT_GREEN):
    """Matrix-style falling characters effect."""
    chars = "01アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲン"
    width = 60
    height = 20
    end_time = time.time() + duration

    # Initialize drops
    drops = [random.randint(-height, 0) for _ in range(width)]

    while time.time() < end_time:
        line = ""
        for i in range(width):
            if drops[i] < 0:
                line += " "
                drops[i] += 1
            elif drops[i] < height:
                if random.random() < density:
                    line += f"{color}{random.choice(chars)}{Colors.RESET}"
                else:
                    line += " "
                drops[i] += 1
            else:
                if random.random() < 0.05:
                    drops[i] = random.randint(-5, 0)
                line += " "
        print(f"  {line}")
        time.sleep(0.05)

    # Clear the matrix effect
    for _ in range(height):
        print("\033[A\033[K", end="")
    print()


def gradient_text(text, start_color=(0, 255, 255), end_color=(255, 0, 255)):
    """Print text with a color gradient effect."""
    result = ""
    for i, char in enumerate(text):
        if char == " ":
            result += char
            continue
        ratio = i / max(len(text) - 1, 1)
        r = int(start_color[0] + (end_color[0] - start_color[0]) * ratio)
        g = int(start_color[1] + (end_color[1] - start_color[1]) * ratio)
        b = int(start_color[2] + (end_color[2] - start_color[2]) * ratio)
        result += f"\033[38;2;{r};{g};{b}m{char}\033[0m"
    return result


def animated_border(text, duration=2.0, style="pulse"):
    """Animated border around text."""
    frames = [
        "╔══════════════════════════════════════════════════════════════╗",
        "╠══════════════════════════════════════════════════════════════╣",
        "╚══════════════════════════════════════════════════════════════╝",
    ]

    colors = [Colors.BRIGHT_CYAN, Colors.BRIGHT_BLUE, Colors.BRIGHT_MAGENTA, Colors.BRIGHT_GREEN]
    end_time = time.time() + duration

    while time.time() < end_time:
        for color in colors:
            print(f"\r  {color}{frames[0]}{Colors.RESET}", end="", flush=True)
            time.sleep(0.2)
    print()


def pulse_color(text, duration=2.0, color1=Colors.BRIGHT_CYAN, color2=Colors.BRIGHT_WHITE):
    """Text that pulses between two colors."""
    end_time = time.time() + duration
    while time.time() < end_time:
        print(f"\r  {color1}{text}{Colors.RESET}", end="", flush=True)
        time.sleep(0.3)
        print(f"\r  {color2}{text}{Colors.RESET}", end="", flush=True)
        time.sleep(0.3)
    print()


def wave_text(text, color=Colors.BRIGHT_CYAN, waves=2):
    """Text that appears in a wave pattern."""
    for _ in range(waves):
        for i in range(len(text)):
            if i > 0:
                print("\033[A\033[K", end="")
            displayed = text[:i+1]
            print(f"  {color}{displayed}{Colors.RESET}", end="", flush=True)
            time.sleep(0.02)
        time.sleep(0.3)


def typing_animation(text, color=Colors.BRIGHT_CYAN, speed=0.03):
    """Fast typing animation with cursor."""
    cursor = "▌"
    for i in range(len(text)):
        displayed = text[:i+1]
        print(f"\r  {color}{displayed}{cursor}{Colors.RESET}", end="", flush=True)
        time.sleep(speed)
    print(f"\r  {color}{text}{Colors.RESET}")


def color_cycle_banner(title, subtitle=None, duration=3.0):
    """Banner with cycling colors."""
    colors = [
        Colors.BRIGHT_CYAN,
        Colors.BRIGHT_BLUE,
        Colors.BRIGHT_MAGENTA,
        Colors.BRIGHT_GREEN,
        Colors.BRIGHT_YELLOW,
    ]

    end_time = time.time() + duration
    color_idx = 0

    while time.time() < end_time:
        color = colors[color_idx % len(colors)]
        width = 60
        border = "═" * width
        title_pad = (width - len(title)) // 2
        title_r = width - len(title) - title_pad

        print(f"\033[5A", end="")  # Move up 5 lines
        print(f"  {color}╔{border}╗{Colors.RESET}")
        print(f"  {color}║{' ' * width}║{Colors.RESET}")
        print(f"  {color}║{' ' * title_pad}{Colors.BRIGHT_WHITE}{Colors.BOLD}{title}{Colors.RESET}{color}{' ' * title_r}║{Colors.RESET}")
        if subtitle:
            sub_pad = (width - len(subtitle)) // 2
            sub_r = width - len(subtitle) - sub_pad
            print(f"  {color}║{' ' * sub_pad}{Colors.DIM}{subtitle}{Colors.RESET}{color}{' ' * sub_r}║{Colors.RESET}")
        print(f"  {color}║{' ' * width}║{Colors.RESET}")
        print(f"  {color}╚{border}╝{Colors.RESET}")

        time.sleep(0.4)
        color_idx += 1


def fire_text(text, duration=2.0):
    """Fire/flame effect on text."""
    fire_chars = " .:-=+*#%@"
    colors = [
        Colors.BRIGHT_RED,
        Colors.BRIGHT_YELLOW,
        Colors.BRIGHT_WHITE,
        Colors.YELLOW,
        Colors.RED,
    ]

    end_time = time.time() + duration
    while time.time() < end_time:
        result = ""
        for char in text:
            if char == " ":
                result += " "
            else:
                fire_char = random.choice(fire_chars)
                fire_color = random.choice(colors)
                result += f"{fire_color}{fire_char}{Colors.RESET}"
        print(f"\r  {result}", end="", flush=True)
        time.sleep(0.1)
    print(f"\r  {Colors.BRIGHT_YELLOW}{text}{Colors.RESET}")


def glitch_text(text, duration=1.5):
    """Glitch effect on text."""
    glitch_chars = "!@#$%^&*()_+-=[]{}|;':\",./<>?"
    end_time = time.time() + duration

    while time.time() < end_time:
        result = ""
        for char in text:
            if random.random() < 0.1:
                result += f"{Colors.BRIGHT_RED}{random.choice(glitch_chars)}{Colors.RESET}"
            else:
                result += char
        print(f"\r  {result}", end="", flush=True)
        time.sleep(0.05)
    print(f"\r  {Colors.BRIGHT_WHITE}{text}{Colors.RESET}")


def startup_animation():
    """Play a startup animation sequence."""
    # Quick matrix effect
    matrix_rain(duration=0.8, density=0.2, color=Colors.BRIGHT_GREEN)

    # Glitch title
    glitch_text("IRIUN", duration=0.5)

    # Fade in
    pulse_color("Initializing...", duration=0.6, color1=Colors.DIM, color2=Colors.BRIGHT_CYAN)


# ============================================================================
# ENABLE ON IMPORT
# ============================================================================
enable_ansi()
