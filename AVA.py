import os
import json
import time
import traceback
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

from tools import (\n    get_system_status, open_app, list_folder, read_text_file, look_at_screen,\n    get_disk_usage, find_large_files, preview_temp_cleanup, clean_temp_files,\n)

load_dotenv()

MODEL = "gemini-3.8-flash"
MEMORY_FILE = Path(__file__).with_name("chat_history.json")

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
    http_options=types.HttpOptions(timeout=30000),
)


def load_memory():
    """Load the saved Gemini conversation history."""
    if not MEMORY_FILE.exists():
        return []

    try:
        with MEMORY_FILE.open("r", encoding="utf-8") as file:
            history = json.load(file)
        return history if isinstance(history, list) else []
    except (OSError, json.JSONDecodeError):
        print("[Warning]: Could not read chat history. Starting a new conversation.")
        return []


def save_memory(history):
    """Save conversation history atomically so an interrupted write won't corrupt it."""
    temporary_file = MEMORY_FILE.with_suffix(MEMORY_FILE.suffix + ".tmp")
    try:
        with temporary_file.open("w", encoding="utf-8") as file:
            json.dump(history, file, indent=2, ensure_ascii=False)
        os.replace(temporary_file, MEMORY_FILE)
    finally:
        if temporary_file.exists():
            temporary_file.unlink()


def serialize_history(chat):
    """Convert every Gemini history message to JSON-compatible data.

    model_dump preserves text and structured parts such as function calls,
    rather than silently dropping everything except text.
    """
    serialized = []
    for message in chat.get_history():
        if hasattr(message, "model_dump"):
            serialized.append(message.model_dump(exclude_none=True))
        else:
            # Compatibility fallback for SDK message objects.
            serialized.append({
                "role": message.role,
                "parts": [
                    {"text": part.text}
                    for part in (message.parts or [])
                    if getattr(part, "text", None) is not None
                ],
            })
    return serialized


def send_with_retry(chat, text, attempts=3):
    for attempt in range(1, attempts + 1):
        try:
            return chat.send_message(text)
        except Exception as error:
            print(f"[Attempt {attempt}/{attempts} failed]: {error}")
            if attempt == attempts:
                raise
            time.sleep(3 * attempt)


def main():
    print("Initializing AVA with persistent memory...")

    if not os.getenv("GEMINI_API_KEY"):
        print("[Error]: GEMINI_API_KEY not found. Check your local .env file.")
        return

    history = load_memory()

    system_instruction = (
        "You are AVA, a sharp, loyal, senior software engineering teammate "
        "integrated into the user's Windows PC. "
        "Keep your answers clear, direct, and helpful. For computer maintenance, inspect first and explain what will change. Never claim a cleanup happened unless the tool confirms it. Only clean the user TEMP folder through clean_temp_files, which requires explicit user confirmation. Never suggest deleting Windows system files, browser profiles, or unknown files."
    )

    chat = client.chats.create(
        model=MODEL,
        history=history,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            tools=[\n                get_system_status, open_app, list_folder, read_text_file, look_at_screen,\n                get_disk_usage, find_large_files, preview_temp_cleanup, clean_temp_files,\n            ],
        ),
    )

    print("\nAVA is online and ready. Type 'exit' to end the session.\n")

    while True:
        try:
            user_input = input("You: ")
            if user_input.strip().lower() in ("exit", "quit"):
                print("AVA: Saving state. Goodbye!")
                save_memory(serialize_history(chat))
                break
            if not user_input.strip():
                continue

            print("AVA is thinking...")
            response = send_with_retry(chat, user_input)
            print(f"\nAVA: {response.text or '[empty reply]'}\n")

            save_memory(serialize_history(chat))

        except KeyboardInterrupt:
            print("\nAVA: Session interrupted. Saving state...")
            try:
                save_memory(serialize_history(chat))
            except Exception as error:
                print(f"[Warning]: Could not save conversation history: {error}")
            break
        except Exception as error:
            print(f"\n[Error]: {error}\n")


if __name__ == "__main__":
    main()
