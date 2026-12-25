"""The automatic words of "Come si dice in ogni dialetto": every Italian headword of the reverse
dictionaries (dict/<code>.rev.json), with its forms in each variety, their sources, and the forms
grouped into families by the shape of their consonants. Used by scripts/words.py.

Only the Italian side of the dictionaries is read (the English, German and French keys are left
out). A headword must be one word of Italian letters; one that only PanLex gives must be in the list
of Italian words of autowords-lexicon.json, and the keys of the dictionaries, which have lost their
accents, are split again where the accent makes another word (però, pero). A form loses the notes in
brackets, the exclamation marks and the article in front of it; two forms joined by a comma become
two; a form is left out when it has digits, another script or other traces of OCR, when it ends in a
preposition, when it is an error of a dictionary listed in BAD, or when it is an Italian word unlike
the headword that a single source prone to OCR errors gives and no other variety confirms
(common_words(), off for now). The forms that a source gives and its dictionary leaves out (a form
misread by the OCR, one its converter drops, a gloss in English only) come from the list add of
autowords-lexicon.json, each with where the source gives it. A family made here is a grouping by
similar forms, not an etymology: it has no etymon and says so.
"""
import json
import re
import unicodedata
from functools import lru_cache
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEX = json.loads((Path(__file__).resolve().parent / "autowords-lexicon.json").read_text(encoding="utf-8"))
# the sources of dict/sources.json by their folder in the data (dir), since a new folder shifts the indices
SRC = {x["dir"]: i for i, x in enumerate(json.loads((ROOT / "dict" / "sources.json").read_text(encoding="utf-8")))}
def idx(dirs):
    return {SRC[d] for d in dirs}
BIUNDI = SRC["siciliano/biundi"]
# the files of one variety on the map
MERGE = {"lld_fassan": "lld", "lld_gherd": "lld", "lld_misc": "lld", "lmo_east": "lmo"}
# varieties without a shape on the map of the site
SKIP = {"frp"}
# the region of the Central Italian dialects that each source of dict/cit.rev.json describes
CIT_WHERE = {SRC[d]: where for d, where in {"comuni/belli-sonetti": "Lazio", "comuni/giangiacomi-anconitano": "Marche", "comuni/romanesco-glosse": "Lazio"}.items()}
KEEP_CASE = {"cim"}  # Cimbrian writes its nouns with a capital, as German does

HEAD = re.compile(r"[a-zàèéìíòóù]+(?:-[a-zàèéìíòóù]+)*")   # one word: no space, no elision
FINAL = "àèéìòóù"
def strip_accents(s):
    s = unicodedata.normalize("NFD", s)
    return unicodedata.normalize("NFC", "".join(c for c in s if not unicodedata.combining(c)))


SUFFIXES = {"arsi", "rsi", "era", "oio", "ino", "oni", "ghe", "chi", "che", "ina", "uccio", "uccino"}
HOMOGRAPHS = set(LEX["homographs"])
HOMO = {strip_accents(h): h for h in HOMOGRAPHS}          # merce -> mercè (mercé is the same word)
NOT_HOMO = {strip_accents(h) for h in LEX["not_homographs"]}
PANLEX_IT = set(LEX["panlex_it"])
NOT_ITALIAN = set(LEX["not_italian"])
RENAME = LEX["rename"]                                       # nobilita -> nobilta
# entries whose gloss has no accent but whose form means the accented homograph: (key, variety, form) -> headword
ROUTE = {tuple(k.split("|")): v for k, v in LEX["route"].items()}
# forms that a source of dict/sources.json gives for a headword and that its dictionary leaves out (a form
# misread by the OCR, one its converter drops, a gloss in English only): [headword, variety, form, source, where]
ADD = [[k, code, f, SRC[src], where] for k, code, f, src, where in LEX["add"]]

# errors of the dictionaries found by reading the pages: (headword, variety, form)
BAD = {("arme", "scn", "giacca"), ("andare", "lmo", "dio"), ("uno", "lmo", "giu"), ("pane", "vec", "urto"),
       ("petto", "cit", "canterano"), ("avaro", "cit", "reni"), ("voto", "cit", "spadone"), ("frate", "lmo", "leva"),
       ("uomo", "lld", "del"), ("veleno", "lld", "tosse"), ("come", "lld", "desco"), ("poco", "lld", "seta"),
       ("pari", "vec", "se"), ("caldaia", "vec", "pero"), ("cielo", "vec", "argo"), ("cappuccino", "vec", "compenso"),
       ("cappello", "vec", "testa"), ("scatto", "lij", "scritto"), ("sciocco", "lij", "fatto"),
       ("tradire", "nap", "tradimento"), ("si", "vec", "manca"), ("anello", "vec", "buganza"), ("pensoso", "vec", "tetro"),
       ("cencioso", "vec", "ososo"), ("sargo", "vec", "saraca"), ("susurro", "vec", "cagnara"), ("borsellino", "lmo", "rorsei"),
       ("sninfa", "lmo", "tintimilia"), ("dispersione", "srd", "distributzione"), ("fischiare", "nap", "esca"),
       ("buongiorno", "mol", "bonniii"), ("attristare", "cal", "funestare"), ("avviso", "lld", "creer"),
       # a form that is another word, given for a sense of the headword it does not have: Peri's
       # pòrta for "casa" (i stà in délla stéssa pòrta), PanLex's famigghia for "household", scurmu
       # (the mackerel) for "home", Martoglio's gloss "uscire o anche" cut after anche, a Piedmontese
       # adverb for "a casa", and the explanation of Calamaio in "Calamaro, pesce"
       ("casa", "lmo", "porta"), ("casa", "scn", "famigghia"), ("casa", "scn", "scurmu"),
       ("abitazione", "scn", "scurmu"), ("duomo", "scn", "scurmu"), ("anche", "scn", "nesciri"),
       ("casa", "pms", "antecca"), ("calamaio", "nap", "pesce"),
       # another sense of the Italian gloss, given by the source itself: Apertium's apartamënt is the flat
       # (appartamento) and daciasa the homeland (patria, madrepatria, Heimat in the parallel texts of the
       # same data); PanLex's Lombard metaa is metà ("la dolce metà" for moglie), as PanLex gives it too
       ("casa", "lld", "apartament"), ("casa", "lld", "daciasa"), ("moglie", "lmo", "metaa"), ("moglie", "lmo", "meta"),
       # a line shifted in the source: PanLex's Lombard öcc is the eye (oeucc for occhio in the same
       # glossary; otto is vòtt), its Sicilian abbitu the fir (fir tree; Abies on scn.wiktionary, pino is
       # pignu) and vinti twenty, Goldoni's qua for padre (pare in Boerio), Belli's mazzato for mondo
       # (ammazzato in his own glosses), Ponza's fricassà (fricassea) in the Corso for fegato, and Biundi's
       # carnìgnu "a. colore carnicino" read as colore; the Dissionari Italian-Piemontèis gives socotrin
       # under Aloe ("anche: socotrin"), not under Anche
       ("otto", "lmo", "occ"), ("pino", "scn", "abbitu"), ("verde", "scn", "vinti"), ("padre", "vec", "qua"),
       ("mondo", "cit", "mazzato"), ("fegato", "pms", "fricassa"), ("colore", "scn", "carnignu"),
       ("anche", "pms", "socotrin"),
       # OCR and other broken forms: Schmeller's abbreviation adj., Paganini's Dormî read Dormf, Biundi's
       # Signu split, two forms of PanLex joined (lettera lettia), PanLex's bustap, Gambini's s jegn,
       # Scerbo's meri re and sigillile, Casilli's Pai ice, Monti's tornà read tomà (he has tornà too)
       ("duro", "cim", "adj"), ("dormire", "lij", "dormf"), ("segno", "scn", "si gnu"), ("lettera", "lij", "lettera lettia"),
       ("lettera", "lmo", "bustap"), ("segno", "lmo", "s jegn"), ("convenire", "cal", "meri re"), ("segno", "cal", "sigillile"),
       ("pulce", "nap", "pai ice"), ("tornare", "lmo", "toma"),
       # another sense or another part of speech in PanLex itself: Sicilian minna is the breast (mammella,
       # tetta, seno; Minna, mammella in Biundi), ovili the sheepfold, Lombard mesürassiú and mesürazziun
       # the measure (misurazione)
       ("mamma", "scn", "minna"), ("pecora", "scn", "ovili"), ("misurare", "lmo", "mesurassiu"),
       ("misurare", "lmo", "mesurazziun")}
# the glosses of Belli's Lo sscilinguato (Sonetti romaneschi I, p. 177), the speech of a lisper and
# not Romanesco: cafa for casa, potta for porta, vacca for vasca
BAD |= {(k, "cit", f) for k, f in [
    ("disgrazia", "ddiggazzia"), ("cristo", "chitto"), ("burrasca", "bbullacca"), ("ieri", "jeli"), ("caro", "calo"),
    ("costa", "cotta"), ("portone", "ppottone"), ("vasca", "vacca"), ("padron", "padon"), ("casa", "cafa"),
    ("scosta", "ccotta"), ("dentro", "ddento"), ("porta", "potta"), ("reggo", "leggo"), ("carlotta", "callotta"),
    ("fritto", "ffitto"), ("merluzzi", "melluzzi"), ("lasca", "llacca"), ("passo", "ppazzo"), ("pericolo", "ppelicolo"),
    ("importava", "mm impottava"), ("giuro", "ggiulo"), ("era", "ela"), ("fretta", "fetta"), ("salvare", "favva"),
    ("ragazzo", "lagazzo"), ("sa", "fa")]}
# articles dropped in front of a form of more words, prepositions that a form cannot end with, and the
# auxiliaries that some dictionaries give alone for a phrase (esser for insonne, "essere senza sonno")
ARTICLES = {"il", "lo", "la", "le", "li", "lu", "el", "er", "u", "'u", "’u", "o", "'o", "’o", "a", "'a", "’a", "i", "gli",
            "'l", "’l", "l", "io", "na", "nu", "'na", "'nu", "’na", "’nu", "un", "una", "uno", "ru", "ra", "sa", "su", "sos",
            "sas", "is", "lou", "al", "ël", "le'", "dar", "de", "'r", "’r"}
PREPOSITIONS = {"de", "di", "da", "a", "in", "cu", "cun", "con", "cum", "pe", "per", "'e", "’e", "du", "dal", "del", "dla",
                "ad", "ed", "e", "o", "che", "ca", "co", "cun", "sur", "su", "int", "intra", "fra", "tra", "senza"}
AUXILIARIES = {"esser", "essere", "aver", "avere", "aveir", "eser", "esar", "essiri", "aviri", "avire", "ave", "have"}
# sources whose forms come from OCR or from glossaries that often shift a line: a lone Italian word
# that only one of them gives, unlike the headword, is taken for an error
OCR = idx({"comuni/belli-sonetti", "veneto/bindoni-trevigiano", "veneto/boerio", "veneto/boerio-indice", "lombardo/peri", "lombardo/samarani-cremasco", "ligure/paganini-domestico", "ladino/apertium-lld-ita", "ladino/vll-ladin-leterar", "veneto/kosovitz-bozze", "friulano/panlex", "ladino/panlex", "ligure/panlex", "lombardo/panlex", "napoletano/panlex", "piemontese/panlex", "sardo/panlex", "siciliano/panlex", "veneto/panlex"})
# varieties of a headword that make it a common Italian word for common_words(); 0 leaves the filter
# off: on a sample of 30 of its drops, 18 to 21 were right forms (dialect words spelled as an Italian
# synonym: ombra for rezzo, corno for nulla), so only the errors listed in BAD are left out
COMMON = 0
PANLEX = idx({"friulano/panlex", "ladino/panlex", "ligure/panlex", "lombardo/panlex", "napoletano/panlex", "piemontese/panlex", "sardo/panlex", "siciliano/panlex", "veneto/panlex"})
CONSONANT_RUN = re.compile(r"[bcdfgklmnpqrstvwxzçčšžłß]{4,}")
# PanLex read in the wrong code page: dromedŕriu is dromedàriu
MOJIBAKE = re.compile(r"[ŕňěůĺ]")


TRANSLIT = str.maketrans({"æ": "ae", "œ": "oe", "ø": "o", "ł": "l", "ß": "ss", "đ": "d", "ƚ": "l"})


def norm(s):
    s = strip_accents(s.lower().replace("ə", "e").replace("ә", "e").translate(TRANSLIT))
    return re.sub(r"[^a-z0-9 ]+", "", s.replace("’", "'").replace("'", " ")).strip()


def slug(key):
    """pero for pero, pero-acc for però when both are there."""
    s = re.sub(r"[^a-z0-9]+", "-", strip_accents(key.lower())).strip("-")
    return s + "-acc" if key in HOMOGRAPHS else s


def implausible_cluster(tok):
    """Four consonants in a row (strnmmintàri), counting a double once and allowing n/r + s +
    consonant + r/l (instruî, perscrutar, sanscritu)."""
    t = re.sub(r"(.)\1", r"\1", norm(tok).replace("h", "").replace("j", ""))
    t = re.sub(r"[nr]s[bcdfgkpqtv][rl]", "a", t)
    return bool(CONSONANT_RUN.search(t))


def latin(f):
    return all(not c.isalpha() or unicodedata.name(c, "").startswith("LATIN") for c in f)


def clean_forms(form, code, src, stats):
    """The forms the page shows for one entry of a dictionary (often one, two when they are joined
    by a comma, none when the entry is not clean); stats counts what was left out and why."""
    f = form.replace("\ufeff", "").replace("\u200b", "")
    if "‚" in f:                                              # Schmeller: borar ‚Bohrer
        f = f.split("‚")[0]
    if src in PANLEX and MOJIBAKE.search(f):
        try:
            f = f.encode("cp1250").decode("cp1252")
            stats["mojibake mended"] += 1
        except UnicodeError:
            stats["mojibake"] += 1
            return []
    if code != "cim" and re.search(r"[ÿŸß]", f):
        stats["mojibake"] += 1
        return []
    if not latin(f):
        stats["other script"] += 1
        return []
    out = []
    parts = re.split(r"\s*[,;]\s*", f)
    if len([x for x in parts if x.strip()]) > 1:
        stats["two forms joined by a comma, split"] += 1
    for part in parts:
        p = re.sub(r"\s*\([^()]*\)\s*", " ", part)            # notes of the source: Fica (arulo)
        p = re.sub(r"\s+", " ", p).strip(" !?¡¿.,;:")
        if not p:
            continue
        if len(p) > 32 or len(p.split()) > 3 or re.search(r"[0-9()\[\]{}/\\=;:?!\"«»<>|_*+#@%&$.]", p) or not re.search(r"[^\W\d_]", p):
            stats["OCR or note"] += 1
            continue
        if code not in KEEP_CASE:
            p = p.lower()
        toks = p.split()
        while len(toks) > 1 and toks[0].lower() in ARTICLES:
            toks = toks[1:]
            stats["article dropped"] += 1
        if len(toks) == 1 and re.match(r"(?i)l['’](?=\w{3})", toks[0]):
            toks = [toks[0][2:]]
            stats["article dropped"] += 1
        if len(toks) > 1 and toks[-1].lower() in PREPOSITIONS:
            stats["ends in a preposition"] += 1
            continue
        p = " ".join(toks)
        if code not in ("cim", "lld") and any(implausible_cluster(t) for t in toks):
            stats["OCR or note"] += 1
            continue
        out.append(p)
    return list(dict.fromkeys(out))


CIRCUMFLEX = str.maketrans("âêîôû", "àèìòù")


def gloss_spellings(key, gloss):
    out = []
    for part in re.split(r"[,;]", gloss):
        p = part.strip().lower()
        p = p[:-1] + p[-1:].translate(CIRCUMFLEX) if p else p
        if p.endswith("chè"):
            p = p[:-1] + "é"
        if p and norm(p) == key:
            out.append(p)
    return out


def homograph(key, gloss):
    """The headword an entry belongs to: però when its gloss writes però and però is another word
    than pero, the key otherwise."""
    spellings = gloss_spellings(key, gloss) or [t for t in re.split(r"[\s,;'’]+", gloss.lower()) if t and norm(t) == key]
    for p in spellings:
        p = p.translate(CIRCUMFLEX)
        if p[-1] in FINAL and strip_accents(p) in HOMO:
            return HOMO[strip_accents(p)]
    return key


def display(key, glosses):
    """The Italian headword as the sources write it most often: an accent on the last vowel only
    when most of them write it (venerdì, but lavoro and not lavorò); stress marks of the old
    dictionaries inside the word (mórbillo) are left out."""
    if key in HOMOGRAPHS:
        return key
    seen, srcs = Counter(), defaultdict(set)
    for (g, src), n in glosses.items():
        for p in gloss_spellings(key, g):
            body, last = p[:-1], p[-1]
            p = strip_accents(body) + (last if last in FINAL else strip_accents(last))
            if not (p[-1] in FINAL and strip_accents(p) in HOMO):
                seen[p] += n
                srcs[p].add(src)
    # a final accent that one source alone writes is a misprint (torchiamentò), unless the word
    # ends as the words with that accent do (città, virtù, perché, lunedì)
    for p in list(seen):
        if p[-1] in FINAL and len(srcs[p]) < 2 and not p.endswith(("tà", "tù", "ché", "dì")):
            seen[strip_accents(p)] += seen.pop(p)
    if not seen:
        return key
    # one spelling with and without the final accent: the plain one unless the accented one wins
    return max(seen, key=lambda p: (seen[p], p[-1] not in FINAL))


def unreviewed_pairs():
    """Accented spellings of the glosses, with the plain spelling also there, that are in neither list
    of autowords-lexicon.json."""
    acc, plain = defaultdict(set), set()
    for path in (ROOT / "dict").glob("*.rev.json"):
        for key, entries in json.loads(path.read_text(encoding="utf-8")).items():
            for _, gloss, lang, _ in entries:
                if lang == "it":
                    for p in gloss_spellings(key, gloss):
                        if p[-1] in FINAL:
                            acc[key].add(strip_accents(p[:-1]) + p[-1])
                        else:
                            plain.add(key)
    return {a for k in plain & set(acc) if HEAD.fullmatch(k) for a in acc[k] if strip_accents(a) not in HOMO and strip_accents(a) not in NOT_HOMO}


def load():
    """key -> {"key", "it", "forms": {code: [{"form", "src": [..], "where"?}]}}, and what was left out."""
    sources = json.loads((ROOT / "dict" / "sources.json").read_text(encoding="utf-8"))
    raw = defaultdict(lambda: defaultdict(dict))   # key -> code -> form -> set of sources
    glosses = defaultdict(Counter)
    attested = set()                               # keys that a source other than PanLex gives
    only_biundi = defaultdict(bool)                # keys that only Biundi gives, besides PanLex
    stats = Counter()
    for path in sorted((ROOT / "dict").glob("*.rev.json")):
        code = path.name[: -len(".rev.json")]
        code = MERGE.get(code, code)
        if code in SKIP:
            continue
        for key, entries in json.loads(path.read_text(encoding="utf-8")).items():
            key = RENAME.get(key.lstrip("\ufeff"), key.lstrip("\ufeff"))
            for form, gloss, lang, src in entries:
                if lang != "it":
                    continue
                if not HEAD.fullmatch(key) or len(key) < 2:
                    stats["headword: phrase" if " " in key else "headword: elision or OCR"] += 1
                    continue
                k = homograph(key, gloss)
                route = ROUTE.get((key, code, norm(form)))
                if route:
                    k = route
                    stats["entries moved to a homograph"] += 1
                if k != key:
                    stats["entries moved to a homograph"] += 1
                for f in clean_forms(form, code, src, stats):
                    if (key, code, norm(f)) in BAD:
                        stats["dictionary error (BAD)"] += 1
                        continue
                    if norm(f) in AUXILIARIES and distance(f, key) > .5:
                        stats["lone auxiliary"] += 1
                        continue
                    glosses[k][(gloss, src)] += 1
                    raw[k][code].setdefault(f, set()).add(src)
                    if src not in PANLEX:
                        attested.add(k)
                        only_biundi[k] = only_biundi.get(k, True) and src == BIUNDI
    for k, code, f, src, _ in ADD:
        raw[k][code].setdefault(f, set()).add(src)
        attested.add(k)
    keys = set(raw)
    for k in list(raw):
        if k in NOT_ITALIAN:
            del raw[k]
            stats["headword: not Italian (listed)"] += 1
        elif k not in attested and k not in PANLEX_IT:
            del raw[k]
            stats["headword: PanLex only, not Italian"] += 1
        elif only_biundi[k] and re.search(r"(u|iri)$", k):
            del raw[k]                                       # cunvirtiri, linzoiu: Sicilian, not Italian
            stats["headword: Sicilian word of Biundi"] += 1
        elif "-" in k and not all(len(x) > 2 and x in keys and x not in SUFFIXES for x in k.split("-")):
            del raw[k]                                       # quello-a, perugio-i, malann-aggia
            stats["headword: hyphenated fragment"] += 1
    words = {}
    for key, by_code in raw.items():
        forms = {}
        for code, fs in by_code.items():
            # the same form written with and without capital once
            merged = {}
            for f, srcs in fs.items():
                k = f.lower()
                if k in merged:
                    merged[k]["src"] |= srcs
                else:
                    merged[k] = {"form": f, "src": set(srcs)}
            out = []
            for m in merged.values():
                srcs = sorted(m["src"])
                if code == "cit":
                    for where in sorted({CIT_WHERE.get(s, "Lazio") for s in srcs}):
                        out.append({"form": m["form"], "src": [s for s in srcs if CIT_WHERE.get(s, "Lazio") == where], "where": where})
                else:
                    out.append({"form": m["form"], "src": srcs})
            forms[code] = sorted(out, key=lambda x: (-len(x["src"]), x["form"].lower()))
        words[key] = {"key": key, "it": display(key, glosses[key]), "forms": forms}
    long_s(words, stats)
    ocr_letters(words, stats)
    common_words(words, stats)
    assert all(0 <= s < len(sources) for w in words.values() for fs in w["forms"].values() for f in fs for s in f["src"])
    return words, stats


# sources printed with the long s, which the OCR reads as f (Pertufo for pertuso, the hole)
LONG_S = idx({"napoletano/galiani-vocabolario"})


def long_s(words, stats, changed=None):
    """Reads back as s the f of a form that only a source of LONG_S gives: an f before a consonant other
    than r and l always (Sifcare, sofpecare), any other f when the reading with s is a form of the same
    word that another source gives, the headword itself or much nearer to it (Vafo, vaso for bacio;
    Pefare for pesare), or a form of the variety that another source gives while the reading with f
    is not (Pertufo, pertuso for buco)."""
    known = defaultdict(set)                       # the forms of each variety that another source gives
    for w in words.values():
        for code, fs in w["forms"].items():
            known[code].update(norm(f["form"]) for f in fs if not set(f["src"]) <= LONG_S)
    for key, w in words.items():
        for code, fs in w["forms"].items():
            others = {norm(f["form"]) for f in fs if not set(f["src"]) <= LONG_S}
            out = {}
            for f in fs:
                g = f["form"]
                if set(f["src"]) <= LONG_S and "f" in g:
                    g = re.sub(r"f(?=[bcdghkmnpqstvz])", "s", g)
                    pos = [i for i, c in enumerate(g) if c == "f"]
                    best = None
                    for m in range(1, 1 << len(pos)):
                        h = "".join("s" if i in [p for b, p in enumerate(pos) if m >> b & 1] else c for i, c in enumerate(g))
                        if (norm(h) in others or norm(h) == key or (norm(h) in known[code] and norm(g) not in known[code])
                                or (distance(h, key) <= .2 and distance(g, key) > distance(h, key) + .25)):
                            best = h
                            break
                    g = best or g
                    if g != f["form"]:
                        stats["long s read as f, mended"] += 1
                        if changed is not None:
                            changed.append((key, code, f["form"], g))
                if g.lower() in out:
                    out[g.lower()]["src"] = sorted(set(out[g.lower()]["src"]) | set(f["src"]))
                else:
                    out[g.lower()] = dict(f, form=g)
            w["forms"][code] = sorted(out.values(), key=lambda x: (-len(x["src"]), x["form"].lower()))


NGRAM_SOURCES = idx({"siciliano/biundi"})   # Biundi: about one form in ten broken by the OCR (maislràli, bagilliràtn)


def trigrams(form):
    out = []
    for t in norm(form).split():
        t = "^" + t + "$"
        out += [t[i:i + 3] for i in range(len(t) - 2)]
    return out


def ocr_letters(words, stats, dropped=None):
    """Leaves out a form that one source of NGRAM_SOURCES alone gives when it has a sequence of three
    letters (word ends included) that no other form of the variety has, or a doubled a/i/u, or ends
    in a consonant: the letters the OCR makes up."""
    seen = defaultdict(set)
    for w in words.values():
        for code, fs in w["forms"].items():
            for f in fs:
                if not (len(f["src"]) == 1 and f["src"][0] in NGRAM_SOURCES):
                    seen[code].update(trigrams(f["form"]))
    for key, w in words.items():
        for code, fs in list(w["forms"].items()):
            keep = []
            for f in fs:
                if len(f["src"]) == 1 and f["src"][0] in NGRAM_SOURCES:
                    n = norm(f["form"])
                    if (any(g not in seen[code] for g in trigrams(f["form"])) or re.search(r"aa|ii|uu", n)
                            or re.search(r"[bcdfgklmnpqrstvz]$", n)):
                        stats["OCR letters (trigram model)"] += 1
                        if dropped is not None:
                            dropped.append((key, code, f["form"]))
                        continue
                keep.append(f)
            if keep:
                w["forms"][code] = keep
            else:
                del w["forms"][code]
    for k in [k for k, w in words.items() if not w["forms"]]:
        del words[k]
        stats["headword: no form left"] += 1


def common_words(words, stats, dropped=None):
    """Leaves out a form that is spelled as a common Italian headword (one of at least COMMON varieties)
    other than the headword and unlike it, given by one source prone to OCR errors, with no form like
    it in another variety and no form in common between the two headwords (which would make them
    synonyms): urto for pane, testa for cappello."""
    if not COMMON:
        return
    lexicon = {w["it"]: k for k, w in words.items() if len(w["forms"]) >= COMMON}
    bag = {k: {(c, norm(f["form"])) for c, fs in words[k]["forms"].items() for f in fs} for k in lexicon.values()}
    for key, w in words.items():
        mine = {(c, norm(f["form"])) for c, fs in w["forms"].items() for f in fs}
        for code, fs in list(w["forms"].items()):
            keep = []
            for f in fs:
                other = lexicon.get(f["form"])
                if (other and other != key and len(f["src"]) == 1 and f["src"][0] in OCR
                        and distance(f["form"], key) > .5
                        and not (mine & bag[other]) - {(code, norm(f["form"]))}
                        and not any(distance(f["form"], g["form"]) <= THRESHOLD for c, gs in w["forms"].items() if c != code for g in gs)):
                    stats["Italian word unlike the headword"] += 1
                    if dropped is not None:
                        dropped.append((key, code, f["form"], f["src"][0]))
                    continue
                keep.append(f)
            if keep:
                w["forms"][code] = keep
            else:
                del w["forms"][code]
        if not w["forms"]:
            stats["headword: no form left"] += 1
    for k in [k for k, w in words.items() if not w["forms"]]:
        del words[k]


# ---------------------------------------------------------------- families

CLASS = {**{c: "B" for c in "pbvw"}, "f": "F", **{c: "D" for c in "td"}, **{c: "G" for c in "ckqgx"},
         **{c: "S" for c in "sz"}, **{c: "L" for c in "lr"}, "m": "M", "n": "N"}


@lru_cache(maxsize=None)
def fold(form):
    s = norm(form).replace(" ", "")
    s = s.replace("sch", "sk").replace("ch", "k").replace("gh", "g").replace("gn", "n").replace("ph", "f").replace("pf", "f")
    s = re.sub(r"m(?=[pb])", "n", s)                  # enpì, impienì
    s = re.sub(r"c+(?=[ei])", "z", s)                 # cercà, zercaa: the affricate is an s/z
    s = s.replace("ç", "z").replace("tz", "z")
    return re.sub(r"f$", "v", s)                      # ulîf, ulîv: a final consonant loses its voice


@lru_cache(maxsize=None)
def skeleton(form):
    """The consonants of the form by class (p/b/v, t/d, c/g/k/q, s/z, l/r), doubles made single."""
    out = ""
    for c in fold(form):
        k = CLASS.get(c)
        if k and not out.endswith(k):
            out += k
    return out


@lru_cache(maxsize=None)
def vfold(form):
    """The form with its consonants by class and its vowels kept, doubles made single."""
    out = ""
    for c in fold(form):
        k = CLASS.get(c, c if c in "aeiou" else "")
        if k and not out.endswith(k):
            out += k
    return out


@lru_cache(maxsize=None)
def lev(a, b):
    p = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        c = [i]
        for j in range(1, len(b) + 1):
            c.append(min(p[j] + 1, c[j - 1] + 1, p[j - 1] + (a[i - 1] != b[j - 1])))
        p = c
    return p[-1]


def distance(a, b):
    """0 for two forms of the same shape, 1 for two unlike ones: the consonants by class weigh 0.4,
    the consonants by class with the vowels 0.2, the letters themselves 0.4 (so that baùle and vascel
    do not join vara because b/v and l/r are one class)."""
    sa, sb = skeleton(a), skeleton(b)
    va, vb = vfold(a), vfold(b)
    la, lb = fold(a), fold(b)
    ds = lev(sa, sb) / max(len(sa), len(sb), 1)
    dv = lev(va, vb) / max(len(va), len(vb), 1)
    dl = lev(la, lb) / max(len(la), len(lb), 1)
    if sa[:1] != sb[:1] and va[:1] != vb[:1]:
        ds = max(ds, .5)   # two forms that start apart are not one family by their tail alone
    return .4 * ds + .2 * dv + .4 * dl


THRESHOLD = .4


def families(forms):
    """forms: {code: [{"form"}]} -> list of families, each a list of the folded keys of its forms,
    by average linkage on distance(); the biggest family first."""
    keys = sorted({vfold(f["form"]) or f["form"] for fs in forms.values() for f in fs})
    rep = {}
    for fs in forms.values():
        for f in fs:
            rep.setdefault(vfold(f["form"]) or f["form"], f["form"])
    clusters = {i: [k] for i, k in enumerate(keys)}
    # average linkage, with the distances between clusters updated as they merge (Lance-Williams)
    d = {(i, j): distance(rep[keys[i]], rep[keys[j]]) for i in range(len(keys)) for j in range(i + 1, len(keys))}
    while d:
        (i, j), best = min(d.items(), key=lambda x: x[1])
        if best > THRESHOLD:
            break
        ni, nj = len(clusters[i]), len(clusters[j])
        for k in clusters:
            if k in (i, j):
                continue
            dik, djk = d.pop((min(i, k), max(i, k))), d.pop((min(j, k), max(j, k)))
            d[(min(i, k), max(i, k))] = (ni * dik + nj * djk) / (ni + nj)
        del d[(i, j)]
        clusters[i] += clusters.pop(j)
    clusters = list(clusters.values())
    size = Counter()
    for code, fs in forms.items():
        for f in fs:
            size[vfold(f["form"]) or f["form"]] += 1
    return sorted(clusters, key=lambda c: (-sum(size[k] for k in c), min(c)))


def family_of(form):
    return vfold(form) or form
