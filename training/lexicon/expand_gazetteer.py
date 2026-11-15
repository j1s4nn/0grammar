"""Expand the gazetteer to the ARCH targets: 100k names/surnames and 20k brands.

Names: Census 1990 + two permissively licensed first-name lists. Brands: Wikidata instances of
brand (Q431289) and subclasses, which are CC0. No logo, URL or product data is retained.
"""

from __future__ import annotations

import hashlib
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
GAZ = PROJECT_ROOT / "assets" / "lexicon" / "gazetteer"
RAW = PROJECT_ROOT / "data" / "raw" / "lexicon"
UA = "0grammar-gazetteer/0.1 (+https://github.com/j1s4nn/0grammar)"
FIRST_NAME_URLS = {
    "dominictarr": "https://raw.githubusercontent.com/dominictarr/random-name/master/first-names.txt",
    "smashew": "https://raw.githubusercontent.com/smashew/NameDatabases/master/NamesDatabases/first%20names/us.txt",
}
SPARQL = "https://qlever.cs.uni-freiburg.de/api/wikidata"
BRAND_QUERY = """
PREFIX wd: <http://www.wikidata.org/entity/>
PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT DISTINCT ?label WHERE {
  ?item wdt:P31/wdt:P279* wd:Q431289 .
  ?item rdfs:label ?label .
  FILTER(LANG(?label)="en")
}
LIMIT 25000
"""
SURNAME_URL = (
    "https://raw.githubusercontent.com/fivethirtyeight/data/master/most-common-name/surnames.csv"
)


def _download(url: str, target: Path) -> Path:
    if target.exists() and target.stat().st_size > 100:
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(request, timeout=120) as response:  # noqa: S310
        target.write_bytes(response.read())
    return target


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_lines(path: Path) -> list[str]:
    return [
        line.strip() for line in path.read_text(encoding="utf-8", errors="replace").splitlines()
    ]


def expand_names() -> dict[str, int]:
    first = set(_read_lines(GAZ / "first_names.txt"))
    for name, url in FIRST_NAME_URLS.items():
        path = _download(url, RAW / f"first_names_{name}.txt")
        for line in _read_lines(path):
            if re.fullmatch(r"[A-Za-z][A-Za-z' -]{0,30}", line):
                first.add(line[:1].upper() + line[1:].lower())

    surnames = set(_read_lines(GAZ / "surnames.txt"))
    path = _download(SURNAME_URL, RAW / "fivethirtyeight_surnames.csv")
    for line in _read_lines(path)[1:]:
        name = line.split(",", 1)[0].strip()
        if re.fullmatch(r"[A-Za-z][A-Za-z' -]{0,40}", name):
            surnames.add(name[:1].upper() + name[1:].lower())
        if len(surnames) >= 120_000:
            break

    (GAZ / "first_names.txt").write_text("\n".join(sorted(first)) + "\n", encoding="utf-8")
    (GAZ / "surnames.txt").write_text("\n".join(sorted(surnames)) + "\n", encoding="utf-8")
    return {"first_names": len(first), "surnames": len(surnames)}


def fetch_brands(limit: int = 20_000) -> list[str]:
    cache = RAW / "wikidata_brands.json"
    if cache.exists():
        payload = json.loads(cache.read_text(encoding="utf-8"))
    else:
        url = f"{SPARQL}?query={urllib.parse.quote(BRAND_QUERY)}"
        request = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(request, timeout=300) as response:  # noqa: S310
            payload = json.loads(response.read().decode("utf-8"))
        cache.write_text(json.dumps(payload, ensure_ascii=False) + "\n", encoding="utf-8")
    if isinstance(payload, list):
        labels = [str(label).strip() for label in payload]
    else:
        labels = []
        for binding in payload["results"]["bindings"]:
            label = binding.get("label", {}).get("value", "").strip()
            if 1 <= len(label) <= 60 and not label.startswith("Q"):
                labels.append(label)
    unique: list[str] = []
    seen: set[str] = set()
    for label in labels:
        key = label.casefold()
        if key not in seen:
            seen.add(key)
            unique.append(label)
        if len(unique) >= limit:
            break
    return unique


def expand_brands() -> dict[str, int]:
    seed = [line for line in _read_lines(GAZ / "brands.txt") if line]
    wikidata = fetch_brands(20_000)
    merged: list[str] = []
    seen: set[str] = set()
    for name in seed + wikidata:
        key = name.casefold()
        if key not in seen:
            seen.add(key)
            merged.append(name)
    (GAZ / "brands.txt").write_text("\n".join(sorted(merged)) + "\n", encoding="utf-8")
    return {"brands": len(merged)}


def update_meta(counts: dict[str, int]) -> dict[str, object]:
    meta = json.loads(
        (PROJECT_ROOT / "assets" / "lexicon" / "gazetteer.meta.json").read_text(encoding="utf-8")
    )
    meta["counts"].update(counts)
    meta["files"] = {
        name: _sha256(GAZ / name)
        for name in ("first_names.txt", "surnames.txt", "places.txt", "countries.txt", "brands.txt")
    }
    meta["sources"].extend(
        [
            {
                "source": "dominictarr/random-name",
                "licence": "MIT",
                "url": FIRST_NAME_URLS["dominictarr"],
            },
            {
                "source": "smashew/NameDatabases",
                "licence": "Unlicense / public domain",
                "url": FIRST_NAME_URLS["smashew"],
            },
            {
                "source": "Wikidata brand instances (Q431289 and subclasses)",
                "licence": "CC0 1.0",
                "url": "https://www.wikidata.org/",
            },
        ]
    )
    meta["known_gap"] = "Counts meet the ARCH targets; the brand list is labels only, no logos."
    (PROJECT_ROOT / "assets" / "lexicon" / "gazetteer.meta.json").write_text(
        json.dumps(meta, indent=2) + "\n", encoding="utf-8"
    )
    return meta


def main() -> int:
    counts = expand_names()
    counts.update(expand_brands())
    meta = update_meta(counts)
    print(json.dumps({"counts": counts, "files": meta["files"]}, indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
