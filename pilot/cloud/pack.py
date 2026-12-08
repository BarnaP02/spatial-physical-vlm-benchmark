"""PILOT_02 – felhő, 1. darab: csomagoló (docs/PILOT_02_cloud_plan_v1.md, P1–P6).

Megírja, mi kerül fel a bérelt gépre, és mindegyik fájl SHA-256 lenyomatát.
Semmit nem másol (P5); a feltöltést az rsync végzi a kiírt fájllistával:

    python pilot/cloud/models.py ref                       # → cloud/out/models_ref_<idő>.json
    python pilot/cloud/pack.py --models-ref pilot/cloud/out/models_ref_<idő>.json
    rsync -a --files-from=<lista> pilot/ <gép>:pilot/
    # a gépen: cd pilot && bash cloud/setup.sh <hash-lista> <modellreferencia>

Kimenet, mindig új időbélyeges fájlba (P5):
    out/manifest_<idő>.sha256   sha256sum-formátum: "<hash>  <út>"   (P3)
    out/files_<idő>.txt         ugyanazok az utak, soronként, az rsync --files-from-hoz
Az utak a pilot/ mappához képest relatívak, ahogy a run.py keresi őket (P2).
"""
import argparse
import hashlib
import sys
from datetime import datetime, timezone
from pathlib import Path

PILOT = Path(__file__).resolve().parent.parent    # .../pilot

# P1: egyes fájlok és teljes mappák; a régi runs/ eredmények szándékosan nincsenek benne
FILES = ["pipeline/run.py", "pipeline/status.py", "pipeline/questions_v2.json",
         "cloud/setup.sh", "cloud/models.py",       # a gépen futó felhős szkriptek (S2)
         "cloud/launch.py", "cloud/configs_calib.json",   # indító és a kalibráció konfigurációi (U1)
         "cloud/configs_calib2.json",                     # második kalibráció (calib plan 10. pont, K1)
         "cloud/configs_calib_gpucheck.json",             # GPU-ellenőrzés, ha nem A100 (K4)
         "cloud/configs_r2_glimmer.json",                 # Glimmer-mérés a mostani itemeken (2026-11-16)
         "pipeline/questions_v3.json",                    # a nagy futtatás kérdései (2026-11-22)
         "cloud/configs_v3_glimmer.json"]                 # a nagy futtatás konfigurációja (2026-11-22)
DIRS = ["items/v2", "images/v1", "runs/order_v1", "runs/order_think_probe_v1",
        "items/v3", "images/v3", "runs/order_v3"]          # a nagy futtatás (2026-11-22)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):  # 1 MB-os darabokban, a nagy képek miatt
            h.update(block)
    return h.hexdigest()


def collect(extra=()):
    """A feltöltendő fájlok relatív útjai, rendezve. Hiányzó elemnél hibát dob (P6)."""
    files = list(FILES) + list(extra)
    missing = [p for p in files if not (PILOT / p).is_file()] + [d for d in DIRS if not (PILOT / d).is_dir()]
    if missing:
        raise SystemExit(f"Hiányzik: {', '.join(missing)} – nem írok listát.")
    paths = files
    for d in DIRS:
        files = [p for p in (PILOT / d).rglob("*") if p.is_file()]
        if not files:
            raise SystemExit(f"Üres mappa: {d} – nem írok listát.")
        paths += [p.relative_to(PILOT).as_posix() for p in files]
    return sorted(paths)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--models-ref", type=Path, required=True,
                    help="a models.py ref kimenete (S2); a pilot/ mappán belül kell lennie")
    ap.add_argument("--out", type=Path, default=PILOT / "cloud" / "out", help="kimeneti mappa (teszthez)")
    a = ap.parse_args()

    try:
        ref = a.models_ref.resolve().relative_to(PILOT).as_posix()
    except ValueError:
        raise SystemExit(f"A modellreferencia nem a pilot/ mappában van: {a.models_ref}")
    paths = collect([ref])                             # előbb minden ellenőrzés, csak utána írunk (P6)
    lines = [f"{sha256(PILOT / p)}  {p}\n" for p in paths]

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    a.out.mkdir(parents=True, exist_ok=True)
    manifest, filelist = a.out / f"manifest_{stamp}.sha256", a.out / f"files_{stamp}.txt"
    if manifest.exists() or filelist.exists():         # P5: soha nem írunk felül
        raise SystemExit(f"Már létezik: {manifest.name} – várj egy másodpercet, és futtasd újra.")
    manifest.write_text("".join(lines), encoding="utf-8")
    # a hash-lista önmagát nem tartalmazhatja, de fel kell mennie: a fájllistába bekerül
    upload = paths + [manifest.resolve().relative_to(PILOT).as_posix()] if manifest.resolve().is_relative_to(PILOT) else paths
    filelist.write_text("".join(p + "\n" for p in upload), encoding="utf-8")

    print(f"{len(paths)} fájl, {sum((PILOT / p).stat().st_size for p in paths) / 1e6:.1f} MB")
    print(f"hash-lista: {manifest}  (SHA-256 {sha256(manifest)})")
    print(f"fájllista:  {filelist}")


if __name__ == "__main__":
    sys.exit(main())
