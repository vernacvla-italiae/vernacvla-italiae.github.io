"""Help the review of a translation of the site: mark the words of i18n/<lang>.json (with the
reader's corrections applied) that never occur in the variety side of its corpus, so that the
reader looks first at the sentences most likely wrong (an Italian word left as it is, a form
spelled in another way than in the data, a word of a neighbouring variety).

    python3 scripts/i18n_check.py <lang> <corpus dir written by build.py> [--all]

Each line is: share of the words seen in the corpus, the translation with the unseen words in
[brackets], and the Italian source; without --all only the lines with an unseen word are shown.
Names (capitalised words inside a sentence, or as in the Italian source) and numbers are not counted.
"""
import collections, csv, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
args = [a for a in sys.argv[1:] if not a.startswith("--")]
LANG, CORPUS = args[0], Path(args[1])
WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*", re.U)

seen = collections.Counter()
for f in (CORPUS / LANG).glob("*.tsv"):
    for r in csv.DictReader(open(f, encoding="utf-8"), delimiter="\t"):
        seen.update(w.lower() for w in WORD.findall(r[LANG]))
auto = json.load(open(ROOT / "i18n" / f"{LANG}.json", encoding="utf-8"))
over = ROOT / "i18n" / "overrides" / f"{LANG}.json"
auto.update(json.load(open(over, encoding="utf-8")) if over.exists() else {})


def check(text, it=""):
    out, n, k = [], 0, 0
    pos = 0
    for m in WORD.finditer(text):
        w = m.group(0)
        name = w[0].isupper() and (m.start() > 0 and text[:m.start()].rstrip()[-1:] not in ".:!?"
                                   or w.isupper() or re.search(r"\b" + re.escape(w) + r"\b", it))
        out.append(text[pos:m.start()])
        if not name:
            n += 1
            if seen[w.lower()] or seen[re.split(r"['’]", w.lower())[-1]]:
                k += 1
                out.append(w)
            else:
                out.append(f"[{w}]")
        else:
            out.append(w)
        pos = m.end()
    out.append(text[pos:])
    return (k / n if n else 1.0), "".join(out)


rows = sorted((check(t, it) + (it,) for it, t in auto.items()), key=lambda r: r[0])
for share, marked, it in rows:
    if "--all" in sys.argv or "[" in marked:
        print(f"{share:4.0%}  {marked}\n      it: {it}\n")
print(f"{len(rows)} strings, {sum('[' in r[1] for r in rows)} with unseen words; corpus of {sum(seen.values())} words")
