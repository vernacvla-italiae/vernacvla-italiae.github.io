"""The pairs and the sources of each variety on the page, counted from the data as build.py reads it.

    python3 scripts/sources.py --data ../data --pipeline ../vernacvla

Every reader of vernacvla/sources.py is run for each variety (the Ladin, Lombard and Occitan ones
routed to their language tokens, as build.py does), and a pair is counted once if its text, pivot
and reference are equal to those of another, as build.py dedupes them. Two things are written into
index.html: the count of pairs of each row of the table of the varieties, and SRC, the largest
sources of each card (title and address from the README of the source in the data folder, licence,
pairs, joined when two folders have the same title), which the card lists before the link to the whole list in sources.py; the rows go from
the most pairs to the fewest.
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
# the cards that join more than one language token
CARD = {"lld": ("lld", "lld_gherd", "lld_fassan", "lld_misc"), "lmo": ("lmo", "lmo_east"), "oci": ("oci_alp", "oci")}
TOP = 8
# the sources read by a function of sources.py rather than from a pairs.tsv of fetch/
NAMED = {"oldi-seed": ("OLDI Seed", "https://huggingface.co/datasets/openlanguagedata/oldi_seed"),
         "zenamt": ("ZenaMT", "https://huggingface.co/ConseggioLigure"),
         "micura-lld_valbadia": ("Micurá de Rü dictionaries, Val Badia", "https://huggingface.co/sfrontull"),
         "micura-lld_gherd": ("Micurá de Rü dictionaries, Gherdëina", "https://huggingface.co/sfrontull"),
         "pms-wiki-mined": ("pms-wiki-mined, from Wikipedia", "https://huggingface.co/datasets/offelia39/pms-wiki-mined-corpora"),
         "codet-asit": ("CoDET, the ASIt sentences of the University of Padova", "https://github.com/mahfuzibnalam/dialect_mt"),
         "wikipedia-cx": ("Wikipedia Content Translation", "https://dumps.wikimedia.org/other/contenttranslation/"),
         "google-smol": ("SMOL (Google)", "https://huggingface.co/datasets/google/smol"),
         "bouquet": ("BOUQuET (Meta)", "https://huggingface.co/datasets/facebook/bouquet"),
         "mediawiki": ("MediaWiki interface messages", "https://translatewiki.net"),
         "minecraft": ("Minecraft translations", "https://huggingface.co/datasets/NetherQuartz/minecraft-translations"),
         "weblate": ("Weblate and Pontoon interface strings", "https://huggingface.co/ayymen"),
         "altamura-ieri": ("Proverbs of Altamura Ieri", "https://www.altamuraieri.it/proverbi/a"),
         "vito-barone": ("Proverbs of Altamura, Vito Barone", "https://www.vitobarone.it/altamura/proverbi.htm")}


def readme(path):
    try:
        t = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return "", ""
    url = re.search(r"^URL: *<?(https?://[^\s>;,]+)", t, re.M)
    return short(t.splitlines()[0].lstrip("# ")), url.group(1).rstrip(".)") if url else ""


def short(s):
    """The name of a work, without what follows it in parentheses or after a colon."""
    return re.split(r" \(|: | - ", s, maxsplit=1)[0].strip()


def order(html):
    """The rows of the table of the varieties, from the most pairs to the fewest."""
    rows = re.findall(r'^  <tr data-v=.*\n', html, re.M)
    n = lambda r: int(re.search(r"</td><td>([\d,]+)</td>", r).group(1).replace(",", ""))
    block = "".join(rows)
    assert block in html
    return html.replace(block, "".join(sorted(rows, key=n, reverse=True)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--pipeline", type=Path, required=True)
    a = ap.parse_args()
    sys.path.insert(0, str(a.pipeline))
    import vernacvla.sources as S
    from build import clean

    # the Ladin, Lombard and Occitan readers are routed to their tokens: read them before the routing
    routed = {**{l: (S._LADIN_READERS, S._ladin_variety) for l in S.LADIN},
              **{l: (S._LMO_READERS, S._lombard_variety) for l in ("lmo", "lmo_east")},
              "oci_alp": (S._OCI_READERS, lambda p: "oci_alp")}
    html = (SITE / "index.html").read_text(encoding="utf-8")
    rows = re.findall(r'<tr data-v="(\w+)"', html)
    pairs, src = {}, {}
    for v in rows:
        langs = CARD.get(v, (v,))
        readers = {}
        for l in langs:
            rs, variety = routed.get(l, (S.SOURCES.get(l, []), None))
            for r in rs:
                readers.setdefault(r, set()).add(variety)
        seen, by = set(), Counter()
        for read, varieties in readers.items():
            # a reader of a pairs.tsv of fetch/ carries its folder (sources._tables)
            rel = read.__defaults__[0] if read.__defaults__ and len(read.__defaults__) == 3 else None
            for p in read(a.data):
                lang = next((f(p) for f in varieties if f), p.lang)
                t, r = clean(p.text).strip(), clean(p.ref).strip()
                if lang in langs and t and r and (t, p.pivot, r) not in seen:
                    seen.add((t, p.pivot, r))
                    if p.source.startswith("opus-"):
                        title, url = "OPUS " + p.source[5:], "https://opus.nlpl.eu/"
                    elif p.source in NAMED:
                        title, url = NAMED[p.source]
                    else:
                        title, url = readme(a.data / rel / "README.md") if rel else (p.source, "")
                    k = (title or p.source, url, short(p.license))
                    by[k] += 1
        pairs[v] = len(seen)
        src[v] = [[title, url, lic, n, len(by)] for (title, url, lic), n in by.most_common(TOP)]
        print(f"{v}: {pairs[v]} pairs, {len(by)} sources", flush=True)

    for v, n in pairs.items():
        html, k = re.subn(rf'(<tr data-v="{v}"[^>]*><td>.*?</td><td>)[\d,]+(</td>)', rf"\g<1>{n:,}\2", html, count=1)
        assert k == 1, v
    html = order(html)
    line = "  var SRC = " + json.dumps(src, ensure_ascii=False) + ";"
    html, k = re.subn(r"^  var SRC = .*;$", lambda m: line, html, count=1, flags=re.M)
    assert k == 1, "SRC"
    (SITE / "index.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    main()
