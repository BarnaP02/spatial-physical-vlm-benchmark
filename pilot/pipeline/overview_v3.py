"""PILOT_02 – áttekintő oldal a végső teszt ingeranyagáról (egy helyi HTML fájl), az overview.py mintájára.

Futtatás (a pipeline/ mappából):
    python3 overview_v3.py [kimenet, alap: ../checks/overview_v3.html]

Tartalom (a végső futás bemenetei):
  - A irány: items/v3 + images/v3. Jelenetenként egy kártya: kép, jelenet- és fizikai adatok, a szimuláció
    (súrlódásonként), az itemek kérdése (teljes szöveggel, questions_v3) és helyes válasza, a pár / csapdapár.
    A csapdakör elfordított bábus jelenetei (-t) saját kártyát kapnak.
  - B irány és PC-1: items/v2 + images/v1 + checks/v1, változatlanul (a végső futás innen vette őket).
Az oldal kinézete, a csere-jelölés és az exportálás az overview.py-ból jön (nem módosítjuk). A képekre relatív
úttal hivatkozik, ezért a HTML-t a helyén kell megnyitni. Ha a kimenet létezik, leáll. A mérésnek nem része.
Terv: hallgató, 2026-11-27 („megírhatod így”).
"""
import json
import os
import sys
from pathlib import Path

from overview import PAGE, card, esc, fmt, figure, object_physics, png_size, read_jsonl

HERE = Path(__file__).parent
PILOT = HERE.parent
A_ITEMS, A_IMAGES = PILOT / "items/v3", PILOT / "images/v3"
B_ITEMS, B_IMAGES, B_CHECKS = PILOT / "items/v2", PILOT / "images/v1", PILOT / "checks/v1"
DEFAULT_OUT = PILOT / "checks/overview_v3.html"
LEVELS = ("easy", "hard", "l3")
FILTERS = [("all", "mind"), ("easy", "A easy"), ("hard", "A hard"), ("l3", "A l3"), ("trap", "csapdakör"),
           ("B", "B tárgyak"), ("PC1", "PC-1"), ("flag", "csak jelzés/hiba"), ("marked", "csak megjelölt")]


def answers_table(items, questions):
    """Az itemek kérdéskulcsa (pl. A-S-trap, B-S-cw), helyes válasza és teljes kérdésszövege (az alt szöveg a címben, egérrel látható)."""
    rows = "".join(
        f"<tr><td>{esc(it['question'])}</td>"
        f"<td><b>{esc(it['answer'])}</b></td>"
        f"<td class=dim title=\"alt: {esc(questions[it['question']]['alt'])}\">"
        f"{esc(questions[it['question']]['main'])}</td></tr>" for it in items)
    return f"<table class=ans><tr><th>típus</th><th>válasz</th><th>kérdés</th></tr>{rows}</table>"


def tower_info(sc, ph, pair_links):
    """Jelenet- és fizikai adatok egy A toronyhoz (a v3 physics.jsonl static mezőjéből)."""
    st = ph["static"]
    unstable = next(lv for lv in st["levels"] if lv["status"] == "unstable")
    tricky = {True: " · csalis", False: " · nem csalis"}.get(sc.get("tricky"), "")
    fall = f" · leesés helye: {esc(st['fall'])}" if "fall" in st else ""
    return (f"{len(sc['blocks'])} hasáb{tricky} · instabil szint {st['level']} · margó {fmt(unstable['margin'])} · "
            f"dőlés <b>{esc(ph['direction'])}</b>{fall}<br>csali szintek: {esc(st['decoys'] or '–')} · "
            f"piros kocka: {esc(sc['red_side'])} · bábu {sc['figure_base']}° {sc['figure_offset']:+.1f}°, "
            f"{'<b>elfordítva</b> (away)' if sc.get('figure_facing') == 'away' else 'a torony felé néz'}"
            f"{pair_links}")


def tower_sim(ph):
    """A szimuláció súrlódásonként, a v1-es fokozatok mintájára: hiba, ha a dőlés iránya eltér a címkétől;
    jelzés, ha a kiválasztás okot (reasons) jegyzett fel; különben ok."""
    fr = ph["sim"]["frictions"]
    bad = any(f["onset"]["direction"] != ph["direction"] for f in fr.values())
    grade = "hiba" if bad else "jelzés" if ph["sim"]["reasons"] else "ok"
    parts = [f"µ {mu}: {esc(f['onset']['direction'])}, leesett {esc(f['fell'])}"
             f"{', csúszott ' + esc(f['slid']) if f['slid'] else ''}" for mu, f in sorted(fr.items())]
    reasons = f" – {esc('; '.join(ph['sim']['reasons']))}" if ph["sim"]["reasons"] else ""
    return grade, f"<div class='sim g-{grade}'>szimuláció: <b>{grade}</b>{reasons}<br>{' · '.join(parts)}</div>"


EMPTY_TABLE = "<table class=ans><tr><th>típus</th><th>válasz</th><th>kérdés</th></tr></table>"
NO_SIM = "<div class='sim dim'>nincs szimuláció</div>"


def card_v3(group, section, tag, figures, info, sims, grade=None):
    """Az overview.card() kártyája; az ő (kulcsos) kérdéstáblája helyett a miénk az info-ban van, ezért az üres
    táblát kivesszük. A toronynál a szimulációt mi írjuk ki (grade), ott a „nincs szimuláció” sor is kimarad."""
    html = card(group, section, tag, figures, info, [], sims).replace(EMPTY_TABLE, "")
    if grade is not None:
        html = html.replace(NO_SIM, "").replace('data-grade="ok"', f'data-grade="{grade}"')
    return html


def pair_index():
    """Jelenet → [(pár azonosító, transzformáció, a pár másik jelenete)] a pairs és trap_pairs alapján."""
    idx = {}
    for name in ("pairs.jsonl", "trap_pairs.jsonl"):
        for p in read_jsonl(A_ITEMS / name):
            idx.setdefault(p["base"], []).append((p["pair_id"], p["transform"], p["derived"]))
            idx.setdefault(p["derived"], []).append((p["pair_id"], p["transform"], p["base"]))
    return idx


def a_cards(out, questions):
    scenes = {s["scene_id"]: s for s in read_jsonl(A_ITEMS / "scenes.jsonl")}
    physics = {p["scene_id"]: p for p in read_jsonl(A_ITEMS / "physics.jsonl")}
    by_scene = {}
    for it in read_jsonl(A_ITEMS / "items.jsonl"):
        by_scene.setdefault(it["scene_id"], []).append(it)
    pairs = pair_index()
    cards = []
    order = lambda s: (LEVELS.index(scenes[s]["level"]), s)                  # noqa: E731
    for sid in sorted(scenes, key=order):
        sc, ph, its = scenes[sid], physics[sid], by_scene[sid]
        trap = any(it["variant"] == "trap" for it in its)
        links = "".join(f"<br>pár {esc(pid)} ({esc(tr)}) ↔ <a href='#{esc(other)}'>{esc(other)}</a>"
                        for pid, tr, other in pairs.get(sid, []))
        grade, sim_html = tower_sim(ph)
        section = sc["level"] + (" trap" if trap else "")
        tag = sc["level"] + (" · csapdakör, elfordított bábu" if sid.endswith("-t")
                             else " · csapdakör alapjelenete is" if trap else "")
        img = A_IMAGES / f"{sid}.png"
        fig = figure(os.path.relpath(img, out.parent), sid, png_size(img))
        info = tower_info(sc, ph, links) + sim_html + answers_table(its, questions)
        cards.append(card_v3(sid, section, tag, [fig], info, [], grade))
    return cards


def b_cards(out, questions):
    """B tárgyak és PC-1, az overview.py build() függvényével azonos módon, de teljes kérdésszöveggel."""
    physics = read_jsonl(B_ITEMS / "physics.jsonl")
    sims = read_jsonl(B_CHECKS / "simulation.jsonl")
    by_group = {}
    for it in read_jsonl(B_ITEMS / "items.jsonl"):
        if it["direction"] == "B":
            by_group.setdefault(it["group"], []).append(it)
    sims_by = {}
    for r in sims:
        sims_by.setdefault(r["check"].split("/")[0], []).append(r)
    fig = lambda name: figure(os.path.relpath(B_IMAGES / name, out.parent), name[:-4],   # noqa: E731
                              png_size(B_IMAGES / name))
    cards = []
    order = {"P": 0, "K": 1, "S": 2, "PC-2": 3}
    for ph in physics:
        if "object_id" not in ph:
            continue
        g = ph["object_id"]
        its = sorted(by_group[g], key=lambda it: order[it["type"]])
        figs = [fig(f"{it['scene_id']}.png") for it in its]
        cards.append(card_v3(g, "B", its[0]["difficulty"], figs, object_physics(ph) + answers_table(its, questions),
                             sims_by.get(g, [])))
    for g, its in by_group.items():
        if g.startswith("PC1"):
            cards.append(card_v3(g, "PC1", None, [fig(f"{its[0]['scene_id']}.png")],
                                 "Original = 3×3-as négyzet; disztraktor: 9 kocka, tömör 2×2 nélkül"
                                 + answers_table(its, questions), []))
    return cards


def build(out):
    q = json.loads((A_ITEMS / "questions.json").read_text(encoding="utf-8"))
    questions = q["questions"]
    a, b = a_cards(out, questions), b_cards(out, questions)
    cards = a + b
    n_items = sum(1 for _ in open(A_ITEMS / "items.jsonl")) + sum(
        1 for it in read_jsonl(B_ITEMS / "items.jsonl") if it["direction"] == "B")
    n_b = sum('data-section="B"' in c for c in b)
    intros = "".join(f"<div><b>{esc(k)}:</b> {esc(v)}</div>" for k, v in q["intros"].items())
    buttons = "".join(f"<button data-f={f}{' class=on' if f == 'all' else ''}>{esc(t)}</button>" for f, t in FILTERS)
    page = PAGE
    start, end = page.index("<div id=filters>"), page.index("</div>", page.index("<div id=filters>")) + len("</div>")
    page = page[:start] + f"<div id=filters>{buttons}</div>" + page[end:]
    page = page.replace("c.dataset.section === f", "c.dataset.section.split(' ').includes(f)")
    page = page.replace("{{CARDS}}", f"<details class=card><summary>Bevezető mondatok ({esc(q['version'])})"
                                     f"</summary>{intros}</details>" + "".join(cards))
    counts = (f"{len(cards)} kártya (A {len(a)}, B {n_b}, PC-1 {len(b) - n_b}), {n_items} item. "
              f"Az alt kérdésszöveg a kérdés fölé víve látszik.")
    return (page.replace("{{TITLE}}", "Áttekintés – a végső teszt (items/v3 + B: items/v2)")
                .replace("{{COUNTS}}", esc(counts)).replace("{{KEY}}", "pilot02-review-v3"))


def main():
    out = (Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT).resolve()
    if out.exists():
        sys.exit(f"Leállás: {out} már létezik, nem írok felül.")
    out.write_text(build(out), encoding="utf-8")
    print(f"Kész: {out}")


if __name__ == "__main__":
    main()
