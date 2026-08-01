"""desktop_app.py — Native PySide6 desktop entry point for AeroPoint.

Run with:  python src/desktop_app.py

A single-process native window: the camera feed is drawn straight into a
QLabel and the pipeline runs on a QThread — no HTTP server, no browser.
"""
import sys
from pathlib import Path

import cv2
import qtawesome as qta
from PySide6.QtCore import QEvent, QSettings, Qt, QTimer, Signal
from PySide6.QtGui import QIcon, QImage, QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from keyboard_control import KeyboardCursor
from pipeline import TrackingPipeline

# When frozen by PyInstaller, bundled data lives under sys._MEIPASS instead
# of alongside this source file.
_ASSETS_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent)) / "assets"


def brand_pixmap(size=24):
    """The AeroPoint arrow mark (no baked-in text), scaled to a square icon size."""
    pixmap = QPixmap(str(_ASSETS_DIR / "aeropoint_mark.png"))
    return pixmap.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)


def gesture_icon_pixmap(icon_name, size=26, color="#93c5fd"):
    return qta.icon(icon_name, color=color).pixmap(size, size)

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
QLabel#chip, QWidget#chip {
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
QWidget#chip[active="true"] {
    background: rgba(59,130,246,0.18);
    border-color: rgba(59,130,246,0.3);
}
QLabel#chipText { color: #3b82f6; font-size: 11px; font-weight: 600; }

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
QScrollArea#sidebarScroll { background: transparent; border: none; }
QScrollArea#sidebarScroll > QWidget > QWidget { background: transparent; }
QScrollArea#sidebarScroll QScrollBar:vertical { background: transparent; width: 8px; margin: 0; }
QScrollArea#sidebarScroll QScrollBar::handle:vertical { background: rgba(255,255,255,0.15); border-radius: 4px; }
QScrollArea#sidebarScroll QScrollBar::add-line:vertical, QScrollArea#sidebarScroll QScrollBar::sub-line:vertical { height: 0; }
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
QPushButton#ghost:checked {
    background: rgba(59,130,246,0.18);
    color: #93c5fd;
    border: 1px solid rgba(59,130,246,0.4);
}
QPushButton#danger { background: rgba(239,68,68,0.1); color: #ef4444; border: 1px solid rgba(239,68,68,0.25); }
QPushButton#danger:hover { background: rgba(239,68,68,0.22); color: white; }

QStatusBar { background: #0f1320; color: #94a3b8; border-top: 1px solid rgba(255,255,255,0.07); }

QWidget#miniWindow {
    background: #0f1320;
    border: 1px solid rgba(59,130,246,0.35);
    border-radius: 10px;
}
QLabel#miniVideo { background: #000000; border-top-left-radius: 9px; border-top-right-radius: 9px; }
QLabel#miniFooter {
    color: #94a3b8;
    font-size: 10px;
    font-weight: 600;
}

QDialog#onboardingDialog { background: #07090f; }
QLabel#onboardTitle { font-size: 20px; font-weight: 800; color: #e2e8f0; }
QLabel#onboardSubtitle { font-size: 13px; color: #94a3b8; }
QLabel#onboardTip {
    color: #93c5fd;
    background: rgba(59,130,246,0.1);
    border: 1px solid rgba(59,130,246,0.25);
    border-radius: 8px;
    padding: 10px 12px;
    font-size: 12px;
}
QCheckBox { color: #94a3b8; font-size: 12px; }
"""

GESTURE_META = {
    "pinch": ("mdi.gesture-pinch", "Pinch"),
    "scroll": ("mdi.gesture-swipe-vertical", "Scroll"),
}

GESTURE_GUIDE = [
    ("fa5s.hand-point-up", "Point — Move Cursor",
     "Raise your hand in front of the camera — the cursor follows your index fingertip"),
    ("mdi.gesture-pinch", "Pinch — Click",
     "Touch your thumb and index finger together, then release to click"),
    ("mdi.gesture-swipe-vertical", "Two Fingers — Scroll",
     "Raise your index and middle fingers together, spread away from your thumb, "
     "then move your hand up or down"),
]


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

        self.gesture_chip = QWidget(self)
        self.gesture_chip.setObjectName("chip")
        gesture_chip_layout = QHBoxLayout(self.gesture_chip)
        gesture_chip_layout.setContentsMargins(0, 0, 0, 0)
        gesture_chip_layout.setSpacing(6)
        self.gesture_chip_icon = QLabel()
        self.gesture_chip_text = QLabel()
        self.gesture_chip_text.setObjectName("chipText")
        gesture_chip_layout.addWidget(self.gesture_chip_icon)
        gesture_chip_layout.addWidget(self.gesture_chip_text)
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

        self.calib_count = QLabel("9.0")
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
            icon_name, label = meta
            self.gesture_chip_icon.setPixmap(gesture_icon_pixmap(icon_name, size=17, color="#3b82f6"))
            self.gesture_chip_text.setText(label)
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


class MiniWindow(QWidget):
    """Small always-on-top corner window shown while the main window is
    minimized, similar to a minimized Zoom call bubble. Click it to bring
    the main window back — tracking keeps running underneath either way.
    """

    clicked = Signal()

    def __init__(self):
        super().__init__()
        self.setObjectName("miniWindow")
        self.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setFixedSize(200, 132)
        self.setCursor(Qt.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.video_label = QLabel(self)
        self.video_label.setObjectName("miniVideo")
        self.video_label.setFixedSize(200, 100)
        self.video_label.setAlignment(Qt.AlignCenter)

        footer = QWidget()
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(8, 6, 8, 6)
        footer_layout.setSpacing(6)
        footer_icon = QLabel()
        footer_icon.setPixmap(brand_pixmap(14))
        footer_text = QLabel("AeroPoint — running · click to restore")
        footer_text.setObjectName("miniFooter")
        footer_text.setWordWrap(True)
        footer_layout.addWidget(footer_icon)
        footer_layout.addWidget(footer_text, 1)

        layout.addWidget(self.video_label)
        layout.addWidget(footer)

    def set_frame(self, pixmap: QPixmap):
        self.video_label.setPixmap(
            pixmap.scaled(self.video_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        )

    def move_to_corner(self):
        screen = QApplication.primaryScreen().availableGeometry()
        margin = 16
        x = screen.right() - self.width() - margin
        y = screen.bottom() - self.height() - margin
        self.move(x, y)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


class OnboardingDialog(QDialog):
    """First-run walkthrough of the hand gestures AeroPoint recognizes."""

    calibrate_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("onboardingDialog")
        self.setWindowTitle("Welcome to AeroPoint")
        self.setModal(True)
        self.setFixedWidth(420)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 26, 28, 22)
        layout.setSpacing(14)

        title_row = QHBoxLayout()
        title_row.setSpacing(8)
        title_icon = QLabel()
        title_icon.setPixmap(brand_pixmap(28))
        title = QLabel("Welcome to AeroPoint")
        title.setObjectName("onboardTitle")
        title_row.addWidget(title_icon)
        title_row.addWidget(title, 1)

        subtitle = QLabel("Control your cursor with hand gestures. Here's how:")
        subtitle.setObjectName("onboardSubtitle")
        subtitle.setWordWrap(True)
        layout.addLayout(title_row)
        layout.addWidget(subtitle)

        for icon_name, gtitle, desc in GESTURE_GUIDE:
            row = QHBoxLayout()
            icon_label = QLabel()
            icon_label.setPixmap(gesture_icon_pixmap(icon_name, size=28))
            icon_label.setFixedWidth(34)
            icon_label.setAlignment(Qt.AlignCenter)
            text_box = QVBoxLayout()
            title_label = QLabel(gtitle)
            title_label.setProperty("class", "gTitle")
            desc_label = QLabel(desc)
            desc_label.setProperty("class", "gDesc")
            desc_label.setWordWrap(True)
            text_box.addWidget(title_label)
            text_box.addWidget(desc_label)
            row.addWidget(icon_label)
            row.addLayout(text_box, 1)
            layout.addLayout(row)

        tip = QLabel(
            "Tip: calibrate your workspace first so the cursor comfortably "
            "reaches every corner of the screen."
        )
        tip.setObjectName("onboardTip")
        tip.setWordWrap(True)
        layout.addWidget(tip)

        self.dont_show_again = QCheckBox("Don't show this again")
        layout.addWidget(self.dont_show_again)

        btn_row = QHBoxLayout()
        btn_later = QPushButton("Got it")
        btn_later.setObjectName("ghost")
        btn_later.clicked.connect(self.accept)
        btn_calibrate = QPushButton("Calibrate Workspace Now")
        btn_calibrate.setObjectName("primary")
        btn_calibrate.clicked.connect(self._on_calibrate_now)
        btn_row.addWidget(btn_later)
        btn_row.addWidget(btn_calibrate, 1)
        layout.addLayout(btn_row)

    def _on_calibrate_now(self):
        self.calibrate_requested.emit()
        self.accept()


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

        self.mini_window = MiniWindow()
        self.mini_window.clicked.connect(self._restore_from_mini)

        self.settings = QSettings("AeroPoint", "AeroPoint")

        self.pipeline = TrackingPipeline()
        self.pipeline.frame_ready.connect(self._on_frame)
        self.pipeline.status_changed.connect(self._on_status)
        self.pipeline.camera_error.connect(self._on_camera_error)
        self.pipeline.start()

        self.keyboard_mode = False
        self.keyboard_cursor = KeyboardCursor()
        self._build_keyboard_shortcuts()

        QTimer.singleShot(200, self._maybe_show_onboarding)

    def _build_keyboard_shortcuts(self):
        """Keyboard-driven cursor control — an accessibility fallback for
        when hand-gesture tracking isn't available or reliable (camera
        failure, poor lighting, limited hand mobility). Works independently
        of the camera pipeline. Enter/Space are deliberately avoided for
        clicking since those already activate focused buttons in this UI.
        """
        def shortcut(seq, handler):
            sc = QShortcut(QKeySequence(seq), self)
            sc.activated.connect(handler)
            return sc

        self._kb_shortcuts = [
            shortcut("Ctrl+Shift+K", self._toggle_keyboard_mode),
            shortcut("Left", lambda: self._kb_move(-1, 0)),
            shortcut("Right", lambda: self._kb_move(1, 0)),
            shortcut("Up", lambda: self._kb_move(0, -1)),
            shortcut("Down", lambda: self._kb_move(0, 1)),
            shortcut("Shift+Left", lambda: self._kb_move(-1, 0, fast=True)),
            shortcut("Shift+Right", lambda: self._kb_move(1, 0, fast=True)),
            shortcut("Shift+Up", lambda: self._kb_move(0, -1, fast=True)),
            shortcut("Shift+Down", lambda: self._kb_move(0, 1, fast=True)),
            shortcut("Ctrl+Space", self._kb_click),
            shortcut("PgUp", lambda: self._kb_scroll(1)),
            shortcut("PgDown", lambda: self._kb_scroll(-1)),
            shortcut("Escape", self._kb_escape),
        ]

    # ── UI construction ──────────────────────────────────────────────────
    def _build_header(self):
        header = QFrame()
        header.setObjectName("header")
        header.setFixedHeight(52)
        layout = QHBoxLayout(header)
        layout.setContentsMargins(20, 0, 20, 0)
        layout.setSpacing(14)

        logo_icon = QLabel()
        logo_icon.setPixmap(brand_pixmap(22))
        logo = QLabel("AeroPoint")
        logo.setObjectName("logo")
        sub = QLabel("/ Gesture Control")
        sub.setObjectName("logoSub")
        live = QLabel("● LIVE")
        live.setObjectName("livePill")
        self.fps_label = QLabel("FPS —")
        self.fps_label.setObjectName("fpsChip")

        layout.addWidget(logo_icon)
        layout.addWidget(logo)
        layout.addWidget(sub)
        layout.addWidget(live)
        layout.addStretch(1)
        layout.addWidget(self.fps_label)
        return header

    def _build_sidebar(self):
        content = QWidget()
        content.setObjectName("sidebar")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        layout.addWidget(self._build_status_card())
        layout.addWidget(self._build_gesture_card())
        layout.addWidget(self._build_controls_card())
        layout.addWidget(self._build_tips_card())
        layout.addStretch(1)

        # Cards are laid out at their natural (non-squeezed) height inside a
        # scroll area — when the window is shorter than the sidebar's full
        # content, you get a scrollbar instead of overlapping/clipped text.
        scroll = QScrollArea()
        scroll.setObjectName("sidebarScroll")
        scroll.setFixedWidth(268)
        scroll.setWidget(content)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        return scroll

    def _build_status_card(self):
        frame, layout = card("Status")

        hand_row, self.dot_hand, self.txt_hand = status_row("Hand")
        calib_row, self.dot_calib, self.txt_calib = status_row("Calibration")
        gesture_row, self.dot_gesture, self.txt_gesture = status_row("Gesture")
        self.dot_gesture.hide()
        input_row, self.dot_input, self.txt_input = status_row("Input")
        self.dot_input.setProperty("class", "dot dotOn")
        self.txt_input.setText("Gesture")

        layout.addLayout(hand_row)
        layout.addLayout(calib_row)
        layout.addLayout(gesture_row)
        layout.addLayout(input_row)
        return frame

    def _build_gesture_card(self):
        frame, layout = card("Gesture Guide")
        for icon_name, title, desc in GESTURE_GUIDE:
            row = QHBoxLayout()
            icon_label = QLabel()
            icon_label.setPixmap(gesture_icon_pixmap(icon_name, size=26))
            icon_label.setFixedWidth(32)
            icon_label.setAlignment(Qt.AlignCenter)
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

        btn_tutorial = QPushButton("Show Tutorial")
        btn_tutorial.setObjectName("ghost")
        btn_tutorial.clicked.connect(self._show_onboarding)

        self.btn_keyboard = QPushButton("Keyboard Control (Ctrl+Shift+K)")
        self.btn_keyboard.setObjectName("ghost")
        self.btn_keyboard.setCheckable(True)
        self.btn_keyboard.clicked.connect(self._toggle_keyboard_mode)

        btn_quit = QPushButton("Stop / Leave")
        btn_quit.setObjectName("danger")
        btn_quit.clicked.connect(self.close)

        for btn in (btn_calibrate, btn_pinch, btn_reset, btn_tutorial, self.btn_keyboard, btn_quit):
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

        kb_tip = QLabel(
            "Camera not working, or gestures not reliable for you? Press Ctrl+Shift+K "
            "to control the cursor with your keyboard instead."
        )
        kb_tip.setProperty("class", "tips")
        kb_tip.setWordWrap(True)
        layout.addWidget(kb_tip)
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

    # ── Keyboard cursor fallback ─────────────────────────────────────────
    def _toggle_keyboard_mode(self):
        self.keyboard_mode = not self.keyboard_mode
        self.btn_keyboard.setChecked(self.keyboard_mode)
        self.pipeline.set_cursor_paused(self.keyboard_mode)

        if self.keyboard_mode:
            self.dot_input.setProperty("class", "dot dotWarn")
            self.txt_input.setText("Keyboard")
            self.statusBar().showMessage(
                "Keyboard control on — arrows to move, Ctrl+Space to click, "
                "PgUp/PgDn to scroll, Esc to exit",
                5000,
            )
        else:
            self.dot_input.setProperty("class", "dot dotOn")
            self.txt_input.setText("Gesture")
            self.statusBar().showMessage("Keyboard control off — gestures back in control", 3000)
        self.dot_input.style().unpolish(self.dot_input)
        self.dot_input.style().polish(self.dot_input)

    def _kb_move(self, dx, dy, fast=False):
        if self.keyboard_mode:
            self.keyboard_cursor.move(dx, dy, fast=fast)

    def _kb_click(self):
        if self.keyboard_mode:
            self.keyboard_cursor.click()

    def _kb_scroll(self, direction):
        if self.keyboard_mode:
            self.keyboard_cursor.scroll(direction)

    def _kb_escape(self):
        if self.keyboard_mode:
            self._toggle_keyboard_mode()

    def _maybe_show_onboarding(self):
        if self.settings.value("onboarding/completed", False, type=bool):
            return
        self._show_onboarding()

    def _show_onboarding(self):
        dialog = OnboardingDialog(self)
        dialog.calibrate_requested.connect(self._on_calibrate_workspace)
        dialog.exec()
        if dialog.dont_show_again.isChecked():
            self.settings.setValue("onboarding/completed", True)

    # ── Pipeline signal handlers ─────────────────────────────────────────
    def _on_frame(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        image = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888).copy()
        pixmap = QPixmap.fromImage(image)
        self.camera_pane.set_frame(pixmap)
        if self.mini_window.isVisible():
            self.mini_window.set_frame(pixmap)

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
        self.txt_gesture.setText(meta[1] if meta else "—")
        self.camera_pane.set_gesture(status["gesture"])

    def _on_camera_error(self, message: str):
        self.statusBar().showMessage(f"Camera error: {message}", 0)

    # ── Lifecycle ─────────────────────────────────────────────────────────
    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.WindowStateChange and self.isMinimized():
            # Defer past the OS's own minimize animation, then swap in the
            # corner mini window instead of leaving the app parked on the
            # taskbar — tracking keeps running the whole time.
            QTimer.singleShot(0, self._enter_mini_mode)

    def _enter_mini_mode(self):
        self.setWindowState(self.windowState() & ~Qt.WindowMinimized)
        self.hide()
        self.mini_window.move_to_corner()
        self.mini_window.show()

    def _restore_from_mini(self):
        self.mini_window.hide()
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def closeEvent(self, event):
        self.mini_window.close()
        self.pipeline.stop()
        self.pipeline.wait(2000)
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE)
    # Without an explicit window icon, Qt/Windows falls back to a generic
    # default for the title bar and taskbar instead of the app's real icon.
    app.setWindowIcon(QIcon(str(_ASSETS_DIR / "aeropoint.ico")))
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
