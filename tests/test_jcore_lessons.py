"""What Curate learnt from a playlist of J-core: the release a brought song's upload is from, looked for by its name when a search for the song finds nothing (a
compilation of several artists too), a record of only a song's remixes that isn't its own, album titles without the space Discogs can end one in, the genre your
library gives an artist before a compilation's styles, and a DJ's mix of several artists that Discogs calls only Mixed. Nothing here reaches the network: Discogs
and YouTube are stand-ins that answer from what's added to them."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _no_real_settings  # noqa: E402,E702,F401  first of all: keeps the tests away from your own settings, music and token
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from pressling import bring, curate, discogs, library, resolve  # noqa: E402
from test_curate import KEY, LENGTH  # noqa: E402
from test_webapp import JPEG  # noqa: E402
import test_lookup_rules as lookup  # noqa: E402


def record(title, artist, tracks, desc=("Album",)):
    """A record as discogs.cond_release gives it. tracks: [(title, [its own artists])]."""
    return dict(id=1, title=title, artists=[dict(name=artist, anv="", join="")], formats=[dict(name="CD", qty="1", desc=list(desc))],
                tracklist=[dict(pos=str(n), type="track", title=t, dur="", artists=[dict(name=a, anv="", join="") for a in who], extra=[])
                           for n, (t, who) in enumerate(tracks, 1)])


def credit(fake, rid, n, *artists, extra=()):
    """Give track n of a record in the stand-in its own artists, and the people on it with what they did ("Remix")."""
    track = fake.releases[rid]["tracklist"][n]
    track["artists"] = [dict(name=a, anv="", join="&" if i < len(artists) - 1 else "", id=100 + i) for i, a in enumerate(artists)]
    track["extraartists"] = [dict(name=name, anv="", role=role) for name, role in extra]


class Fake(lookup.Fake):
    """The stand-in, with records that Discogs' search for an artist's track doesn't bring back, though a search by their title finds them: it found no
    東方乙女囃子 for IOSYS's song, and no Fucking Hardcore Tokyo for DJ Sharpnel's Take Cover."""

    missed = ()

    def search(self, **kw):
        return [r for r in super().search(**kw) if not (kw.get("track") and r["id"] in self.missed)]


class Albums(unittest.TestCase):
    def test_an_album_title_without_the_space_discogs_can_end_it_in(self):
        rel = record("Ibun Denshou A La Carte ", "t+pazolite", [(f"Song {n}", []) for n in range(6)])
        self.assertEqual(resolve.album_for(rel), ("Ibun Denshou A La Carte", "Discogs says Album"))
        self.assertEqual(resolve.one_script("Cyclick = サイクリック "), "Cyclick")
        self.assertEqual(resolve.one_script("Love = Pain ", all_latin_too=False), "Love = Pain")
        self.assertEqual(resolve.one_script(""), "")

    def test_a_djs_mix_of_several_artists_is_a_compilation_however_many_tracks_it_has(self):
        tracks = [(f"Song {n}", [f"Artist {n}"]) for n in range(75)]
        self.assertEqual(resolve.album_for(record("Tano*C Extra", "Various", tracks, desc=("Mixed",))),
                         ("Tano*C Extra", "Discogs says Mixed, a DJ's mix of several artists: a Compilation"), "not an EP of 75 tracks")
        self.assertIn("a Compilation", resolve.album_for(record("In The Mix", "DJ X", tracks, desc=("Mixed",)))[1], "credited to the DJ who mixed it")
        self.assertEqual(resolve.album_for(record("Tano*C Extra", "Various", tracks, desc=("Compilation", "Mixed")))[1], "Discogs says Compilation", "as ever")
        own = resolve.album_for(record("Movin' Melodies", "ATB", [(f"Song {n}", []) for n in range(12)], desc=("Mixed",)))
        self.assertNotIn("Compilation", own[1], "an artist's own album mixed into one is theirs")

    def test_a_record_of_several_artists(self):
        self.assertTrue(resolve.of_several_artists(record("X", "Various", [("Song", [])])))
        self.assertTrue(resolve.of_several_artists(record("X", "DJ X", [("Song", ["B"]), ("Other", ["C"]), ("Third", [])])), "most of its tracks by others")
        self.assertFalse(resolve.of_several_artists(record("X", "A", [("Song", []), ("Other", ["A"])])), "the artist's own")
        self.assertFalse(resolve.of_several_artists(record("X", "A", [("Song", ["A", "B"]), ("Other", []), ("Third", []), ("Fourth", [])])), "a guest on one track")
        self.assertFalse(resolve.of_several_artists(record("X", "A", [("Song", ["A", "B"]), ("Other", ["A", "B"])])), "one singer on every track")
        self.assertFalse(resolve.of_several_artists(record("X", "A", [])))


class Versions(unittest.TestCase):
    def test_a_record_of_only_its_remixes_isnt_its_own(self):
        found = dict(status="review", release=5, year=2006, album_why="", options=[dict(title="Song (Detroit City)", gap=0, remix=True), dict(title="Song (Racer)", gap=40, remix=True)])
        self.assertFalse(bring.own_record(found, "Song"), "remixes named as the record names them, though one is as long as the song")
        self.assertFalse(bring.on_the_record(found, "Song"))
        self.assertTrue(bring.on_the_record(found, "Song (Detroit City)"), "the very remix its title names")
        self.assertTrue(bring.own_record(dict(found, options=[dict(o, remix=False) for o in found["options"]]), "Song"),
                        "a note in brackets, with nobody credited for remixing it, is the song itself")
        song = "魔理沙は大変なものを盗んでいきました"
        racer = dict(found, options=[dict(title=f"{song} (ごっすレーサー)", gap=3, remix=True)])
        self.assertFalse(bring.own_record(racer, song), "a remix named only in Japanese")
        self.assertTrue(bring.on_the_record(racer, f"{song} (ごっすレーサー)"))


class Releases(unittest.TestCase):
    def setUp(self):
        self.fake = Fake()
        for name in ("search", "get"):
            patcher = mock.patch.object(discogs, name, getattr(self.fake, name))
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_a_compilation_its_upload_is_from_is_found_by_its_name(self):
        comp = self.fake.add("Various", "Hardcore Tokyo", [("1", "Rush", "4:00"), ("2", "Take Cover", "3:50")], styles=("Gabber",), year=2021, descriptions=("Compilation",), master=77)
        credit(self.fake, comp, 0, "Someone")
        credit(self.fake, comp, 1, "DJ Sharpnel")
        self.assertIsNone(curate.upload_release("Hardcore Tokyo", "DJ Sharpnel", "Take Cover"), "by the artist alone, as for a brought song's year")
        its = curate.upload_release("Hardcore Tokyo", "DJ Sharpnel", "Take Cover", various=True)
        self.assertEqual({k: its[k] for k in ("year", "title", "link", "styles", "various", "compilation")},
                         dict(year="2021", title="Hardcore Tokyo", link="https://www.discogs.com/master/77", styles=["Gabber"], various=True, compilation=True))
        self.assertIsNone(curate.upload_release("Hardcore Tokyo", "DJ Sharpnel", "Lost Pixels", various=True), "another song")
        self.assertIsNone(curate.upload_release("Hardcore Tokyo", "Someone Else", "Take Cover", various=True), "the song credited to someone else")

    def test_an_artists_own_release_found_by_its_name(self):
        own = self.fake.add("IOSYS", "Otome Bayashi ", [("1", "Other", "4:00"), ("2", "Song", "3:20")], styles=("J-pop",), year=2006, descriptions=("Album", "Compilation"))
        its = curate.upload_release("Otome Bayashi", "IOSYS", "Song", various=True)
        self.assertEqual({k: its[k] for k in ("year", "title", "link", "cover_url", "various", "compilation")},
                         dict(year="2006", title="Otome Bayashi", link=f"https://www.discogs.com/release/{own}", cover_url=f"https://i.discogs.com/{own}.jpg",
                              various=False, compilation=True), "a circle's album Discogs calls a compilation is still theirs")
        self.assertEqual(curate.release_year("Otome Bayashi", "IOSYS", "Song"), "2006")

    def test_whole_on_a_record_that_isnt_a_djs_mix(self):
        mix = self.fake.add("Various", "Extra", [("1", "Rush", ""), ("2", "Megamix", "6:06")], year=2013, descriptions=("Mixed",), medium="CD")
        credit(self.fake, mix, 0, "Someone")
        credit(self.fake, mix, 1, "USAO")
        self.assertFalse(curate.whole_on_a_record("USAO", "Megamix", 366), "only on the mix, whatever length it lists")
        self.fake.add("USAO", "Best", [("1", "Megamix", "6:08"), ("2", "Other", "4:00")], year=2015, descriptions=("Album", "Promo"))
        self.assertFalse(curate.whole_on_a_record("USAO", "Megamix", 366), "a promo isn't the record")
        self.fake.add("USAO", "Best", [("1", "Megamix", "6:08"), ("2", "Other", "4:00")], year=2015, descriptions=("Album",))
        self.assertTrue(curate.whole_on_a_record("USAO", "Megamix", 366), "two seconds from its length")
        self.assertFalse(curate.whole_on_a_record("USAO", "Megamix", 300), "at another length: the mix's cut")
        self.assertFalse(curate.whole_on_a_record("USAO", "Megamix", 0))


class Brought(lookup.Looking):
    """Songs Bring to local fetched, as Curate meets them."""

    def setUp(self):
        super().setUp()
        self.fake = Fake()
        for name, stand_in in (("search", self.fake.search), ("get", self.fake.get), ("_request", self.fake.request)):
            patcher = mock.patch.object(discogs, name, stand_in)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.cover = os.path.join(self.root, "art.jpg")
        with open(self.cover, "wb") as f:
            f.write(JPEG)
        patcher = mock.patch.object(bring, "upload_art", lambda url, folder: self.cover)
        patcher.start()
        self.addCleanup(patcher.stop)

    def brought(self, name, upload):
        artist, title = name.split(" - ", 1)
        path = self.file(name)
        secs = round(library.read_song(path)["secs"])
        kept = bring.read_record(self.paths) or {}
        kept[f"song{len(kept):07d}"] = dict(state="brought", name=name, file=path, url="https://www.youtube.com/watch?v=AAAAAAAAAAA", artists=[artist], title=title,
                                            secs=secs, playlists=["J-Core"], at="2026-12-04", upload=dict(upload, title=title, artists=[artist], secs=secs))
        bring._write_record(self.paths, kept)
        return path

    def test_a_record_of_only_its_remixes_isnt_its_own(self):
        self.song("J-Core", name="IOSYS - Other", notes="")
        remixes = self.fake.add("IOSYS", "Song Remix Ein", [("1", "Song (Detroit City)", "4:41"), ("2", "Song (Racer)", LENGTH), ("3", "Song (Alice)", "4:35")],
                                styles=("Hardcore",), year=2006, descriptions=("Album",))
        for n, who in enumerate(("Someone", "Another", "A Third")):
            credit(self.fake, remixes, n, extra=[(who, "Remix")])
        own = self.fake.add("IOSYS", "Otome Bayashi", [("1", "Other", "4:00"), ("2", "Song", LENGTH)], styles=("J-pop",), year=2006, descriptions=("Album", "Compilation"))
        self.fake.missed = {own}
        self.brought("IOSYS - Song", dict(album="Otome Bayashi", released="2006-08-13", label="Rightsscale"))
        _, done = self.run_it()
        row = self.row()
        self.assertEqual((done["added"], row["album"], row["year"], row["genre"], row["discogs"]),
                         (1, "Otome Bayashi", "2006", "J-Core", f"https://www.discogs.com/release/{own}"), "its own album's, not the remixes'")
        self.assertIn("as Discogs has it on Otome Bayashi, the release its upload is from", row["notes"])
        self.assertIn("genre toss-up: J-Core / J-pop", row["notes"])
        self.assertIn(f"https://i.discogs.com/{own}.jpg", self.fake.images, "its own album's cover")
        self.assertNotIn(f"https://i.discogs.com/{remixes}.jpg", self.fake.images)

    def test_a_compilation_its_upload_is_from_when_a_search_for_the_song_finds_nothing(self):
        self.song("J-Core", name="DJ Sharpnel - Other", notes="")
        comp = self.fake.add("Various", "Hardcore Tokyo", [("1", "Rush", "4:00"), ("2", "Bang", "4:10"), ("3", "Take Cover", LENGTH)], styles=("Gabber",), year=2021,
                             descriptions=("Compilation",), master=77)
        for n, who in enumerate(("Someone", "Another", "DJ Sharpnel")):
            credit(self.fake, comp, n, who)
        self.fake.missed = {comp}
        self.brought("DJ Sharpnel - Take Cover", dict(album="Hardcore Tokyo", released="2021-11-18", label="Label Worx Limited"))
        _, done = self.run_it()
        row = self.row()
        self.assertEqual((done["added"], row["album"], row["year"], row["genre"], row["discogs"]), (1, "Hardcore Tokyo", "2021", "J-Core", "https://www.discogs.com/master/77"))
        self.assertIn("as Discogs has it only on a compilation, Hardcore Tokyo", row["notes"])
        self.assertIn("genre toss-up: J-Core / Gabber", row["notes"], "the genre your library gives the artist first")
        self.assertEqual(self.fake.images, [], "a compilation's cover isn't the song's: the upload's art stays")

    def test_a_compilation_neither_dates_a_song_nor_stands_in_for_its_own_record(self):
        self.fake.add("Code 38", "Vision", [("A", "Vision (Hardtrance Mix)", "6:00"), ("B", "Vision (Original Mix)", "7:00")], styles=("Hard Trance",), year=1997)
        comp = self.fake.add("Various", "Rave Of The 90's", [("1", "Rush", "4:00"), ("2", "Vision (Hardtrance 1997 Mix)", LENGTH)], styles=("Trance",), year=2008,
                             descriptions=("Compilation",))
        credit(self.fake, comp, 0, "Someone")
        credit(self.fake, comp, 1, "Code 38")
        self.fake.missed = {comp}
        self.brought("Code 38 - Vision (Hardtrance 1997 Mix)", dict(album="Rave Of The 90's", released="2008-11-14"))
        _, done = self.run_it()
        row = self.row()
        self.assertEqual((done["added"], row["year"]), (1, "1997"), "the year in its name: a compilation of 2008 isn't when it came out")
        self.assertTrue(row["discogs"].startswith("https://www.youtube.com/"), "Discogs has the song's own record, with another mix: the upload stays the link")
        self.assertIn("Hardtrance 1997 Mix", row["notes"])

    def test_the_artists_own_release_gives_its_styles_in_your_librarys_order(self):
        self.song("Acid", name="D.A.V.E. The Drummer - Other", notes="")
        own = self.fake.add("D.A.V.E. The Drummer", "Hydraulix 9", [("A", "Hydraulix 9A", LENGTH), ("AA", "Hydraulix 9AA", "6:00")], styles=("Techno", "Acid"), year=2001)
        self.brought("D.A.V.E. The Drummer - Hydraulix 09 A", dict(album="Hydraulix 09 (Remastered)", released="2016-05-13"))
        _, done = self.run_it()
        row = self.row()
        self.assertEqual((done["added"], row["album"], row["year"], row["genre"], row["discogs"]),
                         (1, "Hydraulix 09", "2001", "Acid", f"https://www.discogs.com/release/{own}"), "the album as its upload spells it")
        self.assertIn("genre toss-up: Acid / Techno", row["notes"])

    def test_with_no_genre_for_its_artist_the_compilation_names_the_style(self):
        comp = self.fake.add("Various", "Hardcore Tokyo", [("1", "Rush", "4:00"), ("2", "Take Cover", LENGTH)], styles=("Gabber",), year=2021, descriptions=("Compilation",))
        credit(self.fake, comp, 0, "Someone")
        credit(self.fake, comp, 1, "DJ Sharpnel")
        self.fake.missed = {comp}
        self.brought("DJ Sharpnel - Take Cover", dict(album="Hardcore Tokyo", released="2021-11-18"))
        _, done = self.run_it()
        row = self.row()
        self.assertEqual((done["added"], row["genre"]), (1, "Gabber"))
        self.assertIn("the genre is the style of a compilation it's on (Hardcore Tokyo)", row["notes"])

    def test_the_genre_your_library_gives_the_artist_comes_before_the_compilations(self):
        self.song("J-Core", name="DJ Sharpnel - Other", notes="")
        comp = self.fake.add("Various", "Yatsuzaki Hardcore 3", [("1", "Rush", "4:00"), ("2", "Megamax", LENGTH)], styles=("Happy Hardcore",), year=2013, descriptions=("Compilation",))
        credit(self.fake, comp, 0, "Someone")
        credit(self.fake, comp, 1, "DJ Sharpnel")
        self.brought("DJ Sharpnel - Megamax", dict(album="Yatsuzaki Hardcore 3", released="2013-08-12"))
        _, done = self.run_it()
        row = self.row()
        self.assertEqual((done["added"], row["album"], row["year"], row["genre"]), (1, "Yatsuzaki Hardcore 3", "2013", "J-Core"), "the compilation its upload is from")
        self.assertIn("genre toss-up: J-Core / Happy Hardcore", row["notes"])

    def test_with_no_genre_for_its_artist_the_compilations_style_stays(self):
        comp = self.fake.add("Various", "Yatsuzaki Hardcore 3", [("1", "Rush", "4:00"), ("2", "Megamax", LENGTH)], styles=("Happy Hardcore",), year=2013, descriptions=("Compilation",))
        credit(self.fake, comp, 0, "Someone")
        credit(self.fake, comp, 1, "DJ Sharpnel")
        self.brought("DJ Sharpnel - Megamax", dict(album="Yatsuzaki Hardcore 3", released="2013-08-12"))
        _, done = self.run_it()
        self.assertEqual((done["added"], self.row()["genre"]), (1, "Happy Hardcore"))

    def mix(self):
        mix = self.fake.add("Various", "Extra", [("1-1", "Rush", ""), ("2-1", "Bang", ""), ("3-1", "Glow", ""), ("3-2", "Megamix", "")], styles=("Happy Hardcore",),
                            year=2013, descriptions=("Mixed",), medium="CD")
        for n, who in enumerate(("Someone", "Another", "A Third", "USAO")):
            credit(self.fake, mix, n, who)
        return mix

    def test_a_song_from_a_djs_mix_discogs_calls_only_mixed_waits(self):
        self.mix()
        self.brought("USAO - Megamix", dict(album="Extra", released="2013-12-30"))
        _, done = self.run_it()
        self.assertEqual(done["added"], 0)
        self.assertIn("from a DJ mix, Extra, so it's likely cut where the mix moves on", self.waiting()[KEY.format("USAO - Megamix")]["why"])

    def test_one_a_record_has_whole_at_its_length_goes_in_all_the_same(self):
        self.mix()
        best = self.fake.add("Various", "Hardcore Best", [("1", "Megamix", LENGTH), ("2", "Other", "4:00")], styles=("Happy Hardcore",), year=2015, descriptions=("Compilation",))
        credit(self.fake, best, 0, "USAO")
        credit(self.fake, best, 1, "Someone")
        self.brought("USAO - Megamix", dict(album="Extra", released="2013-12-30"))
        _, done = self.run_it()
        self.assertEqual(done["added"], 1, self.waiting())


if __name__ == "__main__":
    unittest.main()
