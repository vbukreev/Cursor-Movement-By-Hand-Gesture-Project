import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from calibrator import Calibrator
from cursor_mapping import apply_response_curve, map_landmark_to_screen, normalized_to_screen


def test_response_curve_preserves_center_and_edges():
    assert apply_response_curve(0.0) == 0.0
    assert apply_response_curve(0.5) == 0.5
    assert apply_response_curve(1.0) == 1.0


def test_response_curve_reduces_small_center_movement():
    linear = 0.6
    curved = apply_response_curve(linear, curve=1.35)

    assert 0.5 < curved < linear


def test_normalized_to_screen_applies_edge_margin():
    assert normalized_to_screen(0, 0, 100, 80, edge_margin_px=4) == (4, 4)
    assert normalized_to_screen(1, 1, 100, 80, edge_margin_px=4) == (95, 75)


def test_out_of_frame_landmark_stays_within_screen_bounds():
    """A landmark reported outside [0,1] (bad tracking frame) must not
    produce a cursor position outside the screen."""
    calib = Calibrator()
    calib.calibrated = True
    calib.min = [0.2, 0.2]
    calib.max = [0.8, 0.8]

    x, y = map_landmark_to_screen(-5.0, 10.0, calib, 1920, 1080)

    assert 0 <= x <= 1919
    assert 0 <= y <= 1079


def test_degenerate_calibration_does_not_divide_by_zero():
    """Collapsed calibration corners (min == max) must not crash or produce
    an out-of-bounds cursor position."""
    calib = Calibrator()
    calib.calibrated = True
    calib.min = [0.5, 0.5]
    calib.max = [0.5, 0.5]

    x, y = map_landmark_to_screen(0.5, 0.5, calib, 1920, 1080)

    assert 0 <= x <= 1919
    assert 0 <= y <= 1079
