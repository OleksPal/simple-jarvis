import ctypes
from ctypes import wintypes

EVENT_NAME = "Local\\SimpleJarvis.ShowWindow"

ERROR_ALREADY_EXISTS = 183
WAIT_OBJECT_0 = 0
ASFW_ANY = -1

_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

_kernel32.CreateEventW.argtypes = [
    wintypes.LPVOID,
    wintypes.BOOL,
    wintypes.BOOL,
    wintypes.LPCWSTR,
]
_kernel32.CreateEventW.restype = wintypes.HANDLE
_kernel32.SetEvent.argtypes = [wintypes.HANDLE]
_kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
_kernel32.WaitForSingleObject.restype = wintypes.DWORD

# Kept open while the app is running. Windows closes it when the app exits,
# even after a crash, so the next launch is never blocked by mistake.
_event = None


def acquire_single_instance():
    """
    Return True if this is the only running instance.
    Otherwise ask the running one to show its window and return False.
    """
    global _event

    _event = _kernel32.CreateEventW(None, False, False, EVENT_NAME)

    if ctypes.get_last_error() != ERROR_ALREADY_EXISTS:
        return True

    # Let the running instance bring its window to the front
    ctypes.windll.user32.AllowSetForegroundWindow(ASFW_ANY)
    _kernel32.SetEvent(_event)

    return False


def is_show_requested():
    """Check whether another launch asked to show the window. Never waits."""
    return (
        bool(_event)
        and _kernel32.WaitForSingleObject(_event, 0) == WAIT_OBJECT_0
    )
