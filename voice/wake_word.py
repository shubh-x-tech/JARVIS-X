import json
import queue
import re
import threading

import sounddevice as sd
from vosk import Model, KaldiRecognizer
from PySide6.QtCore import QThread, Signal


class WakeWordWorker(QThread):
    wake_detected = Signal()
    failed = Signal(str)

    def __init__(
        self,
        model_path="models/vosk-model-small-en-us-0.15",
        device_index=1
    ):
        super().__init__()
        self.model_path = model_path
        self.device_index = device_index
        self.audio_queue = queue.Queue()
        self.stop_event = threading.Event()

    def stop(self):
        self.stop_event.set()

    def audio_callback(self, indata, frames, time_info, status):
        if not self.stop_event.is_set():
            self.audio_queue.put(bytes(indata))

    def run(self):
        try:
            model = Model(self.model_path)
            recognizer = KaldiRecognizer(model, 16000)
            recognizer.SetWords(False)

            with sd.RawInputStream(
                device=self.device_index,
                samplerate=16000,
                blocksize=4000,
                dtype="int16",
                channels=1,
                callback=self.audio_callback
            ):
                while not self.stop_event.is_set():
                    try:
                        audio_data = self.audio_queue.get(timeout=0.2)
                    except queue.Empty:
                        continue

                    if recognizer.AcceptWaveform(audio_data):
                        result = json.loads(recognizer.Result())
                        text = result.get("text", "").lower()
                        text = re.sub(r"[^a-z\\s]", " ", text)
                        text = " ".join(text.split())

                        if "hey jarvis" in text:
                            self.wake_detected.emit()
                            return

        except Exception as error:
            if not self.stop_event.is_set():
                self.failed.emit(str(error))
