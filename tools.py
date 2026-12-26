import base64
import io
import os
import time
from pathlib import Path

from anthropic import Anthropic
from PIL import ImageGrab
import psutil

BUILTIN_APPS = {
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "paint": "mspaint.exe",
    "file explorer": "explorer.exe",
    "task manager": "taskmgr.exe",
    "figma": str(Path.home() / "AppData" / "Local" / "Figma" / "Figma.exe"),
}
START_MENU_APPS = {"google chrome", "visual studio code"}
WORKSPACE = (Path.home() / "Desktop" / "AVA" / "workspace").resolve()
WORKSPACE.mkdir(parents=True, exist_ok=True)
READABLE_TYPES = {".txt", ".md", ".py", ".json", ".csv", ".log"}
MAX_READ_CHARS = 20000
_confirmation_handler = None


def set_confirmation_handler(handler):
    global _confirmation_handler
    _confirmation_handler = handler


def confirm(action: str) -> bool:
    """Fail closed if the desktop confirmation UI is unavailable."""
    if _confirmation_handler is None:
        print(f"[AVA] Confirmation unavailable; denied: {action}")
        return False
    return bool(_confirmation_handler(action))


def find_start_menu_shortcut(name: str):
    folders = [
        os.path.join(os.environ.get("ProgramData", ""), r"Microsoft\Windows\Start Menu\Programs"),
        os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs"),
    ]
    name = name.lower()
    for folder in folders:
        for root, _, files in os.walk(folder):
            for filename in files:
                if filename.lower().endswith(".lnk") and name in filename.lower():
                    return os.path.join(root, filename)
    return None


def get_system_status() -> str:
    battery = psutil.sensors_battery()
    battery_text = "no battery detected" if battery is None else (
        f"{battery.percent:.0f}% ({'plugged in' if battery.power_plugged else 'on battery'})"
    )
    return f"Battery: {battery_text}. RAM used: {psutil.virtual_memory().percent:.0f}%."


def open_app(app_name: str) -> str:
    key = app_name.strip().lower()
    if key not in BUILTIN_APPS and key not in START_MENU_APPS:
        allowed = ", ".join(sorted(set(BUILTIN_APPS) | START_MENU_APPS))
        return f"I'm not allowed to open '{app_name}'. Allowed: {allowed}."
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
    except Exception as exc:
        return f"Could not open {key}: {exc}"


def _safe_path(relative_path: str):
    target = (WORKSPACE / relative_path).resolve()
    return target if target == WORKSPACE or target.is_relative_to(WORKSPACE) else None


def list_folder(folder: str = "") -> str:
    target = _safe_path(folder)
    if target is None:
        return "I'm only allowed to look inside the workspace folder."
    if not target.is_dir():
        return f"'{folder}' is not a folder in the workspace."
    items = sorted(target.iterdir())
    return "\n".join(f"{p.name}/" if p.is_dir() else p.name for p in items) or "The folder is empty."


def read_text_file(file_name: str) -> str:
    target = _safe_path(file_name)
    if target is None:
        return "I'm only allowed to read files inside the workspace folder."
    if not target.is_file():
        return f"I couldn't find '{file_name}' in the workspace."
    if target.suffix.lower() not in READABLE_TYPES:
        return f"I can only read: {', '.join(sorted(READABLE_TYPES))}."
    if not confirm(f"read {target.name} and send its contents to Claude"):
        return "The user denied this action."
    try:
        content = target.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return f"Could not read the file: {exc}"
    return content[:MAX_READ_CHARS] + ("\n[File truncated.]" if len(content) > MAX_READ_CHARS else "")


def look_at_screen(question: str = "Describe what is on the screen.") -> str:
    if not confirm("capture your screen and send the image to Claude"):
        return "The user denied this action."
    time.sleep(2)
    try:
        image = ImageGrab.grab()
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
        response = Anthropic().messages.create(
            model=os.getenv("CLAUDE_MODEL", "claude-opus-5-6"),
            max_tokens=700,
            messages=[{"role":"user","content":[
                {"type":"image","source":{"type":"base64","media_type":"image/png","data":encoded}},
                {"type":"text","text":question},
            ]}],
        )
        return " ".join(block.text for block in response.content if block.type == "text")
    except Exception as exc:
        return f"Could not inspect the screen: {exc}"


def get_disk_usage(drive: str = "") -> str:
    import shutil
    target = drive.strip() or os.environ.get("SystemDrive", "C:")
    try:
        usage = shutil.disk_usage(target)
        gb = 1024 ** 3
        return f"Drive {target}: total {usage.total / gb:.1f} GB, used {usage.used / gb:.1f} GB, free {usage.free / gb:.1f} GB."
    except OSError as exc:
        return f"Could not inspect drive {target}: {exc}"


def find_large_files(folder: str, min_size_mb: int = 500) -> str:
    root = Path(folder).expanduser()
    if not root.exists() or not root.is_dir():
        return "That folder does not exist or is not a directory."
    if min_size_mb < 1 or min_size_mb > 100000:
        return "Choose a minimum size between 1 and 100000 MB."
    threshold = min_size_mb * 1024 * 1024
    found = []
    for current, dirs, filenames in os.walk(root, followlinks=False):
        dirs[:] = [name for name in dirs if not (Path(current) / name).is_symlink()]
        for filename in filenames:
            path = Path(current) / filename
            try:
                if path.is_symlink():
                    continue
                size = path.stat().st_size
                if size >= threshold:
                    found.append((size, path))
            except OSError:
                continue
    found.sort(key=lambda item: item[0], reverse=True)
    if not found:
        return f"No files at least {min_size_mb} MB were found in {root}."
    lines = [f"Large files in {root} (no files changed):"]
    lines.extend(f"- {size / (1024 ** 2):.1f} MB — {path}" for size, path in found[:30])
    if len(found) > 30:
        lines.append(f"...and {len(found) - 30} more.")
    return "\n".join(lines)


def _temp_candidates(min_age_days: int):
    if os.name != "nt":
        raise RuntimeError("Temporary-file cleanup is supported on Windows only.")
    if min_age_days < 1 or min_age_days > 365:
        raise ValueError("Choose an age between 1 and 365 days.")
    temp_root = Path(os.environ.get("TEMP", "")).resolve()
    if not temp_root.is_dir() or temp_root == Path(temp_root.anchor):
        raise RuntimeError("The user TEMP folder could not be verified.")
    cutoff = time.time() - min_age_days * 86400
    candidates = []
    total_bytes = 0
    for current, dirs, filenames in os.walk(temp_root, followlinks=False):
        dirs[:] = [name for name in dirs if not (Path(current) / name).is_symlink()]
        for filename in filenames:
            path = Path(current) / filename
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
    return temp_root, cutoff, candidates, total_bytes


def preview_temp_cleanup(min_age_days: int = 7) -> str:
    try:
        root, _, candidates, total = _temp_candidates(min_age_days)
        return (f"Preview only — no files deleted. Found {len(candidates)} files older than "
                f"{min_age_days} days in {root}, totaling {total / (1024 ** 2):.1f} MB.")
    except (RuntimeError, ValueError) as exc:
        return str(exc)


def clean_temp_files(min_age_days: int = 7) -> str:
    try:
        root, cutoff, candidates, total = _temp_candidates(min_age_days)
    except (RuntimeError, ValueError) as exc:
        return str(exc)
    if not candidates:
        return f"No eligible temporary files older than {min_age_days} days were found."
    mb = total / (1024 ** 2)
    if not confirm(f"delete {len(candidates)} files older than {min_age_days} days from {root} (about {mb:.1f} MB)"):
        return "Cleanup cancelled. No files were deleted."
    deleted = failed = deleted_bytes = 0
    for path in candidates:
        try:
            resolved = path.resolve()
            if not resolved.is_relative_to(root) or resolved.is_symlink():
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
    return (f"Cleanup finished: deleted {deleted} files ({deleted_bytes / (1024 ** 2):.1f} MB). "
            f"{failed} files skipped. Folders, browser caches, and Windows system folders were not removed.")
