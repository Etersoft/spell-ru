#!/usr/bin/env python3
"""Import A. Lebedev's rus-ispell sources, keeping the affix classes.

usage: python3 -I tools/import_lebedev.py RUS_ISPELL_DIR ADDITION_WORDS
Writes affix/ru.aff (Hunspell SFX blocks, spelling with ё) and data/stems/*.tsv.
This was run once; after the import data/stems/ is edited by hand.
"""
import os, re, sys

FILES = {"base": "-", "abbrev": "abbr", "computer": "comp", "for_name": "-", "geography": "-", "science": "sci", "rare": "rare"}
RULE = re.compile(r"\s*(.*?)\s*>\s*(?:-([А-ЯЁ]+),)?\s*([А-ЯЁ]+|-)\s*(?:#.*)?$")


def affixes(path):
    flags, cur = {}, None
    for line in open(path, encoding="koi8-r"):
        if line.startswith("#e"):
            continue
        if line.startswith("#y"):
            line = line[2:]
        if line.startswith("flag"):
            cur = flags.setdefault(re.match(r"flag \*(\w):", line)[1], [])
        elif cur is not None and ">" in line and not line.startswith("#"):
            m = RULE.match(line)
            if not m:
                raise SystemExit("cannot parse: " + line)
            cond, strip, add = m[1].replace(" ", "").lower(), (m[2] or "").lower(), m[3].lower()
            cur.append((strip or "0", "0" if add == "-" else add, cond or "."))
    return flags


def tags(word, default):
    t = set() if default == "-" else {default}
    if word[0].isupper():
        t.add("abbr" if len(word) > 1 and word[1].isupper() else "name")
    return ",".join(sorted(t)) or "-"


def write(name, rows):
    with open(f"data/stems/{name}.tsv", "w", encoding="utf-8") as f:
        f.write("# stem\tflags\ttags\tsource\n")
        for r in sorted(set(rows)):
            f.write("\t".join(r) + "\n")
    print(name, len(set(rows)))


def main():
    src, addition = sys.argv[1:]
    os.makedirs("affix", exist_ok=True)
    os.makedirs("data/stems", exist_ok=True)
    with open("affix/ru.aff", "w", encoding="utf-8") as f:
        f.write("# Affix classes of the Russian dictionary by Alexander I. Lebedev, version 0.99g5.\n"
                "# Converted from russian.aff.koi (ispell); spelling with ё. License: see LICENSE.\n")
        for flag, rules in sorted(affixes(src + "/russian.aff.koi").items()):
            f.write(f"\nSFX {flag} N {len(rules)}\n")
            for r in rules:
                f.write(f"SFX {flag} {' '.join(r)}\n")
    for name, tag in FILES.items():
        rows = []
        for line in open(f"{src}/{name}.koi", encoding="koi8-r"):
            line = line.strip()
            if line and line[0] != "#":
                w, _, fl = line.partition("/")
                rows.append((w, "".join(sorted(fl)) or "-", tags(w, tag), "lebedev"))
        write(name, rows)
    rows = []
    for line in open(addition, encoding="utf-8"):
        line = line.strip()
        if line and line[0] != "#":
            w, _, fl = line.partition("/")
            rows.append((w, "".join(sorted(fl)) or "-", tags(w, "-"), "alt-addition"))
    write("alt-addition", rows)


main()
