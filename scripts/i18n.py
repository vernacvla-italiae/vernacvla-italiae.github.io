"""Translate the Italian text of index.html into the varieties with our own translator, so that
the page can be read in each of them and follows the model as it changes.

    python3 scripts/i18n.py scn [--new]

The text of every element marked data-l="it" (and every Italian string of the script: the map
cards, written as L('en', 'it'), the strings passed to T(), the messages of flash(), written as
['en', 'it'], and the names of the tenses of the conjugator) is sent to the translator, and i18n/<lang>.json maps it
to its translation. A reader's correction goes in i18n/overrides/<lang>.json, which the page
applies over the automatic one; this script never touches it. A translation that loops (the same words
three times in a row, more repeated groups of three words than the Italian has, or a text much longer
than the Italian) is left out, and the page keeps the Italian there. For the varieties in REVIEWED, whose
automatic translation of the interface is not reliable yet, the page shows only the corrected strings and
the Italian elsewhere: this script writes no automatic translation for them.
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
    """The whole text of each element marked data-l="it", links included: a sentence is
    translated whole, and the page puts its links back around their names."""
    def __init__(self):
        super().__init__()
        self.tag, self.depth, self.buf, self.out = None, 0, [], []

    def handle_starttag(self, tag, attrs):
        if self.tag is None and dict(attrs).get("data-l") == "it":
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


def main():
    lang = sys.argv[1]
    out = ROOT / "i18n" / f"{lang}.json"
    out.parent.mkdir(exist_ok=True)
    old = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    # --new (on a push): keep the translations already made and translate only the strings the page did
    # not have; without it (the weekly run) every string is translated again by the model served.
    # A reader's correction is in i18n/overrides/ and holds in both cases
    keep = old if "--new" in sys.argv else {}
    strings = {}
    if lang not in REVIEWED:
        for t in texts((ROOT / "index.html").read_text(encoding="utf-8")):
            y = keep[t] if t in keep else keep_form(t, translate(t, lang))
            if not loops(t, y):
                strings[t] = y
    if strings != old:
        out.write_text(json.dumps(strings, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{lang}: {len(strings)} strings, {'changed' if strings != old else 'unchanged'}")


if __name__ == "__main__":
    main()
