"""What Curate learnt from a song fetched from a link: its official upload credits Planet Of Drums, the label of Tim Taylor & Dan Zamani's records, and a search
under that name found only Avex's compilation Drumzilla of 1996, so it went in as the compilation's. The song's own record is the label's 12" of 1995. And a mix
and its year joined by an underscore, as Missile Records names its uploads: "(Original Mix_1995)". And one act under one name: A+E Dept's 12" of 1994 prints
"A&E Dept", their remixes of 1996 "A+E Dept", and your library had the song and its remix under the two names.
Nothing here reaches the network: Discogs is a stand-in that answers from the records added to it."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _no_real_settings  # noqa: E402,E702,F401  first of all: keeps the tests away from your own settings, music and token
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from pressling import curate, discogs, parse, resolve  # noqa: E402
from test_curate import KEY, LENGTH, norm  # noqa: E402
import test_lookup_rules as lookup  # noqa: E402

SONG = "Acid Over Manhattan"
NAME = f"Planet Of Drums - {SONG} (Original Mix_1995)"


class Fake(lookup.Fake):
    """The stand-in, with each record's own labels, and a search by label as Discogs does it: it also brings back records whose title or credits only
    mention the name (Avex's Drumzilla, credited to Planet Of Drums, for the label Planet Of Drums), and tracks with the words searched for in their title."""

    def _result(self, rid, r):
        return dict(super()._result(rid, r), label=[x["name"] for x in r["labels"]][:2])

    def search(self, **kw):
        if "label" not in kw:
            return super().search(**kw)
        self.calls.append(kw)
        name = norm(kw["label"])
        return [self._result(rid, r) for rid, r in self.releases.items()
                if any(name in norm(said) for said in [x["name"] for x in r["labels"]] + [r["artists"][0]["name"], r["title"]])
                and any(norm(kw.get("track")) in norm(t["title"]) for t in r["tracklist"])]


class Reading(unittest.TestCase):
    def test_a_mix_and_its_year_joined_by_an_underscore(self):
        read = parse.parse(NAME, {})
        self.assertEqual((read["title"], read["mix"], read["year_hint"]), (f"{SONG} (Original Mix)", "Original Mix", 1995))
        read = parse.parse("A - Song (Club Mix 1994)", {})
        self.assertEqual((read["title"], read["year_hint"]), ("Song (Club Mix)", 1994), "as ever")
        self.assertEqual(parse.parse("A - Song (Club Mix - Remastered_2009)", {})["year_hint"], None, "the year a remaster was made isn't the song's")

    def test_the_label_the_file_names_as_the_artist_is_enough(self):
        found = dict(status="ready", how="mix name matches", dur_diff=-1, title=f"{SONG} (Original Mix)", artist="Tim Taylor & Dan Zamani")
        item = dict(artist="Planet Of Drums", title=f"{SONG} (Original Mix)", mix="Original Mix")
        self.assertIn("Tim Taylor & Dan Zamani", curate.judge(item, found), "a record by somebody else")
        self.assertEqual(curate.judge(item, dict(found, label_artist="Planet Of Drums")), "", "the record of the label the file names")


class Names(unittest.TestCase):
    def test_a_name_printed_with_an_and_for_a_plus_is_the_acts_name(self):
        self.assertEqual(resolve.credit([dict(name="A+E Dept", anv="A&E Dept", join="")]), "A+E Dept", "one act, one name, as you chose")
        self.assertEqual(resolve.credit([dict(name="A+E Dept", anv="A + E Dept", join="")]), "A+E Dept", "not two artists joined")
        self.assertEqual(resolve.credit([dict(name="Simon & Garfunkel", anv="Simon + Garfunkel", join="")]), "Simon & Garfunkel", "and the other way round")
        self.assertEqual(resolve.credit([dict(name="A+E Dept", anv="A&E Department", join="")]), "A&E Department", "another name is still as printed")


class OnTheLabel(lookup.Looking):
    def setUp(self):
        super().setUp()
        self.fake = Fake()
        for name, stand_in in (("search", self.fake.search), ("get", self.fake.get), ("_request", self.fake.request)):
            patcher = mock.patch.object(discogs, name, stand_in)
            patcher.start()
            self.addCleanup(patcher.stop)

    def record(self, artist, title, tracks, label, **kw):
        rid = self.fake.add(artist, title, tracks, **kw)
        self.fake.releases[rid]["labels"] = [dict(name=label, catno=f"C{rid}")]
        return rid

    def compilation(self, length=LENGTH):
        return self.record("Planet Of Drums", "Drumzilla", [("1", f"{SONG} (Original Mix)", length), ("2", "Planet Of Drums 01", "9:21")], "Avex Trax",
                           styles=("Tribal", "Techno", "Acid"), year=1996, medium="CD", descriptions=("Compilation",))

    def twelve_inch(self, year=1995, label="Planet Of Drums"):
        """The record and its white label: the song's two versions, with no lengths, as on the 12"."""
        tracks = [("A", f"{SONG} (Original Mix)", ""), ("B", f"{SONG} (Nico Remix)", "")]
        self.record("Tim Taylor & Dan Zamani", "Planet Of Drums 03", tracks, label, styles=("Acid",), year=year, master=5, descriptions=('12"', "White Label"))
        return self.record("Tim Taylor & Dan Zamani", f"Planet Of Drums 03 - {SONG}", tracks, label, styles=("Acid", "Techno"), year=year, master=5)

    def test_the_label_the_file_names_as_the_artist_has_the_songs_own_record(self):
        self.file(NAME)
        self.compilation()
        self.twelve_inch()
        _, done = self.run_it()
        row = self.row()
        self.assertEqual((done["added"], row["artist"], row["title"], row["album"], row["year"], row["genre"], row["discogs"]),
                         (1, "Tim Taylor & Dan Zamani", f"{SONG} (Original Mix)", "", "1995", "Acid", "https://www.discogs.com/master/5"),
                         "not the compilation of 1996 credited to the label's name")
        self.assertIn("your file names its label, Planet Of Drums, as the artist", row["notes"])
        self.assertIn(f"Acid/Tim Taylor & Dan Zamani - {SONG} (Original Mix).mp3", self.in_library())

    def test_a_record_on_the_label_from_after_the_compilations_isnt_its_own(self):
        self.file(NAME)
        self.compilation()
        self.twelve_inch(year=2017)
        self.run_it()
        self.assertNotEqual(self.row()["discogs"], "https://www.discogs.com/master/5", "a reissue says nothing of where the song first came out")

    def test_only_a_record_on_the_label_of_that_name_counts(self):
        self.file(NAME)
        self.compilation()
        self.twelve_inch(label="Copyright Control")  # its title has the name, so the search by label brings it back all the same
        self.run_it()
        self.assertNotEqual(self.row()["discogs"], "https://www.discogs.com/master/5")

    def test_a_record_on_the_label_with_only_a_song_named_like_it_isnt_its_own(self):
        self.file(NAME)
        self.compilation()
        self.record("Tim Taylor & Dan Zamani", "Planet Of Drums 05", [("A", f"{SONG} Bridge", "")], "Planet Of Drums", year=1995, master=6)
        _, done = self.run_it()
        self.assertEqual((done["added"], self.row()["album"]), (1, "Drumzilla"), "the compilation, as before")

    def test_the_compilations_length_stands_in_for_a_record_that_lists_none(self):
        self.file(NAME)
        self.compilation(length="10:37")
        self.twelve_inch()
        _, done = self.run_it()
        song = self.waiting()[KEY.format(NAME)]
        self.assertEqual(done["added"], 0, "a clip named like the song")
        self.assertIn("shorter", song["why"])


if __name__ == "__main__":
    unittest.main()
