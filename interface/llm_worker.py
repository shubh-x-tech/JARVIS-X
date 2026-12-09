import threading
from PySide6.QtCore import QThread, Signal


class LLMWorker(QThread):
    response_ready = Signal(str)

    def __init__(self, assistant, prompt):
        super().__init__()
        self.assistant = assistant
        self.prompt = prompt
        self._cancel_event = threading.Event()

    @property
    def is_cancelled(self):
        return self._cancel_event.is_set()

    def cancel(self):
        self._cancel_event.set()
        cancel_method = getattr(self.assistant, "cancel_current_request", None)
        if callable(cancel_method):
            cancel_method()

    def run(self):
        try:
            response = self.assistant.chat(
                self.prompt,
                cancel_event=self._cancel_event
            )
            if not self.is_cancelled and response:
                self.response_ready.emit(response)
        except Exception as error:
            if not self.is_cancelled:
                self.response_ready.emit(f"AI worker error: {error}")
