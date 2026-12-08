"""PILOT_02 – kalibráció: technikai kiértékelés (docs/PILOT_02_calib_plan_v1.md, 4., 9. és 10. pont, E1–E8).

Futtatás (a pipeline/ mappából):  python eval_calib.py [--price-cents 199]

Csak olvas; a helyes válaszokat nem olvassa be (terv 1. pont). Egyetlen új fájlt ír: runs/_eval/calib_r2_eval_<idő>.json.
A cloud/configs_calib*.json fájlok minden konfigurációját nézi, amelynek van kimenete (több bérlésből is).
  E2  konfigurációnként: hívásidő, tokenek, levágás, üres válasz, hibák, VRAM-csúcs, n_seq_max (Ollama-napló)
  E3  kimenet-eltérés hívásonként (azonos seed), bájtra: content és thinking külön; külön a think-szint hatása
  E4  num_ctx (F5)    E5  párhuzamosság (F3), soros futásnál figyelmeztetéssel
  E6  timeout: az egyedül futó (1 szeletes) konfigurációk leghosszabb hívása × 3, percre felfelé, 600–900 s
  E7  költségbecslés a konfiguráció saját bérlésének GPU-jára és óradíjára
A szabályok (E4–E7) csoportonként: (modell, think-szint).
"""
import argparse
import csv
import glob
import hashlib
import json
import math
import re
import statistics as st
from datetime import datetime, timezone
from pathlib import Path

from run import OUT_DIRS, PILOT, read_jsonl

RUNS = OUT_DIRS["calib_r2"]
ENV = PILOT / "runs" / "_env"
VRAM = PILOT / "runs" / "_vram"
LOGS = PILOT / "runs" / "_logs" / "calib_r2"
CONFIG_FILES = sorted((PILOT / "cloud").glob("configs_calib*.json"))
RENTALS = PILOT / "cloud" / "out"
OUT = PILOT / "runs" / "_eval"

# E3: azonos beállítás, más párhuzamosság → determinizmus (terv 3. pont)
COMPARE = {"C1r": "C1", "C2": "C1", "C3": "C1", "C5": "C4"}
# E3: azonos modell, más think-szint → a think paraméter hatása (10. pont, K1)
THINK_COMPARE = {"C9": "C8"}
NOT_CANDIDATE = {"C1r"}             # E5: a determinizmus-próba nem jelölt (1 ismétlés)
CALLS_PER_MODEL = 11_700            # E7: round2_plan_v2, 3. lépés
VRAM_RESERVE_MIB = 4 * 1024         # F3: X = 4 GB
TIMEOUT_MIN, TIMEOUT_MAX = 600, 900  # F4, T-b
STAMP = re.compile(r"(\d{8}T\d{6}Z)")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def stamp_of(path):
    return STAMP.search(Path(path).name).group(1)


def latest(pattern):
    """A minta szerinti utolsó fájl (időbélyeg szerint) és az összes találat száma."""
    found = sorted(glob.glob(str(pattern)))
    return (Path(found[-1]) if found else None), len(found)


def env_for(launch_stamp):
    """A konfiguráció bérlésének env fájlja: az utolsó, amely a launcher-összefoglaló előtt készült."""
    found = [p for p in sorted(ENV.glob("env_*.json")) if stamp_of(p) <= launch_stamp]
    return found[-1]


def rental_for(launch_stamp):
    """A konfiguráció bérlésének lezárása: az első rental fájl a launcher-összefoglaló után (ha már van)."""
    found = [p for p in sorted(RENTALS.glob("rental_*.json")) if stamp_of(p) >= launch_stamp]
    return found[0] if found else None


def load_config(name):
    """Egy konfiguráció sorai (a szeletek összefűzve), a meta és a szeletfájlok; a (pozíció, ismétlés) egyedi."""
    rows, meta, files = {}, None, []
    for meta_path in sorted((RUNS / name).glob("*.meta.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        data = meta_path.with_name(meta_path.name.replace(".meta.json", ".jsonl"))
        files.append(data)
        for r in read_jsonl(data):
            rows[(r["position"], r["rep"])] = r      # folytatásnál az utolsó sor érvényes
    return meta, rows, files


def vram_peak(name):
    """A konfiguráció VRAM-csv-jének legnagyobb értéke (MiB); a csv csak ezt a konfigurációt fedi le (U5)."""
    path, _ = latest(VRAM / f"calib_r2_{name}_*.csv")
    peak = None
    with open(path, encoding="utf-8") as f:
        for row in csv.reader(f):
            try:
                mib = int(row[1].split()[0])
            except (ValueError, IndexError):
                continue                             # fejléc
            peak = mib if peak is None else max(peak, mib)
    return peak


def parallel_info(name):
    """Az Ollama-napló szerint: n_seq_max (egyszerre futó kérések), és hogy a modell elutasította-e a párhuzamosságot."""
    path, _ = latest(LOGS / name / "ollama_*.log")
    text = path.read_text(encoding="utf-8", errors="replace")
    seq = [int(x) for x in re.findall(r"n_seq_max\s*=\s*(\d+)", text)]
    return {"n_seq_max": max(seq) if seq else None,
            "not_supported": "does not currently support parallel requests" in text}


def stats(name, cfg):
    meta, rows, files = load_config(name)
    launch_path, n_launch = latest(ENV / f"launch_{name}_*.json")
    launch = json.loads(launch_path.read_text(encoding="utf-8"))
    env = json.loads(env_for(stamp_of(launch_path)).read_text(encoding="utf-8"))
    rental = rental_for(stamp_of(launch_path))
    rs = sorted(rows.values(), key=lambda r: r["started_at"])
    ok = [r for r in rs if r["error"] is None and not r.get("timed_out")]
    dur = [r["duration_s"] for r in ok]
    tok = [r["eval_count"] for r in ok if r.get("eval_count") is not None]
    prompt = [r["prompt_eval_count"] for r in ok if r.get("prompt_eval_count") is not None]
    return {
        "model": meta["model"], "think": meta["think"], "parallel_setting": cfg["ollama"]["OLLAMA_NUM_PARALLEL"],
        "shards": len(files), "gpu": env["gpu"], "gpu_total_mib": int(re.search(r"(\d+) MiB", env["gpu"]).group(1)),
        "price_cents_per_hour": json.loads(rental.read_text(encoding="utf-8"))["cost"]["price_cents_per_hour"]
                                if rental else None,
        "calls": len(rs), "wall_s": launch["wall_s"], "calls_per_hour": round(len(rs) / launch["wall_s"] * 3600, 1),
        "warm_up_s": launch.get("warm_up_s"), "launch_summaries": n_launch,
        "duration_median_s": round(st.median(dur), 1), "duration_max_s": max(dur), "first_call_s": rs[0]["duration_s"],
        "eval_median": st.median(tok), "eval_max": max(tok), "prompt_max": max(prompt),
        "prompt_plus_eval_max": max(r["prompt_eval_count"] + r["eval_count"] for r in ok),
        "num_predict": meta["num_predict"], "num_ctx": meta["num_ctx"],
        "truncated": sum(r.get("done_reason") == "length" for r in rs),
        "empty_content": sum(1 for r in ok if not (r["response"] or "").strip()),
        "errors": sum(r["error"] is not None for r in rs), "timeouts": sum(bool(r.get("timed_out")) for r in rs),
        "retried": sum(r["attempts"] > 1 for r in rs),
        "vram_peak_mib": vram_peak(name), **parallel_info(name),
        "_rows": rows, "_files": [f.relative_to(PILOT).as_posix() for f in files],
    }


def compare(rows, ref_rows):
    """E3: a közös (pozíció, ismétlés) párokon hány content és thinking egyezik bájtra."""
    keys = sorted(set(rows) & set(ref_rows))
    same = lambda k, f: (rows[k].get(f) or "") == (ref_rows[k].get(f) or "")
    return {"pairs": len(keys), "content_equal": sum(same(k, "response") for k in keys),
            "thinking_equal": sum(same(k, "thinking") for k in keys)}


def pow2_at_least(n):
    return 1 << (n - 1).bit_length()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--price-cents", type=float, default=None, help="óradíj centben (alap: a bérlés rental_*.json-ja)")
    a = ap.parse_args()

    cfgs = [c for f in CONFIG_FILES for c in json.loads(f.read_text(encoding="utf-8"))["configs"]]
    S = {c["name"]: stats(c["name"], c) for c in cfgs if (RUNS / c["name"]).is_dir()}

    # E2
    for gpu in dict.fromkeys(s["gpu"] for s in S.values()):
        print(f"GPU: {gpu}")
    print(f"\n{'konf':<5}{'modell':<17}{'think':<6}{'pár.':>5}{'szel.':>6}{'n_seq':>6}{'hívás':>6}{'falióra':>8}"
          f"{'hív/óra':>8}{'idő med':>8}{'max':>7}{'1.':>7}{'tok med':>8}{'max':>6}{'prompt':>7}{'levágva':>8}"
          f"{'üres':>5}{'hiba':>5}{'időtúl':>7}{'VRAM MiB':>9}")
    for n, s in S.items():
        print(f"{n:<5}{s['model'][:16]:<17}{str(s['think'])[:5]:<6}{s['parallel_setting']:>5}{s['shards']:>6}"
              f"{str(s['n_seq_max']):>6}{s['calls']:>6}{s['wall_s']:>8.0f}{s['calls_per_hour']:>8.0f}"
              f"{s['duration_median_s']:>8.1f}{s['duration_max_s']:>7.1f}{s['first_call_s']:>7.1f}{s['eval_median']:>8.0f}"
              f"{s['eval_max']:>6}{s['prompt_max']:>7}{s['truncated']:>8}{s['empty_content']:>5}{s['errors']:>5}"
              f"{s['timeouts']:>7}{s['vram_peak_mib']:>9}")

    # E3
    diffs = {}
    for title, pairs in (("E3 kimenet-eltérés (azonos seed és beállítás, bájtra):", COMPARE),
                         ("E3 a think-szint hatása (azonos seed, más think):", THINK_COMPARE)):
        found = [(n, ref) for n, ref in pairs.items() if n in S and ref in S]
        if found:
            print("\n" + title)
        for n, ref in found:
            diffs[f"{n}~{ref}"] = d = compare(S[n]["_rows"], S[ref]["_rows"])
            print(f"  {n} ↔ {ref}: content {d['content_equal']}/{d['pairs']}, thinking {d['thinking_equal']}/{d['pairs']}"
                  f"; tokenmedián {S[n]['eval_median']:.0f} ↔ {S[ref]['eval_median']:.0f}")

    rules = {}
    for key in dict.fromkeys((s["model"], s["think"]) for s in S.values()):
        model, think = key
        mine = {n: s for n, s in S.items() if (s["model"], s["think"]) == key}
        # E4: num_ctx (F5)
        need = max(s["prompt_max"] for s in mine.values()) + max(s["num_predict"] for s in mine.values())
        num_ctx = pow2_at_least(need)
        if max(s["prompt_plus_eval_max"] for s in mine.values()) >= num_ctx:
            num_ctx *= 2
        # E5: párhuzamosság (F3), szó szerint, figyelmeztetéssel
        cands = {n: s for n, s in mine.items() if n not in NOT_CANDIDATE and s["errors"] == 0
                 and s["vram_peak_mib"] <= s["gpu_total_mib"] - VRAM_RESERVE_MIB}
        best = max(cands, key=lambda n: cands[n]["calls_per_hour"]) if cands else None
        serial = [n for n, s in mine.items() if s["shards"] > 1 and (s["not_supported"] or s["n_seq_max"] == 1)]
        # E6: timeout az egyedül futó (1 szeletes) konfigurációkból
        solo = [n for n, s in mine.items() if s["shards"] == 1]
        longest = max(mine[n]["duration_max_s"] for n in solo)
        timeout = min(TIMEOUT_MAX, max(TIMEOUT_MIN, math.ceil(longest * 3 / 60) * 60))
        # E7: költség a szó szerinti győztessel és az első egyedül futó konfigurációval, a saját óradíjukkal
        cost, hours = {}, {}
        for n in dict.fromkeys(x for x in (best, solo[0]) if x):
            price = a.price_cents if a.price_cents is not None else mine[n]["price_cents_per_hour"]
            h = CALLS_PER_MODEL / mine[n]["calls_per_hour"]          # a költség a kerekítetlen órákból
            hours[n] = round(h, 1)
            cost[n] = round(h * price / 100, 2) if price is not None else None
        label = f"{model} think={think}"
        rules[label] = {"num_ctx": num_ctx, "num_ctx_need": need, "parallel_rule_choice": best,
                        "serial_despite_setting": serial, "timeout_s": timeout,
                        "timeout_basis": {"configs": solo, "longest_call_s": longest},
                        "hours": hours, "cost_usd": cost}

        print(f"\n== {label}")
        print(f"  E4 num_ctx: {num_ctx} (max prompt + num_predict = {need})")
        print(f"  E5 párhuzamosság, a szabály szerint: {best or '–'}")
        if serial:
            print(f"     FIGYELEM: az Ollama sorosan futtatta: {', '.join(serial)} (a beállított párhuzamosság ellenére);"
                  f" a hívásidejük sorban állást is tartalmaz")
        print(f"  E6 timeout: {timeout} s (a leghosszabb egyedül futó hívás {longest} s, {', '.join(solo)}; × 3, 600–900 s)")
        for n in hours:
            print(f"  E7 {CALLS_PER_MODEL} hívás, {n} szerint ({mine[n]['gpu'].split(',')[0]}): {hours[n]} óra"
                  + (f", ${cost[n]}" if cost[n] is not None else ", óradíj még nincs (nincs rental fájl)"))

    out = {"created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "plan": "docs/PILOT_02_calib_plan_v1.md, 4., 9. és 10. pont (E1–E8)",
           "config_files": {f.relative_to(PILOT).as_posix(): sha256(f) for f in CONFIG_FILES},
           "configs": {n: {k: v for k, v in s.items() if not k.startswith("_")} for n, s in S.items()},
           "output_comparison": diffs, "rules": rules,
           "inputs_sha256": {f: sha256(PILOT / f) for s in S.values() for f in s["_files"]}}
    OUT.mkdir(parents=True, exist_ok=True)
    path, n = OUT / f"calib_r2_eval_{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.json", 1
    while path.exists():
        n += 1
        path = OUT / f"calib_r2_eval_{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}_{n}.json"
    path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nkimenet: {path.relative_to(PILOT)}  (SHA-256 {sha256(path)})")


if __name__ == "__main__":
    main()
