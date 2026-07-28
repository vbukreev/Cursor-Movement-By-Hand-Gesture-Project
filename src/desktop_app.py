"""desktop_app.py — Native PySide6 desktop entry point for AeroPoint.

Run with:  python src/desktop_app.py

A single-process native window: the camera feed is drawn straight into a
QLabel and the pipeline runs on a QThread — no HTTP server, no browser.
"""
import sys

import cv2
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from pipeline import TrackingPipeline

STYLE = """
QMainWindow, QWidget#central { background: #07090f; }

QLabel { color: #e2e8f0; }

QFrame#header {
    background: #0f1320;
    border-bottom: 1px solid rgba(255,255,255,0.07);
}
QLabel#logo { font-size: 15px; font-weight: 700; color: #e2e8f0; }
QLabel#logoSub { color: #475569; font-size: 13px; }
QLabel#livePill {
    color: #22c55e;
    background: rgba(34,197,94,0.12);
    border: 1px solid rgba(34,197,94,0.2);
    border-radius: 10px;
    padding: 3px 10px;
    font-size: 11px;
    font-weight: 700;
}
QLabel#fpsChip { color: #475569; font-size: 12px; }

QWidget#cameraPane { background: #000000; }
QLabel#videoLabel { background: #000000; }
QLabel#chip {
    color: #94a3b8;
    background: rgba(10,10,20,0.65);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 10px;
    padding: 4px 10px;
    font-size: 11px;
    font-weight: 600;
}
QLabel#chip[detected="true"] {
    color: #22c55e;
    background: rgba(34,197,94,0.18);
    border-color: rgba(34,197,94,0.3);
}
QLabel#chip[active="true"] {
    color: #3b82f6;
    background: rgba(59,130,246,0.18);
    border-color: rgba(59,130,246,0.3);
}

QWidget#calibOverlay { background: rgba(7,9,15,0.7); }
QFrame#calibCard {
    background: #0f1320;
    border: 1px solid rgba(59,130,246,0.25);
    border-radius: 12px;
}
QLabel#calibCount {
    font-size: 44px;
    font-weight: 800;
    color: #3b82f6;
}
QLabel#calibTitle { font-size: 15px; font-weight: 600; }
QLabel#calibHint { font-size: 12px; color: #94a3b8; }

QWidget#sidebar { background: #0f1320; border-left: 1px solid rgba(255,255,255,0.07); }
QFrame.card {
    background: #161c2e;
    border: 1px solid rgba(255,255,255,0.07);
    border-radius: 12px;
}
QLabel.cardLabel {
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 1px;
    color: #475569;
}
QLabel.sName { font-size: 12px; color: #94a3b8; }
QLabel.sVal { font-size: 12px; font-weight: 600; color: #e2e8f0; }
QLabel.dot { border-radius: 5px; }
QLabel.dotOn  { background: #22c55e; }
QLabel.dotOff { background: #475569; }
QLabel.dotWarn { background: #f59e0b; }
QLabel.gTitle { font-size: 12px; font-weight: 600; color: #e2e8f0; }
QLabel.gDesc { font-size: 11px; color: #475569; }
QLabel.tips { font-size: 11px; color: #475569; }

QPushButton {
    border-radius: 8px;
    padding: 9px 14px;
    font-size: 13px;
    font-weight: 600;
}
QPushButton#primary { background: #3b82f6; color: white; border: none; }
QPushButton#primary:hover { background: #2563eb; }
QPushButton#ghost { background: rgba(255,255,255,0.04); color: #94a3b8; border: 1px solid rgba(255,255,255,0.07); }
QPushButton#ghost:hover { background: rgba(255,255,255,0.08); color: #e2e8f0; }
QPushButton#danger { background: rgba(239,68,68,0.1); color: #ef4444; border: 1px solid rgba(239,68,68,0.25); }
QPushButton#danger:hover { background: rgba(239,68,68,0.22); color: white; }

QStatusBar { background: #0f1320; color: #94a3b8; border-top: 1px solid rgba(255,255,255,0.07); }
"""

GESTURE_META = {
    "pinch": ("\U0001F90F", "Pinch"),
}


def card(label_text):
    frame = QFrame()
    frame.setObjectName("card")
    frame.setProperty("class", "card")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(14, 12, 14, 12)
    layout.setSpacing(8)
    label = QLabel(label_text.upper())
    label.setProperty("class", "cardLabel")
    layout.addWidget(label)
    return frame, layout


def status_row(name):
    row = QHBoxLayout()
    name_label = QLabel(name)
    name_label.setProperty("class", "sName")
    dot = QLabel()
    dot.setProperty("class", "dot dotOff")
    dot.setFixedSize(10, 10)
    val_label = QLabel("—")
    val_label.setProperty("class", "sVal")
    val_box = QHBoxLayout()
    val_box.setSpacing(6)
    val_box.addWidget(dot)
    val_box.addWidget(val_label)
    row.addWidget(name_label)
    row.addStretch(1)
    row.addLayout(val_box)
    return row, dot, val_label


class CameraPane(QWidget):
    """Video feed with a hand/gesture chip strip and a calibration overlay."""

    def __init__(self):
        super().__init__()
        self.setObjectName("cameraPane")

        self.video_label = QLabel(self)
        self.video_label.setObjectName("videoLabel")
        self.video_label.setAlignment(Qt.AlignCenter)

        self.hand_chip = QLabel("No Hand", self)
        self.hand_chip.setObjectName("chip")
        self.gesture_chip = QLabel("", self)
        self.gesture_chip.setObjectName("chip")
        self.gesture_chip.hide()

        self.calib_overlay = QWidget(self)
        self.calib_overlay.setObjectName("calibOverlay")
        overlay_layout = QVBoxLayout(self.calib_overlay)
        overlay_layout.setAlignment(Qt.AlignCenter)

        self.calib_card = QFrame()
        self.calib_card.setObjectName("calibCard")
        self.calib_card.setFixedWidth(320)
        card_layout = QVBoxLayout(self.calib_card)
        card_layout.setContentsMargins(28, 26, 28, 26)
        card_layout.setSpacing(6)

        self.calib_count = QLabel("3.0")
        self.calib_count.setObjectName("calibCount")
        self.calib_count.setAlignment(Qt.AlignCenter)
        self.calib_title = QLabel("Calibrating Workspace")
        self.calib_title.setObjectName("calibTitle")
        self.calib_title.setAlignment(Qt.AlignCenter)
        self.calib_hint = QLabel("Move your index finger slowly across your full control area")
        self.calib_hint.setObjectName("calibHint")
        self.calib_hint.setAlignment(Qt.AlignCenter)
        self.calib_hint.setWordWrap(True)

        card_layout.addWidget(self.calib_count)
        card_layout.addWidget(self.calib_title)
        card_layout.addWidget(self.calib_hint)
        overlay_layout.addWidget(self.calib_card)
        self.calib_overlay.hide()

    def resizeEvent(self, event):
        self.video_label.setGeometry(self.rect())
        self.calib_overlay.setGeometry(self.rect())
        self.hand_chip.move(14, self.height() - 40)
        self.hand_chip.adjustSize()
        self.gesture_chip.move(self.hand_chip.x() + self.hand_chip.width() + 8, self.height() - 40)
        self.gesture_chip.adjustSize()
        super().resizeEvent(event)

    def set_frame(self, pixmap: QPixmap):
        self.video_label.setPixmap(
            pixmap.scaled(self.video_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        )

    def set_hand_detected(self, detected: bool):
        self.hand_chip.setText("Hand Detected" if detected else "No Hand")
        self.hand_chip.setProperty("detected", "true" if detected else "false")
        self.hand_chip.style().unpolish(self.hand_chip)
        self.hand_chip.style().polish(self.hand_chip)
        self.hand_chip.adjustSize()

    def set_gesture(self, gesture: str):
        meta = GESTURE_META.get(gesture)
        if meta:
            icon, label = meta
            self.gesture_chip.setText(f"{icon} {label}")
            self.gesture_chip.setProperty("active", "true")
            self.gesture_chip.show()
        else:
            self.gesture_chip.setProperty("active", "false")
            self.gesture_chip.hide()
        self.gesture_chip.style().unpolish(self.gesture_chip)
        self.gesture_chip.style().polish(self.gesture_chip)
        self.gesture_chip.adjustSize()

    def set_calibration(self, calibrating: bool, remaining: float):
        self.calib_overlay.setVisible(calibrating)
        if calibrating:
            self.calib_count.setText(f"{remaining:.1f}")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AeroPoint — Hand Gesture Control")
        self.resize(1280, 760)
        self.setMinimumSize(900, 580)

        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_header())

        body = QWidget()
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)

        self.camera_pane = CameraPane()
        self.camera_pane.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        body_layout.addWidget(self.camera_pane, 1)
        body_layout.addWidget(self._build_sidebar())

        root.addWidget(body, 1)
        self.statusBar().showMessage("Starting camera…", 3000)

        self.pipeline = TrackingPipeline()
        self.pipeline.frame_ready.connect(self._on_frame)
        self.pipeline.status_changed.connect(self._on_status)
        self.pipeline.camera_error.connect(self._on_camera_error)
        self.pipeline.start()

    # ── UI construction ──────────────────────────────────────────────────
    def _build_header(self):
        header = QFrame()
        header.setObjectName("header")
        header.setFixedHeight(52)
        layout = QHBoxLayout(header)
        layout.setContentsMargins(20, 0, 20, 0)
        layout.setSpacing(14)

        logo = QLabel("✋  AeroPoint")
        logo.setObjectName("logo")
        sub = QLabel("/ Gesture Control")
        sub.setObjectName("logoSub")
        live = QLabel("● LIVE")
        live.setObjectName("livePill")
        self.fps_label = QLabel("FPS —")
        self.fps_label.setObjectName("fpsChip")

        layout.addWidget(logo)
        layout.addWidget(sub)
        layout.addWidget(live)
        layout.addStretch(1)
        layout.addWidget(self.fps_label)
        return header

    def _build_sidebar(self):
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(268)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        layout.addWidget(self._build_status_card())
        layout.addWidget(self._build_gesture_card())
        layout.addWidget(self._build_controls_card())
        layout.addWidget(self._build_tips_card())
        layout.addStretch(1)
        return sidebar

    def _build_status_card(self):
        frame, layout = card("Status")

        hand_row, self.dot_hand, self.txt_hand = status_row("Hand")
        calib_row, self.dot_calib, self.txt_calib = status_row("Calibration")
        gesture_row, self.dot_gesture, self.txt_gesture = status_row("Gesture")
        self.dot_gesture.hide()

        layout.addLayout(hand_row)
        layout.addLayout(calib_row)
        layout.addLayout(gesture_row)
        return frame

    def _build_gesture_card(self):
        frame, layout = card("Gesture Guide")
        for icon, title, desc in [
            ("☝️", "Point — Move Cursor",
             "Raise your hand in front of the camera — the cursor follows your index fingertip"),
            ("\U0001F90F", "Pinch — Click",
             "Touch your thumb and index finger together, then release to click"),
        ]:
            row = QHBoxLayout()
            icon_label = QLabel(icon)
            text_box = QVBoxLayout()
            title_label = QLabel(title)
            title_label.setProperty("class", "gTitle")
            desc_label = QLabel(desc)
            desc_label.setProperty("class", "gDesc")
            desc_label.setWordWrap(True)
            text_box.addWidget(title_label)
            text_box.addWidget(desc_label)
            row.addWidget(icon_label)
            row.addLayout(text_box, 1)
            layout.addLayout(row)
        return frame

    def _build_controls_card(self):
        frame, layout = card("Controls")

        btn_calibrate = QPushButton("Calibrate Workspace")
        btn_calibrate.setObjectName("primary")
        btn_calibrate.clicked.connect(self._on_calibrate_workspace)

        btn_pinch = QPushButton("Calibrate Pinch")
        btn_pinch.setObjectName("ghost")
        btn_pinch.clicked.connect(self._on_calibrate_pinch)

        btn_reset = QPushButton("Reset Calibration")
        btn_reset.setObjectName("ghost")
        btn_reset.clicked.connect(self._on_reset)

        btn_quit = QPushButton("Stop / Leave")
        btn_quit.setObjectName("danger")
        btn_quit.clicked.connect(self.close)

        for btn in (btn_calibrate, btn_pinch, btn_reset, btn_quit):
            layout.addWidget(btn)
        return frame

    def _build_tips_card(self):
        frame, layout = card("Tips")
        tip = QLabel(
            "Make sure your hand is well-lit and fully in frame. After calibrating, "
            "the green box on the camera shows your active control zone — stay inside "
            "it for the most precise tracking."
        )
        tip.setProperty("class", "tips")
        tip.setWordWrap(True)
        layout.addWidget(tip)
        return frame

    # ── Control actions ──────────────────────────────────────────────────
    def _on_calibrate_workspace(self):
        self.pipeline.calibrate_workspace()
        self.statusBar().showMessage(
            "Calibration started — sweep your index finger across the workspace", 3000
        )

    def _on_calibrate_pinch(self):
        self.pipeline.calibrate_pinch()
        self.statusBar().showMessage(
            "Pinch calibration started — hold an open hand first", 3000
        )

    def _on_reset(self):
        self.pipeline.reset_calibration()
        self.statusBar().showMessage("Calibration reset to defaults", 3000)

    # ── Pipeline signal handlers ─────────────────────────────────────────
    def _on_frame(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        image = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888).copy()
        self.camera_pane.set_frame(QPixmap.fromImage(image))

    def _on_status(self, status: dict):
        fps = status["fps"]
        self.fps_label.setText(f"FPS {fps:.1f}" if fps > 0 else "FPS —")

        self.camera_pane.set_hand_detected(status["hand_detected"])
        if status["hand_detected"]:
            self.dot_hand.setProperty("class", "dot dotOn")
            self.txt_hand.setText("Detected")
        else:
            self.dot_hand.setProperty("class", "dot dotOff")
            self.txt_hand.setText("Not detected")
        self.dot_hand.style().unpolish(self.dot_hand)
        self.dot_hand.style().polish(self.dot_hand)

        self.camera_pane.set_calibration(status["calibrating"], status["calib_remaining"])
        if status["calibrating"]:
            self.dot_calib.setProperty("class", "dot dotWarn")
            self.txt_calib.setText("Calibrating…")
        elif status["calibrated"]:
            self.dot_calib.setProperty("class", "dot dotOn")
            self.txt_calib.setText("Calibrated")
        else:
            self.dot_calib.setProperty("class", "dot dotOff")
            self.txt_calib.setText("Not calibrated")
        self.dot_calib.style().unpolish(self.dot_calib)
        self.dot_calib.style().polish(self.dot_calib)

        meta = GESTURE_META.get(status["gesture"])
        self.txt_gesture.setText(f"{meta[0]} {meta[1]}" if meta else "—")
        self.camera_pane.set_gesture(status["gesture"])

    def _on_camera_error(self, message: str):
        self.statusBar().showMessage(f"Camera error: {message}", 0)

    # ── Lifecycle ─────────────────────────────────────────────────────────
    def closeEvent(self, event):
        self.pipeline.stop()
        self.pipeline.wait(2000)
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
