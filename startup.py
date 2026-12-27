"""Run with: python startup.py enable  OR  python startup.py disable"""
import sys
from background import enable_startup, disable_startup

if __name__ == "__main__":
    action = sys.argv[1].lower() if len(sys.argv) > 1 else ""
    if action == "enable":
        enable_startup()
        print("AVA will start when you sign in to Windows.")
    elif action == "disable":
        disable_startup()
        print("AVA has been removed from Windows startup.")
    else:
        raise SystemExit("Usage: python startup.py enable|disable")
