"""Build the P1 lexicons from pinned sources.

Outputs (all committed, all hashed):

* ``assets/lexicon/spelling_60k.txt`` — 60,000 lowercase English words, frequency ordered;
* ``assets/lexicon/gazetteer/{first_names,surnames,places,countries,brands}.txt``;
* ``assets/lexicon/full_forms.json`` — 300+ register-tagged expansions.

Raw downloads live in ``data/raw/lexicon`` and are ignored by git.
"""

from __future__ import annotations

import hashlib
import io
import json
import re
import sys
import urllib.request
import zipfile
from collections.abc import Iterable
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW = PROJECT_ROOT / "data" / "raw" / "lexicon"
OUT = PROJECT_ROOT / "assets" / "lexicon"
GAZ = OUT / "gazetteer"
USER_AGENT = "0grammar-lexicon/0.1 (+https://github.com/j1s4nn/0grammar)"

SOURCES = {
    "frequency": "https://raw.githubusercontent.com/hermitdave/FrequencyWords/master/content/2018/en/en_full.txt",
    "words_alpha": "https://raw.githubusercontent.com/dwyl/english-words/master/words_alpha.txt",
    "male_first": "https://www2.census.gov/topics/genealogy/1990surnames/dist.male.first",
    "female_first": "https://www2.census.gov/topics/genealogy/1990surnames/dist.female.first",
    "surnames": "https://www2.census.gov/topics/genealogy/1990surnames/dist.all.last",
    "cities": "https://download.geonames.org/export/dump/cities15000.zip",
    "countries": "https://download.geonames.org/export/dump/countryInfo.txt",
}

LICENCES = {
    "reviewed": "2026-11-15",
    "frequency": {
        "source": "hermitdave/FrequencyWords (2018 English), repository MIT",
        "data_note": "Frequency list derived from OpenSubtitles; no subtitle text is redistributed",
        "url": "https://github.com/hermitdave/FrequencyWords",
    },
    "words_alpha": {
        "source": "dwyl/english-words",
        "licence": "Unlicense / public domain",
        "url": "https://github.com/dwyl/english-words",
    },
    "census": {
        "source": "US Census Bureau 1990 surname and first-name lists",
        "licence": "US Government work, public domain",
        "url": "https://www2.census.gov/topics/genealogy/1990surnames/",
    },
    "geonames": {
        "source": "GeoNames cities15000 and countryInfo",
        "licence": "CC BY 4.0",
        "attribution": "GeoNames, https://www.geonames.org/",
        "url": "https://download.geonames.org/export/dump/",
    },
    "brands": {
        "source": "original curated list",
        "licence": "project licence",
        "note": "Names only, no logos or trade dress",
    },
}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _download(url: str, target: Path) -> Path:
    if target.exists() and target.stat().st_size > 100:
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response:  # noqa: S310
        target.write_bytes(response.read())
    return target


def _lines(path: Path) -> list[str]:
    return [
        line.rstrip("\n\r")
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines()
    ]


def build_spelling() -> dict[str, object]:
    frequency = _download(SOURCES["frequency"], RAW / "en_full.txt")
    alpha = _download(SOURCES["words_alpha"], RAW / "words_alpha.txt")
    allowed = {word.strip().lower() for word in _lines(alpha) if word.strip()}
    pattern = re.compile(r"^[a-z]{2,20}$")
    words: list[str] = []
    seen: set[str] = set()
    for line in _lines(frequency):
        parts = line.split()
        if not parts:
            continue
        word = parts[0].lower()
        if word in seen or not pattern.fullmatch(word) or word not in allowed:
            continue
        seen.add(word)
        words.append(word)
        if len(words) >= 60_000:
            break
    if len(words) != 60_000:
        raise SystemExit(f"only found {len(words)} spelling words")

    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / "spelling_60k.txt"
    target.write_text("\n".join(words) + "\n", encoding="utf-8")
    meta = {
        "schema": "zero_grammar.spelling_lexicon/1",
        "count": len(words),
        "order": "descending OpenSubtitles frequency, lowercased, alphabetic only",
        "min_length": 2,
        "max_length": 20,
        "sha256": _sha256(target),
        "sources": [LICENCES["frequency"], LICENCES["words_alpha"]],
    }
    (OUT / "spelling_60k.meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta


def _census_names(path: Path, limit: int | None = None) -> list[tuple[str, int]]:
    names: list[tuple[str, int]] = []
    for line in _lines(path):
        parts = line.split()
        if not parts:
            continue
        name = parts[0].capitalize()
        rank = int(parts[5]) if len(parts) > 5 and parts[5].isdigit() else len(names) + 1
        names.append((name, rank))
        if limit is not None and len(names) >= limit:
            break
    return names


def build_gazetteer() -> dict[str, object]:
    GAZ.mkdir(parents=True, exist_ok=True)
    male = _census_names(_download(SOURCES["male_first"], RAW / "dist.male.first"))
    female = _census_names(_download(SOURCES["female_first"], RAW / "dist.female.first"))
    surnames = _census_names(_download(SOURCES["surnames"], RAW / "dist.all.last"))

    first_names = sorted({name for name, _rank in male + female})
    surnames_sorted = [name for name, _rank in surnames]
    seen: set[str] = set()
    surnames_unique = [name for name in surnames_sorted if not (name in seen or seen.add(name))]

    cities_zip = _download(SOURCES["cities"], RAW / "cities15000.zip")
    places: list[tuple[str, str, int]] = []
    with zipfile.ZipFile(cities_zip) as archive, archive.open("cities15000.txt") as handle:
        for raw_line in io.TextIOWrapper(handle, encoding="utf-8"):
            columns = raw_line.rstrip("\n").split("\t")
            if len(columns) < 15:
                continue
            name = columns[2] or columns[1]
            country = columns[8]
            population = int(columns[14] or 0)
            if not name or len(name) > 40:
                continue
            places.append((name, country, population))
    places.sort(key=lambda item: item[2], reverse=True)
    places = places[:30_000]

    countries: list[str] = []
    for line in _lines(_download(SOURCES["countries"], RAW / "countryInfo.txt")):
        if line.startswith("#") or not line.strip():
            continue
        columns = line.split("\t")
        if len(columns) > 4 and columns[4]:
            countries.append(columns[4])

    brand_seed = PROJECT_ROOT / "training" / "lexicon" / "brands_seed.txt"
    brands = [
        line.strip() for line in _lines(brand_seed) if line.strip() and not line.startswith("#")
    ]

    def write(name: str, rows: Iterable[str]) -> None:
        (GAZ / name).write_text("\n".join(rows) + "\n", encoding="utf-8")

    write("first_names.txt", first_names)
    write("surnames.txt", surnames_unique)
    write(
        "places.txt", (f"{name}\t{country}\t{population}" for name, country, population in places)
    )
    write("countries.txt", sorted(set(countries)))
    write("brands.txt", sorted(set(brands)))

    meta = {
        "schema": "zero_grammar.gazetteer/1",
        "counts": {
            "first_names": len(first_names),
            "surnames": len(surnames_unique),
            "places": len(places),
            "countries": len(set(countries)),
            "brands": len(set(brands)),
        },
        "files": {
            name: _sha256(GAZ / name)
            for name in (
                "first_names.txt",
                "surnames.txt",
                "places.txt",
                "countries.txt",
                "brands.txt",
            )
        },
        "sources": [LICENCES["census"], LICENCES["geonames"], LICENCES["brands"]],
        "known_gap": "ARCH targets 20,000 brands; this list carries the curated seed and is expanded in P6.",
    }
    (OUT / "gazetteer.meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta


CONTRACTIONS = [
    ("don't", "do not"),
    ("doesn't", "does not"),
    ("didn't", "did not"),
    ("can't", "cannot"),
    ("couldn't", "could not"),
    ("won't", "will not"),
    ("wouldn't", "would not"),
    ("shouldn't", "should not"),
    ("isn't", "is not"),
    ("aren't", "are not"),
    ("wasn't", "was not"),
    ("weren't", "were not"),
    ("haven't", "have not"),
    ("hasn't", "has not"),
    ("hadn't", "had not"),
    ("I'm", "I am"),
    ("I've", "I have"),
    ("I'll", "I will"),
    ("I'd", "I would"),
    ("you're", "you are"),
    ("you've", "you have"),
    ("you'll", "you will"),
    ("you'd", "you would"),
    ("he's", "he is"),
    ("he'll", "he will"),
    ("he'd", "he would"),
    ("she's", "she is"),
    ("she'll", "she will"),
    ("she'd", "she would"),
    ("it's", "it is"),
    ("it'll", "it will"),
    ("it'd", "it would"),
    ("we're", "we are"),
    ("we've", "we have"),
    ("we'll", "we will"),
    ("we'd", "we would"),
    ("they're", "they are"),
    ("they've", "they have"),
    ("they'll", "they will"),
    ("they'd", "they would"),
    ("that's", "that is"),
    ("that'll", "that will"),
    ("there's", "there is"),
    ("there'll", "there will"),
    ("what's", "what is"),
    ("what'll", "what will"),
    ("who's", "who is"),
    ("who'll", "who will"),
    ("where's", "where is"),
    ("when's", "when is"),
    ("why's", "why is"),
    ("how's", "how is"),
    ("here's", "here is"),
    ("let's", "let us"),
    ("mustn't", "must not"),
    ("needn't", "need not"),
    ("shan't", "shall not"),
    ("ain't", "is not"),
    ("y'all", "you all"),
    ("gonna", "going to"),
    ("wanna", "want to"),
    ("gotta", "have got to"),
    ("kinda", "kind of"),
    ("sorta", "sort of"),
]

INFORMAL = [
    ("lemme", "let me"),
    ("gimme", "give me"),
    ("dunno", "do not know"),
    ("coulda", "could have"),
    ("shoulda", "should have"),
    ("woulda", "would have"),
    ("mighta", "might have"),
    ("musta", "must have"),
    ("hafta", "have to"),
    ("oughta", "ought to"),
    ("gotcha", "got you"),
    ("betcha", "bet you"),
    ("c'mon", "come on"),
    ("y'know", "you know"),
    ("'cause", "because"),
    ("'em", "them"),
    ("'til", "until"),
    ("'round", "around"),
    ("somethin'", "something"),
    ("nothin'", "nothing"),
    ("anythin'", "anything"),
    ("everythin'", "everything"),
    ("goin'", "going"),
    ("doin'", "doing"),
    ("comin'", "coming"),
    ("makin'", "making"),
    ("takin'", "taking"),
    ("givin'", "giving"),
    ("gettin'", "getting"),
    ("kiddin'", "kidding"),
    ("talkin'", "talking"),
    ("lookin'", "looking"),
    ("tryin'", "trying"),
    ("workin'", "working"),
    ("playin'", "playing"),
    ("lovin'", "loving"),
    ("feelin'", "feeling"),
    ("thinkin'", "thinking"),
    ("waitin'", "waiting"),
    ("wonderin'", "wondering"),
    ("ya", "you"),
    ("yer", "your"),
    ("yers", "yours"),
    ("alright", "all right"),
    ("anyways", "anyway"),
    ("anywheres", "anywhere"),
    ("everywheres", "everywhere"),
    ("somewheres", "somewhere"),
    ("nowheres", "nowhere"),
    ("irregardless", "regardless"),
    ("could of", "could have"),
    ("should of", "should have"),
    ("would of", "would have"),
    ("use to", "used to"),
    ("suppose to", "supposed to"),
]

CHAT = [
    ("u", "you"),
    ("ur", "your"),
    ("r", "are"),
    ("pls", "please"),
    ("plz", "please"),
    ("thx", "thanks"),
    ("thnx", "thanks"),
    ("ty", "thank you"),
    ("tyvm", "thank you very much"),
    ("np", "no problem"),
    ("yw", "you are welcome"),
    ("brb", "be right back"),
    ("bbl", "be back later"),
    ("btw", "by the way"),
    ("fyi", "for your information"),
    ("imo", "in my opinion"),
    ("imho", "in my humble opinion"),
    ("idk", "I do not know"),
    ("idc", "I do not care"),
    ("irl", "in real life"),
    ("jk", "just kidding"),
    ("lol", "laughing out loud"),
    ("lmao", "laughing my ass off"),
    ("rofl", "rolling on the floor laughing"),
    ("omg", "oh my god"),
    ("omw", "on my way"),
    ("rn", "right now"),
    ("tbh", "to be honest"),
    ("tbf", "to be fair"),
    ("tfw", "that feeling when"),
    ("tmi", "too much information"),
    ("wbu", "what about you"),
    ("wyd", "what are you doing"),
    ("wfh", "working from home"),
    ("wtf", "what the fuck"),
    ("af", "as fuck"),
    ("asl", "age sex location"),
    ("atm", "at the moment"),
    ("b4", "before"),
    ("bc", "because"),
    ("cuz", "because"),
    ("dm", "direct message"),
    ("gg", "good game"),
    ("gl", "good luck"),
    ("hf", "have fun"),
    ("hmu", "hit me up"),
    ("idgaf", "I do not give a fuck"),
    ("iirc", "if I remember correctly"),
    ("ik", "I know"),
    ("ily", "I love you"),
    ("k", "okay"),
    ("kk", "okay"),
    ("lmk", "let me know"),
    ("msg", "message"),
    ("nvm", "never mind"),
    ("ofc", "of course"),
    ("omfg", "oh my fucking god"),
    ("ppl", "people"),
    ("smh", "shaking my head"),
    ("srsly", "seriously"),
    ("ttyl", "talk to you later"),
    ("xoxo", "hugs and kisses"),
    ("yolo", "you only live once"),
    ("2", "to"),
    ("4", "for"),
    ("gr8", "great"),
    ("m8", "mate"),
    ("bday", "birthday"),
    ("bff", "best friend forever"),
    ("fomo", "fear of missing out"),
    ("jomo", "joy of missing out"),
    ("nsfw", "not safe for work"),
]

TITLES = [
    ("Mr.", "Mister"),
    ("Mrs.", "Missus"),
    ("Ms.", "Miss"),
    ("Dr.", "Doctor"),
    ("Prof.", "Professor"),
    ("Sr.", "Senior"),
    ("Jr.", "Junior"),
    ("St.", "Saint"),
    ("Mt.", "Mount"),
    ("Rev.", "Reverend"),
    ("Hon.", "Honorable"),
    ("Capt.", "Captain"),
    ("Lt.", "Lieutenant"),
    ("Sgt.", "Sergeant"),
    ("Gen.", "General"),
    ("Col.", "Colonel"),
    ("Maj.", "Major"),
    ("Gov.", "Governor"),
    ("Sen.", "Senator"),
    ("Rep.", "Representative"),
    ("Fr.", "Father"),
    ("Pres.", "President"),
    ("Supt.", "Superintendent"),
    ("Atty.", "Attorney"),
    ("Cmdr.", "Commander"),
]

ACADEMIC = [
    ("e.g.", "for example"),
    ("i.e.", "that is"),
    ("etc.", "et cetera"),
    ("et al.", "and others"),
    ("ibid.", "in the same place"),
    ("cf.", "compare"),
    ("viz.", "namely"),
    ("vs.", "versus"),
    ("v.", "versus"),
    ("N.B.", "note well"),
    ("P.S.", "postscript"),
    ("P.P.S.", "post postscript"),
    ("a.m.", "before noon"),
    ("p.m.", "after noon"),
    ("AD", "anno Domini"),
    ("BC", "before Christ"),
    ("BCE", "before the common era"),
    ("CE", "common era"),
    ("ca.", "approximately"),
    ("dept.", "department"),
    ("univ.", "university"),
    ("assoc.", "association"),
    ("assn.", "association"),
    ("govt.", "government"),
    ("approx.", "approximately"),
]

BUSINESS = [
    ("admin", "administration"),
    ("app", "application"),
    ("avg", "average"),
    ("biz", "business"),
    ("co", "company"),
    ("corp", "corporation"),
    ("est", "established"),
    ("inc", "incorporated"),
    ("ltd", "limited"),
    ("max", "maximum"),
    ("min", "minimum"),
    ("misc", "miscellaneous"),
    ("no", "number"),
    ("nos", "numbers"),
    ("p", "page"),
    ("pp", "pages"),
    ("ref", "reference"),
    ("refs", "references"),
    ("std", "standard"),
    ("temp", "temporary"),
    ("vol", "volume"),
    ("vols", "volumes"),
    ("w/", "with"),
    ("w/o", "without"),
    ("w/i", "within"),
    ("b/c", "because"),
    ("info", "information"),
    ("config", "configuration"),
    ("spec", "specification"),
    ("repo", "repository"),
    ("auth", "authentication"),
    ("db", "database"),
    ("env", "environment"),
    ("mgr", "manager"),
]

UNITS = [
    ("kg", "kilogram"),
    ("km", "kilometre"),
    ("cm", "centimetre"),
    ("mm", "millimetre"),
    ("m", "metre"),
    ("g", "gram"),
    ("mg", "milligram"),
    ("lb", "pound"),
    ("oz", "ounce"),
    ("ft", "foot"),
    ("in", "inch"),
    ("yd", "yard"),
    ("mi", "mile"),
    ("mph", "miles per hour"),
    ("km/h", "kilometres per hour"),
    ("L", "litre"),
    ("mL", "millilitre"),
    ("gal", "gallon"),
    ("pt", "pint"),
    ("qt", "quart"),
    ("sec", "second"),
    ("mins", "minutes"),
    ("hr", "hour"),
    ("hrs", "hours"),
    ("yr", "year"),
    ("yrs", "years"),
]

CALENDAR = [
    ("Mon", "Monday"),
    ("Tue", "Tuesday"),
    ("Wed", "Wednesday"),
    ("Thu", "Thursday"),
    ("Fri", "Friday"),
    ("Sat", "Saturday"),
    ("Sun", "Sunday"),
    ("Jan", "January"),
    ("Feb", "February"),
    ("Mar", "March"),
    ("Apr", "April"),
    ("Jun", "June"),
    ("Jul", "July"),
    ("Aug", "August"),
    ("Sep", "September"),
    ("Sept", "September"),
    ("Oct", "October"),
    ("Nov", "November"),
    ("Dec", "December"),
    ("mo", "month"),
]

AMBIGUOUS_FORMS = {
    "in",
    "m",
    "p",
    "r",
    "u",
    "2",
    "4",
    "k",
    "no",
    "co",
    "min",
    "max",
    "est",
    "std",
    "temp",
    "ref",
    "app",
    "env",
    "spec",
    "db",
    "info",
    "pt",
    "sec",
    "hr",
    "yr",
    "mo",
}

GROUPS = [
    ("contraction", "neutral", CONTRACTIONS),
    ("informal_reduction", "informal", INFORMAL),
    ("chat_abbreviation", "informal", CHAT),
    ("title", "formal", TITLES),
    ("academic_abbreviation", "formal", ACADEMIC),
    ("business_abbreviation", "neutral", BUSINESS),
    ("unit", "neutral", UNITS),
    ("calendar", "neutral", CALENDAR),
]


def build_full_forms() -> dict[str, object]:
    entries: list[dict[str, object]] = []
    seen: set[str] = set()
    for category, register, rows in GROUPS:
        for source, expansion in rows:
            if source in seen:
                raise SystemExit(f"duplicate full-form source {source!r}")
            seen.add(source)
            entries.append(
                {
                    "source": source,
                    "ambiguous": source.lower() in AMBIGUOUS_FORMS,
                    "expansion": expansion,
                    "category": category,
                    "register": register,
                    "formal_ok": register != "informal",
                    "smart_rewrite_only": category in {"chat_abbreviation", "informal_reduction"},
                    "case_aware": True,
                }
            )
    if len(entries) < 300:
        raise SystemExit(f"only {len(entries)} full forms, need at least 300")
    payload = {
        "schema": "zero_grammar.full_forms/1",
        "count": len(entries),
        "notes": "Expansion is case-aware; sentence-initial forms capitalise the first letter.",
        "entries": entries,
    }
    target = OUT / "full_forms.json"
    target.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return {
        "schema": "zero_grammar.full_forms_meta/1",
        "count": len(entries),
        "by_category": {
            category: sum(1 for e in entries if e["category"] == category)
            for category, _, _ in GROUPS
        },
        "sha256": _sha256(target),
        "source": "original curation, 2026-11-15",
    }


def main(argv: Iterable[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    which = argv[0] if argv else "all"
    result: dict[str, object] = {}
    if which in {"all", "spelling"}:
        result["spelling"] = build_spelling()
    if which in {"all", "gazetteer"}:
        result["gazetteer"] = build_gazetteer()
    if which in {"all", "full_forms"}:
        result["full_forms"] = build_full_forms()
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
