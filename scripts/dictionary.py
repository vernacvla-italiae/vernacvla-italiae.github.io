"""Write the dictionary that the page shows under a word of a translation: dict/<lang>.json maps a word,
lowercase and without accents, to its entries [headword, gloss, pivot language, source], and
dict/sources.json lists the sources (title, url, license). Only the lexicons whose license lets them be
published are read (public domain, CC0, CC BY, CC BY-SA, GPL); those for research only are left out.

    python3 scripts/dictionary.py <data dir written by the fetchers>
"""
import collections, csv, json, re, sys, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(sys.argv[1])
OPEN = re.compile(r"public domain|CC0|CC BY|GPL", re.I)
CLOSED = re.compile(r"research use only|not redistributed|protected|not verified|have not verified|riserva", re.I)
PER_WORD = 6


def key(w):
    w = unicodedata.normalize("NFD", w.lower())
    return unicodedata.normalize("NFC", "".join(c for c in w if unicodedata.category(c) != "Mn")).strip(" .,;:!?'’\"")


def readme(d):
    f = d / "README.md"
    if not f.exists():
        return None
    lines = f.read_text(encoding="utf-8").splitlines()
    lic = next((l.split(":", 1)[1].strip() for l in lines if l.lower().startswith(("license:", "licence:"))), "")
    url = next((l.split(":", 1)[1].strip().split()[0] for l in lines if l.startswith("URL:")), "")
    return lines[0].lstrip("# ").strip(), url, lic


def lexicon(d):
    for name in ("lexicon.tsv", "pairs.tsv"):
        f = d / name
        if f.exists():
            rows = list(csv.DictReader(f.open(encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE))
            # a lexicon: most entries one or two words on the side of the variety
            if name == "lexicon.tsv" or rows and sum(len(r["text"].split()) <= 2 for r in rows) > .9 * len(rows):
                return rows
    return []


def main():
    sources, words = [], collections.defaultdict(lambda: collections.defaultdict(list))
    for d in sorted(p for p in DATA.glob("*/*") if p.is_dir()):
        info = readme(d)
        if not info or not OPEN.search(info[2]) or CLOSED.search(info[2]):
            continue
        rows = lexicon(d)
        if not rows:
            continue
        src = len(sources)
        sources.append({"title": info[0], "url": info[1], "license": "public domain" if re.search("public domain", info[2], re.I) and not re.search("CC", info[2].split(";")[0]) else re.split(r" \(|;|, ", info[2])[0].rstrip(".")})
        for r in rows:
            head, gloss = " ".join(r["text"].split()), " ".join(r["ref"].split())
            if not head or not gloss or len(head.split()) > 2:
                continue
            e = words[r["lang"]][key(head)]
            if len(e) < PER_WORD and not any(x[1].lower() == gloss.lower() for x in e):
                e.append([head, gloss, r["pivot"], src])
    out = ROOT / "dict"
    out.mkdir(exist_ok=True)
    (out / "sources.json").write_text(json.dumps(sources, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for lang, w in sorted(words.items()):
        (out / f"{lang}.json").write_text(json.dumps(w, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"{lang}: {len(w)} words")
    print(len(sources), "sources")


if __name__ == "__main__":
    main()
