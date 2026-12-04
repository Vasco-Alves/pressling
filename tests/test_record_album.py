"""One record, one album: when a record's pressings disagree about what it is, a pressing that says nothing counts as what its tracks make it, against a pressing
read that says single. Acidphase's Innocence is a CD that says Maxi-Single and two 12"s of four songs that say nothing: the title track, found at its length on
the CD, went in as a single while the other two, found on a 12", went on the EP. A record with one pressing each way stays what the pressing read says, and so
does one most of its pressings call a single. Nothing here reaches the network: Discogs is a stand-in that answers from the records added to it."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _no_real_settings  # noqa: E402,E702,F401  first of all: keeps the tests away from your own settings, music and token
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from pressling import curate, resolve  # noqa: E402
from test_curate import LENGTH  # noqa: E402
import test_trance_lessons as trance  # noqa: E402

CD = [dict(name="CD", desc=["Maxi-Single"])]
TWELVE = ["Vinyl", "12\""]


def pressing(formats, titles):
    return dict(title="Song", formats=formats, tracklist=[dict(pos=str(n), type="track", title=t) for n, t in enumerate(titles, start=1)])


class TheirTracks(unittest.TestCase):
    def test_pressings_that_are_eps_by_their_tracks_outnumber_one_that_says_single(self):
        cd = pressing(CD, ["Song (Radio Edit)", "Song", "Other", "Third", "Fourth"])
        self.assertEqual(resolve.album_for(cd, [[*TWELVE, resolve.BY_ITS_TRACKS]] * 2), ("Song", "most of its pressings are EPs by their tracks"))
        self.assertEqual(resolve.album_for(cd, [[*TWELVE, resolve.BY_ITS_TRACKS]]), ("", "Discogs says single"), "one each way: the pressing read decides")
        self.assertEqual(resolve.album_for(cd, [[*TWELVE, resolve.BY_ITS_TRACKS]] * 2 + [["CD", "Single"]] * 2), ("", "Discogs says single"),
                         "most of its pressings say single")

    def counted(self, rel, pressings, records):
        asked = []

        def get(path, **_):
            asked.append(int(path.rsplit("/", 1)[-1]))
            return records.get(asked[-1])
        with mock.patch.object(resolve.d, "get", side_effect=get):
            return resolve.counted_by_tracks(rel, pressings), asked

    def test_the_tracks_of_the_pressings_that_say_nothing_are_read_when_they_could_outnumber_a_single(self):
        four = dict(id=2, title="Song", formats=[dict(name="Vinyl", descriptions=["12\""])],
                    tracklist=[dict(position=p, type_="track", title=t, duration="") for p, t in (("A1", "Song"), ("A2", "Other"), ("B1", "Third"), ("B2", "Fourth"))])
        mixes = dict(four, id=3, tracklist=[dict(position=p, type_="track", title=f"Song ({p} Mix)", duration="") for p in ("A1", "A2", "B1", "B2")])
        cd = pressing(CD, ["Song", "Other"])
        said, asked = self.counted(cd, [(2, TWELVE), (3, TWELVE), (6, TWELVE)], {2: four, 3: dict(four, id=3), 6: dict(four, id=6)})
        self.assertEqual((said, asked), ([[*TWELVE, resolve.BY_ITS_TRACKS]] * 2 + [TWELVE], [2, 3]), "two of four outnumber it: no more is read")
        said, asked = self.counted(cd, [(2, TWELVE), (3, TWELVE)], {2: four, 3: mixes})
        self.assertEqual((said, asked), ([[*TWELVE, resolve.BY_ITS_TRACKS], TWELVE], [2, 3]), "four mixes of one song are a single")
        self.assertEqual(self.counted(cd, [(2, TWELVE), (4, ["CD", "Maxi-Single"]), (5, ["CD", "Single"])], {2: four})[1], [], "they can't outnumber it")
        self.assertEqual(self.counted(cd, [(2, TWELVE)], {2: four})[1], [], "one each way")
        self.assertEqual(self.counted(pressing([dict(name="Vinyl", desc=["12\""])], ["Song"]), [(2, TWELVE), (3, TWELVE)], {2: four})[1], [],
                         "the pressing read doesn't say single")


class Curating(trance.Looking):
    def innocence(self, twelves=2):
        """The record as Discogs has Acidphase's Innocence: a CD that says Maxi-Single, with the title track at the file's length, and 12"s of four songs that
        say nothing (the only ones with Other at the file's length, here)."""
        self.fake.add("A", "Song", [("1", "Song (Radio Edit)", "3:50"), ("2", "Song", LENGTH), ("3", "Other", "6:09"), ("4", "Third", "7:05"), ("5", "Fourth", "7:20")],
                      year=1996, master=9, medium="CD", descriptions=("Maxi-Single",))
        for _ in range(twelves):
            self.fake.add("A", "Song", [("A1", "Song", "7:59"), ("A2", "Other", LENGTH), ("B1", "Third", "7:05"), ("B2", "Fourth", "7:20")], year=1996, master=9)

    def test_every_song_of_a_record_goes_on_one_album(self):
        self.innocence()
        self.file("A - Song")
        self.file("A - Other")
        _, done = self.run_it()
        albums = {r["title"]: r["album"] for r in self.log_rows()}
        self.assertEqual((done["added"], albums), (2, {"Song": "Song", "Other": "Song"}), "the title track, found on the CD, is on the EP like the other")

    def test_a_record_with_one_pressing_each_way_is_what_the_pressing_read_says(self):
        self.innocence(twelves=1)
        self.file("A - Song")
        self.run_it()
        self.assertEqual(self.log_rows()[-1]["album"], "", "found on the CD: a single, as the library has 3 Steps Ahead's Drop It")

    def test_a_release_a_brought_song_is_from_counts_its_pressings_the_same_way(self):
        self.innocence()
        self.assertEqual(curate.release_kind("Song", "A"), "", "an EP, though the CD the search brings first says Maxi-Single")


if __name__ == "__main__":
    unittest.main()
