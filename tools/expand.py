#!/usr/bin/env python3
"""Expand stems with affix classes into word forms.

usage: python3 -I tools/expand.py [-o OUT.tsv] [--tags a,b] STEMS.tsv...
Output: form<TAB>tags<TAB>source, sorted by code point (the input format of spell-tools).
A stem tagged "forbid" removes this exact form from the output of the other stems.
"""
import argparse, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Affixes:
    def __init__(self, path=ROOT + "/affix/ru.aff"):
        self.rules = {}
        for line in open(path, encoding="utf-8"):
            c = line.split()
            if len(c) == 5 and c[0] == "SFX":
                strip, add = ("" if x == "0" else x for x in c[2:4])
                self.rules.setdefault(c[1], []).append((strip, add, c[4], re.compile("(?:" + c[4] + ")$").search))
        # candidate rules by the last letter: most rules need a fixed one
        self.index = {}
        for flag, rules in self.rules.items():
            for x in "абвгдеёжзийклмнопрстуфхцчшщъыьэюя":
                self.index[flag, x] = [r for r in rules if r[0][-1:] in ("", x)]

    def forms(self, stem, flags):
        yield stem
        for flag in flags if flags != "-" else "":
            for strip, add, _, match in self.index.get((flag, stem[-1].lower()), ()):
                if stem.endswith(strip) and match(stem):
                    yield (stem[:-len(strip)] if strip else stem) + add


def stems(paths):
    for path in paths:
        with open(path, encoding="utf-8") as f:
            for n, line in enumerate(f, 1):
                if line[0] == "#":
                    continue
                c = line.rstrip("\n").split("\t")
                if len(c) != 4:
                    raise SystemExit(f"{path}:{n}: expected 4 columns")
                yield c


def expand(paths, affixes=None):
    """form -> {(tags, source)}; ordinary words win over tagged ones when the builder filters."""
    affixes = affixes or Affixes()
    out, forbid = {}, set()
    for stem, flags, tags, source in stems(paths):
        if "forbid" in tags.split(","):
            forbid.add(stem)
            continue
        for f in affixes.forms(stem, flags):
            out.setdefault(f, set()).add((tags, source))
    for f in forbid:
        out.pop(f, None)
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-o", "--out")
    p.add_argument("stems", nargs="+")
    a = p.parse_args()
    rows = sorted(f"{f}\t{t}\t{s}\n" for f, v in expand(a.stems).items() for t, s in v)
    if a.out:
        os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    out = open(a.out, "w", encoding="utf-8") if a.out else sys.stdout
    out.writelines(rows)
    if a.out:
        out.close()
        print(a.out, len(rows))


if __name__ == "__main__":
    main()
