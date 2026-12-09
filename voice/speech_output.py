import re
import pyttsx3
from PySide6.QtCore import QThread, Signal


def clean_text_for_speech(text):
    text = str(text)

    # Remove code blocks
    text = re.sub(r"```[\s\S]*?```", " ", text)

    # Remove inline code markers
    text = re.sub(r"`([^`]*)`", r"\1", text)

    # Remove Markdown heading and quote markers
    text = re.sub(r"(?m)^\s{0,3}[#>]+\s*", "", text)

    # Remove Markdown emphasis markers
    text = re.sub(r"(\*\*|__|\*|_)", "", text)

    # Remove Markdown link URLs, retain link text
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)

    # Remove common special characters
    text = re.sub(r"[#@*_~|<>{}\[\]\\]", " ", text)

    # Normalize whitespace
    text = re.sub(r"\s+", " ", text).strip()

    return text


class SpeechOutputWorker(QThread):
    failed = Signal(str)

    def __init__(self, text):
        super().__init__()
        self.text = str(text)

    def run(self):
        try:
            speech_text = clean_text_for_speech(self.text)

            if not speech_text:
                return

            engine = pyttsx3.init()
            engine.setProperty("rate", 175)
            engine.setProperty("volume", 1.0)
            engine.say(speech_text)
            engine.runAndWait()
            engine.stop()

        except Exception as error:
            self.failed.emit(str(error))
