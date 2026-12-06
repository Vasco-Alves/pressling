"""What the lookup and Curate learnt from a playlist of reggae, dub and hip hop (Smokin'): "Ft." in an act's name, a nickname a record prints, a DJ's mix by the
artist's own releases, an empty download, a genre guess from too few songs, the album a brought song's upload is from, a record's year when the search gives
none or only reissues, a promo's year and its name for the song, a record's remix releases' styles, the song itself before its dub, and a remaster's words.
Nothing here reaches the network: Discogs is a stand-in that answers from the records added to it."""
import collections
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _no_real_settings  # noqa: E402,E702,F401  first of all: keeps the tests away from your own settings, music and token
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from pressling import bring, curate, discogs, library, parse, resolve, swap  # noqa: E402
from test_curate import KEY, LENGTH  # noqa: E402
from test_lookup_rules import UPLOAD, Looking  # noqa: E402


class Names(unittest.TestCase):
    def test_ft_after_a_number_is_part_of_the_name(self):
        self.assertEqual([n for n in resolve.NAMES.split("10 Ft. Ganja Plant") if n], ["10 Ft. Ganja Plant"], "ten feet, not featuring")
        self.assertEqual([n for n in resolve.NAMES.split("A ft. B") if n], ["A", "B"])
        self.assertEqual(resolve.unify_joiners("10 Ft. Ganja Plant"), "10 Ft. Ganja Plant")
        self.assertEqual(resolve.unify_joiners("A ft. B"), "A & B")
        self.assertEqual(parse.first_artist("10 Ft. Ganja Plant"), "10 Ft. Ganja Plant")
        self.assertEqual(parse.parse("10 Ft. Ganja Plant - Mercy", {})["search_artist"], "10 Ft. Ganja Plant")
        self.assertEqual((len(curate._credited("10 Ft. Ganja Plant")), len(curate._credited("Alpha Ft. Beta"))), (1, 2))

    def test_a_nickname_in_quotes_the_print_adds_goes(self):
        self.assertEqual(resolve.printed(dict(name="Damian Marley", anv='Damian "Jr. Gong" Marley')), "Damian Marley", "as the person chose")
        self.assertEqual(resolve.printed(dict(name="Damian Marley", anv="Damian “Jr. Gong” Marley")), "Damian Marley", "in curly quotes too")
        self.assertEqual(resolve.credit([dict(name="Damian Marley", anv='Damian "Jr. Gong" Marley', join="")]), "Damian Marley")

    def test_a_djs_mix_of_that_title_doesnt_make_the_artists_album_one(self):
        found = [dict(id=1, title="Bob Marley & The Wailers - Uprising", year="1980", format=["Vinyl", "LP", "Album"]),
                 dict(id=2, title="Bob Marley & The Wailers - Uprising", year="1980", format=["Cassette", "Album"]),
                 dict(id=3, title="DJ Hype - Uprising", year="1993", format=["Cassette", "Mixed"]),
                 dict(id=4, title="DJ Hype - Uprising", year="1993", format=["Cassette", "Mixed"])]
        with mock.patch.object(discogs, "search", return_value=found):
            self.assertFalse(curate.dj_mix("Uprising", 1980, "Bob Marley & The Wailers"), "rave tapes mixed by a DJ aren't Bob Marley's album")
            self.assertTrue(curate.dj_mix("Uprising", 1993, "DJ Hype"))
            self.assertTrue(curate.dj_mix("Uprising"), "with no artist to go by, any artist's releases of that title that are mixes count, as before")


class EmptyFiles(Looking):
    def test_an_empty_download_isnt_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "A - Song.mp3")
            open(path, "wb").close()
            self.assertIn("empty file", swap.unusable(path))
            self.assertIn("This file is empty", curate.audio_trouble(path, 0))

    def test_an_empty_file_in_your_downloads_waits_as_empty(self):
        open(os.path.join(self.inbox, "A - Song.mp3"), "wb").close()
        self.fake.add("A", "Song", [("A", "Song", "3:05")])
        _, done = self.run_it()
        self.assertEqual(done["added"], 0)
        why = self.waiting()[KEY.format("A - Song")]["why"]
        self.assertIn("This file is empty", why)
        self.assertNotIn("shorter", why, "not 185 s shorter than the record: there's no sound at all")


class GuessingFromAPlaylist(unittest.TestCase):
    def guess(self, counts, added=(), read_at=0):
        run = curate.Run.__new__(curate.Run)  # (only what the guess reads)
        run.list_genres, run.list_added, run.list_read_at = {"Smokin'": collections.Counter(counts)}, list(added), read_at
        return run._list_genres()["Smokin'"]

    def test_a_genre_counts_only_with_enough_songs_of_yours(self):
        self.assertEqual(self.guess({"Trance": 2}), [], "two songs of yours, both Trance, are no guess for the reggae brought from it")
        self.assertEqual(self.guess({"Dub": 3}), ["Dub"])
        self.assertEqual(self.guess({"Dub": 30, "Reggae": 3, "Trance": 2}), ["Dub"], "nor three of thirty-five")

    def test_the_songs_this_run_added_from_it_count(self):
        dub = [(["Smokin'"], "Dub")] * 3
        self.assertEqual(self.guess({"Trance": 2}, dub + [(["Other"], "Techno")] * 5), ["Dub"])
        self.assertEqual(self.guess({"Trance": 2}, dub, read_at=3), [], "those the library was read with count once")


class Years(unittest.TestCase):
    def test_a_records_year_when_the_search_gives_none_or_only_reissues(self):
        with mock.patch.object(discogs, "get", return_value=dict(year=1972)) as get:
            self.assertEqual(resolve.first_year(16883, [dict(year="", format=["Vinyl", "LP", "Album"])]), 1972, "Can't Buy A Thrill came back with no year")
            self.assertEqual(resolve.first_year(6983, [dict(year="2022", format=["Vinyl", "LP", "Album", "Reissue"])]), 1972, "and The College Dropout as a reissue")
            get.reset_mock()
            self.assertEqual(resolve.first_year(5, [dict(year="1975", format=["Vinyl", "LP"])]), 1975)
            get.assert_not_called()
            self.assertEqual(resolve.first_year(5, [dict(year="1975", format=["Vinyl", "LP"])], ask=True), 1972, "the earlier of the two")
            self.assertEqual(resolve.first_year("r5", [dict(year="", format=["Vinyl", "LP"])]), 9999, "a release with no master has only its own")

    def test_a_promo_years_before_the_record_doesnt_date_it(self):
        promo, album = dict(year="2006", format=["CD", "Promo"]), dict(year="2008", format=["CD", "Album"])
        self.assertEqual(resolve.record_year("r1", [promo, album]), 2008, "Soul Pirate's promo pack")
        self.assertEqual(resolve.record_year("r1", [dict(promo, year="2007"), album]), 2007, "a promo from the year before still counts")
        self.assertEqual(resolve.record_year("r1", [promo]), 2006, "with nothing else to go by")
        with mock.patch.object(resolve, "_versions_of", return_value=[dict(id=9, format="Album", released="2008", major_formats=["CD"])]):
            self.assertEqual(resolve.record_year(7, [promo]), 2008, "by its master's list of pressings")
        self.assertEqual(resolve.record_year("r1", [dict(year="2022", format=["LP", "Reissue"])], known=2004), 2004, "its master's year, when earlier")
        self.assertEqual(resolve.record_year("r1", [dict(year="2022", format=["LP"])], known=2030), 2022)


class Records(Looking):
    def look(self, name, album=""):
        """What the lookup finds for a download called `name`, brought from Spotify with its upload from the album `album`."""
        path = self.file(name)
        item = dict(parse.parse(name, {}), src=path, file=name + ".mp3", secs=library.read_song(path)["secs"], kbps=320, key="1", dir=self.inbox)
        return curate.lookup(dict(item, album_hint=album) if album else item, {}, {})[1]

    def test_the_album_its_upload_is_from_comes_before_a_later_single(self):
        self.fake.add("Bob Marley", "Natural Mystic", [("A", "Natural Mystic", "3:28"), ("B", "Carry Beyond", "3:00")], year=1982, descriptions=("7\"", "Single"))
        exodus = self.fake.add("Bob Marley", "Exodus", [("A1", "Natural Mystic", LENGTH), ("A2", "So Much Things To Say", "3:08")], year=1977, descriptions=("LP", "Album"))
        search = self.fake.search
        with mock.patch.object(discogs, "search", lambda **kw: [r for r in search(**kw) if "track" not in kw or r["id"] != exodus]):  # (the search for the track misses it)
            self.assertEqual(self.look("Bob Marley - Natural Mystic")["release_title"], "Natural Mystic")
            found = self.look("Bob Marley - Natural Mystic", album="Exodus")
        self.assertEqual((found["release_title"], found["year"]), ("Exodus", 1977))

    def test_the_album_its_upload_is_from_has_it_at_the_files_length(self):
        self.fake.add("Kanye West", "Through The Wire", [("A", "Through The Wire", "4:00"), ("B", "Through The Wire (Instrumental)", "4:00")], year=2003, descriptions=("12\"", "Single"))
        self.fake.add("Kanye West", "The College Dropout", [("1", "We Don't Care", "3:59"), ("2", "Through The Wire", LENGTH)], year=2004, descriptions=("LP", "Album"))
        found = self.look("Kanye West - Through The Wire", album="The College Dropout")
        self.assertEqual((found["release_title"], found["year"]), ("The College Dropout", 2004))
        self.assertIn("on the album its upload is from", found["how"])

    def test_a_file_that_names_a_mix_goes_by_its_record_not_the_album_its_upload_is_from(self):
        self.fake.add("Joachim Witt", "Goldener Raver", [("A", "Goldener Raver (Rave Mix)", LENGTH), ("B", "Goldener Raver (Club Mix)", "6:00")], year=1995)
        self.fake.add("Joachim Witt", "Silberblick", [("A1", "Goldener Reiter", "4:00"), ("B9", "Goldener Raver (Rave Mix)", LENGTH)], year=2015, master=9,
                      descriptions=("CD", "Album", "Reissue"))
        get = self.fake.get
        with mock.patch.object(discogs, "get", lambda path, **kw: dict(year=1980) if path == "/masters/9" else get(path, **kw)):  # (the album first came out in 1980)
            found = self.look("Joachim Witt - Goldener Raver (Rave Mix)", album="Silberblick")
        self.assertEqual((found["release_title"], found["year"]), ("Goldener Raver", 1995), "a bonus on a reissue of an album of 1980 is no mix of 1980")

    def test_the_album_its_upload_is_from_doesnt_take_a_guest_off_the_credit(self):
        self.fake.add("Shaggy", "It Wasn't Me", [("A", "It Wasn't Me (Radio Edit)", ""), ("B", "It Wasn't Me (Extended)", "")], year=2000, featuring="Rikrok")
        self.fake.add("Shaggy", "Hot Shot", [("1", "Hey Sexy Lady", "3:30"), ("2", "It Wasn't Me", LENGTH)], year=2000, descriptions=("LP", "Album"))
        found = self.look("Shaggy & Rikrok - It Wasn't Me", album="Hot Shot")
        self.assertEqual(found["release_title"], "It Wasn't Me", "Hot Shot credits Shaggy alone")

    def test_a_singles_one_version_stays_its_record_though_it_lists_no_length(self):
        self.fake.add("Alborosie", "Herbalist", [("A", "Herbalist", "")], year=2006, descriptions=("7\"",))
        self.fake.add("Alborosie", "Soul Pirate", [("A1", "Kingston Town", "3:30"), ("B1", "Herbalist", LENGTH)], year=2008, descriptions=("LP", "Album"))
        found = self.look("Alborosie - Herbalist", album="Soul Pirate")
        self.assertEqual((found["release_title"], found["year"]), ("Herbalist", 2006), "the 7\" came out two years before the album")

    def test_a_promos_original_version_is_the_song_itself(self):
        self.file("Alok - Hear Me Now")
        self.fake.add("Alok", "Hear Me Now", [("1", "Hear Me Now (Club Edit)", "3:30")], year=2016, master=7, medium="File", descriptions=("MP3", "Single"))
        self.fake.add("Alok", "Hear Me Now", [("1", "Hear Me Now (Original Version)", LENGTH), ("2", "Hear Me Now (Club Edit)", "3:30")], year=2016, master=7,
                      medium="CDr", descriptions=("Single", "Promo"))
        _, done = self.run_it()
        row = self.row()
        self.assertEqual((done["added"], row["title"], row["discogs"]), (1, "Hear Me Now", "https://www.discogs.com/master/7"), "Original Version is only the promo's word")
        self.assertIn("on a promo, the song itself", row["notes"])

    def test_a_records_remix_releases_dont_give_the_song_its_genre(self):
        self.file("Gorillaz - New Gold")
        self.fake.add("Gorillaz", "New Gold", [("1", "New Gold", LENGTH)], styles=("Indie Pop",), year=2022, master=7, medium="File", descriptions=("MP3", "Single"))
        for _ in range(2):
            self.fake.add("Gorillaz", "New Gold (Dom Dolla Remix)", [("1", "New Gold (Dom Dolla Remix)", "6:00")], styles=("Tech House",), year=2022, master=7,
                          medium="File", descriptions=("MP3", "Single"))
        _, done = self.run_it()
        self.assertEqual((done["added"], self.row()["genre"]), (1, "Indie Pop"), "Tech House is only the remix's")

    def test_the_song_itself_comes_before_its_dub_at_about_its_length(self):
        self.file("Peggy Gou - Nanana")
        self.fake.add("Peggy Gou", "Nanana", [("A", "Nanana", LENGTH), ("B", "Nanana (Nanadub)", "0:04")])
        _, done = self.run_it()
        self.assertEqual((done["added"], self.row()["title"]), (1, "Nanana"), "the file names no mix: the song, not its dub a second shorter")


class UploadTitles(unittest.TestCase):
    def test_a_remaster_says_nothing_of_the_song(self):
        self.assertEqual([bring.unmastered(t) for t in ("Big Poppa (2005 Remaster)", "Pachinco Man (Remaster 2023)", "Song (Club Mix - Remastered 2009)", "Song (Acid Mix)")],
                         ["Big Poppa", "Pachinco Man", "Song (Club Mix)", "Song (Acid Mix)"])
        tags = bring.official_tags(dict(url=UPLOAD, artists=["The Notorious B.I.G."], title="Big Poppa (2005 Remaster)"), dict(title="Big Poppa (2005 Remaster)", album="Ready to Die"))
        self.assertEqual(tags["title"], "Big Poppa")

    def test_spotifys_square_brackets_are_the_records_round_ones(self):
        found = dict(title="(It Goes Like) Nanana", options=[dict(title="(It Goes Like) Nanana", gap=0)])
        self.assertEqual(bring.as_the_record_writes("[It Goes Like] Nanana", found), "(It Goes Like) Nanana")
        self.assertEqual(bring.as_the_record_writes("[It Goes Like] Nanana", dict(title="Other")), "[It Goes Like] Nanana", "only as the record writes it")
        tags = bring.official_tags(dict(url=UPLOAD, artists=["Peggy Gou"], title="[It Goes Like] Nanana"), dict(title="[It Goes Like] Nanana", album="I Hear You"), found)
        self.assertEqual(tags["title"], "(It Goes Like) Nanana")


if __name__ == "__main__":
    unittest.main()
