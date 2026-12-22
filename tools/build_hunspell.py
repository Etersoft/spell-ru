#!/usr/bin/env python3
"""Build Hunspell dictionaries that keep the affix classes (much smaller than a list of forms).

usage: python3 -I tools/build_hunspell.py [OUT_DIR] [--all]     (default OUT_DIR: build/hunspell)
ru_RU      both «ё» and «е» are accepted
ru_RU-yo   «ё» is required
ru_RU-ye   only «е»
Stems tagged rare, unsure or var are left out unless --all is given.
"""
import glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from expand import ROOT, Affixes, stems

SKIP = {"rare", "unsure", "var"}
ye = lambda s: s.replace("ё", "е").replace("Ё", "Е")
VARIANTS = {"": (str, ye), "-yo": (str,), "-ye": (ye,)}


def unique(seq):
    return list(dict.fromkeys(seq))


def ye_rule(r, both=False):
    """The rule for «е» spelling; with both=True negated sets keep «ё», so it cannot fire on stems with «ё»."""
    strip, add, cond = ye(r[0]), ye(r[1]), r[2]
    fix = lambda m: "[" + m[1] + "".join(unique(ye(m[2]) + ("ё" if both and m[1] and "ё" in m[2] else ""))) + "]"
    return strip, add, ye(re.sub(r"\[(\^?)(.*?)\]", fix, cond)) if not both else re.sub(r"\[(\^?)(.*?)\]|ё", lambda m: fix(m) if m[0] != "ё" else "е", cond)


def build(out, everything=False):
    os.makedirs(out, exist_ok=True)
    head = open(ROOT + "/hunspell.aff", encoding="utf-8").read()
    entries, forbid = {}, set()
    for stem, flags, tags, _ in stems(sorted(glob.glob(ROOT + "/data/stems/*.tsv"))):
        t = set(tags.split(","))
        if "forbid" in t:
            forbid.add(stem)
        elif everything or not t & SKIP:
            entries.setdefault(stem, set()).update(() if flags == "-" else flags)
    rules = {f: [r[:3] for r in rs] for f, rs in Affixes().rules.items()}
    for suffix, spellings in VARIANTS.items():
        dic = {}
        for conv in spellings:
            for s, f in entries.items():
                dic.setdefault(conv(s), set()).update(f)
        with open(f"{out}/ru_RU{suffix}.aff", "w", encoding="utf-8") as fo:
            fo.write("# Russian spelling dictionary based on the work of Alexander I. Lebedev (modified). See LICENSE.\nSET UTF-8\n" + head)
            if forbid:
                fo.write("FORBIDDENWORD !\n")
            for flag, rs in sorted(rules.items()):
                rs = unique(r2 for r in rs for r2 in ((r,) if spellings == (str,) else (ye_rule(r),) if spellings == (ye,) else (r, ye_rule(r, True))))
                fo.write(f"\nSFX {flag} Y {len(rs)}\n" + "".join(f"SFX {flag} {' '.join(x or '0' for x in r)}\n" for r in rs))
        lines = sorted([s + ("/" + "".join(sorted(f)) if f else "") for s, f in dic.items()] + [s + "/!" for s in forbid - dic.keys()])
        with open(f"{out}/ru_RU{suffix}.dic", "w", encoding="utf-8") as fo:
            fo.write(f"{len(lines)}\n" + "\n".join(lines) + "\n")
        print(f"ru_RU{suffix}: {len(lines)} stems")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--all"]
    build(args[0] if args else ROOT + "/build/hunspell", "--all" in sys.argv)
