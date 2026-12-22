#!/usr/bin/env python3
"""Ask other dictionaries whether they know every form of a stem (yes/no only, nothing is copied).

usage: python3 -I tools/crosscheck.py STEMS.tsv HUNSPELL_DICT...
STEMS.tsv: stem<TAB>flags<TAB>any other columns. Prints each line with the share of known forms
in every dictionary and the unknown forms; е and ё are treated as equal.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compare import rejected, yo_variants
from expand import Affixes


def main():
    path, *dicts = sys.argv[1:]
    aff = Affixes()
    rows = [l.rstrip("\n").split("\t") for l in open(path, encoding="utf-8") if l[0] != "#"]
    forms = [sorted(set(aff.forms(r[0], r[1]))) for r in rows]
    words = {f for x in forms for f in x}
    bad = []
    for d in dicts:
        b = rejected("hunspell", d, words)
        alt = {w: yo_variants(w) for w in b if "е" in w}
        still = rejected("hunspell", d, {v for a in alt.values() for v in a} | {"а"})
        cap = rejected("hunspell", d, {w[0].upper() + w[1:] for w in b} | {"а"})
        bad.append({w for w in b if not alt.get(w, set()) - still and w[0].upper() + w[1:] in cap})
    for r, x in zip(rows, forms):
        share = "/".join(f"{100 * sum(f not in b for f in x) // len(x)}" for b in bad)
        miss = [f for f in x if sum(f not in b for b in bad) * 2 < len(bad)]
        print(*r, share, " ".join(miss[:6]) or "-", sep="\t")


main()
