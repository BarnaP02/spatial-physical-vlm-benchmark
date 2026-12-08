"""PILOT_01 – panelösszeállító a B-S itemekhez (mentális forgatás, panelválasztás).

A lánc 3. lépése:  make_items.py → render_scenes.py → compose_panels.py → run_models.py

A render_scenes.py által készített *_float képekből (lebegő tárgy, asztal nélkül)
egy háromrészes képet rak össze:  [Original | 1 | 2], mindegyik fölött felirattal.
Az, hogy az 1. vagy a 2. panel a helyes forgatás (a másik a tükörkép), a
scenes.jsonl panel-sorából jön (make_items.py döntötte el).

Futtatás (a renderelés után): python compose_panels.py ITEMS_DIR
A már meglévő panelképeket kihagyja.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

TILE, CAPTION, GAP = 512, 56, 12   # egy panel mérete, a felirat-sáv magassága, a panelek közti rés (px)


def main():
    """Végigmegy a scenes.jsonl "panel" sorain, és mindegyikhez összerakja a képet."""
    items = Path(sys.argv[1])
    images = items / "images"
    font = ImageFont.load_default(size=36)
    made = skipped = 0
    for line in (items / "scenes.jsonl").open():
        sc = json.loads(line)
        if sc["kind"] != "panel":
            continue
        out = images / f"{sc['panel_id']}.png"
        if out.exists():
            skipped += 1
            continue
        canvas = Image.new("RGB", (3 * TILE + 2 * GAP, TILE + CAPTION), (255, 255, 255))
        draw = ImageDraw.Draw(canvas)
        for i, key in enumerate(("original", "1", "2")):
            # sc[key] = annak a renderelt képnek a neve, amely ebbe a panelbe kerül
            tile = Image.open(images / f"{sc[key]}.png").convert("RGB").resize((TILE, TILE))
            x0 = i * (TILE + GAP)
            canvas.paste(tile, (x0, CAPTION))
            text = "Original" if key == "original" else key
            w = draw.textlength(text, font=font)
            draw.text((x0 + (TILE - w) / 2, 8), text, fill=(0, 0, 0), font=font)
        # fekete elválasztó vonal az "Original" panel után
        draw.rectangle([TILE + GAP // 2 - 2, 0, TILE + GAP // 2 + 2, TILE + CAPTION], fill=(0, 0, 0))
        canvas.save(out)
        made += 1
    print(f"PANELS_DONE made={made} skipped_existing={skipped}")


if __name__ == "__main__":
    main()
