"""Translate the Italian text of index.html into the varieties with our own translator, so that
the page can be read in each of them and follows the model as it changes.

    python3 scripts/i18n.py scn [--new]
    python3 scripts/i18n.py all [--new]     (every variety of the page)

The text of every element marked data-l="it" (and every Italian string of the script: the map
cards, written as L('en', 'it'), the strings passed to T(), the messages of flash(), written as
['en', 'it'], and the names of the tenses of the conjugator) is sent to the translator, and i18n/<lang>.json maps it
to its translation; so are the strings of come-si-dice/csd.js passed to T() or biT(), and the heading, the line
over it and the introduction that scripts/pages.py writes in each page of a variety (siciliano.html, ...). A reader's correction goes in i18n/overrides/<lang>.json, which the page
applies over the automatic one; this script never touches it, and never sends the strings it corrects. A
translation that loops (the same words three times in a row, more repeated groups of three words than the
Italian has, or a text much longer than the Italian) is written as the Italian itself, and the page keeps
the Italian there. For the varieties in REVIEWED, whose automatic translation of the interface is not
reliable yet, the page shows only the corrected strings and the Italian elsewhere: this script sends nothing
to the translator for them and writes no automatic translation.
"""
import html
import json
import re
import sys
import time
import urllib.request
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

API = "https://tradutturi-372868569544.europe-west1.run.app/translate"
ROOT = Path(__file__).resolve().parent.parent
KEEP = {"Arba Sicula", "Climbing the Ladder", "Napizia Translate"}   # names, left as they are
REVIEWED = {"cim", "mhn", "grk"}
EXTRA = ["Come diceva mia nonna, quando il diavolo ti accarezza vuole l’anima.", "Il servizio non risponde."]


def norm(s):
    return " ".join(s.split())


class Texts(HTMLParser):
    """The whole text of each element marked data-l="it" (but not translate="no"), links included: a sentence is
    translated whole, and the page puts its links back around their names."""
    def __init__(self):
        super().__init__()
        self.tag, self.depth, self.buf, self.out = None, 0, [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if self.tag is None and a.get("data-l") == "it" and a.get("translate") != "no":   # translate="no": kept in Italian (the translations of the epigraphs)
            self.tag, self.depth, self.buf = tag, 1, []
        elif tag == self.tag:
            self.depth += 1

    def handle_endtag(self, tag):
        if tag == self.tag:
            self.depth -= 1
            if not self.depth:
                self.tag = None
                self.out.append(norm("".join(self.buf)))

    def handle_data(self, data):
        if self.tag:
            self.buf.append(data)


def texts(page):
    # the markup without its scripts, and the scripts together (one sits in the head, the main one in the body)
    script = "\n".join(re.findall(r"<script>(.*?)</script>", page, re.S))
    body = re.sub(r"<script>.*?</script>", "", page, flags=re.S)
    p = Texts()
    p.feed(body)
    for it in re.findall(r"L\('(?:[^'\\]|\\.)*',\s*'((?:[^'\\]|\\.)*)'\)", script):
        p.out.append(norm(html.unescape(re.sub(r"<[^>]+>", " ", it.replace("\\'", "'")))))
    # the strings the script translates with T(), and the names of the tenses of the conjugator
    p.out += re.findall(r"\bT\('([^']+)'\)", script)
    for call in re.findall(r"flash\((.*)", script):
        p.out += re.findall(r"\['(?:[^'\\]|\\.)*', '((?:[^'\\]|\\.)*)'\]", call)
    tense, nonfin = (re.search(rf"var {v} = (.*?);", script, re.S).group(1) for v in ("TENSE", "NONFIN"))
    p.out += re.findall(r": '([^']+)'", tense) + re.findall(r"\['\w+', '([^']+)'", nonfin)
    return list(dict.fromkeys([t for t in p.out + EXTRA if t and t not in KEEP]))


def pages():
    """The Italian strings of csd.js, and those that only the pages of the varieties have (their heading, eyebrow
    and introduction), which index.html does not hold."""
    csd = (ROOT / "come-si-dice" / "csd.js").read_text(encoding="utf-8")
    out = [norm(t.replace("\\'", "'")) for t in re.findall(r"\b(?:T|biT)\('((?:[^'\\]|\\.)+)'", csd)]
    for f in sorted(ROOT.glob("*.html")):
        page = f.read_text(encoding="utf-8")
        if f.name != "index.html" and "var PRESET = " in page:
            p = Texts()
            p.feed(re.sub(r"<script>.*?</script>", "", page, flags=re.S))
            out += p.out
    return [t for t in out if t and t not in KEEP]


def translate(text, tgt):
    body = json.dumps({"text": text, "src": "it", "tgt": tgt}).encode()
    for attempt in range(5):
        try:
            req = urllib.request.Request(API, body, {"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.load(r)["translation"]
        except Exception:
            time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"no answer for {text!r}")


def words(t):
    return re.findall(r"\w+", t.lower())


def repeats(w):
    """How many groups of three words come again later in w."""
    c = Counter(tuple(w[i:i + 3]) for i in range(len(w) - 2))
    return sum(k - 1 for k in c.values() if k > 1)


def loops(src, tgt):
    """A translation caught in a loop: much longer than the Italian, the same 1 to 5 words three times in a
    row, or at least three more repeated groups of three words than the Italian has."""
    s, w = words(src), words(tgt)
    if len(tgt) > 1.6 * len(src) + 20:
        return True
    for n in range(1, 6):
        if any(w[i:i + n] == w[i + n:i + 2 * n] == w[i + 2 * n:i + 3 * n] for i in range(len(w) - 3 * n + 1)):
            return True
    return repeats(w) > repeats(s) + 2


def keep_form(src, tgt):
    """Give back what the model drops: the punctuation around a piece of sentence, the capital
    of the first word, and the codes of a pair such as scn–en."""
    m = re.match(r"^(\W*)(.*?)(\W*)$", src, re.S)
    lead, trail = m.group(1), m.group(3)
    tgt = tgt.strip().strip("".join(set(lead + trail)) or " ")
    if src[len(lead):len(lead) + 1].isupper():
        tgt = tgt[:1].upper() + tgt[1:]
    for a, b in re.findall(r"\b([a-z]{2,3})–([a-z]{2,3})\b", src):
        tgt = re.sub(rf"\b{a}\W{b}\b", f"{a}–{b}", tgt)
    return lead + tgt + trail


def site():
    """The varieties the page is translated into, as the script of index.html lists them (var SITE)."""
    page = (ROOT / "index.html").read_text(encoding="utf-8")
    return re.findall(r"'([a-z_]+)'", re.search(r"var SITE = \{\};\s*\[(.*?)\]", page, re.S).group(1))


def one(lang, strings, new):
    """Write i18n/<lang>.json and give the number of strings sent to the translator."""
    out = ROOT / "i18n" / f"{lang}.json"
    out.parent.mkdir(exist_ok=True)
    old = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    over = ROOT / "i18n" / "overrides" / f"{lang}.json"
    fixed = json.loads(over.read_text(encoding="utf-8")) if over.exists() else {}
    # --new: keep the translations already made and translate only the strings missing from the file; without it
    # every string is translated again by the model served. A string corrected by a reader (i18n/overrides/) is
    # never sent, since the page shows the correction; for the varieties in REVIEWED nothing is sent at all
    keep = old if new else {}
    result, calls = {}, 0
    if lang not in REVIEWED:
        for t in strings:
            if t in fixed:
                continue
            if t in keep:
                result[t] = keep[t]
                continue
            y = keep_form(t, translate(t, lang))
            calls += 1
            # a translation caught in a loop is kept as the Italian itself, which the page shows as Italian, so that
            # the next push does not ask for it again (the weekly run does)
            result[t] = t if loops(t, y) else y
    if result != old:
        out.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{lang}: {len(result)} strings, {calls} sent to the translator, {'changed' if result != old else 'unchanged'}")
    return calls


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    langs = site() if args == ["all"] else args
    strings = texts((ROOT / "index.html").read_text(encoding="utf-8"))
    strings = list(dict.fromkeys(strings + pages()))
    calls = sum(one(lang, strings, "--new" in sys.argv) for lang in langs)
    print(calls, "strings sent to the translator")


if __name__ == "__main__":
    main()
