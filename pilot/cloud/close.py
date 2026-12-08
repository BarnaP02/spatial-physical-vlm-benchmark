"""PILOT_02 – felhő: lezáró (helyben fut; docs/PILOT_02_cloud_plan_v1.md, W1, W3–W5, W7).

    export LAMBDA_API_KEY=...      # W5: csak környezeti változóban; a szkript sosem írja ki, sosem naplózza
    python pilot/cloud/close.py --host <ssh-álnév> --instance-id <példány-id> [--configs …] [--only C1 C2]

Sorrend:
  1. a példány adatai az API-ból; az SSH-álnév címe egyezzen a példány IP-jével (nehogy mást szüntessünk meg)
  2. végső szinkron a helyi pilot/runs/ mappába (W1: csak a fehérlista, --delete és lock fájlok nélkül)
  3. W3: a launcher nem fut; a konfigurációs fájl minden futásának megvan minden szelete; a gépen a
     status.py --check szerint minden teljes és hibátlan; minden távoli fájl SHA-256-ja egyezik a helyivel
  4. W4: a megszüntetéshez be kell gépelni: igen
  5. terminate az API-n át → cloud/out/rental_<idő>.json és egy kész run_log-sor (W7; a run_logba nem ír)
Ha egy feltétel nem teljesül, nem szüntet meg (kilépési kód 1); ilyenkor a Lambda konzolon lehet kézzel.

Szinkronvédelem: egy helyi fájlt csak akkor ír felül, ha ez a bérlés hozta létre (lista: cloud/out/sync_<példány>.txt).
Ha egy régebbi, helyben már meglévő fájl változna, a szinkron megáll (a lezárt eredmények nem íródnak felül).
"""
import argparse
import hashlib
import json
import math
import os
import shlex
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

PILOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PILOT / "pipeline"))
from run import CONFIG_PHASES, OUT_DIRS, V3_PHASES, safe_name   # a kimeneti mappák és fájlnevek egy helyen, a run.py-ban

RUNS = PILOT / "runs"
OUT = PILOT / "cloud" / "out"
SYNC_DIRS = ["calib_r2", "pc_r2", "pc_alt_r2", "main_r2", "_env", "_logs", "_vram",
             *V3_PHASES]   # W1; a V3 szakaszok 2026-11-22-én pótolva (enélkül a nagy futtatás eredménye nem szinkronizálódott)
API_BASE = "https://cloud.lambda.com/api/v1"           # run_log, 2026-11-04: az OpenAPI 1.10.0 szervere
# csak az a folyamat, amelynek a parancssora „…python… [valami/]cloud/launch.py”-val kezdődik; a ^ miatt
# nem illeszkedik a minket hívó shellre, és egy tmux-ra sem, amelynek a parancssorában ott a launch.py szövege
LAUNCHER = r"^[^ ]*python[^ ]* ([^ ]*/)?cloud/launch\.py"
SSH_OPTS = ["-o", "BatchMode=yes", "-o", "ConnectTimeout=20"]   # jelszót sosem kér; 20 s után feladja


def now():
    return datetime.now(timezone.utc)


def stamp():
    return now().strftime("%Y%m%dT%H%M%SZ")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


# ------------------------------------------------------------------ a gép SSH-n
class Machine:
    """A bérelt gép: minden parancs a távoli pilot/ mappában fut."""

    def __init__(self, host, remote_dir):
        self.host, self.remote_dir = host, remote_dir

    def run(self, command, ok_codes=(0,)):
        r = subprocess.run(["ssh", *SSH_OPTS, self.host, f"cd {shlex.quote(self.remote_dir)} && {command}"],
                           capture_output=True, text=True)
        if r.returncode not in ok_codes:          # a 255 az SSH saját hibája (nincs kapcsolat)
            raise RuntimeError(f"ssh {self.host}: kilépési kód {r.returncode}: {r.stderr.strip()[-300:]}")
        return r

    def ip(self):
        """Az álnév mögötti cím (ssh -G: a ~/.ssh/config szerint), IP-re feloldva."""
        out = subprocess.run(["ssh", "-G", self.host], capture_output=True, text=True, check=True).stdout
        hostname = next(l.split()[1] for l in out.splitlines() if l.startswith("hostname "))
        return socket.gethostbyname(hostname)

    def launcher_running(self):
        return self.run(f"pgrep -f '{LAUNCHER}' > /dev/null", ok_codes=(0, 1)).returncode == 0

    def tmux_running(self, session):
        return self.run(f"tmux has-session -t {shlex.quote(session)} 2> /dev/null", ok_codes=(0, 1)).returncode == 0

    def status(self, phase, check=False):
        """A gépen futó status.py: (kilépési kód, kimenet). A --check kódja 0, ha minden teljes és hibátlan (Z4)."""
        r = self.run(f".venv/bin/python pipeline/status.py --phase {phase}" + (" --check" if check else ""),
                     ok_codes=(0, 1))
        return r.returncode, r.stdout

    def hashes(self):
        """A szinkronizált mappák minden fájljának SHA-256-ja a gépen: {út a runs/-hoz képest: hash}."""
        dirs = " ".join(SYNC_DIRS)
        r = self.run(f"cd runs && for d in {dirs}; do [ -d \"$d\" ] && find \"$d\" -type f ! -name '*.lock' -print0; "
                     f"done | xargs -0 -r sha256sum")
        return {line[66:]: line[:64] for line in r.stdout.splitlines()}   # "<64 hex>  <út>"


# ------------------------------------------------------------------ szinkron (W1) védelemmel
def rsync(host, remote_dir, dry):
    cmd = ["rsync", "-a", "--itemize-changes", "--exclude=*.lock"]     # a lock helyben „fut”-nak látszana
    cmd += [f"--include=/{d}/***" for d in SYNC_DIRS] + ["--exclude=*"]   # csak a fehérlista (W1)
    cmd += ["--dry-run"] if dry else []
    cmd += ["-e", shlex.join(["ssh", *SSH_OPTS]), f"{host}:{remote_dir}/runs/", f"{RUNS}/"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"rsync: kilépési kód {r.returncode}: {r.stderr.strip()[-300:]}")
    # --itemize-changes: ">f+++++++++ út" = új fájl, ">f.st...... út" = meglévő fájl változik
    return [(l[:11], l[12:]) for l in r.stdout.splitlines() if l.startswith(">f")]


def sync(host, remote_dir, instance_id):
    """W1: a gép runs/ fehérlistás mappái → helyi pilot/runs/. Visszaadja, hány fájl változott."""
    state = OUT / f"sync_{instance_id}.txt"            # ennek a bérlésnek a helyben létrehozott fájljai
    ours = set(state.read_text(encoding="utf-8").splitlines()) if state.exists() else set()
    foreign = [p for flags, p in rsync(host, remote_dir, dry=True) if "+++" not in flags and p not in ours]
    if foreign:
        raise SystemExit("A szinkron olyan helyi fájlt írna felül, amely nem ebből a bérlésből jött – megálltam:\n  "
                         + "\n  ".join(foreign))
    changed = rsync(host, remote_dir, dry=False)
    created = [p for flags, p in changed if "+++" in flags]
    if created:
        OUT.mkdir(parents=True, exist_ok=True)
        with open(state, "a", encoding="utf-8") as f:
            f.write("".join(p + "\n" for p in created))
    return len(changed)


# ------------------------------------------------------------------ mi a „kész” (W3)
def expected_runs(configs_file, only):
    """A konfigurációs fájl futásai: [(konfig, szakasz, modell, think, szeletek)], a launch.py szerint."""
    spec = json.loads(Path(configs_file).read_text(encoding="utf-8"))
    out = []
    for cfg in spec["configs"]:
        if only and cfg["name"] not in only:
            continue
        for r in cfg["runs"]:
            r = spec["defaults"] | r
            out.append((cfg["name"], r["phase"], r["model"], r["think"], r["shards"]))
    if only and {c for c, *_ in out} != set(only):
        raise SystemExit(f"Nincs ilyen konfiguráció: {', '.join(sorted(set(only) - {c for c, *_ in out}))}")
    return out


def missing_files(runs):
    """A helyben (szinkron után) hiányzó meta fájlok; a nevek a run.py szerint (R8, S3, S6)."""
    missing = []
    for cfg, phase, model, think, shards in runs:
        folder = OUT_DIRS[phase] / cfg if phase in CONFIG_PHASES else OUT_DIRS[phase]
        name = safe_name(model) + ("" if think == "false" else f"__think-{think}")
        names = [name] if shards == 1 else [f"{name}__shard-{k}-of-{shards}" for k in range(1, shards + 1)]
        missing += [(folder / f"{n}.meta.json").relative_to(PILOT).as_posix() for n in names
                    if not (folder / f"{n}.meta.json").exists()]
    return missing


def check_done(m, runs):
    """W3: {feltétel: teljesül-e} és a kiírandó részletek."""
    checks, notes = {}, []
    checks["launcher nem fut"] = not m.launcher_running()
    missing = missing_files(runs)
    checks["minden futás megvan"] = not missing
    notes += [f"hiányzik: {p}" for p in missing]
    status_ok = True
    for phase in dict.fromkeys(p for _, p, *_ in runs):
        code, text = m.status(phase, check=True)
        notes.append(text.rstrip())
        status_ok &= code == 0
    checks["status.py: teljes, hibátlan"] = status_ok
    return checks, notes


def compare_hashes(remote):
    """A távoli fájlok közül azok, amelyek helyben hiányoznak vagy mások."""
    return [p for p, h in sorted(remote.items()) if not (RUNS / p).is_file() or sha256(RUNS / p) != h]


# ------------------------------------------------------------------ Lambda API (W5)
_last_call = [0.0]


def api(base, method, path, body=None):
    """Egy API-hívás; a kulcs csak a fejlécbe kerül. Kéréskorlát kb. 1/s, a 429-re kétszer újrapróbál."""
    key = os.environ.get("LAMBDA_API_KEY")
    if not key:
        raise SystemExit("Nincs beállítva a LAMBDA_API_KEY környezeti változó.")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base + path, data=data, method=method,
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                                          "User-Agent": "pilot-close"})
    for attempt in range(3):
        time.sleep(max(0.0, _last_call[0] + 1.1 - time.monotonic()))
        _last_call[0] = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)["data"]
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 2:
                time.sleep(2)
                continue
            raise SystemExit(f"Lambda API {method} {path}: HTTP {e.code}: {e.read()[:300].decode(errors='replace')}")


def cost(info, end):
    """Becslés: percenkénti számlázás a first_healthy-től a megszüntetésig (run_log, 2026-11-04)."""
    if not info.get("first_healthy"):
        return None
    start = datetime.fromisoformat(info["first_healthy"].replace("Z", "+00:00"))
    minutes = math.ceil((end - start).total_seconds() / 60)
    price = info["instance_type"]["price_cents_per_hour"]
    return {"first_healthy": info["first_healthy"], "end": end.isoformat(), "minutes": minutes,
            "price_cents_per_hour": price, "usd_estimate": round(minutes * price / 6000, 2)}


def new_file(folder, stem, ext):
    folder.mkdir(parents=True, exist_ok=True)
    path, n = folder / f"{stem}{ext}", 1
    while path.exists():
        n += 1
        path = folder / f"{stem}_{n}{ext}"
    return path


# ------------------------------------------------------------------ a lezárás
def close(a, confirm=True):
    """1–5. lépés. True, ha megszüntette; False, ha nem (feltétel nem teljesül vagy nem gépelt igent)."""
    if not os.environ.get("LAMBDA_API_KEY"):          # előbb ez, hogy ne a végén derüljön ki
        raise SystemExit("Nincs beállítva a LAMBDA_API_KEY környezeti változó.")
    runs = expected_runs(a.configs, a.only)
    m = Machine(a.host, a.remote_dir)

    info = api(a.api_base, "GET", f"/instances/{a.instance_id}")                       # 1.
    print(f"példány: {info.get('name')} {info['instance_type']['name']} {info['region']['name']} "
          f"{info.get('ip')} – {info['status']}")
    if m.ip() != info.get("ip"):
        raise SystemExit(f"Az SSH-álnév ({a.host} → {m.ip()}) nem ennek a példánynak a címe – nem folytatom.")

    print(f"szinkron: {sync(a.host, a.remote_dir, a.instance_id)} fájl változott")         # 2.
    checks, notes = check_done(m, runs)                                                # 3.
    remote = m.hashes()
    bad = compare_hashes(remote)
    checks["SHA-256 egyezik"] = not bad
    print("\n".join(notes + [f"SHA-256 eltér vagy hiányzik: {p}" for p in bad]))
    print(f"{len(remote)} távoli fájl összevetve")
    for name, ok in checks.items():
        print(f"  [{'x' if ok else ' '}] {name}")
    if not all(checks.values()):
        print("Nem szüntetem meg: egy feltétel nem teljesül (W3). Ha mégis le kell állítani: Lambda konzol.")
        return False

    est = cost(info, now())
    print(f"eddig kb. {est['minutes']} perc, ${est['usd_estimate']}" if est else "a first_healthy hiányzik")
    if confirm and input("Megszüntetés (a lemez törlődik). Írd be, hogy igen: ").strip() != "igen":   # 4. (W4)
        print("Nem szüntettem meg.")
        return False

    end = now()                                                                         # 5.
    res = api(a.api_base, "POST", "/instance-operations/terminate", {"instance_ids": [a.instance_id]})
    terminated = any(t.get("id") == a.instance_id for t in res.get("terminated_instances", []))
    after = api(a.api_base, "GET", f"/instances/{a.instance_id}").get("status")
    rental = {"instance": {k: info.get(k) for k in ("id", "name", "ip")}
              | {"type": info["instance_type"]["name"], "region": info["region"]["name"]},
              "configs_file": Path(a.configs).resolve().relative_to(PILOT).as_posix(),
              "configs_file_sha256": sha256(a.configs), "only": a.only,
              "checks": checks, "terminated": terminated, "status_after": after,
              "terminate_requested_at": end.isoformat(), "cost": cost(info, end),
              "auto_terminate": not confirm, "remote_sha256": remote}
    path = new_file(OUT, f"rental_{stamp()}", ".json")
    path.write_text(json.dumps(rental, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    c = rental["cost"] or {}
    print(f"megszüntetve: {terminated} (állapot: {after}); {path.relative_to(PILOT)}")
    print("\nrun_log-sor (W7, kézzel másold be):")
    print(f"- **{end:%Y-%m-%d} – bérlés lezárva** (close.py{', automatikusan' if not confirm else ''}): "
          f"{rental['instance']['type']}, {rental['instance']['region']}, {c.get('minutes')} perc, "
          f"becsült költség ${c.get('usd_estimate')} ({c.get('price_cents_per_hour')} cent/óra); "
          f"{len(remote)} fájl SHA-256-ja egyezik; `cloud/out/{path.name}` (SHA-256 {sha256(path)}).")
    return terminated


def add_common_args(ap):
    ap.add_argument("--host", required=True, help="SSH-álnév a ~/.ssh/config-ban (W6)")
    ap.add_argument("--instance-id", required=True, help="a Lambda példány azonosítója")
    ap.add_argument("--configs", default=PILOT / "cloud" / "configs_calib.json", type=Path,
                    help="a launch.py-nak adott konfigurációs fájl (ebből tudjuk, mi a „kész”)")
    ap.add_argument("--only", nargs="+", default=None, help="ha a launch.py is --only-val futott")
    ap.add_argument("--remote-dir", default="pilot", help="a pilot/ mappa a gépen (a home-hoz képest)")
    ap.add_argument("--api-base", default=API_BASE, help="teszthez")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    add_common_args(ap)
    a = ap.parse_args()
    sys.exit(0 if close(a) else 1)


if __name__ == "__main__":
    main()
