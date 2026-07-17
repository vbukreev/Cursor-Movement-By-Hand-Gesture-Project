import math


def clamp(value, minimum, maximum):
    return max(minimum, min(maximum, value))


def apply_response_curve(value, curve=1.35):
    value = clamp(value, 0.0, 1.0)
    curve = max(1.0, curve)
    centered = (value - 0.5) * 2.0
    curved = math.copysign(abs(centered) ** curve, centered)
    return (curved + 1.0) / 2.0


def normalized_to_screen(rx, ry, screen_w, screen_h, curve=1.35, edge_margin_px=4):
    rx = apply_response_curve(rx, curve)
    ry = apply_response_curve(ry, curve)

    max_x = max(0, screen_w - 1)
    max_y = max(0, screen_h - 1)
    margin_x = min(edge_margin_px, max_x // 2)
    margin_y = min(edge_margin_px, max_y // 2)

    usable_w = max(1, max_x - margin_x * 2)
    usable_h = max(1, max_y - margin_y * 2)
    x = margin_x + rx * usable_w
    y = margin_y + ry * usable_h
    return int(round(x)), int(round(y))


def map_landmark_to_screen(nx, ny, calib, screen_w, screen_h, curve=1.35, edge_margin_px=4):
    if calib.calibrated:
        rx = (nx - calib.min[0]) / max(1e-6, calib.max[0] - calib.min[0])
        ry = (ny - calib.min[1]) / max(1e-6, calib.max[1] - calib.min[1])
    else:
        rx = nx
        ry = ny

    rx = clamp(rx, 0.0, 1.0)
    ry = clamp(ry, 0.0, 1.0)
    return normalized_to_screen(rx, ry, screen_w, screen_h, curve, edge_margin_px)
