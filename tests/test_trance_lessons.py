"""What the lookup learnt from a playlist of trance records: a style only a stray pressing or two say, the record that is the song's own (not a promo sampler,
a bootleg, a CD-ROM or another artist's song of that name), a remix only some later pressings list, the album a record goes by, a cut a record names its own
way, a subtitle that's part of a song's name, and how the people on it are written. Nothing here reaches the network: Discogs is a stand-in that answers from
the records added to it."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _no_real_settings  # noqa: E402,E702,F401  first of all: keeps the tests away from your own settings, music and token
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from pressling import bring, curate, discogs, resolve  # noqa: E402
from test_curate import LENGTH, norm  # noqa: E402
import test_lookup_rules as lookup  # noqa: E402


class Styles(unittest.TestCase):
    def test_a_kind_of_a_style_only_a_stray_pressing_says_doesnt_take_its_place(self):
        pressings = [dict(style=["Trance"])] * 18 + [dict(style=["Trance", "Hard Trance"]), dict(style=["Trance", "UK Garage"])]
        genre, options, toss, why, _ = resolve.pick_genre(pressings, dict(styles=["Trance", "UK Garage"]), "Darude", {})
        self.assertEqual((genre, toss), ("Trance", False), "not UK Garage, which one pressing says")
        self.assertIn("Hard Trance", options, "still a style it could be, for your rules to pick")

    def test_a_kind_of_a_style_counts_every_pressing_of_its_family(self):
        pressings = [dict(style=["Trance"])] * 8 + [dict(style=["Trance", "Progressive Trance"])] * 8 + [dict(style=["Breakbeat"])] * 6
        self.assertEqual(resolve.pick_genre(pressings, dict(styles=["Trance"]), "Rank 1", {})[0], "Progressive Trance", "16 trance pressings against 6")

    def test_a_toss_up_is_between_the_styles_tied_for_first(self):
        pressings = [dict(style=["Hard Trance"])] * 3 + [dict(style=["Acid"])] * 3 + [dict(style=["Hard Trance", "Techno"])]
        genre, options, toss, _, tied = resolve.pick_genre(pressings, dict(styles=["Hard Trance", "Acid"]), "X", {})
        self.assertEqual((toss, tied), (False, []), "4 to 3")
        pressings = [dict(style=["Hard Trance"])] * 3 + [dict(style=["Acid"])] * 3 + [dict(style=["Techno"])]
        genre, options, toss, _, tied = resolve.pick_genre(pressings, dict(styles=["Hard Trance", "Acid"]), "X", {})
        self.assertEqual((toss, tied, options), (True, ["Hard Trance", "Acid"], ["Hard Trance", "Acid", "Techno"]))
        self.assertEqual(curate.tossed(dict(genre_tied=tied, genre_options=options)), ["Hard Trance", "Acid"], "not every style the pressings name")
        self.assertEqual(curate.tossed(dict(genre_options=options)), options, "as an older Curate kept it")
        self.assertEqual(resolve.pick_genre(pressings, dict(styles=["Hard Trance", "Acid"]), "Kai Tracid", {norm("Kai Tracid"): "Acid"})[:3],
                         ("Acid", ["Hard Trance", "Acid", "Techno"], False), "the genre your library gives the artist")


class Records(unittest.TestCase):
    def test_a_regular_pressing(self):
        for formats in (["CD", "Album"], ["Vinyl", "12\""], ["File", "MP3"], ["CD", "CD-ROM", "Album", "Enhanced"]):
            self.assertTrue(resolve.regular(dict(format=formats)), formats)
        for formats in (["CD", "CD-ROM"], ["CD", "Compilation", "Sampler", "Promo"], ["CDr", "Advance"], ["File", "MP3", "Unofficial Release"], ["DVD", "DVD-Video"],
                        ["Acetate", "12\"", "Single Sided"]):
            self.assertFalse(resolve.regular(dict(format=formats)), formats)
        self.assertTrue(resolve.special_version(dict(format="12\", 33 ⅓ RPM, Single Sided", major_formats=["Acetate"])), "a master's list names an acetate only so")
        self.assertFalse(resolve.special_version(dict(format="Single", major_formats=["CD"])))

    def test_the_records_found_the_songs_own_first(self):
        groups = {"r1": [dict(id=1, title="A - Song (Sampler 2)", year="2008", format=["CD", "Sampler", "Promo"])],
                  "r2": [dict(id=2, title="A - Single", year="2008", format=["CD", "Single"])],
                  7: [dict(id=3, title="A - Album", year="2008", format=["CD", "Album"]), dict(id=4, title="A - Album", year="2008", format=["Vinyl", "LP", "Album"])],
                  8: [dict(id=5, title="A - Song", year="2007", format=["CD", "CD-ROM"])]}
        with mock.patch.object(resolve, "_versions_of", return_value=[]):
            self.assertEqual([k for k, _ in resolve.records_in_order(groups)], [7, "r2", 8, "r1"], "a record with a regular pressing first, then of one year the one with most")
            named = dict(groups, r3=[dict(id=6, title="A - Song", year="2008", format=["Vinyl", "12\""])])
            self.assertEqual([k for k, _ in resolve.records_in_order(named, "Song")][:2], ["r3", 7], "of one year, the one named after the song first")
            ep = {7: groups[7], "r5": [dict(id=7, title="A - Song EP", year="2008", format=["Vinyl", "12\"", "EP"]), dict(id=8, title="A - Song EP", year="2008", format=["CD", "EP"])],
                  "r6": [dict(id=9, title="A - Song (Remastered)", year="2008", format=["File", "MP3"])]}
            self.assertEqual([k for k, _ in resolve.records_in_order(ep, "Song")][0], "r5", "an EP named after it is too, and has more pressings")
        promo = {9: [dict(id=10, title="A - Song", year="1998", format=["Vinyl", "12\"", "Promo"])], "r4": [dict(id=11, title="A - Song (B Remix)", year="2002", format=["Vinyl", "12\""])]}
        with mock.patch.object(resolve, "_versions_of", return_value=[dict(id=12, title="Song", format="12\"", major_formats=["Vinyl"])]):
            self.assertEqual([k for k, _ in resolve.records_in_order(promo, "Song")], [9, "r4"], "found as its promo, a record its master lists regular pressings of")
        disc = {8: groups[8], 10: [dict(id=13, title="A - Song", year="2008", format=["CD", "Maxi-Single"])]}
        with mock.patch.object(resolve, "_versions_of", return_value=[dict(id=5, title="Song Interactive CD-Rom", format="CD-ROM", major_formats=["CD"])]):
            self.assertEqual([k for k, _ in resolve.records_in_order(disc, "Song")], [10, 8], "a master of only CD-ROMs has no record of the song: U96's Club Bizarre")

    def test_a_song_of_several_artists_is_first_looked_for_on_records_that_credit_them_all(self):
        alone, together = (1, [dict(title="Taucher - Atlantis", year="1993")]), (2, [dict(title="Taucher x Torsten Stenzel x York - Atlantis", year="2024")])
        self.assertEqual([k for k, _ in resolve.theirs_first([alone, together], "Taucher & Torsten Stenzel & YORK", "Atlantis")], [2, 1], "named after the song too, but 31 years older")
        self.assertEqual([k for k, _ in resolve.theirs_first([alone, together], "Taucher")], [1, 2], "one artist: as they were")
        single, album = (1, [dict(title="Re-Con & Demand - Like A Rainbow", year="2010")]), (2, [dict(title="Recon & Demand Feat. Mandy Edge - Reasons", year="2011")])
        self.assertTrue(resolve.credits_all(["Re-Con", "Demand", "Mandy Edge"], album[1][0]))
        self.assertEqual([k for k, _ in resolve.theirs_first([single, album], "Re-Con & Demand & Mandy Edge", "Like A Rainbow")], [1, 2], "the song's single, a year before the album")
        album, single = (1, [dict(title="Armin van Buuren - Imagine", year="2008")]), (2, [dict(title="Armin van Buuren Feat. Jennifer Rene - Fine Without You", year="2009")])
        self.assertEqual([k for k, _ in resolve.theirs_first([album, single], "Armin van Buuren & Jennifer Rene", "Fine Without You")], [2, 1], "the album the song is on credits him alone")
        self.assertTrue(resolve.credits_all(["Chicane", "Maire Brennan"], dict(title="Chicane Featuring Maire Brennan - Saltwater")))
        self.assertFalse(resolve.credits_all(["Chicane", "Maire Brennan"], dict(title="Chicane - Saltwater")))

    def test_a_title_other_pressings_have_too_is_the_records(self):
        rel = dict(id=2, master_id=5, title="Rave City", tracklist=[])
        versions = [dict(id=1, title="III"), dict(id=2, title="Rave City"), dict(id=3, title="Rave City")]
        with mock.patch.object(resolve.d, "get", return_value=dict(main_release=1, title="III")), mock.patch.object(resolve, "_versions_of", return_value=versions):
            self.assertEqual(resolve.main_title(rel), "Rave City", "the first 12\" alone is called III")

    def test_a_part_is_looked_for_as_records_number_it(self):
        self.assertEqual(discogs.spellings("Ayla Pt. 2"), ["Ayla Pt. 2", "Ayla Part II", "Ayla Part 2"])
        self.assertEqual(discogs.spellings("Song Part III"), ["Song Part III", "Song Part 3"])
        self.assertEqual(discogs.spellings("Apart 2"), ["Apart 2"], "a word that ends in part")
        self.assertEqual(discogs.spellings("L' Ennemi"), ["L' Ennemi", "L'Ennemi"])


class Names(unittest.TestCase):
    def test_a_name_printed_another_way_that_says_no_more(self):
        def printed(name, anv, named=""):
            return resolve.credit([dict(name=name, anv=anv, join="")], named=named)
        self.assertEqual(printed("Cosmic Gate", "Cosmᴉc Gate"), "Cosmic Gate", "a lookalike letter")
        self.assertEqual(printed("Sharon den Adel", "Sharon Den Adel"), "Sharon den Adel", "other small letters")
        self.assertEqual(printed("Kamasutra", "Kamasutra™"), "Kamasutra", "a ™")
        self.assertEqual(printed("Rexanthony", "REXANTHONY"), "REXANTHONY", "a name in capitals stays as printed")
        self.assertEqual(printed("Three Drives", "3 Drives On A Vinyl"), "3 Drives On A Vinyl", "a name of its own")
        self.assertEqual(printed("Spect-R", "Spect-®"), "Spect-R", "an ® for an R")
        for anv in ("Acidphase III", "Acidphase 3", "Acidphase Ⅱ"):
            self.assertEqual(printed("Acidphase", anv, "Acidphase"), "Acidphase", "the record's number, and the file names them without it")
        self.assertEqual(printed("Brain", "Brain 6", "Brain 6"), "Brain 6", "the file names them with the number")
        self.assertEqual(printed("Robotnico", "Robotnico 3"), "Robotnico 3", "as printed, when the file doesn't say")
        self.assertEqual(printed("The Montini Experience", "The Montini Experience II", "The Montini Experience"), "The Montini Experience")
        self.assertEqual(printed("Armin van Buuren", "Armin", "Armin van Buuren & Someone"), "Armin van Buuren", "only the first word, and the file gives the whole name")
        self.assertEqual(printed("Armin van Buuren", "Armin"), "Armin", "as printed, when the file doesn't say")
        self.assertEqual(printed("Nail Tolliday", "Nail", "Nail"), "Nail", "the file names them as printed")
        for name, anv, named in (("Josh Wink", "Wink", "Josh Wink"), ("Axel Stephenson", "Stephenson", "Axel Stephenson"), ("Mangoo", "DJ Mangoo", "Mangoo"),
                                 ("Maskara", "Maskara Onda", "Maskara")):
            self.assertEqual(printed(name, anv, named), anv, "credits are as printed")
        self.assertEqual(printed("Three Drives", "3 Drives On A Vinyl", "Three Drives On A Vinyl & Three Drives"), "3 Drives On A Vinyl", "a number as a word")
        three = [dict(name="Three Drives", anv="3 Drives On A Vinyl", join="")]
        self.assertEqual((resolve.credit(three, way="names"), resolve.credit([dict(name="Armin van Buuren", anv="Armin", join="")], way="anv")), ("Three Drives", "Armin"))

    def test_a_record_that_prints_another_name_for_the_artist_is_still_theirs(self):
        found = {"status": "ready", "how": "only version on the record", "dur_diff": 3, "title": "Greece 2000", "artist": "3 Drives On A Vinyl"}
        self.assertIn("not the artist your file names", curate.judge({"artist": "Three Drives", "title": "Greece 2000"}, found))
        self.assertEqual(curate.judge({"artist": "Three Drives", "title": "Greece 2000"}, dict(found, artist_names="Three Drives")), "")

    def test_a_subtitle_in_brackets_is_part_of_the_songs_name(self):
        for note in ("Till I Come", "Tribute To Amelia", "The Bongo Song", "Pump It"):
            self.assertTrue(resolve.subtitle(note), note)
        for note in ("Radio Edit", "Live", "Hardstyle", "Part 2", "feat. X", "Club Remix", "Original Vocal Edit", "Tunnel Trance Force Full Length"):
            self.assertFalse(resolve.subtitle(note), note)
        listed = {"status": "ready", "how": "only version on the record", "dur_diff": 1, "title": "Song (Tunnel Trance Force)", "artist": "A"}
        self.assertEqual(curate.judge({"artist": "A", "title": "Song (Tunnel Trance Force [Remastered])"}, listed), "", "what the record lists in brackets is its version")
        found = {"status": "ready", "how": "length matches", "dur_diff": 1, "title": "RAMelia (Radio Edit)", "artist": "RAM"}
        self.assertEqual(curate.judge({"artist": "RAM", "title": "RAMelia (Tribute To Amelia)"}, found), "")

    def test_a_cut_named_only_by_how_it_was_cut(self):
        self.assertTrue(resolve.same_cut("Radio Vocal Edit", "Airwave (Original Vocal Edit)"))
        self.assertFalse(resolve.same_cut("Radio Vocal Edit", "Airwave (Radio Edit)"), "not the vocal one")
        self.assertFalse(resolve.same_cut("Radio Edit", "Airwave (ATB Mix)"), "someone's mix")
        self.assertTrue(resolve.same_cut("Extended Mix", "Serenity"), "the song itself is the original")
        found = {"status": "ready", "how": "length matches Airwave (Original Vocal Edit), the cut your file calls Radio Vocal Edit", "dur_diff": 1,
                 "title": "Airwave (Original Vocal Edit)", "artist": "Rank 1"}
        self.assertEqual(curate.judge({"artist": "Rank 1", "title": "Airwave (Radio Vocal Edit)", "mix": "Radio Vocal Edit"}, found), "")
        self.assertIn("Radio Vocal Edit", curate.judge({"artist": "Rank 1", "title": "Airwave (Radio Vocal Edit)", "mix": "Radio Vocal Edit"}, dict(found, how="length matches")))

    def test_one_cut_named_another_way_on_the_first_pressing(self):
        first = [dict(pos="1", type="track", title="Greece 2000 (Original Radio Mix)", dur="3:52"), dict(pos="2", type="track", title="Greece 2000 (Original Mix)", dur="8:03")]
        later = dict(pos="1", title="Greece 2000 (Original Radio Edit)", dur="3:52")
        self.assertEqual(resolve._same_track(first, later)["title"], "Greece 2000 (Original Radio Mix)")
        self.assertIsNone(resolve._same_track(first, dict(later, dur="3:30")), "another edit")
        self.assertIsNone(resolve._same_track(first, dict(later, title="Greece 2000 (Saccoman Radio Edit)")), "someone's mix")

    def test_a_cut_spotify_names_without_a_bracket(self):
        self.assertEqual(bring.as_title("You Are The Sun Club Remix"), "You Are The Sun (Club Remix)")
        self.assertEqual(bring.as_title("Blue Radio Edit"), "Blue (Radio Edit)")
        for name in ("Radio Edit", "Remix The Mix", "Original Mix"):
            self.assertEqual(bring.as_title(name), name)
        self.assertEqual(bring.as_title("Song - X Remix"), "Song (X Remix)")

    def test_a_title_that_names_no_mix_isnt_a_remix_of_it(self):
        self.assertFalse(bring.same_version("Melody From Heaven (Devin Millar Remix)", "Melody From Heaven"))
        for track in ("Melody From Heaven", "Melody From Heaven (Original Mix)", "Melody From Heaven (Radio Edit)"):
            self.assertTrue(bring.same_version(track, "Melody From Heaven"), track)


class Dates(unittest.TestCase):
    def test_an_upload_older_than_every_record_of_the_song_dates_it(self):
        entry = dict(upload=dict(released="2008-05-01"))
        found = dict(year=2009, title="Dreamscape", notes=["a"])
        self.assertEqual(bring.released_earlier(found, entry), dict(found, year=2008, notes=["a", "year from its official upload, released 2008-05-01"]))
        for later in ("2009-01-01", "2012", ""):
            self.assertIs(bring.released_earlier(found, dict(upload=dict(released=later))), found, later)
        self.assertIs(bring.released_earlier(found, {}), found)
        for guess in ("1970-01-01", "1996-01-01", "2003-05-01"):
            old = dict(found, year=1997)
            self.assertIs(bring.released_earlier(old, dict(upload=dict(released=guess))), old, "from before songs came out as downloads: a reissue's date, or a guess")
        mix = dict(found, title="For An Angel (PvD Angel In Heaven Radio Edit)", year=1998)
        self.assertIs(bring.released_earlier(mix, dict(upload=dict(released="1994"))), mix, "the song's date, not the mix's")

    def test_a_djs_mix_by_what_discogs_calls_it(self):
        asot = [dict(id=1, title="Armin van Buuren - A State Of Trance 550: Invasion", format=["CD", "Compilation", "Mixed"])]
        with mock.patch.object(discogs, "search", return_value=asot):
            self.assertTrue(curate.dj_mix("A State Of Trance 550"), "a subtitle Spotify leaves out")
        album = [dict(id=n, title="ATB - Movin' Melodies", format=["CD", "Album"]) for n in range(5)] + [dict(id=9, title="ATB - Movin' Melodies", format=["CD", "Album", "Mixed"])]
        with mock.patch.object(discogs, "search", return_value=album):
            self.assertFalse(curate.dj_mix("Movin' Melodies"), "one mixed pressing among six of the artist's own album")
        theirs = album[:2] + [dict(id=8, title="DJ X - Movin' Melodies", format=["CD", "Mixed"])]
        with mock.patch.object(discogs, "search", return_value=theirs):
            self.assertTrue(curate.dj_mix("Movin' Melodies"), "another release of that name, and a DJ's mix")
        duretto = [dict(id=2, title="Michael Duretto - Evolution: One", year="2000", format=["CD", "Compilation", "Mixed"])]
        with mock.patch.object(discogs, "search", return_value=duretto):
            self.assertFalse(curate.dj_mix("EVOLUTION", 2025), "a mix with a subtitle, years before")
            self.assertTrue(curate.dj_mix("EVOLUTION", 2000))

    def test_an_uploads_album_without_the_stores_words(self):
        self.assertEqual(bring.store_album("Behind The Sun (Deluxe Version) (Remastered)"), "Behind The Sun")
        self.assertEqual(bring.store_album("Senseless - EP"), "Senseless")
        for album in ("Club Classics (Extended Mixes)", "(Remastered)", "Mega Hardstyle Box Presented by DJ Darkzone (Special)"):
            self.assertEqual(bring.store_album(album), album)


class Fake(lookup.Fake):
    """The stand-in, with a search for a mix by name that finds the pressings listing it, as Discogs' track search does, and masters that say which pressing is
    their main release."""

    def __init__(self):
        super().__init__()
        self.masters = {}

    def search(self, **kw):
        found = super().search(**kw)
        if kw.get("artist") and "(" in (kw.get("track") or ""):
            have = {r["id"] for r in found}
            found += [self._result(rid, r) for rid, r in self.releases.items() if rid not in have and rid not in self.unsearchable
                      and norm(r["artists"][0]["name"]) == norm(kw["artist"]) and any(norm(t["title"]) == norm(kw["track"]) for t in r["tracklist"])]
        return found

    def get(self, path, **params):
        if path.startswith("/masters/") and not path.endswith("/versions"):
            return self.masters.get(int(path.split("/")[2]))
        return super().get(path, **params)


class Looking(lookup.Looking):
    def setUp(self):
        super().setUp()
        self.fake = Fake()
        for name, stand_in in (("search", self.fake.search), ("get", self.fake.get), ("_request", self.fake.request)):
            patcher = mock.patch.object(discogs, name, stand_in)
            patcher.start()
            self.addCleanup(patcher.stop)


class Curating(Looking):
    def test_a_remix_only_some_later_pressings_list_is_from_their_year(self):
        self.file("A - Song (B Vocal Mix)")
        for _ in range(5):
            self.fake.add("A", "Song", [("1", "Song (Club Mix)", "7:25"), ("2", "Song (C Remix)", "8:30")], year=2004, master=9, medium="CD", descriptions=("Maxi-Single",))
        remix = self.fake.add("A", "Song", [("A", "Song (B Vocal Mix)", LENGTH), ("B", "Song (D Dub)", "7:04")], year=2009, master=9)
        self.credit(remix, 0, extra=[("B", "Remix")])
        _, done = self.run_it()
        row = self.row()
        self.assertEqual((done["added"], row["title"], row["year"]), (1, "Song (B Vocal Mix)", "2009"), "named like the five CDs of 2004, which don't have it")

    def test_a_song_of_several_artists_is_the_record_that_credits_them_all(self):
        self.file("Chris & Tabby - Song")
        self.fake.add("Chris", "Song", [("A1", "Song", "6:00"), ("B1", "Other", "5:00")], year=1993)
        self.fake.add("Chris", "Song", [("1", "Song", LENGTH)], year=2024, featuring="Tabby")
        _, done = self.run_it()
        row = self.row()
        self.assertEqual((done["added"], row["artist"], row["year"]), (1, "Chris & Tabby", "2024"), "not Chris's own song of that name, from 1993")

    def test_a_first_pressing_that_credits_a_singer_too_is_where_the_song_came_from(self):
        self.file("Chris & Tabby - Song (Original Mix)")
        self.fake.add("Chris", "Song", [("A", "Song (Original Mix)", LENGTH), ("B", "Song (X Remix)", "6:00")], year=1999, master=8, featuring="Tabby")
        self.fake.add("Chris", "Song", [("A1", "Song (Original Mix)", LENGTH), ("B1", "Other", "6:00")], year=2000, master=8)
        self.fake.unsearchable = {1}  # the search brings back only the 12" of 2000, which leaves her out
        _, done = self.run_it()
        row = self.row()
        self.assertEqual((done["added"], row["artist"], row["year"]), (1, "Chris & Tabby", "1999"))

    def test_a_mix_with_a_release_of_its_own_is_from_that_release(self):
        self.file("A & B - Song (X Rework)")
        self.fake.add("A", "Song", [("A", "Song (Original Mix)", "6:00"), ("B", "Song (Club Mix)", "7:00")], year=2000, master=9)
        self.fake.add("A", "Song (X Rework)", [("1", "Song (X Rework)", LENGTH)], year=2025, master=9, featuring="B")
        _, done = self.run_it()
        row = self.row()
        self.assertEqual((done["added"], row["title"], row["year"]), (1, "Song (X Rework)", "2025"), "filed under the song of 2000, read first as it credits them both")

    def test_a_pressing_with_a_title_of_its_own_goes_in_under_the_records(self):
        self.file("A - Song (Love Mix)")
        tracks = [("A", "Song (Love Mix)", LENGTH), ("B1", "Song (Club Mix)", "6:00"), ("B2", "Song (Dub)", "6:30"), ("C", "Song (Hard Mix)", "7:00")]
        self.fake.add("A", "The Final Solution EP Incl. 4 Mixes Of Song", tracks, year=1999, master=9, descriptions=("12\"", "EP", "Limited Edition"))
        main = self.fake.add("A", "Song (The Final Solution EP)", tracks, year=1999, master=9, descriptions=("12\"", "EP"))
        self.fake.masters[9] = dict(title="Song", main_release=main)
        _, done = self.run_it()
        self.assertEqual((done["added"], self.row()["album"]), (1, "Song (The Final Solution EP)"), "the coloured vinyl's own title isn't the record's")

    def test_a_cut_the_record_names_its_own_way_goes_in_as_the_record_names_it(self):
        self.file("A - Song (Radio Vocal Edit)")
        self.fake.add("A", "Song", [("1", "Song (Original Vocal Edit)", LENGTH), ("2", "Song (Original Mix)", "8:00")], medium="CD", descriptions=("Maxi-Single",))
        _, done = self.run_it()
        row = self.row()
        self.assertEqual((done["added"], row["title"]), (1, "Song (Original Vocal Edit)"))
        self.assertIn("the cut your file calls Radio Vocal Edit", row["notes"])

    def test_a_part_goes_in_as_the_record_numbers_it(self):
        self.file("A - Song Pt. 2")
        self.fake.add("A", "Song Part II", [("1", "Song Part II (Radio Mix)", LENGTH), ("2", "Song Part II (Extended Mix)", "7:00")], medium="CD", descriptions=("Maxi-Single",))
        _, done = self.run_it()
        self.assertEqual((done["added"], self.row()["title"]), (1, "Song Part II (Radio Mix)"))

    def test_a_subtitle_the_record_leaves_out_doesnt_hold_the_song_back(self):
        self.file("A - Song (Tribute To Someone)")
        self.fake.add("A", "Song", [("1", "Song (Radio Edit)", LENGTH), ("2", "Song (Extended Mix)", "7:00")], medium="CD", descriptions=("Single",))
        _, done = self.run_it()
        self.assertEqual((done["added"], self.row()["title"]), (1, "Song (Radio Edit)"))

    def test_a_name_goes_in_with_the_capitals_your_library_writes_it_in(self):
        self.song("Trance", name="Sharon den Adel - Other", notes="")
        self.file("A & Sharon Den Adel - Song")
        self.fake.add("A", "Song", [("1", "Song", LENGTH)], featuring="Sharon Den Adel")
        _, done = self.run_it()
        self.assertEqual((done["added"], self.row()["artist"]), (1, "A & Sharon den Adel"))


if __name__ == "__main__":
    unittest.main()
