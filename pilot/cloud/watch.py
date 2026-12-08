"""PILOT_02 – felhő: figyelő (helyben fut; docs/PILOT_02_cloud_plan_v1.md, W1, W2, W4, L6).

    python pilot/cloud/watch.py --host <ssh-álnév> --instance-id <példány-id> [--auto-terminate]

Indítsd a launch.py után. Percenként (--every):
  - szinkron a helyi pilot/runs/ mappába, a close.py-val azonos módon és védelemmel (W1)
  - W2: elakadás, ha 15 perce (--stall) egyik .jsonl sem nőtt, vagy ha a launcher (illetve a tmux-munkamenet)
    nem fut, de a futás nincs kész → asztali értesítés (notify-send) és sor a terminálban
  - kész, ha a launcher nem fut, és a close.py feltételei közül a futásokra vonatkozók teljesülnek → értesítés;
    --auto-terminate esetén a close.py lépései, az „igen” begépelése nélkül (W4; alapból ki van kapcsolva)
Óránként (L6): a gépen futó status.py kimenete. Ctrl+C-vel áll le; a gépet magától csak --auto-terminate-tel szünteti meg.
"""
import argparse
import os
import subprocess
import time

from close import RUNS, Machine, add_common_args, check_done, close, expected_runs, now, sync


def notify(title, text, urgent=False):
    print(f"[{now():%H:%M:%S}] {title}: {text}", flush=True)
    try:
        subprocess.run(["notify-send", "-u", "critical" if urgent else "normal", title, text], timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        pass                                      # értesítés nélkül is megy, a terminálban látszik


def jsonl_size(phases):
    """A szakaszmappák .jsonl fájljainak összmérete helyben: ha nő, halad a futás."""
    return sum(p.stat().st_size for ph in phases for p in (RUNS / ph).rglob("*.jsonl"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    add_common_args(ap)
    ap.add_argument("--every", type=float, default=60, help="másodperc két kör között")
    ap.add_argument("--stall", type=float, default=15, help="W2: ennyi perc új sor nélkül = elakadás")
    ap.add_argument("--tmux", default="pilot", help="a tmux-munkamenet neve a gépen")
    ap.add_argument("--auto-terminate", action="store_true", help="W4: kész futásnál megszüntetés igen nélkül")
    a = ap.parse_args()
    if a.auto_terminate and not os.environ.get("LAMBDA_API_KEY"):
        raise SystemExit("--auto-terminate: nincs beállítva a LAMBDA_API_KEY környezeti változó.")

    runs = expected_runs(a.configs, a.only)
    phases = list(dict.fromkeys(p for _, p, *_ in runs))
    m = Machine(a.host, a.remote_dir)
    last_size, last_growth, stalled, failures = None, time.monotonic(), False, 0
    next_hourly = time.monotonic()                # az első összefoglaló rögtön
    try:
        while True:
            try:
                changed = sync(a.host, a.remote_dir, a.instance_id)
                size = jsonl_size(phases)
                if size != last_size:
                    last_size, last_growth = size, time.monotonic()
                checks, _ = check_done(m, runs)
                tmux = m.tmux_running(a.tmux)
                failures = 0
            except RuntimeError as e:             # SSH vagy rsync hiba: lehet átmeneti
                failures += 1
                print(f"[{now():%H:%M:%S}] hiba ({failures}.): {e}", flush=True)
                if failures == 3:
                    notify("pilot: nem érem el a gépet", str(e)[:200], urgent=True)
                time.sleep(a.every)
                continue

            if all(checks.values()):
                notify("pilot: KÉSZ", "minden futás teljes és hibátlan")
                if a.auto_terminate:
                    close(a, confirm=False)
                else:
                    print(f"Lezárás: python pilot/cloud/close.py --host {a.host} --instance-id {a.instance_id}"
                          + (f" --configs {a.configs}" if a.configs else "") + (f" --only {' '.join(a.only)}" if a.only else ""))
                return

            idle = (time.monotonic() - last_growth) / 60
            reasons = ([f"{idle:.0f} perce nincs új sor"] if idle >= a.stall else []) \
                + ([] if not checks["launcher nem fut"] else ["a launcher nem fut, de a futás nincs kész"]) \
                + ([] if tmux else [f"a tmux-munkamenet ({a.tmux}) nem fut"])
            if reasons and not stalled:
                notify("pilot: ELAKADT?", "; ".join(reasons), urgent=True)
            elif not reasons and stalled:
                notify("pilot: újra halad", f"{changed} fájl változott")
            stalled = bool(reasons)
            print(f"[{now():%H:%M:%S}] {changed} fájl változott, .jsonl {size / 1e6:.2f} MB, "
                  f"utolsó növekedés {idle:.0f} perce" + (" – ELAKADT?" if stalled else ""), flush=True)

            if time.monotonic() >= next_hourly:   # L6
                for ph in phases:
                    print(m.status(ph)[1].rstrip(), flush=True)
                next_hourly = time.monotonic() + 3600
            time.sleep(a.every)
    except KeyboardInterrupt:
        print("\nfigyelő leállítva; a gép fut tovább.")
    except SystemExit as e:                       # pl. a szinkronvédelem megállt: a gép fut és számláz tovább
        notify("pilot: a FIGYELŐ LEÁLLT", str(e)[:200], urgent=True)
        raise


if __name__ == "__main__":
    main()
