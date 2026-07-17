import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from cursor_mapping import apply_response_curve, normalized_to_screen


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
