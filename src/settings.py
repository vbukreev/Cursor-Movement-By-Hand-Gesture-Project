# settings.py
CAMERA_INDEX = 0  # default built-in webcam index
CAMERA_FALLBACK_INDICES = [0, 1, 2, 3]
MIN_DET_CONF = 0.6
MIN_TRK_CONF = 0.5

CURSOR_DEADZONE_PX = 3     # ignore tiny landmark jitter
CURSOR_SLOW_ALPHA = 0.28   # lower = smoother for small hand movement
CURSOR_FAST_ALPHA = 0.78   # higher = more responsive for fast hand movement
CURSOR_FAST_DISTANCE_PX = 140
CURSOR_JUMP_LIMIT_PX = 260 # max one-frame cursor step from unstable tracking
CURSOR_RESPONSE_CURVE = 1.35
SCREEN_EDGE_MARGIN_PX = 4
PINCH_THRESH = 0.055       # thumb-index distance (normalized)
SCROLL_GAIN = 180          # scroll speed
DRAG_HOLD_SECONDS = 0.3
CLICK_DEBOUNCE = 0.25

SHOW_FPS = True

# keyboard cursor fallback (accessibility: camera/gesture-independent input)
KEYBOARD_MOVE_STEP_PX = 15
KEYBOARD_MOVE_STEP_FAST_PX = 60
KEYBOARD_SCROLL_STEP = 3

# initial calibration bounding box (when not calibrated yet)
CALIB_INIT_MIN = [0.30, 0.30]
CALIB_INIT_MAX = [0.70, 0.70]
