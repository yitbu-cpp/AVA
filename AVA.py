import os
import json
import time
import traceback
from dotenv import load_dotenv
from google import genai
from google.genai import types
from tools import get_system_status, open_app, list_folder, read_text_file, look_at_screen

load_dotenv()


MODEL = "gemini-3.8-flash"
MEMORY_FILE = "chat_history.json"

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY"),
    http_options=types.HttpOptions(timeout=30000),  
)


def load_memory():
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []


def save_memory(history):
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2, ensure_ascii=False)


def send_with_retry(chat, text, attempts=3):
    for attempt in range(1, attempts + 1):
        try:
            return chat.send_message(text)
        except Exception as e:
            print(f"[Attempt {attempt}/{attempts} failed]: {e}")
            if attempt == attempts:
                raise
            time.sleep(3 * attempt)


def main():
    print("Initializing AVA with persistent memory...")

    if not os.getenv("GEMINI_API_KEY"):
        print("[Error]: GEMINI_API_KEY not found. Check your .env file.")
        return

    history = load_memory()

    system_instruction = (
        "You are AVA, a sharp, loyal, senior software engineering teammate "
        "integrated into the user's Windows PC. "
        "Keep your answers clear, direct, and helpful."
    )

    chat = client.chats.create(
        model=MODEL,
        history=history,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            tools=[get_system_status, open_app, list_folder, read_text_file, look_at_screen]
        ),
    )

    print("\nAVA is online and ready. Type 'exit' to end the session.\n")

    while True:
        try:
            user_input = input("You: ")
            if user_input.strip().lower() in ["exit", "quit"]:
                print("AVA: Saving state. Goodbye!")
                break
            if not user_input.strip():
                continue

            print("AVA is thinking...")
            response = send_with_retry(chat, user_input)
            print(f"\nAVA: {response.text or '[empty reply]'}\n")

            updated_history = []
            for message in chat.get_history():
                parts_data = [
                    {"text": p.text}
                    for p in (message.parts or [])
                    if getattr(p, "text", None)
                ]
            if parts_data:
                updated_history.append({"role": message.role, "parts": parts_data})
            save_memory(updated_history)

        except KeyboardInterrupt:
            print("\nAVA: Session interrupted.")
            traceback.print_exc() 
            break
        except Exception as e:
            print(f"\n[Error]: {e}\n")


if __name__ == "__main__":
    main()
