# gestures.py
import math
from settings import PINCH_THRESH

def norm_dist(a, b):
    dx = a.x - b.x
    dy = a.y - b.y
    return math.hypot(dx, dy)

def pinch(lm, hands, threshold=PINCH_THRESH):
    idx_tip = lm[hands.INDEX_FINGER_TIP]
    thm_tip = lm[hands.THUMB_TIP]
    return norm_dist(idx_tip, thm_tip) < threshold

def fingers_up(lm, hands):
    idx_tip = lm[hands.INDEX_FINGER_TIP]
    idx_pip = lm[hands.INDEX_FINGER_PIP]
    mid_tip = lm[hands.MIDDLE_FINGER_TIP]
    mid_pip = lm[hands.MIDDLE_FINGER_PIP]
    index_up  = idx_tip.y < idx_pip.y
    middle_up = mid_tip.y < mid_pip.y
    return index_up, middle_up

def scroll_mode(lm, hands, threshold=PINCH_THRESH):
    idx_up, mid_up = fingers_up(lm, hands)
    thm_tip = lm[hands.THUMB_TIP]
    idx_tip = lm[hands.INDEX_FINGER_TIP]
    return idx_up and mid_up and (norm_dist(thm_tip, idx_tip) > threshold * 1.2)

def compute_pinch_threshold(open_samples, pinch_samples, fallback=PINCH_THRESH):
    """Combine open-hand and pinched-hand thumb-index distance samples into a
    click threshold. Uses the median of the open-hand samples and the 10th
    percentile of the pinch samples rather than a raw mean/min, so a single
    jittery tracking frame during calibration can't skew the threshold.
    """
    if not open_samples or not pinch_samples:
        return fallback
    open_sorted = sorted(open_samples)
    pinch_sorted = sorted(pinch_samples)
    open_median = open_sorted[len(open_sorted) // 2]
    pinch_p10 = pinch_sorted[max(0, int(len(pinch_sorted) * 0.1))]
    return (open_median + pinch_p10) / 2.0
