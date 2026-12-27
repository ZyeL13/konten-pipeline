"""Deterministic character animation evaluator.

Contract:
- No system clock reads. Time is an input.
- No unseeded randomness. Blink/idle variation derives from seed.
- Identical (t, inputs, seed) produce identical draw lists.
- Frame rate never affects evaluation; t is continuous seconds.
- State axes are separate: body / expression / mouth / blink / gesture.
  Combined states like idle_sarcastic_talking_pointing are forbidden.
"""
import math

BODY_POSES = {
    "idle": "berdiri", "walking": "jalan", "running": "lari",
    "sitting": "duduk-bosan", "crossing": "silang",
    "scratching": "garuk-kepala", "celebrating": "jempol",
    "disappointed": "duduk-capek", "turning": "samping",
}
EXPRESSIONS = {
    "neutral": "wajah-netral", "angry": "wajah-marah",
    "surprised": "wajah-kaget", "smug": "wajah-senyum",
    "tired": "wajah-capek", "sad": "wajah-tunduk",
}
MOUTH = {"closed": "hook-closed", "half": "hook-half",
         "wide": "hook-wide", "o": "hook-o"}
GESTURES = {  # bust poses; mouth set exists only for open_palm (hook)
    "open_palm": "hook", "pointing": "nunjuk", "explaining": "hook",
    "questioning": "skeptis", "shrugging": "hook", "annoyed": "tegas",
    "concluding": "jempol", "thinking": "mikir", "surprised": "kaget",
    "tired": "capek",
}
VISEME = {  # phoneme -> mouth shape; amplitude is fallback only
    "a": "wide", "e": "half", "i": "half", "o": "o", "u": "o",
    "m": "closed", "b": "closed", "p": "closed", "sil": "closed",
}


def _blink(t, seed):
    """Irregular blink: period varies deterministically with seed+cycle."""
    cycle = int(t // 2.7)
    frac = t - cycle * 2.7
    jitter = (((seed * 2654435761 + cycle * 40503) % 1000) + 1000) % 1000 / 1000.0
    start = 2.2 + jitter * 0.45
    return start <= frac <= start + 0.12


def evaluate(t, inputs=None, seed=1):
    """Return a draw list: [{asset, x, y, scale_y, rotation_deg, flip}]."""
    inp = inputs or {}
    body = inp.get("body", "idle")
    expr = inp.get("expression")
    gesture = inp.get("gesture")
    talking = bool(inp.get("talking"))
    phoneme = inp.get("phoneme")
    amplitude = float(inp.get("amplitude", 0.0))

    x = y = 0.0
    scale_y = 1.0
    rot = 0.0
    flip = False

    if body in ("walking", "running"):
        f = 9.0 if body == "running" else 6.0
        y -= abs(math.sin(t * f)) * (22 if body == "running" else 12)
        rot = math.degrees(0.03 * math.sin(t * f))
        x += math.sin(t * 0.55) * 190
        flip = math.cos(t * 0.55) < 0
        scale_y = 1 + 0.02 * math.sin(t * f * 2)
    elif body == "celebrating":
        y -= abs(math.sin(t * 5)) * 26
        rot = math.degrees(0.04 * math.sin(t * 5))
    elif body == "scratching":
        rot = math.degrees(0.03 * math.sin(t * 5))
        scale_y = 1 + 0.012 * math.sin(t * 2.2)
    else:  # idle-like: breathing, weight shift, head tilt
        scale_y = 1 + 0.012 * math.sin(t * 2.2) + 0.004 * math.sin(t * 3.71)
        x += 4 * math.sin(t * 0.9) + 1.6 * math.sin(t * 2.357)
        rot = math.degrees(0.01 * math.sin(t * 1.3) + 0.004 * math.sin(t * 3.403))

    gesture_name = inp.get("gesture")
    if gesture_name in GESTURES and not talking:
        # entry/hold/exit envelope, deterministic in t
        start = float(inp.get("gesture_start", 0.0))
        dur = float(inp.get("gesture_dur", 2.0))
        local = t - start
        entry = min(1.0, max(0.0, local / 0.25))
        exit_ = min(1.0, max(0.0, (dur - local) / 0.25))
        env = min(entry, exit_)
        ease = env * env * (3 - 2 * env)
        # gesture-specific procedural hold motion (head/shoulder approx)
        prof = {  # sway_amp, sway_freq, bob_amp, bob_freq, tilt
            "explaining": (5, 1.7, 4, 2.3, 0), "questioning": (3, 1.1, 2, 1.9, -2),
            "shrugging": (2, 2.6, 10, 2.6, 2.5), "pointing": (6, 2.1, 3, 2.9, 0),
            "annoyed": (1.5, 0.8, 1, 1.4, 0), "concluding": (3, 1.3, 5, 2.0, 0),
        }.get(gesture_name, (3, 1.3, 3, 2.0, 0))
        sway = prof[0] * math.sin(t * prof[1]) + 0.4 * prof[0] * math.sin(t * prof[1] * 2.618)
        bob = prof[2] * abs(math.sin(t * prof[3]))
        # Face comes from the gesture asset itself; no separate expression
        # label is emitted (a confused asset does not exist yet).
        item = {"asset": f"avatar-pack/{GESTURES[gesture_name]}",
                "x": x + sway * ease, "y": y - 14 * ease - bob * ease,
                "scale_y": scale_y, "rotation_deg": rot + prof[4] * ease,
                "flip": flip, "alpha": ease,
                "gesture_env": ease}
        if local < 0 or local > dur:
            return evaluate(t, {"body": "idle"}, seed=seed)
        prev = inp.get("prev_gesture")
        if prev in GESTURES and GESTURES[prev] != GESTURES[gesture_name] \
                and 0 <= local < 0.3:  # crossfade, old item keeps own transform
            k = local / 0.3
            old = evaluate(t, {"gesture": prev, "gesture_start": start - dur,
                               "gesture_dur": dur + 0.3}, seed=seed)[0]
            old = dict(old, alpha=1 - k, gesture_env=1 - k)
            return [old, dict(item, alpha=k)]
        return [item]
    if talking:
        # Bust presenter pose with mouth set; phoneme wins, amplitude fallback.
        if phoneme in VISEME:
            mouth = VISEME[phoneme]
        elif amplitude < 0.04:
            mouth = "closed"
        elif amplitude < 0.14:
            mouth = "half"
        elif amplitude < 0.24:
            mouth = "half"
        else:
            mouth = "wide"
        asset = "hook-blink" if (_blink(t, seed) and mouth != "wide") else MOUTH[mouth]
        return [{"asset": f"avatar-pack/{asset}", "x": x, "y": y,
                 "scale_y": scale_y, "rotation_deg": rot, "flip": flip,
                 "mouth": mouth}]

    asset = BODY_POSES.get(body, "berdiri")
    if body == "turning" and int(t * 1.4) % 3 == 1:
        asset = "belakang"
    if gesture == "pointing":
        asset = "nunjuk-kamera"
        x += 8 * math.sin(t * 3)
    if expr in EXPRESSIONS and body == "idle":
        asset = EXPRESSIONS[expr]
    return [{"asset": f"sprite-pack/{asset}", "x": x, "y": y,
             "scale_y": scale_y, "rotation_deg": rot, "flip": flip}]
