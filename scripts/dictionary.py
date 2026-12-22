"""Write the dictionary that the page shows under a word of a translation: dict/<lang>.json maps a word,
lowercase and without accents, to its entries [headword, gloss, pivot language, source],
dict/<lang>.rev.json maps an Italian or English word to the entries whose gloss it is (for a translation
from the variety), and dict/sources.json lists the sources (title, url, license). Only the lexicons whose
license lets them be published are read (public domain, CC0, GPL, and CC BY in all its forms, the
non-commercial ones too, which a site without commerce that credits each source may publish); those for
research only are left out, and so are those whose sample was too noisy (NOISY).

    python3 scripts/dictionary.py <data dir written by the fetchers>
"""
import collections, csv, json, re, sys, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(sys.argv[1])
OPEN = re.compile(r"public domain|CC0|CC BY|GPL", re.I)
CLOSED = re.compile(r"research use only|not redistributed|protected|not verified|have not verified|riserva", re.I)
PER_WORD = 6
# sources left out until they are cleaned: OCR or alignment errors in a sample of their entries
NOISY = {"malara", "frisoni", "melchiori", "mattioli", "patriarchi", "ricci-trentino", "azzolini", "cesarini-sforza",
         "nazari-bellunese", "nazari-veneziano", "nazari-vicentino", "vecwikisource-glosse", "pirona",
         "ostermann-proverbi", "contursi-domestico", "santalbino", "angiolini", "casaccia"}
# corpora of sentences, whose short rows are titles or fragments rather than entries
SENTENCES = re.compile(r"wiki(pedia|voyage|books)|tatoeba|smorfia")
ARTICLE = re.compile(r"^(il|lo|la|i|gli|le|l'|l’|un|uno|una|un'|the|a|an|to) ", re.I)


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
            if d.name == "smol":   # GATITOS, the word list, is the part with clean=0
                return [r for r in rows if r["clean"] == "0"]
            # a lexicon: most entries one or two words on the side of the variety; in a vocabulary with
            # phrases besides (at least half the rows short) only the short rows are taken, below
            short = sum(len(r["text"].split()) <= 2 for r in rows)
            if name == "lexicon.tsv" or rows and (short > .9 * len(rows) or
                                                  short >= .5 * len(rows) and not SENTENCES.search(d.name)):
                return rows
    return []


def main():
    sources, words = [], collections.defaultdict(lambda: collections.defaultdict(list))
    for d in sorted(p for p in DATA.glob("*/*") if p.is_dir()):
        info = readme(d)
        if not info or not OPEN.search(info[2]) or CLOSED.search(info[2]) or d.name in NOISY:
            continue
        rows = lexicon(d)
        if not rows:
            continue
        src = len(sources)
        sources.append({"title": info[0], "url": info[1], "license": "public domain" if re.search("public domain", info[2], re.I) and not re.search("CC", info[2].split(";")[0]) else re.split(r" \(|;|, ", info[2])[0].rstrip(".")})
        for r in rows:
            head, gloss = (" ".join(x.split()).rstrip(".;:") for x in (r["text"], r["ref"]))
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
        rev = collections.defaultdict(list)   # every sense of the gloss, without its article, to the entry
        for e in w.values():
            for x in e:
                for part in re.split(r"[,;/]| o | or ", re.sub(r"\(.*?\)", "", x[1])):
                    k = key(ARTICLE.sub("", part.strip()))
                    if k and len(k.split()) <= 2 and len(rev[k]) < PER_WORD and x not in rev[k]:
                        rev[k].append(x)
        (out / f"{lang}.rev.json").write_text(json.dumps(rev, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"{lang}: {len(w)} words, {len(rev)} Italian or English words")
    print(len(sources), "sources")


if __name__ == "__main__":
    main()
