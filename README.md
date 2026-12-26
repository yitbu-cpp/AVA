# AVA

AVA is a Windows desktop AI assistant prototype.

## Current capabilities

- Gemini-powered text conversation
- Persistent conversation history
- Approved application launching
- System battery and RAM status
- Workspace file listing and reading
- User-approved screenshot inspection
- Standalone speech recognition prototype

Claude provider switching, integrated voice interaction, and text-to-speech are planned but are not implemented yet.

## Requirements

- Windows
- Python 3.10 or newer
- A Google Gemini API key for the current assistant implementation

Install dependencies:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Configuration

1. Copy `.env.example` to `.env`.
2. Add your Gemini API key to `GEMINI_API_KEY`.
3. Keep `.env` local. It is excluded by `.gitignore`.

The `DEFAULT_PROVIDER` setting is reserved for the planned Claude/Gemini provider selector. The current version still uses Gemini directly.

## Run

```powershell
python AVA.py
```

## Security notes

- AVA asks before opening applications, reading workspace files, or capturing the screen.
- File operations are restricted to the configured workspace in `tools.py`.
- Do not commit API keys, screenshots, private files, or local conversation history.
- Review each computer action before approving it.

## Development status

This is an actively developed prototype. Not every planned feature has been implemented or tested on every Windows configuration.
