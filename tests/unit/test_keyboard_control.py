import sys
from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

if "pyautogui" not in sys.modules:
    _fake = MagicMock()
    _fake.size.return_value = (1920, 1080)
    sys.modules["pyautogui"] = _fake

import keyboard_control as keyboard_control_module  # noqa: E402
from keyboard_control import KeyboardCursor  # noqa: E402


def make_cursor(position=(500, 500)):
    keyboard_control_module.pyautogui.reset_mock()
    keyboard_control_module.pyautogui.size.return_value = (1920, 1080)
    keyboard_control_module.pyautogui.position.return_value = position
    return KeyboardCursor()


def test_move_steps_by_configured_pixel_amount():
    cursor = make_cursor()
    cursor.move(1, 0)
    keyboard_control_module.pyautogui.moveTo.assert_called_once_with(515, 500, _pause=False)


def test_move_fast_uses_larger_step():
    cursor = make_cursor()
    cursor.move(0, -1, fast=True)
    keyboard_control_module.pyautogui.moveTo.assert_called_once_with(500, 440, _pause=False)


def test_move_clamps_to_screen_bounds():
    cursor = make_cursor(position=(1919, 1079))
    cursor.move(1, 1)
    keyboard_control_module.pyautogui.moveTo.assert_called_once_with(1919, 1079, _pause=False)


def test_move_clamps_at_top_left_edge():
    cursor = make_cursor(position=(0, 0))
    cursor.move(-1, -1)
    keyboard_control_module.pyautogui.moveTo.assert_called_once_with(0, 0, _pause=False)


def test_click_delegates_to_pyautogui():
    cursor = make_cursor()
    cursor.click()
    keyboard_control_module.pyautogui.click.assert_called_once()


def test_scroll_up_is_positive_direction():
    cursor = make_cursor()
    cursor.scroll(1)
    keyboard_control_module.pyautogui.scroll.assert_called_once_with(3)


def test_scroll_down_is_negative_direction():
    cursor = make_cursor()
    cursor.scroll(-1)
    keyboard_control_module.pyautogui.scroll.assert_called_once_with(-3)
