# keyboard_control.py
import pyautogui
from settings import KEYBOARD_MOVE_STEP_FAST_PX, KEYBOARD_MOVE_STEP_PX, KEYBOARD_SCROLL_STEP


class KeyboardCursor:
    """Discrete keyboard-driven mouse control — an accessibility fallback for
    when hand-gesture tracking isn't available or reliable (camera failure,
    poor lighting, limited hand mobility, etc.). Moves the real OS cursor
    directly and independently of the gesture-tracking pipeline, so it keeps
    working even if the camera fails entirely.
    """

    def __init__(self):
        self.screen_w, self.screen_h = pyautogui.size()

    def move(self, dx_steps, dy_steps, fast=False):
        step = KEYBOARD_MOVE_STEP_FAST_PX if fast else KEYBOARD_MOVE_STEP_PX
        x, y = pyautogui.position()
        nx = max(0, min(self.screen_w - 1, x + dx_steps * step))
        ny = max(0, min(self.screen_h - 1, y + dy_steps * step))
        pyautogui.moveTo(nx, ny, _pause=False)

    def click(self):
        pyautogui.click()

    def scroll(self, direction):
        pyautogui.scroll(direction * KEYBOARD_SCROLL_STEP)
