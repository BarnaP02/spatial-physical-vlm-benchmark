"""Hivatkozás-pótlás (2026-11-29): a 2. fejezet „keresendő” tételeinek bibliográfiai adatai OpenAlexből.

Nem korpuszbővítés: a találatok nem kerülnek a candidates.csv-be, csak ellenőrzött hivatkozási adatot adnak.
Minden hívás egy sor a logs/queries.jsonl-ben (found_via = "hivatkozás-pótlás"), a nyers válasz raw/openalex/REF_*.json.
A kulcs (OPENALEX_API_KEY) a harvest.Http-n keresztül megy, a naplóba nem kerül.
Kimenet: data/ref_lookup_v1.csv (leáll, ha létezik).
"""
import csv
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from harvest import DATA, QUERY_LOG, RAW, Http, append_jsonl, now_utc  # noqa: E402

OUT = DATA / "ref_lookup_v1.csv"
URL = "https://api.openalex.org/works"
SELECT = "id,doi,title,publication_year,authorships,primary_location,locations,cited_by_count,type"

# (query_id, a dolgozatbeli szerep, title.search szöveg)
QUERIES = [
    ("REF_HARNAD", "symbol grounding", "The symbol grounding problem"),
    ("REF_EMB_WILSON", "embodied cognition", "Six views of embodied cognition"),
    ("REF_EMB_BARSALOU", "embodied cognition", "Grounded cognition"),
    ("REF_COT_WEI", "reasoning / CoT", "Chain-of-thought prompting elicits reasoning in large language models"),
    ("REF_R1", "reasoning modellek", "DeepSeek-R1 incentivizing reasoning capability in LLMs via reinforcement learning"),
    ("REF_O1", "reasoning modellek", "OpenAI o1 System Card"),
    ("REF_FAITH_TURPIN", "CoT-hűség", "Language Models Don't Always Say What They Think"),
    ("REF_FAITH_LANHAM", "CoT-hűség", "Measuring Faithfulness in Chain-of-Thought Reasoning"),
    ("REF_FAITH_CHEN", "CoT-hűség (reasoning modellek)", "Reasoning Models Don't Always Say What They Think"),
    ("REF_EFRON", "bootstrap", "Bootstrap methods: another look at the jackknife"),
    ("REF_COHEN", "kappa", "A coefficient of agreement for nominal scales"),
    ("REF_WILSON", "Wilson-intervallum", "Probable inference, the law of succession, and statistical inference"),
    ("REF_YIN", "Yin-survey megjelenési helye", "A Survey on Multimodal Large Language Models"),
]


def main() -> None:
    if OUT.exists():
        sys.exit(f"{OUT} már létezik – nem írom felül")
    key = os.environ.get("OPENALEX_API_KEY")
    http = Http()
    rows = []
    for qid, role, title in QUERIES:
        params = {"filter": f"title.search:{title.replace(',', ' ')}", "per-page": 5,
                  "sort": "cited_by_count:desc", "select": SELECT}
        log_base = {"query_id": qid, "query_string": title, "found_via": "hivatkozás-pótlás",
                    "params": {k: v for k, v in params.items()}}
        if key:
            params["api_key"] = key
        resp = http.get("openalex", URL, params, log_base)
        if resp is None:
            print(f"{qid}: sikertelen", file=sys.stderr)
            continue
        raw_path = RAW / "openalex" / f"{qid}_p000.json"
        raw_path.write_text(resp.text, encoding="utf-8")
        results = resp.json().get("results", [])
        append_jsonl(QUERY_LOG, {**log_base, "timestamp": now_utc(), "source": "openalex",
                                 "http_status": 200, "n_results_returned": len(results),
                                 "n_new_after_dedup": None,
                                 "raw_response_path": str(raw_path.relative_to(RAW.parent)),
                                 "error": None, "status": "ok", "last_page": True,
                                 "total_available": resp.json().get("meta", {}).get("count")})
        for rank, w in enumerate(results, 1):
            loc = w.get("primary_location") or {}
            src = loc.get("source") or {}
            venues = sorted({(l.get("source") or {}).get("display_name") or "" for l in w.get("locations") or []} - {""})
            authors = "; ".join(a["author"]["display_name"] for a in w.get("authorships", [])[:6])
            rows.append({"query_id": qid, "role": role, "rank": rank, "openalex_id": w["id"],
                         "doi": w.get("doi") or "", "title": w.get("title") or "",
                         "year": w.get("publication_year"), "type": w.get("type"),
                         "authors_first6": authors, "primary_venue": src.get("display_name") or "",
                         "all_venues": " | ".join(venues), "cited_by": w.get("cited_by_count")})
        print(f"{qid}: {len(results)} találat")
    with OUT.open("w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader()
        wr.writerows(rows)
    print(f"kész: {OUT} ({len(rows)} sor)")


if __name__ == "__main__":
    main()
