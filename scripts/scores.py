"""The chrF++ of the cards, from the results.json of train_joint.py of the model served.

    rclone cat gdrive:SicilianNMT-colab/vernacvla/joint/results.json > /tmp/results.json
    python3 scripts/scores.py /tmp/results.json

For every language token of a card (the four Ladin ones, the two Lombard ones), the score of each
direction with Italian and English on our test set, without the adapter ("zero-shot") and with it
("lora"), and the number of sentences, are written into index.html as SCORES.
"""
import json
import re
import sys
from pathlib import Path

from sources import CARD, SITE


def main():
    res = json.loads(Path(sys.argv[1]).read_text())
    html = (SITE / "index.html").read_text(encoding="utf-8")
    scores = {}
    for v in re.findall(r'<tr data-v="(\w+)"', html):
        rows = []
        for l in CARD.get(v, (v,)):
            name = l.replace("_", "&#8209;")
            for pv in ("it", "en"):
                for s, t, ls, lt in ((l, pv, name, pv), (pv, l, pv, name)):
                    k = f"test {s}->{t}"
                    if f"lora {k}" in res:
                        rows.append([f"{ls} &rarr; {lt}", round(res[f"zero-shot {k}"]["chrf++"], 1),
                                     round(res[f"lora {k}"]["chrf++"], 1), res[f"lora {k}"]["n"]])
        if rows:
            scores[v] = rows
    line = "  var SCORES = " + json.dumps(scores) + ";"
    html, k = re.subn(r"^  var SCORES = .*;$", lambda m: line, html, count=1, flags=re.M)
    assert k == 1
    (SITE / "index.html").write_text(html, encoding="utf-8")
    print({v: len(r) for v, r in scores.items()})


if __name__ == "__main__":
    main()
