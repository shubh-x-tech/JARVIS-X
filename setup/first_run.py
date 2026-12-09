import json
import os
import shutil
import subprocess
import tempfile
import time
import urllib.request

from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QPushButton,
    QProgressBar, QMessageBox
)

OLLAMA_URL = "http://localhost:11434"
MODEL = "qwen3:1.7b"
INSTALLER_URL = "https://ollama.com/download/OllamaSetup.exe"

OLLAMA_PATHS = [
    os.path.expandvars(r"%LOCALAPPDATA%\Programs\Ollama\ollama.exe"),
    r"C:\Program Files\Ollama\ollama.exe",
]


def find_ollama():
    found = shutil.which("ollama")
    if found:
        return found

    for path in OLLAMA_PATHS:
        if os.path.isfile(path):
            return path

    return None


def get_models():
    try:
        request = urllib.request.Request(OLLAMA_URL + "/api/tags")
        with urllib.request.urlopen(request, timeout=5) as response:
            return json.loads(response.read().decode("utf-8")).get("models", [])
    except Exception:
        return []


def ollama_ready():
    try:
        request = urllib.request.Request(OLLAMA_URL + "/api/tags")
        with urllib.request.urlopen(request, timeout=3) as response:
            return response.status == 200
    except Exception:
        return False


def model_installed():
    return any(item.get("name") == MODEL for item in get_models())


def requirements_ready():
    return ollama_ready() and model_installed()


class SetupWorker(QThread):
    status = Signal(str)
    progress = Signal(int)
    completed = Signal()
    failed = Signal(str)

    def wait_for_api(self, seconds=120):
        for _ in range(seconds):
            if ollama_ready():
                return True
            time.sleep(1)
        return False

    def download_installer(self):
        self.status.emit("Downloading official Ollama installer...")

        installer_path = os.path.join(
            tempfile.gettempdir(), "OllamaSetup.exe"
        )

        request = urllib.request.Request(
            INSTALLER_URL,
            headers={"User-Agent": "JARVIS-X-Setup"}
        )

        with urllib.request.urlopen(request, timeout=60) as response:
            total = int(response.headers.get("Content-Length", 0))
            downloaded = 0

            with open(installer_path, "wb") as output:
                while True:
                    chunk = response.read(256 * 1024)
                    if not chunk:
                        break

                    output.write(chunk)
                    downloaded += len(chunk)

                    if total:
                        self.progress.emit(
                            min(100, int(downloaded * 100 / total))
                        )

        self.status.emit(
            "Ollama installer opening. Please complete its installation."
        )

        result = subprocess.run([installer_path], check=False)

        if result.returncode != 0:
            raise RuntimeError("Ollama installer did not complete successfully.")

    def start_existing_ollama(self, executable):
        self.status.emit("Starting your existing Ollama installation...")

        try:
            subprocess.Popen(
                [executable, "serve"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
            )
        except Exception as error:
            raise RuntimeError(
                "Could not start Ollama: " + str(error)
            )

        if not self.wait_for_api(60):
            raise RuntimeError(
                "Ollama is installed, but its API did not start. "
                "Please open Ollama manually and try again."
            )

    def pull_model(self):
        self.status.emit("Downloading Qwen3 AI model...")

        payload = json.dumps({
            "name": MODEL,
            "stream": True
        }).encode("utf-8")

        request = urllib.request.Request(
            OLLAMA_URL + "/api/pull",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        with urllib.request.urlopen(request, timeout=3600) as response:
            for raw_line in response:
                if not raw_line.strip():
                    continue

                item = json.loads(raw_line.decode("utf-8"))

                if item.get("error"):
                    raise RuntimeError(item["error"])

                total = item.get("total", 0)
                completed = item.get("completed", 0)

                if total:
                    self.progress.emit(
                        min(100, int(completed * 100 / total))
                    )

                if item.get("status"):
                    self.status.emit(item["status"])

        if not model_installed():
            raise RuntimeError("Model download could not be verified.")

    def run(self):
        try:
            executable = find_ollama()

            if not executable:
                self.download_installer()
                executable = find_ollama()

                if not executable:
                    raise RuntimeError(
                        "Ollama installation was not detected. "
                        "Please complete installation and retry."
                    )

            if not ollama_ready():
                self.start_existing_ollama(executable)

            if not model_installed():
                self.pull_model()

            if not requirements_ready():
                raise RuntimeError("AI requirements could not be verified.")

            self.progress.emit(100)
            self.completed.emit()

        except Exception as error:
            self.failed.emit(str(error))


class FirstRunSetup(QDialog):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("JARVIS X - AI Setup")
        self.setMinimumWidth(440)
        self.worker = None

        layout = QVBoxLayout(self)

        title = QLabel("JARVIS X AI INITIALIZATION")
        title.setStyleSheet("font-size:18px;font-weight:bold;")
        layout.addWidget(title)

        self.info = QLabel(
            "JARVIS X needs Ollama and the Qwen3:1.7b model "
            "for local AI features."
        )
        self.info.setWordWrap(True)
        layout.addWidget(self.info)

        self.progress = QProgressBar()
        self.progress.setValue(0)
        layout.addWidget(self.progress)

        self.start_button = QPushButton("SET UP AI")
        self.start_button.clicked.connect(self.start_setup)
        layout.addWidget(self.start_button)

        self.cancel_button = QPushButton("CANCEL")
        self.cancel_button.clicked.connect(self.reject)
        layout.addWidget(self.cancel_button)

    def start_setup(self):
        answer = QMessageBox.question(
            self,
            "AI Setup Permission",
            "JARVIS X will check for Ollama and Qwen3:1.7b. "
            "Only missing components will be downloaded. "
            "An internet connection and sufficient free storage may be required.\n\n"
            "Continue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if answer != QMessageBox.StandardButton.Yes:
            return

        self.start_button.setEnabled(False)
        self.cancel_button.setEnabled(False)

        self.worker = SetupWorker()
        self.worker.status.connect(self.info.setText)
        self.worker.progress.connect(self.progress.setValue)
        self.worker.completed.connect(self.setup_complete)
        self.worker.failed.connect(self.setup_failed)
        self.worker.start()

    def setup_complete(self):
        self.info.setText("AI ENGINE READY. JARVIS X IS INITIALIZED.")
        QMessageBox.information(
            self, "Setup Complete",
            "Ollama and Qwen3 are ready, Sir."
        )
        self.accept()

    def setup_failed(self, message):
        self.info.setText("AI setup failed.")
        QMessageBox.critical(self, "Setup Error", message)
        self.start_button.setEnabled(True)
        self.cancel_button.setEnabled(True)

    def closeEvent(self, event):
        if self.worker is not None and self.worker.isRunning():
            QMessageBox.warning(
                self, "Setup Running",
                "Please wait for the current setup operation to finish."
            )
            event.ignore()
        else:
            event.accept()
