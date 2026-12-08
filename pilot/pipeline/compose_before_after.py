"""PILOT_02 – a dolgozat ábráihoz: a dőlés előtti és utáni kép egymás mellett, felirattal.

Futtatás (a pipeline/ mappából, a pilot/.venv Pythonjával, mert Pillow kell):
    python compose_before_after.py <render_after kimeneti mappa>
Bemenet: <mappa>/before/<scene_id>.png és <mappa>/after/<scene_id>.png.
Kimenet: <mappa>/pairs/<scene_id>.png és <mappa>/pair_manifest.json (ha létezik, leáll).
A compose.py mintájára (elválasztó sáv, fehér feliratsáv).
"""
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

GAP = 8
CAPTION_H = 64
FONT = "/usr/share/fonts/liberation/LiberationSans-Bold.ttf"
FONT_SIZE = 36
LABELS = ("előtte", "utána")       # a dolgozat nyelve; átírható


def compose_pair(folder, scene_id, font):
    """Egy pár összerakása; visszaadja a kimeneti fájl nevét."""
    tiles = [Image.open(folder / part / f"{scene_id}.png").convert("RGB") for part in ("before", "after")]
    if tiles[0].size != tiles[1].size:
        raise ValueError(f"{scene_id}: a két kép mérete eltér")
    w, h = tiles[0].size
    canvas = Image.new("RGB", (2 * w + GAP, h + CAPTION_H), "white")
    draw = ImageDraw.Draw(canvas)
    for i, (tile, label) in enumerate(zip(tiles, LABELS)):
        left = i * (w + GAP)
        canvas.paste(tile, (left, 0))
        draw.text((left + w / 2, h + CAPTION_H / 2), label, fill="black", font=font, anchor="mm")
    name = f"pairs/{scene_id}.png"
    canvas.save(folder / name)
    return name


def main():
    folder = Path(sys.argv[1])
    if (folder / "pair_manifest.json").exists():
        sys.exit("Leállás: a párok már össze vannak rakva (pair_manifest.json létezik).")
    font = ImageFont.truetype(FONT, FONT_SIZE)
    ids = sorted(p.stem for p in (folder / "before").glob("*.png"))
    (folder / "pairs").mkdir()
    images = {}
    for sid in ids:
        name = compose_pair(folder, sid, font)
        images[name] = hashlib.sha256((folder / name).read_bytes()).hexdigest()
    manifest = {"settings": {"gap": GAP, "caption_h": CAPTION_H, "font": FONT, "font_size": FONT_SIZE,
                             "labels": list(LABELS)}, "images": images}
    (folder / "pair_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                                               encoding="utf-8")
    print(f"Kész: {len(images)} pár")


if __name__ == "__main__":
    main()
