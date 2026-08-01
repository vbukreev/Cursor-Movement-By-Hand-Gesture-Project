"""pipeline.py — background hand-tracking loop for the AeroPoint desktop app.

Runs camera capture, hand tracking, gesture recognition, and cursor control
on a worker thread and reports frames/status to the UI thread via Qt signals.
"""
import math
import queue
import threading
import time

import cv2
import mediapipe as mp
from PySide6.QtCore import QThread, Signal

from calibrator import Calibrator
from camera_stream import open_camera, read_frame
from controller import CursorController
from cursor_mapping import map_landmark_to_screen
from gestures import compute_pinch_threshold, pinch, scroll_mode
from hand_tracker import HandTracker
from settings import (
    CAMERA_INDEX,
    CURSOR_RESPONSE_CURVE,
    PINCH_THRESH,
    SCREEN_EDGE_MARGIN_PX,
)

CALIB_DURATION = 9.0          # seconds; must match Calibrator default
PINCH_CALIB_DURATION = 2.0    # seconds per phase (open hand, then pinch)


class TrackingPipeline(QThread):
    """Camera + hand-tracking loop that runs off the UI thread."""

    frame_ready = Signal(object)   # BGR numpy frame
    status_changed = Signal(dict)
    camera_error = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._cmd_queue: queue.Queue = queue.Queue()
        self._running = True

        self._pinch_lock = threading.Lock()
        self._pinch_calib = {
            "active": False,
            "phase": "none",        # "none" | "open" | "pinch" | "done"
            "phase_start": 0.0,
            "open_samples": [],
            "pinch_samples": [],
            "threshold": PINCH_THRESH,
        }

    # ── Commands (UI thread → pipeline thread) ──────────────────────────────
    def calibrate_workspace(self):
        self._cmd_queue.put("calibrate")

    def reset_calibration(self):
        self._cmd_queue.put("reset")

    def calibrate_pinch(self):
        with self._pinch_lock:
            self._pinch_calib.update({
                "active": True,
                "phase": "open",
                "phase_start": time.time(),
                "open_samples": [],
                "pinch_samples": [],
            })

    def set_cursor_paused(self, paused: bool):
        """Pause/resume gesture-driven cursor movement, click, and scroll —
        used while the keyboard cursor fallback is active so the two input
        methods don't fight over the mouse. Hand tracking keeps running
        underneath so the UI still shows live detection feedback.
        """
        self._cmd_queue.put(("cursor_paused", paused))

    def stop(self):
        self._running = False
        self._cmd_queue.put("quit")

    # ── Worker loop ──────────────────────────────────────────────────────────
    def run(self):
        try:
            cap = open_camera(CAMERA_INDEX)
        except RuntimeError as exc:
            self.camera_error.emit(str(exc))
            return

        tracker = HandTracker(max_num_hands=1)
        controller = CursorController()
        calib = Calibrator(collect_seconds=CALIB_DURATION)

        t0 = time.time()
        fps = 0.0
        cursor_paused = False

        while self._running:
            try:
                while True:
                    cmd = self._cmd_queue.get_nowait()
                    if cmd == "calibrate":
                        calib.start()
                    elif cmd == "reset":
                        calib.reset()
                    elif cmd == "quit":
                        controller.release_all()
                        cap.release()
                        return
                    elif isinstance(cmd, tuple) and cmd[0] == "cursor_paused":
                        cursor_paused = cmd[1]
                        if cursor_paused:
                            controller.release_all()
            except queue.Empty:
                pass

            frame = read_frame(cap)
            if frame is None:
                self.camera_error.emit("Camera feed lost — check the camera connection.")
                break

            result = tracker.process(frame)
            gesture = "none"
            hand_detected = bool(result.multi_hand_landmarks)
            calib_remaining = 0.0

            if result.multi_hand_landmarks:
                lm = result.multi_hand_landmarks[0].landmark
                idx_tip = lm[mp.solutions.hands.HandLandmark.INDEX_FINGER_TIP]
                thm_tip = lm[mp.solutions.hands.HandLandmark.THUMB_TIP]

                if calib.collecting:
                    calib_remaining = calib.step(idx_tip.x, idx_tip.y)

                tx, ty = map_landmark_to_screen(
                    idx_tip.x, idx_tip.y, calib,
                    controller.screen_w, controller.screen_h,
                    CURSOR_RESPONSE_CURVE, SCREEN_EDGE_MARGIN_PX,
                )

                dist = math.hypot(idx_tip.x - thm_tip.x, idx_tip.y - thm_tip.y)
                with self._pinch_lock:
                    pc = self._pinch_calib
                    if pc["active"]:
                        now_pc = time.time()
                        elapsed = now_pc - pc["phase_start"]
                        if pc["phase"] == "open":
                            pc["open_samples"].append(dist)
                            if elapsed >= PINCH_CALIB_DURATION:
                                pc["phase"] = "pinch"
                                pc["phase_start"] = now_pc
                                pc["pinch_samples"] = []
                        elif pc["phase"] == "pinch":
                            pc["pinch_samples"].append(dist)
                            if elapsed >= PINCH_CALIB_DURATION:
                                pc["threshold"] = compute_pinch_threshold(
                                    pc["open_samples"], pc["pinch_samples"], fallback=PINCH_THRESH
                                )
                                pc["active"] = False
                                pc["phase"] = "done"
                    current_thresh = pc["threshold"]
                    pc_active = pc["active"]
                    pc_phase = pc["phase"]
                    pc_remaining = (
                        max(0.0, PINCH_CALIB_DURATION - (time.time() - pc["phase_start"]))
                        if pc_active else 0.0
                    )

                is_pinch_g = pinch(lm, mp.solutions.hands.HandLandmark, threshold=current_thresh)
                in_scroll_g = scroll_mode(lm, mp.solutions.hands.HandLandmark, threshold=current_thresh)

                if is_pinch_g:
                    gesture = "pinch"
                elif in_scroll_g:
                    gesture = "scroll"

                if not cursor_paused:
                    if not is_pinch_g:
                        # Freeze the cursor the instant a pinch starts: the index
                        # fingertip drifts slightly as the thumb closes in, and
                        # letting that drift move the cursor mid-click is what
                        # was causing clicks to land off-target.
                        controller.move(tx, ty)
                    controller.handle_pinch(is_pinch_g)
                    controller.handle_scroll(in_scroll_g, ty)

                HandTracker.draw(frame, result)

                if calib.calibrated:
                    x1 = int(calib.min[0] * frame.shape[1])
                    y1 = int(calib.min[1] * frame.shape[0])
                    x2 = int(calib.max[0] * frame.shape[1])
                    y2 = int(calib.max[1] * frame.shape[0])
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 230, 140), 2)
            else:
                controller.release_all()
                with self._pinch_lock:
                    pc_active = self._pinch_calib["active"]
                    pc_phase = self._pinch_calib["phase"]
                    pc_remaining = 0.0
                    current_thresh = self._pinch_calib["threshold"]

            t = time.time()
            fps = 0.9 * fps + 0.1 * (1.0 / max(1e-6, t - t0))
            t0 = t

            self.frame_ready.emit(frame)
            self.status_changed.emit({
                "fps": fps,
                "calibrating": calib.collecting,
                "calibrated": calib.calibrated,
                "calib_remaining": calib_remaining,
                "gesture": gesture,
                "hand_detected": hand_detected,
                "pinch_calibrating": pc_active,
                "pinch_calib_phase": pc_phase,
                "pinch_calib_remaining": pc_remaining,
                "pinch_thresh": current_thresh,
            })

        controller.release_all()
        cap.release()
