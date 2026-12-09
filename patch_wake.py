from pathlib import Path

path = Path("interface/dashboard.py")
source = path.read_text(encoding="utf-8")

replacements = [
    (
        "from voice.speech_input import SpeechInputWorker\n",
        "from voice.speech_input import SpeechInputWorker\nfrom voice.wake_word import WakeWordWorker\n",
    ),
    (
        "        self.speech_worker = None\n",
        "        self.speech_worker = None\n"
        "        self.wake_worker = None\n"
        "        self._wake_triggered = False\n",
    ),
    (
        "        lower_layout.addWidget(self.mic_button)\n"
        "        centre.addWidget(lower)\n",
        "        lower_layout.addWidget(self.mic_button)\n"
        "\n"
        "        self.wake_button = QPushButton(\"WAKE WORD: OFF\")\n"
        "        self.wake_button.setObjectName(\"smallAction\")\n"
        "        self.wake_button.setCheckable(True)\n"
        "        self.wake_button.toggled.connect(self.toggle_wake_word)\n"
        "        lower_layout.addWidget(self.wake_button)\n"
        "        centre.addWidget(lower)\n",
    ),
    (
        "        if worker is not None:\n"
        "            worker.deleteLater()\n"
        "\n"
        "    def speak_text(self, text):\n",
        "        if worker is not None:\n"
        "            worker.deleteLater()\n"
        "        if self.wake_button.isChecked():\n"
        "            QTimer.singleShot(300, self.start_wake_word_listener)\n"
        "\n"
        "    def speak_text(self, text):\n",
    ),
]

for old, new in replacements:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"PATCH STOPPED: expected 1 match, found {count} for: {old[:70]!r}")
    source = source.replace(old, new, 1)

methods = '''
    def toggle_wake_word(self, enabled):
        if enabled:
            if self.speech_worker is not None:
                self.log("Finish the current voice input first, Sir.")
                self.wake_button.setChecked(False)
                return
            self.start_wake_word_listener()
        else:
            self._wake_triggered = False
            if self.wake_worker is not None:
                self.wake_worker.stop()
                self.voice_status.setText("STOPPING WAKE LISTENER")
            elif self.speech_worker is None:
                self.mic_button.setEnabled(True)
                self.voice_status.setText("MICROPHONE STANDBY")
            self.wake_button.setText("WAKE WORD: OFF")
            self.log("Wake-word listener disabled.")

    def start_wake_word_listener(self):
        if (
            not self.wake_button.isChecked()
            or self.wake_worker is not None
            or self.speech_worker is not None
        ):
            return

        self._wake_triggered = False
        self.mic_button.setEnabled(False)
        self.wake_button.setText("WAKE WORD: ON")
        self.voice_status.setText("LISTENING FOR HEY JARVIS")
        self.log("Offline wake-word listener started.")

        self.wake_worker = WakeWordWorker()
        self.wake_worker.wake_detected.connect(self.wake_word_detected)
        self.wake_worker.failed.connect(self.wake_word_failed)
        self.wake_worker.finished.connect(self.wake_word_finished)
        self.wake_worker.start()

    def wake_word_detected(self):
        self._wake_triggered = True
        self.voice_status.setText("HEY JARVIS DETECTED")
        self.log("Wake phrase detected.")

    def wake_word_failed(self, message):
        self.log(f"WAKE WORD ERROR: {message}")
        self.voice_status.setText("WAKE WORD ERROR")
        self.wake_button.setChecked(False)

    def wake_word_finished(self):
        worker = self.wake_worker
        self.wake_worker = None

        if worker is not None:
            worker.deleteLater()

        if self._wake_triggered and self.wake_button.isChecked():
            self._wake_triggered = False
            self.start_voice_input()
        elif self.wake_button.isChecked():
            self.wake_button.setChecked(False)
            self.wake_button.setText("WAKE WORD: OFF")
            self.mic_button.setEnabled(True)
            self.voice_status.setText("MICROPHONE STANDBY")
        else:
            self.wake_button.setText("WAKE WORD: OFF")
            if self.speech_worker is None:
                self.mic_button.setEnabled(True)
                self.voice_status.setText("MICROPHONE STANDBY")

    def closeEvent(self, event):
        if self.wake_worker is not None:
            self.wake_worker.stop()
            self.wake_worker.wait(3000)
        super().closeEvent(event)

'''

anchor = "\ndef main():\n"
if source.count(anchor) != 1:
    raise SystemExit("PATCH STOPPED: could not uniquely locate main()")

source = source.replace(anchor, "\n" + methods + anchor, 1)

backup = path.with_suffix(".py.backup")
backup.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
path.write_text(source, encoding="utf-8")

print("BACKUP CREATED:", backup)
print("DASHBOARD PATCH APPLIED")
