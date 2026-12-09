import sys
import math
from datetime import datetime

from PySide6.QtCore import Qt, QTimer, QRectF
from PySide6.QtGui import QColor, QPainter, QPen, QBrush, QFont, QRadialGradient
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame, QVBoxLayout, QHBoxLayout,
    QGridLayout, QLabel, QPushButton, QTextEdit, QLineEdit, QSizePolicy,
    QProgressBar
)

from config.settings import REFRESH_INTERVAL
from system.monitor import get_system_stats
from core.assistant import Assistant
from intelligence.local_llm import LocalLLM
from interface.llm_worker import LLMWorker

BG = "#030914"
PANEL = "#07182A"
PANEL2 = "#091E33"
BORDER = "#155078"
BLUE = "#16BFFF"
CYAN = "#75E8FF"
MUTED = "#7FA8C4"
WHITE = "#EAF8FF"
GREEN = "#20E5B2"


class ArcReactor(QWidget):
    def __init__(self):
        super().__init__()
        self.angle = 0
        self.setMinimumSize(230, 230)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.animate)
        self.timer.start(35)

    def animate(self):
        self.angle = (self.angle + 1) % 360
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        side = min(self.width(), self.height()) - 18
        r = side / 2
        p.translate(self.width() / 2, self.height() / 2)
        glow = QRadialGradient(0, 0, r)
        glow.setColorAt(0, QColor(0, 170, 255, 65))
        glow.setColorAt(.55, QColor(0, 90, 190, 24))
        glow.setColorAt(1, QColor(0, 0, 0, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(glow))
        p.drawEllipse(QRectF(-r, -r, side, side))
        for rr, width, speed in ((r*.91, 2, 1), (r*.76, 3, -1), (r*.59, 2, 1)):
            p.save()
            p.rotate(self.angle * speed)
            pen = QPen(QColor(32, 190, 255, 190), width)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawArc(QRectF(-rr, -rr, rr*2, rr*2), 22*16, 292*16)
            p.restore()
        p.save()
        p.rotate(-self.angle*.35)
        for i in range(72):
            p.save()
            p.rotate(i*5)
            p.setPen(QPen(QColor(100, 220, 255, 190 if i % 6 == 0 else 65),
                          2 if i % 6 == 0 else 1))
            p.drawLine(0, -r*.98, 0, -r*(.92 if i % 6 == 0 else .95))
            p.restore()
        p.restore()
        cr = r*.34
        core = QRadialGradient(0, 0, cr*1.8)
        core.setColorAt(0, QColor(245, 255, 255))
        core.setColorAt(.18, QColor(100, 230, 255))
        core.setColorAt(.55, QColor(15, 135, 245, 240))
        core.setColorAt(1, QColor(0, 45, 120, 0))
        p.setPen(QPen(QColor(130, 235, 255, 210), 2))
        p.setBrush(QBrush(core))
        p.drawEllipse(QRectF(-cr, -cr, cr*2, cr*2))
        p.setPen(QPen(QColor(230, 250, 255, 220), 2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QRectF(-cr*.53, -cr*.53, cr*1.06, cr*1.06))
        p.end()


class VoiceWave(QWidget):
    def __init__(self):
        super().__init__()
        self.phase = 0
        self.setMinimumHeight(62)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(55)

    def tick(self):
        self.phase += 1
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        p.setPen(QPen(QColor(25, 185, 255, 45), 1))
        p.drawLine(0, h//2, w, h//2)
        for x in range(0, w, 4):
            envelope = .18 + .82 * abs(math.sin(x / max(1, w) * math.pi))
            wave = (math.sin(x*.075 + self.phase*.13) +
                    .55*math.sin(x*.19 - self.phase*.08))
            amp = min(h*.43, abs(wave) * h*.19 * envelope + 2)
            p.setPen(QPen(QColor(35, 205, 255, 190), 2))
            p.drawLine(x, int(h/2-amp), x, int(h/2+amp))
        p.end()


class Dashboard(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("J.A.R.V.I.S. X | Command Centre")
        self.resize(1600, 950)
        self.setMinimumSize(1180, 760)
        self.assistant = Assistant()
        self.local_llm = LocalLLM()
        self.llm_worker = None
        self.setStyleSheet("""
            QMainWindow, QWidget { background:#030914; color:#EAF8FF; font-family:'Segoe UI'; }
            QFrame#panel { background:#07182A; border:1px solid #155078; border-radius:10px; }
            QFrame#panelBright { background:#09213A; border:1px solid #1675A8; border-radius:10px; }
            QLabel#eyebrow { color:#6EA7C9; font-size:9px; font-weight:700; letter-spacing:1px; }
            QLabel#section { color:#75E8FF; font-size:11px; font-weight:800; letter-spacing:1px; }
            QLabel#value { color:#EAF8FF; font-size:16px; font-weight:700; }
            QLabel#muted { color:#83A9C2; font-size:10px; }
            QPushButton { background:#0A2944; color:#CBEFFF; border:1px solid #1B5D83;
                border-radius:6px; padding:9px 11px; font-size:10px; font-weight:700; }
            QPushButton:hover { background:#10436A; border:1px solid #4BD5FF; color:white; }
            QPushButton#active { background:#06466B; border:1px solid #24C7FF; color:white; }
            QLineEdit { background:#041321; color:white; border:1px solid #1C78A5;
                border-radius:8px; padding:12px; font-size:12px; }
            QTextEdit { background:#041321; color:#B9D8EE; border:1px solid #123D5B;
                border-radius:7px; padding:7px; font-size:10px; }
            QProgressBar { background:#102B40; border:0; border-radius:3px; height:6px;
                text-visible:false; }
            QProgressBar::chunk { background:#19BFFF; border-radius:3px; }
        """)
        self.build_ui()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_stats)
        self.timer.start(REFRESH_INTERVAL)
        self.update_stats()
        self.log("JARVIS X command centre initialized.")
        self.log("Local system telemetry connected.")
        self.log("Offline command interface ready.")

    def panel(self, bright=False):
        frame = QFrame()
        frame.setObjectName("panelBright" if bright else "panel")
        return frame

    def label(self, text, kind="muted"):
        item = QLabel(text)
        item.setObjectName(kind)
        return item

    def section_header(self, title, trailing=""):
        row = QHBoxLayout()
        row.addWidget(self.label(title.upper(), "section"))
        row.addStretch()
        if trailing:
            row.addWidget(self.label(trailing, "eyebrow"))
        return row

    def metric_row(self, name, value="--"):
        row = QHBoxLayout()
        row.addWidget(self.label(name, "muted"))
        row.addStretch()
        val = self.label(value, "value")
        val.setStyleSheet("font-size:12px;color:#7BEAFF;font-weight:700;")
        row.addWidget(val)
        return row, val

    def build_ui(self):
        rootw = QWidget()
        self.setCentralWidget(rootw)
        root = QVBoxLayout(rootw)
        root.setContentsMargins(10, 8, 10, 8)
        root.setSpacing(8)

        # Header / navigation
        header = self.panel(True)
        h = QHBoxLayout(header)
        h.setContentsMargins(14, 8, 14, 8)
        logo = QLabel("◈  J.A.R.V.I.S.")
        logo.setStyleSheet("font-size:22px;font-weight:900;letter-spacing:3px;color:#EAF8FF;")
        h.addWidget(logo)
        version = self.label("X  /  MARK 85", "eyebrow")
        h.addWidget(version)
        h.addSpacing(18)
        self.date_label = self.label(datetime.now().strftime("%A, %d %B %Y"), "muted")
        h.addWidget(self.date_label)
        h.addStretch()
        for name in ("COMMAND CENTRE", "AI CORE", "AI VOICE", "SETTINGS"):
            b = QPushButton(name)
            if name == "COMMAND CENTRE":
                b.setObjectName("active")
            b.clicked.connect(lambda checked=False, n=name: self.nav_action(n))
            h.addWidget(b)
        h.addStretch()
        self.header_status = self.label("●  LOCAL SYSTEM ONLINE", "section")
        self.header_status.setStyleSheet("color:#20E5B2;font-weight:800;")
        h.addWidget(self.header_status)
        root.addWidget(header)

        # Three-column command centre
        columns = QGridLayout()
        columns.setHorizontalSpacing(8)
        columns.setVerticalSpacing(8)
        columns.setColumnStretch(0, 24)
        columns.setColumnStretch(1, 52)
        columns.setColumnStretch(2, 24)
        root.addLayout(columns, 1)

        # LEFT COLUMN
        left = QVBoxLayout()
        left.setSpacing(8)
        overview = self.panel()
        ov = QVBoxLayout(overview)
        ov.addLayout(self.section_header("System Overview", "LIVE TELEMETRY"))
        self.cpu_text = self.label("CPU Usage     --", "muted")
        self.ram_text = self.label("Memory        --", "muted")
        self.disk_text = self.label("Disk Usage    --", "muted")
        self.network_text = self.label("Network       Local", "muted")
        for w in (self.cpu_text, self.ram_text, self.disk_text, self.network_text):
            ov.addWidget(w)
        self.health = QProgressBar()
        self.health.setRange(0, 100)
        self.health.setValue(100)
        ov.addWidget(self.label("SYSTEM HEALTH / LOCAL CORE", "eyebrow"))
        ov.addWidget(self.health)
        left.addWidget(overview)

        devices = self.panel()
        dv = QVBoxLayout(devices)
        dv.addLayout(self.section_header("Connected Devices", "LOCAL"))
        for item in ("This PC  •  Online", "Ollama  •  Local AI", "Microphone  •  Not verified"):
            dv.addWidget(self.label("◉   " + item, "muted"))
        left.addWidget(devices)

        schedule = self.panel()
        sc = QVBoxLayout(schedule)
        sc.addLayout(self.section_header("System Details"))
        self.processor_label = self.label("Processor: Detecting...", "muted")
        self.os_label = self.label("OS: Detecting...", "muted")
        self.uptime_label = self.label("Uptime: --", "muted")
        for w in (self.processor_label, self.os_label, self.uptime_label):
            w.setWordWrap(True)
            sc.addWidget(w)
        left.addWidget(schedule)
        left.addStretch(1)
        columns.addLayout(left, 0, 0)

        # CENTRE COLUMN
        centre = QVBoxLayout()
        centre.setSpacing(8)
        diag = self.panel()
        dg = QVBoxLayout(diag)
        dg.addLayout(self.section_header("MARK 85  /  SYSTEM DIAGNOSTICS", "JARVIS X"))
        diagrow = QHBoxLayout()
        self.cpu_gauge = self.small_stat("CPU", "--")
        self.ram_gauge = self.small_stat("MEMORY", "--")
        self.disk_gauge = self.small_stat("STORAGE", "--")
        for widget in (self.cpu_gauge, self.ram_gauge, self.disk_gauge):
            diagrow.addWidget(widget)
        dg.addLayout(diagrow)
        centre.addWidget(diag, 1)

        core = self.panel(True)
        cr = QVBoxLayout(core)
        cr.setContentsMargins(10, 8, 10, 8)
        cr.addLayout(self.section_header("J.A.R.V.I.S. AI CORE", "LOCAL MODE"))
        self.reactor = ArcReactor()
        cr.addWidget(self.reactor, 1)
        coretitle = QLabel("J.A.R.V.I.S.")
        coretitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        coretitle.setStyleSheet("font-size:25px;font-weight:900;letter-spacing:6px;color:#EAFBFF;")
        cr.addWidget(coretitle)
        self.core_state = self.label("SYSTEM ONLINE  •  AWAITING COMMAND", "section")
        self.core_state.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cr.addWidget(self.core_state)
        centre.addWidget(core, 5)

        voice = self.panel()
        vl = QVBoxLayout(voice)
        voicehead = QHBoxLayout()
        voicehead.addWidget(self.label("VOICE INTERFACE", "section"))
        voicehead.addStretch()
        voicehead.addWidget(self.label("MIC INPUT NOT VERIFIED", "eyebrow"))
        vl.addLayout(voicehead)
        self.wave = VoiceWave()
        vl.addWidget(self.wave)
        centre.addWidget(voice, 1)
        columns.addLayout(centre, 0, 1)

        # RIGHT COLUMN
        right = QVBoxLayout()
        right.setSpacing(8)
        quick = self.panel()
        ql = QVBoxLayout(quick)
        ql.addLayout(self.section_header("Quick Actions"))
        for text, command in (("OPEN YOUTUBE", "open youtube"),
                              ("SYSTEM STATUS", "status"),
                              ("HELP / COMMANDS", "help")):
            b = QPushButton(text)
            b.clicked.connect(lambda checked=False, c=command: self.run_command(c))
            ql.addWidget(b)
        right.addWidget(quick)

        intelligence = self.panel()
        il = QVBoxLayout(intelligence)
        il.addLayout(self.section_header("LLM / Core Status"))
        il.addWidget(self.label("●  JARVIS X  •  Connected to local app", "muted"))
        il.addWidget(self.label("●  Ollama provider  •  configured locally", "muted"))
        il.addWidget(self.label("External providers  •  Not connected", "muted"))
        right.addWidget(intelligence)

        activity = self.panel()
        al = QVBoxLayout(activity)
        al.addLayout(self.section_header("Live Activity", "SESSION LOG"))
        self.activity_log = QTextEdit()
        self.activity_log.setReadOnly(True)
        self.activity_log.setMinimumHeight(180)
        al.addWidget(self.activity_log)
        right.addWidget(activity, 1)

        right.addWidget(self.label("EMERGENCY  •  No destructive actions configured", "eyebrow"))
        columns.addLayout(right, 0, 2)

        # Bottom command dock
        dock = self.panel(True)
        dl = QHBoxLayout(dock)
        dl.setContentsMargins(12, 8, 12, 8)
        mic = QLabel("◉")
        mic.setStyleSheet("font-size:23px;color:#35D5FF;")
        dl.addWidget(mic)
        self.command_input = QLineEdit()
        self.command_input.setPlaceholderText("TALK TO JARVIS  •  Type a command: help, status, play [song], youtube [query]...")
        self.command_input.returnPressed.connect(self.process_command)
        dl.addWidget(self.command_input, 1)
        send = QPushButton("EXECUTE  ➤")
        send.setObjectName("active")
        send.clicked.connect(self.process_command)
        dl.addWidget(send)
        root.addWidget(dock)
        footer = QHBoxLayout()
        footer.addWidget(self.label("JARVIS X  •  OFFLINE-FIRST  •  PYTHON / PYSIDE6 / OLLAMA", "eyebrow"))
        footer.addStretch()
        self.footer_clock = self.label("--:--:--", "section")
        footer.addWidget(self.footer_clock)
        root.addLayout(footer)

    def small_stat(self, title, value):
        box = QFrame()
        box.setStyleSheet("QFrame{background:#041321;border:1px solid #124568;border-radius:7px;}")
        layout = QVBoxLayout(box)
        layout.setContentsMargins(10, 6, 10, 6)
        name = self.label(title, "eyebrow")
        val = QLabel(value)
        val.setStyleSheet("font-size:22px;font-weight:800;color:#52DFFF;")
        layout.addWidget(name)
        layout.addWidget(val)
        box.value_label = val
        return box

    def log(self, message):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.activity_log.append(
            f'<span style="color:#35CFFF">[{timestamp}]</span> '
            f'<span style="color:#C5DDF0">{message}</span>'
        )

    def update_stats(self):
        try:
            stats = get_system_stats()
            self.cpu_text.setText(f"CPU Usage     {stats['cpu']}%")
            self.ram_text.setText(f"Memory        {stats['ram']}%")
            self.disk_text.setText(f"Disk Usage    {stats['disk']}%")
            self.health.setValue(max(0, 100 - int((stats['cpu'] + stats['ram'] + stats['disk']) / 3)))
            self.processor_label.setText(f"Processor: {stats['processor']}")
            self.os_label.setText(f"OS: {stats['os']}")
            self.uptime_label.setText(f"Uptime: {self.format_uptime(stats['uptime'])}")
            self.cpu_gauge.value_label.setText(f"{stats['cpu']}%")
            self.ram_gauge.value_label.setText(f"{stats['ram']}%")
            self.disk_gauge.value_label.setText(f"{stats['disk']}%")
            now = datetime.now()
            self.date_label.setText(now.strftime("%A, %d %B %Y"))
            self.footer_clock.setText(now.strftime("%I:%M:%S %p"))
        except Exception as error:
            self.log(f"Telemetry error: {error}")

    def format_uptime(self, seconds):
        days, remainder = divmod(seconds, 86400)
        hours, remainder = divmod(remainder, 3600)
        minutes, _ = divmod(remainder, 60)
        return f"{days}d {hours}h {minutes}m"

    def nav_action(self, name):
        self.log(f"{name} selected. Module availability depends on local configuration.")

    def run_command(self, command):
        self.command_input.setText(command)
        self.process_command()

    def process_command(self):
        command = self.command_input.text().strip()
        self.command_input.clear()
        if not command:
            return
        if self.llm_worker is not None:
            self.log("Please wait for the current AI response, Sir.")
            return
        self.log(f"COMMAND: {command}")
        if command.lower() == "clear":
            self.activity_log.clear()
            self.log("Activity log cleared.")
            return
        response = self.assistant.process(command)
        if response.startswith("I could not understand that command."):
            self.log("JARVIS X AI is processing your request...")
            self.core_state.setText("AI CORE  •  THINKING")
            self.command_input.setEnabled(False)
            self.llm_worker = LLMWorker(self.local_llm, command)
            self.llm_worker.response_ready.connect(self.handle_ai_response)
            self.llm_worker.finished.connect(self.ai_request_finished)
            self.llm_worker.start()
            return
        for line in response.splitlines():
            self.log(line)
        self.core_state.setText("SYSTEM ONLINE  •  READY")

    def handle_ai_response(self, response):
        self.log("JARVIS X:")
        for line in response.splitlines():
            self.log(line)
        self.core_state.setText("SYSTEM ONLINE  •  READY")

    def ai_request_finished(self):
        worker = self.llm_worker
        self.llm_worker = None
        self.command_input.setEnabled(True)
        if worker is not None:
            worker.deleteLater()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("JARVIS X")
    app.setStyle("Fusion")
    window = Dashboard()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
