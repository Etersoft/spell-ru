#!/usr/bin/env python3
"""Build the evaluation set (words and typo pairs) from downloaded corpora.

usage: python3 -I tools/evalset.py DOWNLOAD_DIR OUT_DIR
DOWNLOAD_DIR holds ud-taiga/, ud-syntagrus/ and sage/data/ (see COMPARISON.md).
Writes tokens.tsv (genre, kind, form, lemma, count) and typos.tsv (set, wrong, right, count).
The texts themselves are only used for evaluation and are never copied into the dictionary.
"""
import collections, difflib, glob, json, os, re, sys

WORD = re.compile(r"[А-Яа-яЁё]+\Z")
TOK = re.compile(r"[А-Яа-яЁё]+(?:-[А-Яа-яЁё]+)*")


def genre_of(path, genre):
    if "syntagrus" in path:
        return "journalism"
    if genre.startswith("QA-") or genre in ("social", "reviews") or "review" in genre:
        return "social"
    if genre.startswith("nonfiction"):
        return "academic"
    if genre.startswith("fiction"):
        return "fiction"
    return genre.split("-")[0] or "other"


def ud(paths):
    out = collections.Counter()
    for path in paths:
        genre = "other"
        for line in open(path, encoding="utf-8"):
            if line.startswith("# genre = "):
                genre = line[10:].strip()
            if line[:1] in "#\n":
                continue
            c = line.rstrip("\n").split("\t")
            if len(c) < 10 or not WORD.match(c[1]) or len(c[1]) < 2:
                continue
            if "Typo=Yes" in c[5] or c[3] in ("X", "PUNCT", "SYM"):
                continue
            kind = "name" if c[3] == "PROPN" else "abbr" if "Abbr=Yes" in c[5] or c[1][1:].isupper() else "word"
            form = c[1] if kind != "word" else c[1].lower()
            out[genre_of(path, genre), kind, form, c[2]] += 1
    return out


def typos(paths):
    """Aligned one-word replacements; both sides are single Cyrillic words."""
    out = collections.Counter()
    for path in paths:
        name = os.path.basename(path)[:-5]
        for rec in map(json.loads, open(path, encoding="utf-8")):
            a, b = TOK.findall(rec["source"]), TOK.findall(rec["correction"])
            for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, False).get_opcodes():
                if op != "replace" or i2 - i1 != j2 - j1:
                    continue
                for w, r in zip(a[i1:i2], b[j1:j2]):
                    w, r = w.lower(), r.lower()
                    if w.replace("ё", "е") == r.replace("ё", "е") or not WORD.match(w) or not WORD.match(r):
                        continue
                    if len(w) < 4 or difflib.SequenceMatcher(None, w, r).ratio() < 0.6:
                        continue
                    out[name, w, r] += 1
    return out


def main():
    src, dst = sys.argv[1:]
    os.makedirs(dst, exist_ok=True)
    files = sorted(glob.glob(src + "/ud-taiga/*.conllu") + glob.glob(src + "/ud-syntagrus/*.conllu"))
    for name, data in (("tokens.tsv", ud(files)), ("typos.tsv", typos(sorted(glob.glob(src + "/sage/data/*.json"))))):
        with open(os.path.join(dst, name), "w", encoding="utf-8") as f:
            for k, n in sorted(data.items()):
                print(*k, n, sep="\t", file=f)
        print(name, len(data), sum(data.values()))


if __name__ == "__main__":
    main()
