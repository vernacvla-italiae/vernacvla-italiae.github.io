"""The sayings that the page recognises in a text or in its translation, and explains under it: the proverbs
of the it.wikiquote pages "Proverbi <demonym>" (CC BY-SA 4.0), for the variety the pipeline gives each page, each with its literal Italian translation and,
where the page gives it, its meaning. dict/<lang>.idioms.json is a list of [saying, literal translation,
meaning, page], and dict/idioms-sources.json maps each page to its address.

    python3 scripts/idioms.py <data dir written by the fetchers>
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WQ = Path(sys.argv[1]) / "comuni" / "wikiquote-proverbi"
RAW = WQ / "raw"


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


def main():
    sources = {}
    for lang, pages_ in pages().items():
        rows = []
        for p in pages_:
            name = f"Proverbi {p}"
            sources[name] = "https://it.wikiquote.org/wiki/" + name.replace(" ", "_")
            rows += [e + [name] for e in entries((RAW / f"{name}.txt").read_text(encoding="utf-8"))]
        (ROOT / "dict" / f"{lang}.idioms.json").write_text(json.dumps(rows, ensure_ascii=False, separators=(",", ":")),
                                                         encoding="utf-8")
        print(lang, len(rows), "sayings,", sum(1 for r in rows if r[2]), "with a meaning")
    (ROOT / "dict" / "idioms-sources.json").write_text(json.dumps(sources, ensure_ascii=False, indent=0), encoding="utf-8")


if __name__ == "__main__":
    main()
