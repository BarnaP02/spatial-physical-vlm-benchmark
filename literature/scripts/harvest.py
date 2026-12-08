#!/usr/bin/env python3
"""TASK 01 – szisztematikus irodalomgyűjtés (arXiv, Semantic Scholar, OpenAlex).

Alparancsok:
  search   [--source arxiv|s2|openalex] [--only A01,B02]   lekérdezések futtatása (újraindítható)
  snowball --round 1|2 [--source s2|openalex]             citációs láncolás
  build                                                    raw/ -> data/candidates.csv (dedup)
  triage                                                   script-lépcsős triázs -> data/triage.csv
  status                                                   mi futott le, mi hiányzik

Minden API-hívás (újrapróbálás is) egy sor a logs/queries.jsonl-ben; a nyers válasz raw/ alá kerül.
Újraindításkor a napló alapján a már sikeresen letöltött oldalak kimaradnak.
Kulcsok környezeti változóból: S2_API_KEY, OPENALEX_API_KEY.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import re
import sys
import time
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "protocol"
LOGS = ROOT / "logs"
RAW = ROOT / "raw"
DATA = ROOT / "data"
QUERY_LOG = LOGS / "queries.jsonl"

TODAY = dt.date.today()
UA = "BME-VIK-thesis-literature-search/0.1 (academic, non-commercial)"
MAX_PER_QUERY = 3000          # csonkolási limit / lekérdezés / forrás (naplózzuk, ha elérjük)
MAX_RETRIES = 6
MIN_INTERVAL = {"arxiv": 3.1, "s2": 1.1, "openalex": 0.2}
_last_call: dict[str, float] = {}

SEEDS = ["2503.19707", "2501.16411", "2306.13549"]

# ----------------------------------------------------------------------------- utils

def now_utc() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def append_jsonl(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass  # félbeszakadt sor – kihagyjuk
    return out


def norm_title(t: str | None) -> str:
    if not t:
        return ""
    t = unicodedata.normalize("NFKD", t)
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r"[^a-z0-9 ]+", " ", t.lower())
    return re.sub(r"\s+", " ", t).strip()


ARXIV_RE = re.compile(r"(\d{4}\.\d{4,5})(v\d+)?", re.I)


def arxiv_from_any(s: str | None) -> tuple[str, str]:
    """(arxiv_id, version) egy URL-ből / DOI-ból / azonosítóból; üres, ha nincs."""
    if not s:
        return "", ""
    m = ARXIV_RE.search(s)
    if m and ("arxiv" in s.lower() or re.fullmatch(r"\d{4}\.\d{4,5}(v\d+)?", s.strip())):
        return m.group(1), (m.group(2) or "")
    return "", ""


def norm_doi(d: str | None) -> str:
    if not d:
        return ""
    d = d.strip().lower()
    d = re.sub(r"^https?://(dx\.)?doi\.org/", "", d)
    return d


def load_queries() -> dict:
    cfg = yaml.safe_load((PROTOCOL / "queries.yaml").read_text(encoding="utf-8"))
    cfg["date_from"] = str(cfg["date_from"])
    sets = cfg.get("sets", {})
    for q in cfg["queries"]:
        must = []
        for grp in q["must"]:
            if isinstance(grp, str) and grp.startswith("$"):
                must.append(list(sets[grp[1:]]))
            else:
                must.append([str(x) for x in grp])
        q["must_resolved"] = must
    return cfg


# ----------------------------------------------------------------------------- query builders

def q_arxiv(must, date_from: str) -> str:
    parts = []
    for grp in must:
        terms = []
        for t in dict.fromkeys(x.replace("-", " ") for x in grp):
            tok = f'"{t}"' if " " in t else t
            terms += [f"ti:{tok}", f"abs:{tok}"]
        parts.append("(" + " OR ".join(terms) + ")")
    d0 = date_from.replace("-", "") + "0000"
    d1 = TODAY.strftime("%Y%m%d") + "2359"
    parts.append(f"submittedDate:[{d0} TO {d1}]")
    return " AND ".join(parts)


def q_openalex(must) -> str:
    return " AND ".join("(" + " OR ".join(f'"{t}"' for t in grp) + ")" for grp in must)


def q_s2(must) -> str:
    return " + ".join("(" + " | ".join(f'"{t}"' for t in grp) + ")" for grp in must)


# ----------------------------------------------------------------------------- HTTP with logging

class Http:
    def __init__(self):
        self.s = requests.Session()
        self.s.headers["User-Agent"] = UA

    def get(self, source: str, url: str, params: dict, log_base: dict, headers: dict | None = None):
        """GET exponenciális visszavárással. Minden próbálkozás naplózva. Siker: (resp)."""
        delay = 5.0
        for attempt in range(1, MAX_RETRIES + 1):
            wait = MIN_INTERVAL[source] - (time.time() - _last_call.get(source, 0))
            if wait > 0:
                time.sleep(wait)
            _last_call[source] = time.time()
            status, err, resp = None, None, None
            try:
                resp = self.s.get(url, params=params, headers=headers or {}, timeout=60)
                status = resp.status_code
            except requests.RequestException as e:
                err = f"{type(e).__name__}: {e}"
                if params.get("api_key"):  # a kivétel szövege a teljes URL-t tartalmazza: kulcs ki
                    err = err.replace(str(params["api_key"]), "<REDACTED>")
            self.last_status = status
            ok = status == 200
            if not ok:
                logged = {k: v for k, v in params.items() if k != "api_key"}
                append_jsonl(QUERY_LOG, {**log_base, "timestamp": now_utc(), "source": source,
                                         "params": {**log_base.get("params", {}), **logged},
                                         "http_status": status, "attempt": attempt,
                                         "n_results_returned": None, "n_new_after_dedup": None,
                                         "raw_response_path": None,
                                         "error": err or (resp.text[:300] if resp is not None else None),
                                         "status": "retry" if attempt < MAX_RETRIES else "failed"})
                if status is not None and status not in (429, 500, 502, 503, 504):
                    return None  # nem újrapróbálható
                if status == 429 and "Insufficient budget" in resp.text:
                    print(f"  [{source}] napi keret elfogyott – leállás", file=sys.stderr)
                    return None  # OpenAlex napi keret: várakozás helyett azonnal hiba
                ra = resp.headers.get("Retry-After") if resp is not None else None
                sleep_for = max(delay, float(ra) if ra and ra.isdigit() else 0)
                print(f"  [{source}] HTTP {status} {err or ''} -> vár {sleep_for:.0f}s ({attempt}/{MAX_RETRIES})",
                      file=sys.stderr)
                time.sleep(sleep_for)
                delay = min(delay * 2, 300)
                continue
            return resp
        return None


# ----------------------------------------------------------------------------- parsers -> records

ATOM = {"a": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom",
        "os": "http://a9.com/-/spec/opensearch/1.1/"}


def parse_arxiv(text: str) -> tuple[list[dict], int]:
    root = ET.fromstring(text)
    total = int(root.findtext("os:totalResults", default="0", namespaces=ATOM))
    recs = []
    for e in root.findall("a:entry", ATOM):
        aid, ver = arxiv_from_any(e.findtext("a:id", default="", namespaces=ATOM))
        if not aid:
            continue
        recs.append({
            "arxiv_id": aid, "arxiv_version": ver,
            "doi": norm_doi(e.findtext("arxiv:doi", default="", namespaces=ATOM)),
            "title": " ".join((e.findtext("a:title", default="", namespaces=ATOM)).split()),
            "authors": "; ".join(a.findtext("a:name", default="", namespaces=ATOM)
                                 for a in e.findall("a:author", ATOM)),
            "date_first_posted": (e.findtext("a:published", default="", namespaces=ATOM))[:10],
            "venue": " ".join((e.findtext("arxiv:journal_ref", default="", namespaces=ATOM)).split()),
            "abstract": " ".join((e.findtext("a:summary", default="", namespaces=ATOM)).split()),
            "url": f"https://arxiv.org/abs/{aid}",
            "citation_count": "",
            "categories": ";".join(c.get("term", "") for c in e.findall("a:category", ATOM)),
        })
        recs[-1]["year"] = recs[-1]["date_first_posted"][:4]
    return recs, total


def oa_abstract(inv: dict | None) -> str:
    if not inv:
        return ""
    pos = {}
    for w, idxs in inv.items():
        for i in idxs:
            pos[i] = w
    return " ".join(pos[i] for i in sorted(pos))


def parse_openalex_work(w: dict) -> dict:
    ids = w.get("ids") or {}
    doi = norm_doi(w.get("doi") or ids.get("doi"))
    aid, ver = arxiv_from_any(doi) if doi.startswith("10.48550") else ("", "")
    if not aid:
        for loc in (w.get("locations") or []):
            aid, ver = arxiv_from_any(loc.get("landing_page_url") or "")
            if aid:
                break
    src = ((w.get("primary_location") or {}).get("source") or {})
    return {
        "arxiv_id": aid, "arxiv_version": ver,
        "doi": "" if doi.startswith("10.48550") else doi,
        "title": " ".join((w.get("title") or w.get("display_name") or "").split()),
        "authors": "; ".join((a.get("author") or {}).get("display_name", "")
                             for a in (w.get("authorships") or [])),
        "year": str(w.get("publication_year") or ""),
        "date_first_posted": w.get("publication_date") or "",
        "venue": src.get("display_name") or "",
        "abstract": oa_abstract(w.get("abstract_inverted_index")),
        "url": (w.get("primary_location") or {}).get("landing_page_url") or w.get("id") or "",
        "citation_count": w.get("cited_by_count", ""),
        "openalex_id": (w.get("id") or "").rsplit("/", 1)[-1],
        "oa_type": w.get("type") or "",
    }


def parse_openalex(text: str) -> tuple[list[dict], int, str | None]:
    d = json.loads(text)
    meta = d.get("meta") or {}
    return [parse_openalex_work(w) for w in d.get("results", [])], int(meta.get("count") or 0), meta.get("next_cursor")


S2_FIELDS = "title,abstract,externalIds,year,publicationDate,venue,citationCount,authors,url,publicationTypes"


def parse_s2_paper(p: dict) -> dict:
    ex = p.get("externalIds") or {}
    aid = (ex.get("ArXiv") or "")
    doi = norm_doi(ex.get("DOI"))
    if doi.startswith("10.48550"):
        aid = aid or arxiv_from_any(doi)[0]
        doi = ""
    return {
        "arxiv_id": aid, "arxiv_version": "", "doi": doi,
        "title": " ".join((p.get("title") or "").split()),
        "authors": "; ".join(a.get("name", "") for a in (p.get("authors") or [])),
        "year": str(p.get("year") or ""),
        "date_first_posted": p.get("publicationDate") or "",
        "venue": p.get("venue") or "",
        "abstract": " ".join((p.get("abstract") or "").split()),
        "url": p.get("url") or "",
        "citation_count": p.get("citationCount", ""),
        "s2_id": p.get("paperId") or "",
        "s2_types": ";".join(p.get("publicationTypes") or []),
    }


def parse_s2_search(text: str) -> tuple[list[dict], int, str | None]:
    d = json.loads(text)
    return [parse_s2_paper(p) for p in d.get("data", [])], int(d.get("total") or 0), d.get("token")


def parse_s2_edges(text: str, key: str) -> tuple[list[dict], int | None]:
    d = json.loads(text)
    recs = [parse_s2_paper(x[key]) for x in d.get("data", []) if x.get(key) and x[key].get("title")]
    return recs, d.get("next")


def parse_raw_file(path: Path) -> list[dict]:
    """Bármely raw fájl -> rekordlista (a build és a dedup-számláló közös belépője)."""
    txt = path.read_text(encoding="utf-8")
    src = path.parent.name if path.parent.parent == RAW else path.parent.parent.name
    try:
        if src == "arxiv":
            return parse_arxiv(txt)[0]
        if src == "openalex":
            d = json.loads(txt)
            if "results" in d:
                return [parse_openalex_work(w) for w in d["results"]]
            return [parse_openalex_work(d)]
        if src == "s2":
            d = json.loads(txt)
            if "data" in d:
                recs = []
                for x in d["data"]:
                    p = x.get("citedPaper") or x.get("citingPaper") or x
                    if p.get("title"):
                        recs.append(parse_s2_paper(p))
                return recs
            return [parse_s2_paper(d)] if d.get("title") else []
    except Exception as e:  # sérült raw – jelezzük, de nem állunk meg
        print(f"  WARN parse {path}: {e}", file=sys.stderr)
    return []


# ----------------------------------------------------------------------------- dedup keys

def rec_keys(r: dict) -> list[str]:
    ks = []
    if r.get("arxiv_id"):
        ks.append("arxiv:" + r["arxiv_id"])
    if r.get("doi"):
        ks.append("doi:" + r["doi"])
    nt = norm_title(r.get("title"))
    if len(nt) > 15:
        ks.append("title:" + nt)
    return ks


class SeenSet:
    """Futás közbeni dedup-számláló (n_new_after_dedup)."""

    def __init__(self):
        self.keys: set[str] = set()
        for p in RAW.rglob("*"):
            if p.is_file() and p.suffix in (".json", ".xml"):
                for r in parse_raw_file(p):
                    self.keys.update(rec_keys(r))

    def add(self, recs: list[dict]) -> int:
        n = 0
        for r in recs:
            ks = rec_keys(r)
            if ks and not any(k in self.keys for k in ks):
                n += 1
            self.keys.update(ks)
        return n


# ----------------------------------------------------------------------------- resumability

def done_pages() -> dict[tuple[str, str], dict[int, dict]]:
    """(source, query_id) -> {page: sikeres naplósor}."""
    out: dict[tuple[str, str], dict[int, dict]] = {}
    for r in read_jsonl(QUERY_LOG):
        if r.get("status") == "ok":
            out.setdefault((r["source"], r["query_id"]), {})[r["params"].get("page", 0)] = r
    return out


def is_complete(pages: dict[int, dict]) -> bool:
    return any(r.get("last_page") for r in pages.values())


# ----------------------------------------------------------------------------- search runners

def save_raw(source: str, name: str, text: str, ext: str) -> str:
    p = RAW / source / f"{name}.{ext}"
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(p)
    return str(p.relative_to(ROOT))


def log_ok(base: dict, source: str, params: dict, resp, n_ret: int, n_new: int, raw_path: str,
           last_page: bool, extra: dict | None = None):
    append_jsonl(QUERY_LOG, {**base, "timestamp": now_utc(), "source": source, "params": params,
                             "http_status": resp.status_code, "n_results_returned": n_ret,
                             "n_new_after_dedup": n_new, "raw_response_path": raw_path,
                             "error": None, "status": "ok", "last_page": last_page, **(extra or {})})


def run_arxiv(http: Http, seen: SeenSet, q: dict, date_from: str, prev: dict[int, dict]):
    qs = q_arxiv(q["must_resolved"], date_from)
    size = 200
    page = max(prev) + 1 if prev else 0
    empty_retries = 0
    while True:
        params = {"search_query": qs, "start": page * size, "max_results": size,
                  "sortBy": "submittedDate", "sortOrder": "descending"}
        lp = {"page": page, "date_from": date_from, "limit": size, "start": page * size}
        base = {"query_id": q["id"], "query_string": qs, "params": lp}
        resp = http.get("arxiv", "https://export.arxiv.org/api/query", params, base)
        if resp is None:
            print(f"  {q['id']} arxiv p{page}: FAILED (napló)", file=sys.stderr)
            return
        recs, total = parse_arxiv(resp.text)
        # az arXiv néha üres oldalt ad átmenetileg: ha kevesebb jött, mint várt és nem a vége, újra
        expected = min(size, max(total - page * size, 0))
        if len(recs) == 0 and expected > 0 and empty_retries < 3:
            empty_retries += 1
            append_jsonl(QUERY_LOG, {**base, "timestamp": now_utc(), "source": "arxiv",
                                     "http_status": 200, "n_results_returned": 0, "n_new_after_dedup": None,
                                     "raw_response_path": None, "error": f"empty page, total={total}",
                                     "status": "retry"})
            time.sleep(10)
            continue
        empty_retries = 0
        raw = save_raw("arxiv", f"{q['id']}_p{page:03d}", resp.text, "xml")
        n_new = seen.add(recs)
        fetched = page * size + len(recs)
        last = fetched >= total or fetched >= MAX_PER_QUERY or len(recs) == 0
        log_ok(base, "arxiv", lp, resp, len(recs), n_new, raw, last,
               {"total_available": total, "truncated": last and total > fetched})
        print(f"  {q['id']} arxiv p{page}: {len(recs)} (új {n_new}) / össz {total}")
        if last:
            return
        page += 1


def run_openalex(http: Http, seen: SeenSet, q: dict, date_from: str, prev: dict[int, dict]):
    qs = q_openalex(q["must_resolved"])
    key = os.environ.get("OPENALEX_API_KEY")
    page = max(prev) + 1 if prev else 0
    cursor = prev[max(prev)].get("next_cursor") if prev else "*"
    fetched = sum(r["n_results_returned"] for r in prev.values()) if prev else 0
    while cursor:
        params = {"filter": f"title_and_abstract.search:{qs},from_publication_date:{date_from}",
                  "per_page": 100, "cursor": cursor}
        if key:
            params["api_key"] = key
        lp = {"page": page, "date_from": date_from, "limit": 100, "cursor": cursor}
        base = {"query_id": q["id"], "query_string": qs, "params": lp}
        resp = http.get("openalex", "https://api.openalex.org/works", params, base)
        if resp is None:
            print(f"  {q['id']} openalex p{page}: FAILED", file=sys.stderr)
            return
        recs, total, nxt = parse_openalex(resp.text)
        raw = save_raw("openalex", f"{q['id']}_p{page:03d}", resp.text, "json")
        n_new = seen.add(recs)
        fetched += len(recs)
        last = not nxt or not recs or fetched >= MAX_PER_QUERY
        log_ok(base, "openalex", lp, resp, len(recs), n_new, raw, last,
               {"total_available": total, "next_cursor": nxt, "truncated": last and total > fetched})
        print(f"  {q['id']} openalex p{page}: {len(recs)} (új {n_new}) / össz {total}")
        if last:
            return
        cursor, page = nxt, page + 1


def s2_headers():
    k = os.environ.get("S2_API_KEY")
    return {"x-api-key": k} if k else {}


def run_s2(http: Http, seen: SeenSet, q: dict, date_from: str, prev: dict[int, dict]):
    qs = q_s2(q["must_resolved"])
    page = max(prev) + 1 if prev else 0
    token = prev[max(prev)].get("next_token") if prev else None
    if prev and not token:
        return
    fetched = sum(r["n_results_returned"] for r in prev.values()) if prev else 0
    while True:
        params = {"query": qs, "fields": S2_FIELDS, "year": f"{date_from[:4]}-"}
        if token:
            params["token"] = token
        lp = {"page": page, "date_from": date_from, "limit": 1000, "token": token}
        base = {"query_id": q["id"], "query_string": qs, "params": lp}
        resp = http.get("s2", "https://api.semanticscholar.org/graph/v1/paper/search/bulk", params, base,
                        s2_headers())
        if resp is None:
            print(f"  {q['id']} s2 p{page}: FAILED", file=sys.stderr)
            return
        recs, total, token = parse_s2_search(resp.text)
        raw = save_raw("s2", f"{q['id']}_p{page:03d}", resp.text, "json")
        n_new = seen.add(recs)
        fetched += len(recs)
        last = not token or not recs or fetched >= MAX_PER_QUERY
        log_ok(base, "s2", lp, resp, len(recs), n_new, raw, last,
               {"total_available": total, "next_token": token, "truncated": last and total > fetched})
        print(f"  {q['id']} s2 p{page}: {len(recs)} (új {n_new}) / össz {total}")
        if last:
            return
        page += 1


RUNNERS = {"arxiv": run_arxiv, "openalex": run_openalex, "s2": run_s2}


def cmd_search(args):
    cfg = load_queries()
    only = set(args.only.split(",")) if args.only else None
    sources = [args.source] if args.source else ["arxiv", "s2", "openalex"]
    http, seen = Http(), SeenSet()
    for source in sources:
        dp = done_pages()
        for q in cfg["queries"]:
            if only and q["id"] not in only:
                continue
            prev = dp.get((source, q["id"]), {})
            if prev and is_complete(prev):
                continue
            print(f"[{source}] {q['id']}")
            RUNNERS[source](http, seen, q, cfg["date_from"], prev)


# ----------------------------------------------------------------------------- snowballing

def snowball_targets(round_: int, rel: str = "bent,talán", tags: str = "") -> list[tuple[str, str]]:
    """(query_id-alap, S2 paper id) párok. 2. kör: `rel` relevanciák, `tags` = bármelyik címke (üres: mind);
    a data/dedup_fuzzy_v1.csv duplikátumai kimaradnak."""
    if round_ == 1:
        return [(f"SB1_{a.replace('.', '_')}", f"arXiv:{a}") for a in SEEDS]
    tri = {r["id"]: r for r in read_csv(DATA / "triage.csv")}
    dup = {r["duplicate_id"] for r in read_csv(DATA / "dedup_fuzzy_v1.csv")}
    rels, want = rel.split(","), [t for t in tags.split(",") if t]
    cands = read_csv(DATA / "candidates.csv")
    out = []
    for c in cands:
        t = tri.get(c["id"])
        if not t or t["relevance"] not in rels or c["id"] in dup:
            continue
        if want and not any(w in t["category_tags"].split(";") for w in want):
            continue
        if c["arxiv_id"] in SEEDS:
            continue
        if c.get("s2_id"):
            pid = c["s2_id"]
        elif c["arxiv_id"]:
            pid = f"arXiv:{c['arxiv_id']}"
        elif c["doi"]:
            pid = f"DOI:{c['doi']}"
        else:
            continue
        out.append((f"SB2_{c['id']}", pid))
    return out


def cmd_snowball(args):
    targets = snowball_targets(args.round, args.rel, args.tags)
    print(f"magok: {len(targets)}")
    if args.limit:
        targets = targets[: args.limit]
    if (args.source or "s2") == "openalex":
        snowball_openalex(targets, args.round)
    else:
        snowball_s2(targets, args.round)


def oa_ref(pid: str) -> str:
    """S2-stílusú azonosító -> OpenAlex /works/{...} hivatkozás."""
    if pid.startswith("arXiv:"):
        return f"https://doi.org/10.48550/arXiv.{pid[6:]}"
    if pid.startswith("DOI:"):
        return f"https://doi.org/{pid[4:]}"
    if pid.startswith("W"):
        return pid
    return ""


def snowball_openalex(targets, round_: int):
    """Tartalék láncolás OpenAlexen: backward = referenced_works, forward = cites: filter."""
    key = os.environ.get("OPENALEX_API_KEY")
    http, seen, dp = Http(), SeenSet(), done_pages()
    cands = {f"SB2_{c['id']}": c.get("openalex_id") for c in read_csv(DATA / "candidates.csv")}
    for base_id, pid in targets:
        ref = cands.get(base_id) or oa_ref(pid)
        if not ref:
            continue
        auth = {"api_key": key} if key else {}
        # a mag-mű lekérése (single-entity lookup)
        qid0 = f"{base_id}_oa_seed"
        prev = dp.get(("openalex", qid0), {})
        if prev and is_complete(prev):
            seed = json.loads((ROOT / prev[0]["raw_response_path"]).read_text())
        else:
            base = {"query_id": qid0, "query_string": f"work {ref}", "params": {"page": 0},
                    "found_via": "snowball-seed", "snowball_depth": round_ - 1}
            resp = http.get("openalex", f"https://api.openalex.org/works/{ref}", dict(auth), base)
            if resp is None:
                print(f"  {qid0}: FAILED", file=sys.stderr)
                continue
            seed = resp.json()
            raw = save_raw("openalex", f"{qid0}_p000", resp.text, "json")
            log_ok(base, "openalex", {"page": 0}, resp, 1, seen.add([parse_openalex_work(seed)]), raw, True)
        wid = (seed.get("id") or "").rsplit("/", 1)[-1]
        # backward: referenced_works, 50-es csomagokban
        refs = [r.rsplit("/", 1)[-1] for r in seed.get("referenced_works") or []]
        qid = f"{base_id}_back"
        prev = dp.get(("openalex", qid), {})
        if not (prev and is_complete(prev)):
            chunks = [refs[i:i + 50] for i in range(0, len(refs), 50)] or [[]]
            for page in range(max(prev) + 1 if prev else 0, len(chunks)):
                if not chunks[page]:
                    break
                params = {"filter": "openalex_id:" + "|".join(chunks[page]), "per_page": 100,
                          "corpus": "all", **auth}  # a referenciák egy része csak az expansion korpuszban van
                lp = {"page": page, "paper": wid, "direction": "back", "round": round_, "n_refs": len(refs)}
                base = {"query_id": qid, "query_string": f"referenced_works of {wid}", "params": lp,
                        "found_via": "snowball-back", "snowball_depth": round_}
                resp = http.get("openalex", "https://api.openalex.org/works", params, base)
                if resp is None:
                    print(f"  {qid} p{page}: FAILED", file=sys.stderr)
                    break
                recs, _, _ = parse_openalex(resp.text)
                raw = save_raw("openalex", f"{qid}_p{page:03d}", resp.text, "json")
                log_ok(base, "openalex", lp, resp, len(recs), seen.add(recs), raw, page == len(chunks) - 1)
                print(f"  {qid} p{page}: {len(recs)}")
        # forward: cites:W…, cursor-lapozással
        qid = f"{base_id}_fwd"
        prev = dp.get(("openalex", qid), {})
        if prev and is_complete(prev):
            continue
        page = max(prev) + 1 if prev else 0
        cursor = prev[max(prev)].get("next_cursor") if prev else "*"
        while cursor:
            params = {"filter": f"cites:{wid}", "per_page": 100, "cursor": cursor, "corpus": "all", **auth}
            lp = {"page": page, "paper": wid, "direction": "fwd", "round": round_, "cursor": cursor}
            base = {"query_id": qid, "query_string": f"cites:{wid}", "params": lp,
                    "found_via": "snowball-fwd", "snowball_depth": round_}
            resp = http.get("openalex", "https://api.openalex.org/works", params, base)
            if resp is None:
                print(f"  {qid} p{page}: FAILED", file=sys.stderr)
                break
            recs, total, nxt = parse_openalex(resp.text)
            raw = save_raw("openalex", f"{qid}_p{page:03d}", resp.text, "json")
            last = not nxt or not recs
            log_ok(base, "openalex", lp, resp, len(recs), seen.add(recs), raw, last,
                   {"total_available": total, "next_cursor": nxt})
            print(f"  {qid} p{page}: {len(recs)} / össz {total}")
            cursor, page = (None if last else nxt), page + 1


def snowball_s2(targets, round_: int):
    http, seen, dp = Http(), SeenSet(), done_pages()
    for base_id, pid in targets:
        for direction, key in (("back", "citedPaper"), ("fwd", "citingPaper")):
            qid = f"{base_id}_{direction}"
            prev = dp.get(("s2", qid), {})
            if prev and is_complete(prev):
                continue
            ep = "references" if direction == "back" else "citations"
            page = max(prev) + 1 if prev else 0
            offset = prev[max(prev)].get("next_offset") if prev else 0
            while offset is not None:
                params = {"fields": S2_FIELDS, "limit": 1000, "offset": offset}
                lp = {"page": page, "offset": offset, "limit": 1000, "paper": pid,
                      "direction": direction, "round": round_}
                base = {"query_id": qid, "query_string": f"{ep} of {pid}", "params": lp,
                        "found_via": f"snowball-{direction}", "snowball_depth": round_}
                resp = http.get("s2", f"https://api.semanticscholar.org/graph/v1/paper/{pid}/{ep}",
                                params, base, s2_headers())
                if resp is None:
                    print(f"  {qid} p{page}: FAILED", file=sys.stderr)
                    break
                recs, nxt = parse_s2_edges(resp.text, key)
                raw = save_raw("s2", f"{qid}_p{page:03d}", resp.text, "json")
                n_new = seen.add(recs)
                last = nxt is None or not recs
                log_ok(base, "s2", lp, resp, len(recs), n_new, raw, last, {"next_offset": nxt})
                print(f"  {qid} p{page}: {len(recs)} (új {n_new})")
                offset, page = (None if last else nxt), page + 1


# ----------------------------------------------------------------------------- build (dedup)

CAND_COLS = ["id", "arxiv_id", "arxiv_version", "doi", "title", "authors", "year", "date_first_posted",
             "venue", "abstract", "url", "citation_count", "source_found_in", "query_ids", "found_via",
             "snowball_depth", "type", "foundational", "s2_id", "openalex_id"]


def read_csv(p: Path) -> list[dict]:
    if not p.exists():
        return []
    with p.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(p: Path, rows: list[dict], cols: list[str]):
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".csv.tmp")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    tmp.replace(p)


def guess_type(title: str, abstract: str, s2_types: str = "") -> str:
    t, a = title.lower(), abstract.lower()
    if "survey" in t or "review" in s2_types.lower() and "review" in t:
        return "survey"
    if re.search(r"\b(benchmark|dataset|test suite|testbed)\b", t) or re.search(
            r"\b(we (introduce|present|propose|construct|build|release) [^.]{0,80}(benchmark|dataset))", a):
        return "benchmark"
    if re.search(r"\b(evaluat|probing|how well|do (vlms|mllms|models)|can (vlms|mllms|models)|are .{0,30}\?)", t):
        return "eval"
    if re.search(r"\b(we propose|our method|framework|fine-tun|training|we train)\b", a):
        return "method"
    return "other"


def cmd_build(_args):
    reg_path = DATA / "id_registry.json"
    registry: dict[str, str] = json.loads(reg_path.read_text()) if reg_path.exists() else {}
    next_n = max([int(v[1:]) for v in registry.values()] + [0]) + 1

    # naplóból: raw fájl -> (source, query_id, found_via, depth)
    meta = {}
    for r in read_jsonl(QUERY_LOG):
        if r.get("status") == "ok" and r.get("raw_response_path"):
            meta[r["raw_response_path"]] = (r["source"], r["query_id"], r.get("found_via", "keresés"),
                                            r.get("snowball_depth", 0))

    # union-find kulcsok felett
    parent: dict[str, str] = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    occurrences = []
    for raw_rel, (source, qid, via, depth) in meta.items():
        p = ROOT / raw_rel
        if not p.exists():
            continue
        for r in parse_raw_file(p):
            ks = rec_keys(r)
            if not ks:
                continue
            for k in ks[1:]:
                union(ks[0], k)
            occurrences.append((ks, r, source, qid, via, depth))

    groups: dict[str, list] = {}
    for occ in occurrences:
        groups.setdefault(find(occ[0][0]), []).append(occ)

    rows = []
    for _, occs in groups.items():
        allkeys = sorted({k for o in occs for k in o[0]})
        ids = sorted({registry[k] for k in allkeys if k in registry})
        if ids:
            pid = ids[0]
        else:
            pid = f"P{next_n:05d}"
            next_n += 1
        for k in allkeys:
            registry.setdefault(k, pid)
        m: dict = {"id": pid}
        srcs, qids, vias, depths, vers = set(), set(), set(), [], set()
        dates, venues = [], []
        # prioritás: arxiv > s2 > openalex a szöveges mezőknél; nem üres felülír üreset
        order = {"arxiv": 0, "s2": 1, "openalex": 2}
        for ks, r, source, qid, via, depth in sorted(occs, key=lambda o: order.get(o[2], 9)):
            srcs.add(source); qids.add(qid); vias.add(via); depths.append(int(depth or 0))
            if r.get("arxiv_version"):
                vers.add(r["arxiv_version"])
            if r.get("date_first_posted"):
                dates.append(r["date_first_posted"])
            for f in ["arxiv_id", "doi", "title", "authors", "year", "abstract", "url",
                      "s2_id", "openalex_id"]:
                if not m.get(f) and r.get(f):
                    m[f] = r[f]
            if r.get("venue"):
                venues.append(r["venue"])
            cc = r.get("citation_count")
            if cc not in ("", None):
                m["citation_count"] = max(int(cc), int(m.get("citation_count") or 0))
        pub = [v for v in venues if "arxiv" not in v.lower()]
        m["venue"] = (pub or venues or [""])[0]
        m["arxiv_version"] = ";".join(sorted(vers, key=lambda v: int(v[1:])))
        m["date_first_posted"] = min(dates) if dates else ""
        if m["date_first_posted"] and (not m.get("year") or m["year"] > m["date_first_posted"][:4]):
            m["year"] = m["date_first_posted"][:4]
        m["source_found_in"] = ";".join(sorted(srcs))
        m["query_ids"] = ";".join(sorted(qids))
        m["found_via"] = ";".join(sorted(vias))
        m["snowball_depth"] = min(depths) if depths else 0
        m["type"] = guess_type(m.get("title", ""), m.get("abstract", ""))
        y = m.get("year") or ""
        m["foundational"] = "?" if (y and y < "2023") else "nem"
        rows.append(m)

    rows.sort(key=lambda r: r["id"])
    write_csv(DATA / "candidates.csv", rows, CAND_COLS)
    tmp = reg_path.with_suffix(".tmp")
    tmp.write_text(json.dumps(registry, indent=0, sort_keys=True))
    tmp.replace(reg_path)
    print(f"candidates.csv: {len(rows)} egyedi rekord ({len(occurrences)} előfordulásból)")


# ----------------------------------------------------------------------------- script triage

VISUAL = r"\b(vision|visual|image|images|video|videos|multimodal|multi-modal|vlm|vlms|mllm|mllms|lmm|lmms|" \
         r"vision-language|gpt-4v|gpt-4o|llava|clip|pixel|camera|egocentric|scene|scenes|3d|point cloud)\b"
TOPIC = r"\b(spatial|spatially|3d|depth|distance|position|positions|location|orientation|direction|rotation|" \
        r"perspective|viewpoint|egocentric|allocentric|navigation|geometry|geometric|layout|physical|physics|" \
        r"dynamics|collision|stability|material|materials|mass|weight|friction|affordance|affordances|grasp|" \
        r"grasping|manipulation|embodied|robot|robotic|robotics|object properties|size|shape|motion|trajectory|" \
        r"counting|relation|relations|relationship|grounding|world model)\b"

# protokoll v0.2, 1b – T témaszó-lista (R1/R2)
CORE_T = r"\b(spatial|spatially|3d|depth|distance|orientation|perspective|viewpoint|egocentric|allocentric|" \
         r"mental rotation|physical|physics|dynamics|collision|collisions|material|materials|mass|friction|" \
         r"affordance|affordances|grasp|grasping|embodied|navigation|geometry|geometric|layout|intuitive physics|" \
         r"stability)\b"

TRI_COLS =["id", "relevance", "category_tags", "exclusion_reason", "triaged_by", "note", "title"]


def cmd_triage(_args):
    cands = read_csv(DATA / "candidates.csv")
    old = {r["id"]: r for r in read_csv(DATA / "triage.csv")}
    # kézi / absztrakt-alapú döntések (append-only fájl; ugyanarra az id-ra a legutolsó sor érvényes)
    for r in read_csv(DATA / "triage_manual.csv"):
        old[r["id"]] = {**r, "title": ""}
    out, stats = [], {}
    for c in cands:
        prev = old.get(c["id"])
        if prev:
            prev["title"] = c["title"]
        if prev and prev["triaged_by"] in ("claude", "ember"):
            out.append(prev)  # kézi / absztrakt-alapú döntést nem írunk felül
            stats["kept_manual"] = stats.get("kept_manual", 0) + 1
            continue
        text = f"{c['title']} {c['abstract']}".lower()
        vis = bool(re.search(VISUAL, text))
        top = bool(re.search(TOPIC, text))
        row = {"id": c["id"], "title": c["title"], "category_tags": "", "triaged_by": "script",
               "relevance": "", "exclusion_reason": "", "note": ""}
        if not c["abstract"]:
            row["note"] = "nincs absztrakt"
        if not vis and not top and c["abstract"]:
            row["relevance"], row["exclusion_reason"] = "kint", "script: se vizuális/multimodális, se tématerm"
        elif not vis and c["abstract"]:
            row["relevance"], row["exclusion_reason"] = "kint", "script: nincs vizuális/multimodális jel"
        elif not top and c["abstract"]:
            row["relevance"], row["exclusion_reason"] = "kint", "script: nincs térbeli/fizikai/affordance jel"
        elif (c.get("year") or "9999") < "2023" and not top:
            row["relevance"], row["exclusion_reason"] = "kint", "script: időablakon kívül, témajel nélkül"
        # protokoll v0.2, 1b: szigorított szabály (R1, R2)
        elif not re.search(CORE_T, c["title"].lower()) and not c["abstract"]:
            row["relevance"], row["exclusion_reason"] = "kint", "script-R2: nincs absztrakt, nincs címjel"
        elif (c["source_found_in"] == "openalex"  # v0.3: R1 csak a csak OpenAlex rekordokra
              and not re.search(CORE_T, c["title"].lower())
              and len(set(re.findall(CORE_T, c["abstract"].lower()))) <= 2):
            row["relevance"], row["exclusion_reason"] = "kint", "script-R1: gyenge témajel"
        else:
            row["relevance"] = ""  # absztrakt-alapú lépcsőre vár
            row["note"] = (row["note"] + "; " if row["note"] else "") + "2. lépcsőre vár"
        stats[row["relevance"] or "pending"] = stats.get(row["relevance"] or "pending", 0) + 1
        out.append(row)
    write_csv(DATA / "triage.csv", out, TRI_COLS)
    print("triage.csv:", stats)


# ----------------------------------------------------------------------------- status

def cmd_status(_args):
    cfg = load_queries()
    dp = done_pages()
    for source in ["arxiv", "s2", "openalex"]:
        done = [q["id"] for q in cfg["queries"] if is_complete(dp.get((source, q["id"]), {}))]
        miss = [q["id"] for q in cfg["queries"] if q["id"] not in done]
        print(f"{source}: kész {len(done)}/{len(cfg['queries'])}; hiányzik: {','.join(miss) or '-'}")
    trunc = [r for r in read_jsonl(QUERY_LOG) if r.get("truncated")]
    for r in trunc:
        print(f"  CSONKOLT: {r['source']} {r['query_id']} total={r.get('total_available')}")


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("search"); s.add_argument("--source"); s.add_argument("--only")
    s = sp.add_parser("snowball"); s.add_argument("--round", type=int, required=True)
    s.add_argument("--limit", type=int); s.add_argument("--source", choices=["s2", "openalex"])
    s.add_argument("--rel", default="bent,talán"); s.add_argument("--tags", default="")
    sp.add_parser("build"); sp.add_parser("triage"); sp.add_parser("status")
    a = ap.parse_args()
    {"search": cmd_search, "snowball": cmd_snowball, "build": cmd_build, "triage": cmd_triage,
     "status": cmd_status}[a.cmd](a)


if __name__ == "__main__":
    main()
