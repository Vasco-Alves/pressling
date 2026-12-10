"""Discogs credits an anonymous record to Unknown Artist, a compilation to Various and a record with no artist to No Artist: no one in particular. So the
genre one such song has in your library says nothing about the next. Blue Man Records' Mobular, a white label of 1996 whose record lists Abstract, Techno,
Minimal and Acid alike, went in as Acid with no question, because another anonymous record in the library (Vogelspeed 01) is Acid."""
import csv
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _no_real_settings  # noqa: E402,E702,F401  first of all: keeps the tests away from your own settings, music and token
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from pressling import resolve, tagwriter  # noqa: E402

STYLES = ["Abstract", "Techno", "Minimal", "Acid"]  # Blue Man Records BM1, its one pressing


def genre_of(artist, history):
    return resolve.pick_genre([dict(style=STYLES)], dict(styles=STYLES), artist, history)


class NobodyInParticular(unittest.TestCase):
    def test_an_anonymous_record_asks_about_its_genre(self):
        genre, options, toss, why, tied = genre_of("Unknown Artist", {resolve.norm("Unknown Artist"): "Acid"})
        self.assertEqual((toss, tied), (True, STYLES), "another anonymous record being Acid says nothing about this one")
        self.assertEqual(options, STYLES)

    def test_so_do_a_compilation_and_a_record_of_no_artist(self):
        for name in ("Various", "No Artist", "UNKNOWN ARTIST"):
            self.assertTrue(genre_of(name, {resolve.norm(name): "Acid"})[2], name)

    def test_an_artist_still_goes_by_the_genre_your_library_gives_them(self):
        self.assertEqual(genre_of("Blue Man", {resolve.norm("Blue Man"): "Acid"})[:3], ("Acid", STYLES, False))
        self.assertEqual(genre_of("Unknown Artists", {resolve.norm("Unknown Artists"): "Acid"})[0], "Acid", "a name only like one of Discogs's")

    def test_a_run_learns_no_genre_for_nobody(self):
        history = {}
        resolve.remember(history, "Unknown Artist", "Acid")
        resolve.remember(history, "Various", "Trance")
        resolve.remember(history, "Kai Tracid", "Acid")
        self.assertEqual(history, {resolve.norm("Kai Tracid"): "Acid"})


class FromTheLog(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.log = os.path.join(self.tmp, "log.csv")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_your_library_gives_nobody_a_genre(self):
        rows = [dict(status="ok", src="1", artist="Unknown Artist", title="Vogelspeed 01 B", genre="Acid"),
                dict(status="ok", src="2", artist="Various", title="Track", genre="Trance"),
                dict(status="ok", src="3", artist="Kai Tracid", title="Destructions", genre="Acid")]
        with open(self.log, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=tagwriter.LOG_FIELDS, restval="")
            writer.writeheader()
            writer.writerows(rows)
        for settled_only in (False, True):
            self.assertEqual(resolve.load_history(self.log, settled_only=settled_only), {resolve.norm("Kai Tracid"): "Acid"})


if __name__ == "__main__":
    unittest.main()
