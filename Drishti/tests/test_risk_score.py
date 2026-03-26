"""
Unit tests for the Risk Score computation in detect_density_alert.py
Run from the PBL project root with:  python -m pytest test_risk_score.py -v
"""
import sys
import os
import types

# ---------------------------------------------------------------------------
# Stub out modules that require hardware / network / Windows APIs
# so the pure-logic functions can be imported in any environment.
# ---------------------------------------------------------------------------

def _stub(name):
    m = types.ModuleType(name)
    sys.modules[name] = m
    return m

# winsound — Windows sound API (not available everywhere)
ws = _stub('winsound')
ws.Beep = lambda freq, dur: None  # type: ignore

# Firebase / background sync stubs (avoids firebase_admin import chain)
_fb = _stub('firebase_alert_sender')
_fb.FirebaseAlertSender = None  # type: ignore

for _pkg in ('src', 'src.features'):
    if _pkg not in sys.modules:
        sys.modules[_pkg] = types.ModuleType(_pkg)
_stub('src.features.firebase_alert_sender').FirebaseAlertSender = None  # type: ignore

_stub('background_sync_service').start_background_sync = lambda: None  # type: ignore
_stub('background_sync_service').stop_background_sync  = lambda: None  # type: ignore

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src', 'features'))


# We test the pure-logic functions only — no camera/YOLO/windows needed
from detect_density_alert import (
    compute_risk_score,
    compute_zone_pressure,
    ScoreSmoother,
    SustainCounter,
    YELLOW_SCORE, ORANGE_SCORE, RED_SCORE,
    YELLOW_SUSTAIN_FRAMES, ORANGE_SUSTAIN_FRAMES, RED_SUSTAIN_FRAMES,
)


# ---------------------------------------------------------------------------
# compute_risk_score
# ---------------------------------------------------------------------------

def test_risk_score_zero():
    """All signals at minimum → risk score should be 0."""
    score = compute_risk_score(
        density_norm=0.0, coherence=1.0,
        flow_surge_norm=0.0, pressure_norm=0.0)
    assert score == 0.0, f"Expected 0, got {score}"


def test_risk_score_max():
    """All signals at maximum → risk score should be near 100."""
    score = compute_risk_score(
        density_norm=1.0, coherence=0.0,   # chaos = 1.0
        flow_surge_norm=1.0, pressure_norm=1.0)
    assert score >= 95, f"Expected ≥95, got {score}"


def test_risk_score_weights():
    """Density alone at 1.0 → score should equal W_DENSITY (35)."""
    from detect_density_alert import W_DENSITY
    score = compute_risk_score(
        density_norm=1.0, coherence=1.0,   # no chaos
        flow_surge_norm=0.0, pressure_norm=0.0)
    assert abs(score - W_DENSITY) < 1e-6, f"Expected {W_DENSITY}, got {score}"


def test_risk_score_partial():
    """Mixed signals → score between 0 and 100."""
    score = compute_risk_score(
        density_norm=0.5, coherence=0.5,
        flow_surge_norm=0.3, pressure_norm=0.2)
    assert 0 <= score <= 100, f"Out of range: {score}"


# ---------------------------------------------------------------------------
# compute_zone_pressure
# ---------------------------------------------------------------------------

def test_pressure_no_people():
    pressure = compute_zone_pressure([], roi_w=400, roi_h=300)
    assert pressure == 0.0


def test_pressure_crowd_in_one_zone():
    """Pile 5 people in the same zone → ≥ 1 crowded zone."""
    boxes = [(5, 5, 40, 80)] * 5   # all same zone (top-left)
    pressure = compute_zone_pressure(boxes, roi_w=400, roi_h=300)
    assert pressure > 0.0, "Expected non-zero pressure"


def test_pressure_max():
    """Fill every zone with enough people → pressure = 1.0."""
    from detect_density_alert import ZONE_SIZE_PX, PRESSURE_CROWDED_PPL
    roi_w, roi_h = 300, 300
    boxes = []
    # Place PRESSURE_CROWDED_PPL people in each zone centre
    for gy in range(0, roi_h, ZONE_SIZE_PX):
        for gx in range(0, roi_w, ZONE_SIZE_PX):
            cx = gx + ZONE_SIZE_PX // 2
            cy = gy + ZONE_SIZE_PX // 2
            for _ in range(PRESSURE_CROWDED_PPL):
                boxes.append((cx - 10, cy - 20, cx + 10, cy + 20))
    pressure = compute_zone_pressure(boxes, roi_w=roi_w, roi_h=roi_h)
    assert pressure == 1.0, f"Expected 1.0, got {pressure}"


# ---------------------------------------------------------------------------
# ScoreSmoother
# ---------------------------------------------------------------------------

def test_smoother_starts_at_zero():
    s = ScoreSmoother()
    assert s.value == 0.0


def test_smoother_converges():
    """After many identical inputs the smoother should approach that value."""
    s = ScoreSmoother(alpha=0.3)
    for _ in range(100):
        s.update(80.0)
    assert abs(s.value - 80.0) < 0.01, f"Smoother did not converge: {s.value}"


# ---------------------------------------------------------------------------
# SustainCounter
# ---------------------------------------------------------------------------

def test_yellow_not_triggered_below_threshold():
    counter = SustainCounter(YELLOW_SCORE, YELLOW_SUSTAIN_FRAMES)
    for _ in range(YELLOW_SUSTAIN_FRAMES * 2):
        fired = counter.update(YELLOW_SCORE - 1)
    assert not fired, "Should NOT fire below threshold"


def test_yellow_triggers_after_sustain():
    counter = SustainCounter(YELLOW_SCORE, YELLOW_SUSTAIN_FRAMES)
    fired   = False
    for _ in range(YELLOW_SUSTAIN_FRAMES):
        fired = counter.update(YELLOW_SCORE + 1)
    assert fired, "Should fire after sustaining above threshold"


def test_counter_resets_on_drop():
    counter = SustainCounter(RED_SCORE, RED_SUSTAIN_FRAMES)
    for _ in range(RED_SUSTAIN_FRAMES - 1):
        counter.update(RED_SCORE + 5)
    # Drop below threshold — counter should reset
    counter.update(RED_SCORE - 1)
    # Now needs another full sustain window
    for i in range(RED_SUSTAIN_FRAMES - 1):
        fired = counter.update(RED_SCORE + 5)
    assert not fired, "Counter should have reset after drop"


if __name__ == "__main__":
    # Run manually without pytest
    tests = [fn for name, fn in sorted(globals().items())
             if name.startswith("test_")]
    passed = failed = 0
    for fn in tests:
        try:
            fn()
            print(f"  [PASS]  {fn.__name__}")
            passed += 1
        except Exception as e:
            print(f"  [FAIL]  {fn.__name__} -- {e}")
            failed += 1
    print(f"\n{passed} passed, {failed} failed")
    if failed:
        raise SystemExit(1)
