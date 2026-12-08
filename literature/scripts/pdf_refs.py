#!/usr/bin/env python3
"""Backward snowball tartalék út: irodalomjegyzék a PDF-ből -> feloldás (arXiv API, majd OpenAlex).

Arra az esetre, ha sem az S2 (kulcs nélkül 429), sem az OpenAlex (arXiv-preprinteknél nincs
referenced_works) nem ad referencialistát. Protokoll v0.4, 5. pont.

  pdf_refs.py arxiv    --round N (--arxiv ID [--pdf PATH] | --from-list FILE) [--no-filter]
  pdf_refs.py openalex --round N (--arxiv ID | --from-list FILE)

A fázis (arxiv): pdftotext -> "References" szakasz -> tételek ->
   (0) témaszűrő: a tétel szövegében van-e CORE_T kifejezés (--no-filter: nincs szűrés; 1. kör magjai)
   (1) már a korpuszban van (candidates.csv cím a tételszövegben) -> csak auditban jelölve, API-hívás nincs
   (2) arXiv-azonosító a szövegben -> arXiv API id_list (magonként egy kötegben)
   (3) arXiv API cím-frázis keresés (ti:"...") a szerzők utáni szegmensre, majd a leghosszabb másikra
   (4) különben: „függő-openalex”
B fázis (openalex): a „függő-openalex” tételek OpenAlex `search` + `title.search` feloldása (napi keret!).
Elfogadás (2) kivételével csak akkor, ha a talált mű normalizált címe (≥ 15 karakter) SZÓ SZERINT benne van
a normalizált tételszövegben. API-hibánál a mag eredménye nem íródik ki (újrafuttatható).

Kimenet: raw/arxiv/SB{N}_{id}_pdfarx_p000.xml, raw/openalex/SB{N}_{id}_pdfoa_p000.json (csak elfogadott művek;
ezt olvassa a build), raw/pdf_refs/{id}_v3a.jsonl / _v3b.jsonl (tételenkénti audit), naplósor: queries.jsonl.
Korábbi változatok (v1, v2: csak OpenAlex) kimenetei érvényesek maradnak.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import harvest as h  # noqa: E402

PDF_DIR = h.RAW / "pdf"
AUDIT_DIR = h.RAW / "pdf_refs"
START = re.compile(r"^\s*(R ?EFERENCES|References|REFERENCES|Bibliography|B ?IBLIOGRAPHY)\s*$")
END = re.compile(r"^\s*(A ?PPENDIX|Appendix|APPENDIX|Supplementary|S ?UPPLEMENTARY|C ?ONTENTS|Contents"
                 r"|[A-H](\.\d+)?\s+[A-Z](\s?[A-Z]){3,}.*)\s*$")
NUM = re.compile(r"^\s*\[(\d+)\]\s*")
BARE_NUM = re.compile(r"^\s*\[\d+\]\s*$")
YEAR_END = re.compile(r"((19|20)\d\d[a-z]?|Accessed:? .*|\d+[–-]\d+)\.?\s*(\d+(,\s*\d+)*)?$")
# AAAI/ACL-szerű tételkezdet: "Surname, X." vagy "Firstname Lastname," / "Firstname Lastname and"
AUTHOR_START = re.compile(r"^([A-Z][\w'’\-]+, [A-Z]\.|[A-Z][a-z]+(-[A-Z][a-z]+)? ([A-Z]\. )?[A-Z][\w'’\-]+(,| and ))")
ARXIV = re.compile(r"arXiv[:\s.]*(\d{4}\.\d{4,5})", re.I)
ATOM_NS = "http://www.w3.org/2005/Atom"


def squash(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def ref_section(text: str) -> list[str]:
    lines = [l.replace("\x0c", "").rstrip() for l in text.splitlines()]
    starts = [i for i, l in enumerate(lines) if START.match(l)]
    if not starts:
        return []
    out = []
    for l in lines[starts[0] + 1:]:
        if END.match(l) and len(out) > 20:
            break
        if l.strip() and not l.startswith("Published as a conference paper") and not re.fullmatch(r"\s*\d{1,3}\s*", l):
            out.append(l.strip())
    return out


def split_entries(lines: list[str]) -> list[str]:
    nums = [l for l in lines if NUM.match(l)]
    bare = sum(bool(BARE_NUM.match(l)) for l in nums)
    numbered = len(nums) > 10 and bare < len(nums) / 2   # IEEE-elrendezésnél a [n] külön sorban: nem használható
    lines = [l for l in lines if not BARE_NUM.match(l)]
    ents: list[str] = []
    for l in lines:
        if numbered:
            new = not ents or bool(NUM.match(l))
        else:
            prev = ents[-1] if ents else ""
            new = (not ents or YEAR_END.search(prev) is not None
                   or (prev.rstrip().endswith(".") and AUTHOR_START.match(l) is not None))
        if new:
            ents.append(NUM.sub("", l))
        else:
            ents[-1] = (ents[-1][:-1] if ents[-1].endswith("-") else ents[-1] + " ") + l
    return [re.sub(r"\s+", " ", e).strip() for e in ents if len(e) > 25]


def segments(entry: str) -> list[str]:
    """Mondat-szegmensek; monogramnál (pl. "Frank F. Xu") nem vágunk. A 0. szegmens a szerzőké."""
    clean = re.sub(r"https?://\S+", "", entry)
    return [s.strip() for s in re.split(r"(?<![A-Z])\.\s+|\?\s+", clean) if s.strip()]


def title_cands(entry: str) -> list[str]:
    segs = segments(entry)
    rest = sorted((s for s in segs[2:] if len(s) >= 20), key=len, reverse=True)
    return ([segs[1]] if len(segs) > 1 and len(segs[1]) >= 12 else []) + rest[:1]


def ok_title(title: str, entry: str) -> bool:
    t = squash(title or "")
    return len(t) >= 15 and t in squash(entry)


def entries_of(aid: str, pdf: Path | None, http) -> list[str] | None:
    pdf = pdf or PDF_DIR / f"{aid}.pdf"
    if not pdf.exists():
        r = http.get("arxiv", f"https://export.arxiv.org/pdf/{aid}", {},
                     {"query_id": f"PDF_{aid}", "query_string": "pdf download", "params": {}})
        if r is None or not r.content.startswith(b"%PDF"):
            return None
        pdf.parent.mkdir(parents=True, exist_ok=True)
        pdf.write_bytes(r.content)
    text = subprocess.run(["pdftotext", str(pdf), "-"], capture_output=True).stdout.decode("utf-8", "replace")
    return split_entries(ref_section(text))


class R200:  # log_ok http_status-hoz szintetikus kimenetnél
    status_code = 200


def write_audit(name: str, audit: list[dict]):
    AUDIT_DIR.mkdir(parents=True, exist_ok=True)
    (AUDIT_DIR / name).write_text("\n".join(json.dumps(a, ensure_ascii=False) for a in audit) + "\n",
                                  encoding="utf-8")


# ----------------------------------------------------------------------------- A fázis: arXiv

def arxiv_get(http, params, base):
    r = http.get("arxiv", "https://export.arxiv.org/api/query", params, base)
    if r is None:
        raise RuntimeError("arXiv API hiba")
    return ET.fromstring(r.text).findall(f"{{{ATOM_NS}}}entry")


def entry_title(e) -> str:
    return " ".join((e.findtext(f"{{{ATOM_NS}}}title") or "").split())


def phase_arxiv(round_, aid, pdf, http, seen, local, no_filter):
    qid = f"SB{round_}_{aid.replace('.', '_')}_pdfarx"
    if h.is_complete(h.done_pages().get(("arxiv", qid), {})):
        print(f"{qid}: már kész")
        return
    ents = entries_of(aid, pdf, http)
    if ents is None:
        print(f"{qid}: PDF nem érhető el", file=sys.stderr)
        return
    base = {"query_id": qid, "query_string": f"pdf-refs of arXiv:{aid}", "params": {"page": 0},
            "found_via": "snowball-back", "snowball_depth": round_}
    audit = [{"entry": e, "method": None, "id": None, "matched_title": None} for e in ents]
    accepted: dict[str, ET.Element] = {}
    try:
        # (0)-(1)
        for a in audit:
            if not no_filter and not re.search(h.CORE_T, a["entry"].lower()):
                a["method"] = "szűrve (nincs témajel)"
                continue
            se = squash(a["entry"])
            tc = title_cands(a["entry"])
            need = 0.7 * len(squash(tc[0])) if tc else 0  # rövid korpuszcím ne illeszkedjen hosszabb címbe
            hit = next((pid for t, pid in local if t in se and len(t) >= need), None)
            if hit:
                a.update(method="korpuszban", id=hit)
        # (2) arXiv-azonosítók egy kötegben
        todo = [a for a in audit if a["method"] is None]
        ids = {}
        for a in todo:
            m = ARXIV.search(a["entry"])
            if m:
                ids.setdefault(m.group(1), []).append(a)
        for i in range(0, len(ids), 50):
            chunk = list(ids)[i:i + 50]
            for e in arxiv_get(http, {"id_list": ",".join(chunk), "max_results": 50}, base):
                x, _ = h.arxiv_from_any(e.findtext(f"{{{ATOM_NS}}}id") or "")
                for a in ids.get(x, []):
                    a.update(method="arxiv-id", id=f"arXiv:{x}", matched_title=entry_title(e))
                    accepted[x] = e
        # (3) cím-frázis keresés
        for a in [a for a in audit if a["method"] is None]:
            for cand in title_cands(a["entry"]):
                words = re.sub(r"[^A-Za-z0-9 ]", " ", cand).split()[:8]
                if len(words) < 3:
                    continue
                hit = None
                for e in arxiv_get(http, {"search_query": f'ti:"{" ".join(words)}"', "max_results": 5}, base):
                    if ok_title(entry_title(e), a["entry"]):
                        hit = e
                        break
                if hit is not None:
                    x, _ = h.arxiv_from_any(hit.findtext(f"{{{ATOM_NS}}}id") or "")
                    a.update(method="arxiv-cím", id=f"arXiv:{x}", matched_title=entry_title(hit))
                    accepted[x] = hit
                    break
            if a["method"] is None:
                a["method"] = "függő-openalex"
    except RuntimeError as ex:
        print(f"{qid}: {ex}; a mag eredménye NEM íródott ki", file=sys.stderr)
        return
    feed = ET.Element(f"{{{ATOM_NS}}}feed")
    feed.extend(accepted.values())
    raw = h.save_raw("arxiv", f"{qid}_p000", ET.tostring(feed, encoding="unicode"), "xml")
    recs = h.parse_arxiv((h.ROOT / raw).read_text(encoding="utf-8"))[0]
    write_audit(f"{aid}_v3a.jsonl", audit)
    from collections import Counter
    cnt = Counter(a["method"] for a in audit)
    lp = {"page": 0, "paper": f"arXiv:{aid}", "direction": "back", "round": round_, "method": "pdf-refs-v3a",
          "filter": not no_filter, "n_refs_parsed": len(ents), "methods": dict(cnt)}
    h.log_ok(base, "arxiv", lp, R200, len(recs), seen.add(recs), raw, True)
    print(f"{qid}: tételek {len(ents)} {dict(cnt)}")


# ----------------------------------------------------------------------------- B fázis: OpenAlex

class ApiFail(RuntimeError):
    pass


def oa_get(http, params, base):
    r = http.get("openalex", "https://api.openalex.org/works", params, base)
    if r is None:
        if http.last_status == 400:  # az adott tétel lekérdezése érvénytelen: csak ez a tétel feloldatlan
            return []
        raise ApiFail("OpenAlex hiba")  # pl. elfogyott a napi keret: ne legyen belőle „feloldatlan”
    return r.json().get("results", [])


def oa_text(s: str, n: int) -> str:
    """Keresőszöveg: csak betű/szám/szóköz (a * ? " stb. operátor lenne), legfeljebb n karakter."""
    return " ".join(re.sub(r"[^\w\s]", " ", s).split())[:n]


def phase_openalex(round_, aid, http, seen):
    qid = f"SB{round_}_{aid.replace('.', '_')}_pdfoa"
    if h.is_complete(h.done_pages().get(("openalex", qid), {})):
        print(f"{qid}: már kész")
        return True
    src = AUDIT_DIR / f"{aid}_v3a.jsonl"
    if not src.exists():
        print(f"{qid}: nincs A-fázis audit", file=sys.stderr)
        return True
    audit = [json.loads(l) for l in src.read_text(encoding="utf-8").splitlines() if l.strip()]
    auth = {"api_key": os.environ["OPENALEX_API_KEY"]} if os.environ.get("OPENALEX_API_KEY") else {}
    base = {"query_id": qid, "query_string": f"pdf-refs of arXiv:{aid} (openalex)", "params": {"page": 0},
            "found_via": "snowball-back", "snowball_depth": round_}
    works, seen_ids = [], set()
    try:
        for a in audit:
            if a["method"] != "függő-openalex":
                continue
            segs = segments(a["entry"])
            body = " ".join(segs[1:]) if len(segs) > 1 else a["entry"]
            hit, how = None, "feloldatlan"
            for w in oa_get(http, {"search": oa_text(body, 250), "per_page": 5, **auth}, base):
                if ok_title(w.get("title"), a["entry"]):
                    hit, how = w, "openalex-search"
                    break
            for cand in ([] if hit else title_cands(a["entry"])):
                s = oa_text(cand, 200)
                for w in oa_get(http, {"filter": f"title.search:{s}", "per_page": 5, **auth}, base):
                    if ok_title(w.get("title"), a["entry"]):
                        hit, how = w, "openalex-title"
                        break
                if hit:
                    break
            wid = (hit or {}).get("id", "").rsplit("/", 1)[-1]
            a.update(method=how, id=wid or None, matched_title=(hit or {}).get("title"))
            if hit and wid not in seen_ids:
                seen_ids.add(wid)
                works.append(hit)
    except ApiFail as ex:
        print(f"{qid}: {ex}; a mag eredménye NEM íródott ki, később folytatható", file=sys.stderr)
        return False
    raw = h.save_raw("openalex", f"{qid}_p000", json.dumps({"results": works}, ensure_ascii=False), "json")
    recs = [h.parse_openalex_work(w) for w in works]
    write_audit(f"{aid}_v3b.jsonl", audit)
    n_pend = sum(a["method"] in ("openalex-search", "openalex-title", "feloldatlan") for a in audit)
    lp = {"page": 0, "paper": f"arXiv:{aid}", "direction": "back", "round": round_, "method": "pdf-refs-v3b",
          "n_pending": n_pend, "n_resolved": len(works)}
    h.log_ok(base, "openalex", lp, R200, len(recs), seen.add(recs), raw, True)
    print(f"{qid}: függő {n_pend}, feloldva {len(works)}")
    return True


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=["arxiv", "openalex"])
    ap.add_argument("--round", type=int, required=True)
    ap.add_argument("--arxiv"); ap.add_argument("--pdf"); ap.add_argument("--from-list")
    ap.add_argument("--no-filter", action="store_true")
    a = ap.parse_args()
    http, seen = h.Http(), h.SeenSet()
    todo = [l.strip() for l in open(a.from_list) if l.strip()] if a.from_list else [a.arxiv]
    if a.phase == "arxiv":
        local = [(squash(c["title"]), c["id"]) for c in h.read_csv(h.DATA / "candidates.csv")
                 if len(squash(c["title"])) >= 20]
        for x in todo:
            phase_arxiv(a.round, x, Path(a.pdf) if a.pdf and not a.from_list else None, http, seen, local,
                        a.no_filter)
    else:
        for x in todo:
            if not phase_openalex(a.round, x, http, seen):
                break  # keret elfogyott: a többi magot se próbáljuk
