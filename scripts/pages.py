"""One page per variety (siciliano.html, napoletano.html, ...), made from index.html, so that a search
such as "traduttore siciliano" finds a page about that variety: its own title, description, heading
and card for the social networks, the name of the variety over the name of the site, the translator set
from the variety into Italian (or English), and the sitemap that lists them.

    python3 scripts/pages.py

The pages are copies of index.html with a few lines changed; they are made again whenever index.html
or come-si-dice/csd.js changes (the i18n Action runs this script), and never edited by hand. The address
of csd.js in index.html carries the start of its hash, written here too.
"""
import hashlib
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://vernacvla-italiae.github.io/"
# file name, code, Italian name with its preposition (dal/dall'), English name, what else people call it
PAGES = [("siciliano", "scn", "siciliano", "dal siciliano", "Sicilian", ""),
         ("napoletano", "nap", "napoletano", "dal napoletano", "Neapolitan", ""),
         ("veneto", "vec", "veneto", "dal veneto", "Venetian", "veneziano"),
         ("sardo", "srd", "sardo", "dal sardo", "Sardinian", ""),
         ("lombardo", "lmo", "lombardo", "dal lombardo", "Lombard", "milanese"),
         ("ligure", "lij", "ligure", "dal ligure", "Ligurian", "genovese"),
         ("piemontese", "pms", "piemontese", "dal piemontese", "Piedmontese", ""),
         ("friulano", "fur", "friulano", "dal friulano", "Friulian", "furlan"),
         ("emiliano-romagnolo", "eml", "emiliano-romagnolo", "dall'emiliano-romagnolo", "Emilian-Romagnol", "bolognese"),
         ("ladino", "lld", "ladino", "dal ladino", "Ladin", "badiotto"),
         ("pugliese", "apu", "pugliese", "dal pugliese", "Apulian", "barese"),
         ("salentino", "sal", "salentino", "dal salentino", "Salentino", ""),
         ("calabrese", "cal", "calabrese", "dal calabrese", "Calabrian", ""),
         ("lucano", "luc", "lucano", "dal lucano", "Lucanian", "potentino"),
         ("abruzzese", "abr", "abruzzese", "dall'abruzzese", "Abruzzese", ""),
         ("molisano", "mol", "molisano", "dal molisano", "Molisan", ""),
         ("dialetti-mediani", "cit", "dei dialetti mediani", "dai dialetti mediani", "Central Italian dialects", ""),
         ("corso", "cos", "corso", "dal corso", "Corsican", ""),
         ("grico", "grk", "grico", "dal grico", "Griko", "griko salentino"),
         ("occitano", "oci_alp", "occitano", "dall'occitano", "Occitan", "delle valli del Piemonte"),
         ("cimbro", "cim", "cimbro", "dal cimbro", "Cimbrian", ""),
         ("mocheno", "mhn", "mòcheno", "dal mòcheno", "Mòcheno", ""),
         ("altamurano", "alt", "altamurano", "dall'altamurano", "Altamurano", "")]


def sub(pattern, new, text):
    out, n = re.subn(pattern, new if callable(new) else lambda _: new, text, count=1, flags=re.S)
    assert n == 1, pattern
    return out


def page(index, slug, code, name, dal, en, other):
    url = SITE + slug
    also = f" ({other})" if other else ""
    # "Traduttore siciliano–italiano", "Traduttore dialetti mediani–italiano"
    title = f"Traduttore {name.removeprefix('dei ')}–italiano online e gratuito · Vernacvla Italiæ"
    has_dict = (ROOT / "dict" / code).is_dir()
    conj = f"'{code}'" in re.search(r"var CONJ = \{\}, CONJS = \[(.*?)\]", index).group(1)
    desc = (f"Traduttore automatico gratuito {dal}{also} all’italiano e all’inglese, e viceversa"
            + (", con il dizionario delle parole e le loro fonti." if has_dict else ".")).replace("'", "’")
    words = (" Cliccando una parola della traduzione si apre il dizionario, con la fonte di ogni voce"
             + (", e per i verbi la coniugazione." if conj else ".") if has_dict else "")
    words_en = (" A click on a word of the translation opens the dictionary, with the source of each entry"
                + (", and the conjugation of the verbs." if conj else ".") if has_dict else "")
    ld = {"@context": "https://schema.org", "@type": "WebApplication", "name": f"Traduttore {name} · Vernacvla Italiæ",
          "url": url, "applicationCategory": "UtilitiesApplication", "operatingSystem": "Any", "inLanguage": ["it", "en"],
          "description": desc, "isAccessibleForFree": True, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"}}
    p = sub(r"<title>.*?</title>", f"<title>{html.escape(title)}</title>", index)
    p = sub(r'<meta name="description" content="[^"]*">',
            f'<meta name="description" content="{html.escape(desc)}">\n<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>', p)
    # the address and the card of the page when it is shared (Open Graph, read by the other social networks too)
    p = sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url}">', p)
    p = sub(r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{html.escape(title)}">', p)
    p = sub(r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{html.escape(desc)}">', p)
    p = sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url}">', p)
    # the name of the variety over the name of the site
    p = sub(r'<p class="eyebrow">.*?</p>', f'<p class="eyebrow"><span data-l="en">{en}</span><span data-l="it" lang="it">{name.replace("dei ", "")}</span></p>', p)
    p = sub(r'<h2><span data-l="en">Translate</span><span data-l="it" lang="it">Traduci</span></h2>',
            f'<h2><span data-l="en">{en} translator</span><span data-l="it" lang="it">Traduttore {name}</span></h2>', p)
    intro = (f'<p class="pintro" data-l="en">Free machine translation from {en} into Italian and English, and back.{words_en}</p>\n'
             f'<p class="pintro" data-l="it" lang="it">Traduttore automatico gratuito {dal}{also} all’italiano e all’inglese, '
             f'e viceversa.{words}</p>\n').replace("dall'", "dall’")
    # under the translator, so that on a phone the first screen shows the text to translate
    p = sub(r'<section id="translate" class="translate">.*?<div class="recent col" id="trecent" hidden></div>\n', lambda m: m.group(0) + intro, p)
    p = sub(r"<script>\n", f"<script>\n  var PRESET = '{code}';   // made by scripts/pages.py: the translator starts from this variety\n", p)
    return p


def main():
    index = (ROOT / "index.html").read_text(encoding="utf-8")
    # the pages for the script of index.html, which moves the address to the page of the variety on screen
    pages = {code.split("_")[0]: [slug, name, en] for slug, code, name, dal, en, other in PAGES}
    index = sub(r"  var PAGES = \{.*?\};   // pages: written by scripts/pages.py",
                "  var PAGES = " + json.dumps(pages, ensure_ascii=False) + ";   // pages: written by scripts/pages.py", index)
    # the address of the code of How to say it carries the start of its hash, so that a new version is a new address
    v = hashlib.sha1((ROOT / "come-si-dice" / "csd.js").read_bytes()).hexdigest()[:10]
    index = sub(r"B \+ 'csd\.js\?v=\w+'", f"B + 'csd.js?v={v}'", index)
    (ROOT / "index.html").write_text(index, encoding="utf-8")
    for slug, *rest in PAGES:
        (ROOT / f"{slug}.html").write_text(page(index, slug, *rest), encoding="utf-8")
    urls = [SITE] + [SITE + slug for slug, *_ in PAGES]
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                                      '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
                                      "".join(f"  <url><loc>{u}</loc></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")
    print(len(PAGES), "pages")


if __name__ == "__main__":
    main()
