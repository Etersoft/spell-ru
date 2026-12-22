#!/usr/bin/env python3
"""Checks of the data and of the built Hunspell dictionaries. usage: python3 -I tests/test_dictionary.py"""
import glob, os, re, subprocess, sys, tempfile, tomllib, unicodedata, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT + "/tools")
import build_hunspell, expand

STEMS = sorted(glob.glob(ROOT + "/data/stems/*.tsv"))
TAGS = {"name", "abbr", "comp", "sci", "rare", "var", "unsure", "forbid", "nosuggest", "keepcase"}


class Data(unittest.TestCase):
    def test_format(self):
        flags = set(expand.Affixes().rules) | {"-"}
        sources = set(re.findall(r"^## `([a-z0-9-]+)`", open(ROOT + "/SOURCES.md", encoding="utf-8").read(), re.M))
        for path in STEMS:
            text = open(path, encoding="utf-8", newline="").read()
            self.assertEqual(text, unicodedata.normalize("NFC", text), path)
            self.assertTrue(text.endswith("\n") and "\r" not in text, path)
            rows = [l for l in text.split("\n")[:-1] if l[0] != "#"]
            self.assertEqual(rows, sorted(set(rows)), path + " is not sorted")
            for r in rows:
                stem, fl, tags, src = r.split("\t")
                self.assertRegex(stem, r"^[А-Яа-яЁё]+(-[А-Яа-яЁё]+)*$", path)
                self.assertTrue(fl == "-" or set(fl) <= flags and "".join(sorted(fl)) == fl, r)
                self.assertTrue(tags == "-" or set(tags.split(",")) <= TAGS, r)
                self.assertLessEqual(set(src.split(",")), sources, r)


class Hunspell(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        build_hunspell.build(cls.tmp.name)
        cls.forms = expand.expand([p for p in STEMS])
        cls.forms = {f for f, v in cls.forms.items() if any(not set(t.split(",")) & build_hunspell.SKIP for t, _ in v)}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def rejected(self, variant, words):
        r = subprocess.run(["hunspell", "-i", "utf-8", "-d", f"{self.tmp.name}/ru_RU{variant}", "-l"], input="\n".join(words) + "\n",
                           capture_output=True, text=True, env=dict(os.environ, LANG="C.UTF-8", LC_ALL="C.UTF-8"), check=True)
        return set(r.stdout.split())

    def test_every_form_is_accepted(self):
        ye = {build_hunspell.ye(f) for f in self.forms}
        self.assertEqual(self.rejected("", self.forms | ye), set())
        self.assertEqual(self.rejected("-yo", self.forms), set())
        self.assertEqual(self.rejected("-ye", ye), set())

    def test_yo_policy(self):
        self.assertEqual(self.rejected("", ["ёлка", "елка", "зелёный", "зеленый", "прочёл", "прочел"]), set())
        self.assertEqual(self.rejected("-yo", ["ёлка", "елка", "прочёл", "прочел", "всё", "все"]), {"елка", "прочел"})
        self.assertEqual(self.rejected("-ye", ["ёлка", "елка", "прочёл", "прочел"]), {"ёлка", "прочёл"})
        self.assertEqual(self.rejected("", ["елкё", "зеленыё", "старьёом"]), {"елкё", "зеленыё", "старьёом"})

    def test_typos(self):
        pairs = [l.rstrip("\n").split("\t") for l in open(ROOT + "/tests/typos.tsv", encoding="utf-8") if l[0] != "#"]
        wrong, right = {w for w, _ in pairs}, {r for _, r in pairs if r != "-"}
        self.assertEqual(wrong - self.rejected("", wrong), set(), "typos accepted")
        self.assertEqual(self.rejected("", right), set(), "right words rejected")

    def test_modern_words(self):
        good = "смартфона блогеров криптовалюту нейросетью видеосъёмки ретвитами Медведевым Шойгу МЧС офлайн хештегами"
        self.assertEqual(self.rejected("", good.split()), set())
        self.assertEqual(self.rejected("", ["путин", "мчс", "ихний"]), {"путин", "мчс", "ихний"})


if __name__ == "__main__":
    unittest.main()
