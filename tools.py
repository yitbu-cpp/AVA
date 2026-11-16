import io
import time
from PIL import ImageGrab
from dotenv import load_dotenv
from google import genai
from google.genai import types
import os
from pathlib import Path
import psutil

# Windows apps and programs launched by name or full path.
BUILTIN_APPS = {
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "paint": "mspaint.exe",
    "file explorer": "explorer.exe",
    "task manager": "taskmgr.exe",
    "figma": r"C:\Users\User\AppData\Local\Figma\Figma.exe",
}

# Apps found by searching the Start menu: write the name as shown there.
START_MENU_APPS = {
    "google chrome",
    "visual studio code",
}

WORKSPACE = Path(r"C:\Users\User\Desktop\AVA\workspace").resolve()
WORKSPACE.mkdir(exist_ok=True)
READABLE_TYPES = {".txt", ".md", ".py", ".json", ".csv", ".log"}
MAX_READ_CHARS = 20000


def confirm(action: str) -> bool:
    """Ask the user for permission before doing anything that changes the PC."""
    answer = input(f"\n[AVA wants to: {action}]\nAllow this action? (y/n): ")
    return answer.strip().lower() in ("y", "yes")



def find_start_menu_shortcut(name: str):
    """Search the Start menu folders for a shortcut whose name contains `name`."""
    folders = [
        os.path.join(os.environ.get("ProgramData", ""), r"Microsoft\Windows\Start Menu\Programs"),
        os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs"),
    ]
    name = name.lower()
    for folder in folders:
        for root, _, files in os.walk(folder):
            for f in files:
                if f.lower().endswith(".lnk") and name in f.lower():
                    return os.path.join(root, f)
    return None


def get_system_status() -> str:
    """Return the laptop's battery level and RAM usage."""
    battery = psutil.sensors_battery()
    if battery is None:
        battery_text = "no battery detected"
    else:
        plugged = "plugged in" if battery.power_plugged else "on battery"
        battery_text = f"{battery.percent:.0f}% ({plugged})"

    ram = psutil.virtual_memory()
    return f"Battery: {battery_text}. RAM used: {ram.percent:.0f}%."


def open_app(app_name: str) -> str:
    """Open an allowed Windows app."""
    key = app_name.strip().lower()


    if key not in BUILTIN_APPS and key not in START_MENU_APPS:
        allowed = sorted(set(BUILTIN_APPS) | START_MENU_APPS)
        return f"I'm not allowed to open '{app_name}'. Allowed: {', '.join(allowed)}."

    if not confirm(f"open {key}"):
        return "The user denied this action."

    try:
        if key in BUILTIN_APPS:
            os.startfile(BUILTIN_APPS[key])
        else:
            shortcut = find_start_menu_shortcut(key)
            if shortcut is None:
                return f"I couldn't find '{key}' in the Start menu. Is it installed?"
            os.startfile(shortcut)
        return f"Opened {key}."
    except Exception as e:
        return f"Could not open {key}: {e}"


# Keep the tool description in sync with the lists automatically.
open_app.__doc__ = (
    "Open an allowed Windows app. Allowed apps: "
    + ", ".join(sorted(set(BUILTIN_APPS) | START_MENU_APPS))
    + "."
)


def _safe_path(relative_path: str):
    """Turn a name into a full path, but only if it stays inside WORKSPACE."""
    target = (WORKSPACE / relative_path).resolve()
    if target == WORKSPACE or target.is_relative_to(WORKSPACE):
        return target
    return None


def list_folder(folder: str = "") -> str:
    """List the files and folders inside the workspace folder (or a subfolder of it)."""
    target = _safe_path(folder)
    if target is None:
        return "I'm only allowed to look inside the workspace folder."
    if not target.is_dir():
        return f"'{folder}' is not a folder in the workspace."

    items = sorted(target.iterdir())
    if not items:
        return "The folder is empty."
    return "\n".join(f"{p.name}/" if p.is_dir() else p.name for p in items)


def read_text_file(file_name: str) -> str:
    """Read a text file from the workspace folder. Allowed types: txt, md, py, json, csv, log."""
    target = _safe_path(file_name)
    if target is None:
        return "I'm only allowed to read files inside the workspace folder."
    if not target.is_file():
        return f"I couldn't find '{file_name}' in the workspace."
    if target.suffix.lower() not in READABLE_TYPES:
        return f"I can only read these file types: {', '.join(sorted(READABLE_TYPES))}."

    if not confirm(f"read the file {target.name} (its contents will be sent to the AI)"):
        return "The user denied this action."

    try:
        text = target.read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        return f"Could not read the file: {e}"

    if len(text) > MAX_READ_CHARS:
        return text[:MAX_READ_CHARS] + "\n[...file was cut off because it is long...]"
    return text
load_dotenv()
_vision_client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
    http_options=types.HttpOptions(timeout=60000),
)
VISION_MODEL = "gemini-3.8-flash"


def look_at_screen(question: str = "Describe what is on the screen.") -> str:
    """Take a screenshot of the user's screen and answer a question about it, for example to explain an error message or summarize a document that is open."""
    if not confirm("take a screenshot of your screen and send it to the AI"):
        return "The user denied this action."

    print("Taking the screenshot in 5 seconds. Switch to the window you want me to see...")
    time.sleep(5)

    try:
        image = ImageGrab.grab()
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        response = _vision_client.models.generate_content(
            model=VISION_MODEL,
            contents=[
                types.Part.from_bytes(data=buffer.getvalue(), mime_type="image/png"),
                question,
            ],
        )
        return response.text or "I couldn't make out anything on the screen."
    except Exception as e:
        return f"Could not look at the screen: {e}"