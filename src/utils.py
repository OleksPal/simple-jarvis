import os
from pathlib import Path
import winshell
import sys
import gc
import torch

GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[33m"
RESET = "\033[0m"

def is_cuda_gpu_enable():
    return os.system("nvidia-smi >nul 2>&1") == 0

def create_shortcut(shortcut_path, script_path, working_directory):
    pythonw_path = Path(sys.executable).with_name("pythonw.exe")

    with winshell.shortcut(str(shortcut_path)) as shortcut:
        shortcut.path = str(pythonw_path)
        shortcut.arguments = f'"{script_path}"'
        shortcut.working_directory = str(working_directory)
        shortcut.description = "Jarvis Autostart"

def delete_shortcut(shortcut_path: Path):
    shortcut_path.unlink(missing_ok=True)

def cleanup_memory():
    """Release unused Python and CUDA memory."""
    gc.collect()

    if torch.cuda.is_available():
        torch.cuda.empty_cache()