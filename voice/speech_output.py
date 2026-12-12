import os
import re
import threading
import urllib.request
from pathlib import Path

import pyttsx3
from PySide6.QtCore import QThread, Signal


MODEL_URL = (
    "https://github.com/thewh1teagle/kokoro-onnx/releases/"
    "download/model-files-v1.1/kokoro-v1.0.onnx"
)
VOICES_URL = (
    "https://github.com/thewh1teagle/kokoro-onnx/releases/"
    "download/model-files-v1.1/voices-v1.0.bin"
)

_ENGINE = None
_ENGINE_LOCK = threading.Lock()
_PLAYBACK_LOCK = threading.Lock()

# Common Roman-script Hindi words help route everyday Hinglish to the Hindi voice.
# Devanagari text is detected directly and does not depend on this list.
_HINGLISH_HINTS = {
    "aap", "apka", "apki", "acha", "achha", "abhi", "agar", "aur",
    "batao", "bataiye", "bhai", "bro", "hai", "hain", "haan", "ho",
    "hona", "hoga", "ka", "kaise", "kar", "karo", "karta", "karte",
    "karna", "ky", "kya", "kyu", "kyun", "lekin", "main", "mai",
    "mera", "meri", "mere", "mujhe", "nahi", "nahin", "raha",
    "rahi", "rahe", "sakta", "sakti", "sir", "theek", "thik",
    "tum", "tumhe", "tumhara", "yaar", "ye", "yeh"
}


def clean_text_for_speech(text):
    """Remove Markdown and code that should not be read aloud."""
    text = str(text)
    text = re.sub(r"```[\s\S]*?```", " ", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = re.sub(r"(?m)^\s{0,3}[#>]+\s*", "", text)
    text = re.sub(r"(\*\*|__|\*|_)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"(?m)^\s*[-*+]\s+", "", text)
    text = re.sub(r"[#@*_~|<>\[\]\\]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _voice_assets_dir():
    """Use a writable per-user directory rather than the install directory."""
    override = os.environ.get("JARVISX_VOICE_DIR")
    if override:
        directory = Path(override).expanduser()
    elif os.environ.get("LOCALAPPDATA"):
        directory = Path(os.environ["LOCALAPPDATA"]) / "JARVIS X" / "models" / "voice"
    else:
        directory = Path.home() / ".jarvis-x" / "models" / "voice"

    directory.mkdir(parents=True, exist_ok=True)
    return directory


def _download_asset(url, destination, status_callback):
    if destination.is_file() and destination.stat().st_size > 1_000_000:
        return

    status_callback(f"Downloading offline voice asset: {destination.name}")
    temporary = destination.with_suffix(destination.suffix + ".part")
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "JARVIS-X-Offline-Voice/1.0"}
    )

    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            expected_size = int(response.headers.get("Content-Length", "0"))
            downloaded = 0

            with open(temporary, "wb") as output:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    output.write(chunk)
                    downloaded += len(chunk)

        if downloaded <= 1_000_000:
            raise RuntimeError(f"Downloaded voice asset is incomplete: {destination.name}")
        if expected_size and downloaded != expected_size:
            raise RuntimeError(f"Voice asset size check failed: {destination.name}")

        os.replace(temporary, destination)
    finally:
        if temporary.exists():
            temporary.unlink(missing_ok=True)


def _detect_voice(text):
    """Return the best matching built-in Kokoro voice and phonemizer language."""
    if re.search(r"[\u0900-\u097F]", text):
        return "hm_omega", "hi"

    words = set(re.findall(r"[a-zA-Z]+", text.lower()))
    if words.intersection(_HINGLISH_HINTS):
        return "hm_omega", "hi"

    return "bm_george", "en-gb"


def _get_neural_engine(status_callback):
    global _ENGINE

    with _ENGINE_LOCK:
        if _ENGINE is not None:
            return _ENGINE

        asset_dir = _voice_assets_dir()
        model_path = asset_dir / "kokoro-v1.0.onnx"
        voices_path = asset_dir / "voices-v1.0.bin"

        _download_asset(MODEL_URL, model_path, status_callback)
        _download_asset(VOICES_URL, voices_path, status_callback)

        status_callback("Loading Kokoro neural voice engine...")
        from kokoro_onnx import Kokoro

        _ENGINE = Kokoro(str(model_path), str(voices_path))
        status_callback("Kokoro offline voice engine ready.")
        return _ENGINE


class SpeechOutputWorker(QThread):
    failed = Signal(str)
    status = Signal(str)

    def __init__(self, text):
        super().__init__()
        self.text = str(text)
        self._stop_event = threading.Event()

    def stop(self):
        self._stop_event.set()
        try:
            import sounddevice as sd
            sd.stop()
        except Exception:
            pass

    def _speak_neural(self, speech_text):
        engine = _get_neural_engine(self.status.emit)
        voice, language = _detect_voice(speech_text)

        if self._stop_event.is_set():
            return

        audio, sample_rate = engine.create(
            speech_text,
            voice=voice,
            speed=0.96,
            lang=language
        )

        if self._stop_event.is_set():
            return

        import sounddevice as sd
        with _PLAYBACK_LOCK:
            if not self._stop_event.is_set():
                sd.play(audio, sample_rate, blocking=True)

    def _speak_fallback(self, speech_text):
        if self._stop_event.is_set():
            return

        self.status.emit("Neural voice unavailable; using Windows speech fallback.")
        engine = pyttsx3.init()
        engine.setProperty("rate", 165)
        engine.setProperty("volume", 1.0)

        # Prefer an installed English male voice when available.
        for voice in engine.getProperty("voices"):
            description = f"{voice.name} {voice.id}".lower()
            if any(name in description for name in ("david", "george", "mark")):
                engine.setProperty("voice", voice.id)
                break

        engine.say(speech_text)
        engine.runAndWait()
        engine.stop()

    def run(self):
        speech_text = clean_text_for_speech(self.text)
        if not speech_text or self._stop_event.is_set():
            return

        try:
            self._speak_neural(speech_text)
        except Exception as neural_error:
            if self._stop_event.is_set():
                return
            try:
                self.status.emit(f"Neural voice setup issue: {neural_error}")
                self._speak_fallback(speech_text)
            except Exception as fallback_error:
                self.failed.emit(
                    "Neural voice failed: "
                    f"{neural_error}. Windows fallback failed: {fallback_error}"
                )
