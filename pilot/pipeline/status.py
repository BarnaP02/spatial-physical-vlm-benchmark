"""PILOT_01 – 4. lépés, FT9; PILOT_02 – Z1–Z4: hol tartanak a futások (csak olvas, futás közben is használható).

Futtatás (a pipeline/ mappából):
    python status.py                              # minden szakasz
    python status.py --phase calib_r2             # csak egy szakasz
    python status.py --phase calib_r2 --check     # Z4: kilépési kód 0, ha minden futás teljes és hibátlan

Fájlonként: kész hívások / elvárt, az utolsó sor (pozíció, item, ismétlés), a technikai hibák száma
(amelyeknek az utolsó sora hiba), az időtúllépések száma (T-a: kész, rossz válasz), az átlagos hívásidő és a becsült hátralévő idő.
Z1: a szakaszmappa almappáit (konfigurációk, pl. runs/calib_r2/C1/) is bejárja.
Z3: szeletelt futásnál összesítő sor is: megvan-e minden szelet (1..N, azonos N-nel), és mind teljes, hibátlan.
A teljes táblázat (válasz és magyarázat külön oszlopban) az 5. lépés része.
"""
import argparse
import json
import sys
from pathlib import Path

from run import OUT_DIRS, reps_for, units


def expected(meta):
    """Z2: az elvárt hívásszám. Szelet nélkül az összes. A K/N szelet a teljes lista azon elemeit kapja,
    amelyeknek a 0-tól számolt k sorszámára k mod N = K − 1 (run.py, S4): ez a K−1, K−1+N, … indexek."""
    total = sum(reps_for(meta["phase"], v, meta["repeats"]) for _, _, v in units(meta["phase"], meta["types"]))
    if not meta.get("shard"):
        return total
    k, n = map(int, meta["shard"].split("/"))
    return len(range(k - 1, total, n))


def label(meta):
    """A sor eleje: konfiguráció, modell, gondolkodás, szelet – ami van."""
    text = (f"{meta['config']} " if meta.get("config") else "") + meta["model"]
    text += f" think={meta['think']}" if meta.get("think", False) is not False else ""
    text += f" [{meta['shard']}]" if meta.get("shard") else ""
    return text


def summary(out_path, meta):
    """Egy futás állapota a nyers fájlból és a metából: (kiírandó sor, kész-e hibátlanul)."""
    total = expected(meta)
    raw = out_path.read_text(encoding="utf-8") if out_path.exists() else ""
    rows = [json.loads(line) for line in raw.splitlines() if line.strip()]
    latest = {}
    for row in rows:
        latest[(row["position"], row["rep"])] = row
    errors = sum(1 for r in latest.values() if r["error"] is not None)
    timeouts = sum(1 for r in latest.values() if r.get("timed_out"))   # TA6: kész, de válasz nélkül (T-a)
    times = [r["duration_s"] for r in rows if r["duration_s"] is not None]
    mean = sum(times) / len(times) if times else None
    left = total - len(latest)
    eta = f"{left * mean / 3600:.1f} óra" if mean is not None else "–"
    last = rows[-1] if rows else None
    where = f"{last['position']} {last['item_id']} r{last['rep']}" if last else "–"
    running = out_path.with_suffix(".lock").exists()
    ok = len(latest) == total and errors == 0 and not running
    text = (f"{label(meta):<36} {len(latest):>6}/{total:<6} hibás: {errors:<4} időtúl: {timeouts:<4} "
            f"utolsó: {where:<28} átlag: {f'{mean:.1f} s' if mean is not None else '–':<8} hátra: {eta}"
            f"{'  [fut]' if running else ''}")
    return text, ok


def shard_set(shards):
    """Z3: a fájlok szeletei együtt teljes készletet adnak-e: (rendben-e, megjegyzés).
    Rendben: egyetlen szeletlen fájl, vagy az 1..N szeletek mind, ugyanazzal az N-nel."""
    if shards == [None]:
        return True, "1 fájl"
    if None in shards:
        return False, "szeletlen és szeletelt fájl vegyesen"
    pairs = [tuple(map(int, s.split("/"))) for s in shards]
    ns = sorted({n for _, n in pairs})
    if len(ns) > 1:
        return False, f"eltérő N: {ns}"
    ks = sorted(k for k, _ in pairs)
    if ks != list(range(1, ns[0] + 1)):
        return False, f"szeletek: {ks} / {ns[0]}"
    return True, f"{ns[0]} szelet"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--phase", choices=sorted(OUT_DIRS), default=None, help="csak ez a szakasz")
    ap.add_argument("--check", action="store_true", help="Z4: kilépési kód 0, ha minden teljes és hibátlan")
    a = ap.parse_args()

    found, all_ok = False, True
    for phase in [a.phase] if a.phase else list(OUT_DIRS):
        folder = Path(OUT_DIRS[phase])
        # Z1: a szakaszmappa és egy szinttel lejjebb a konfigurációk mappái
        metas = sorted(folder.glob("*.meta.json")) + sorted(folder.glob("*/*.meta.json")) if folder.exists() else []
        if not metas:
            continue
        found = True
        print(f"== {phase}")
        groups = {}                     # (konfiguráció, modell, gondolkodás) → [(meta, kész-e)]
        for m in metas:
            meta = json.loads(m.read_text(encoding="utf-8"))
            text, ok = summary(m.with_name(m.name.replace(".meta.json", ".jsonl")), meta)
            print("  " + text)
            key = (meta.get("config"), meta["model"], meta.get("think", False))
            groups.setdefault(key, []).append((meta, ok))
        for entries in groups.values():
            set_ok, note = shard_set([meta.get("shard") for meta, _ in entries])
            ok = set_ok and all(ok for _, ok in entries)
            all_ok &= ok
            if note != "1 fájl":        # Z3: összesítő sor, ha több fájlból áll vagy szeletelt
                meta = dict(entries[0][0], shard=None)
                print(f"  {'= ' + label(meta):<36} {'teljes' if ok else 'NEM TELJES'} ({note})")

    if a.check:                         # Z4: üres eredmény sem „kész”
        ok = found and all_ok
        print("ellenőrzés: " + ("minden teljes és hibátlan" if ok else "NEM teljes" if found else "nincs futás"))
        sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
