"""The "terms reading" sketches: the line finder works, and nothing in them can pass for real terms."""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

FOLDER = Path(__file__).resolve().parent.parent / "docs" / "directions" / "terms-reading"


def run_finder(expression):
    code = f"const F = require({json.dumps(str(FOLDER / 'finder.js'))}); console.log(JSON.stringify({expression}))"
    return json.loads(subprocess.run(["node", "-e", code], capture_output=True, text=True, check=True).stdout)


@unittest.skipUnless(shutil.which("node"), "needs node")
class Finder(unittest.TestCase):
    def test_a_line_keeps_its_clause_number(self):
        text = "5. Rules\n5.2 Be kind. You must not use any robot here.\n6.1 Nothing else."
        found = {q["id"]: q["hits"] for q in run_finder(f"F.find('nrl', {json.dumps(text)})")}
        self.assertEqual([(h["clause"], h["text"]) for h in found["program"]], [("5.2", "You must not use any robot here.")])

    def test_no_match_is_empty_not_an_answer(self):
        self.assertTrue(all(q["hits"] == [] for q in run_finder("F.find('odds', 'Hello there.')")))

    def test_highlighting_never_changes_the_text(self):
        text = "Do not store, or RESELL (ever), <b>data</b>."
        pieces = run_finder(f"F.pieces({json.dumps(text)}, ['store', 'resell'])")
        self.assertEqual("".join(p["text"] for p in pieces), text)
        self.assertEqual([p["text"] for p in pieces if p["hit"]], ["store", "RESELL"])


class Page(unittest.TestCase):
    def setUp(self):
        self.html = (FOLDER / "index.html").read_text(encoding="utf-8")

    def test_every_invented_clause_says_so(self):
        block = re.search(r"const MADE_UP = \{(.*?)\n\}", self.html, re.S).group(1)
        self.assertEqual(len(re.findall(r"\d\.\d ", block)), 6)
        self.assertEqual(len(re.findall(r"\d\.\d Example wording:", block)), 6)
        self.assertEqual(self.html.count("MADE-UP EXAMPLE."), 2)

    def test_the_page_loads_nothing_from_outside(self):
        self.assertEqual(re.findall(r'<(?:script|img|link|iframe)[^>]*(?:src|href)="([^"]+)"', self.html), ["finder.js"])
        self.assertNotRegex(self.html, r"fetch\(|XMLHttpRequest|localStorage|innerHTML|url\(")


if __name__ == "__main__":
    unittest.main()
