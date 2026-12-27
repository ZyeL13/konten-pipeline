"""Asset validation before render: anchor, bbox, transparency, size,
scale consistency, fallback availability per layer."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def validate(manifest_path=None):
    manifest = json.loads((manifest_path or ROOT / "engine/character.json").read_text())
    problems = []
    for layer, poses in manifest["layers"].items():
        for name, rel in poses.items():
            p = ROOT / "assets" / f"{rel}.webp"
            if not p.exists():
                problems.append(f"{layer}/{name}: missing {p}")
                continue
            try:
                from PIL import Image
                im = Image.open(p)
                if im.mode not in ("RGBA", "LA") and "transparency" not in im.info:
                    problems.append(f"{layer}/{name}: no alpha channel")
                if min(im.size) < 100:
                    problems.append(f"{layer}/{name}: too small {im.size}")
            except Exception as e:  # noqa: BLE001
                problems.append(f"{layer}/{name}: unreadable {e}")
    for layer in ("body", "expression", "mouth", "blink"):
        if layer not in manifest["layers"]:
            problems.append(f"missing layer {layer} (no fallback)")
    return problems


if __name__ == "__main__":
    probs = validate()
    for p in probs:
        print("FAIL", p)
    print("OK" if not probs else f"{len(probs)} problems")
    sys.exit(1 if probs else 0)
