"""PILOT_02 – felhő: indító szkript a bérelt gépen (docs/PILOT_02_cloud_plan_v1.md, U1–U9).

A gépen, a pilot/ mappában, tmuxban (hogy az SSH megszakadása ne állítsa le):
    tmux new -s pilot
    .venv/bin/python cloud/launch.py cloud/configs_calib.json            # minden konfiguráció, sorban
    .venv/bin/python cloud/launch.py cloud/configs_calib.json --only C4  # csak a megnevezettek

Konfigurációnként (U1):
  1. Ollama újraindítása a konfiguráció beállításaival (U2)
  2. VRAM-figyelő: nvidia-smi 1 s-onként → runs/_vram/<szakasz>_<konfig>_<idő>.csv (U5)
  3. bemelegítés: üres kérés modellenként, ugyanazokkal a betöltési beállításokkal, mint a mérés (U3)
  4. N szelet: run.py --shard K/N külön folyamatokban, saját naplóval (U4)
  5. várakozás → a figyelő és az Ollama leáll → összefoglaló: runs/_env/launch_<konfig>_<idő>.json
Ha egy szelet hibával lép ki, a következő konfiguráció nem indul (U8). Fájlt soha nem ír felül.
"""
import argparse
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

PILOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PILOT / "pipeline"))
from run import MODEL_OPTIONS, raise_interrupt   # a betöltési beállítások egy helyen, a run.py-ban (U3)

HOST = "http://localhost:11434"
OLLAMA_MODELS = Path.home() / "ollama_models"    # ugyanaz, mint a setup.sh-ban
FIXED_ENV = {"OLLAMA_KEEP_ALIVE": "-1",          # U2: ne kerüljön ki a modell a memóriából futás közben
             "OLLAMA_MODELS": str(OLLAMA_MODELS)}


def now():
    return datetime.now(timezone.utc)


def stamp():
    return now().strftime("%Y%m%dT%H%M%SZ")


def new_file(folder, stem, ext):
    """Új, még nem létező fájl útja (_2, _3 … utótag, ha kell)."""
    folder.mkdir(parents=True, exist_ok=True)
    path, n = folder / f"{stem}{ext}", 1
    while path.exists():
        n += 1
        path = folder / f"{stem}_{n}{ext}"
    return path


def api(path, body=None, timeout=60):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(HOST + path, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def server_up():
    try:
        api("/api/version", timeout=2)
        return True
    except OSError:
        return False


def start_ollama(settings, log_path):
    """U2: új szerver a konfiguráció beállításaival; ha már fut egy, az hiba (nem tudnánk, mivel fut)."""
    if server_up():
        raise SystemExit("Már fut egy Ollama a 11434-es porton – állítsd le, mielőtt indítasz.")
    env = os.environ | FIXED_ENV | {k: str(v) for k, v in settings.items()}
    log = open(log_path, "w", encoding="utf-8")
    proc = subprocess.Popen(["ollama", "serve"], env=env, stdout=log, stderr=subprocess.STDOUT)
    for _ in range(60):
        if server_up():
            return proc
        time.sleep(1)
    proc.terminate()
    raise SystemExit("Az Ollama 60 s alatt nem indult el.")


def stop(proc, wait=30):
    if proc and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(wait)
        except subprocess.TimeoutExpired:
            proc.kill()


def warm_up(model, num_ctx):
    """U3: üres üzenetlista = csak betöltés (Ollama API-dokumentáció, „Load a model”).
    Ugyanazok a betöltési beállítások kellenek, mint a mérésnél, különben az első hívás újratölt."""
    t0 = time.monotonic()
    api("/api/chat", {"model": model, "messages": [], "keep_alive": -1,
                      "options": MODEL_OPTIONS.get(model, {}) | {"num_ctx": num_ctx}}, timeout=1800)
    return round(time.monotonic() - t0, 1)


def run_cmd(cfg_name, run, k, n):
    cmd = [sys.executable, str(PILOT / "pipeline" / "run.py"),
           "--phase", run["phase"], "--backend", "ollama", "--model", run["model"],
           "--repeats", str(run["repeats"]), "--think", run["think"],
           "--num-predict", str(run["num_predict"]), "--num-ctx", str(run["num_ctx"]),
           "--timeout", str(run["timeout"])]
    if run["phase"] == "calib_r2":
        cmd += ["--config", cfg_name]
    if run.get("types"):                         # alt szakasz (pc_alt_r2): a run.py kötelezően kéri (S2)
        cmd += ["--types", *run["types"]]
    if n > 1:                                    # 1 szeletnél nincs --shard: a fájlnév és a meta a megszokott
        cmd += ["--shard", f"{k}/{n}"]
    return cmd


def launch(cfg, defaults, cfg_sha):
    name = cfg["name"]
    runs = [defaults | r for r in cfg["runs"]]
    phase = runs[0]["phase"]
    summary = {"config": name, "config_file_sha256": cfg_sha, "ollama_settings": cfg["ollama"] | FIXED_ENV,
               "runs": runs, "started_at": now().isoformat()}
    print(f"\n=== {name} ({now():%H:%M:%S} UTC) ===", flush=True)

    logs = PILOT / "runs" / "_logs" / phase / name
    logs.mkdir(parents=True, exist_ok=True)
    server = vram = None
    procs = []
    try:
        server = start_ollama(cfg["ollama"], new_file(logs, f"ollama_{stamp()}", ".log"))
        vram_path = new_file(PILOT / "runs" / "_vram", f"{phase}_{name}_{stamp()}", ".csv")
        vram = subprocess.Popen(["nvidia-smi", "--query-gpu=timestamp,memory.used,utilization.gpu",
                                 "--format=csv", "-l", "1"], stdout=open(vram_path, "w"), stderr=subprocess.DEVNULL)
        summary["vram_csv"] = vram_path.relative_to(PILOT).as_posix()

        summary["warm_up_s"] = {}
        for model in dict.fromkeys(r["model"] for r in runs):           # modellenként egyszer
            summary["warm_up_s"][model] = warm_up(model, runs[0]["num_ctx"])
            print(f"bemelegítés: {model} {summary['warm_up_s'][model]} s", flush=True)
        summary["loaded"] = api("/api/ps").get("models")                # méret, VRAM, kontextus a betöltés után

        summary["measure_started_at"] = now().isoformat()               # F7: innen számít az idő
        t0 = time.monotonic()
        for run in runs:
            for k in range(1, run["shards"] + 1):
                log = new_file(logs, f"{run['model'].replace(':', '_')}_shard-{k}-of-{run['shards']}_{stamp()}", ".log")
                cmd = run_cmd(name, run, k, run["shards"])
                procs.append((cmd, log, subprocess.Popen(cmd, cwd=PILOT, stdout=open(log, "w"),
                                                         stderr=subprocess.STDOUT)))
        print(f"{len(procs)} szelet fut; naplók: {logs.relative_to(PILOT)}", flush=True)
        for _, _, p in procs:
            p.wait()
        summary["wall_s"] = round(time.monotonic() - t0, 1)
    except KeyboardInterrupt:
        summary["interrupted"] = True
        for _, _, p in procs:
            if p.poll() is None:
                p.send_signal(signal.SIGTERM)           # a run.py ST3 szerint áll le, a lock törlődik
        for _, _, p in procs:
            p.wait()
    finally:
        summary["shards"] = [{"cmd": c, "log": l.relative_to(PILOT).as_posix(), "exit": p.returncode}
                             for c, l, p in procs]
        summary["ended_at"] = now().isoformat()
        stop(vram)
        stop(server)
        out = new_file(PILOT / "runs" / "_env", f"launch_{name}_{stamp()}", ".json")
        out.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"összefoglaló: {out.relative_to(PILOT)}", flush=True)

    if summary.get("interrupted"):
        print(f"{name}: MEGSZAKÍTVA", flush=True)
        return None
    ok = all(s["exit"] == 0 for s in summary["shards"])
    print(f"{name}: {'kész' if ok else 'HIBA'}; falióra {summary.get('wall_s')} s", flush=True)
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config_file", type=Path)
    ap.add_argument("--only", nargs="+", default=None, help="csak ezek a konfigurációk, a fájl sorrendjében")
    a = ap.parse_args()
    signal.signal(signal.SIGTERM, raise_interrupt)   # a kill is úgy álljon le, mint a Ctrl+C (run.py ST3)

    spec = json.loads(a.config_file.read_text(encoding="utf-8"))
    cfg_sha = hashlib.sha256(a.config_file.read_bytes()).hexdigest()
    configs = spec["configs"]
    if a.only:
        unknown = set(a.only) - {c["name"] for c in configs}
        if unknown:
            raise SystemExit(f"Nincs ilyen konfiguráció: {', '.join(sorted(unknown))}")
        configs = [c for c in configs if c["name"] in a.only]

    for cfg in configs:
        ok = launch(cfg, spec["defaults"], cfg_sha)
        if ok is None:
            raise SystemExit(f"{cfg['name']} megszakítva – a többi konfiguráció nem indul.")
        if not ok:
            raise SystemExit(f"{cfg['name']} nem futott le hibátlanul – a többi konfiguráció nem indul (U8).")
    print("\nMinden konfiguráció kész.", flush=True)


if __name__ == "__main__":
    main()
