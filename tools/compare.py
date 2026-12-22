#!/usr/bin/env python3
"""Compare spelling dictionaries on one evaluation set.

usage: python3 -I tools/compare.py EVAL_DIR DICTS.tsv OUT.json [NAME...]
DICTS.tsv: name<TAB>hunspell|aspell|opencorpora<TAB>path (or aspell dictionary name).
"""
import collections, concurrent.futures, json, os, re, subprocess, sys

ENV = dict(os.environ, LANG="C.UTF-8", LC_ALL="C.UTF-8")
YO = re.compile("[её]")


def rejected(kind, path, words):
    words = sorted(words)
    if kind == "opencorpora":
        import pymorphy3  # run with the venv python for this row
        m = pymorphy3.MorphAnalyzer(lang="ru", path=path if path != "-" else None)
        d = m.dictionary.words
        # char_substitutes are not applied: exact lookup, so е/ё policy is visible
        return {w for w in words if w.lower() not in d}
    cmd = ["hunspell", "-i", "utf-8", "-d", path, "-l"] if kind == "hunspell" else \
          ["aspell", "--encoding=utf-8", "--lang=ru", "--ignore=0", "-d", path, "list"]
    r = subprocess.run(cmd, input="\n".join(words) + "\n", capture_output=True, text=True, env=ENV)
    if r.returncode or "Can't open" in r.stderr:
        raise SystemExit(f"{path}: {r.stderr}")
    return set(r.stdout.split())


def yo_variants(w):
    return {w[:i] + "ё" + w[i + 1:] for i, c in enumerate(w) if c == "е"}


def evaluate(job):
    name, kind, path, tokens, typos = job
    words = {t[2] for t in tokens} | {t[1] for t in typos} | {t[2] for t in typos} | {t[3].lower() for t in tokens if t[1] == "word"}
    yo = {t[2] for t in tokens if t[1] == "word" and "ё" in t[2]}
    wrong_yo = {v for w in yo for v in yo_variants(w.replace("ё", "е")) - {w}}
    words |= wrong_yo | {w.replace("ё", "е") for w in yo}
    bad = rejected(kind, path, words)
    fix = {w: yo_variants(w) for w in bad if "е" in w}
    fixbad = rejected(kind, path, {v for s in fix.values() for v in s} or {"а"})
    yo_only = {w for w, s in fix.items() if s - fixbad}      # known, but only spelled with ё
    res = {"name": name}
    agg = collections.defaultdict(lambda: [0, 0, 0, 0, 0])
    for genre, k, form, lemma, n in tokens:
        for g in (genre, "all"):
            a = agg[g + "/" + k]
            a[0] += n
            a[1] += 1
            if form in bad:
                a[2] += n
                a[3] += 1
                a[4] += n * (form in yo_only)
    res["coverage"] = agg
    known = [t for t in tokens if t[1] == "word" and t[3].lower() not in bad and " " not in t[3]]
    res["forms_of_known_lemmas"] = [len(known), sum(t[2] in bad and t[2] not in yo_only for t in known)]
    res["yo"] = {"words": len(yo), "yo_rejected": len(yo & bad), "ye_rejected": len({w.replace("ё", "е") for w in yo} & bad),
                 "wrong_yo": len(wrong_yo), "wrong_yo_accepted": len(wrong_yo - bad)}
    t = collections.defaultdict(lambda: [0, 0, 0])
    for s, w, r, n in typos:
        for g in (s, "all"):
            t[g][0] += 1
            t[g][1] += w not in bad
            t[g][2] += r in bad and r not in yo_only
    res["typos"] = t
    res["bad"] = sorted(bad)
    return res


def main():
    ev, dicts, out, *only = sys.argv[1:]
    tokens = [(g, k, f, l, int(n)) for g, k, f, l, n in (x.rstrip("\n").split("\t") for x in open(ev + "/tokens.tsv", encoding="utf-8"))]
    typos = [(s, w, r, int(n)) for s, w, r, n in (x.rstrip("\n").split("\t") for x in open(ev + "/typos.tsv", encoding="utf-8"))]
    jobs = [(*x.split(), tokens, typos) for x in open(dicts) if x.strip() and x[0] != "#"]
    jobs = [j for j in jobs if not only or j[0] in only]
    with concurrent.futures.ThreadPoolExecutor(4) as ex:
        results = list(ex.map(evaluate, jobs))
    json.dump(results, open(out, "w"), ensure_ascii=False)


if __name__ == "__main__":
    main()
