"""Smart playlists on the page: the Songs page's new filters (how often and how lately a song was played, when it was added, favourites),
and how a smart playlist's rules become its songs and its words. The app only keeps the rules (test_own_playlists.py); which songs fit them
is worked out on the page, with the same filters as the Songs page. Standard library only, and node when it's there:

    python -m unittest discover -s tests
"""
import json
import os
import shutil
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _no_real_settings  # noqa: E402,E702,F401  first of all: keeps the tests away from your own settings, music and token
from test_check_queue import body_of, read  # noqa: E402
from test_player_memory import block, line  # noqa: E402

HARNESS = r"""
const NOW = Date.parse("2026-12-09T12:00:00Z"), ago = (days) => new Date(NOW - days * 864e5).toISOString();
Date.now = () => NOW;
const OWN = "own:";
const listName = (key) => (key.startsWith(OWN) ? ({ "own:mine": "Mine" }[key] || "A deleted playlist") : key);
const isFavourite = (s) => S.lists.get("own:fav").has(s.id);
%(helpers)s
const song = (id, o) => ({ id, artist: "", title: "", album: "", genre: "", also: [], wide: false, year: "", label: "", country: "", trust: "auto", area: "library", plays: 0, played: "", added: "", file: `${id}.mp3`, ...o });
const S = {
  songs: [
    song("a", { artist: "A", title: "One", genre: "Acid", year: "1995", plays: 12, played: ago(2), added: ago(3), trust: "verified", label: "Mute", country: "UK", album: "Jack" }),
    song("b", { artist: "B", title: "Two", genre: "Hard Trance", also: ["Acid"], year: "1998", plays: 3, played: ago(100), added: ago(200) }),
    song("c", { artist: "C & D", title: "Three", genre: "Techno", added: ago(1), trust: "unverified" }),
    song("d", { artist: "E", title: "Four", genre: "Trance", year: "2005", plays: 30, played: ago(0.5), area: "review" }),
    song("e", { artist: "F", title: "Five", genre: "Acid", also: ["Techno"], wide: true, year: "1996", plays: 1, played: ago(400), added: ago(40) }),
  ],
  lists: new Map([["own:fav", new Map([["a", 0], ["d", 1]])], ["own:mine", new Map([["e", 0], ["b", 1]])], ["Rave", new Map([["c", 0]])]]),
  inSpotify: new Map([["c", ["Rave"]]]),
};
const ids = (rules, sort, most) => smartSongs({ smart: { rules, sort: sort || "artist:1", most } }).map((s) => s.id);
const out = {};
out.plays = { never: ids({ plays: "never" }), once: ids({ plays: "1" }), ten: ids({ plays: "10" }), tenAnywhere: ids({ plays: "10", area: "all" }) };
out.heard = { week: ids({ heard: "7" }), weekAnywhere: ids({ heard: "7", area: "all" }), notForAMonth: ids({ heard: "-30" }), notForAYear: ids({ heard: "-365" }) };
out.added = { week: ids({ added: "7" }), month: ids({ added: "30" }), year: ids({ added: "365" }) };
out.fav = { yes: ids({ fav: "yes" }), no: ids({ fav: "no" }), yesAnywhere: ids({ fav: "yes", area: "all" }) };
out.together = ids({ genre: "Acid", heard: "-30" });
out.mixed = { genre: ids({ genre: "Acid" }), inMine: ids({ playlist: "own:mine" }), inGone: ids({ playlist: "own:gone" }), onSpotify: ids({ spotify: "yes" }), years: ids({ from: "1995", to: "1996" }) };
out.sorted = { mostPlayed: ids({}, "plays:-1"), top2: ids({}, "plays:-1", 2), newest: ids({}, "added:-1"), lastPlayed: ids({}, "played:-1"), anywhere: ids({ area: "all" }, "year:1") };
out.rulesOf = [rulesOf({ q: " acid ", genre: "", area: "library", plays: "5", smart: "x", edited: "1", sort: "plays:-1" }), rulesOf({ area: "all", fav: "no" })];
out.filterOf = [filterOf({ genre: "Acid" }), filterOf(null), filterOf({ area: "inbox" }).area];
out.sameRules = [sameRules({ genre: "Acid" }, { genre: "Acid", q: "" }), sameRules({ genre: "Acid" }, { genre: "Acid", plays: "5" }), sameRules({}, {})];
out.sortOf = ["plays:-1", "year:1", "added:x", "playlist:1", "nope:-1", "", undefined, 5].map((t) => sortOf(t));
out.sortText = sortText({ key: "played", dir: -1 });
out.span = [[7], [7, true], [30], [30, true], [90], [180], [365], [365, true], [5], [1]].map(([d, a]) => spanWords(d, a));
out.words = [
  rulesWords({}), rulesWords(null),
  rulesWords({ q: "acid", genre: "Acid", decade: "1990", from: "1995", to: "1998", artist: "A", album: "Jack", label: "Mute", country: "UK", playlist: "own:mine", trust: "verified", spotify: "no", plays: "never", heard: "-90", added: "30", fav: "yes", area: "inbox" }),
  rulesWords({ decade: "none", from: "1995", to: "1995", plays: "1", heard: "7", fav: "no", spotify: "yes", playlist: "Rave", area: "all" }),
  rulesWords({ from: "1995" }), rulesWords({ to: "1998", plays: "10", heard: "-365", playlist: "own:gone" }), rulesWords({ area: "all" }), rulesWords({ area: "library" }),
];
out.order = [orderWords({ sort: "plays:-1", most: 25 }), orderWords({ sort: "artist:1" }), orderWords({ sort: "added:-1", most: 1000 })];
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "node isn't installed")
class SmartPlaylistsOnThePage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app = read("app.js")
        parts = [line(app, name) for name in ("const genresOf = ", "const fmt = ", "const plural = ", "const fold = ", "const songName = ")]
        parts += [block(app, "const TRUST = "), line(app, "const AREAS = "), line(app, "const daysSince = "), body_of(app, "\nfunction matcher("), body_of(app, "\nfunction comparator(")]
        parts += [line(app, name) for name in ("const SORT_WORDS = ", "const sortWords = ", "const SMART_KEYS = ", "const rulesOf = ", "const filterOf = ", "const sameRules = ", "const sortOf = ",
                                               "const sortText = ", "const spanWords = ", "const orderWords = ")]
        parts += [body_of(app, "\nfunction smartSongs("), body_of(app, "\nfunction rulesWords(")]
        run = subprocess.run(["node", "-e", HARNESS % dict(helpers="\n".join(parts))], capture_output=True, text=True, encoding="utf-8", timeout=60)
        if run.returncode:
            raise AssertionError(run.stderr)
        cls.out = json.loads(run.stdout)

    # the new filters

    def test_times_played(self):
        self.assertEqual(self.out["plays"], dict(never=["c"], once=["a", "b", "e"], ten=["a"], tenAnywhere=["a", "d"]))

    def test_played_lately_and_not_for_a_while(self):  # a song never played hasn't been played for a while
        self.assertEqual(self.out["heard"], dict(week=["a"], weekAnywhere=["a", "d"], notForAMonth=["b", "c", "e"], notForAYear=["c", "e"]))

    def test_added_lately(self):  # a song the log has no date for (added by hand) isn't new
        self.assertEqual(self.out["added"], dict(week=["a", "c"], month=["a", "c"], year=["a", "b", "c", "e"]))

    def test_favourites_or_not(self):
        self.assertEqual(self.out["fav"], dict(yes=["a"], no=["b", "c", "e"], yesAnywhere=["a", "d"]))

    def test_the_filters_go_together(self):
        self.assertEqual(self.out["together"], ["b", "e"])  # Acid (b by its other style), and not played for a month: a was played two days ago

    def test_the_songs_pages_other_filters_are_rules_too(self):
        self.assertEqual(self.out["mixed"], dict(genre=["a", "b", "e"], inMine=["b", "e"], inGone=[], onSpotify=["c"], years=["a", "e"]))

    # its songs

    def test_in_its_order_and_as_many_as_it_holds(self):
        self.assertEqual(self.out["sorted"], dict(mostPlayed=["a", "b", "e", "c"], top2=["a", "b"], newest=["c", "a", "e", "b"], lastPlayed=["a", "b", "e", "c"], anywhere=["a", "e", "b", "d", "c"]))

    # what's kept, and what isn't

    def test_only_the_filters_that_are_set_are_its_rules(self):
        self.assertEqual(self.out["rulesOf"], [dict(q="acid", plays="5"), dict(area="all", fav="no")])

    def test_its_rules_as_the_songs_pages_filters(self):
        every, none, inbox = self.out["filterOf"]
        self.assertEqual(every, {**{k: "" for k in every}, "genre": "Acid", "area": "library"})
        self.assertEqual(set(every), {"q", "genre", "decade", "trust", "album", "artist", "label", "playlist", "country", "from", "to", "spotify", "area", "plays", "heard", "added", "fav"})
        self.assertEqual(none["area"], "library")
        self.assertEqual(inbox, "inbox")

    def test_a_filter_left_empty_is_no_change(self):
        self.assertEqual(self.out["sameRules"], [True, False, True])

    def test_an_order_it_cant_have_is_artist_a_to_z(self):  # (a playlist's own order is for playlists of songs)
        self.assertEqual(self.out["sortOf"], [dict(key="plays", dir=-1), dict(key="year", dir=1), dict(key="added", dir=1)] + [dict(key="artist", dir=1)] * 5)
        self.assertEqual(self.out["sortText"], "played:-1")

    # in words

    def test_spans_of_days(self):
        self.assertEqual(self.out["span"], ["week", "a week", "month", "a month", "3 months", "6 months", "year", "a year", "5 days", "1 day"])

    def test_its_rules_in_a_line(self):
        self.assertEqual(self.out["words"], [
            "", "",
            "“acid” · Acid · The 1990s · 1995–1998 · Artist: A · Album: Jack · Label: Mute · Country: UK · In Mine · Verified · On no Spotify list · Never played · "
            "Not played for 3 months · Added in the last month · Favourites · In your downloads",
            "No year · 1995 · In Rave · On a Spotify list · Played at least once · Played in the last week · Not favourites",  # a playlist's songs are looked for everywhere: no need to say so
            "From 1995", "Up to 1998 · In A deleted playlist · Played 10 times or more · Not played for a year", "Everything", ""])

    def test_its_order_in_words(self):
        self.assertEqual(self.out["order"], ["Most played, the first 25", "Artist, A to Z", "Newest in your library, the first 1,000"])


if __name__ == "__main__":
    unittest.main()
