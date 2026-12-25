"""The sayings that the page recognises in a text or in its translation, and explains under it: the proverbs
of the it.wikiquote pages "Proverbi <demonym>" (CC BY-SA 4.0), for the variety the pipeline gives each page, each with its literal Italian translation and,
where the page gives it, its meaning and the Italian saying it is equivalent to (when the meaning names
one: "Equivalente all'italiano: «Chi dorme non piglia pesci»"); and the dialect proverbs that the collections of
Pitrè (1880), Reinsberg-Düringsfeld (1872-1875), Frisoni (1910), Ostermann (1876) and Tiraboschi (1875) print next
to the Italian proverb of the same sense, as reviewed in comuni/equivalenti-rivisti (fetch/equivalenti_rivisti.py).
The rows of a work not yet reviewed by hand (UNREVIEWED: the Sicilian phrases of Castagnola, 1863, about one in five
with an OCR error or a wrong equivalent) are left out, and its name is removed from the sources of a reviewed row.
A Wikiquote proverb wins over the same proverb of a collection, which only adds its Italian equivalent and its
source when the page has none. dict/<lang>.idioms.json is a list of [saying, literal translation, meaning,
sources, Italian equivalent], where sources is a Wikiquote page or "work|volume|page" (several joined by ";"), and
dict/idioms-sources.json maps each page to its address and each work to its citation, its scans and its licence;
dict/idioms-index.json lists the varieties that have a file.

    python3 scripts/idioms.py <data dir written by the fetchers>
"""
import csv
import difflib
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WQ = Path(sys.argv[1]) / "comuni" / "wikiquote-proverbi"
RAW = WQ / "raw"
REVIEWED = Path(sys.argv[1]) / "comuni" / "equivalenti-rivisti" / "idioms.tsv"
IA = "https://archive.org/details/"
# the collections of the reviewed rows: citation, scans (one per volume), what the number after the volume is
# ("p" a page of the scan, "no" an entry of the book), licence
WORKS = {
    "pitre": {"c": "G. Pitrè, Proverbi siciliani raccolti e confrontati con quelli degli altri dialetti d'Italia, Palermo 1880",
              "u": [IA + f"afm3499.00{n:02d}.001.umich.edu" for n in (8, 9, 10, 11)], "n": "p", "l": "pd"},
    "duringsfeld": {"c": "I. e O. von Reinsberg-Düringsfeld, Sprichwörter der germanischen und romanischen Sprachen, Leipzig 1872-1875",
                    "u": [IA + "sprichwrterder01druoft", IA + "sprichwrterder02dr"], "n": "no", "l": "pd"},
    "frisoni": {"c": "G. Frisoni, Dizionario moderno genovese-italiano, Genova 1910, Mille proverbi liguri",
                "u": [IA + "Dizionario-moderno-genovese-italiano-e-italiano-genovese-Arricchito-di-una-raccol-PHAIDRA_o_78919"], "l": "pd"},
    "ostermann": {"c": "V. Ostermann, Proverbi friulani, Udine 1876", "u": [IA + "OstermannProverbiFriulani"], "n": "p", "l": "pd"},
    "tiraboschi": {"c": "A. Tiraboschi, Raccolta di proverbi bergamaschi, Bergamo 1875",
                   "u": ["https://it.wikisource.org/wiki/Pagina:Raccolta_di_proverbi_bergamaschi.djvu/"], "n": "p",
                   "l": "CC BY-SA 4.0 (Wikisource)"},
}
# works whose rows in comuni/equivalenti-rivisti have no review in its reviews.tsv: not shown until they have one
UNREVIEWED = {"castagnola"}


def clean(s):
    s = re.sub(r"<ref[^>/]*/>|<ref[^>]*>.*?</ref>", "", s)
    s = re.sub(r"<[^>]+>", "", s)
    for _ in range(3):
        s = re.sub(r"\{\{(?:sic|small|[Ss]piegazione)\|([^{}]*)\}\}", r"\1", s)
        s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    s = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"\[https?://\S+ ([^\]]*)\]|\[https?://\S+\]", r"\1", s)
    s = s.replace("'''", "").replace("''", "").replace("‘", "'").replace(" | ", " / ")
    return re.sub(r"\s+", " ", s).strip(" :")


EQUIV = re.compile(r"(?:equivalent[ei]|analog[oa]|corrisponde|simile|come il proverbio|cfr\.?|vedi)[^«\"“]{0,60}"
                   r"[«\"“]([^»\"”]{6,120})[»\"”]", re.I)


def entries(text):
    out, cur = [], None
    for line in text.splitlines():
        if line.startswith("*") and "'''" in line:
            m = re.search(r"'''(.+?)'''", line)
            cur = [clean(m.group(1)), "", ""] if m else None
            if cur and cur[0]:
                out.append(cur)
        elif cur and re.match(r"^:[^:]", line) and not cur[1]:
            cur[1] = clean(line[1:])
        elif cur and line.startswith("::") and not line.startswith(":::") and not cur[2]:
            cur[2] = clean(line[2:])
        elif not line.startswith(":"):
            cur = None if line.strip() else cur
    return [e for e in out if e[1] and len(e[0].split()) >= 3]


def pages():
    """variety: the pages of its proverbs, as the converter of the pipeline assigned them (pairs.tsv, group = page)"""
    out = {}
    with open(WQ / "pairs.tsv", encoding="utf-8") as f:
        next(f)
        for line in f:
            c = line.rstrip("\n").split("\t")
            out.setdefault(c[0], set()).add(c[6])
    return {k: sorted(v) for k, v in sorted(out.items())}


def key(s):
    """a saying up to spelling: letters only, without accents, double letters single"""
    s = "".join(ch for ch in unicodedata.normalize("NFD", s.lower()) if ch.isalpha())
    return re.sub(r"(.)\1+", r"\1", s)


def same(a, b):
    m = difflib.SequenceMatcher(None, a, b, autojunk=False)
    return abs(len(a) - len(b)) <= 0.2 * max(len(a), 1) and m.quick_ratio() >= 0.88 and m.ratio() >= 0.88


def reviewed():
    """lang: [saying, literal, meaning, sources, equivalent] of comuni/equivalenti-rivisti"""
    out = {}
    with open(REVIEWED, encoding="utf-8") as f:
        for c in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            src = [x for x in c["sources"].split(";") if x.split("|")[0] not in UNREVIEWED]
            if not src:
                continue
            c["sources"] = ";".join(src)
            out.setdefault(c["lang"], []).append([c["saying"], c["literal_it"], c["meaning"], c["sources"], c["equivalent_it"]])
    return out


def main():
    sources, wq, more = {}, pages(), reviewed()
    for lang in sorted(set(wq) | set(more)):
        rows = []
        for p in wq.get(lang, []):
            name = f"Proverbi {p}"
            sources[name] = "https://it.wikiquote.org/wiki/" + name.replace(" ", "_")
            for e in entries((RAW / f"{name}.txt").read_text(encoding="utf-8")):
                eq = EQUIV.search(e[2])
                rows.append(e + [name, eq.group(1).strip(" .") if eq else ""])
        keys, added, filled = [key(r[0]) for r in rows], 0, 0
        for r in more.get(lang, []):
            for s in r[3].split(";"):
                if "|" not in s and s not in WORKS:
                    sources[s] = "https://it.wikiquote.org/wiki/" + s.replace(" ", "_")
            k = key(r[0])
            hit = next((i for i, kk in enumerate(keys) if same(k, kk)), None)
            if hit is None:
                rows.append(r)
                keys.append(k)
                added += 1
            elif not rows[hit][4]:
                rows[hit][4] = r[4]
                rows[hit][3] += "".join(";" + s for s in r[3].split(";") if s != rows[hit][3])
                filled += 1
        (ROOT / "dict" / f"{lang}.idioms.json").write_text(json.dumps(rows, ensure_ascii=False, separators=(",", ":")),
                                                         encoding="utf-8")
        size = (ROOT / "dict" / f"{lang}.idioms.json").stat().st_size
        print(lang, len(rows), "sayings,", sum(1 for r in rows if r[2]), "with a meaning,", sum(1 for r in rows if r[4]),
              "with an Italian equivalent (", added, "from the collections,", filled, "filled in ),", size // 1024, "KB")
    sources.update(WORKS)
    # the varieties that have a file of sayings, so that the page does not ask for one that is not there
    (ROOT / "dict" / "idioms-index.json").write_text(json.dumps(sorted(set(wq) | set(more))), encoding="utf-8")
    (ROOT / "dict" / "idioms-sources.json").write_text(json.dumps(sources, ensure_ascii=False, indent=0), encoding="utf-8")


if __name__ == "__main__":
    main()
