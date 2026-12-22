#!/usr/bin/env python3
"""Count Russian words in a corpus.

usage: python3 -I tools/corpus_words.py FILE OUT.tsv
FILE is a MediaWiki dump (.xml.bz2) or a plain text file, one document per line.
Output: form<TAB>tokens<TAB>documents<TAB>capitalised tokens (not at a sentence start).
"""
import bz2, collections, html, re, sys

TEXT = re.compile(r"<text[^>]*>(.*?)</text>", re.S)
NS = re.compile(r"<ns>(\d+)</ns>")
JUNK = re.compile(r"\{\{[^{}]*\}\}|\{\|.*?\|\}|<ref.*?(?:/>|</ref>)|<!--.*?-->|<[^>]*>|\[\[(?:Категория|Файл|File|Category|Изображение)[^\]]*\]\]|https?://\S+", re.S | re.I)
LINK = re.compile(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]")
WORD = re.compile(r"(?<![\w-])[А-Яа-яЁё]{3,}(?![\w-])")


def documents(path):
    if not path.endswith(".bz2"):
        yield from open(path, encoding="utf-8")
        return
    page = []
    with bz2.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            if "<page>" in line:
                page = []
            page.append(line)
            if "</page>" in line:
                p = "".join(page)
                ns, text = NS.search(p), TEXT.search(p)
                if ns and ns[1] == "0" and text:
                    t = html.unescape(text[1])
                    for _ in range(3):
                        t = JUNK.sub(" ", t)
                    yield LINK.sub(r"\1", t)


def main():
    src, dst = sys.argv[1:]
    n, docs, cap = collections.Counter(), collections.Counter(), collections.Counter()
    for doc in documents(src):
        seen = set()
        for m in WORD.finditer(doc.replace("\u0301", "")):
            w = m[0]
            low = w.lower()
            n[low] += 1
            seen.add(low)
            if w[0].isupper():
                before = doc[max(0, m.start() - 3):m.start()].rstrip(" «\"(")
                cap[low] += bool(before) and before[-1] not in ".!?:\n—*#="
        docs.update(seen)
    with open(dst, "w", encoding="utf-8") as f:
        for w in sorted(n):
            if n[w] > 1:
                print(w, n[w], docs[w], cap[w], sep="\t", file=f)
    print(dst, len(n), sum(n.values()))


main()
