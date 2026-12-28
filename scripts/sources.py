"""The pairs and the sources of each variety on the page, counted from the data as build.py reads it.

    python3 scripts/sources.py --data ../data --pipeline ../vernacvla

Every reader of vernacvla/sources.py is run for each variety (the Ladin, Lombard and Occitan ones
routed to their language tokens, as build.py does), and a pair is counted once if its text, pivot
and reference are equal to those of another, as build.py dedupes them. Two things are written into
index.html: the count of pairs of each row of the table of the varieties, and SRC, the largest
sources of each card (title and address from the README of the source in the data folder, licence,
pairs, joined when two folders have the same title, and the title and the licence in Italian from IT and LIC), which the card lists before the link to the whole list in sources.py; the rows go from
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

# the titles of the sources that describe them in English, and the licences in words, in Italian too
IT = {
    "A Bìbbia, Corsican translation of Christian Dubois":
        "A Bìbbia, traduzione corsa di Christian Dubois",
    "ADECEC, French-Corsican lexicons":
        "ADECEC, lessici francese-corso",
    "ARLeF press releases and news in Friulian and Italian":
        "ARLeF, comunicati e notizie in friulano e in italiano",
    "AThEME Verona-Trento Corpus, transcriptions of the syntactic questionnaire":
        "AThEME Verona-Trento Corpus, trascrizioni del questionario sintattico",
    "Baudelaire, Les Fleurs du mal, in Piedmontese":
        "Baudelaire, Les Fleurs du mal, in piemontese",
    "Bersntoler Kulturinstitut / Istituto Culturale Mòcheno, site pages":
        "Bersntoler Kulturinstitut / Istituto Culturale Mòcheno, pagine del sito",
    "Bonaffini, trilingual books":
        "Bonaffini, libri trilingui",
    "Bóartpuuch dar zimbrischen zungen von Siban Komäun, examples and locutions":
        "Bóartpuuch dar zimbrischen zungen von Siban Komäun, esempi e locuzioni",
    "Canzoni contro la guerra / Antiwar Songs, Sicilian and Sardinian songs with their translations":
        "Canzoni contro la guerra, canzoni siciliane e sarde con le loro traduzioni",
    "Canzoni contro la guerra / Antiwar Songs, songs of Apulia, the Salento and Calabria and in Griko with their translations":
        "Canzoni contro la guerra, canzoni della Puglia, del Salento e della Calabria e in griko con le loro traduzioni",
    "Canzoni contro la guerra / Antiwar Songs, songs of Campania, Abruzzo, Molise and Basilicata with their translations":
        "Canzoni contro la guerra, canzoni di Campania, Abruzzo, Molise e Basilicata con le loro traduzioni",
    "Canzoni contro la guerra / Antiwar Songs, songs of Emilia-Romagna, Lazio, Tuscany, the Marche, Umbria and Corsica with their translations":
        "Canzoni contro la guerra, canzoni di Emilia-Romagna, Lazio, Toscana, Marche, Umbria e Corsica con le loro traduzioni",
    "Canzoni contro la guerra / Antiwar Songs, songs of Piedmont, Liguria, Lombardy and the Occitan and Francoprovençal valleys with their translations":
        "Canzoni contro la guerra, canzoni del Piemonte, della Liguria, della Lombardia e delle valli occitane e francoprovenzali con le loro traduzioni",
    "CoDET, the ASIt sentences of the University of Padova":
        "CoDET, le frasi dell’ASIt dell’Università di Padova",
    "Comun general de Fascia, site contents in Fascian Ladin and Italian":
        "Comun general de Fascia, contenuti del sito in ladino fassano e in italiano",
    "Comunità Montana del Pinerolese, bilingual booklets":
        "Comunità Montana del Pinerolese, opuscoli bilingui",
    "De Franchi, Molière in Genoese":
        "De Franchi, Molière in genovese",
    "Dialettando.com, poems and tales of Apulia and Calabria":
        "Dialettando.com, poesie e racconti di Puglia e Calabria",
    "Dialettando.com, poems and tales of Campania, Abruzzo, Molise and Basilicata":
        "Dialettando.com, poesie e racconti di Campania, Abruzzo, Molise e Basilicata",
    "Dialettando.com, poems and tales of the Centre and of Corsica":
        "Dialettando.com, poesie e racconti del Centro e della Corsica",
    "Dialettando.com, regional proverbs":
        "Dialettando.com, proverbi regionali",
    "Dizionario Giaglionese, phrases and proverbs":
        "Dizionario Giaglionese, frasi e proverbi",
    "Dieli, Sicilian vocabulary and proverbs":
        "Dieli, vocabolario e proverbi siciliani",
    "Espaci Occitan, bilingual site":
        "Espaci Occitan, sito bilingue",
    "Barba Zachi, vocabulary \"A moda at Punt\"":
        "Barba Zachi, vocabolario \"A moda at Punt\"",
    "FineTranslations, Francoprovençal":
        "FineTranslations, parte francoprovenzale",
    "FineTranslations, Apulian, Salentine and Calabrian pages of the nap_Latn and scn_Latn subsets, with the synthetic English":
        "FineTranslations, pagine pugliesi, salentine e calabresi delle parti nap_Latn e scn_Latn, con l’inglese sintetico",
    "FineTranslations, Neapolitan subset":
        "FineTranslations, parte napoletana",
    "FineTranslations, Sardinian subset":
        "FineTranslations, parte sarda",
    "FineTranslations, Sicilian subset":
        "FineTranslations, parte siciliana",
    "Fondazione Terra d'Otranto, Salentine proverbs and phrases with their Italian":
        "Fondazione Terra d’Otranto, proverbi e modi di dire salentini con il loro italiano",
    "Franco Artese, Calabrian proverbs and songs of Crucoli with the Italian":
        "Franco Artese, proverbi e canti calabresi di Crucoli con l’italiano",
    "Friulian Bible 1997":
        "Bibbia friulana 1997",
    "GotQuestions.org, Neapolitan pages with their Italian and English versions":
        "GotQuestions.org, pagine napoletane con le loro versioni italiana e inglese",
    "Griko-Italian narrative corpus":
        "Corpus narrativo griko-italiano",
    "LFSAG, Griko of Calimera answering the ALI questionnaire":
        "LFSAG, il griko di Calimera nelle risposte al questionario dell’ALI",
    "LFSAG, Griko proverbs of Calimera and Sternatia":
        "LFSAG, proverbi grichi di Calimera e Sternatia",
    "LFSAG, Salentine answers to the questionnaire of the Carta dei Dialetti Italiani":
        "LFSAG, risposte salentine al questionario della Carta dei Dialetti Italiani",
    "La Bibia piemontèisa, aligned by verse with the Riveduta":
        "La Bibia piemontèisa, allineata per versetti con la Riveduta",
    "Manuale di conversazione, Sardinian dialogues with their Italian translation":
        "Manuale di conversazione, dialoghi sardi con la loro traduzione italiana",
    "MediaWiki and translatewiki messages in Tarantino":
        "Messaggi di MediaWiki e translatewiki in tarantino",
    "MediaWiki interface messages":
        "Messaggi dell’interfaccia di MediaWiki",
    "Micurá de Rü dictionaries, Gherdëina":
        "Dizionari del Micurá de Rü, Gherdëina",
    "Micurá de Rü dictionaries, Val Badia":
        "Dizionari del Micurá de Rü, Val Badia",
    "Minecraft translations":
        "Traduzioni di Minecraft",
    "Motorola Mobility Ladin localization":
        "Localizzazione ladina di Motorola Mobility",
    "Mozilla Pontoon translation memory":
        "Memoria di traduzione di Mozilla Pontoon",
    "Mozilla Pontoon translation memory, Friulian":
        "Memoria di traduzione di Mozilla Pontoon, friulano",
    "MediaWiki messages in Francoprovençal":
        "Messaggi di MediaWiki in francoprovenzale",
    "Napule de canzone, Neapolitan songs with English and Italian translations":
        "Napule de canzone, canzoni napoletane con le traduzioni in inglese e in italiano",
    "Nostou patouà, proverbs and sayings of the upper Val Sangone":
        "Nostou patouà, proverbi e detti dell’alta Val Sangone",
    "PacìMT, Kimi translations":
        "PacìMT, traduzioni di Kimi",
    "PatoisVdA, Francoprovençal":
        "PatoisVdA, francoprovenzale",
    "Piedmontese Wiktionary in the Wikimedia Incubator":
        "Wikizionario piemontese nel Wikimedia Incubator",
    "Poeti del Parco e-books":
        "Poeti del Parco, e-book",
    "Poeti del Parco, dialect poems of Campania, Abruzzo and Basilicata with the poet's Italian":
        "Poeti del Parco, poesie dialettali di Campania, Abruzzo e Basilicata con l’italiano del poeta",
    "Ponzio, Qohélet in the Salentine of San Pietro Vernotico":
        "Ponzio, il Qohélet nel salentino di San Pietro Vernotico",
    "Proverbs of Altamura Ieri":
        "Proverbi di Altamura Ieri",
    "Proverbs of Altamura, Vito Barone":
        "Proverbi di Altamura, Vito Barone",
    "Provincia di Trento press releases in Cimbrian":
        "Comunicati della Provincia di Trento in cimbro",
    "Provincia di Trento press releases in Mòcheno":
        "Comunicati della Provincia di Trento in mòcheno",
    "Stalder 1819, Prodigal Son in the Lombard dialects of Ticino and Bregaglia":
        "Stalder 1819, il figliol prodigo nei dialetti lombardi del Ticino e della Bregaglia",
    "Ubuntu interface strings in Francoprovençal and Piedmontese":
        "Ubuntu, stringhe dell’interfaccia in francoprovenzale e piemontese",
    "Verses of traditional Neapolitan songs with the Italian translation of napoligrafia.it, from efederici/mt_nap_it":
        "Versi di canzoni napoletane tradizionali con la traduzione italiana di napoligrafia.it, da efederici/mt_nap_it",
    "Weblate and Pontoon interface strings":
        "Testi delle interfacce di Weblate e Pontoon",
    "Wikibooks, courses of Neapolitan and of the dialect of Pizzone":
        "Wikibooks, corsi di napoletano e del dialetto di Pizzone",
    "Wikiquote, regional proverbs":
        "Wikiquote, proverbi regionali",
    "Wikiquote, sayings of Apulia and Calabria":
        "Wikiquote, detti di Puglia e Calabria",
    "Wiktionary translation tables, Corsican":
        "Wiktionary, tabelle delle traduzioni, corso",
    "Wiktionary translation tables, Emilian and Romagnol":
        "Wiktionary, tabelle delle traduzioni, emiliano e romagnolo",
    "Wiktionary translation tables, Neapolitan":
        "Wiktionary, tabelle delle traduzioni, napoletano",
    "Wiktionary usage examples, Cimbrian":
        "Wiktionary, esempi d’uso in cimbro",
    "Wiktionary, Emilian and Romagnol headwords with their glosses":
        "Wiktionary, lemmi emiliani e romagnoli con le loro glosse",
    "Zimbarbort, Cimbrian":
        "Zimbarbort, cimbro",
    "it.wikipedia, examples and quotations in Venetian, Friulian, Ladin, Cimbrian and Mòcheno":
        "it.wikipedia, esempi e citazioni in veneto, friulano, ladino, cimbro e mòcheno",
    "it.wikiquote, Neapolitan quotations with the Italian of the footnotes":
        "it.wikiquote, citazioni napoletane con l’italiano delle note",
    "pms-wiki-mined, from Wikipedia":
        "pms-wiki-mined, da Wikipedia",
}
LIC = {
    "research use only, not redistributed": ("research use only", "solo per la ricerca"),
    "public domain": ("public domain", "pubblico dominio"),
    "free software licenses": ("free software licenses", "licenze libere"),
    "permission of the author": ("permission of the author", "permesso dell’autore"),
    "permission of the authors": ("permission of the authors", "permesso degli autori"),
    "permission of the holder": ("permission of the holder", "permesso del titolare"),
}


def both(title, url, lic, n, total):
    """A row of SRC: [title, address, licence, pairs, sources of the variety, Italian title, Italian licence]."""
    en, it = LIC.get(lic, (lic, lic))
    return [title, url, en, n, total, IT.get(title, title), it]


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
    n = lambda r: int(re.sub(r"\D", "", re.search(r"</td><td>([\d,\u202f]+)</td>", r).group(1)))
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
        src[v] = [both(title, url, lic, n, len(by)) for (title, url, lic), n in by.most_common(TOP)]
        print(f"{v}: {pairs[v]} pairs, {len(by)} sources", flush=True)

    for v, n in pairs.items():
        html, k = re.subn(rf'(<tr data-v="{v}"[^>]*><td>.*?</td><td>)[\d,\u202f]+(</td>)', lambda m: m.group(1) + f"{n:,}".replace(",", "\u202f") + m.group(2), html, count=1)
        assert k == 1, v
    html = order(html)
    line = "  var SRC = " + json.dumps(src, ensure_ascii=False) + ";"
    html, k = re.subn(r"^  var SRC = .*;$", lambda m: line, html, count=1, flags=re.M)
    assert k == 1, "SRC"
    (SITE / "index.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    main()
