import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from evaluate import evaluate  # noqa: E402


def test_deterministic():
    a = evaluate(1.234, {"body": "walking"}, seed=7)
    b = evaluate(1.234, {"body": "walking"}, seed=7)
    assert a == b


def test_framerate_independent():
    # Same t evaluated directly vs via 24fps and 60fps frame indices.
    t = 2.5
    assert evaluate(t, {"body": "idle"}) == evaluate(60 / 24, {"body": "idle"})
    assert evaluate(t, {"body": "idle"}) == evaluate(150 / 60, {"body": "idle"})


def test_state_axes_separate():
    out = evaluate(0.5, {"body": "idle", "expression": "smug"})
    assert out[0]["asset"].endswith("wajah-senyum")


def test_phoneme_beats_amplitude():
    out = evaluate(0.5, {"talking": True, "phoneme": "o", "amplitude": 0.9})
    assert out[0]["mouth"] == "o"


def test_amplitude_fallback():
    out = evaluate(0.5, {"talking": True, "amplitude": 0.0})
    assert out[0]["mouth"] == "closed"


def test_blink_irregular():
    blinks = [t / 100 for t in range(2000)
              if evaluate(t / 100, {"talking": True, "amplitude": 0.0},
                          seed=3)[0]["asset"].endswith("hook-blink")]
    assert blinks, "blink never fires"
    assert len(blinks) < 200, "blink too frequent"
