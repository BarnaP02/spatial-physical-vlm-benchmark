"""PILOT_02 – felhő: modellreferencia és -ellenőrzés (docs/PILOT_02_cloud_plan_v1.md, L2, S2, S4, S7).

    helyben, bérlés előtt:     python pilot/cloud/models.py ref
    a gépen (a setup.sh hívja): python cloud/models.py check <ref.json> --manifest … --install-sh-sha … --uv-version …

ref:   a helyi Ollamától lekéri a modellek leírását → cloud/out/models_ref_<idő>.json (új fájl).
check: a gépen ugyanezt lekéri, összeveti a referenciával, és a környezettel együtt
       kiírja: runs/_env/env_<idő>.json. Kilépési kód 1, ha egy releváns réteg eltér.

Összevetés (S2, L2):
  1. a teljes digest (a manifest lenyomata) egyezik → minden réteg egyezik, kész;
  2. ha nem: a súly- és projektorblobok, a sablon és a paraméterek egyezése dönt.
     Ha ezek egyeznek, csak a licenc vagy más metaadat tér el → figyelmeztetés, mehet tovább.
Csak a standard könyvtárat használja, így helyben venv nélkül is fut.
"""
import argparse
import hashlib
import json
import platform
import re
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

PILOT = Path(__file__).resolve().parent.parent
MODELS = ["muse-glimmer:30b"]                           # Glimmer-mérés a mostani itemeken (hallgató, 2026-11-16);
                                                        # korábban: qwen3.8:27b, ornith-1.5:9b, ornith-1.5:35b, muse-glimmer:30b
HOST = "http://localhost:11434"
RELEVANT = ["blobs", "template_sha256", "parameters"]  # L2: súly + projektor, sablon, paraméterek


def now():
    return datetime.now(timezone.utc)


def api(path, body=None):
    """GET, ha nincs törzs; POST JSON-nal, ha van."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(HOST + path, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def describe(name):
    """Egy modell lenyomatai az Ollama API-ból."""
    tags = {m["name"]: m["digest"] for m in api("/api/tags")["models"]}
    if name not in tags:
        raise SystemExit(f"A modell nincs letöltve: {name}")
    show = api("/api/show", {"model": name})
    from_lines = [l for l in show["modelfile"].splitlines() if l.startswith("FROM ")]
    return {
        "digest": tags[name],                                          # a manifest SHA-256-ja
        "blobs": sorted(re.findall(r"sha256-([0-9a-f]{64})", "\n".join(from_lines))),  # súly, projektor
        "template_sha256": hashlib.sha256(show.get("template", "").encode()).hexdigest(),
        "parameters": show.get("parameters") or "",
    }


def compare(ref, cur):
    """('egyezik' | 'csak metaadat' | 'ELTÉR', az eltérő releváns mezők listája)."""
    if cur["digest"] == ref["digest"]:
        return "egyezik", []
    diff = [k for k in RELEVANT if cur[k] != ref[k]]
    return ("ELTÉR" if diff else "csak metaadat"), diff


def sh(cmd):
    """Egy parancs kimenete, vagy None, ha nem fut le (pl. nincs nvidia-smi)."""
    try:
        return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def environment():
    """S4: a gép és a szoftverek adatai."""
    os_release = Path("/etc/os-release")
    pretty = next((l.split("=", 1)[1].strip('"') for l in os_release.read_text().splitlines()
                   if l.startswith("PRETTY_NAME=")), None) if os_release.exists() else None
    smi = sh(["nvidia-smi"]) or ""
    cuda = re.search(r"CUDA (?:UMD )?Version:\s*([\d.]+)", smi)   # régi és új nvidia-smi fejléc
    try:
        from importlib.metadata import version
        requests_version = version("requests")
    except Exception:
        requests_version = None
    return {
        "os": pretty, "kernel": platform.release(), "hostname": platform.node(),
        "gpu": sh(["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"]),
        "cuda": cuda.group(1) if cuda else None,
        "ollama_version": api("/api/version").get("version"),
        "python": sys.version.split()[0], "requests": requests_version,
    }


def new_file(folder, prefix, ext):
    """Új, még nem létező fájl útja (soha nem írunk felül); ugyanabban a másodpercben _2, _3 … utótag."""
    folder.mkdir(parents=True, exist_ok=True)
    stem = f"{prefix}_{now().strftime('%Y%m%dT%H%M%SZ')}"
    path, n = folder / f"{stem}{ext}", 1
    while path.exists():
        n += 1
        path = folder / f"{stem}_{n}{ext}"
    return path


def cmd_ref(a):
    out = {"created": now().isoformat(), "ollama_version": api("/api/version").get("version"),
           "models": {m: describe(m) for m in MODELS}}
    path = new_file(a.out, "models_ref", ".json")
    path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for m, d in out["models"].items():
        print(f"{m}: {d['digest']}")
    print(f"referencia: {path}")


def cmd_check(a):
    ref = json.loads(a.ref.read_text(encoding="utf-8"))
    results, failed = {}, False
    for name, r in ref["models"].items():
        cur = describe(name)
        status, diff = compare(r, cur)
        results[name] = {"status": status, "diff": diff, "current": cur}
        print(f"{name}: {status}" + (f" ({', '.join(diff)})" if diff else ""))
        failed |= status == "ELTÉR"

    env = environment() | {
        "at": now().isoformat(), "uv": a.uv_version, "install_sh_sha256": a.install_sh_sha,
        "manifest": a.manifest.as_posix(), "manifest_sha256": hashlib.sha256(a.manifest.read_bytes()).hexdigest(),
        "models_ref": a.ref.as_posix(), "models_ref_sha256": hashlib.sha256(a.ref.read_bytes()).hexdigest(),
        "models": results, "ok": not failed,
    }
    path = new_file(a.env_dir, "env", ".json")                          # a hibás eredményt is felírjuk
    path.write_text(json.dumps(env, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"környezet: {path}")
    if failed:
        raise SystemExit("Egy releváns réteg eltér – a mérés nem indulhat (S3: a hallgató dönt).")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("ref")
    r.add_argument("--out", type=Path, default=PILOT / "cloud" / "out")
    c = sub.add_parser("check")
    c.add_argument("ref", type=Path)
    c.add_argument("--manifest", type=Path, required=True)
    c.add_argument("--install-sh-sha", default=None)
    c.add_argument("--uv-version", default=None)
    c.add_argument("--env-dir", type=Path, default=PILOT / "runs" / "_env")
    a = ap.parse_args()
    cmd_ref(a) if a.cmd == "ref" else cmd_check(a)


if __name__ == "__main__":
    main()
