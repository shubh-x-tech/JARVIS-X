"""
JARVIS X — Network Location Analyzer (safe, authorized-data edition)

This module does NOT locate a person from a phone number, access carrier systems,
or perform covert tracking. It validates a phone-number format and visualizes
tower coordinates that the operator/user has lawfully supplied.

Optional dependency: PySide6
Run standalone: python network_analyzer.py
"""

import re
from urllib.parse import urlencode

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QLineEdit, QPushButton, QTextEdit, QMessageBox
)


class NetworkLocationAnalyzer(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("JARVIS X | Network Location Analyzer")
        self.resize(760, 650)
        self.setMinimumSize(620, 560)
        self.setStyleSheet("""
            QWidget { background:#050B16; color:#EAF7FF; font-family:'Segoe UI'; }
            QFrame, QTextEdit { background:#091626; border:1px solid #173B59;
                               border-radius:9px; padding:8px; }
            QLineEdit { background:#06111F; color:#EAF7FF; border:1px solid #205477;
                        border-radius:7px; padding:10px; }
            QPushButton { background:#0C4264; color:#EAFBFF; border:1px solid #22BFFF;
                          border-radius:7px; padding:10px; font-weight:600; }
            QPushButton:hover { background:#12618B; }
        """)

        root = QVBoxLayout(self)
        title = QLabel("◈  NETWORK LOCATION ANALYZER")
        title.setStyleSheet("font-size:19px;font-weight:900;color:#72E6FF;")
        root.addWidget(title)

        intro = QLabel(
            "Analyze authorized cell-tower metadata. A phone number alone cannot "
            "reveal a SIM's live tower coordinates."
        )
        intro.setWordWrap(True)
        intro.setStyleSheet("color:#9CBBD2;padding:5px;")
        root.addWidget(intro)

        grid = QGridLayout()
        root.addLayout(grid)

        self.number = self._field(grid, 0, "Mobile number (format check only)")
        self.mcc = self._field(grid, 1, "MCC (3 digits)")
        self.mnc = self._field(grid, 2, "MNC (2–3 digits)")
        self.area = self._field(grid, 3, "LAC / TAC")
        self.cell = self._field(grid, 4, "Cell ID / eNodeB / gNodeB")
        self.latitude = self._field(grid, 5, "Latitude (authorized tower data)")
        self.longitude = self._field(grid, 6, "Longitude (authorized tower data)")

        actions = QHBoxLayout()
        root.addLayout(actions)
        validate = QPushButton("VALIDATE NUMBER")
        validate.clicked.connect(self.validate_number)
        actions.addWidget(validate)
        analyze = QPushButton("ANALYZE TOWER DATA")
        analyze.clicked.connect(self.analyze_tower)
        actions.addWidget(analyze)
        map_button = QPushButton("OPEN MAP")
        map_button.clicked.connect(self.open_map)
        actions.addWidget(map_button)

        self.output = QTextEdit()
        self.output.setReadOnly(True)
        self.output.setMinimumHeight(190)
        self.output.setPlainText(
            "STATUS: READY\n\n"
            "No carrier connection is made. Enter tower identifiers and coordinates "
            "only if you are authorized to use that data."
        )
        root.addWidget(self.output)

        note = QLabel(
            "Privacy & accuracy: no live tracking, no carrier lookup, and no "
            "coordinates are inferred from a phone number. Tower coordinates may "
            "identify a tower site, not the handset's exact position."
        )
        note.setWordWrap(True)
        note.setStyleSheet("color:#FFC66D;font-size:11px;padding:6px;")
        root.addWidget(note)

    def _field(self, layout, row, label):
        layout.addWidget(QLabel(label), row, 0)
        field = QLineEdit()
        field.setPlaceholderText(label)
        layout.addWidget(field, row, 1)
        return field

    def validate_number(self):
        raw = self.number.text().strip()
        digits = re.sub(r"[\s()+-]", "", raw)
        # Generic international format check; this does not verify ownership,
        # subscriber identity, carrier, or current network registration.
        valid = bool(re.fullmatch(r"\d{10,15}", digits))
        if valid:
            self.output.setPlainText(
                "NUMBER FORMAT: VALID\n"
                "This only checks digit length. It does not identify the subscriber, "
                "confirm the SIM is active, or provide location."
            )
        else:
            self.output.setPlainText(
                "NUMBER FORMAT: INVALID\n"
                "Enter 10–15 digits, optionally with +, spaces, or hyphens."
            )

    def analyze_tower(self):
        mcc, mnc = self.mcc.text().strip(), self.mnc.text().strip()
        area, cell = self.area.text().strip(), self.cell.text().strip()
        if not re.fullmatch(r"\d{3}", mcc):
            QMessageBox.warning(self, "Invalid MCC", "MCC must contain 3 digits.")
            return
        if not re.fullmatch(r"\d{2,3}", mnc):
            QMessageBox.warning(self, "Invalid MNC", "MNC must contain 2–3 digits.")
            return
        if not area or not cell:
            QMessageBox.warning(self, "Missing data", "Enter LAC/TAC and Cell ID.")
            return
        try:
            lat = float(self.latitude.text().strip())
            lon = float(self.longitude.text().strip())
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                raise ValueError
        except ValueError:
            QMessageBox.warning(
                self, "Coordinates required",
                "Enter valid latitude (-90 to 90) and longitude (-180 to 180) "
                "from an authorized tower-data source."
            )
            return

        self.output.setPlainText(
            "TOWER METADATA ANALYSIS\n"
            f"MCC: {mcc}\nMNC: {mnc}\nLAC/TAC: {area}\nCell ID: {cell}\n"
            f"Tower coordinates: {lat:.6f}, {lon:.6f}\n\n"
            "Interpretation: these coordinates represent the supplied tower site. "
            "They are not the phone's live GPS coordinates and do not prove that "
            "a particular SIM is connected to this tower."
        )

    def open_map(self):
        try:
            lat = float(self.latitude.text().strip())
            lon = float(self.longitude.text().strip())
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                raise ValueError
        except ValueError:
            QMessageBox.information(
                self, "Coordinates needed",
                "First enter valid, authorized tower latitude and longitude."
            )
            return
        url = QUrl(
            "https://www.google.com/maps/search/?" +
            urlencode({"api": "1", "query": f"{lat},{lon}"})
        )
        QDesktopServices.openUrl(url)


if __name__ == "__main__":
    app = QApplication([])
    window = NetworkLocationAnalyzer()
    window.show()
    app.exec()
