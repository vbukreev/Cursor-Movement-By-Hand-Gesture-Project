# calibrator.py
import time
from settings import CALIB_INIT_MIN, CALIB_INIT_MAX

TRIM_FRACTION = 0.05  # ignore the extreme 5% of samples on each side as tracking jitter
EDGE_PADDING_FRACTION = 0.10  # pull the box in 10% per side so reaching the literal
                               # physical extreme of your sweep isn't required to hit
                               # the screen edge — comfortable movement already saturates


def _trimmed_bound(samples, fraction, pick_low):
    ordered = sorted(samples)
    trim = int(len(ordered) * fraction)
    if pick_low:
        return ordered[trim]
    return ordered[len(ordered) - 1 - trim]


class Calibrator:
    def __init__(self, collect_seconds=9.0):
        self.calibrated = False
        self.min = CALIB_INIT_MIN[:]
        self.max = CALIB_INIT_MAX[:]
        self.collecting = False
        self.t0 = 0.0
        self.dur = collect_seconds
        self._samples_x = []
        self._samples_y = []

    def start(self):
        self.calibrated = False
        self.min = [1.0, 1.0]
        self.max = [0.0, 0.0]
        self.collecting = True
        self.t0 = time.time()
        self._samples_x = []
        self._samples_y = []

    def reset(self):
        self.calibrated = False
        self.collecting = False
        self.min = CALIB_INIT_MIN[:]
        self.max = CALIB_INIT_MAX[:]
        self._samples_x = []
        self._samples_y = []

    def step(self, nx, ny):
        """Call while collecting; pass normalized fingertip."""
        if not self.collecting:
            return 0.0
        t = time.time() - self.t0
        if t < self.dur:
            self._samples_x.append(nx)
            self._samples_y.append(ny)
            return self.dur - t
        else:
            self.collecting = False
            self.calibrated = True
            if self._samples_x:
                raw_min = [
                    _trimmed_bound(self._samples_x, TRIM_FRACTION, pick_low=True),
                    _trimmed_bound(self._samples_y, TRIM_FRACTION, pick_low=True),
                ]
                raw_max = [
                    _trimmed_bound(self._samples_x, TRIM_FRACTION, pick_low=False),
                    _trimmed_bound(self._samples_y, TRIM_FRACTION, pick_low=False),
                ]
                self.min, self.max = _pad_inward(raw_min, raw_max, EDGE_PADDING_FRACTION)
            return 0.0


def _pad_inward(raw_min, raw_max, fraction):
    """Shrink [raw_min, raw_max] toward its center by `fraction` per side, so
    the mapped cursor range already reaches the screen edges before the hand
    reaches the literal extreme of what was recorded during calibration."""
    padded_min = []
    padded_max = []
    for lo, hi in zip(raw_min, raw_max):
        span = hi - lo
        padded_min.append(lo + span * fraction)
        padded_max.append(hi - span * fraction)
    return padded_min, padded_max
