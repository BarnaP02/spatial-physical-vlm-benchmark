"""PILOT_01 – 1. lépés, B irány: jelenetek és itemek a 40 célból és a 10 PC-1 célból.

Összerakja az eddigi darabokat:
  b_targets.build_targets(), build_pc1_targets()  → a célok (kiegyensúlyozás)
  b_sampler.sample_object()                       → célonként egy tárgy (a check_object() ellenőrzésével)
majd célonként elkészíti a jeleneteket, a fizikai részleteket és az itemeket a helyes válaszokkal.

A B-ben minden item saját jelenetet kap (scene_id = item_id), mert minden item más képet mutat.
A panel-jelenet három kockalistát tartalmaz (Original, 1, 2); ebből a 2. lépés három külön
képet készít (GB1).

Fájlt nem ír: mindent visszaad, a fájlokat a közös főprogram írja ki (az A és a B irány együtt).
Terv: docs/PILOT_01_impl_plan_v1.md, 1b, 1d; GB1–GB4 (hallgató, 2026-10-22).
"""
from collections import Counter

from b_physics import mirror
from b_sampler import ROTATE, random_object, sample_object, shape_key
from b_targets import build_pc1_targets, build_targets, check_balance

SQUARE = [(c, r) for r in range(3) for c in range(3)]   # a PC-1 3×3-as négyzete (9 kocka)
MAX_TRIES = 100_000                                     # biztonsági korlát a PC-1 disztraktorhoz

# itemtípusonként a lehetséges válaszok (GB2; a kérdések szövege a questions.json-ban lesz)
OPTIONS = {
    "S":    ["1", "2"],
    "P":    ["stays", "falls"],
    "K":    ["stays", "falls"],
    "PC-2": ["1", "2"],
    "PC-1": ["1", "2"],
}
STAYS_FALLS = {"stable": "stays", "falls": "falls"}     # a check_object() státusza → válasz


def generate_b(rng):
    """A B irány teljes kimenete egy rng-ből (rögzített seed → ugyanaz a kimenet).

    Visszatérés: dict
        targets, pc1_targets – a célok (b_targets),
        scenes        – mit kell lerajzolni (→ scenes.jsonl),
        physics       – tárgyanként az eredeti és az elforgatott helyzet check_object()-je (→ physics.jsonl),
        items         – az itemek a helyes válasszal (→ items.jsonl),
        rejects       – elvetett tárgyak okonként, kockaszám szerint; a PC-1-é külön (→ manifest),
        answer_counts – helyes válaszok darabszáma itemtípusonként (→ manifest, ellenőrzés).
    """
    targets = build_targets(rng)
    pc1_targets = build_pc1_targets(rng)
    errors = check_balance(targets, pc1_targets)
    if errors:
        raise RuntimeError("A B kiosztás nem kiegyensúlyozott: " + "; ".join(errors))

    scenes, physics, items = [], [], []
    rejects = {n: {} for n in range(6, 11)}
    used = set()                                        # C2: (alak, forgatás) nem ismétlődik
    for t in targets:
        cells, rotated, original, result = sample_object(
            rng, t["n_cubes"], t["rotation"], t["outcome"], used, rejects[t["n_cubes"]])
        physics.append({"object_id": t["id"], "n_cubes": t["n_cubes"], "rotation": t["rotation"],
                        "cells": cells, "original": original, "rotated": result})
        new_scenes, new_items = object_scenes_and_items(t, cells, rotated)
        scenes.extend(new_scenes)
        items.extend(new_items)

    rejects["pc1"] = {}
    distractors = set()                                 # GB4: a 10 disztraktor mind különböző
    for t in pc1_targets:
        other = pc1_distractor(rng, distractors, rejects["pc1"])
        new_scene, new_item = pc1_scene_and_item(t, other)
        scenes.append(new_scene)
        items.append(new_item)

    answer_counts = Counter(f"{it['type']}={it['answer']}" for it in items)
    return {"targets": targets, "pc1_targets": pc1_targets, "scenes": scenes, "physics": physics,
            "items": items, "rejects": rejects, "answer_counts": dict(sorted(answer_counts.items()))}


def panels(correct, distractor, correct_panel):
    """A két válaszpanel: a helyes kép az correct_panel ("1"/"2") helyére kerül, a disztraktor a másikra."""
    if correct_panel == "1":
        return correct, distractor
    return distractor, correct


def object_scenes_and_items(t, cells, rotated):
    """Egy tárgy jelenetei és itemjei (GB1–GB3).

    t: a cél (b_targets); cells: az eredeti helyzet; rotated: a forgatás utáni helyzet.
      B-P:  asztalos kép az elforgatott tárgyról   → megáll vagy ledől?
      B-K:  asztalos kép az eredeti tárgyról       → ha elforgatnánk, megállna vagy ledőlne? (csak has_k)
      B-S:  panel, helyes = az elforgatott, disztraktor = az elforgatott tükörképe
      PC-2: panel, helyes = maga az eredeti, disztraktor = az eredeti tükörképe
    """
    bs_1, bs_2 = panels(rotated, mirror(rotated), t["bs_panel"])
    pc2_1, pc2_2 = panels(cells, mirror(cells), t["pc2_panel"])
    outcome = STAYS_FALLS[t["outcome"]]
    rot = t["rotation"]

    # típus: (jelenet, kérdéskulcs, helyes válasz)
    spec = {
        "S":    ({"kind": "panel", "original": cells, "panel_1": bs_1, "panel_2": bs_2},
                 f"B-S-{rot}", t["bs_panel"]),
        "P":    ({"kind": "object_table", "cells": rotated}, "B-P", outcome),
        "PC-2": ({"kind": "panel", "original": cells, "panel_1": pc2_1, "panel_2": pc2_2},
                 "B-PC-2", t["pc2_panel"]),
    }
    if t["has_k"]:
        spec["K"] = ({"kind": "object_table", "cells": cells}, f"B-K-{rot}", outcome)

    scenes, items = [], []
    for typ, (scene, question, answer) in spec.items():
        item_id = f"{t['id']}-{typ}"
        scenes.append({"scene_id": item_id, **scene})
        items.append(item(item_id, t["id"], typ, t["difficulty"], question, answer))
    return scenes, items


def has_2x2(cells):
    """Van-e a tárgyban tömör 2×2-es négyzet (egy kocka és a jobb, felső, jobb felső szomszédja)."""
    s = set(cells)
    return any({(c + 1, r), (c, r + 1), (c + 1, r + 1)} <= s for c, r in s)


def pc1_distractor(rng, distractors, rejects):
    """GB4: véletlenül növesztett 9 kockás alak, amely még nem volt, és nincs benne tömör 2×2-es
    négyzet (hallgató, 2026-10-23, (b)): így a négyzettől jól eltér, nem „majdnem négyzet”.
    (A 3×3-as négyzetben is van 2×2-es, így azt ez a szabály is kizárja.)"""
    for _ in range(MAX_TRIES):
        cells = random_object(rng, len(SQUARE))
        key = shape_key(cells)
        if has_2x2(cells):
            reason = "has_2x2"
        elif key in distractors:
            reason = "duplicate"
        else:
            distractors.add(key)
            return cells
        rejects[reason] = rejects.get(reason, 0) + 1
    raise RuntimeError(f"{MAX_TRIES} próba után sincs PC-1 disztraktor")


def pc1_scene_and_item(t, other):
    """Egy PC-1 item: Original = a négyzet; helyes = a négyzet elforgatva (ugyanaz); disztraktor = other."""
    p1, p2 = panels(ROTATE[t["rotation"]](SQUARE), other, t["panel"])
    item_id = f"{t['id']}-PC-1"
    scene = {"scene_id": item_id, "kind": "panel", "original": SQUARE, "panel_1": p1, "panel_2": p2}
    return scene, item(item_id, t["id"], "PC-1", None, f"B-PC-1-{t['rotation']}", t["panel"])


def item(item_id, group, typ, difficulty, question, answer):
    """Egy item rekord (ugyanazok a mezők, mint az A-nál)."""
    return {
        "item_id": item_id,
        "scene_id": item_id,          # a B-ben minden itemnek saját jelenete van
        "group": group,               # az egy tárgyhoz tartozó itemek (elemzésben együtt)
        "direction": "B",             # a kutatási irány (A/B)
        "type": typ,
        "difficulty": difficulty,     # a PC-1-nél None: a 40 tárgytól független
        "question": question,         # kulcs a questions.json-ba
        "options": OPTIONS[typ],
        "answer": answer,
    }
