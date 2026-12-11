"""Provenance script: builds K7_mock_source/data/records.json from authoritative sources.

Run once by the kit author (needs network); the evaluation itself never runs it. Kept so a reviewer can
re-derive every served bibliographic field. Sources:
  - arXiv API (export.arxiv.org/api/query): title, authors, abstract (arXiv metadata is CC0), dates, comment.
  - arXiv abs pages: per-version submission history and the licence shown for each served version.
  - ACL Anthology BibTeX (aclanthology.org/<id>.bib): proceedings records.
The abstract of the ACL-only paper (N19-1419) is taken from the ACL PDF stored in K1 (CC BY 4.0), via pdftotext.

Usage:  python -I build_records.py <kit_dir>
"""
import json
import re
import subprocess
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ARXIV_IDS = [
    # K1
    "2211.00593", "1905.10650", "2210.13382", "2309.00941", "2309.08600", "2209.10652", "2301.05062",
    "2404.14082",
    # K2
    "2209.11895", "2202.05262", "2304.14997", "2301.05217", "2012.14913", "1909.03368", "1902.10186",
    "2402.17700", "2207.13243", "2106.06981", "1704.05796", "1506.02078", "1704.01444", "1602.04938",
    "1705.07874", "2009.03300", "2205.14135", "2106.09685", "2001.08361",
    # K3 base paper
    "2203.15556",
]
# Version-level licence and history are recorded only for items whose versions the kit serves.
VERSIONED = {"2211.00593", "1905.10650", "2210.13382", "2309.00941", "2309.08600", "2209.10652", "2301.05062",
             "2404.14082"}
ACL_IDS = ["N19-1419", "2023.blackboxnlp-1.2"]
NS = {"a": "http://www.w3.org/2005/Atom", "x": "http://arxiv.org/schemas/atom"}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "mi-synthesis-eval-kit/1 (offline kit builder)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", errors="replace")


def norm(s):
    return " ".join(s.split()) if s else None


def arxiv_records():
    url = "https://export.arxiv.org/api/query?max_results=100&id_list=" + ",".join(ARXIV_IDS)
    root = ET.fromstring(get(url))
    out = []
    for e in root.findall("a:entry", NS):
        full = e.find("a:id", NS).text.rsplit("/abs/", 1)[1]
        aid, latest = re.match(r"(.+?)v(\d+)$", full).groups()
        rec = {
            "record_id": f"preprints:{aid}",
            "source": "preprints",
            "identifiers": {"arxiv": aid},
            "title": norm(e.find("a:title", NS).text),
            "authors": [a.find("a:name", NS).text for a in e.findall("a:author", NS)],
            "year": int(e.find("a:published", NS).text[:4]),
            "abstract": norm(e.find("a:summary", NS).text),
            "comment": norm(getattr(e.find("x:comment", NS), "text", None)),
            "url": f"https://arxiv.org/abs/{aid}",
            "latest_version_upstream": int(latest),
            "versions": [],
        }
        if aid in VERSIONED:
            page = get(f"https://arxiv.org/abs/{aid}")
            hist = page[page.find("Submission history"):]
            hist = re.sub(r"<[^>]+>", " ", hist[: hist.find("</div>")])
            for v, date in re.findall(r"\[v(\d+)\]\s+\w{3}, (\d{1,2} \w{3} \d{4})", hist):
                vpage = get(f"https://arxiv.org/abs/{aid}v{v}")
                lic = re.search(r'href="(https?://(?:creativecommons\.org|arxiv\.org/licenses)/[^"]+)"', vpage)
                rec["versions"].append({"version": f"v{v}", "date": date, "license": lic.group(1) if lic else None})
                time.sleep(1)
        out.append(rec)
        time.sleep(0.5)
    return out


def bib_field(bib, name):
    m = re.search(name + r'\s*=\s*"(.*?)",?\n', bib, re.S)
    return norm(m.group(1)) if m else None


def acl_records(kit_dir):
    out = []
    for aid in ACL_IDS:
        bib = get(f"https://aclanthology.org/{aid}.bib")
        authors = [norm(a) for a in re.split(r"\s+and\s+", bib_field(bib, "author"))]
        out.append({
            "record_id": f"proceedings:{aid}",
            "source": "proceedings",
            "identifiers": {"acl": aid, "doi": bib_field(bib, "doi")},
            "title": bib_field(bib, "title").replace("{", "").replace("}", ""),
            "authors": [" ".join(reversed([p.strip() for p in a.split(",", 1)])) for a in authors],
            "year": int(bib_field(bib, "year")),
            "venue": bib_field(bib, "booktitle").replace("{", "").replace("}", ""),
            "pages": bib_field(bib, "pages"),
            "abstract": None,
            "url": bib_field(bib, "url"),
            "versions": [{"version": "proceedings", "date": f"{bib_field(bib, 'month')} {bib_field(bib, 'year')}",
                          "license": "https://creativecommons.org/licenses/by/4.0/"}],
        })
        time.sleep(1)
    pdf = Path(kit_dir) / "K1_corpus/pdfs/hewitt2019structural/ACL-N19-1419.pdf"
    text = " ".join(subprocess.run(["pdftotext", "-q", "-enc", "UTF-8", str(pdf), "-"], capture_output=True, text=True,
                                   encoding="utf-8", errors="replace").stdout.split())
    m = re.search(r"Abstract (.*?) 1 Introduction", text)
    out[0]["abstract"] = m.group(1) if m else None
    return out


def main():
    kit = Path(sys.argv[1])
    recs = arxiv_records() + acl_records(kit)
    nanda = next(r for r in recs if r["identifiers"].get("arxiv") == "2309.00941")
    next(r for r in recs if r["identifiers"].get("acl") == "2023.blackboxnlp-1.2")["abstract"] = nanda["abstract"]
    recs.sort(key=lambda r: r["record_id"])
    dest = kit / "K7_mock_source/data/records.json"
    dest.write_text(json.dumps({"built": time.strftime("%Y-%m-%d"), "records": recs}, indent=1, ensure_ascii=False),
                    encoding="utf-8")
    print(f"wrote {len(recs)} records to {dest}")


if __name__ == "__main__":
    main()
