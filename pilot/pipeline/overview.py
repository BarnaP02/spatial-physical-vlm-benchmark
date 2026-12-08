"""PILOT_01 – 3b. lépés: áttekintő oldal a szemrevételezéshez (egy helyi HTML fájl).

Futtatás (a pipeline/ mappából, sima Pythonnal):
    python overview.py <items mappa> <képek mappa> <szimulációs mappa> <kimeneti .html>
    pl. python overview.py ../items/v2 ../images/v1 ../checks/v1 ../checks/overview_v1.html

Csoportonként (torony, B tárgy, PC-1) egy kártya: a képek, az itemek helyes válaszai, a fizikai címke
és a szimuláció fokozata. A képekre relatív úttal hivatkozik (nem másolja őket), ezért a HTML fájlt
a helyén kell megnyitni. Kártyánként „csere” jelölés és megjegyzés; ezeket a böngésző tárolja
(localStorage), és az „Exportálás” gomb JSON-ba menti. Ha a kimeneti fájl létezik, leáll.
A mérésnek nem része, csak a szemrevételezést segíti.
"""
import html
import json
import os
import sys
from pathlib import Path


def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()]


def esc(x):
    return html.escape(str(x))


def fmt(x, digits=3):
    return f"{x:+.{digits}f}" if isinstance(x, float) else esc(x)


def answers_table(items):
    rows = "".join(f"<tr><td>{esc(it['type'])}</td><td><b>{esc(it['answer'])}</b></td>"
                   f"<td class=dim>{esc(it['question'])}</td></tr>" for it in items)
    return f"<table class=ans><tr><th>típus</th><th>válasz</th><th>kérdés</th></tr>{rows}</table>"


def sim_block(records):
    """A szimuláció fokozata és megjegyzései (egy csoporthoz 1 vagy 2 rekord)."""
    if not records:
        return "<div class='sim dim'>nincs szimuláció</div>"
    parts = []
    for r in records:
        msg = "; ".join(r["errors"] + r["notes"])
        parts.append(f"<div class='sim g-{esc(r['grade'])}'>{esc(r['check'])}: <b>{esc(r['grade'])}</b>"
                     f"{' – ' + esc(msg) if msg else ''}</div>")
    return "".join(parts)


def tower_physics(sc, ph):
    unstable = [lv for lv in ph["levels"] if lv["status"] == "unstable"][0]
    return (f"{len(sc['blocks'])} hasáb · instabil szint {ph['level']} · margin {fmt(unstable['margin'])} · "
            f"dőlés <b>{esc(ph['direction'])}</b><br>piros kocka: {esc(sc['red_side'])} · "
            f"bábu {sc['figure_base']}° {sc['figure_offset']:+.1f}°")


def object_physics(ph):
    rot, org = ph["rotated"], ph["original"]
    d = f" {rot['direction']}" if rot["direction"] else ""
    return (f"{ph['n_cubes']} kocka · forgatás {esc(ph['rotation'])}<br>elforgatva: <b>{esc(rot['status'])}{esc(d)}</b> "
            f"(margin {fmt(rot['margin'])}) · eredeti: {esc(org['status'])} (margin {fmt(org['margin'])})")


def png_size(path):
    """A PNG szélessége és magassága a fájl fejlécéből (Pillow nélkül)."""
    head = Path(path).read_bytes()[16:24]
    return int.from_bytes(head[:4], "big"), int.from_bytes(head[4:], "big")


def figure(src, caption, size):
    w, h = size
    return (f"<figure><a href='{esc(src)}' target=_blank><img loading=lazy width={w} height={h} "
            f"src='{esc(src)}'></a>"
            f"<figcaption>{esc(caption)}</figcaption></figure>")


def card(group, section, difficulty, figures, info, items, sims):
    grades = {r["grade"] for r in sims}
    grade = "hiba" if "hiba" in grades else "jelzés" if "jelzés" in grades else "ok"
    return f"""
<section class=card data-group="{esc(group)}" data-section="{section}" data-grade="{grade}">
  <header><h2>{esc(group)}</h2><span class=tag>{esc(difficulty or '–')}</span>
    <label class=mark><input type=checkbox class=replace> csere</label></header>
  <div class=body><div class=figs>{''.join(figures)}</div>
  <div class=meta>
    <div class=phys>{info}</div>
    {sim_block(sims)}
    {answers_table(items)}
    <textarea class=note placeholder="megjegyzés"></textarea>
  </div></div>
</section>"""


def build(items_dir, images_dir, checks_dir, out):
    scenes = {s["scene_id"]: s for s in read_jsonl(items_dir / "scenes.jsonl")}
    physics = read_jsonl(items_dir / "physics.jsonl")
    items = read_jsonl(items_dir / "items.jsonl")
    sims = read_jsonl(checks_dir / "simulation.jsonl")
    def fig(name):
        return figure(os.path.relpath(images_dir / name, out.parent), name[:-4], png_size(images_dir / name))

    by_group = {}
    for it in items:
        by_group.setdefault(it["group"], []).append(it)
    sims_by = {}
    for r in sims:
        sims_by.setdefault(r["check"].split("/")[0], []).append(r)

    cards = []
    for ph in physics:
        if "scene_id" in ph:                                    # A torony
            g = ph["scene_id"]
            its = by_group[g]
            cards.append(card(g, "A", its[0]["difficulty"], [fig(f"{g}.png")],
                              tower_physics(scenes[g], ph), its, sims_by.get(g, [])))
        else:                                                   # B tárgy
            g = ph["object_id"]
            its = by_group[g]
            order = {"P": 0, "K": 1, "S": 2, "PC-2": 3}             # az asztalos képek egymás mellé, utánuk a panelek
            figs = [fig(f"{it['scene_id']}.png") for it in sorted(its, key=lambda it: order[it["type"]])]
            cards.append(card(g, "B", its[0]["difficulty"], figs, object_physics(ph), its, sims_by.get(g, [])))
    for g, its in by_group.items():                             # PC-1
        if g.startswith("PC1"):
            sid = its[0]["scene_id"]
            cards.append(card(g, "PC1", None, [fig(f"{sid}.png")],
                              "Original = 3×3-as négyzet; disztraktor: 9 kocka, tömör 2×2 nélkül", its, []))

    counts = {"A": sum('data-section="A"' in c for c in cards), "B": sum('data-section="B"' in c for c in cards),
              "PC1": sum('data-section="PC1"' in c for c in cards)}
    title = f"Áttekintés – {items_dir.name} / {images_dir.name} / {checks_dir.name}"
    return PAGE.replace("{{TITLE}}", esc(title)).replace("{{CARDS}}", "".join(cards)) \
               .replace("{{COUNTS}}", esc(f"{len(cards)} csoport (A {counts['A']}, B {counts['B']}, PC-1 {counts['PC1']}), "
                                         f"{len(items)} item")) \
               .replace("{{KEY}}", esc(f"pilot01-review-{items_dir.name}-{images_dir.name}"))


PAGE = """<!doctype html>
<html lang=hu><head><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1">
<title>{{TITLE}}</title>
<style>
:root { --bg:#f4f4f2; --card:#fff; --fg:#1d1d1b; --dim:#777; --line:#ddd; --ok:#2e7d32; --warn:#b26a00; --err:#c62828; }
* { box-sizing:border-box; }
body { margin:0; padding:16px; background:var(--bg); color:var(--fg); font:14px/1.45 system-ui, sans-serif; }
.top { position:sticky; top:0; z-index:5; background:var(--bg); padding:8px 0 12px; border-bottom:1px solid var(--line); margin-bottom:16px; }
.top h1 { font-size:18px; margin:0 0 4px; }
.top button { margin:4px 4px 0 0; padding:4px 10px; border:1px solid var(--line); background:var(--card); border-radius:4px; cursor:pointer; }
.top button.on { background:var(--fg); color:var(--bg); }
.card { background:var(--card); border:1px solid var(--line); border-radius:6px; padding:12px; margin-bottom:16px; }
.card.marked { border:2px solid var(--err); }
.card header { display:flex; align-items:center; gap:10px; }
.card h2 { font-size:16px; margin:0; }
.tag { font-size:12px; color:var(--dim); }
.mark { margin-left:auto; font-weight:600; color:var(--err); }
.body { display:flex; gap:16px; align-items:flex-start; margin-top:8px; }
.figs { display:flex; flex-wrap:wrap; gap:8px; flex:1; min-width:0; }
figure { margin:0; flex:none; max-width:100%; }
figure img { display:block; height:300px; width:auto; max-width:100%; background:#e8e8e6; object-fit:contain; border:1px solid var(--line); }
figcaption { font-size:12px; color:var(--dim); }
.meta { width:340px; flex:none; display:flex; flex-direction:column; gap:6px; }
.ans { border-collapse:collapse; font-size:13px; }
.ans td, .ans th { padding:1px 8px 1px 0; text-align:left; }
.dim { color:var(--dim); }
.g-ok { color:var(--ok); } .g-jelzés { color:var(--warn); } .g-hiba { color:var(--err); }
.note { width:100%; min-height:60px; font:inherit; }
@media (max-width:900px) { .body { flex-direction:column; } .meta { width:100%; } figure img { height:auto; } }
</style></head><body>
<div class=top>
  <h1>{{TITLE}}</h1>
  <div class=dim>{{COUNTS}} · <span id=marked>0</span> megjelölt csere. Kattints a képre a teljes méretért.</div>
  <div id=filters>
    <button data-f=all class=on>mind</button><button data-f=A>A tornyok</button><button data-f=B>B tárgyak</button>
    <button data-f=PC1>PC-1</button><button data-f=flag>csak jelzés/hiba</button><button data-f=marked>csak megjelölt</button>
  </div>
  <button id=export>Exportálás (JSON)</button>
</div>
{{CARDS}}
<script>
const KEY = "{{KEY}}";
let state = {};
try { state = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch (e) {}
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) {} };
const cards = [...document.querySelectorAll(".card")];
const refresh = () => {
  cards.forEach(c => c.classList.toggle("marked", !!(state[c.dataset.group] || {}).replace));
  document.getElementById("marked").textContent = Object.values(state).filter(s => s.replace).length;
};
cards.forEach(c => {
  const g = c.dataset.group, box = c.querySelector(".replace"), note = c.querySelector(".note");
  const s = state[g] || {};
  box.checked = !!s.replace; note.value = s.note || "";
  const upd = () => {
    state[g] = { replace: box.checked, note: note.value };
    if (!box.checked && !note.value) delete state[g];
    save(); refresh();
  };
  box.addEventListener("change", upd); note.addEventListener("input", upd);
});
document.getElementById("filters").addEventListener("click", e => {
  const f = e.target.dataset.f; if (!f) return;
  document.querySelectorAll("#filters button").forEach(b => b.classList.toggle("on", b === e.target));
  cards.forEach(c => {
    const show = f === "all" || c.dataset.section === f || (f === "flag" && c.dataset.grade !== "ok")
                 || (f === "marked" && c.classList.contains("marked"));
    c.style.display = show ? "" : "none";
  });
});
document.getElementById("export").addEventListener("click", () => {
  const blob = new Blob([JSON.stringify(state, null, 2)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = KEY + ".json"; a.click();
});
refresh();
</script>
</body></html>
"""


def main():
    items_dir, images_dir, checks_dir, out = (Path(a).resolve() for a in sys.argv[1:5])
    if out.exists():
        sys.exit(f"Leállás: {out} már létezik, nem írok felül.")
    out.write_text(build(items_dir, images_dir, checks_dir, out), encoding="utf-8")
    print(f"Kész: {out}")


if __name__ == "__main__":
    main()
