"""The Songs page's Sort menu: every order in one place (newest in your library, last played, most played, and the columns' own), also in covers view
and on a phone, where some columns aren't shown. Standard library only, and node when it's there:

    python -m unittest discover -s tests
"""
import json
import os
import re
import shutil
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _no_real_settings  # noqa: E402,E702,F401  first of all: keeps the tests away from your own settings, music and token

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "pressling", "web")


def read(name):
    with open(os.path.join(WEB, name), encoding="utf-8") as f:
        return f.read()


def body_of(app, head):
    start = app.index(head)
    return app[start:app.index("\n}\n", start) + 3]


HARNESS = r"""
%(helpers)s
%(comparator)s
const songs = [
  { id: "a", artist: "B", title: "Old", added: "2026-11-01T10:00:00", played: "2026-11-20T08:00:00", plays: 3 },
  { id: "b", artist: "A", title: "Newest", added: "2026-12-02T18:00:00", played: "", plays: 0 },
  { id: "c", artist: "C", title: "Middle", added: "2026-11-30T19:15:00", played: "2026-12-01T22:00:00", plays: 7 },
  { id: "d", artist: "D", title: "No date", added: "", plays: 1 },
];
const order = (key, dir) => [...songs].sort(comparator({ key, dir })).map((s) => s.id);
console.log(JSON.stringify({
  words: SORT_CHOICES.map(([key, dir]) => sortWords({ key, dir })),
  every: Object.keys(SORT_WORDS).map((key) => [sortWords({ key, dir: 1 }), sortWords({ key, dir: -1 })]),
  added: order("added", -1), played: order("played", -1), plays: order("plays", -1), artist: order("artist", 1),
}));
"""


@unittest.skipUnless(shutil.which("node"), "needs node to run the page's own code")
class TheOrders(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app = read("app.js")
        helpers = "\n".join(re.search(rf"^const {name} = .*$", app, re.M).group(0) for name in ("fold", "songName", "SORT_WORDS", "SORT_CHOICES", "sortWords"))
        run = subprocess.run(["node", "-e", HARNESS % dict(helpers=helpers, comparator=body_of(app, "\nfunction comparator("))], capture_output=True, text=True, encoding="utf-8", timeout=60)
        if run.returncode:
            raise AssertionError(run.stderr)
        cls.out = json.loads(run.stdout)

    def test_the_menu_has_newest_in_your_library_and_the_rest(self):
        self.assertEqual(self.out["words"][:4], ["Artist, A to Z", "Newest in your library", "Last played", "Most played"])
        self.assertIn("Year, newest first", self.out["words"])
        self.assertEqual(len(set(self.out["words"])), len(self.out["words"]), "no two choices say the same")

    def test_every_order_has_words_both_ways(self):
        for up, down in self.out["every"]:
            self.assertTrue(up and down and up != down, (up, down))

    def test_newest_in_your_library_comes_first_and_a_song_with_no_date_last(self):
        self.assertEqual(self.out["added"], ["b", "c", "a", "d"])

    def test_last_played_and_most_played(self):
        self.assertEqual(self.out["played"][:2], ["c", "a"], "never played: after the ones that were")
        self.assertEqual(self.out["plays"], ["c", "a", "d", "b"])

    def test_artist_a_to_z(self):
        self.assertEqual(self.out["artist"], ["b", "a", "c", "d"])


class TheMenu(unittest.TestCase):
    def setUp(self):
        self.songs = body_of(read("app.js"), "\nfunction pageSongs(")

    def test_it_sits_with_the_filters_and_follows_the_order_in_use(self):
        self.assertIn('el("select", { "aria-label": "Sort"', self.songs)
        self.assertIn("sorter, toggle),", self.songs, "beside the filters, before the list or covers switch")
        self.assertIn("paintSort();", body_of(self.songs, "\n  function update("), "a column heading's order shows in it too")

    def test_a_playlist_offers_its_own_order_and_how_sure_needs_the_curator(self):
        self.assertIn('f.playlist && !smart ? [["playlist", 1]] : []', self.songs, "a smart playlist has an order of its own, not one you put its songs in")
        self.assertIn('k !== "trust" || extra("curator")', self.songs)

    def test_the_menu_says_the_order_so_the_old_chip_is_gone(self):
        self.assertNotIn("chipOff(NEWEST_FIRST", self.songs)


if __name__ == "__main__":
    unittest.main()
