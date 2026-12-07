"""Inputs and prompt validation for variant 1."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BRIEF = (
    "editorial poster concept for a robotics festival, glowing mechanical arm silhouette, "
    "deep blue and amber palette, clean composition, no text, no logo, no people"
)
THEMES = (
    "industrial robotic arms on an assembly line",
    "a walking legged robot",
    "an underwater exploration drone",
    "a robot rover on the surface of Mars",
    "a robotic arm sorting parcels",
    "two small soccer robots competing",
)
STYLES = (
    "flat vector illustration", "industrial illustration", "3D render", "watercolor",
    "photography", "minimalism", "isometric illustration", "digital illustration",
)
COMPOSITIONS = ("centered", "negative space", "close-up", "isometric", "symmetrical", "wide shot")
COLORS = "black white gray red orange yellow green blue cyan purple pink amber".split()
AVOID = {"people", "text", "logo"}
SEEDS = range(101, 107)
WEIGHTS = (0.50, 0.20, 0.30)


def save_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check_prompts(objects):
    if not isinstance(objects, list) or len(objects) != 6:
        raise ValueError("Expected six JSON objects")
    keys = {"subject", "setting", "style", "lighting", "palette", "composition", "avoid"}
    for i, obj in enumerate(objects, 1):
        if not isinstance(obj, dict) or obj.keys() != keys:
            raise ValueError(f"Object {i}: expected seven fields")
        for field, lo, hi in (("subject", 3, 12), ("setting", 2, 12), ("lighting", 1, 6)):
            if not isinstance(obj[field], str) or not lo <= len(obj[field].split()) <= hi:
                raise ValueError(f"Object {i}: invalid {field}")
        if obj["style"] not in STYLES or obj["composition"] not in COMPOSITIONS:
            raise ValueError(f"Object {i}: style or composition")
        if not isinstance(obj["palette"], list) or not 1 <= len(obj["palette"]) <= 3:
            raise ValueError(f"Object {i}: invalid palette length")
        if any(color not in COLORS for color in obj["palette"]) or set(obj["palette"]) != {"blue", "amber"}:
            raise ValueError(f"Object {i}: palette conflicts with brief")
        if not isinstance(obj["avoid"], list) or len(obj["avoid"]) != 3 or set(obj["avoid"]) != AVOID:
            raise ValueError(f"Object {i}: incomplete restrictions")
        if "glowing mechanical arm silhouette" not in obj["subject"]:
            raise ValueError(f"Object {i}: missing the mechanical arm")


def prompts():
    objects = json.loads((ROOT / "assistant_answer.json").read_text(encoding="utf-8"))
    check_prompts(objects)
    assistant = []
    for obj in objects:
        colors = " and ".join(obj["palette"])
        avoid = ", ".join(f"no {term}" for term in obj["avoid"])
        assistant.append(
            f"{obj['subject']}, {obj['setting']}, {obj['style']}, {obj['lighting']}, "
            f"{colors} colors, {obj['composition']} composition, {avoid}"
        )
    return {"A": assistant, "B": [f"{theme}, {BRIEF}" for theme in THEMES]}


if __name__ == "__main__":
    save_json(ROOT / "prompts.json", prompts())
    print("Schema and brief: 6/6")
