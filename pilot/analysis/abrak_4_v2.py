"""PILOT_02 – a dolgozat 4.1–4.3. ábrája (v2, 2026-12-03: nagyobb felirat, a panelszámmal arányosan): meglévő képek egymás mellé, magyar felirattal.

Futtatás (a pilot/ mappából, a .venv Pythonjával, mert Pillow kell):
    .venv/bin/python analysis/abrak_4_v2.py <kimeneti mappa>
Bemenet:
    4.1: images/v3/A3-b1-02.png (könnyű, közeli bábu), A3-b1-25.png (nehéz, csalis, túloldali bábu),
         A3-b1-03.png (l3, közeli bábu)
    4.2: probe/after_v3_abra/before|after/A3-b1-08.png (l3, túloldali bábu; render_after.py, 2026-12-03)
    4.3: images/v3/A3-b1-02.png és A3-b1-02-t.png (csapdapár)
Kimenet: abra_4_1_uj.png, abra_4_2_uj.png, abra_4_3_uj.png és manifest.json (a bemenetek SHA-256-jával).
Ha a kimeneti mappa létezik, leáll. Új képet nem renderel, a meglévőket nem módosítja.
"""
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
GAP = 12
FONT = "/usr/share/fonts/liberation/LiberationSans-Regular.ttf"
FONT_SIZE = {2: 52, 3: 78}   # panelszám → betűméret (képpont); 14,5 cm szélesen kb. 3,5 mm

FIGURES = {
    "abra_4_1": [("images/v3/A3-b1-02.png", "könnyű"), ("images/v3/A3-b1-25.png", "nehéz (csalis)"),
                 ("images/v3/A3-b1-03.png", "l3")],
    "abra_4_2": [("probe/after_v3_abra/before/A3-b1-08.png", "előtte"),
                 ("probe/after_v3_abra/after/A3-b1-08.png", "utána (szimuláció)")],
    "abra_4_3": [("images/v3/A3-b1-02.png", "a torony felé néz"), ("images/v3/A3-b1-02-t.png", "háttal ül a toronynak")],
}


def sha256(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def compose(tiles):
    font = ImageFont.truetype(FONT, FONT_SIZE[len(tiles)])
    CAPTION_H = int(FONT_SIZE[len(tiles)] * 1.9)
    imgs = [Image.open(ROOT / p).convert("RGB") for p, _ in tiles]
    w, h = imgs[0].size
    if any(im.size != (w, h) for im in imgs):
        raise ValueError("eltérő képméret")
    canvas = Image.new("RGB", (len(imgs) * w + (len(imgs) - 1) * GAP, h + CAPTION_H), "white")
    draw = ImageDraw.Draw(canvas)
    for i, (im, (_, label)) in enumerate(zip(imgs, tiles)):
        left = i * (w + GAP)
        canvas.paste(im, (left, 0))
        draw.text((left + w / 2, h + CAPTION_H / 2), label, fill="black", font=font, anchor="mm")
    return canvas


def main():
    out = Path(sys.argv[1])
    if out.exists():
        sys.exit(f"létezik: {out}")
    out.mkdir(parents=True)
    manifest = {"script": Path(__file__).name, "script_sha256": sha256(Path(__file__)), "figures": {}}
    for name, tiles in FIGURES.items():
        compose(tiles).save(out / f"{name}_uj.png", dpi=(300, 300))
        manifest["figures"][name] = {"inputs": {p: sha256(ROOT / p) for p, _ in tiles},
                                     "labels": [l for _, l in tiles], "output_sha256": sha256(out / f"{name}_uj.png")}
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"kész: {out} ({len(FIGURES)} ábra)")


if __name__ == "__main__":
    main()
