import sounddevice as sd
import speech_recognition as sr

SAMPLE_RATE = 16000


def listen(seconds: int = 6) -> str:
    """Record from the microphone and return the words as text (empty if not understood)."""
    print(f"Listening for {seconds} seconds... speak now.")
    recording = sd.rec(int(seconds * SAMPLE_RATE), samplerate=SAMPLE_RATE, channels=1, dtype="int16")
    sd.wait()

    recognizer = sr.Recognizer()
    audio = sr.AudioData(recording.tobytes(), SAMPLE_RATE, 2)
    try:
        return recognizer.recognize_google(audio)
    except sr.UnknownValueError:
        return ""
    except sr.RequestError as e:
        print(f"[Speech service error]: {e}")
        return ""