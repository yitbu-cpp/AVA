import base64
import io
import os
import time
from pathlib import Path

from anthropic import Anthropic
from dotenv import load_dotenv
from PIL import ImageGrab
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
    if _confirmation_handler is None:
        print(f"[AVA] Confirmation required but no UI is available: {action}")
        return False
    return bool(_confirmation_handler(action))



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
def look_at_screen(question: str = "Describe what is on the screen.") -> str:
    """Capture the screen and ask Claude to inspect it. Requires user confirmation."""
    if not confirm("capture your screen and send the image to Claude"):
        return "The user denied this action."

    time.sleep(2)
    try:
        image = ImageGrab.grab()
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        image_data = base64.b64encode(buffer.getvalue()).decode("ascii")
        client = Anthropic()
        response = client.messages.create(
            model=os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6"),
            max_tokens=700,
            messages=[{
                "role": "user",
                "content": [
                    {"type": "image", "source": {
                        "type": "base64", "media_type": "image/png", "data": image_data
                    }},
                    {"type": "text", "text": question},
                ],
            }],
        )
        return " ".join(block.text for block in response.content if block.type == "text")
    except Exception as exc:
        return f"Could not inspect the screen: {exc}"


def get_disk_usage(drive: str = "") -> str:
    """Report total, used, and free space for a drive. Use an empty drive value for the system drive."""
    import shutil

    target = drive.strip() or os.environ.get("SystemDrive", "C:")
    try:
        usage = shutil.disk_usage(target)
        gb = 1024 ** 3
        return (
            f"Drive {target}: total {usage.total / gb:.1f} GB, "
            f"used {usage.used / gb:.1f} GB, free {usage.free / gb:.1f} GB."
        )
    except (OSError, FileNotFoundError) as error:
        return f"Could not inspect drive {target}: {error}"


def find_large_files(folder: str, min_size_mb: int = 500) -> str:
    """Find large files in a user-selected folder. This only reports file names and sizes; it never deletes anything."""
    root = Path(folder).expanduser()
    if not root.exists() or not root.is_dir():
        return "That folder does not exist or is not a directory."
    if min_size_mb < 1 or min_size_mb > 100000:
        return "Choose a minimum size between 1 and 100000 MB."

    threshold = min_size_mb * 1024 * 1024
    found = []
    try:
        for current, dirs, files in os.walk(root, followlinks=False):
            dirs[:] = [name for name in dirs if not (Path(current) / name).is_symlink()]
            for name in files:
                path = Path(current) / name
                try:
                    if path.is_symlink():
                        continue
                    size = path.stat().st_size
                    if size >= threshold:
                        found.append((size, path))
                except OSError:
                    continue
    except OSError as error:
        return f"Could not scan that folder: {error}"

    found.sort(key=lambda item: item[0], reverse=True)
    if not found:
        return f"No files at least {min_size_mb} MB were found in {root}."
    lines = [f"Large files in {root} (no files were changed):"]
    for size, path in found[:30]:
        lines.append(f"- {size / (1024 ** 2):.1f} MB — {path}")
    if len(found) > 30:
        lines.append(f"...and {len(found) - 30} more.")
    return "\\n".join(lines)


def preview_temp_cleanup(min_age_days: int = 7) -> str:
    """Preview files in the current user's Windows TEMP folder older than the chosen number of days. Does not delete anything."""
    if os.name != "nt":
        return "Temporary-file cleanup is currently supported on Windows only."
    if min_age_days < 1 or min_age_days > 365:
        return "Choose an age between 1 and 365 days."
    temp_root = Path(os.environ.get("TEMP", "")).resolve()
    if not temp_root.is_dir() or temp_root == Path(temp_root.anchor):
        return "The user TEMP folder could not be verified; nothing was changed."

    cutoff = time.time() - min_age_days * 86400
    candidates = []
    total_bytes = 0
    for current, dirs, files in os.walk(temp_root, followlinks=False):
        dirs[:] = [name for name in dirs if not (Path(current) / name).is_symlink()]
        for name in files:
            path = Path(current) / name
            try:
                if path.is_symlink():
                    continue
                resolved = path.resolve()
                if not resolved.is_relative_to(temp_root):
                    continue
                stat = resolved.stat()
                if stat.st_mtime < cutoff:
                    candidates.append(resolved)
                    total_bytes += stat.st_size
            except OSError:
                continue

    return (
        f"Preview only — no files deleted. Found {len(candidates)} files older than "
        f"{min_age_days} days in {temp_root}, totaling {total_bytes / (1024 ** 2):.1f} MB. "
        "Run clean_temp_files to request deletion after reviewing this preview."
    )


def clean_temp_files(min_age_days: int = 7) -> str:
    """Delete only files older than the chosen age from the current user's Windows TEMP folder. Always previews and asks for explicit confirmation first. Never cleans browser caches or system folders."""
    if os.name != "nt":
        return "Temporary-file cleanup is currently supported on Windows only."
    if min_age_days < 1 or min_age_days > 365:
        return "Choose an age between 1 and 365 days."
    temp_root = Path(os.environ.get("TEMP", "")).resolve()
    if not temp_root.is_dir() or temp_root == Path(temp_root.anchor):
        return "The user TEMP folder could not be verified; nothing was changed."

    cutoff = time.time() - min_age_days * 86400
    candidates = []
    total_bytes = 0
    for current, dirs, files in os.walk(temp_root, followlinks=False):
        dirs[:] = [name for name in dirs if not (Path(current) / name).is_symlink()]
        for name in files:
            path = Path(current) / name
            try:
                if path.is_symlink():
                    continue
                resolved = path.resolve()
                if not resolved.is_relative_to(temp_root):
                    continue
                stat = resolved.stat()
                if stat.st_mtime < cutoff:
                    candidates.append(resolved)
                    total_bytes += stat.st_size
            except OSError:
                continue

    if not candidates:
        return f"No eligible temporary files older than {min_age_days} days were found."

    size_mb = total_bytes / (1024 ** 2)
    if not confirm(
        f"delete {len(candidates)} files older than {min_age_days} days "
        f"from your user TEMP folder (approximately {size_mb:.1f} MB)"
    ):
        return "Cleanup cancelled. No files were deleted."

    deleted = 0
    failed = 0
    deleted_bytes = 0
    for path in candidates:
        try:
            # Re-check containment and age immediately before deleting.
            resolved = path.resolve()
            if not resolved.is_relative_to(temp_root) or resolved.is_symlink():
                failed += 1
                continue
            stat = resolved.stat()
            if stat.st_mtime >= cutoff or not resolved.is_file():
                failed += 1
                continue
            resolved.unlink()
            deleted += 1
            deleted_bytes += stat.st_size
        except OSError:
            failed += 1

    return (
        f"Cleanup finished: deleted {deleted} files "
        f"({deleted_bytes / (1024 ** 2):.1f} MB). "
        f"{failed} files were skipped because they were in use or inaccessible. "
        "Folders, browser caches, and Windows system folders were not removed."
    )
