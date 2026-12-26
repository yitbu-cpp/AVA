"""Windows startup registration helpers."""
import os
import sys
from pathlib import Path


def enable_startup():
    if os.name != "nt":
        raise RuntimeError("Automatic startup is supported on Windows only.")
    import winreg
    executable = Path(sys.executable)
    script = Path(__file__).with_name("AVA.py")
    command = f'"{executable}" "{script}"'
    key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                         r"Software\Microsoft\Windows\CurrentVersion\Run",
                         0, winreg.KEY_SET_VALUE)
    try:
        winreg.SetValueEx(key, "AVA", 0, winreg.REG_SZ, command)
    finally:
        winreg.CloseKey(key)


def disable_startup():
    if os.name != "nt":
        return
    import winreg
    key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                         r"Software\Microsoft\Windows\CurrentVersion\Run",
                         0, winreg.KEY_SET_VALUE)
    try:
        try:
            winreg.DeleteValue(key, "AVA")
        except FileNotFoundError:
            pass
    finally:
        winreg.CloseKey(key)
