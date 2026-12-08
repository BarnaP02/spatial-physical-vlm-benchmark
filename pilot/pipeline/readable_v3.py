"""PILOT_02 – a nagy futtatás válaszai olvasható formában (JSON és Markdown), a thinking szöveggel.

Futtatás (a pipeline/ mappából, a score_v3.py után): python3 readable_v3.py [kimeneti mappa, alap: analysis/readable_v3]
Bemenet (csak olvassa): runs/<szakasz>/*.jsonl és .meta.json, analysis/score_v3/<szakasz>/calls.csv és items.csv.
Kimenet: <szakasz>.json és <szakasz>.md; a main_v3 és a trap_v3 típusonként külön fájlban (<szakasz>__<típus>);
manifest.json. Ha a mappa létezik, leáll. Bájtra reprodukálható.

Rekordonként (rendezés: item, változat, ismétlés):
    prompt_echo      – a thinking elején a modell megismételte-e a promptot (bevezető, kérdés, formátum);
                       ha igen, ez a rész le van vágva (az eredeti a runs/ mappában változatlan)
    thinking         – a (levágott) thinking mondatonként tördelve
    thinking_answer  – az utolsó „answer …” a thinkingben (heurisztika, regex; lehet üres vagy téves)
    agreement        – "same" / "differ" / "none": a thinking_answer és a kinyert válasz viszonya
Döntések: hallgató, 2026-11-24 (prompt_echo, mondatonkénti tördelés, JSON + Markdown, main/trap típusonként).
"""
import csv
import difflib
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

from run import OUT_DIRS, PILOT, V3_PHASES, bank_for, read_jsonl

SCORED = PILOT / "analysis" / "score_v3"
DEFAULT_OUT = PILOT / "analysis" / "readable_v3"
SPLIT_BY_TYPE = ("main_v3", "trap_v3")
SCENE_COLS = ("difficulty", "figure_base", "facing", "fall_direction", "red_side", "tricky", "fall", "n_blocks",
              "transform", "pair_id", "scene_kind")
ECHO_RATIO = 0.85     # próba: a névelő nélküli ismétlés 0,86; a saját mondat ("red cube is on left side of image") 0,75
SENTENCE = re.compile(r"(?<=[.?!])\s+(?=\S)")


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def prompt_lines(intro, question, fmt, options):
    """A prompt sorai normalizálva (a formátum {options} helyén az opciókkal), az összevetéshez."""
    opts = " or ".join(f'"{o}"' for o in options)
    text = "\n".join([intro, question, fmt.replace("{options}", opts)])
    return [n for n in (norm(l) for l in re.split(r"\n|(?<=[.?!])\s+", text)) if len(n) >= 8]


def is_echo(line, plines):
    """Egy thinking-sor a prompt ismétlése-e: a normalizált sor eleje (legfeljebb 25 karakter) egy promptsor
    eleje, vagy a teljes sor legalább ECHO_RATIO arányban egyezik egy promptsorral (a modell néha kihagy egy-egy
    névelőt: "From camera's point of view, is red cube on left or right?"). A „Line1” / „Line 1” és a „...”-ra
    rövidített sorok is egyeznek (a normalizálás miatt). Részlet is ismétlés, ha legalább 20 normalizált karakter
    és benne van egy promptsorban ("A seated figure faces the tower." – a bevezető második mondatának vége)."""
    n = norm(line)
    if len(n) < 8:
        return False
    head = n[:25]
    return any(p.startswith(head) or (len(n) >= 20 and n in p)
               or difflib.SequenceMatcher(None, n, p).ratio() >= ECHO_RATIO for p in plines)


def strip_echo(thinking, plines):
    """A thinking elejéről a prompt-ismétlő sorok (és a köztük lévő üres sorok) levágása.
    Visszatérés: (megmaradó szöveg, volt-e ismétlés)."""
    lines = thinking.split("\n")
    i, echoed = 0, False
    while i < len(lines):
        if not lines[i].strip():
            i += 1
            continue
        parts = [p for p in SENTENCE.split(lines[i].strip()) if p]
        if parts and all(is_echo(p, plines) for p in parts):
            echoed, i = True, i + 1
            continue
        break
    return "\n".join(lines[i:]).strip(), echoed


def sentences(text):
    """Mondatonkénti tördelés (a sortörések is határok)."""
    return [s.strip() for line in text.split("\n") for s in SENTENCE.split(line) if s.strip()]


def thinking_answer(text, options):
    """Az utolsó „answer: <opció>” / „answer <opció>” a thinkingben; ha nincs, None."""
    alts = "|".join(re.escape(o) for o in sorted(options, key=len, reverse=True))
    found = re.findall(rf"answer\s*(?:is|=|:)?\s*\**\s*[\"“']?({alts})\b", text, re.I)
    return found[-1].lower() if found else None


def load_csv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def build_phase(phase):
    """Egy szakasz rekordjai (rendezve) és a kérdésszövegek."""
    _, _, qpath, _ = bank_for(phase)
    qfile = json.loads(Path(qpath).read_text(encoding="utf-8"))
    items = {(r["item_id"], r["variant"]): r for r in load_csv(SCORED / phase / "items.csv")}
    calls = {(c["item_id"], c["variant"], int(c["rep"])): c for c in load_csv(SCORED / phase / "calls.csv")}
    raw_item = {it["item_id"]: it for it in read_jsonl(bank_for(phase)[0] / "items.jsonl")}
    meta = json.loads(next(OUT_DIRS[phase].glob("*.meta.json")).read_text(encoding="utf-8"))
    records = []
    for raw in OUT_DIRS[phase].glob("*.jsonl"):
        for r in read_jsonl(raw):
            key = (r["item_id"], r["variant"], int(r["rep"]))
            c, it = calls[key], items[(r["item_id"], r["variant"])]
            q = qfile["questions"][raw_item[r["item_id"]]["question"]]
            question = q["alt"] if r["variant"] == "alt" else q["main"]
            plines = prompt_lines(qfile["intros"][q["intro"]], question, meta["format"], q["options"])
            body, echoed = strip_echo(r.get("thinking") or "", plines)
            t_ans = thinking_answer(body, q["options"])
            records.append({
                "item_id": r["item_id"], "variant": r["variant"], "rep": int(r["rep"]), "type": it["type"],
                "image": r["image"], "question": question,
                "scene": {k: it[k] for k in SCENE_COLS if k in it},
                "truth": c["truth"], "parsed": c["parsed"], "correct": c["correct"] == "1",
                "parse_status": c["parse_status"], "item_p": float(it["p_i"]),
                "prompt_echo": echoed, "thinking": sentences(body),
                "thinking_answer": t_ans,
                "agreement": "none" if t_ans is None or not c["parsed"] else
                             ("same" if t_ans == c["parsed"] else "differ"),
                "answer_line": (r.get("response") or "").strip().split("\n")[0],
                "explanation": c["explanation"],
                "thinking_chars": len(r.get("thinking") or ""), "duration_s": r.get("duration_s")})
    records.sort(key=lambda x: (x["item_id"], x["variant"], x["rep"]))
    return records


def to_markdown(title, records, image_prefix):
    """Item szerint csoportosítva: fejléc a jelenet adataival és a képpel, alatta az ismétlések."""
    lines = [f"# {title}", "",
             "Item szerint csoportosítva, az ismétlések egymás alatt. ✓ / ✗: a kinyert válasz helyes-e. "
             "A thinking mondatonként; a prompt ismétlése (ha volt) levágva. „thinking ≠ válasz”: a thinkingben "
             "utoljára kimondott válasz eltér a kinyert választól (heurisztika).", ""]
    groups = defaultdict(list)
    for r in records:
        groups[(r["item_id"], r["variant"])].append(r)
    for (item_id, variant), rs in groups.items():
        f = rs[0]
        scene = ", ".join(f"{k}: {v}" for k, v in f["scene"].items() if v not in ("", None))
        lines += [f"## {item_id} ({variant})", "",
                  f"**{f['type']}** · helyes: **{f['truth']}** · item-pontosság: {f['item_p']:.2f} · {scene}", "",
                  f"*{f['question']}*", "", f"![{f['image']}]({image_prefix}{f['image']})", ""]
        for r in rs:
            mark = "✓" if r["correct"] else "✗"
            flags = [f"{r['thinking_chars']} kar.", f"{r['duration_s']} s"]
            if r["prompt_echo"]:
                flags.append("prompt ismételve")
            if r["agreement"] == "differ":
                flags.append(f"**thinking ≠ válasz** (thinking: {r['thinking_answer']})")
            if r["parse_status"] != "ok":
                flags.append(f"kinyerés: {r['parse_status']}")
            lines += [f"### r{r['rep']} — {r['parsed'] or '–'} {mark}", "", "*" + " · ".join(flags) + "*", ""]
            lines += [f"> {s}  " for s in r["thinking"]] or ["> (üres thinking)"]    # két szóköz: kemény sortörés
            lines += ["", f"**{r['answer_line']}**", "", r["explanation"], ""]
    return "\n".join(lines)


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_OUT
    if out.exists():
        sys.exit(f"Leállás: {out} már létezik, nem írok felül.")
    missing = [p for p in V3_PHASES if not (SCORED / p / "calls.csv").exists()]
    if missing:
        sys.exit(f"Leállás: előbb a score_v3.py kell ezekre: {', '.join(missing)}")
    out.mkdir(parents=True)
    files, stats = {}, {}
    for phase in V3_PHASES:
        records = build_phase(phase)
        images = bank_for(phase)[1]
        prefix = Path("..", "..", images.relative_to(PILOT)).as_posix() + "/"
        parts = ({t: [r for r in records if r["type"] == t] for t in sorted({r["type"] for r in records})}
                 if phase in SPLIT_BY_TYPE else {None: records})
        for typ, rs in parts.items():
            name = phase if typ is None else f"{phase}__{typ}"
            (out / f"{name}.json").write_text(json.dumps(rs, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            (out / f"{name}.md").write_text(to_markdown(name, rs, prefix) + "\n", encoding="utf-8")
            files[name] = len(rs)
        stats[phase] = {a: sum(r["agreement"] == a for r in records) for a in ("same", "differ", "none")} | {
            "prompt_echo": sum(r["prompt_echo"] for r in records), "n": len(records)}
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()           # noqa: E731
    manifest = {"script_sha256": sha(Path(__file__)), "records": files, "stats": stats,
                "inputs": {p: {f: sha(SCORED / p / f) for f in ("calls.csv", "items.csv")} for p in V3_PHASES},
                "files": {f.name: sha(f) for f in sorted(out.iterdir())}}
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for p, s in stats.items():
        print(f"{p:12} n={s['n']:5}  prompt_echo={s['prompt_echo']:5}  thinking = válasz: {s['same']:5}  "
              f"eltér: {s['differ']:3}  nincs kimondva: {s['none']:5}")
    print(f"Kész: {out} ({len(files)} fájlpár)")


if __name__ == "__main__":
    main()
