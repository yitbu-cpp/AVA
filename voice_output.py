"""Offline Windows speech output using pyttsx3."""
import pyttsx3

_engine = None


def speak(text: str):
    global _engine
    if not text:
        return
    if _engine is None:
        _engine = pyttsx3.init()
        _engine.setProperty("rate", 180)
        _engine.setProperty("volume", 0.9)
    _engine.say(text)
    _engine.runAndWait()
