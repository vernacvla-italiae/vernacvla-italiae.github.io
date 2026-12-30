"""Write the dictionary that the page shows under a word of a translation: dict/<lang>/<letter>.json maps a
word, lowercase and without accents, to its entries [headword, gloss, pivot language, source], one file for
the words of each initial (_ for the others),
dict/<lang>.rev.json maps an Italian or English word to the entries whose gloss it is (for a translation
from the variety), and dict/sources.json lists the sources (title, url, license, and dir, the folder in the
data, by which scripts/autowords.py and come-si-dice/words.json name a source, since a new folder shifts the
indices). Only the lexicons whose
license lets them be published are read (public domain, CC0, GPL, and CC BY in all its forms, the
non-commercial ones too, which a site without commerce that credits each source may publish, and those used with the
permission of their author or holder); those for
research only are left out, and so are those whose sample was too noisy (NOISY). The words that the
converters keep out of the training pairs, spelled as their gloss (casa = casa) or shorter than 3 letters
(ca = casa), come from dict-only.tsv beside them and only fill the places the other entries leave free. A
form spelled as its gloss is taken when it is one word, the same word is the gloss of another entry (so
it is a word of the pivot language), the source is not a set of notes, whose notes start by quoting the
word they explain ("Stanga, stangone: vocaboli indicanti dolorosa difficoltà nel pagare"), and the form
has no capital where the source writes its headwords in lowercase (Alabama, Boé are names); a gloss
of fewer than 3 letters (mi = io) is taken when at least 2 sources give it, which leaves out most
truncations of the OCR (Utre = pl), and a gloss that is a grammatical abbreviation (grole = pi, the OCR of
"pl.") is never taken.

    python3 scripts/dictionary.py <data dir written by the fetchers>
"""
import collections, csv, json, re, sys, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(sys.argv[1])
OPEN = re.compile(r"public domain|CC0|CC BY|GPL|^permission of the", re.I)
CLOSED = re.compile(r"research use only|not redistributed|protected|not verified|have not verified|riserva", re.I)
PER_WORD = 6
# sources left out until they are cleaned: OCR or alignment errors in a sample of their entries
# a folder enters the dictionaries only once it has been checked: either it is registered for training in
# vernacvla/sources.py (the pipeline next to the data), or it serves the dictionaries only and is listed here;
# a folder that the search for sources has just written stays out until its check accepts it
DICT_ONLY = {
    "abruzzese/finamore-dialetto-lingua", "abruzzese/pescarapost-dizionario", "abruzzese/romani-abruzzesismi",
    "calabrese/scerbo-calabro", "cimbro/schmeller-cimbrisch", "cimbro/wiktionary-glosse", "cimbro/zingerle-lusern",
    "comuni/belli-sonetti", "comuni/giangiacomi-anconitano", "comuni/romanesco-glosse", "corso/co-wiktionary",
    "francoprovenzale/wiktionary-glosse", "friulano/panlex", "friulano/wiktionary-glosse",
    "ladino/alton-vocabolario", "ladino/apertium-lld-ita", "ladino/panlex", "ladino/wiktionary-glosse",
    "ligure/panlex", "ligure/wiktionary-glosse", "lombardo/gambini-pavese", "lombardo/manfredi-pavese",
    "lombardo/panlex", "lombardo/rosa-vocaboli", "lombardo/samarani-cremasco", "lombardo/wiktionary-glosse",
    "lucano/danzi-potentino", "napoletano/basile-croce-note", "napoletano/digiacomo-glossario",
    "napoletano/galiani-vocabolario", "napoletano/imbriani-avellinesi", "napoletano/puoti-domestico",
    "piemontese/ferraro-monferrino", "piemontese/panlex", "piemontese/pasquali-dizionario",
    "piemontese/wiktionary-glosse", "sardo/farina-bocabolariu", "sardo/panlex", "sardo/wiktionary-glosse",
    "siciliano/biundi", "siciliano/panlex", "siciliano/scn-wiktionary", "siciliano/wiktionary-glosse",
    "veneto/goldoni-note", "veneto/panlex", "veneto/wiktionary-glosse"
}
NOISY = {"frisoni", "melchiori", "mattioli", "patriarchi", "azzolini", "cesarini-sforza",
         "nazari-bellunese", "nazari-veneziano", "nazari-vicentino", "vecwikisource-glosse",
         "ostermann-proverbi", "contursi-domestico", "santalbino", "angiolini", "casaccia", "arrighi-milanese",
         "bertoldo-bolognese"}
# corpora of sentences, whose short rows are titles or fragments rather than entries
SENTENCES = re.compile(r"wiki(pedia|voyage|books)|tatoeba|smorfia")
# sources of notes to a text rather than lexicons, by their title
NOTES = re.compile(r"\bnotes\b|footnotes|authors?'?s?'? glosses|: the glosses", re.I)
# grammatical abbreviations that the converters of the OCR take for a gloss (pl. read as pi, sost.)
ABBREVIATIONS = {"pi", "pl", "sost", "agg", "avv", "sf", "sm"}
ARTICLE = re.compile(r"^(il|lo|la|i|gli|le|l'|l’|un|uno|una|un'|the|a|an|to) ", re.I)


def key(w):
    w = unicodedata.normalize("NFD", w.lower())
    return unicodedata.normalize("NFC", "".join(c for c in w if unicodedata.category(c) != "Mn")).strip(" .,;:!?'‘’\"")


def readme(d):
    f = d / "README.md"
    if not f.exists():
        return None
    lines = f.read_text(encoding="utf-8").splitlines()
    lic = next((l.split(":", 1)[1].strip() for l in lines if l.lower().startswith(("license:", "licence:"))), "")
    url = next((clean_url(m.group(1)) for l in lines if (m := URL.match(l))), "")
    return lines[0].lstrip("# ").strip(), url, lic


# the address on the line URL: of a README, without the <> around it and the punctuation of the sentence after
# it (a comma, a full stop, a bracket that it does not open); commas inside it stay (Opere_complete,_Venezia_1907)
URL = re.compile(r"^URL: *<?(https?://[^\s>]+)")


def clean_url(u):
    u = u.strip("<>")
    while u and (u[-1] in ".,;:" or u[-1] == ")" and u.count("(") < u.count(")")):
        u = u[:-1]
    return u


def senses(gloss):
    """The senses of a gloss, without notes in brackets and articles, as keys."""
    return [k for part in re.split(r"[,;/]| o | or ", re.sub(r"\(.*?\)", "", gloss))
            if (k := key(ARTICLE.sub("", part.strip()))) and len(k.split()) <= 2]


def read(f):
    return list(csv.DictReader(f.open(encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE)) if f.exists() else []


def lexicon(d):
    for name in ("lexicon.tsv", "pairs.tsv"):
        f = d / name
        if f.exists():
            rows = read(f)
            if d.name == "smol":   # GATITOS, the word list, is the part with clean=0
                return [r for r in rows if r["clean"] == "0"], []
            # a lexicon: most entries one or two words on the side of the variety; in a vocabulary with
            # phrases besides (at least half the rows short) only the short rows are taken, below
            short = sum(len(r["text"].split()) <= 2 for r in rows)
            # a word hunt (caccia-*) gives the names of one concept, multiword ones too ("bųtū́ dẹl vẹ̄́tęr")
            if name == "lexicon.tsv" or d.name.startswith("caccia-") or rows and (short > .9 * len(rows) or
                                                  short >= .5 * len(rows) and not SENTENCES.search(d.name)):
                return rows, read(d / "dict-only.tsv")
    return [], []


def initial(k):
    """The shard of a key: its first letter, or _ for a key that starts with anything else."""
    return k[:1] if "a" <= k[:1] <= "z" else "_"


def shard(out, lang, w):
    """dict/<lang>/<letter>.json, the entries of the words that start with that letter, so that the page
    downloads only the part of the dictionary it needs, and dict/<lang>/index.json, the list of the letters."""
    d = out / lang
    d.mkdir(exist_ok=True)
    for f in d.glob("*.json"):
        f.unlink()
    parts = collections.defaultdict(dict)
    for k, e in w.items():
        parts[initial(k)][k] = e
    for c, part in parts.items():
        (d / f"{c}.json").write_text(json.dumps(part, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # the initials that have a file, so that the page does not ask for one that is not there
    (d / "index.json").write_text(json.dumps(sorted(parts)), encoding="utf-8")


def main():
    sources, words = [], collections.defaultdict(lambda: collections.defaultdict(list))
    extra, glosses = [], collections.defaultdict(set)   # (pivot, sense) -> sources that give it as a gloss
    def add(r, src):
        head, gloss = (" ".join(x.split()).rstrip(".;:") for x in (r["text"], r["ref"]))
        if not head or not gloss or len(head.split()) > 2:
            return
        # a word of a variety in another script (καρα among Neapolitan entries) is an error of the source, except in Griko,
        # which some sources write in Greek letters
        if r["lang"] != "grk" and any(c.isalpha() and not unicodedata.name(c, "").startswith("LATIN") for c in head):
            return
        e = words[r["lang"]][key(head)]
        if len(e) < PER_WORD and not any(x[1].lower() == gloss.lower() for x in e):
            e.append([head, gloss, r["pivot"], src])
    registered = (DATA.parent / "vernacvla" / "vernacvla" / "sources.py").read_text(encoding="utf-8")
    for d in sorted(p for p in DATA.glob("*/*") if p.is_dir()):
        info = readme(d)
        if (not info or not OPEN.search(info[2]) or CLOSED.search(info[2]) or d.name in NOISY
                or (f"{d.parent.name}/{d.name}" not in registered and f"{d.parent.name}/{d.name}" not in DICT_ONLY)):
            continue
        rows, more = lexicon(d)
        if not rows:
            continue
        src = len(sources)
        sources.append({"title": info[0], "url": info[1], "license": "public domain" if re.search("public domain", info[2], re.I) and not re.search("CC", info[2].split(";")[0]) else re.split(r" \(|;|, ", info[2])[0].rstrip("."), "dir": f"{d.parent.name}/{d.name}"})
        for r in rows:
            add(r, src)
        lower = sum(r["text"][:1].islower() for r in rows) > len(rows) / 2   # headwords in lowercase
        extra += [(r, src, bool(NOTES.search(info[0])) or lower and r["text"][:1].isupper()) for r in more]
        for r in rows + more:
            if r["text"] != r["ref"]:
                for k in senses(r["ref"]):
                    glosses[r["pivot"], k].add(src)
    for r, src, skip in extra:   # dict-only.tsv: in the places left free
        if r["pivot"] == "it" and key(r["ref"]) in ABBREVIATIONS:
            continue
        if r["text"] == r["ref"]:
            if " " in r["text"] or skip or not glosses.get((r["pivot"], key(r["ref"]))):
                continue
        elif sum(c.isalpha() for c in r["ref"]) < 3:
            if not senses(r["ref"]) or any(len(glosses.get((r["pivot"], k), ())) < 2 for k in senses(r["ref"])):
                continue
        add(r, src)
    out = ROOT / "dict"
    out.mkdir(exist_ok=True)
    (out / "sources.json").write_text(json.dumps(sources, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for lang, w in sorted(words.items()):
        shard(out, lang, w)
        rev = collections.defaultdict(list)   # every sense of the gloss, without its article, to the entry
        for e in w.values():
            for x in e:
                for k in senses(x[1]):
                    if len(rev[k]) < PER_WORD and x not in rev[k]:
                        rev[k].append(x)
        (out / f"{lang}.rev.json").write_text(json.dumps(rev, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"{lang}: {len(w)} words, {len(rev)} Italian or English words")
    print(len(sources), "sources")


if __name__ == "__main__":
    main()
