"""Local wake-word detection plus post-wake speech recognition.

For a custom 'Hey AVA' wake phrase, create a Porcupine .ppn model in Picovoice
Console and set AVA_WAKEWORD_PATH and PICOVOICE_ACCESS_KEY in .env.
Wake-word audio is processed locally. Command transcription currently uses
Google's Speech Recognition endpoint after AVA wakes.
"""
import os
import sounddevice as sd
import speech_recognition as sr

SAMPLE_RATE = 16000


def wait_for_wake_word():
    access_key = os.getenv("PICOVOICE_ACCESS_KEY")
    model_path = os.getenv("AVA_WAKEWORD_PATH")
    if not access_key or not model_path:
        raise RuntimeError(
            "Wake-word setup is incomplete. Add PICOVOICE_ACCESS_KEY and "
            "AVA_WAKEWORD_PATH (your custom Hey AVA .ppn model) to .env."
        )
    if not os.path.isfile(model_path):
        raise RuntimeError(f"Wake-word model not found: {model_path}")

    import pvporcupine
    from pvrecorder import PvRecorder

    porcupine = pvporcupine.create(access_key=access_key, keyword_paths=[model_path])
    recorder = PvRecorder(device_index=-1, frame_length=porcupine.frame_length)
    try:
        recorder.start()
        while True:
            if porcupine.process(recorder.read()) >= 0:
                return
    finally:
        recorder.stop()
        recorder.delete()
        porcupine.delete()


def listen_for_command(seconds=8):
    """Record one command after wake-up and transcribe it."""
    recording = sd.rec(int(seconds * SAMPLE_RATE), samplerate=SAMPLE_RATE,
                       channels=1, dtype="int16")
    sd.wait()
    recognizer = sr.Recognizer()
    audio = sr.AudioData(recording.tobytes(), SAMPLE_RATE, 2)
    try:
        return recognizer.recognize_google(audio)
    except sr.UnknownValueError:
        return ""
    except sr.RequestError as exc:
        raise RuntimeError(f"Speech recognition service error: {exc}") from exc
