import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

fake_pyautogui = MagicMock()
fake_pyautogui.size.return_value = (1920, 1080)
sys.modules["pyautogui"] = fake_pyautogui

from pipeline import TrackingPipeline  # noqa: E402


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
