import sys
from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

if "pyautogui" not in sys.modules:
    _fake = MagicMock()
    _fake.size.return_value = (1920, 1080)
    sys.modules["pyautogui"] = _fake

import controller as controller_module  # noqa: E402
from controller import CursorController  # noqa: E402


def make_controller():
    # Reference the pyautogui object actually bound inside controller.py — whichever
    # test module imported it first in this session owns that binding (sys.modules
    # is process-global), so asserting against a separately-held mock is order-dependent.
    controller_module.pyautogui.reset_mock()
    controller_module.pyautogui.size.return_value = (1920, 1080)
    return CursorController()


def test_release_all_releases_stuck_button_and_clears_drag_state():
    controller = make_controller()
    controller.dragging = True

    controller.release_all()

    controller_module.pyautogui.mouseUp.assert_called_once()
    assert controller.dragging is False


def test_release_all_is_a_no_op_when_not_dragging():
    controller = make_controller()

    controller.release_all()

    controller_module.pyautogui.mouseUp.assert_not_called()


def test_move_clamps_coordinates_to_screen_bounds():
    controller = make_controller()

    x, y = controller.move(-500, 999999)

    assert 0 <= x <= controller.screen_w - 1
    assert 0 <= y <= controller.screen_h - 1
