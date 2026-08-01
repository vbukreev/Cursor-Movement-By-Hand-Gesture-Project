import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from calibrator import Calibrator


def test_calibration_trims_single_frame_tracking_glitches():
    """A couple of one-frame tracking glitches (hand briefly misread at a
    wild position) must not blow out the calibrated workspace range."""
    random.seed(0)
    calib = Calibrator(collect_seconds=0.05)
    calib.start()

    samples = [
        (0.3 + random.uniform(-0.05, 0.05), 0.3 + random.uniform(-0.05, 0.05))
        for _ in range(70)
    ]
    samples += [(0.98, 0.98), (0.01, 0.02)]  # glitch frames
    random.shuffle(samples)

    for nx, ny in samples:
        calib.step(nx, ny)

    time.sleep(0.06)
    calib.step(0.3, 0.3)  # final call past collect_seconds finalizes the bounds

    assert calib.calibrated
    assert calib.max[0] < 0.9 and calib.max[1] < 0.9
    assert calib.min[0] > 0.05 and calib.min[1] > 0.05


def test_calibration_pads_box_inward_so_comfortable_reach_hits_edges():
    """The mapped box should be smaller than the raw sweep, so the hand
    doesn't need to reach the literal physical extreme of calibration to
    saturate the cursor at the screen edge."""
    calib = Calibrator(collect_seconds=0.05)
    calib.start()

    for nx, ny in [(0.2, 0.2), (0.8, 0.8), (0.5, 0.5), (0.3, 0.7), (0.7, 0.3)]:
        calib.step(nx, ny)

    time.sleep(0.06)
    calib.step(0.5, 0.5)

    assert calib.calibrated
    # padded box sits strictly inside the raw [0.2, 0.8] sweep on every side
    assert calib.min[0] > 0.2 and calib.min[1] > 0.2
    assert calib.max[0] < 0.8 and calib.max[1] < 0.8


def test_calibration_with_single_sample_uses_it_as_both_bounds():
    calib = Calibrator(collect_seconds=0.05)
    calib.start()
    calib.step(0.5, 0.5)  # recorded — within the collect window

    time.sleep(0.06)
    calib.step(0.5, 0.5)  # past the window — finalizes using the one sample

    assert calib.calibrated
    assert calib.min == [0.5, 0.5]
    assert calib.max == [0.5, 0.5]
