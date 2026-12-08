"""PILOT_01 – 1. lépés, A irány: jelenetek és itemek a 40 célból.

Összerakja az eddigi darabokat:
  a_targets.build_targets()     → a 40 cél (kiegyensúlyozás)
  tower_sampler.sample_tower()  → célonként egy torony (a check_tower() ellenőrzésével)
majd célonként elkészíti a jelenetet, a fizikai részleteket és az itemeket a helyes válaszokkal.

Fájlt nem ír: mindent visszaad, a fájlokat a közös főprogram írja ki (az A és a B irány együtt).
Terv: docs/PILOT_01_impl_plan_v1.md, 1a, 1d; G1, G2 (hallgató, 2026-10-19).
"""
from collections import Counter

from a_targets import build_targets, check_balance, figure_side
from tower_sampler import sample_tower

BLOCK_COLORS = ("neutral_1", "neutral_2")   # G1: fix, semleges színek, alulról váltakozva; az RGB a 2. lépésben

# itemtípusonként a lehetséges válaszok (a kérdések szövege a questions.json-ban lesz)
OPTIONS = {
    "S":         ["left", "right"],
    "P":         ["left", "right"],
    "P-o":       ["red", "blue"],
    "PC-cube":   ["left", "right"],
    "PC-figure": ["toward", "away"],
    "K":         ["left", "right"],
}


def generate_a(rng):
    """Az A irány teljes kimenete egy rng-ből (rögzített seed → ugyanaz a kimenet).

    Visszatérés: dict
        targets       – a 40 cél (a_targets),
        scenes        – mit kell lerajzolni (→ scenes.jsonl),
        physics       – a címke számolásának részletei (→ physics.jsonl),
        items         – az itemek a helyes válasszal (→ items.jsonl),
        rejects       – elvetett tornyok okonként, hasábszám szerint (→ manifest),
        answer_counts – helyes válaszok darabszáma itemtípusonként (→ manifest, ellenőrzés).
    """
    targets = build_targets(rng)
    errors = check_balance(targets)
    if errors:
        raise RuntimeError("Az A kiosztás nem kiegyensúlyozott: " + "; ".join(errors))

    scenes, physics, items = [], [], []
    rejects = {2: {}, 3: {}, 4: {}}
    for t in targets:
        blocks, result = sample_tower(rng, t["n_blocks"], t["direction"], rejects[t["n_blocks"]])
        for i, b in enumerate(blocks):
            b["color"] = BLOCK_COLORS[i % 2]      # a szín a fizikát nem befolyásolja
        scenes.append({
            "scene_id": t["id"],
            "kind": "tower",
            "blocks": blocks,
            "red_side": t["red_side"],            # a kék kocka mindig a másik oldalon
            "figure_base": t["figure_base"],
            "figure_offset": t["figure_offset"],
        })
        physics.append({"scene_id": t["id"], **result})
        items.extend(make_items(t, result["direction"]))

    answer_counts = Counter(f"{it['type']}={it['answer']}" for it in items)
    return {"targets": targets, "scenes": scenes, "physics": physics, "items": items,
            "rejects": rejects, "answer_counts": dict(sorted(answer_counts.items()))}


def make_items(t, fall):
    """Egy torony itemjei a helyes válaszokkal (G2).

    t: a cél (a_targets); fall: a dőlés iránya a kamera szerint, a check_tower() eredményéből.
    A sample_tower() csak a célnak megfelelő irányú tornyot ad vissza, így fall == t["direction"].
    """
    base, red = t["figure_base"], t["red_side"]
    answers = {
        "S":         figure_side(red, base),               # a piros kocka oldala a bábu szerint
        "P":         fall,                                 # a dőlés iránya a kamera szerint
        "P-o":       "red" if fall == red else "blue",     # a piros vagy a kék kocka felé dől
        "PC-cube":   red,                                  # a piros kocka oldala a kamera szerint
        "PC-figure": "toward" if base == 180 else "away",  # a bábu a kamera felé néz-e
    }
    if t["has_k"]:
        answers["K"] = figure_side(fall, base)             # a dőlés iránya a bábu szerint

    return [{
        "item_id": f"{t['id']}-{typ}",
        "scene_id": t["id"],
        "group": t["id"],                 # az egy toronyhoz tartozó itemek (item-szintű elemzés)
        "direction": "A",                 # a kutatási irány (A/B), nem a dőlés iránya
        "type": typ,
        "difficulty": t["difficulty"],
        "question": f"A-{typ}",           # kulcs a questions.json-ba
        "options": OPTIONS[typ],
        "answer": ans,
    } for typ, ans in answers.items()]
