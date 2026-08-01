import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

fake_pyautogui = MagicMock()
fake_pyautogui.size.return_value = (1920, 1080)
sys.modules["pyautogui"] = fake_pyautogui

import mediapipe as mp  # noqa: E402

from pipeline import TrackingPipeline  # noqa: E402

HL = mp.solutions.hands.HandLandmark


def make_landmarks(index_xy, thumb_xy):
    """21 fake landmarks (mediapipe hand model) with only the tips used by
    the pinch/pointing logic set to meaningful positions."""
    lm = [SimpleNamespace(x=0.5, y=0.9) for _ in range(21)]
    lm[HL.INDEX_FINGER_TIP] = SimpleNamespace(x=index_xy[0], y=index_xy[1])
    lm[HL.THUMB_TIP] = SimpleNamespace(x=thumb_xy[0], y=thumb_xy[1])
    return lm


class FakeResult:
    def __init__(self, lm):
        self.multi_hand_landmarks = [SimpleNamespace(landmark=lm)]


def test_cursor_freezes_while_pinch_is_held():
    """Once a pinch starts, the fingertip drifts as the thumb closes in —
    the cursor must stay put until the pinch releases, or clicks land off
    from where the user was actually pointing."""
    pipeline = TrackingPipeline()

    landmark_frames = [
        FakeResult(make_landmarks(index_xy=(0.30, 0.30), thumb_xy=(0.90, 0.90))),  # open hand, no pinch
        FakeResult(make_landmarks(index_xy=(0.32, 0.31), thumb_xy=(0.33, 0.30))),  # pinch starts, tip drifted
        FakeResult(make_landmarks(index_xy=(0.50, 0.50), thumb_xy=(0.51, 0.49))),  # still pinching, drifted further
    ]

    with patch("pipeline.open_camera", return_value=MagicMock()), \
            patch("pipeline.read_frame", side_effect=[object(), object(), object(), None]), \
            patch("pipeline.HandTracker") as FakeTrackerCls, \
            patch("pipeline.CursorController") as FakeControllerCls:
        FakeTrackerCls.return_value.process.side_effect = landmark_frames
        fake_controller = FakeControllerCls.return_value
        fake_controller.screen_w = 1920
        fake_controller.screen_h = 1080

        pipeline.run()

    # Only the first (open-hand, non-pinch) frame should have moved the cursor.
    assert fake_controller.move.call_count == 1
    # handle_pinch still runs every frame so click/release detection isn't affected.
    assert fake_controller.handle_pinch.call_count == 3


def test_cursor_stays_paused_while_keyboard_fallback_is_active():
    """set_cursor_paused(True) must suppress gesture-driven cursor movement,
    clicks, and scroll entirely — this is what keeps the keyboard cursor
    fallback and gesture control from fighting over the mouse."""
    pipeline = TrackingPipeline()
    pipeline.set_cursor_paused(True)

    landmark_frames = [
        FakeResult(make_landmarks(index_xy=(0.30, 0.30), thumb_xy=(0.90, 0.90))),  # open hand, no pinch
        FakeResult(make_landmarks(index_xy=(0.32, 0.31), thumb_xy=(0.33, 0.30))),  # pinch
    ]

    with patch("pipeline.open_camera", return_value=MagicMock()), \
            patch("pipeline.read_frame", side_effect=[object(), object(), None]), \
            patch("pipeline.HandTracker") as FakeTrackerCls, \
            patch("pipeline.CursorController") as FakeControllerCls:
        FakeTrackerCls.return_value.process.side_effect = landmark_frames
        fake_controller = FakeControllerCls.return_value
        fake_controller.screen_w = 1920
        fake_controller.screen_h = 1080

        pipeline.run()

    assert fake_controller.move.call_count == 0
    assert fake_controller.handle_pinch.call_count == 0
    assert fake_controller.handle_scroll.call_count == 0
    # pausing releases any stuck buttons/drag state immediately
    fake_controller.release_all.assert_called()


def test_camera_open_failure_emits_camera_error_without_crashing():
    pipeline = TrackingPipeline()
    errors = []
    pipeline.camera_error.connect(errors.append)

    with patch("pipeline.open_camera", side_effect=RuntimeError("Could not open any camera.")):
        pipeline.run()  # must return normally, not raise

    assert errors == ["Could not open any camera."]


def test_frame_loss_mid_session_emits_camera_error_and_releases_camera():
    pipeline = TrackingPipeline()
    errors = []
    pipeline.camera_error.connect(errors.append)

    fake_cap = MagicMock()

    with patch("pipeline.open_camera", return_value=fake_cap), \
            patch("pipeline.read_frame", return_value=None):
        pipeline.run()

    assert errors == ["Camera feed lost — check the camera connection."]
    fake_cap.release.assert_called_once()
