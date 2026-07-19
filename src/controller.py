# controller.py
import pyautogui
import time
from cursor_smoothing import CursorSmoother
from settings import (
    CLICK_DEBOUNCE,
    CURSOR_DEADZONE_PX,
    CURSOR_FAST_ALPHA,
    CURSOR_FAST_DISTANCE_PX,
    CURSOR_JUMP_LIMIT_PX,
    CURSOR_SLOW_ALPHA,
    SCROLL_GAIN,
)

class CursorController:
    def __init__(self):
        self.screen_w, self.screen_h = pyautogui.size()  # Initialize screen width and height here
        self.dragging = False
        self.pinch_down = False
        self.pinch_t0 = 0.0
        self.last_click = 0.0
        self.last_scroll_y = None
        self.smoother = CursorSmoother(
            deadzone_px=CURSOR_DEADZONE_PX,
            slow_alpha=CURSOR_SLOW_ALPHA,
            fast_alpha=CURSOR_FAST_ALPHA,
            fast_distance_px=CURSOR_FAST_DISTANCE_PX,
            jump_limit_px=CURSOR_JUMP_LIMIT_PX,
        )

    def move(self, x, y):
        x = max(0, min(self.screen_w - 1, int(x)))
        y = max(0, min(self.screen_h - 1, int(y)))
        smooth_x, smooth_y, should_move = self.smoother.filter(x, y)
        if should_move:
            pyautogui.moveTo(smooth_x, smooth_y, _pause=False)
        return smooth_x, smooth_y

    def handle_pinch(self, is_pinch):
        now = time.time()
        if is_pinch and not self.pinch_down:
            self.pinch_down = True
            self.pinch_t0 = now
        elif not is_pinch and self.pinch_down:
            self.pinch_down = False
            if self.dragging:
                pyautogui.mouseUp()
                self.dragging = False
            else:
                if now - self.last_click > CLICK_DEBOUNCE:
                    pyautogui.click()
                    self.last_click = now

    def handle_scroll(self, in_scroll_mode, sy, gain=SCROLL_GAIN):
        if in_scroll_mode:
            if self.last_scroll_y is None:
                self.last_scroll_y = sy
            else:
                dy = sy - self.last_scroll_y
                if abs(dy) > 2:
                    pyautogui.scroll(int(-dy * (gain / 100.0)))
                self.last_scroll_y = sy
        else:
            self.last_scroll_y = None

    def release_all(self):
        if self.dragging:
            pyautogui.mouseUp()
            self.dragging = False
        self.smoother.reset()
