"""Singleton enforcement — prevents multiple instances of IRIUN from running."""

import os
import sys
import ctypes
import ctypes.wintypes

# Windows mutex API
_kernel32 = ctypes.windll.kernel32
_create_mutex = _kernel32.CreateMutexW
_create_mutex.argtypes = [ctypes.c_void_p, ctypes.c_bool, ctypes.c_wchar_p]
_create_mutex.restype = ctypes.c_void_p

_get_last_error = _kernel32.GetLastError
_close_handle = _kernel32.CloseHandle

ERROR_ALREADY_EXISTS = 183

# Unique mutex names for each IRIUN component
MUTEX_INJECTOR = "IRIUN_Roblox_Injector_Singleton"
MUTEX_OPTIMIZER = "IRIUN_PC_Optimizer_Singleton"


class SingletonMutex:
    """Windows named mutex that enforces single-instance."""

    def __init__(self, name):
        self.name = name
        self.handle = None

    def acquire(self):
        """Try to acquire the mutex. Returns True if this is the only instance."""
        self.handle = _create_mutex(None, False, self.name)
        if _get_last_error() == ERROR_ALREADY_EXISTS:
            return False
        return True

    def release(self):
        if self.handle:
            _close_handle(self.handle)
            self.handle = None

    def __enter__(self):
        if not self.acquire():
            raise RuntimeError(f"Another instance of '{self.name}' is already running")
        return self

    def __exit__(self, *args):
        self.release()


def check_injector_singleton():
    """Check if the injector is already running. Returns (ok, mutex).

    If ok=False, another injector is already running — exit gracefully.
    If ok=True, this is the only instance — keep the mutex alive for the process lifetime.
    """
    mutex = SingletonMutex(MUTEX_INJECTOR)
    if not mutex.acquire():
        return False, None
    return True, mutex


def check_optimizer_singleton():
    """Check if the optimizer is already running. Returns (ok, mutex).

    If ok=False, another optimizer is already running — show message and exit.
    If ok=True, this is the only instance.
    """
    mutex = SingletonMutex(MUTEX_OPTIMIZER)
    if not mutex.acquire():
        return False, None
    return True, mutex
