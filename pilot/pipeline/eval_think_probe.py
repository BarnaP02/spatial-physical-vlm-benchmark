"""PILOT_01 – thinking-próba, 3. darab: technikai kiértékelés (terv 6–7. pont). Csak olvas, fájlt nem ír.

Futtatás (a pipeline/ mappából):  python eval_think_probe.py
Futásonként (modell × think-szint): hívásidő, kimeneti token, gondolkodás hossza, levágás (done_reason = length),
PR6-állapotok (a score.py parse-ával), időtúllépés / hibasor, VRAM-csúcs a futás idejére (runs/think_probe_vram.csv),
és a terv 7. pontjának technikai feltételei. A pontosság csak tájékoztató (terv 2. pont), a v1 párja mellett.
"""
import csv, json, statistics as st
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from score import parse, ITEMS, QUESTIONS, read_jsonl
from run import OUT_DIRS

RUNS = OUT_DIRS["think_probe"]
VRAM = RUNS.parent / "think_probe_vram.csv"
MAIN = OUT_DIRS["main"]


def vram_peak(start, end):
    """A VRAM-napló legnagyobb értéke (MiB) a [start, end] időszakban (az nvidia-smi helyi időt ír)."""
    peak = None
    with open(VRAM, encoding="utf-8") as f:
        for row in csv.reader(f):
            try:
                t = datetime.strptime(row[0].strip(), "%Y/%m/%d %H:%M:%S.%f").astimezone(timezone.utc)
                mib = int(row[1].split()[0])
            except (ValueError, IndexError):
                continue
            if start <= t <= end:
                peak = mib if peak is None else max(peak, mib)
    return peak


def v1_accuracy(model, item_ids, questions, items):
    """A v1 fő futás pontossága ugyanezen itemeken (fő szöveg, az összes ismétlés), tájékoztatásul (b)."""
    path = MAIN / f"{model.replace(':', '_')}.jsonl"
    rows = [r for r in read_jsonl(path) if r["item_id"] in item_ids and r["variant"] == "main" and r["error"] is None]
    hits = [parse(r["response"], questions[items[r["item_id"]]["question"]]["options"])[0] == items[r["item_id"]]["answer"]
            for r in rows]
    return sum(hits) / len(hits)


def main():
    items = {it["item_id"]: it for it in read_jsonl(ITEMS / "items.jsonl")}
    questions = json.loads(QUESTIONS.read_text(encoding="utf-8"))["questions"]
    for meta_path in sorted(RUNS.glob("*.meta.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        rows = read_jsonl(meta_path.with_name(meta_path.name.replace(".meta.json", ".jsonl")))
        ok_rows = [r for r in rows if r["error"] is None]
        status = Counter()
        hits = []
        for r in rows:
            options = questions[items[r["item_id"]]["question"]]["options"]
            answer, s, *_ = parse(r["response"] if r["error"] is None else None, options)
            status[s] += 1
            hits.append(answer == items[r["item_id"]]["answer"])
        dur = [r["duration_s"] for r in ok_rows]
        tok = [r["eval_count"] for r in ok_rows if r.get("eval_count") is not None]
        thk = [r["thinking_chars"] for r in ok_rows]
        cut = sum(r.get("done_reason") == "length" for r in ok_rows)
        leak = sum(1 for r in ok_rows if (r["response"] or "").strip() and
                   not (r["response"] or "").strip().splitlines()[0].lower().lstrip("*_#` ").startswith("answer"))
        start = datetime.fromisoformat(rows[0]["started_at"])
        end = datetime.fromisoformat(meta["stops"][-1]["at"])
        fmt_ok = status["ok"] / len(rows)
        print(f"\n== {meta['model']}  think={meta['think']}  ({len(rows)} hívás, {end - start} alatt)")
        print(f"  hívásidő      medián {st.median(dur):.1f} s   max {max(dur):.1f} s")
        print(f"  kimeneti tok. medián {st.median(tok):.0f}   max {max(tok)}   (num_predict {meta['num_predict']})")
        print(f"  gondolkodás   medián {st.median(thk):.0f} kar.   max {max(thk)}   0 karakteres: {sum(t == 0 for t in thk)}")
        print(f"  levágva {cut}   hiba {len(rows) - len(ok_rows)}   újrapróbás {sum(r['attempts'] > 1 for r in rows)}")
        print(f"  PR6: " + ", ".join(f"{k} {v}" for k, v in status.most_common()) + f"   nem Answer-rel kezdődik: {leak}")
        print(f"  VRAM-csúcs {vram_peak(start, end)} MiB")
        print(f"  pontosság (tájékoztató) {sum(hits) / len(hits):.2f}   v1 ugyanezen itemeken "
              f"{v1_accuracy(meta['model'], {r['item_id'] for r in rows}, questions, items):.2f}")
        usable = fmt_ok >= 0.95 and cut / len(rows) <= 0.05 and len(rows) == len(ok_rows)
        print(f"  terv 7.: formátum {fmt_ok:.0%} (≥ 95%), levágás {cut / len(rows):.0%} (≤ 5%), "
              f"hiba {len(rows) - len(ok_rows)} → {'HASZNÁLHATÓ' if usable else 'NEM használható'}")


if __name__ == "__main__":
    main()
