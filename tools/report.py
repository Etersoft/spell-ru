#!/usr/bin/env python3
"""Print Markdown tables from the output of compare.py. usage: python3 -I tools/report.py OUT.json..."""
import json, sys

R = [r for f in sys.argv[1:] for r in json.load(open(f))]
pct = lambda a, b: f"{100 * a / b:.2f}" if b else "-"


def table(head, rows):
    print("|", " | ".join(head), "|\n|" + "---|" * len(head))
    for r in rows:
        print("|", " | ".join(map(str, r)), "|")
    print()


genres = [k[:-5] for k in R[0]["coverage"] if k.endswith("/word") and R[0]["coverage"][k][0] > 5000]
print("False alarms on ordinary words, % of tokens (spelled exactly as in the text)\n")
table(["dictionary"] + genres, [[r["name"]] + [pct(r["coverage"][g + "/word"][2], r["coverage"][g + "/word"][0]) for g in genres] for r in R])
print("The same, not counting words the dictionary knows only with ё\n")
table(["dictionary"] + genres, [[r["name"]] + [pct(r["coverage"][g + "/word"][2] - r["coverage"][g + "/word"][4], r["coverage"][g + "/word"][0]) for g in genres] for r in R])
print("Other checks\n")
table(["dictionary", "names rejected, % tokens", "abbr. rejected, % tokens", "typos accepted, %", "right words rejected, %", "forms missing for known lemmas, %",
       "ё form rejected, %", "е form rejected, %", "wrong ё accepted, %"],
      [[r["name"], pct(r["coverage"]["all/name"][2], r["coverage"]["all/name"][0]), pct(r["coverage"]["all/abbr"][2], r["coverage"]["all/abbr"][0]),
        pct(r["typos"]["all"][1], r["typos"]["all"][0]), pct(r["typos"]["all"][2], r["typos"]["all"][0]), pct(*r["forms_of_known_lemmas"][::-1]),
        pct(r["yo"]["yo_rejected"], r["yo"]["words"]), pct(r["yo"]["ye_rejected"], r["yo"]["words"]), pct(r["yo"]["wrong_yo_accepted"], r["yo"]["wrong_yo"])] for r in R])
