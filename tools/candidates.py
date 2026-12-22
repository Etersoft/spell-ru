#!/usr/bin/env python3
"""Find frequent corpus words missing from the dictionary and guess stem + affix class.

usage: python3 -I tools/candidates.py OUT.tsv FREQ.tsv...
Output: stem, flags, tokens, sources, documents, attested forms / forms of the class, capital share, examples.
This is only a list for manual selection; nothing is added to the dictionary automatically.
"""
import collections, glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from expand import Affixes, ROOT, expand

# class sets that make a complete paradigm, most common first
CLASSES = ["A", "AS", "AZ", "K", "J", "I", "H", "N", "F", "O", "G",
           "BLMP", "BLMR", "BLRW", "BLPW", "LQTU", "LRTU", "LMP", "LRW", "LPD"]
MIN_TOKENS = int(os.environ.get("MIN_TOKENS", 8))
MIN_DOCS = int(os.environ.get("MIN_DOCS", 5))
ye = str.maketrans("ёЁ", "еЕ")


def main():
    out, *freqs = sys.argv[1:]
    aff = Affixes()
    known = {f.lower().translate(ye) for f in expand(sorted(glob.glob(ROOT + "/data/stems/*.tsv")), aff)}
    n, docs, cap, src = (collections.Counter() for _ in range(4))
    for path in freqs:
        for line in open(path, encoding="utf-8"):
            w, a, b, c = line.rstrip("\n").split("\t")
            if w.translate(ye) in known:
                continue
            n[w] += int(a); docs[w] += int(b); cap[w] += int(c); src[w] += 1
    unknown = {w for w in n if n[w] > 1}
    # reverse application of the rules
    back = collections.defaultdict(list)
    for flag, rules in aff.rules.items():
        for strip, add, _, match in rules:
            back[add[-3:]].append((flag, strip, add, match))
    hyp = collections.defaultdict(set)
    for f in unknown:
        hyp[f].add("")
        for k in (f[-3:], f[-2:], f[-1:], ""):
            for flag, strip, add, match in back.get(k, ()):
                if len(add) == len(k) or len(k) == 3:
                    if f.endswith(add):
                        s = (f[:-len(add)] if add else f) + strip
                        if len(s) > 3 and match(s):
                            hyp[s].add(flag)
    cands = []
    for s, fl in hyp.items():
        best = None
        for cl in CLASSES:
            if not fl & set(cl):
                continue
            forms = set(aff.forms(s, cl))
            if len(forms) < len(cl) + 1:
                continue
            hit = {f for f in forms if f in unknown}
            if len(hit) < 2 + (s not in unknown):
                continue
            # covering more tokens is better; unattested forms count against a class
            score = (len(hit) - 0.25 * (len(forms) - len(hit)) + 2 * (s in unknown) - 3 * (s.endswith("ой") + s.endswith(("ые", "ие", "ов", "ин"))), -len(forms))
            if best is None or score > best[0]:
                best = (score, cl, hit, len(forms))
        if best:
            cands.append((sum(n[f] for f in best[2]), s, best))
    # greedy: the best explanation first, every form is explained once
    cands.sort(key=lambda c: (-c[2][0][0], -c[0], c[1]))
    used, rows = set(), []
    for _, s, (score, cl, hit, total) in cands:
        fresh = hit - used
        if len(fresh) < max(1, len(hit) / 2):
            continue
        used |= hit
        rows.append((s, cl, hit, total))
    for w in unknown - used:
        rows.append((w, "-", {w}, 1))
    with open(out, "w", encoding="utf-8") as fo:
        for s, cl, hit, total in sorted(rows, key=lambda r: (-sum(n[f] for f in r[2]), r[0])):
            t, d = sum(n[f] for f in hit), sum(docs[f] for f in hit)
            if t < MIN_TOKENS or d < MIN_DOCS:
                continue
            ex = sorted(hit, key=lambda f: -n[f])[:4]
            print(s, cl, t, max(src[f] for f in hit), d, f"{len(hit)}/{total}", f"{sum(cap[f] for f in hit) / t:.2f}", " ".join(ex), sep="\t", file=fo)
    print(out, len(rows))


if __name__ == "__main__":
    main()
