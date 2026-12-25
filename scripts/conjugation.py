"""The conjugation tables of the English Wiktionary for the varieties that have them, from the
kaikki.org (wiktextract) files already in the data folder, written as conj/<lang>.json for the
page: each verb with its simple tenses (six persons each) and its non-finite forms, and an index
from every form, without its subject pronoun, to its verbs. CC BY-SA 4.0, the Wiktionary
contributors.

    python3 scripts/conjugation.py ../data

wiktextract loses some headers of the tables: a cell without its person takes the next free
person of its tense (or the one its subject pronoun says), and a tense without its name takes the
one its mood still lacks; a tense that stays ambiguous is left out. A Neapolitan verb is named by the
infinitive of its table (mangià, not the name of its page, mangiare), and a page that is only an
alternative form of a verb with a table (magnà) leads to that table. The Ladin tables do not say
their valley, and the Sardinian pages put the Logudorese, LSC and Nuorese ones together: both are
left out.
"""
import collections
import gzip
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(sys.argv[1])
FILES = {"cim": "cimbro/wiktionary-esempi/raw/en-Cimbrian.jsonl.gz",
         "cos": "corso/wiktionary-esempi/raw/en-Corsican.jsonl.gz",
         "eml": "emiliano/wiktionary-esempi/raw/en-Emilian.jsonl.gz",
         "frp": "francoprovenzale/wiktionary-glosse/raw/en-Franco-Provencal.jsonl.gz",
         "fur": "friulano/wiktionary-glosse/raw/en-Friulian.jsonl.gz",
         "lij": "ligure/wiktionary-esempi/raw/en-Ligurian.jsonl.gz",
         "lmo": "lombardo/wiktionary-esempi/raw/en-Lombard.jsonl.gz",
         "nap": "napoletano/wiktionary-esempi/raw/en-Neapolitan.jsonl.gz",
         "apu": "pugliese/wiktionary-glosse-tarantino/raw/en-Tarantino.jsonl.gz",
         "scn": "siciliano/wiktionary-esempi/raw/en-Sicilian.jsonl.gz",
         "vec": "veneto/wiktionary-esempi/raw/en-Venetan.jsonl.gz"}
# the tenses, in the order of the page; a tense is the set of tags that names it
TENSES = [("pres", "indicative", {"present"}), ("impf", "indicative", {"imperfect"}),
          ("pret", "indicative", {"preterite"}), ("pret", "indicative", {"historic", "past"}),
          ("pret", "indicative", {"past"}), ("pret", "indicative", {"perfect"}),
          ("fut", "indicative", {"future"}), ("cond", "conditional", set()),
          ("sbj1", "subjunctive", {"subjunctive-i"}), ("sbj2", "subjunctive", {"subjunctive-ii"}),
          ("spres", "subjunctive", {"present"}), ("simpf", "subjunctive", {"imperfect"}),
          ("simpf", "subjunctive", {"past"}), ("imp", "imperative", set())]
ORDER = ["pres", "impf", "pret", "fut", "cond", "spres", "simpf", "sbj1", "sbj2", "imp"]
MOODS = {"indicative": ["pres", "impf", "pret", "fut", "cond"]}
PERSON = {"first-person": 0, "second-person": 1, "third-person": 2}
NUMBER = {"singular": 0, "plural": 3}
SKIP = {"multiword-construction", "pluperfect", "anterior", "negative", "rare", "preterite-perfect"}
# subject pronouns before (or, in brackets or glued, after) a form say its person
PRONOUNS = {"cim": {"i": 0, "ich": 0, "du": 1, "ear": 2, "is": 2, "si": 2, "bar": 3, "iart": 4, "ze": 5},
            "vec": {"mi": 0, "ti": 1, "te": 1, "el": 2, "ła": 2, "la": 2, "noialtri": 3, "voialtri": 4,
                    "i": 5, "łe": 5, "le": 5}}
CLITIC = re.compile(r"^(?:\w+['’] ?|\w+ )")


def bare(w):
    w = unicodedata.normalize("NFD", w.lower())
    return unicodedata.normalize("NFC", "".join(c for c in w if unicodedata.category(c) != "Mn")).strip()


def tense(tags, lang):
    if tags & SKIP or "perfect" in tags and tags - {"perfect", "indicative"} \
            or "past" in tags and tags & {"conditional", "future", "gerund"}:
        return None   # the compound tenses, written as descriptions or as rare rows
    if lang == "cim" and tags >= {"indicative", "preterite"}:
        return "perf"   # in the Cimbrian tables the preterite is the compound past
    for key, mood, need in TENSES:
        if mood in tags and need <= tags and (mood != "indicative" or not tags & {"conditional", "subjunctive"}):
            return key
        if lang == "vec" and mood == "indicative" and "indicative" not in tags and need and need <= tags \
                and not tags & {"conditional", "subjunctive", "imperative"} and len(tags & {"present", "imperfect", "future", "preterite", "past"}) == 1:
            return key   # the Venetan tables do not say indicative
    if tags & {"indicative"} and not tags & {"present", "imperfect", "future", "preterite", "past", "perfect"}:
        return "?ind"
    return None


def pronoun(form, lang):
    p = PRONOUNS.get(lang, {})
    m = re.match(r"^(.*?) \((\w+)\)$", form)
    if m and m.group(2) in p:
        return p[m.group(2)], m.group(1)
    w = form.split()
    if len(w) > 1 and w[0] in p:
        return p[w[0]], form
    if lang == "cim" and form.endswith("bar") and " " not in form:
        return 3, form
    return None, form


def table(e, lang):
    cells, nonfinite = collections.defaultdict(lambda: [[] for _ in range(6)]), {}
    loose = collections.defaultdict(list)
    for x in e.get("forms", []):
        if x.get("source") != "conjugation":
            continue
        t, f = set(x.get("tags", [])), x["form"].strip()
        if not f or t & {"table-tags", "inflection-template"} or f in "-—–" or "{{" in f or "+" in f or "?" in f:
            continue
        for nf in ("infinitive", "gerund", "auxiliary"):
            if nf in t and not t & SKIP and not t & {"past", "present"}:
                nonfinite.setdefault(nf, []).append(f)
        if "participle" in t and not t & SKIP:
            nonfinite.setdefault("ppr" if "present" in t else "pp", []).append(f)
        if t & {"infinitive", "gerund", "auxiliary", "participle"}:
            continue
        k = tense(t, lang)
        if not k:
            continue
        pers = [PERSON[p] for p in PERSON if p in t]
        num = [NUMBER[n] for n in NUMBER if n in t]
        slot, f = (pers[0] + num[0], f) if pers and num else pronoun(f, lang)
        if slot is None:
            loose[k].append((num[0] if num else None, f))
        elif f not in cells[k][slot]:
            cells[k][slot].append(f)
    for k, fs in loose.items():   # cells without a person: the next free one, in the order of the table
        for num, f in fs:
            free = [i for i in range(6) if not cells[k][i] and (num is None or i // 3 * 3 == num)
                    and not (k == "imp" and i == 0)]
            if free:
                cells[k][free[0]].append(f)
    unnamed = cells.pop("?ind", None)
    if unnamed:
        missing = [k for k in MOODS["indicative"] if k not in cells]
        if len(missing) == 1:
            cells[missing[0]] = unnamed
    for k, c in cells.items():   # the Ligurian tables tag their third person plural as the second
        if k != "imp" and not c[5] and len(c[4]) > 1:
            c[4], c[5] = c[4][:1], c[4][1:]
    for k in list(cells):
        if sum(bool(c) for c in cells[k]) < (2 if k == "imp" else 4):
            del cells[k]
    return nonfinite, {k: [c if len(c) != 1 else c[0] for c in cells[k]] for k in ORDER + ["perf"] if k in cells}



# the varieties whose Wiktionary pages of verbs are named by an Italian-like infinitive (mangiare, fare), not by the
# infinitive of their tables (mangià, fà)
NAMED_IN_ITALIAN = {"nap"}
# a verb page that only points to another: "alternative form of magnare", "alternative spelling of mangiare"
ALTERNATIVE = re.compile(r"^(?:\w+ )?(?:alternative|archaic|obsolete|dated|rare|nonstandard|eye dialect) ?(?:\w+ )?(?:form|spelling) of (\S+)")
ENDINGS = re.compile(r"(?:are|ere|ire|à|é|è|í|ì|ari|iri|ar|er|ir|ae|ai)$")


def stem(w):
    return ENDINGS.sub("", w)


def main():
    out = ROOT / "conj"
    out.mkdir(exist_ok=True)
    for lang, path in FILES.items():
        verbs, alt = collections.defaultdict(dict), {}
        for line in gzip.open(DATA / path, "rt", encoding="utf-8"):
            e = json.loads(line)
            if e.get("pos") != "verb":
                continue
            if not e.get("forms"):
                m = ALTERNATIVE.match(" ".join((e.get("senses") or [{}])[0].get("glosses") or []))
                if m:
                    alt[e["word"]] = m.group(1)
                continue
            nonfinite, tenses = table(e, lang)
            if len(tenses) < 3:
                continue
            # a verb is shown by the infinitive its table gives (the Neapolitan pages are named mangiare and give
            # mangià), and keeps the name of its page (w) for the link to Wiktionary
            inf = next((f for f in nonfinite.get("infinitive", []) if " " not in f and "(" not in f), e["word"]) \
                if lang in NAMED_IN_ITALIAN else e["word"]
            if inf in verbs[lang]:
                inf = e["word"]
            v = {"n": nonfinite, "t": tenses}
            if inf != e["word"]:
                v["w"] = e["word"]
            verbs[lang][inf] = v
        for code, vs in verbs.items():
            index = collections.defaultdict(list)
            page = {v.get("w", lemma): lemma for lemma, v in vs.items()}

            def put(f, lemma):
                for w in {f, CLITIC.sub("", f) if " " in f or "'" in f else f, re.sub(r" \(\w+\)$", "", f)}:
                    k = bare(w)
                    if k and lemma not in index[k]:
                        index[k].append(lemma)
            for lemma, v in vs.items():
                forms = [lemma, v.get("w", lemma)] + [f for fs in v["n"].values() for f in fs] + [f for c in v["t"].values() for cell in c for f in ([cell] if isinstance(cell, str) else cell)]
                for f in forms:
                    put(f, lemma)
            # an alternative form of a verb with a table (magnà, alternative of magnare, alternative of mangiare) leads to
            # that table: its own forms are those of the table with its stem (magn-) in place of the stem of the verb (mangi-)
            for a in alt:
                to, seen = alt[a], {a}
                while to in alt and to not in page and to not in seen:
                    seen.add(to)
                    to = alt[to]
                if to not in page:
                    continue
                lemma, v = page[to], vs[page[to]]
                old, new = stem(bare(to)), stem(bare(a))
                put(a, lemma)
                if not old or old == new:
                    continue
                for f in [f for fs in v["n"].values() for f in fs] + [f for c in v["t"].values() for cell in c for f in ([cell] if isinstance(cell, str) else cell)]:
                    b = bare(f)
                    if b.startswith(old):
                        put(new + b[len(old):], lemma)
            (out / f"{code}.json").write_text(json.dumps({"v": vs, "f": index}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            print(f"{code}: {len(vs)} verbs, {len(index)} forms, {(out / f'{code}.json').stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
