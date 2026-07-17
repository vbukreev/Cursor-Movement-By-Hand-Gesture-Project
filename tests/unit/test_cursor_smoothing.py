import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from cursor_smoothing import CursorSmoother


def test_deadzone_ignores_tiny_jitter():
    smoother = CursorSmoother(deadzone_px=5)

    assert smoother.filter(100, 100) == (100, 100, True)
    assert smoother.filter(103, 102) == (100, 100, False)


def test_fast_movement_uses_higher_alpha_for_responsiveness():
    smoother = CursorSmoother(
        deadzone_px=0,
        slow_alpha=0.2,
        fast_alpha=0.8,
        fast_distance_px=100,
        jump_limit_px=500,
    )

    smoother.filter(0, 0)
    x, y, should_move = smoother.filter(100, 0)

    assert (x, y, should_move) == (80, 0, True)


def test_large_tracking_jump_is_limited_before_smoothing():
    smoother = CursorSmoother(
        deadzone_px=0,
        slow_alpha=1.0,
        fast_alpha=1.0,
        fast_distance_px=1,
        jump_limit_px=100,
    )

    smoother.filter(0, 0)
    x, y, should_move = smoother.filter(1000, 0)

    assert (x, y, should_move) == (100, 0, True)


def test_reset_accepts_next_position_immediately():
    smoother = CursorSmoother(deadzone_px=5)

    smoother.filter(10, 10)
    smoother.reset()

    assert smoother.filter(200, 150) == (200, 150, True)
