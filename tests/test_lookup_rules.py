"""What the lookup learnt from a playlist of acid and rave records: whom a track features, the first pressing's spelling and year, the song on another record
of the artist's, records with only remixes, records of several artists, and the credit a song brought from Spotify goes in with.
Nothing here reaches the network: Discogs is a stand-in that answers from the records added to it."""
import csv
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _no_real_settings  # noqa: E402,E702,F401  first of all: keeps the tests away from your own settings, music and token
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from pressling import bring, curate, discogs, keys, resolve, tagwriter  # noqa: E402
from test_curate import KEY, LENGTH, FakeDiscogs, WithDiscogs, norm  # noqa: E402

UPLOAD = "https://www.youtube.com/watch?v=AAAAAAAAAAA"


class Fake(FakeDiscogs):
    """The stand-in, with search results that say what Discogs says of each pressing ("Vinyl, 12", EP"), and that find a record of several artists by the artist
    of one of its tracks, as Discogs does. A master's list of its pressings comes in pages of `page_size`, with their titles; the search doesn't find the
    pressings in `unsearchable` (Discogs' search brings back fifty of a record's pressings at most)."""

    page_size, unsearchable = 100, ()

    def _result(self, rid, r):
        return dict(super()._result(rid, r), format=[r["formats"][0]["name"], *r["formats"][0]["descriptions"]])

    def search(self, **kw):
        found = super().search(**kw)
        if kw.get("artist") and kw.get("track"):
            found += [self._result(rid, r) for rid, r in self.releases.items() if r["artists"][0]["name"] == "Various"
                      and any(norm(a["name"]) == norm(kw["artist"]) and resolve.d.base_title(t["title"]) == norm(kw["track"]) for t in r["tracklist"] for a in t["artists"])]
        return [r for r in found if r["id"] not in self.unsearchable]

    def get(self, path, **params):
        if path.endswith("/versions"):
            master, page = int(path.split("/")[-2]), params.get("page") or 1
            versions = [dict(id=rid, title=r["title"], format=", ".join(r["formats"][0]["descriptions"]), released=str(r["year"]), major_formats=[r["formats"][0]["name"]])
                        for rid, r in self.releases.items() if r["master_id"] == master]
            size = min(params.get("per_page") or 50, self.page_size)
            return dict(versions=versions[(page - 1) * size:page * size], pagination=dict(page=page, pages=max(1, -(-len(versions) // size))))
        return super().get(path, **params)


class Looking(WithDiscogs):
    def setUp(self):
        super().setUp()
        self.fake = Fake()
        for name, stand_in in (("search", self.fake.search), ("get", self.fake.get), ("_request", self.fake.request)):
            patcher = mock.patch.object(discogs, name, stand_in)
            patcher.start()
            self.addCleanup(patcher.stop)

    def credit(self, rid, n, *artists, extra=()):
        """Give track n of a record its own artists, and the people on it with what they did ("Featuring, Vocals")."""
        track = self.fake.releases[rid]["tracklist"][n]
        track["artists"] = [dict(name=a, anv="", join="&" if i < len(artists) - 1 else "", id=100 + i) for i, a in enumerate(artists)]
        track["extraartists"] = [dict(name=name, anv="", role=role) for name, role in extra]

    def row(self):
        return self.log_rows()[-1]


class WhoIsCredited(unittest.TestCase):
    def test_whom_a_track_features_by_its_own_credits_is_credited_once(self):
        record = dict(title="Song", artists=[dict(name="A", anv="", join="")])
        track = dict(title="Song", artists=[], extra=[dict(name="B", anv="", role="Featuring, Vocals"), dict(name="C", anv="", role="Producer")])
        self.assertEqual(resolve.credit(resolve.track_credit(track, record, "A")), "A & B", "only who it features: the producer isn't an artist")
        track = dict(title="Song", artists=[dict(name="A", anv="", join="&"), dict(name="B", anv="", join="")], extra=[dict(name="B", anv="", role="Featuring [Uncredited]")])
        self.assertEqual(resolve.credit(resolve.track_credit(track, record, "A")), "A & B", "already credited")

    def test_a_name_is_credited_as_the_pressing_prints_it(self):
        printed = [dict(name="Emmanuel Top", anv="Emanuel Top", join="")]
        self.assertEqual(resolve.credit(printed), "Emanuel Top", "as on the record, whatever the file calls the artist")
        self.assertEqual(resolve.credit([dict(name="Tabby (2)", anv="", join="")]), "Tabby", "Discogs' number for one of several acts of a name goes")
        self.assertEqual(resolve.credit([dict(name="A*S*Y*S", anv="A*S*Y*S*", join="")]), "A*S*Y*S", "and the star it puts after a name printed its own way")


    def test_a_slash_between_names_joins_them(self):
        self.assertEqual(resolve.unify_joiners("A / B"), "A & B")
        self.assertEqual(resolve.unify_joiners("AC/DC"), "AC/DC", "one name")
        self.assertEqual([n for n in resolve.NAMES.split("A / B feat. C") if n], ["A", "B", "C"])
        self.assertEqual([n for n in resolve.NAMES.split("DJ X & Planet X Crew x AC/DC") if n], ["DJ X", "Planet X Crew", "AC/DC"], "only a small x joins names")

    def test_what_says_a_track_is_a_remix(self):
        self.assertTrue(resolve.remixed(dict(title="Song (B Remix)")))
        self.assertTrue(resolve.remixed(dict(title="Song (B Edit)", extra=[dict(name="B", role="Remix [Edit]")])), "credited for it")
        self.assertFalse(resolve.remixed(dict(title="Song (Radio Edit)", extra=[dict(name="B", role="Producer")])))
        self.assertFalse(resolve.remixed(dict(title="Remix Of Life")), "a word of the title, not a note on it")

    def test_a_compilation_says_so_first_however_else_its_described(self):
        rel = dict(title="Chronicles", formats=[dict(name="File", desc=["MP3", "Album", "Compilation"])], tracklist=[dict(pos=str(n), type="track", title=f"T{n}") for n in range(1, 9)])
        self.assertEqual(resolve.album_for(rel), ("Chronicles", "Discogs says Compilation"))
        self.assertEqual(resolve.album_for(dict(rel, formats=[dict(name="Vinyl", desc=["12\"", "EP"])])), ("Chronicles", "Discogs says EP"))

    def test_an_ep_of_several_artists_is_where_their_songs_came_out(self):
        self.assertTrue(resolve.various_record(dict(title="Various - Four Of A Kind EP", format=["Vinyl", "12\"", "EP"])))
        self.assertFalse(resolve.various_record(dict(title="Various - Hits 97", format=["CD", "Compilation"])))
        self.assertFalse(resolve.various_record(dict(title="Various - In The Mix", format=["CD", "Mixed", "EP"])), "a DJ's mix")
        self.assertFalse(resolve.various_record(dict(title="A - Song", format=["Vinyl", "EP"])), "one artist's EP is theirs")


class OnlyRemixes(unittest.TestCase):
    def found(self, *options):
        return {"status": "ready", "how": "length matches", "dur_diff": 0, "title": "Song (B Remix)", "artist": "A", "options": list(options)}

    def test_a_record_with_only_remixes_doesnt_settle_a_file_that_names_no_mix(self):
        found = self.found(dict(title="Song (B Remix)", gap=0, remix=True), dict(title="Song (C Remix)", gap=-300, remix=True))
        self.assertIn("only remixes", curate.judge({"artist": "A", "title": "Song"}, found))

    def test_with_the_song_itself_on_the_record_the_length_settles_it(self):
        found = self.found(dict(title="Song (B Remix)", gap=0, remix=True), dict(title="Song", gap=-300, remix=False))
        self.assertEqual(curate.judge({"artist": "A", "title": "Song"}, found), "")

    def test_a_file_that_names_the_remix_is_fine(self):
        found = dict(self.found(dict(title="Song (B Remix)", gap=0, remix=True)), how="mix name matches")
        self.assertEqual(curate.judge({"artist": "A", "title": "Song (B Remix)", "mix": "B Remix"}, found), "")


class PressingsAndMixes(unittest.TestCase):
    """What the Techno playlist taught: one cut named two ways, an EP only one pressing calls so, and the releases that are a DJ's mix."""

    def test_names_that_only_say_how_a_song_was_cut_or_that_its_the_original(self):
        for title in ("Escape", "Escape (Original Mix)", "Escape (Radio Edit)", "Escape (Original Radio Mix)", "Escape (Edit)"):
            self.assertTrue(resolve.just_a_cut(title), title)
        for title in ("Escape (Dub Mix)", "Escape (B Remix)", "Escape (Extended Mix)"):
            self.assertFalse(resolve.just_a_cut(title), title)

    def test_what_most_pressings_call_a_record_it_is(self):
        rel = dict(title="Believe", formats=[dict(name="File", desc=["MP3"])], tracklist=[dict(pos=str(n), type="track", title=f"T{n}") for n in range(1, 4)])
        self.assertEqual(resolve.album_for(rel), ("", "3-track single"))
        self.assertEqual(resolve.album_for(rel, [["File", "WAV"], ["File", "FLAC", "EP"]]), ("Believe", "another pressing says EP"), "only its FLAC says so")
        single = dict(rel, formats=[dict(name="CD", desc=["Single"])])
        self.assertEqual(resolve.album_for(single, [["File", "EP"]]), ("", "Discogs says single"), "one each way: the pressing read decides")
        self.assertEqual(resolve.album_for(single, [["File", "EP"], ["Vinyl", "12\"", "EP"]]), ("Believe", "most of its pressings say EP"))
        self.assertEqual(resolve.album_for(single, [["CD", "Maxi-Single"]] * 5 + [["EP"], ["Vinyl", "12\"", "45 RPM"]]), ("", "Discogs says single"),
                         "a single on six pressings and an EP on one (Have You Ever Been Mellow?)")
        many = dict(rel, tracklist=[dict(pos=str(n), type="track", title=f"T{n}") for n in range(1, 6)])
        self.assertEqual(resolve.album_for(many, [["CD", "Maxi-Single"]]), ("Believe", "5 tracks, so EP"), "a 12\" saying nothing goes by its tracks, whatever its CD says")
        self.assertEqual(resolve.album_for(dict(many, formats=[dict(name="Vinyl", desc=["EP", "Maxi-Single"])])), ("", "Discogs says single"),
                         "a pressing that says both is a single, as it always was (The Moon & The Sun's Part 1 . 2 . 3)")

    def test_what_the_other_pressings_of_a_record_say_they_are(self):
        rel = dict(id=1, title="Believe", master_id=0, year=2022)
        results = [dict(id=2, title="Eli Brown - Believe", year="2022", format=["File", "FLAC", "EP"]), dict(id=3, title="Eli Brown - Believe (B Remix)", year="2022", format=["File", "EP"]),
                   dict(id=4, title="Eli Brown - Believe", year="2030", format=["File", "EP"]), dict(id=5, title="Eli Brown - Believe EP", year="2022", format=["Vinyl", "EP", "Promo"]),
                   dict(id=6, title="Eli Brown - Believe EP", year="2023", format=["Vinyl", "12\"", "EP"])]
        self.assertEqual(resolve.pressings_say(rel, results), [["File", "FLAC", "EP"], ["Vinyl", "12\"", "EP"]],
                         "the same record give or take an \"EP\": not a remix single of it, a reissue years later or a promo")
        self.assertEqual(resolve.pressings_say(dict(rel, title="Believe (B Remix)"), results), [["File", "EP"]], "a remix single's own pressings are its own")

    def test_a_release_thats_a_djs_mix(self):
        for name in ("Trance Generator (Continuous DJ Mix by Pleasurehead)", "Nocturbulous Behavior - The Mix", "Clubbers Guide (DJ Mix)", "Nonstop Mix 98",
                     "The New Project Vol. I, Session 2.1 (Mixed by Pastis & Buenri)", "Trance Nation (Mixed)", "The Ultimate Megamix"):
            self.assertTrue(bring.DJ_MIX.search(name), name)
        for name in ("Frizzante (Hard Mix)", "Fly 2 Heaven (DJ Spyroof Remix)", "Mixed Emotions", "Overflow (Makina Classic Mix)", "Unmixed", "Remix The Mix EP"):
            self.assertFalse(bring.DJ_MIX.search(name), name)
        mixed = [dict(id=1, title="DJ RiB - Dark Trance Vs. Neo-Goth Volume 1", format=["CD", "Compilation", "Mixed"])]
        with mock.patch.object(discogs, "search", return_value=mixed):
            self.assertTrue(curate.dj_mix("Dark Trance Vs. Neo-Goth"), "Discogs says Mixed, and Spotify leaves out its Volume 1")
            self.assertFalse(curate.dj_mix("Dark Trance"), "another release")
        with mock.patch.object(discogs, "search", return_value=[dict(id=2, title="Brain - Brain Compilation Vol. 4", format=["CD", "Compilation"])]):
            self.assertFalse(curate.dj_mix("Brain Compilation, Vol. 4"))
        with mock.patch.object(discogs, "search", side_effect=OSError("offline")):
            self.assertFalse(curate.dj_mix("Brain Compilation, Vol. 4"), "what Discogs can't say just now, it doesn't say")


class Records(Looking):
    def test_whom_a_track_features_goes_in_with_it(self):
        self.file("Chris - Song")
        rid = self.fake.add("Chris", "Song", [("A1", "Song", LENGTH), ("B1", "Other", "6:00")])
        self.credit(rid, 0, extra=[("Tabby (2)", "Featuring, Vocals")])
        self.run_it()
        self.assertEqual(self.in_library(), ["Acid/Chris & Tabby - Song.mp3"], "credited among the people on the track, not among its artists")

    def test_a_promos_spelling_gives_way_to_the_records(self):
        self.file("A - Squat Rock")
        self.fake.add("A", "Squatt Rock", [("A", "Squatt Rock", LENGTH)], master=7)
        self.fake.add("A", "Squat Rock", [("A", "Squat Rock", LENGTH)], master=7, descriptions=("Promo",))
        _, done = self.run_it()
        self.assertEqual((done["added"], self.in_library()), (1, ["Acid/A - Squatt Rock.mp3"]), "the search finds only the promo, which spells it its own way")
        self.assertIn('named as on its first pressing (1996), not "Squat Rock"', self.row()["notes"])

    def test_a_song_named_before_its_guest_was_credited_is_still_yours(self):
        self.song("Acid", name="Chris - Song", notes="")
        self.file("Chris - Song")
        rid = self.fake.add("Chris", "Song", [("A1", "Song", LENGTH), ("B1", "Other", "6:00")])
        self.credit(rid, 0, extra=[("Tabby", "Featuring")])
        _, done = self.run_it()
        self.assertEqual(done["added"], 0)
        self.assertIn("already in your library", self.waiting()[KEY.format("Chris - Song")]["why"], "written by an older Pressling, before guests on the track counted")

    def test_a_song_named_as_its_promo_spells_it_is_still_yours(self):
        self.song("Acid", name="A - Squat Rock", notes="")
        self.file("A - Squat Rock")
        self.fake.add("A", "Squatt Rock", [("A", "Squatt Rock", LENGTH)], master=7)
        self.fake.add("A", "Squat Rock", [("A", "Squat Rock", LENGTH)], master=7, descriptions=("Promo",))
        _, done = self.run_it()
        self.assertEqual(done["added"], 0)
        self.assertIn("already in your library", self.waiting()[KEY.format("A - Squat Rock")]["why"])

    def test_a_reissue_found_alone_gives_way_to_the_first_pressing(self):
        self.file("A - Millennium")
        self.fake.add("A", "Millenium", [("A", "Millenium", LENGTH)], year=1997, master=8)
        self.fake.add("A", "Millenium", [("1", "Millennium", LENGTH)], year=2001, master=8, medium="CD", descriptions=("Maxi-Single",))
        _, done = self.run_it()
        row = self.row()
        self.assertEqual((done["added"], row["title"], row["year"]), (1, "Millenium", "1997"), "written and dated as when it first came out")

    def test_a_first_pressing_credited_to_another_name_isnt_where_this_one_came_from(self):
        self.file("A - Song")
        self.fake.add("B", "Song", [("A", "Song", LENGTH)], year=1994, master=8)
        self.fake.add("A", "Song", [("A", "Song", LENGTH)], year=1995, master=8, descriptions=("12\"", "Promo"))
        _, done = self.run_it()
        row = self.row()
        self.assertEqual((done["added"], row["artist"], row["year"]), (1, "A", "1995"), "the same track, a year before, by another name of its maker's")

    def test_a_first_pressing_with_another_edit_of_that_name_isnt_where_this_one_came_from(self):
        self.file("A - Song (Radio Edit)")
        self.fake.add("A", "Song", [("1", "Songs (Radio Edit)", "0:23"), ("2", "Song (Club Mix)", "6:00")], year=1997, master=8, medium="CD", descriptions=("Single",))
        self.fake.add("A", "Song 2001", [("1", "Song (Radio Edit)", LENGTH), ("2", "Song (Club Mix)", "6:00")], year=2001, master=8, medium="CD", descriptions=("Maxi-Single",))
        _, done = self.run_it()
        row = self.row()
        self.assertEqual((done["added"], row["title"]), (1, "Song (Radio Edit)"), "18 seconds longer there: another edit of that name")
        self.assertNotIn("first pressing", row["notes"])

    def test_the_song_may_be_on_another_record_at_the_files_length(self):
        self.file("A - Song")
        self.fake.add("A", "Song (Remixes)", [("1", "Song (X Remix)", "6:18")], year=1995, medium="CD", descriptions=("Maxi-Single",))
        self.fake.add("A", "EP 4", [("A1", "Song", LENGTH), ("B1", "Other", "6:00")], year=1996, descriptions=("EP",))
        _, done = self.run_it()
        row = self.row()
        self.assertEqual((done["added"], row["title"], row["album"], row["year"]), (1, "Song", "EP 4", "1996"))
        self.assertIn("length matches Song on another record (EP 4)", row["notes"])

    def held(self):
        """Run Curate on "A - Song", whose record has the song only at 7:30, and say why it waits."""
        _, done = self.run_it()
        self.assertEqual(done["added"], 0)
        return self.waiting()[KEY.format("A - Song")]["why"]

    def test_a_best_of_years_later_isnt_where_the_song_came_out(self):
        self.file("A - Song")
        self.fake.add("A", "Song", [("A1", "Song", "7:30")], year=1995)
        self.fake.add("A", "Best Of", [("1", "Song", LENGTH), ("2", "Other", "6:00")], year=2020, medium="CD", descriptions=("Album",))
        self.assertNotIn("Best Of", self.held(), "a remaster or a radio cut made for it, not the song as it came out")

    def test_a_live_record_isnt_where_the_song_came_out(self):
        self.file("A - Song")
        self.fake.add("A", "Song", [("A1", "Song", "7:30")], year=1995)
        self.fake.add("A", "Live At Mayday", [("1", "Song", LENGTH), ("2", "Other", "6:00")], year=1996, medium="CD", descriptions=("Album",))
        self.assertNotIn("Live At Mayday", self.held())

    def test_a_pressing_with_the_song_near_the_files_length_keeps_it_on_its_record(self):
        self.file("A - Song")
        self.fake.add("A", "Song", [("A1", "Song", "7:30")], year=1995, master=7)
        self.fake.add("A", "Song", [("1", "Song (Radio Version)", "0:10"), ("2", "Song", "7:30")], year=1995, master=7, medium="CD", descriptions=("Maxi-Single",))
        self.fake.add("A", "Album", [("5", "Song (Radio Version)", LENGTH), ("6", "Other", "6:00")], year=1996, medium="CD", descriptions=("Album",))
        self.assertNotIn("Album", self.held(), "the single's CD has it 5 seconds off: listed a little long, not another cut")

    def test_a_record_with_only_remixes_waits_when_the_file_names_none(self):
        self.file("A - Song")
        self.fake.add("A", "Song", [("A1", "Song (B Remix)", LENGTH), ("B1", "Song (C Remix)", "6:00")])
        _, done = self.run_it()
        self.assertEqual(done["added"], 0)
        self.assertIn("only remixes of the song", self.waiting()[KEY.format("A - Song")]["why"])

    def test_a_file_that_names_no_mix_is_the_song_on_another_pressing_at_its_length(self):
        self.file("A - Song")
        rid = self.fake.add("A", "Song (Remixes)", [("A", "Song (B Mix)", "7:00"), ("B", "Song (C Mix)", LENGTH)], year=1995, master=9)
        self.credit(rid, 0, extra=[("B", "Remix")])
        self.credit(rid, 1, extra=[("C", "Remix")])
        self.fake.add("A", "Song", [("1", "Song", LENGTH), ("2", "Song (Short Mix)", "3:30")], year=1995, master=9, medium="CD", descriptions=("Maxi-Single",))
        _, done = self.run_it()
        row = self.row()
        self.assertEqual((done["added"], row["title"], row["album"]), (1, "Song", ""), "the maxi-single has the song as long as the remix on the 12-inch")

    def test_a_file_that_names_no_mix_is_the_song_on_another_record_at_its_length(self):
        self.file("A - Song")
        rid = self.fake.add("A", "Song (Remixes)", [("A", "Song (B Mix)", "7:00"), ("B", "Song (C Mix)", LENGTH)], year=1995)
        self.credit(rid, 0, extra=[("B", "Remix")])
        self.credit(rid, 1, extra=[("C", "Remix")])
        self.fake.add("A", "Album", [("A1", "Song", LENGTH), ("A2", "Other", "5:00")], year=1995, medium="CD", descriptions=("Album",))
        _, done = self.run_it()
        row = self.row()
        self.assertEqual((done["added"], row["title"], row["album"]), (1, "Song", "Album"), "the remix is only as long as the song")

    def test_a_remix_on_a_cd_years_after_the_song_is_from_that_year(self):
        self.file("A - Song (B Edit)")
        self.fake.add("A", "Song", [("A", "Song", "4:00"), ("B", "Song (Extended)", "6:00")], year=1987, master=7)
        rid = self.fake.add("A", "Song", [("1", "Song (B Edit)", LENGTH), ("2", "Song (Radio)", "3:50")], year=1995, master=7, medium="CD", descriptions=("Maxi-Single",))
        self.credit(rid, 0, extra=[("B", "Remix [Edit]")])
        _, done = self.run_it()
        row = self.row()
        self.assertEqual((done["added"], row["title"], row["album"], row["year"]), (1, "Song (B Edit)", "", "1995"), "filed under the song of 1987")

    def test_a_pressing_discogs_calls_a_compilation_is_still_the_artists_own_record(self):
        self.file("A - Song")
        for year, medium, described in ((2022, "File", ("MP3", "Compilation")), (2023, "", ("12\"", "Compilation")), (2023, "", ("12\"", "Promo", "White Label"))):
            self.fake.add("A", "Chronicles", [("1", "Song", LENGTH), ("2", "Other", "6:00")], year=year, master=9, medium=medium, descriptions=described)
        _, done = self.run_it()
        row = self.row()
        self.assertEqual((done["added"], row["year"], row["discogs"]), (1, "2022", "https://www.discogs.com/master/9"), "it came out as a download first, not with the promo")

    def test_one_cut_named_two_ways_on_two_pressings_is_that_cut(self):
        self.file("A - Song")
        self.fake.add("A", "Song EP", [("1", "Song", "6:43"), ("2", "Other", "6:06")], year=2021, master=9, medium="File", descriptions=("MP3", "EP"))
        self.fake.add("A", "Song EP", [("1", "Song", LENGTH), ("2", "Other", "3:48")], year=2021, master=9, medium="File", descriptions=("FLAC", "EP"))
        self.fake.add("A", "Song EP", [("1", "Song (Original Mix)", "0:06"), ("2", "Other (Original Mix)", "3:49")], year=2021, master=9, medium="File", descriptions=("WAV", "EP"))
        _, done = self.run_it()
        row = self.row()
        self.assertEqual((done["added"], row["title"], row["album"]), (1, "Song", "Song EP"), "the short cut the download pressings list: its MP3 has only the long one")
        self.assertIn("length matches Song on another pressing", row["notes"])

    def test_an_ep_only_one_pressing_calls_so_is_an_ep(self):
        self.file("A - Song")
        for described in (("MP3",), ("FLAC", "EP"), ("WAV",)):
            self.fake.add("A", "Song", [("1", "Song", LENGTH), ("2", "Other", "6:06"), ("3", "Third", "6:10")], year=2022, master=9, medium="File", descriptions=described)
        self.fake.add("A", "Song (B Remix)", [("1", "Song (B Remix)", "6:00")], year=2022, master=9, medium="File", descriptions=("MP3", "Single"))
        _, done = self.run_it()
        row = self.row()
        self.assertEqual((done["added"], row["album"]), (1, "Song"), "a pressing says EP and none says single (a remix single under the same master is another release)")

    def test_a_remix_single_the_search_doesnt_find_is_among_its_records_pressings(self):
        self.file("Age Of Love - The Age Of Love (B & C Remix)")
        for n in range(4):
            self.fake.add("Age Of Love", "The Age Of Love", [("1", "The Age Of Love (Radio Version)", "3:53"), ("2", "The Age Of Love (Flying Mix)", "5:55")],
                          styles=("Trance", "Techno", "Hard House"), year=1990 + n, master=8, medium="CD", descriptions=("Maxi-Single",))
        remix = self.fake.add("Age Of Love", "The Age Of Love (B & C Remix)", [("1", "The Age Of Love (B & C Remix)", LENGTH)], styles=("Techno",), year=2021, master=8,
                              medium="File", descriptions=("MP3",))
        self.fake.unsearchable, self.fake.page_size = {remix}, 2  # the fifth of the record's pressings, on the third page of its list
        _, done = self.run_it()
        row = self.row()
        self.assertEqual((done["added"], row["title"], row["album"], row["year"], row["genre"], row["discogs"]),
                         (1, "The Age Of Love (B & C Remix)", "", "2021", "Techno", f"https://www.discogs.com/release/{remix}"),
                         "its own year, styles and link, not the record of 1990's")
        self.assertNotIn("toss-up", row["notes"])

    def test_an_ep_of_several_artists_comes_before_their_compilations(self):
        self.file("A - Song")
        records = [self.fake.add("Various", title, [("1", "Song", LENGTH), ("2", "Other", "5:00")], year=1997, medium=medium, descriptions=described)
                   for title, medium, described in (("Hits 97", "CD", ("Compilation",)), ("Dance 97", "CD", ("Compilation",)), ("Four Of A Kind EP", "", ("12\"", "EP")))]
        for rid in records:
            self.credit(rid, 0, "A")
            self.credit(rid, 1, "B")
        _, done = self.run_it()
        row = self.row()
        self.assertEqual((done["added"], row["artist"], row["album"], row["discogs"]), (1, "A", "Four Of A Kind EP", f"https://www.discogs.com/release/{records[2]}"))


class BroughtFromSpotify(unittest.TestCase):
    def test_a_name_a_file_cant_spell_is_looked_up_as_spotify_spells_it(self):
        item = dict(artist="ASYS", search_artist="ASYS", title="Acid Save Your Soul")
        looked = curate.spotify_spelling(item, dict(artists=["A*S*Y*S"]))
        self.assertEqual((looked["search_artist"], looked["alt_artist"], looked["artist"]), ("A*S*Y*S", "ASYS", "A*S*Y*S"))
        self.assertIs(curate.spotify_spelling(item, dict(artists=["Someone Else"])), item)
        self.assertIs(curate.spotify_spelling(item, dict(artists=["ASYS"])), item)

    def test_the_label_spotify_adds_and_the_remixers_stay_out_of_the_credit(self):
        tags = bring.official_tags(dict(url=UPLOAD, artists=["A", "B (Big Records)"], title="Song"), dict(title="Song", album="Song"))
        self.assertEqual(tags["artist"], "A & B", "how Spotify tells two artists of one name apart")
        tags = bring.official_tags(dict(url=UPLOAD, artists=["Chris", "The Bird"], title="Song - The Bird Remix"), dict(title="Song - The Bird Remix", album="Song"))
        self.assertEqual((tags["artist"], tags["title"]), ("Chris", "Song (The Bird Remix)"), "a remixer stays in the mix's name")
        tags = bring.official_tags(dict(url=UPLOAD, artists=["The Bird"], title="Song - The Bird Remix"), dict(title="Song - The Bird Remix"))
        self.assertEqual(tags["artist"], "The Bird", "the first name stays, whatever the title says")

    def test_a_name_in_a_stores_capitals_is_written_as_your_library_writes_it(self):
        entry = dict(url=UPLOAD, artists=["NOSTRUM"], title="Baby")
        spelled = {keys.plain(n): [n] for n in ("Nostrum", "Gary D")}
        spelled[keys.plain("DJ Arne L II")] = ["DJ ARNE L II", "DJ Arne L II"]
        self.assertEqual(bring.official_tags(entry, dict(title="Baby"), spellings=spelled)["artist"], "Nostrum")
        found = dict(status="ready", release=5, artist="NoStrum", year=1995, title="Baby", options=[dict(title="Baby", gap=30)])
        self.assertEqual(bring.official_tags(entry, dict(title="Baby"), found, spellings=spelled)["artist"], "Nostrum", "not as the record Discogs found prints it")
        self.assertEqual(bring.official_tags(entry, dict(title="Baby"))["artist"], "NOSTRUM", "with nothing to go by, as on Spotify: some write their names so")
        for name in ("DJ ARNE L II", "Gary D.", "Someone"):
            self.assertEqual(bring.official_tags(dict(entry, artists=[name]), dict(title="Baby"), spellings=spelled)["artist"], name,
                             "a way your library already writes it, a name that differs in more than capitals, one it doesn't have")

    def test_the_stores_word_for_the_release_is_no_part_of_its_title(self):
        self.assertEqual(bring.official_tags(dict(url=UPLOAD, artists=["A"], title="External"), dict(title="External", album="Senseless - EP"))["album"], "Senseless")

    def test_with_the_songs_own_record_the_link_and_cover_are_the_records(self):
        entry = dict(url=UPLOAD, artists=["A"], title="Song")
        found = dict(status="ready", release=5, discogs="https://www.discogs.com/master/7", cover_url="https://i.discogs.com/5.jpg", year=1996, title="Song",
                     options=[dict(title="Song", gap=2)], album_why="Discogs says single")
        tags = bring.official_tags(entry, dict(title="Song", album="Song"), found)
        self.assertEqual((tags["discogs"], tags["cover_url"]), ("https://www.discogs.com/master/7", "https://i.discogs.com/5.jpg"))
        tags = bring.official_tags(entry, dict(title="Song", album="Song"), dict(found, options=[dict(title="Song", gap=200)]))
        self.assertEqual(tags["discogs"], UPLOAD, "another edit of it: the upload is what there is")

    def test_your_librarys_spelling_of_each_artist(self):
        with tempfile.TemporaryDirectory() as folder:
            log = os.path.join(folder, "log.csv")
            with open(log, "w", encoding="utf-8", newline="") as f:
                w = csv.writer(f)
                w.writerow(["status", "src", "artist", "title"])
                w.writerows([["ok", "1", "Nostrum & DJ X", "Baby"], ["failed", "2", "NOSTRUM", "Other"], ["ok", "3", "Swart", "Y"], ["ok", "4", "Dj X", "Z"],
                             ["ok", "5", "SWART", "W"], [tagwriter.TAKEN_BACK, "5", "SWART", "W"]])
            spelled = resolve.artist_spellings(log)
            self.assertEqual((spelled[keys.plain("NOSTRUM")], spelled[keys.plain("DJ X")]), (["Nostrum"], ["DJ X", "Dj X"]), "each way it's written, the newest last")
            self.assertEqual(spelled[keys.plain("Swart")], ["Swart"], "a song whose match was wrong doesn't count")
            self.assertEqual(resolve.artist_spellings(os.path.join(folder, "none.csv")), {})


if __name__ == "__main__":
    unittest.main()
