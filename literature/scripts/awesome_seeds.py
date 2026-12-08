#!/usr/bin/env python3
"""GitHub „Awesome” gyűjtemények mint magforrás (TASK_01, Forrásadatbázisok).

A raw/awesome/*.md README-kből (letöltve: gh api, commit SHA: raw/awesome/_sources.txt) kigyűjti az
arxiv.org/abs|pdf azonosítókat, és az arXiv API id_list lekérésével rekorddá alakítja őket.
Nem-arXiv hivatkozások (konferencia-oldalak, GitHub) kimaradnak – ez korlát.

  awesome_seeds.py
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import harvest as h  # noqa: E402

AW = h.RAW / "awesome"
ID = re.compile(r"arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})")


def main():
    http, seen, dp = h.Http(), h.SeenSet(), h.done_pages()
    for md in sorted(AW.glob("*.md")):
        ids = sorted(set(ID.findall(md.read_text(encoding="utf-8"))))
        qid = f"AW_{md.stem}"
        chunks = [ids[i:i + 100] for i in range(0, len(ids), 100)]
        prev = dp.get(("arxiv", qid), {})
        for page, ch in enumerate(chunks):
            if page in prev:
                continue
            lp = {"page": page, "n_ids": len(ids), "repo_readme": md.name}
            base = {"query_id": qid, "query_string": f"arXiv ids from {md.name}", "params": lp,
                    "found_via": "awesome-lista", "snowball_depth": 1}
            r = http.get("arxiv", "https://export.arxiv.org/api/query",
                         {"id_list": ",".join(ch), "max_results": len(ch)}, base)
            if r is None:
                print(f"{qid} p{page}: FAILED", file=sys.stderr)
                break
            recs, _ = h.parse_arxiv(r.text)
            raw = h.save_raw("arxiv", f"{qid}_p{page:03d}", r.text, "xml")
            h.log_ok(base, "arxiv", lp, r, len(recs), seen.add(recs), raw, page == len(chunks) - 1)
            print(f"{qid} p{page}: {len(recs)}/{len(ch)}")


if __name__ == "__main__":
    main()
