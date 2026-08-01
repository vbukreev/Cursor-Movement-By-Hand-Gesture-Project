import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from gestures import compute_pinch_threshold, norm_dist


class Point:
    def __init__(self, x, y):
        self.x = x
        self.y = y


def test_norm_dist_zero():
    a = Point(0, 0)
    b = Point(0, 0)
    assert norm_dist(a, b) == 0


def test_norm_dist_positive():
    a = Point(0, 0)
    b = Point(3, 4)
    assert norm_dist(a, b) == 5


def test_compute_pinch_threshold_falls_back_when_no_samples():
    assert compute_pinch_threshold([], [], fallback=0.055) == 0.055
    assert compute_pinch_threshold([0.2], [], fallback=0.055) == 0.055


def test_compute_pinch_threshold_ignores_single_jitter_frame():
    open_samples = [0.20, 0.21, 0.19, 0.22, 0.20]
    # one bogus near-zero frame mixed in with consistent pinch samples
    pinch_samples = [0.03, 0.031, 0.029, 0.001, 0.032]

    threshold = compute_pinch_threshold(open_samples, pinch_samples)

    # threshold should sit between the real pinch and open distances,
    # not get dragged down toward the single 0.001 outlier
    assert 0.05 < threshold < 0.15


def test_compute_pinch_threshold_lands_between_open_and_pinch_distance():
    open_samples = [0.25] * 10
    pinch_samples = [0.03] * 10

    threshold = compute_pinch_threshold(open_samples, pinch_samples)

    assert 0.03 < threshold < 0.25