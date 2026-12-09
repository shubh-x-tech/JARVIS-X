"""
JARVIS X — Network Location Analyzer v2.0
Privacy-first edition.

A phone number alone cannot reveal a handset's live location or its current
cell-tower identifiers. This tool validates number format and lets the user
inspect tower metadata only when it is supplied from an authorized source.

Optional dependency: PySide6
Run: python network_analyzer_v2.py
"""

import re
from urllib.parse import urlencode

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QLineEdit, QPushButton, QTextEdit, QMessageBox, QGroupBox
)


class NetworkLocationAnalyzer(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("JARVIS X | Network Location Analyzer v2.0")
        self.resize(900, 760)
        self.setMinimumSize(680, 650)
        self.setStyleSheet("""
            QWidget {
                background: #050B16;
                color: #EAF7FF;
                font-family: 'Segoe UI';
                font-size: 10pt;
            }
            QGroupBox {
                background: #091626;
                border: 1px solid #173B59;
                border-radius: 10px;
                margin-top: 12px;
                padding: 12px 10px 10px 10px;
                font-weight: 700;
                color: #72E6FF;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 5px;
            }
            QLineEdit, QTextEdit {
                background: #06111F;
                color: #EAF7FF;
                border: 1px solid #205477;
                border-radius: 7px;
                padding: 9px;
                selection-background-color: #12618B;
            }
            QLineEdit:focus, QTextEdit:focus { border: 1px solid #22BFFF; }
            QPushButton {
                background: #0C4264;
                color: #EAFBFF;
                border: 1px solid #22BFFF;
                border-radius: 7px;
                padding: 10px 14px;
                font-weight: 700;
            }
            QPushButton:hover { background: #12618B; }
            QPushButton:disabled {
                background: #172635;
                color: #71899A;
                border-color: #304657;
            }
            QLabel#title {
                font-size: 20pt;
                font-weight: 900;
                color: #72E6FF;
                padding: 5px 0;
            }
            QLabel#muted { color: #9CBBD2; }
            QLabel#warning { color: #FFC66D; }
        """)

        root = QVBoxLayout(self)
        root.setSpacing(10)

        title = QLabel("◈  NETWORK LOCATION ANALYZER")
        title.setObjectName("title")
        root.addWidget(title)

        intro = QLabel(
            "NUMBER-ONLY MODE  |  Validate a number and display what can—and "
            "cannot—be determined without carrier-side network data."
        )
        intro.setWordWrap(True)
        intro.setObjectName("muted")
        root.addWidget(intro)

        number_box = QGroupBox("MOBILE NUMBER")
        number_layout = QHBoxLayout(number_box)
        self.number = QLineEdit()
        self.number.setPlaceholderText("Enter mobile number (e.g. 6391023251 or +91...)")
        self.number.setMaxLength(20)
        number_layout.addWidget(self.number, 1)

        analyze_number = QPushButton("ANALYZE NUMBER")
        analyze_number.clicked.connect(self.analyze_number)
        number_layout.addWidget(analyze_number)
        root.addWidget(number_box)

        info_box = QGroupBox("NUMBER-BASED NETWORK INFORMATION")
        info_grid = QGridLayout(info_box)
        self.result_labels = {}
        rows = [
            ("Format status", "Not checked"),
            ("Country", "Not determined"),
            ("MCC", "Not available from number alone"),
            ("MNC / Operator", "Not reliably identifiable"),
            ("LAC / TAC", "Unavailable"),
            ("Cell ID", "Unavailable"),
            ("Live coordinates", "Unavailable"),
        ]
        for row, (key, value) in enumerate(rows):
            key_label = QLabel(key)
            key_label.setStyleSheet("color:#9CBBD2;font-weight:600;")
            value_label = QLabel(value)
            value_label.setWordWrap(True)
            value_label.setTextInteractionFlags(value_label.textInteractionFlags())
            info_grid.addWidget(key_label, row, 0)
            info_grid.addWidget(value_label, row, 1)
            self.result_labels[key] = value_label
        root.addWidget(info_box)

        tower_box = QGroupBox("OPTIONAL — AUTHORIZED TOWER METADATA")
        tower_grid = QGridLayout(tower_box)
        self.mcc = self._field(tower_grid, 0, "MCC (3 digits)")
        self.mnc = self._field(tower_grid, 1, "MNC (2–3 digits)")
        self.area = self._field(tower_grid, 2, "LAC / TAC")
        self.cell = self._field(tower_grid, 3, "Cell ID / eNodeB / gNodeB")
        self.latitude = self._field(tower_grid, 4, "Latitude")
        self.longitude = self._field(tower_grid, 5, "Longitude")

        tower_actions = QHBoxLayout()
        analyze_tower = QPushButton("VALIDATE TOWER DATA")
        analyze_tower.clicked.connect(self.analyze_tower)
        self.map_button = QPushButton("OPEN TOWER MAP")
        self.map_button.setEnabled(False)
        self.map_button.clicked.connect(self.open_map)
        tower_actions.addWidget(analyze_tower)
        tower_actions.addWidget(self.map_button)
        tower_grid.addLayout(tower_actions, 6, 0, 1, 2)
        root.addWidget(tower_box)

        self.output = QTextEdit()
        self.output.setReadOnly(True)
        self.output.setMinimumHeight(115)
        self.output.setPlainText(
            "SYSTEM STATUS: READY\n\n"
            "Enter a number and select ANALYZE NUMBER. No carrier lookup or "
            "location tracking is performed."
        )
        root.addWidget(self.output, 1)

        note = QLabel(
            "PRIVACY & ACCURACY: A mobile number does not disclose the SIM's current "
            "tower, LAC/TAC, Cell ID, or live GPS position. Number prefixes are not "
            "a dependable operator lookup because numbers can be ported. India uses "
            "MCC values 404 and 405, but the correct MCC/MNC for a particular SIM "
            "must come from verified network data. Tower coordinates identify a "
            "tower site, not the handset's exact position."
        )
        note.setWordWrap(True)
        note.setObjectName("warning")
        root.addWidget(note)

    def _field(self, layout, row, label):
        layout.addWidget(QLabel(label), row, 0)
        field = QLineEdit()
        field.setPlaceholderText(label)
        layout.addWidget(field, row, 1)
        return field

    def analyze_number(self):
        raw = self.number.text().strip()
        digits = re.sub(r"[\s()+-]", "", raw)

        # This app is configured for the user's likely India use case.
        # A bare 10-digit number is treated as an assumed Indian local number,
        # not as proof of country, ownership, operator, or active SIM status.
        is_india_local = bool(re.fullmatch(r"[6-9]\d{9}", digits))
        is_india_e164 = bool(re.fullmatch(r"91[6-9]\d{9}", digits))
        is_generic = bool(re.fullmatch(r"\d{10,15}", digits))

        if is_india_local or is_india_e164:
            self.result_labels["Format status"].setText("VALID — Indian mobile format")
            self.result_labels["Country"].setText("India (assumed from number format)")
            self.result_labels["MCC"].setText(
                "404 / 405 are India's assigned MCC values; exact SIM MCC unknown"
            )
            status = (
                "NUMBER FORMAT: VALID (India-format check)\n"
                "Country context: India, inferred from the entered format.\n"
                "India's MCC values include 404 and 405, but this number does not "
                "tell us which MCC/MNC the SIM is currently registered under.\n\n"
                "Operator, MNC, LAC/TAC, Cell ID and live coordinates cannot be "
                "verified from the phone number alone."
            )
        elif is_generic:
            self.result_labels["Format status"].setText("VALID — generic digit-length check")
            self.result_labels["Country"].setText("Not determined")
            self.result_labels["MCC"].setText("Not available from number alone")
            status = (
                "NUMBER FORMAT: VALID (generic 10–15 digit check)\n"
                "This does not establish the country, subscriber, active SIM, "
                "carrier, network registration, or location."
            )
        else:
            self.result_labels["Format status"].setText("INVALID / unsupported format")
            self.result_labels["Country"].setText("Not determined")
            self.result_labels["MCC"].setText("Not available")
            status = (
                "NUMBER FORMAT: INVALID OR UNSUPPORTED\n"
                "For an Indian mobile number, enter 10 digits beginning 6–9, "
                "or include country code +91."
            )

        self.result_labels["MNC / Operator"].setText("Not reliably identifiable from number")
        self.result_labels["LAC / TAC"].setText("Unavailable without network metadata")
        self.result_labels["Cell ID"].setText("Unavailable without network metadata")
        self.result_labels["Live coordinates"].setText("Cannot be obtained from number")
        self.map_button.setEnabled(False)
        self.output.setPlainText(status)

    def analyze_tower(self):
        mcc = self.mcc.text().strip()
        mnc = self.mnc.text().strip()
        area = self.area.text().strip()
        cell = self.cell.text().strip()

        if not re.fullmatch(r"\d{3}", mcc):
            QMessageBox.warning(self, "Invalid MCC", "MCC must contain exactly 3 digits.")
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
            self.map_button.setEnabled(False)
            return

        self._verified_coordinates = (lat, lon)
        self.map_button.setEnabled(True)
        self.output.setPlainText(
            "AUTHORIZED TOWER METADATA — FORMAT VALIDATED\n"
            f"MCC: {mcc}\nMNC: {mnc}\nLAC/TAC: {area}\nCell ID: {cell}\n"
            f"Tower coordinates: {lat:.6f}, {lon:.6f}\n\n"
            "These are user-supplied tower details. Validation checks their format "
            "only; it does not verify the carrier database, prove a SIM is connected "
            "to this tower, or locate the handset."
        )

    def open_map(self):
        coords = getattr(self, "_verified_coordinates", None)
        if not coords:
            QMessageBox.information(
                self, "Coordinates unavailable",
                "Validate authorized tower coordinates first."
            )
            return
        lat, lon = coords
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
