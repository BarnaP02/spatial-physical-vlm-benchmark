"""PILOT_01 – 2. lépés: a panelek összerakása (P1–P3).

Futtatás (a pipeline/ mappából, a pilot/.venv Pythonjával, mert Pillow kell):
    python compose.py <render mappa>

A render.py által készített kis képekből (<scene_id>_original.png, _1.png, _2.png) egy képet rak össze:
balról jobbra Original, 1, 2, köztük vékony elválasztó, alattuk fehér feliratsáv. Kimenet ugyanabba
a mappába: <scene_id>.png és compose_manifest.json. Ha a compose_manifest.json már létezik, leáll.
Terv: docs/PILOT_01_impl_plan_v1.md, 2.4 (hallgató, 2026-10-24).
"""
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

TILE = 512                         # a kis képek mérete (R2)
GAP = 8                            # P1: elválasztó sáv a kis képek között
CAPTION_H = 64                     # P1: feliratsáv magassága
FONT = "/usr/share/fonts/liberation/LiberationSans-Bold.ttf"   # P2
FONT_SIZE = 36
PARTS = (("original", "Original"), ("1", "1"), ("2", "2"))   # fájlnév-utótag → felirat


def compose(folder, scene_id, font):
    """Egy panel összerakása; visszaadja a kimeneti fájl nevét."""
    width = 3 * TILE + 2 * GAP
    canvas = Image.new("RGB", (width, TILE + CAPTION_H), "white")
    draw = ImageDraw.Draw(canvas)
    for i, (suffix, label) in enumerate(PARTS):
        tile = Image.open(folder / f"{scene_id}_{suffix}.png").convert("RGB")
        if tile.size != (TILE, TILE):
            raise ValueError(f"{scene_id}_{suffix}.png mérete {tile.size}, nem {TILE}×{TILE}")
        left = i * (TILE + GAP)
        canvas.paste(tile, (left, 0))
        draw.text((left + TILE / 2, TILE + CAPTION_H / 2), label, fill="black", font=font, anchor="mm")
    name = f"{scene_id}.png"
    canvas.save(folder / name)
    return name


def main():
    folder = Path(sys.argv[1])
    if (folder / "compose_manifest.json").exists():
        sys.exit("Leállás: a panelek már össze vannak rakva (compose_manifest.json létezik).")
    font = ImageFont.truetype(FONT, FONT_SIZE)
    scene_ids = sorted(p.name[: -len("_original.png")] for p in folder.glob("*_original.png"))
    images = {}
    for sid in scene_ids:
        name = compose(folder, sid, font)
        images[name] = hashlib.sha256((folder / name).read_bytes()).hexdigest()
    manifest = {                                            # RS2
        "settings": {"tile": TILE, "gap": GAP, "caption_h": CAPTION_H, "font": FONT,
                     "font_size": FONT_SIZE, "labels": [label for _, label in PARTS]},
        "images": images,
    }
    (folder / "compose_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                                                  encoding="utf-8")
    print(f"Kész: {len(images)} panel")


if __name__ == "__main__":
    main()
