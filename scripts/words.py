"""The data of the section "Come si dice" of the home page (index.html, #words), which draws every
word with come-si-dice/csd.js: nothing here writes HTML.

    python3 scripts/words.py            # writes the data
    python3 scripts/words.py --check    # only checks it

The four words of come-si-dice/words.json are written by hand: every form has its source (a source of
dict/sources.json by its folder in the data, or the key of a source listed in words.json itself), every
family its etymon with the page that gives it, and every variety without a form says what was searched.
Forms whose source is for research only are shown with an asterisk; --public leaves them out. Every other
Italian headword of the reverse dictionaries (dict/*.rev.json) comes from scripts/autowords.py, with its
forms grouped by likeness of spelling and no etymology; a hand-made word wins over the automatic one of the
same headword. Written: d/<xx>.json (the words, by the first two letters of their slug), q/<xx>.json (the
index of the search, by the first two letters of what is searched), abc/<x>.json (the words of at least
two varieties, by initial), v/<code>.json (for each variety, the places in abc/<x>.json of its words),
rand.json (the slugs of the words of at least 10 varieties, for a random word), meta.json (varieties,
places on the map, sources, speakers of the recordings) and map.svg. A form with a free recording of a
speaker of its variety (data/comuni/pronuncia, see SPEAKERS below) has it in the sixth element of its
word, {variety: {form: [first two letters of the md5 of the Commons file, rest of its name, speaker]}},
where the rest of the name is left out when it is the form itself and the speaker when it is the first. With
--research, an automatic word that has a research file (RESEARCH/<slug>.json) is merged with it by
merge_research and drawn as fully as a hand-made one.
"""
import json
import re
import sys
import unicodedata
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

import autowords

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "come-si-dice"
MAIL = "vernacvla-italiae@googlegroups.com"

# code: page of the variety, Italian name, English name (as in scripts/pages.py), and where its form is
# written on the map: the point it refers to and the place of the label (x, y, text-anchor)
VARIETIES = {
    "pms": ("piemontese", "piemontese", "Piedmontese", (30, 62), (-6, 62, "end")),
    "oci": ("occitano", "occitano", "Occitan", (12, 88), (-2, 92, "end")),
    "lmo": ("lombardo", "lombardo", "Lombard", (80, 45), (70, 16, "end")),
    "lij": ("ligure", "ligure", "Ligurian", (60, 86), (18, 106, "end")),
    "lld": ("ladino", "ladino", "Ladin", (128, 18), (130, -8, "end")),
    "mhn": ("mocheno", "mòcheno", "Mòcheno", (119, 32), (100, 4, "end")),
    "cim": ("cimbro", "cimbro", "Cimbrian", (123, 42), (152, -8, "start")),
    "vec": ("veneto", "veneto", "Venetian", (138, 58), (158, 64, "start")),
    "fur": ("friulano", "friulano", "Friulian", (168, 34), (190, 22, "start")),
    "eml": ("emiliano-romagnolo", "emiliano-romagnolo", "Emilian-Romagnol", (110, 90), (158, 88, "start")),
    "cit": ("dialetti-mediani", "dialetti mediani", "Central Italian dialects", None, None),
    "abr": ("abruzzese", "abruzzese", "Abruzzese", (185, 163), (222, 150, "start")),
    "mol": ("molisano", "molisano", "Molisan", (200, 182), (226, 166, "start")),
    "nap": ("napoletano", "napoletano", "Neapolitan", (212, 212), (200, 250, "end")),
    "apu": ("pugliese", "pugliese", "Apulian", (258, 212), (288, 190, "start")),
    "alt": ("altamurano", "altamurano", "Altamurano", (250.6, 211.9), (300, 207, "start")),
    "sal": ("salentino", "salentino", "Salentino", (282, 232), (304, 224, "start")),
    "grk": ("grico", "grico", "Griko", (292, 240), (304, 243, "start")),
    "luc": ("lucano", "lucano", "Lucanian", (238, 226), (270, 262, "start")),
    "cal": ("calabrese", "calabrese", "Calabrian", (247, 272), (270, 285, "start")),
    "scn": ("siciliano", "siciliano", "Sicilian", (182, 324), (182, 328, "middle")),
    "srd": ("sardo", "sardo", "Sardinian", (58, 236), (60, 240, "middle")),
    "cos": ("corso", "corso", "Corsican", (62, 166), (48, 168, "end")),
}
# the four regions of the Central Italian dialects, by the title of their path in the map
CIT = {"Toscana": ((106, 128), (92, 122, "end")), "Umbria": ((150, 140), (192, 135, "start")),
       "Marche": ((166, 124), (198, 112, "start")), "Lazio": ((150, 178), (162, 212, "end"))}
# the places of the forms that are not the same in English (the others, names of towns and valleys, are)
WHERE_EN = {"Toscana": "Tuscany", "occitano standard": "standard Occitan", "Lucania, punto P a": "Lucania, point P a",
            "Bologna, «voce rimasta ai contadini»": "Bologna, “a word left to the peasants”"}
# varieties that the map of index.html has no shape for: a dot where they are spoken
DOTS = {"mhn": (119, 32, "Bersntolerisch"), "cim": (123, 42, "Zimbar")}
# the coast of Corsica, which the map of index.html leaves out (longitude, latitude), drawn with the
# projection of that map: x = 25.2 lon - 166.3, y = 33.9 (47.09 - lat)
CORSICA = [(9.40, 43.01), (9.46, 42.98), (9.48, 42.85), (9.47, 42.70), (9.45, 42.55), (9.53, 42.38), (9.56, 42.20),
           (9.55, 42.10), (9.45, 41.95), (9.40, 41.85), (9.37, 41.70), (9.30, 41.59), (9.27, 41.46), (9.22, 41.37),
           (9.10, 41.39), (8.95, 41.50), (8.85, 41.62), (8.75, 41.68), (8.67, 41.73), (8.75, 41.85), (8.72, 41.92),
           (8.60, 41.90), (8.62, 42.05), (8.58, 42.13), (8.55, 42.24), (8.62, 42.35), (8.56, 42.38), (8.66, 42.48),
           (8.73, 42.57), (8.94, 42.64), (9.07, 42.66), (9.29, 42.68), (9.34, 42.79), (9.33, 42.90), (9.35, 42.97)]
VIEW = "-104 -16 519 392"


# the recordings of the forms: pronuncia.tsv lists the free recordings on Wikimedia Commons whose word is
# a form of the site in the same variety; only the exact matches are used, of the speakers below, and for
# Sicilian a form takes the recording of XANA000 (a native speaker from Gela) when there is one. A speaker
# is [name, license, place it, place en, profile, source, prefix and suffix of the names of its files, key in the tsv]
PRON = ROOT.parent / "data" / "comuni" / "pronuncia" / "pronuncia.tsv"
SPEAKERS = [
    ["XANA000", "CC0", "Gela, CL", "Gela, CL", "https://lingualibre.org/wiki/Q687891", "Lingua Libre", "LL-Q33973 (scn)-XANA000-", ".wav", "XANA000"],
    ["Crunchy Cloaky Crackdown", "CC BY-SA 4.0", None, None, "https://lingualibre.org/wiki/Q1418293", "Lingua Libre",
     "LL-Q33973 (scn)-Crunchy Cloaky Crackdown-", ".wav", "Crunchy Cloaky Crackdown"],
    ["Brian", "CC BY 4.0", None, None, None, "Lingua Libre", "LL-Q33754 (lmo)-Brian (Sciking)-", ".wav", "Brian (Sciking)"],
    ["Brian", "CC0", None, None, None, "Lingua Libre", "LL-Q33754 (lmo)-Brian (LinguaLibreBooth)-", ".wav", "Brian (LinguaLibreBooth)"],
    ["Klenje", "CC0", None, None, "https://lingualibre.org/wiki/Q1255510", "Lingua Libre", "LL-Q33441 (fur)-Klenje-", ".wav", "Klenje"],
    ["Sajoch", "CC BY-SA 3.0", None, None, "https://commons.wikimedia.org/wiki/User:Sajoch", "Wikimedia Commons", "Lld-", ".oga", "Sajoch"],
    ["Don Eros", "CC BY-SA 3.0", "padovano", "Paduan", "https://commons.wikimedia.org/wiki/User:Don_Eros", "Wikimedia Commons", "", ".ogg", "Don Eros"],
    ["Claudio Panai", "CC BY-SA 4.0", None, None, "https://commons.wikimedia.org/wiki/User:Claudio_Panai", "Wikimedia Commons", "Sr-", ".wav", "Claudio Panai"],
    ["Antomanu14", "CC BY-SA 4.0", None, None, "https://commons.wikimedia.org/wiki/User:Antomanu14", "Wikimedia Commons", "Nap-", ".ogg", "Antomanu14"],
]
# exact matches left out: a homograph (Friulian lui is also "he"), another word (Venetian stiora is the
# fan mussel, not the mat; Ladin Sëlva is the village), a speaker of Gascon, the Apulian-looking files of
# Carlog3 filed as Neapolitan, a Sicilian speaker who is not native; and Lombard papa only for the pope
AUDIO_SKIP = {("fur", "lui"), ("vec", "stiora"), ("lld", "sëlva")}
AUDIO_ONLY = {("lmo", "papa"): {"pontefice"}}
# a recording whose word starts with a capital where the form does not (or the other way round) is of a
# proper noun spelled as the form, Aiti (Haiti) for bietole, Troia for scrofa, Lima for the file, and is
# left out, unless its word is listed in AUDIO_ONLY or is one of these proper nouns; the case is read from
# the file name only after a prefix, since Commons writes the first letter of a name as a capital
PROPER = {"adamo", "afi", "america", "aspromonte", "avvento", "bernardo", "brasile", "calabria", "cristo", "deo", "dio",
          "durlindana", "erasmo", "europa", "figi", "francesco", "francia", "genova", "giappone", "islanda", "kolkata",
          "lecco", "liotro", "lucifero", "maometto", "martino", "michele", "natale", "ortisei", "pleiadi", "quaresima",
          "saturno", "thailandia", "wikizionario"}


def nfc(s):
    return unicodedata.normalize("NFC", s).lower()


def recordings():
    """(variety, form) -> [md5 prefix, rest of the file name, speaker, whether its word starts with a
    capital (None when the name has no prefix)] from PRON, or {} without it."""
    import csv
    import hashlib
    if not PRON.exists():
        return {}
    spk = {s[8]: i for i, s in enumerate(SPEAKERS)}
    out = {}
    with PRON.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            k = (r["var"], nfc(r["form"]))
            if r["match"] != "exact" or r["speaker"] not in spk or k in AUDIO_SKIP:
                continue
            i = spk[r["speaker"]]
            name = r["file"][:1].upper() + r["file"][1:]      # as Commons writes it
            pre = SPEAKERS[i][6]
            if not name.startswith(pre):
                continue
            cap = name[len(pre):][:1].isupper() if pre else None
            # a word in small letters first (terra, not Terra), then the first speaker of the list
            if k in out and (out[k][3] is True, out[k][2]) <= (cap is True, i):
                continue
            h = hashlib.md5(name.replace(" ", "_").encode()).hexdigest()[:2]
            out[k] = [h, name[len(pre):], i, cap]
    return out


def add_audio(data, audio):
    """The recordings of the forms of each word, as the sixth element of its entry (the fifth is null for
    the automatic words); returns how many there are and how many PROPER left out."""
    n = out = 0
    for words in data.values():
        for slug, e in words.items():
            rec = {}
            for c, rows in e[3].items():
                for row in rows:
                    k = (c, nfc(row[0]))
                    if k in audio and (k not in AUDIO_ONLY or slug in AUDIO_ONLY[k]):
                        h, rest, spk, cap = audio[k]
                        if cap is not None and cap != row[0][:1].isupper() and k not in AUDIO_ONLY and slug not in PROPER:
                            out += 1
                            continue
                        r = [h, None if rest == row[0] + SPEAKERS[spk][7] else rest, spk]
                        while len(r) > 1 and r[-1] in (None, 0):    # the form itself, the first speaker
                            r.pop()
                        rec.setdefault(c, {})[row[0]] = r
            if rec:
                if len(e) == 4:
                    e.append(None)
                e.append(rec)
                n += sum(len(x) for x in rec.values())
    return n, out


def norm(s):
    s = unicodedata.normalize("NFD", s.lower().replace("ə", "e").replace("ә", "e").translate(autowords.TRANSLIT))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9 ]+", "", s.replace("’", "'").replace("'", " ")).strip()


class Data:
    def __init__(self, public=False):
        self.raw = json.loads((OUT / "words.json").read_text(encoding="utf-8"))
        self.dsources = json.loads((ROOT / "dict" / "sources.json").read_text(encoding="utf-8"))
        self.lsources = self.raw["sources"]
        self.public = public
        self.words = self.raw["words"]
        # a source of dict/sources.json is written by its folder in the data (siciliano/biundi), which a new
        # folder does not shift, and read here as its index
        at = {s["dir"]: i for i, s in enumerate(self.dsources)}
        ref = lambda r: at[r] if isinstance(r, str) and "/" in r else r
        for w in self.words:
            for fs in w["forms"].values():
                for f in fs:
                    if "src" in f:
                        f["src"] = [ref(r) for r in f["src"]] if isinstance(f["src"], list) else ref(f["src"])

    def source(self, ref):
        return self.dsources[ref] if isinstance(ref, int) else self.lsources[ref]

    def restricted(self, ref):
        lic = self.source(ref).get("license", "").lower()
        return any(k in lic for k in ("research", "not stated", "not verified"))

    def forms(self, word, code):
        out = []
        for f in word["forms"].get(code, []):
            refs = f["src"] if isinstance(f["src"], list) else [f["src"]]
            if self.public and all(self.restricted(r) for r in refs):
                continue
            out.append(dict(f, refs=refs, star=all(self.restricted(r) for r in refs)))
        return out


def check(d):
    """Every form with a source that exists and a family of its word; every family with a source."""
    errs = []
    for w in d.words:
        fams = {f["id"] for f in w["families"]}
        for f in w["families"]:
            if not f.get("sources") and f.get("etymon"):
                errs.append(f"{w['id']}: family {f['id']} has an etymon and no source")
            for c in f.get("cognates", []):
                if not c.get("url"):
                    errs.append(f"{w['id']}: cognate {c} without url")
        for code, forms in w["forms"].items():
            if code not in VARIETIES:
                errs.append(f"{w['id']}: unknown variety {code}")
            for f in forms:
                refs = f["src"] if isinstance(f["src"], list) else [f["src"]]
                for r in refs:
                    if isinstance(r, int) and not 0 <= r < len(d.dsources) or isinstance(r, str) and r not in d.lsources:
                        errs.append(f"{w['id']}/{code}: unknown source {r}")
                if f.get("family") and f["family"] not in fams:
                    errs.append(f"{w['id']}/{code}: unknown family {f['family']}")
                if code == "cit" and f.get("where") not in CIT:
                    errs.append(f"{w['id']}/cit: form {f['form']} needs where in {list(CIT)}")
        for code in VARIETIES:
            if not w["forms"].get(code) and code not in w.get("gaps", {}):
                errs.append(f"{w['id']}: {code} has no form and no note of what was searched")
    return errs


# ---------------------------------------------------------------- the map

def base_map():
    """The SVG of index.html, without its sizes of data (d1-d4) and with a dot for the varieties
    it has no shape for."""
    index = (ROOT / "index.html").read_text(encoding="utf-8")
    svg = re.search(r'<svg class="map".*?</svg>', index, re.S).group(0)
    svg = re.sub(r' class="d\d"', "", svg)
    svg = re.sub(r"<circle class=\"dot\"", "<circle", svg)
    # the hatching of the regions with no form (.gap) has its own id, so that it is not a second "vhatch" on the page
    svg = svg.replace('<pattern id="vhatch"', '<pattern id="hatch"', 1)
    dots = "".join(f'<circle data-v="{v}" cx="{x}" cy="{y}" r="5"><title>{t}</title></circle>' for v, (x, y, t) in DOTS.items())
    # Corsica, drawn in the map of index.html too, is moved first (or drawn from CORSICA if missing)
    m = re.search(r'<path data-v="cos"[^>]*?d="([^"]+)"[^>]*/>', svg)
    if m:
        svg = svg.replace(m.group(0), "", 1)
    corsica = m.group(1) if m else "M" + "L".join(f"{25.2 * lo - 166.3:.1f},{33.9 * (47.09 - la):.1f}" for lo, la in CORSICA) + "Z"
    svg = svg.replace("<path ", f'<path data-v="cos" d="{corsica}"><title>Corsu</title></path><path ', 1)
    svg = svg.replace('viewBox="0 0 300 392.7"', f'viewBox="{VIEW}"', 1)
    return svg.replace("</svg>", dots + "</svg>")


# ---------------------------------------------------------------- the sources


LANG_IT = {"Cimbrian": "cimbro", "Friulian": "friulano", "Ladin": "ladino", "Venetian": "veneto", "Franco-Provençal": "francoprovenzale",
           "Ligurian": "ligure", "Lombard": "lombardo", "Piedmontese": "piemontese", "Corsican": "corso", "Emilian and Romagnol": "emiliano e romagnolo",
           "Italiot Greek": "greco italiota", "Neapolitan": "napoletano", "Tarantino": "tarantino", "Sicilian": "siciliano", "Sardinian": "sardo"}
TITLE_IT = [   # the English parts of the titles of dict/sources.json, in Italian
    (r"^Wiktionary translation tables(?: into|,) (.+)$", lambda m: f"Wiktionary, tabelle di traduzione in {LANG_IT[m[1]]}"),
    (r"^Wiktionary, (.+?) headwords with their glosses$", lambda m: f"Wiktionary, voci in {LANG_IT[m[1]]} con le loro glosse"),
    (r"^Wiktionary, (.+?) headwords with their English glosses$", lambda m: f"Wiktionary, voci in {LANG_IT[m[1]]} con le glosse inglesi"),
    (r"\(variety ", "(varietà "),
    (r"^Wiktionary, Italiot Greek headwords, glosses and quotations$", "Wiktionary, voci in greco italiota con glosse e citazioni"),
    (r"^Corsican Wiktionary \(co.wiktionary.org\): headwords with their Italian, English and French translations$", "Wiktionary corso (co.wiktionary.org): voci con la traduzione italiana, inglese e francese"),
    (r"^Sicilian Wiktionary, headwords with their Italian and English translations$", "Wiktionary siciliano: voci con la traduzione italiana e inglese"),
    (r"^PanLex, (.+?) words with their Italian equivalents", lambda m: "PanLex, parole in " + {"Friulian": "friulano", "Fascian Ladin": "ladino fassano", "Venetian": "veneto"}[m[1]] + " con l’equivalente italiano"),
    (r"^PanLex, (?:western )?(.+?) glossar(?:y|ies)", lambda m: "PanLex, glossari " + {"Ligurian": "liguri", "Lombard": "del lombardo occidentale", "Neapolitan": "napoletani", "Piedmontese": "piemontesi", "Sardinian": "sardi", "Sicilian": "siciliani"}[m[1]]),
    (r", glosses of the footnotes$", ", glosse delle note"), (r", proofread part on it.wikisource$", ", parte riletta su it.wikisource"),
    (r": Cimbrian words and phrases with German and Italian glosses$", ": parole e frasi cimbre con glosse tedesche e italiane"),
    (r": Lusérn words with their German meaning$", ": parole di Luserna col significato tedesco"),
    (r": the author's glosses of his Venetian lines$", ": le glosse dell’autore ai suoi versi veneziani"),
    (r": the author's glosses$", ": le glosse dell’autore"), (r": the authors' glosses$", ": le glosse degli autori"),
    (r"^Romanesco poems on it.wikisource", "Poesie romanesche su it.wikisource"),
    (r": locutions and glosses$", ": locuzioni e glosse"), (r": the glosses$", ": le glosse"),
    (r"^Wikibooks, courses of Neapolitan and of the dialect of Pizzone$", "Wikibooks, corsi di napoletano e del dialetto di Pizzone"),
    (r": words and phrases of Val Badia Ladin$", ": parole e frasi del ladino della Val Badia"),
    (r", bilingual dictionary Ladin \(Val Badia\) - Italian$", ", dizionario bilingue ladino (Val Badia) - italiano"),
    (r"^Galiani and the Accademici", "Galiani e gli Accademici"), (r", glossary$", ", glossario"),
    (r"^Neapolitan Spoken Corpus, validated Neapolitan-Italian lexicon$", "Neapolitan Spoken Corpus, lessico napoletano-italiano validato"),
    (r"\(2nd ed\., ", "(2ª ed., "), (r" Glossario minimo and ", " Glossario minimo e "),
    (r"^Egeria \(Müller and Wolff, 1829\): Piedmontese poems and proverbs with the book's Italian notes$", "Egeria (Müller e Wolff, 1829): poesie e proverbi piemontesi con le note italiane del libro"),
    (r"\(1860 edition\)$", "(edizione del 1860)"),
    (r": gold test translations, parallel texts and glossary$", ": traduzioni di riferimento, testi paralleli e glossario"),
    (r"^Deledda, footnotes to the Sardinian of her novels and stories$", "Deledda, note al sardo dei suoi romanzi e racconti"),
    (r", the notes to the poems$", ", le note alle poesie"), (r", the Italian of the footnotes$", ", l’italiano delle note"),
    (r": Italian-Venetian index$", ": indice italiano-veneziano"), (r", pages not yet proofread$", ", pagine non ancora rilette"),
    (r"^Wiktionary, (.+?) headwords$", lambda m: f"Wiktionary, voci in {LANG_IT[m[1]]}"),
]
LICENSE = {"public domain": ("pubblico dominio", "public domain"),
           "research use only": ("solo per la ricerca", "research use only"),
           "permission of the holder": ("permesso del titolare", "permission of the holder"),
           "not stated (research use only)": ("non dichiarata, solo per la ricerca", "not stated; research use only"),
           "rights not verified (research use only)": ("diritti non verificati, solo per la ricerca", "rights not verified; research use only"),
           "all rights reserved (research use only)": ("tutti i diritti riservati, solo per la ricerca", "all rights reserved; research use only"),
           "free distribution, no derivatives: rights not verified (research use only)": ("distribuzione libera senza opere derivate, diritti non verificati, solo per la ricerca",
                                                                                         "free distribution, no derivatives; rights not verified; research use only"),
           "public domain; transcription CC BY-SA 4.0": ("pubblico dominio, trascrizione CC BY-SA 4.0", "public domain; transcription CC BY-SA 4.0")}


# the Italian abbreviations of the languages of the etymons, in English (longest first)
ETYMON_EN = [("m. alto ted.", "Middle High Ger."), ("lat. mediev.", "Medieval Lat."), ("lat. tardo", "Late Lat."), ("gr. tardo", "Late Gk."),
             ("lat.", "Lat."), ("gr.", "Gk."), ("ted.", "Ger."), ("ar.", "Ar.")]


def etymon_en(et):
    """lat. tardo thīus, gr. theîos -> Late Lat. thīus, Gk. theîos"""
    for a, b in ETYMON_EN:
        et = re.sub(r"(^|, )" + re.escape(a) + " ", lambda m: m[1] + b + " ", et)
    return et


def family_extra(f):
    """What the page shows of a family besides its label and its forms, with the etymon in English too."""
    out = {k: f[k] for k in ("etymon", "note", "sources", "cognates") if f.get(k)}
    if out.get("etymon"):
        out["etymon_en"] = etymon_en(out["etymon"])
    return out


def title_it(title):
    for a, b in TITLE_IT:
        title = re.sub(a, b, title)
    return title


# ---------------------------------------------------------------- the automatic words

AUTO_PAGE = 2      # varieties a headword needs to be in the lists by initial; with fewer it is only in the search


def auto_families(item):
    key, forms = item
    return key, autowords.families(forms)


def auto_words(d, procs=None):
    """The automatic words: key -> {"key", "it", "slug", "forms": {code: [{"form", "src", "where"?, "fam"}]},
    "fams": [{"n", "rep"}], "nvar"}, without the headwords of the hand-made words; and what was left out."""
    words, dropped = autowords.load()
    hand = {autowords.norm(x) for w in d.words for x in [w["it"]] + w.get("same", [])} | {w["id"] for w in d.words}
    for k in list(words):
        if autowords.norm(k) in hand:
            del words[k]
    for w in words.values():
        w["forms"] = {c: fs for c, fs in w["forms"].items() if c in VARIETIES}
        if d.public:
            w["forms"] = {c: [f for f in fs if not all(d.restricted(s) for s in f["src"])] for c, fs in w["forms"].items()}
            w["forms"] = {c: fs for c, fs in w["forms"].items() if fs}
        w["nvar"] = len(w["forms"])
        w["slug"] = autowords.slug(w["key"])
    words = {k: w for k, w in words.items() if w["nvar"]}
    paged = [(k, w["forms"]) for k, w in words.items()]
    with Pool(procs) as pool:
        fams = dict(pool.map(auto_families, paged, chunksize=200))
    for k, cl in fams.items():
        w = words[k]
        of = {f: i for i, c in enumerate(cl) for f in c}
        nvar = [set() for _ in cl]
        count = [defaultdict(int) for _ in cl]
        for code, fs in w["forms"].items():
            for f in fs:
                i = of[autowords.family_of(f["form"])]
                f["fam"] = i
                nvar[i].add(code)
                count[i][f["form"]] += 1
        order = sorted(range(len(cl)), key=lambda i: (-len(nvar[i]), i))
        rank = {i: r for r, i in enumerate(order)}
        for fs in w["forms"].values():
            for f in fs:
                f["fam"] = rank[f["fam"]]
            fs.sort(key=lambda f: (f["fam"], -len(f["src"]), f["form"].lower()))
        w["fams"] = [{"n": len(nvar[i]), "rep": max(count[i], key=lambda f: (count[i][f], -len(f)))} for i in order]
    return words, dropped


def check_auto(d, words):
    errs = []
    slugs = defaultdict(list)
    for w in words.values():
        slugs[w["slug"]].append(w["key"])
        if not autowords.HEAD.fullmatch(w["key"]):
            errs.append(f"auto {w['key']}: not one Italian word")
        for code, fs in w["forms"].items():
            for f in fs:
                if not f["src"] or any(not 0 <= s < len(d.dsources) for s in f["src"]):
                    errs.append(f"auto {w['key']}/{code}: bad source {f['src']}")
    for s, ks in slugs.items():
        if len(ks) > 1:
            errs.append(f"auto: {ks} share the slug {s}")
        if s in {w["id"] for w in d.words}:
            errs.append(f"auto: {s} is a hand-made word")
    for a in sorted(autowords.unreviewed_pairs()):
        errs.append(f"auto: {a} is in neither list of autowords-lexicon.json (homograph or not?)")
    return errs


SHORT = {"Galiani and the Accademici Filopatridi": "Galiani", "Nuovo vocabolario tascabile del dialetto napoletano": "Bideri",
         "Romanesco poems on it.wikisource": "Wikisource", "Corso elementare di Piemontese": "Corso di piemontese",
         "Vocabolar dl ladin leterar": "Videsott", "Neapolitan Spoken Corpus": "Neapolitan Spoken Corpus"}


def short_source(title):
    """Rocco 1882, Wiktionary, PanLex: the name of a source of dict/sources.json in a table cell."""
    name = re.split(r",| \(|:", title)[0].strip()
    if "Wiktionary" in name:
        return "Wiktionary"
    name = SHORT.get(name, name.split()[0] if name.startswith(("Apertium", "PanLex")) else name)
    year = re.search(r"\b(1[5-9]\d\d|20\d\d)\b", title)      # the first year: Rohlfs 1956 and Rohlfs 1959 are two books
    return f"{name} {year.group(1)}" if year and name not in ("Wiktionary", "PanLex") else name


def shards(d, words):
    """The index of the search, split by the first two letters of what is searched: for each piece,
    w = [Italian word, slug, varieties, its forms when it has one variety, the hand-made word it
    leads to] and f = [form, variety, Italian word, slug, etymon of the family]."""
    out = defaultdict(lambda: {"w": [], "f": []})

    def pre(s):
        k = norm(s).replace(" ", "")
        if len(k) == 1 and re.fullmatch(r"[a-z0-9]", k):
            return k + "_"          # a word of one letter: è, a, o
        return k[:2] if len(k) >= 2 and re.fullmatch(r"[a-z0-9]{2}", k[:2]) else None
    for w in d.words:
        url = w["id"]
        n_var = sum(1 for c in VARIETIES if d.forms(w, c))
        for x in [w["it"]] + w.get("same", []) + w.get("also", []):
            if pre(x):
                out[pre(x)]["w"].append([x, url, n_var, None, w["it"] if x != w["it"] else None])
        fam = {f["id"]: f.get("etymon") or "" for f in w["families"]}
        for code in VARIETIES:
            for f in d.forms(w, code):
                if pre(f["form"]):
                    out[pre(f["form"])]["f"].append([f["form"], code, w["it"], url, fam.get(f.get("family"), "")])
    for w in words.values():
        paged = w["nvar"] >= AUTO_PAGE
        url = w["slug"]
        allf = [(f["form"], c) for c, fs in w["forms"].items() for f in fs]
        if pre(w["it"]):
            out[pre(w["it"])]["w"].append([w["it"], url, w["nvar"], None if paged else [list(x) for x in allf[:6]], None])
        seen = set()
        for form, c in allf:
            # a form of more words is found from each of them (ficu d’ìndia from d'india too)
            for p in {pre(form)} | {pre(t) for t in re.split(r"[\s’']+", form) if norm(t)}:
                if p and (form, c, p) not in seen:
                    seen.add((form, c, p))
                    out[p]["f"].append([form, c, w["it"], url, ""])
    return out


def clean_url(u):
    """An address without the <> around it and the punctuation after it, as scripts/dictionary.py writes it."""
    u = u.strip().strip("<>")
    while u and (u[-1] in ".,;:" or u[-1] == ")" and u.count("(") < u.count(")")):
        u = u[:-1]
    return u


def short_en(short):
    """The short name in English: Petronella and Fiorenzo for Petronella e Fiorenzo."""
    return short.replace(" e ", " and ")


def source_row(d, s, ref):
    """[short name, title in Italian, title in English, address, license in Italian and in English, research only, short name in English]"""
    lic = s.get("license") or ""
    li = LICENSE.get(lic, (lic, lic))
    short = short_source(s["title"])
    return [short, title_it(s["title"]), s["title"], clean_url(s.get("url") or ""), li[0], li[1], int(d.restricted(ref)), short_en(short)]


def hand_entry(d, w):
    """A hand-made word in the format of the automatic ones, with a sixth element for what only it has:
    [Italian, varieties, [[label, varieties, family]], {variety: [[form, sources, place, family, address, note]]}, extra]."""
    fams = w["families"]
    fid = {f["id"]: i for i, f in enumerate(fams)}
    forms, local = {}, {}
    for c in VARIETIES:
        fs = d.forms(w, c)
        if not fs:
            continue
        forms[c] = []
        for x in fs:
            for r in x["refs"]:
                if isinstance(r, str):
                    local[r] = source_row(d, d.source(r), r)
            row = [x["form"], x["refs"], x.get("where"), fid.get(x.get("family"), -1)]
            if x.get("url") or x.get("note"):
                row += [x.get("url"), x.get("note")]
            forms[c].append(row)
    flist = []
    for f in fams:
        n = sum(1 for c in VARIETIES if any(x.get("family") == f["id"] for x in d.forms(w, c)))
        flist.append([f["label"], n, family_extra(f)])
    extra = {"en": w["en"], "intro": w["intro"], "gaps": w.get("gaps", {}), "src": local}
    if w.get("ais"):
        extra["ais"] = w["ais"]
    return [w["it"], len(forms), flist, forms, extra]


RESEARCH = ROOT.parent / "data" / "comuni" / "come-si-dice-ricerca"   # <slug>.json, one for each word researched online


def merge_research(d, w, r):
    """An automatic word made as rich as a hand-made one by its research file r: the families with
    their etymon, note, sources and cognates, the forms added, corrected or removed, each new form
    with its own source ({title, url, license}). The result has the format of hand_entry."""
    local = {}

    def ref(s):
        k = "r" + str(len(local))
        lic = s.get("license") or ""
        li = LICENSE.get(lic, (lic, lic))
        local[k] = [s.get("title", "")[:40], title_it(s.get("title", "")), s.get("title", ""), clean_url(s.get("url", "")), li[0], li[1],
                    int(any(t in lic.lower() for t in ("research", "not stated", "not verified")))]
        return k
    fams = r.get("families") or []
    fid = {f.get("id", i): i for i, f in enumerate(fams)}
    member = {(m.get("var"), norm(m.get("form", ""))): i for i, f in enumerate(fams) for m in f.get("forms", [])}
    forms = {c: [dict(f) for f in fs] for c, fs in w["forms"].items()}
    for x in r.get("forms_removed", []):
        if x.get("var") in forms:
            forms[x["var"]] = [f for f in forms[x["var"]] if norm(f["form"]) != norm(x.get("form", ""))]
    for x in r.get("forms_corrected", []) + r.get("forms_added", []):
        c = x.get("var")
        if c not in VARIETIES or not x.get("form"):
            continue
        fs = forms.setdefault(c, [])
        old = norm(x.get("old") or x.get("was") or "")
        fs[:] = [f for f in fs if norm(f["form"]) not in (old, norm(x["form"]))]
        fs.append({"form": x["form"], "src": [ref(x["source"])] if x.get("source") else [], "where": x.get("where"), "family": x.get("family")})
    rows = {}
    for c, fs in forms.items():
        if not fs:
            continue
        rows[c] = []
        for f in fs:
            i = fid.get(f.get("family"), member.get((c, norm(f["form"])), -1))
            rows[c].append([f["form"], f["src"], f.get("where"), i])
    flist = []
    for i, f in enumerate(fams):
        n = sum(1 for c in rows if any(x[3] == i for x in rows[c]))
        lab = f.get("label") or {"it": f.get("id", ""), "en": f.get("id", "")}
        flist.append([lab, n, family_extra(f)])
    extra = {"en": r.get("en", ""), "intro": r.get("intro") or {"it": "", "en": ""}, "gaps": r.get("gaps", {}), "src": local}
    return [w["it"], len(rows), flist, rows, extra]


def data_shards(d, words):
    """Every word by the first two letters of its slug: slug -> [Italian word, varieties,
    [[family, varieties]], {variety: [[form, [sources], place, family]]}], and the hand-made ones with more."""
    out = defaultdict(dict)
    for w in d.words:
        out[w["id"][:2]][w["id"]] = hand_entry(d, w)
    for w in words.values():
        rf = RESEARCH / f"{w['slug']}.json"
        if "--research" in sys.argv and rf.exists():
            try:
                out[w["slug"][:2]][w["slug"]] = merge_research(d, w, json.loads(rf.read_text(encoding="utf-8")))
                continue
            except (ValueError, KeyError, TypeError, AttributeError) as e:
                print("!! research", rf.name, e)
        out[w["slug"][:2]][w["slug"]] = [w["it"], w["nvar"], [[f["rep"], f["n"]] for f in w["fams"]],
                                         {c: [[f["form"], f["src"], f.get("where"), f["fam"]] for f in fs] for c, fs in w["forms"].items()}]
    return out


def letter_lists(d, words):
    """The words of at least AUTO_PAGE varieties, and the hand-made ones, by initial: [[Italian, slug, varieties]]."""
    out = defaultdict(list)
    items = [(w["it"], w["id"], sum(1 for c in VARIETIES if d.forms(w, c))) for w in d.words]
    items += [(w["it"], w["slug"], w["nvar"]) for w in words.values() if w["nvar"] >= AUTO_PAGE]
    for it, slug, n in sorted(items, key=lambda x: (norm(x[0]), x[0])):
        k = norm(it)[:1]
        if re.fullmatch(r"[a-z]", k):
            out[k].append([it, slug, n])
    return out


def meta(d, words, letters):
    var = {c: [v[1], v[2], [v[3], v[4]], v[0]] for c, v in VARIETIES.items()}
    return {"var": var, "cit": {r: list(x) for r, x in CIT.items()}, "where": WHERE_EN, "mail": MAIL,
            "src": [source_row(d, s, i) for i, s in enumerate(d.dsources)], "hand": [w["id"] for w in d.words],
            "count": {t: sum(1 for w in words.values() if w["nvar"] >= t) for t in (AUTO_PAGE, 5, 10)}, "letters": sorted(letters),
            "spk": [s[:8] for s in SPEAKERS]}


def main():
    d = Data(public="--public" in sys.argv)
    errs = check(d)
    words, dropped = auto_words(d)
    errs += check_auto(d, words)
    for e in errs:
        print("!!", e)
    if "--check" in sys.argv:
        sys.exit(1 if errs else 0)
    written = set()

    def write(path, data):
        path.parent.mkdir(exist_ok=True)
        path.write_text(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        written.add(path)
    write(OUT / "map.svg", base_map())
    entries = data_shards(d, words)
    n_audio, n_proper = add_audio(entries, recordings())
    for pre, data in entries.items():
        write(OUT / "d" / f"{pre}.json", data)
    for pre, data in shards(d, words).items():
        write(OUT / "q" / f"{pre}.json", data)
    letters = letter_lists(d, words)
    for k, data in letters.items():
        write(OUT / "abc" / f"{k}.json", data)
    # the words of each variety, as their places in the lists by initial: {initial: [index in abc/<x>.json]}
    has = {slug: set(e[3]) for ws in entries.values() for slug, e in ws.items()}
    for c in VARIETIES:
        idx = {k: [i for i, x in enumerate(ws) if c in has.get(x[1], ())] for k, ws in letters.items()}
        idx = {k: v for k, v in idx.items() if v}
        if idx:
            write(OUT / "v" / f"{c}.json", idx)
    write(OUT / "meta.json", meta(d, words, letters))
    # the slugs drawn by the button "a random word": the words of at least 10 varieties
    write(OUT / "rand.json", sorted({x[1] for ws in letters.values() for x in ws if x[2] >= 10}))
    keep = {OUT / "words.json", OUT / "csd.js"}
    for path in OUT.rglob("*"):
        if path.is_file() and path not in written and path not in keep:
            path.unlink()
    print(n_audio, "forms with a recording,", n_proper, "recordings of a proper noun left out;", len(d.words), "hand-made words,", len(words), "automatic headwords;",
          {t: sum(1 for w in words.values() if w["nvar"] >= t) for t in (1, 2, 5, 10)})
    for k, v in dropped.most_common():
        print(f"   {v:6d}  {k}")


if __name__ == "__main__":
    main()
