"""PILOT_02 – a Blender-szimuláció (render_after.py) összevetése a statikai számolással.

Sima Python, Blender nélkül. Futtatás (a pipeline/ mappából):
    python3 compare_sim.py <items mappa> <render_after kimeneti mappa> [kimeneti fájlnév, alap: compare.json]
Az items mappában: scenes.jsonl és physics.jsonl; a physics rekordban "fallen" (fa-tornyok) vagy
"level" (régi hasábsor: a level. hasábtól felfelé esik le), és "direction".
Kimenet: táblázat a képernyőre és <kimenet>/<fájlnév> (ha létezik, leáll).

Két kategória (hallgató, 2026-11-22: „eltérésnél legyen (b)”):
  leesett   – az elfordulás > FALL_ANGLE fok, vagy a hasáb közepe > FALL_DROP-pal lejjebb került;
  megcsúszott – nem esett le, de az elmozdulás > SLIDE_DIST.
Egyezés = a leesett hasábok pontosan a statikai leeső rész, és az irány ugyanaz.
A megcsúszások külön oszlopban, az egyezést nem befolyásolják.
"""
import json
import sys
from pathlib import Path

FALL_ANGLE = 20.0     # fok
FALL_DROP = 0.1       # a közép süllyedése
SLIDE_DIST = 0.05     # ennél nagyobb elmozdulás leesés nélkül = megcsúszott


def classify(before, after):
    """(leesett, megcsúszott) hasábsorszámok. before, after: hasábonként [x, y, z, szög]."""
    fell, slid = [], []
    for i, (b, a) in enumerate(zip(before, after)):
        if abs(a[3] - b[3]) > FALL_ANGLE or b[2] - a[2] > FALL_DROP:
            fell.append(i)
        elif sum((p - q) ** 2 for p, q in zip(a[:3], b[:3])) ** 0.5 > SLIDE_DIST:
            slid.append(i)
    return fell, slid


def sim_direction(before, after, fallen):
    """A leeső rész iránya a szimulációban: a hasábjai átlagos x-elmozdulásának előjele (left / right);
    None, ha nincs leeső rész."""
    if not fallen:
        return None
    dx = sum(after[i][0] - before[i][0] for i in fallen) / len(fallen)
    return "left" if dx < 0 else "right"


def expected_fallen(phys, n_blocks):
    """A statikai leeső rész: "fallen", vagy régi hasábsornál a "level"-től felfelé."""
    if "fallen" in phys:
        return list(phys["fallen"])
    return list(range(phys["level"], n_blocks))


def compare(phys, sim, n_blocks):
    """Egyezik-e: a leesett hasábok = a statikai leeső rész, és az irány ugyanaz.
    Visszatérés: dict (scene_id, expected, fell, slid, extra, missing, direction, sim_direction, match)."""
    exp = expected_fallen(phys, n_blocks)
    fell, slid = classify(sim["before"], sim["after"])
    sdir = sim_direction(sim["before"], sim["after"], exp)
    extra = sorted(set(fell) - set(exp))
    missing = sorted(set(exp) - set(fell))
    return {"scene_id": sim["scene_id"], "expected": exp, "fell": fell, "slid": slid, "extra": extra,
            "missing": missing, "direction": phys["direction"], "sim_direction": sdir,
            "match": not extra and not missing and sdir == phys["direction"]}


def main():
    items, sim_dir = Path(sys.argv[1]), Path(sys.argv[2])
    out = sim_dir / (sys.argv[3] if len(sys.argv) > 3 else "compare.json")
    if out.exists():
        sys.exit(f"Leállás: a {out} már létezik.")
    load = lambda p: {r["scene_id"]: r for r in map(json.loads, open(p, encoding="utf-8")) if "scene_id" in r}
    scenes, physics, sims = load(items / "scenes.jsonl"), load(items / "physics.jsonl"), load(sim_dir / "sim_results.jsonl")
    rows = [compare(physics[sid], sims[sid], len(scenes[sid]["blocks"])) for sid in sorted(sims)]
    for r in rows:
        print(f"{r['scene_id']:10} {'EGYEZIK' if r['match'] else 'ELTÉR '}  várt {r['expected']} {r['direction']:5}"
              f"  leesett {r['fell']} {r['sim_direction']}  többlet {r['extra']} hiány {r['missing']}"
              f"  megcsúszott {r['slid']}")
    print(f"\negyezik: {sum(r['match'] for r in rows)}/{len(rows)}; megcsúszás {sum(bool(r['slid']) for r in rows)} toronyban")
    out.write_text(json.dumps({"settings": {"fall_angle": FALL_ANGLE, "fall_drop": FALL_DROP, "slide_dist": SLIDE_DIST},
                               "rows": rows}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
