import speech_recognition as sr
from PySide6.QtCore import QThread, Signal


class SpeechInputWorker(QThread):
    recognized = Signal(str)
    failed = Signal(str)

    def __init__(self, language="hi-IN", device_index=1):
        super().__init__()
        self.language = language
        self.device_index = device_index

    def run(self):
        recognizer = sr.Recognizer()
        recognizer.dynamic_energy_threshold = True
        recognizer.pause_threshold = 0.7

        try:
            with sr.Microphone(device_index=self.device_index) as source:
                recognizer.adjust_for_ambient_noise(source, duration=0.6)
                audio = recognizer.listen(
                    source,
                    timeout=8,
                    phrase_time_limit=10
                )

            text = recognizer.recognize_google(
                audio,
                language=self.language
            )
            self.recognized.emit(text)

        except sr.WaitTimeoutError:
            self.failed.emit("No speech detected. Please try again.")
        except sr.UnknownValueError:
            self.failed.emit("Speech was unclear. Please speak again.")
        except sr.RequestError as error:
            self.failed.emit(f"Speech service/network error: {error}")
        except OSError as error:
            self.failed.emit(f"Microphone unavailable: {error}")
        except Exception as error:
            self.failed.emit(f"Voice input error: {error}")
