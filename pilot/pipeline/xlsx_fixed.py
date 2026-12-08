"""Reprodukálható .xlsx mentés: az openpyxl mentéskor a pillanatnyi időt írja a docProps/core.xml „modified”
mezőjébe és a zip-bejegyzések időbélyegébe; ez a függvény mentés után mindkettőt rögzített értékre írja át,
így ugyanabból a tartalomból bájtra azonos fájl lesz. (Hiba: 2026-11-26, run_log.)"""
import re
import zipfile
from pathlib import Path

FIXED_ISO = "2026-11-26T00:00:00Z"
FIXED_ZIP = (2026, 11, 26, 0, 0, 0)


def save_reproducible(wb, path):
    path = Path(path)
    tmp = path.with_suffix(".tmp.xlsx")
    wb.save(tmp)
    with zipfile.ZipFile(tmp) as src, zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as dst:
        for name in src.namelist():
            data = src.read(name)
            if name == "docProps/core.xml":
                text = data.decode("utf-8")
                text = re.sub(r"(<dcterms:(created|modified)[^>]*>)[^<]*(</dcterms:\2>)", rf"\g<1>{FIXED_ISO}\g<3>", text)
                data = text.encode("utf-8")
            info = zipfile.ZipInfo(name, date_time=FIXED_ZIP)
            info.compress_type = zipfile.ZIP_DEFLATED
            dst.writestr(info, data)
    tmp.unlink()
