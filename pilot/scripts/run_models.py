"""PILOT_01 – futtató: az itemeket beadja EGY modellnek, mindegyiket R-szer (spec v4, 8. pont).

A lánc 4. lépése:  make_items.py → render_scenes.py → compose_panels.py → run_models.py

Backendek:
  ollama  helyi modell; temperature 0,7, seed = az ismétlés sorszáma (1..R), a "thinking" mód kikapcsolva
  claude  Claude Code CLI (-p mód, a kép stream-json üzenetben, saját rendszer-prompt, eszközök nélkül);
          a temperature és a seed itt nem állítható

Kimenet (csak hozzáfűz, folytatható): pilot/runs/<modell>/<variáns>.jsonl
  egy sor = egy (item, ismétlés): a teljes prompt, a nyers válasz, a kinyert válasz,
  helyes-e, az indoklás, az időtartam, hiba.
  Mellette <variáns>.meta.json: modellverzió, Ollama-verzió, R, időmérés.
Ha a futás megszakad, újraindítva a már kész (item, ismétlés) párokat kihagyja.

Ismétlésszám: --repeats N, vagy --repeats auto (spec v4, 8. pont): az első 20, különböző
képű itemen lefut az 1. ismétlés; ha a medián hívásidő <= 3 s → R = 30, különben R = 10.

Példák:
  python run_models.py --items ../items/v1 --backend ollama --model minicpm-v4.5:8b --repeats auto
  python run_models.py --items ../items/v1 --backend claude --repeats 10 --limit 20
  python run_models.py ... --variant alt --subset prompt_sensitivity   (alternatív megfogalmazás, R = 10)
"""
import argparse
import base64
import json
import re
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "prompts" / "prompts_v1.json"
OLLAMA = "http://localhost:11434"
TEMPERATURE = 0.7
TIME_PROBE_N, FAST_LIMIT_S, R_FAST, R_SLOW = 20, 3.0, 30, 10   # az "auto" ismétlésszám szabálya
MAX_CONSEC_ERRORS = 5          # ennyi egymás utáni hiba után leáll (pl. Claude használati korlát)

P = json.loads(PROMPTS.read_text())   # a promptfájl: sablonok, formátum, szinonimák


# ------------------------------------------------------------------- promptok

def build_prompt(item, variant):
    """Összerakja a modellnek küldött szöveget: a kérdés (a sablonból, a "main" vagy
    "alt" megfogalmazással, B-nél a forgatás irányával kitöltve) + a válaszformátum
    ("Answer: ..." első sor, "Explanation: ..." második sor)."""
    tpl = P["templates"][item["template"]]
    question = tpl.get(variant, tpl["main"]).format(rotation=item.get("rotation", ""))
    if item["options"]:
        opts = " or ".join(f'"{P["option_text"][o]}"' for o in item["options"])
        fmt = P["format_choice"].format(options=opts)
    else:
        fmt = P["format_open"].format(answer_kind=P["open_answer_kind"][item["template"]])
    return f"{question}\n\n{fmt}"


# "Answer: X" az első sorban; tűri a Markdown-csillagokat és az idézőjelet (pl. "**Answer:** left")
ANSWER_RE = re.compile(r"^\W*answer\W*[:：]\s*\**\s*\"?([A-Za-z0-9]+)", re.IGNORECASE)


def parse(raw, item):
    """Kinyeri a választ a modell kimenetéből, KIZÁRÓLAG az első nem üres sorból (spec v4, 8).

    A szinonimákat egységesíti (pl. "upright" → "stay", "two" → "2").
    Kimenet: (válasz, érvényes-e). Érvénytelen, ha nincs "Answer:" az első sorban, vagy a
    válasz nem a megengedett opciók egyike. Az érvénytelen válasz hibásnak számít."""
    lines = [l for l in raw.strip().splitlines() if l.strip()]
    if not lines:
        return None, False
    m = ANSWER_RE.match(lines[0])
    if not m:
        return None, False
    ans = m.group(1).lower()
    ans = P["synonyms"].get(ans, ans)
    if item["options"] and ans not in item["options"]:
        return ans, False
    return ans, True


def explanation(raw):
    """Az "Explanation:" utáni szöveg (a magyarázatok későbbi kódolásához), vagy None."""
    m = re.search(r"explanation\W*[:：]\s*(.*)", raw, re.IGNORECASE | re.DOTALL)
    return m.group(1).strip() if m else None


# ------------------------------------------------------------------ backendek

def call_ollama(model, prompt, img_b64, seed):
    """Egy hívás a helyi Ollama-modellnek (rendszer-prompt + kérdés + kép).

    Kimenet: (nyers válaszszöveg, extra adatok: generált és bemeneti tokenek száma)."""
    body = {"model": model, "stream": False, "think": False,
            "options": {"temperature": TEMPERATURE, "seed": seed},
            "messages": [{"role": "system", "content": P["system"]},
                         {"role": "user", "content": prompt, "images": [img_b64]}]}
    r = requests.post(f"{OLLAMA}/api/chat", json=body, timeout=1800)
    if r.status_code == 400 and "think" in r.text:      # olyan modell, amelynek nincs thinking-kapcsolója
        body.pop("think")
        r = requests.post(f"{OLLAMA}/api/chat", json=body, timeout=1800)
    r.raise_for_status()
    j = r.json()
    return j["message"]["content"], {"eval_count": j.get("eval_count"),
                                     "prompt_eval_count": j.get("prompt_eval_count")}


CLAUDE_CWD = ROOT / "runs" / "_claude_cwd"     # üres mappa: ne kerüljön be CLAUDE.md vagy projektkontextus


def call_claude(model, prompt, img_b64, seed):
    """Egy hívás a Claude-nak a Claude Code CLI-n keresztül.

    A képet base64-ként, közvetlenül az üzenetben küldi (nem fájlolvasó eszközzel), a
    rendszer-promptot a sajátunkra cseréli, és minden eszközt letilt. A seed-et nem
    használja (nem állítható). Kimenet: (nyers válasz, {"reported_model": a CLI által
    jelentett modellazonosító}). Hiba esetén kivételt dob."""
    msg = {"type": "user", "message": {"role": "user", "content": [
        {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": img_b64}},
        {"type": "text", "text": prompt}]}}
    cmd = ["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json",
           "--verbose", "--system-prompt", P["system"], "--tools", "", "--no-session-persistence"]
    if model:
        cmd += ["--model", model]
    r = subprocess.run(cmd, input=json.dumps(msg) + "\n", capture_output=True, text=True,
                       timeout=600, cwd=CLAUDE_CWD)
    ans, used_model, err = "", None, None
    for line in r.stdout.splitlines():                  # a kimenet soronként egy JSON-esemény
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "assistant":
            used_model = ev["message"].get("model", used_model)
        if ev.get("type") == "result":
            ans = ev.get("result") or ""
            if ev.get("is_error"):
                err = ans
    if r.returncode != 0 or err:
        raise RuntimeError((err or r.stderr or r.stdout)[-400:])
    return ans, {"reported_model": used_model}


def backend_meta(backend, model):
    """Összegyűjti a reprodukálhatósághoz szükséges adatokat: Ollama-verzió és a modell
    pontos digestje (hash), illetve a Claude CLI verziója."""
    meta = {"backend": backend, "model": model, "temperature": TEMPERATURE if backend == "ollama" else None}
    if backend == "ollama":
        meta["ollama_version"] = requests.get(f"{OLLAMA}/api/version", timeout=10).json().get("version")
        tags = requests.get(f"{OLLAMA}/api/tags", timeout=10).json().get("models", [])
        meta["model_digest"] = next((t.get("digest") for t in tags if t.get("name") == model), None)
    else:
        v = subprocess.run(["claude", "--version"], capture_output=True, text=True)
        meta["claude_cli_version"] = v.stdout.strip()
    return meta


# ---------------------------------------------------------------------- futtatás

def slug(s):
    """Fájlnévbarát alak (pl. "qwen3.8:27b" → "qwen3.8_27b")."""
    return re.sub(r"[^A-Za-z0-9._-]+", "_", s)


def main():
    """Parancssori belépési pont.

    1. Beolvassa az itemeket (opcionálisan szűkítve: --subset, --limit).
    2. Beolvassa a már meglévő eredményeket, hogy a kész (item, ismétlés) párokat kihagyja.
    3. Meghatározza R-t (fix szám vagy "auto" időmérés).
    4. Ismétlésenként végigmegy az összes itemen (így egy megszakítás után is minden
       itemnek ugyanannyi ismétlése van nagyjából), és minden választ azonnal kiír.
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", required=True)
    ap.add_argument("--backend", choices=["ollama", "claude"], required=True)
    ap.add_argument("--model", default=None, help="ollama model name; optional for claude")
    ap.add_argument("--repeats", default="auto")
    ap.add_argument("--variant", choices=["main", "alt"], default="main")
    ap.add_argument("--subset", default=None,
                    help="'prompt_sensitivity' = the 20 fixed items of spec 8 (10 A, 10 B)")
    ap.add_argument("--limit", type=int, default=None, help="only the first N items (e.g. limit test)")
    a = ap.parse_args()
    if a.backend == "ollama" and not a.model:
        sys.exit("--model is required for ollama")

    # 1. itemek
    items_dir = Path(a.items)
    items = [json.loads(l) for l in (items_dir / "items.jsonl").open()]
    if a.subset == "prompt_sensitivity":
        ids = json.loads((items_dir / "prompt_sensitivity_ids.json").read_text())
        items = [it for it in items if it["item_id"] in ids]
    if a.limit:
        items = items[:a.limit]

    model_name = a.model or "claude-default"
    out_dir = ROOT / "runs" / slug(model_name)
    out_dir.mkdir(parents=True, exist_ok=True)
    CLAUDE_CWD.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{a.variant}{'_' + a.subset if a.subset else ''}.jsonl"
    meta_path = out.with_suffix(".meta.json")
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {
        **backend_meta(a.backend, a.model), "items_dir": str(items_dir), "variant": a.variant,
        "prompts": P["version"], "started": datetime.now(timezone.utc).isoformat()}

    # 2. már kész párok (a hibás sorokat újrapróbáljuk)
    done = set()
    if out.exists():
        for l in out.open():
            r = json.loads(l)
            if r.get("error") is None:
                done.add((r["item_id"], r["rep"]))

    call = call_ollama if a.backend == "ollama" else call_claude
    img_cache = {}
    consec_err = 0

    def run_one(item, rep):
        """Egy item egy ismétlése: prompt → hívás → válasz kinyerése → egy sor a kimeneti
        fájlba. Visszaadja a hívás idejét (s), vagy None-t, ha ez a pár már kész volt."""
        nonlocal consec_err
        if (item["item_id"], rep) in done:
            return None
        if item["image"] not in img_cache:
            img_cache[item["image"]] = base64.b64encode((items_dir / item["image"]).read_bytes()).decode()
        prompt = build_prompt(item, a.variant)
        t0 = time.time()
        try:
            raw, extra = call(a.model, prompt, img_cache[item["image"]], rep)
            err = None
        except Exception as e:                                  # naplózzuk; újraindításkor újrapróbálja
            raw, extra, err = "", {}, str(e)[:400]
        sec = time.time() - t0
        ans, valid = parse(raw, item) if not err else (None, False)
        row = {"ts": datetime.now(timezone.utc).isoformat(), "item_id": item["item_id"], "rep": rep,
               "seed": rep if a.backend == "ollama" else None, "variant": a.variant,
               "prompt": prompt, "raw": raw, "answer": ans, "valid": valid,
               "correct": bool(valid and ans == str(item["gold"]).lower()),
               "explanation": explanation(raw), "sec": round(sec, 2), "error": err, **extra}
        with out.open("a") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        consec_err = consec_err + 1 if err else 0
        if consec_err >= MAX_CONSEC_ERRORS:
            sys.exit(f"stopping: {MAX_CONSEC_ERRORS} consecutive errors, last: {err}")
        return sec

    # 3. ismétlésszám
    if a.repeats == "auto":
        if "repeats" not in meta:
            # az első TIME_PROBE_N, KÜLÖNBÖZŐ képű item (a modell gyorsítótárazza a képet,
            # ezért az azonos képű itemek túl gyorsnak mutatnák)
            probe, seen_img = [], set()
            for it in items:
                if it["image"] not in seen_img:
                    seen_img.add(it["image"])
                    probe.append(it)
                if len(probe) == TIME_PROBE_N:
                    break
            times = [s for it in probe if (s := run_one(it, 1)) is not None]
            t = statistics.median(times) if times else None
            meta["time_probe"] = {"n": len(times), "median_sec": t}
            meta["repeats"] = R_FAST if t is not None and t <= FAST_LIMIT_S else R_SLOW
        R = meta["repeats"]
    else:
        R = int(a.repeats)
        meta.setdefault("repeats", R)
    meta_path.write_text(json.dumps(meta, indent=2))
    print(f"model={model_name} items={len(items)} R={R} out={out}")

    # 4. ismétlésenként az összes item
    for rep in range(1, R + 1):
        for it in items:
            run_one(it, rep)
        print(f"  repeat {rep}/{R} done")
    meta["finished"] = datetime.now(timezone.utc).isoformat()
    meta_path.write_text(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
