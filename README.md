# AVA

AVA is a Windows desktop voice assistant designed to stay hidden until called.

## Implemented in this branch

- Claude Messages API as the sole AI provider, with local conversation history.
- Existing desktop tools retained: app launching, system status, workspace files,
  screenshot inspection, disk usage, large-file discovery, and safe TEMP cleanup.
- Local Porcupine wake-word detection (requires a custom "Hey AVA" .ppn model).
- Speech recognition after wake-up and offline Windows text-to-speech.
- Tiny Tkinter companion appears while AVA is active and hides when idle.
- Optional Windows sign-in startup registration.

## Requirements

- Windows 10/11
- Python 3.10+
- Claude API key from the Claude Console
- Picovoice AccessKey and a custom "Hey AVA" Porcupine model

Install:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Configure:

1. Copy `.env.example` to `.env`.
2. Set `ANTHROPIC_API_KEY`.
3. Create a custom wake-word model for **Hey AVA** in Picovoice Console.
4. Set `PICOVOICE_ACCESS_KEY` and the full path to your `.ppn` file in `.env`.

Run:

```powershell
python AVA.py
```

Optional automatic startup:

```powershell
python startup.py enable
python startup.py disable
```

## Privacy and limitations

- Wake-word detection runs locally; wake-word audio is not sent to Claude.
- After activation, the command is transcribed using Google's Speech Recognition service.
  The recorded command audio is sent to Google for transcription.
- Claude API requests require internet and are billed/credited through the Claude Console.
- The custom wake phrase model and Picovoice access key are not included in this repository.
- The tiny companion is a functional placeholder, not the final custom spider animation.
- Keep `.env`, API keys, wake-word model files, and local conversation history private.
- Destructive or sensitive actions require an on-screen Allow/Deny confirmation.
