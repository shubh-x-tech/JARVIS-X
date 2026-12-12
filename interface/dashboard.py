import sys
import math
from datetime import datetime

from PySide6.QtCore import Qt, QTimer, QRectF, QPointF
from PySide6.QtGui import (
    QColor, QPainter, QPen, QBrush, QFont, QRadialGradient,
    QLinearGradient, QConicalGradient
)
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame, QVBoxLayout,
    QHBoxLayout, QLabel, QPushButton, QTextEdit, QLineEdit,
    QSizePolicy, QGridLayout, QProgressBar, QSpacerItem, QComboBox
)

from config.settings import APP_NAME, REFRESH_INTERVAL
from system.monitor import get_system_stats
from core.assistant import Assistant
from intelligence.local_llm import LocalLLM
from interface.llm_worker import LLMWorker
from voice.speech_output import SpeechOutputWorker
from voice.speech_input import SpeechInputWorker
from voice.wake_word import WakeWordWorker


BG = "#050B16"
PANEL = "#091626"
PANEL_ALT = "#0C1D31"
BORDER = "#173B59"
BLUE = "#20BFFF"
CYAN = "#72E6FF"
WHITE = "#EAF7FF"
MUTED = "#7798B5"
GREEN = "#21E6B5"
AMBER = "#FFC66D"


class ArcReactor(QWidget):
    """Layered mechanical arc reactor with animated segmented energy rings."""
    def __init__(self):
        super().__init__()
        self.angle = 0
        self.pulse = 0
        self.setMinimumSize(300, 300)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(40)

    def _tick(self):
        self.angle = (self.angle + 1) % 360
        self.pulse = (self.pulse + 2) % 360
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        side = max(20, min(self.width(), self.height()) - 34)
        r = side / 2
        p.translate(self.width() / 2, self.height() / 2)

        # Atmospheric glow
        glow = QRadialGradient(QPointF(0, 0), r * 1.35)
        glow.setColorAt(0.0, QColor(22, 177, 255, 72))
        glow.setColorAt(.42, QColor(0, 103, 210, 30))
        glow.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(glow))
        p.drawEllipse(QRectF(-r*1.35, -r*1.35, r*2.7, r*2.7))

        # Outer armour ring and segmented radial markings
        p.setBrush(QColor(5, 17, 32, 235))
        p.setPen(QPen(QColor(28, 133, 190, 220), max(2, r*.018)))
        p.drawEllipse(QRectF(-r*.98, -r*.98, r*1.96, r*1.96))
        p.save()
        p.rotate(-self.angle * .25)
        for i in range(72):
            p.save()
            p.rotate(i * 5)
            major = i % 6 == 0
            p.setPen(QPen(QColor(92, 220, 255, 220 if major else 75),
                          max(1, r*(.012 if major else .006))))
            p.drawLine(QPointF(0, -r*.94), QPointF(0, -r*(.84 if major else .89)))
            p.restore()
        p.restore()

        # Three machined rings with rotating illuminated segments
        rings = [
            (.79, 9, 1.0, QColor(36, 190, 255, 230), 44),
            (.66, 5, -1.3, QColor(99, 229, 255, 235), 68),
            (.49, 4, .8, QColor(23, 145, 235, 230), 82),
        ]
        for factor, width, speed, color, span in rings:
            radius = r * factor
            rect = QRectF(-radius, -radius, radius*2, radius*2)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(25, 74, 112, 180), width))
            p.drawEllipse(rect)
            p.save()
            p.rotate(self.angle * speed)
            pen = QPen(color, width + 1)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.drawArc(rect, 12*16, span*16)
            p.drawArc(rect, 192*16, int(span*.48)*16)
            p.restore()

        # Inner hexagonal reactor housing
        p.save()
        p.rotate(-self.angle * .35)
        hex_r = r * .39
        pts = []
        for i in range(6):
            a = math.radians(30 + i*60)
            pts.append(QPointF(math.cos(a)*hex_r, math.sin(a)*hex_r))
        p.setBrush(QColor(7, 29, 53, 245))
        p.setPen(QPen(QColor(61, 204, 255, 230), max(2, r*.018)))
        from PySide6.QtGui import QPolygonF
        p.drawPolygon(QPolygonF(pts))
        for i in range(6):
            a = math.radians(i*60)
            x, y = math.cos(a)*hex_r*.83, math.sin(a)*hex_r*.83
            p.setBrush(QColor(100, 226, 255, 230))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawEllipse(QPointF(x, y), r*.025, r*.025)
        p.restore()

        # Central energy chamber
        core_r = r * (.235 + .012*math.sin(math.radians(self.pulse)))
        core = QRadialGradient(QPointF(0, 0), core_r*1.75)
        core.setColorAt(0, QColor(255, 255, 255, 255))
        core.setColorAt(.16, QColor(168, 246, 255, 255))
        core.setColorAt(.43, QColor(44, 190, 255, 255))
        core.setColorAt(.76, QColor(0, 92, 190, 235))
        core.setColorAt(1, QColor(0, 38, 100, 0))
        p.setBrush(QBrush(core))
        p.setPen(QPen(QColor(161, 241, 255, 240), max(2, r*.018)))
        p.drawEllipse(QRectF(-core_r*1.5, -core_r*1.5, core_r*3, core_r*3))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(235, 253, 255, 245), max(2, r*.012)))
        p.drawEllipse(QRectF(-core_r*.68, -core_r*.68, core_r*1.36, core_r*1.36))
        p.end()


class Waveform(QWidget):
    def __init__(self):
        super().__init__()
        self.phase = 0
        self.setMinimumHeight(58)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._animate)
        self.timer.start(45)

    def _animate(self):
        self.phase += 1
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        mid = h / 2
        grad = QLinearGradient(0, 0, w, 0)
        grad.setColorAt(0, QColor(17, 112, 190, 20))
        grad.setColorAt(.5, QColor(77, 221, 255, 255))
        grad.setColorAt(1, QColor(17, 112, 190, 20))
        pen = QPen(QBrush(grad), 2)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        points = []
        for x in range(0, w, 3):
            envelope = math.sin(math.pi * x / max(1, w)) ** .55
            wave = (math.sin(x * .075 + self.phase * .12) * .28
                    + math.sin(x * .19 - self.phase * .08) * .13
                    + math.sin(x * .035 + self.phase * .17) * .18)
            points.append(QPointF(x, mid + wave * h * envelope))
        for a, b in zip(points, points[1:]):
            p.drawLine(a, b)
        p.end()


class Gauge(QWidget):
    def __init__(self, title, accent=BLUE):
        super().__init__()
        self.title = title
        self.value = 0
        self.accent = QColor(accent)
        self.setMinimumSize(90, 124)
        self.setMaximumHeight(136)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_value(self, value):
        self.value = max(0, min(100, int(value)))
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        size = min(self.width() - 16, self.height() - 32)
        rect = QRectF((self.width() - size) / 2, 4, size, size)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor("#1A344D"), 8))
        p.drawArc(rect, 0, 360 * 16)
        pen = QPen(self.accent, 8)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.drawArc(rect, 90 * 16, -int(self.value * 3.6 * 16))
        p.setPen(QColor(WHITE))
        p.setFont(QFont("Segoe UI", 17, QFont.Weight.Bold))
        p.drawText(rect, Qt.AlignmentFlag.AlignCenter, f"{self.value}%")
        p.setPen(QColor(MUTED))
        p.setFont(QFont("Segoe UI", 8, QFont.Weight.DemiBold))
        p.drawText(QRectF(0, size + 9, self.width(), 20),
                   Qt.AlignmentFlag.AlignHCenter, self.title.upper())
        p.end()


class Dashboard(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("J.A.R.V.I.S. X  |  MARK 85 COMMAND CENTRE")
        self.resize(1540, 920)
        self.setMinimumSize(1120, 720)
        self.assistant = Assistant()
        self.local_llm = LocalLLM()
        self.llm_worker = None
        self.tts_worker = None
        self.speech_worker = None
        self.wake_worker = None
        self._wake_triggered = False
        self._apply_theme()
        self.build_ui()
        QTimer.singleShot(800, lambda: self.wake_button.setChecked(True))

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_stats)
        self.timer.start(max(1000, REFRESH_INTERVAL))
        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self.update_clock)
        self.clock_timer.start(1000)
        self.update_stats()
        self.update_clock()
        self.log("MARK 85 command centre initialized.")
        self.log("Local telemetry channel connected.")
        self.log("Offline command interface ready.")

    def _apply_theme(self):
        self.setStyleSheet("""
        QMainWindow, QWidget {
            background: #050B16; color: #EAF7FF;
            font-family: "Segoe UI";
        }
        QFrame#panel {
            background: #091626;
            border: 1px solid #173B59;
            border-radius: 12px;
        }
        QFrame#panelAlt {
            background: #0B1B2D;
            border: 1px solid #1B4565;
            border-radius: 10px;
        }
        QLabel#eyebrow { color: #7EA6C6; font-size: 9px; letter-spacing: 2px; }
        QLabel#section { color: #73E4FF; font-size: 10px; font-weight: 800; letter-spacing: 2px; }
        QLabel#muted { color: #7898B4; font-size: 9px; letter-spacing: 1px; }
        QLabel#value { color: #EAF7FF; font-size: 12px; font-weight: 600; }
        QLabel#metric { color: #63DFFF; font-size: 18px; font-weight: 800; }
        QPushButton {
            color: #A9C4D9; background: transparent;
            border: 1px solid transparent; border-radius: 7px;
            padding: 9px 10px; text-align: left; font-size: 10px;
        }
        QPushButton:hover { color: #8CEBFF; background: #102A40; border: 1px solid #1D587B; }
        QPushButton#navActive { color: #8CEBFF; background: #102A40; border: 1px solid #2477A4; }
        QPushButton#primary {
            color: #EAFBFF; background: #0C4264; border: 1px solid #22BFFF;
            font-weight: 800; padding: 11px 16px;
        }
        QPushButton#primary:hover { background: #12618B; }
        QPushButton#smallAction {
            color: #8EDFFF; background: #0A2438; border: 1px solid #1A5679;
            padding: 7px 10px;
        }
        QLineEdit {
            color: #EAF7FF; background: #06111F;
            border: 1px solid #205477; border-radius: 8px;
            padding: 12px 14px; font-size: 11px;
            selection-background-color: #12618B;
        }
        QLineEdit:focus { border: 1px solid #5BDFFF; }
        QTextEdit {
            color: #BBD8EA; background: #06111F;
            border: 1px solid #183A56; border-radius: 8px;
            padding: 8px; font-size: 10px;
        }
        QProgressBar {
            background: #142A3E; border: 0; border-radius: 3px;
            height: 5px; text-align: center;
        }
        QProgressBar::chunk { background: #24C3FF; border-radius: 3px; }
        """)

    def panel(self, alt=False):
        frame = QFrame()
        frame.setObjectName("panelAlt" if alt else "panel")
        return frame

    def label(self, text, kind="muted"):
        label = QLabel(text)
        label.setObjectName(kind)
        return label

    def section_header(self, title, trailing=None):
        row = QHBoxLayout()
        row.addWidget(self.label(title, "section"))
        row.addStretch()
        if trailing:
            row.addWidget(self.label(trailing, "muted"))
        return row

    def build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(12, 9, 12, 10)
        outer.setSpacing(9)

        # Top command header
        header = self.panel()
        h = QHBoxLayout(header)
        h.setContentsMargins(15, 8, 15, 8)
        logo = QLabel("◈  J.A.R.V.I.S. <span style='color:#29C8FF'>X</span>")
        logo.setTextFormat(Qt.TextFormat.RichText)
        logo.setStyleSheet("font-size:19px;font-weight:900;letter-spacing:2px;")
        h.addWidget(logo)
        h.addSpacing(15)
        h.addWidget(self.label("MARK 85  /  PERSONAL AI SYSTEM", "eyebrow"))
        h.addStretch()
        self.header_clock = QLabel("--:--:--")
        self.header_clock.setStyleSheet("font-size:18px;font-weight:800;color:#72E6FF;")
        h.addWidget(self.header_clock)
        h.addSpacing(16)
        status = QLabel("●  ALL LOCAL SYSTEMS OPERATIONAL")
        status.setStyleSheet("color:#27E5B5;font-size:9px;font-weight:800;")
        h.addWidget(status)

        self.stop_button = QPushButton("STOP CURRENT REQUEST")
        self.stop_button.setObjectName("smallAction")
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self.stop_current_request)
        h.addWidget(self.stop_button)
        outer.addWidget(header)

        # Three-column command centre
        body = QHBoxLayout()
        body.setSpacing(9)
        outer.addLayout(body, 1)

        # LEFT RAIL
        left = self.panel()
        left.setFixedWidth(238)
        lv = QVBoxLayout(left)
        lv.setContentsMargins(12, 15, 12, 12)
        lv.setSpacing(7)
        lv.addWidget(self.label("SYSTEM OVERVIEW", "section"))
        self.cpu_gauge = Gauge("CPU")
        self.ram_gauge = Gauge("MEMORY", CYAN)
        self.disk_gauge = Gauge("DISK", GREEN)
        for gauge in (self.cpu_gauge, self.ram_gauge, self.disk_gauge):
            gauge.setFixedHeight(128)
            lv.addWidget(gauge)
        lv.addSpacing(5)
        lv.addWidget(self.label("COMMAND MODULES", "section"))
        self.nav_buttons = []
        for i, text in enumerate(("⌂   Command Centre", "◉   AI Assistant",
                                  "▤   System Monitor", "♫   Voice Interface",
                                  "◇   Memory Core", "⚙   Settings")):
            b = QPushButton(text)
            if i == 0:
                b.setObjectName("navActive")
            b.clicked.connect(lambda checked=False, n=text: self.nav_action(n))
            self.nav_buttons.append(b)
            lv.addWidget(b)
        lv.addStretch(1)
        lv.addWidget(self.label("CORE CONNECTION", "section"))
        lv.addWidget(self.label("●  OLLAMA / LOCAL ENGINE", "value"))
        lv.addWidget(self.label("●  WINDOWS TELEMETRY", "value"))
        lv.addWidget(self.label("BUILD 0.3  •  MARK 85", "muted"))
        body.addWidget(left)

        # CENTRE COLUMN
        centre = QVBoxLayout()
        centre.setSpacing(9)
        body.addLayout(centre, 5)

        # Diagnostics strip
        diag = self.panel()
        dg = QHBoxLayout(diag)
        dg.setContentsMargins(14, 11, 14, 11)
        info = QVBoxLayout()
        info.addWidget(self.label("MARK 85", "section"))
        info.addWidget(QLabel("SYSTEM DIAGNOSTICS"))
        info.itemAt(1).widget().setStyleSheet("font-size:19px;font-weight:900;")
        info.addWidget(self.label("LIVE HARDWARE TELEMETRY", "muted"))
        dg.addLayout(info, 1)
        dg.addSpacing(14)
        details = QGridLayout()
        details.setHorizontalSpacing(15)
        details.setVerticalSpacing(7)
        self.processor_label = self.label("Detecting processor...", "value")
        self.os_label = self.label("Detecting OS...", "value")
        self.uptime_label = self.label("--", "value")
        details.addWidget(self.label("PROCESSOR", "muted"), 0, 0)
        details.addWidget(self.label("OPERATING SYSTEM", "muted"), 0, 1)
        details.addWidget(self.label("UPTIME", "muted"), 0, 2)
        details.addWidget(self.processor_label, 1, 0)
        details.addWidget(self.os_label, 1, 1)
        details.addWidget(self.uptime_label, 1, 2)
        dg.addLayout(details, 3)
        centre.addWidget(diag)

        # Reactor stage + intelligence sidecard
        stage_row = QHBoxLayout()
        stage_row.setSpacing(9)
        stage = self.panel()
        sv = QVBoxLayout(stage)
        sv.setContentsMargins(14, 12, 14, 12)
        sv.addLayout(self.section_header("J.A.R.V.I.S. AI CORE", "ENERGY LINK  /  ACTIVE"))
        sv.addStretch(1)
        self.reactor = ArcReactor()
        sv.addWidget(self.reactor, 1)
        coretitle = QLabel("J . A . R . V . I . S .")
        coretitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        coretitle.setStyleSheet("font-size:22px;font-weight:900;letter-spacing:5px;color:#E9FAFF;")
        sv.addWidget(coretitle)
        subtitle = QLabel("MARK 85  •  LOCAL INTELLIGENCE  •  READY")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("font-size:9px;letter-spacing:2px;color:#5CDFFF;")
        sv.addWidget(subtitle)
        sv.addStretch(1)
        stage_row.addWidget(stage, 7)

        intelligence = QVBoxLayout()
        intelligence.setSpacing(9)
        syscard = self.panel()
        sc = QVBoxLayout(syscard)
        sc.setContentsMargins(12, 12, 12, 12)
        sc.addLayout(self.section_header("SYSTEM INTELLIGENCE", "LIVE"))
        self.ram_detail = self.label("Memory: --", "value")
        self.disk_detail = self.label("Storage: --", "value")
        self.core_detail = self.label("Core: Online", "value")
        for w in (self.ram_detail, self.disk_detail, self.core_detail):
            sc.addWidget(w)
        intelligence.addWidget(syscard)

        tasks = self.panel()
        tv = QVBoxLayout(tasks)
        tv.setContentsMargins(12, 12, 12, 12)
        tv.addLayout(self.section_header("ACTIVE MODULES", "LOCAL"))
        self.add_task_row(tv, "Local AI engine", "Ollama interface", 100)
        self.add_task_row(tv, "System telemetry", "Hardware monitoring", 100)
        self.add_task_row(tv, "Command interface", "Awaiting instruction", 100)
        intelligence.addWidget(tasks)
        intelligence.addStretch(1)
        stage_row.addLayout(intelligence, 3)
        centre.addLayout(stage_row, 1)

        # Voice / activity lower strip
        lower = self.panel()
        lower_layout = QHBoxLayout(lower)
        lower_layout.setContentsMargins(13, 9, 13, 9)
        voice = QVBoxLayout()
        voice.addWidget(self.label("VOICE INTERFACE", "section"))
        voice.addWidget(self.label("LISTENING MODULE STANDBY", "muted"))
        voice.setSpacing(3)
        lower_layout.addLayout(voice)
        self.waveform = Waveform()
        lower_layout.addWidget(self.waveform, 1)
        self.voice_status = self.label("MICROPHONE STANDBY", "muted")
        lower_layout.addWidget(self.voice_status)

        self.voice_language = QComboBox()
        self.voice_language.addItem("HINDI", "hi-IN")
        self.voice_language.addItem("ENGLISH", "en-IN")
        self.voice_language.setFixedWidth(105)
        lower_layout.addWidget(self.voice_language)

        self.mic_button = QPushButton("MIC  /  SPEAK")
        self.mic_button.setObjectName("smallAction")
        self.mic_button.clicked.connect(self.start_voice_input)
        lower_layout.addWidget(self.mic_button)

        self.wake_button = QPushButton("WAKE WORD: OFF")
        self.wake_button.setObjectName("smallAction")
        self.wake_button.setCheckable(True)
        self.wake_button.toggled.connect(self.toggle_wake_word)
        lower_layout.addWidget(self.wake_button)
        centre.addWidget(lower)

        # RIGHT COLUMN
        right = self.panel()
        right.setFixedWidth(258)
        rv = QVBoxLayout(right)
        rv.setContentsMargins(12, 13, 12, 12)
        rv.setSpacing(8)
        rv.addLayout(self.section_header("QUICK ACTIONS"))
        for text, command in (
            ("⌕   Search YouTube", "youtube "),
            ("⌂   Open Google", "open google"),
            ("▣   Open Notepad", "open notepad"),
            ("⌘   System Status", "status"),
            ("?   Help / Commands", "help"),
        ):
            b = QPushButton(text)
            b.setObjectName("smallAction")
            b.clicked.connect(lambda checked=False, c=command: self.run_quick_action(c))
            rv.addWidget(b)

        rv.addSpacing(6)
        rv.addLayout(self.section_header("LLM STATUS"))
        modelcard = self.panel(alt=True)
        mv = QVBoxLayout(modelcard)
        mv.setContentsMargins(10, 10, 10, 10)
        mv.addWidget(self.label("OLLAMA", "value"))
        mv.addWidget(self.label("LOCAL MODEL CONNECTION", "muted"))
        self.llm_status = self.label("●  READY TO RESPOND", "value")
        self.llm_status.setStyleSheet("color:#25E4B4;font-size:10px;font-weight:800;")
        mv.addWidget(self.llm_status)
        rv.addWidget(modelcard)

        rv.addSpacing(4)
        rv.addLayout(self.section_header("LIVE ACTIVITY"))
        self.activity_log = QTextEdit()
        self.activity_log.setReadOnly(True)
        self.activity_log.setMinimumHeight(170)
        rv.addWidget(self.activity_log, 1)
        body.addWidget(right)

        # Bottom command dock
        dock = self.panel()
        dockrow = QHBoxLayout(dock)
        dockrow.setContentsMargins(13, 9, 13, 9)
        dockrow.addWidget(self.label("COMMAND  /", "section"))
        self.command_input = QLineEdit()
        self.command_input.setPlaceholderText("Talk to JARVIS X  —  try: play pink lips, status, open notepad...")
        self.command_input.returnPressed.connect(self.process_command)
        dockrow.addWidget(self.command_input, 1)
        execute = QPushButton("EXECUTE  ↗")
        execute.setObjectName("primary")
        execute.clicked.connect(self.process_command)
        dockrow.addWidget(execute)
        outer.addWidget(dock)

        footer = QHBoxLayout()
        footer.addWidget(self.label("JARVIS X  /  MARK 85", "muted"))
        footer.addStretch()
        footer.addWidget(self.label("OFFLINE-FIRST  •  PYTHON  •  PYSide6  •  OLLAMA", "muted"))
        outer.addLayout(footer)

    def add_task_row(self, layout, title, detail, value):
        layout.addWidget(self.label(title, "value"))
        layout.addWidget(self.label(detail, "muted"))
        bar = QProgressBar()
        bar.setRange(0, 100)
        bar.setValue(value)
        bar.setTextVisible(False)
        layout.addWidget(bar)
        layout.addSpacing(3)

    def log(self, message):
        if not hasattr(self, "activity_log"):
            return
        stamp = datetime.now().strftime("%H:%M:%S")
        safe = (str(message).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
        self.activity_log.append(
            f'<span style="color:#48CFFF">[{stamp}]</span> '
            f'<span style="color:#C6DFEF">{safe}</span>'
        )

    def update_clock(self):
        now = datetime.now().strftime("%H:%M:%S")
        if hasattr(self, "header_clock"):
            self.header_clock.setText(now)

    def update_stats(self):
        try:
            stats = get_system_stats()
            self.cpu_gauge.set_value(stats.get("cpu", 0))
            self.ram_gauge.set_value(stats.get("ram", 0))
            self.disk_gauge.set_value(stats.get("disk", 0))
            self.processor_label.setText(str(stats.get("processor", "Not available"))[:52])
            self.os_label.setText(str(stats.get("os", "Windows"))[:28])
            self.uptime_label.setText(self.format_uptime(stats.get("uptime", 0)))
            self.ram_detail.setText(
                f'Memory: {stats.get("ram_used", 0):.1f} / {stats.get("ram_total", 0):.1f} GB'
            )
            self.disk_detail.setText(
                f'Storage: {stats.get("disk_used", 0):.1f} / {stats.get("disk_total", 0):.1f} GB'
            )
            self.core_detail.setText("Core: Online")
        except Exception as error:
            self.log(f"Telemetry warning: {error}")

    @staticmethod
    def format_uptime(seconds):
        days, remainder = divmod(int(seconds), 86400)
        hours, remainder = divmod(remainder, 3600)
        minutes, _ = divmod(remainder, 60)
        return f"{days}d {hours}h {minutes}m"

    def nav_action(self, name):
        self.log(f"{name.strip()} selected.")
        if "AI Assistant" in name:
            self.command_input.setFocus()
            self.command_input.setPlaceholderText("Ask JARVIS anything...")
        elif "System Monitor" in name:
            self.update_stats()
        elif "Voice Interface" in name:
            self.log("Voice module status: ready for microphone integration.")
        elif "Memory Core" in name:
            self.log("Local conversation memory module is not connected yet.")
        elif "Settings" in name:
            self.log("Settings module selected.")

    def run_quick_action(self, command):
        if command == "youtube ":
            self.command_input.setText("youtube ")
            self.command_input.setFocus()
            return
        self.command_input.setText(command)
        self.process_command()


    def start_voice_input(self):
        if self.speech_worker is not None:
            self.log("Voice recognition is already running, Sir.")
            return

        language = self.voice_language.currentData()
        self.mic_button.setEnabled(False)
        self.voice_status.setText("LISTENING ? SPEAK NOW")
        self.log(f"Microphone activated ({language}).")

        self.speech_worker = SpeechInputWorker(language)
        self.speech_worker.recognized.connect(self.handle_voice_result)
        self.speech_worker.failed.connect(self.handle_voice_error)
        self.speech_worker.finished.connect(self.voice_input_finished)
        self.speech_worker.start()

    def handle_voice_result(self, text):
        if not text.strip():
            return
        self.log(f"VOICE INPUT: {text}")
        self.command_input.setText(text)
        self.process_command()

    def handle_voice_error(self, message):
        self.log(f"VOICE: {message}")
        self.voice_status.setText("VOICE INPUT FAILED")

    def voice_input_finished(self):
        worker = self.speech_worker
        self.speech_worker = None
        if worker is not None:
            worker.deleteLater()
        if self.wake_button.isChecked():
            self.mic_button.setEnabled(False)
            self.voice_status.setText("RESTARTING WAKE LISTENER")
            QTimer.singleShot(500, self.start_wake_word_listener)
        else:
            self.mic_button.setEnabled(True)
            self.voice_status.setText("MICROPHONE STANDBY")


    def toggle_wake_word(self, enabled):
        if enabled:
            if self.speech_worker is not None:
                self.wake_button.setChecked(False)
                self.log("Finish current voice input first, Sir.")
                return
            self.start_wake_word_listener()
        else:
            self._wake_triggered = False
            if self.wake_worker is not None:
                self.wake_worker.stop()
            elif self.speech_worker is None:
                self.mic_button.setEnabled(True)
                self.voice_status.setText("MICROPHONE STANDBY")
            self.wake_button.setText("WAKE WORD: OFF")
            self.log("Wake-word listener disabled.")

    def start_wake_word_listener(self):
        if (not self.wake_button.isChecked()
                or self.wake_worker is not None
                or self.speech_worker is not None):
            return

        self._wake_triggered = False
        self.mic_button.setEnabled(False)
        self.wake_button.setText("WAKE WORD: ON")
        self.voice_status.setText("LISTENING FOR HEY JARVIS")
        self.log("Offline wake-word listener active.")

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
        else:
            self.wake_button.setText("WAKE WORD: OFF")
            if self.speech_worker is None:
                self.mic_button.setEnabled(True)
                self.voice_status.setText("MICROPHONE STANDBY")

    def closeEvent(self, event):
        if self.wake_worker is not None:
            self.wake_worker.stop()
            self.wake_worker.wait(3000)
        if self.tts_worker is not None and self.tts_worker.isRunning():
            self.tts_worker.stop()
            self.tts_worker.wait(2000)
        super().closeEvent(event)

    def speak_text(self, text):
        if not text or not str(text).strip():
            return
        if self.tts_worker is not None:
            if self.tts_worker.isRunning():
                self.log("Voice output is busy, Sir.")
                return

        self.tts_worker = SpeechOutputWorker(str(text))
        self.tts_worker.status.connect(
            lambda message: self.log(f"VOICE: {message}")
        )
        self.tts_worker.failed.connect(
            lambda error: self.log(f"VOICE OUTPUT ERROR: {error}")
        )
        self.tts_worker.finished.connect(self.voice_output_finished)
        self.tts_worker.start()

    def voice_output_finished(self):
        worker = self.tts_worker
        self.tts_worker = None
        if worker is not None:
            worker.deleteLater()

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
        try:
            response = self.assistant.process(command)
        except Exception as error:
            self.log(f"Command error: {error}")
            return
        if str(response).startswith("I could not understand that command."):
            self.log("JARVIS X AI is processing your request...")
            self.command_input.setEnabled(False)
            self.llm_status.setText("●  PROCESSING REQUEST")
            self.llm_status.setStyleSheet("color:#FFC66D;font-size:10px;font-weight:800;")
            self.llm_worker = LLMWorker(self.local_llm, command)
            self.llm_worker.response_ready.connect(self.handle_ai_response)
            self.llm_worker.finished.connect(self.ai_request_finished)
            self.stop_button.setEnabled(True)
            self.llm_worker.start()
            return
        for line in str(response).splitlines():
            self.log(line)
        self.speak_text(response)

    def handle_ai_response(self, response):
        worker = self.llm_worker
        if worker is not None and worker.is_cancelled:
            return
        self.log("JARVIS X:")
        for line in str(response).splitlines():
            self.log(line)
        self.speak_text(response)

    def stop_current_request(self):
        worker = self.llm_worker
        if worker is None or not worker.isRunning():
            self.log("No active AI request to stop, Sir.")
            return

        self.stop_button.setEnabled(False)
        self.llm_status.setText("CANCELLING REQUEST")
        self.llm_status.setStyleSheet("color:#FFC66D;font-size:10px;font-weight:800;")
        self.log("Cancellation requested, Sir...")
        worker.cancel()

    def ai_request_finished(self):
        worker = self.llm_worker
        self.llm_worker = None
        self.command_input.setEnabled(True)
        self.stop_button.setEnabled(False)

        if worker is not None and worker.is_cancelled:
            self.log("AI request cancelled.")

        self.llm_status.setText("READY TO RESPOND")
        self.llm_status.setStyleSheet("color:#25E4B4;font-size:10px;font-weight:800;")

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
