"""Play counts and playlist places follow a song through a rename. The log says what each written song was called before: its download's name before
Curate wrote it under the record's, or the name it had before it was renamed. Counts and playlist entries kept under that older name are the song's."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _no_real_settings  # noqa: E402,E702,F401  first of all: keeps the tests away from your own settings, music and token
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from pressling import own_playlists, tagwriter, webapp  # noqa: E402
from test_apply import Base  # noqa: E402
from test_webapp import write_mp3  # noqa: E402

OLD = webapp.name_key("Unreal Tournament OST", "Organic")
NEW = webapp.name_key("Alexander Brandon", "Organic")


class Renamed(Base):
    def setUp(self):
        super().setUp()
        self.paths = webapp.app_paths()
        self.counts = os.path.join(self.app, "plays.json")

    def row(self, src, src_artist, src_title, dest, artist, title, status="ok"):
        self.rows.append(dict({k: "" for k in tagwriter.LOG_FIELDS}, date="2026-11-22T22:02:08", status=status, src=src, src_artist=src_artist,
                              src_title=src_title, dest=dest, artist=artist, title=title))
        self.save_log()

    def library_song(self, folder, artist, title):
        return write_mp3(os.path.join(self.lib, folder, f"{artist} - {title}.mp3"), artist=artist, title=title, genre=folder)

    def plays(self, counts):
        with open(self.counts, "w", encoding="utf-8") as f:
            json.dump(counts, f)

    def kept(self):
        with open(self.counts, encoding="utf-8") as f:
            return json.load(f)

    def collection(self):
        c = webapp.Collection(self.paths)
        c.refresh()
        return c

    def song(self, c, title, area="library"):
        return next(s for s in c.songs.values() if s["title"] == title and s["area"] == area)

    def renamed_organic(self):
        new = self.library_song("Game OST", "Alexander Brandon", "Organic")
        self.row("C:/Set aside/Unreal Tournament OST - Organic.mp3", "Unreal Tournament OST", "Organic", new, "Alexander Brandon", "Organic")
        return new

    def test_a_renamed_song_keeps_its_count_and_the_next_play_folds_it_in(self):
        self.renamed_organic()
        self.plays({OLD: dict(song="Unreal Tournament OST - Organic", plays=3, first="2026-11-01T10:00:00", last="2026-11-20T10:00:00")})
        c = self.collection()
        self.assertEqual(self.song(c, "Organic")["plays"], 3)
        self.assertEqual(c.played(self.song(c, "Organic")["id"])["plays"], 4)
        self.assertEqual(self.kept(), {NEW: dict(self.kept()[NEW], plays=4, first="2026-11-01T10:00:00", song="Alexander Brandon - Organic")})

    def test_the_times_of_its_plays_follow_it_too(self):
        self.renamed_organic()
        self.plays({OLD: dict(song="Unreal Tournament OST - Organic", plays=3, first="2026-11-01T10:00:00", last="2026-11-20T10:00:00", times=["2026-11-20T10:00:00"])})
        c = self.collection()
        c.played(self.song(c, "Organic")["id"])
        kept = self.kept()[NEW]
        self.assertEqual((len(kept["times"]), kept["times"][0], kept["earlier"]), (2, "2026-11-20T10:00:00", ["2026-11-01T10:00:00"]))
        self.assertEqual([p["at"] for p in c.history()["plays"]][1:], ["2026-11-20T10:00:00", "2026-11-01T10:00:00"])

    def test_plays_under_both_names_are_one_history(self):
        self.renamed_organic()
        self.plays({OLD: dict(song="Unreal Tournament OST - Organic", plays=2, first="2026-11-01T10:00:00", last="2026-11-02T10:00:00"),
                    NEW: dict(song="Alexander Brandon - Organic", plays=1, first="2026-11-03T10:00:00", last="2026-11-03T10:00:00", times=["2026-11-03T10:00:00"])})
        c = self.collection()
        organic, heard = self.song(c, "Organic")["id"], c.history()
        self.assertEqual([(p["at"], p["id"]) for p in heard["plays"]], [("2026-11-03T10:00:00", organic), ("2026-11-02T10:00:00", organic), ("2026-11-01T10:00:00", organic)])
        self.assertEqual((heard["since"], self.song(c, "Organic")["plays"]), ("2026-11-03T10:00:00", 3))

    def test_plays_of_a_download_count_for_the_song_curate_wrote_from_it(self):
        download = write_mp3(os.path.join(self.inbox, "The Martian - Star Dancer (Vinyl Rip).mp3"), artist="", title="", album="", genre="", year="", discogs="")
        written = self.library_song("Techno", "The Martian", "Star Dancer")
        self.row(download, "", "", written, "The Martian", "Star Dancer")
        self.plays({webapp.name_key("The Martian", "Star Dancer (Vinyl Rip)"): dict(song="The Martian - Star Dancer (Vinyl Rip)", plays=2, first="2026-11-26T10:00:00", last="2026-11-26T10:05:00")})
        c = self.collection()
        self.assertEqual((self.song(c, "Star Dancer")["plays"], self.song(c, "Star Dancer (Vinyl Rip)", "inbox")["plays"]), (2, 0))

    def test_a_song_in_your_library_under_the_old_name_keeps_its_own_count(self):
        self.renamed_organic()
        self.library_song("Game OST", "Unreal Tournament OST", "Organic")  # another song under that name today
        self.plays({OLD: dict(song="Unreal Tournament OST - Organic", plays=5, first="", last="2026-11-20T10:00:00")})
        c = self.collection()
        self.assertEqual([self.song(c, "Organic")["plays"] for _ in range(1)], [self.song(c, "Organic")["plays"]])
        counts = sorted((s["artist"], s["plays"]) for s in c.songs.values())
        self.assertEqual(counts, [("Alexander Brandon", 0), ("Unreal Tournament OST", 5)])

    def test_a_match_taken_back_out_leaves_its_downloads_count_where_it_was(self):
        download = write_mp3(os.path.join(self.inbox, "X - Thing.mp3"), artist="", title="", album="", genre="", year="", discogs="")
        self.row(download, "", "", os.path.join(self.lib, "Acid", "Wrong - Match.mp3"), "Wrong", "Match")  # written, then taken out: the file isn't there
        self.plays({webapp.name_key("X", "Thing"): dict(song="X - Thing", plays=4, first="", last="2026-11-20T10:00:00")})
        self.assertEqual(self.song(self.collection(), "Thing", "inbox")["plays"], 4)

    def test_a_chain_of_names_ends_at_the_song(self):
        download = write_mp3(os.path.join(self.inbox, "a - first.mp3"), artist="", title="", album="", genre="", year="", discogs="")
        last = self.library_song("Acid", "C", "Third")
        self.row(download, "", "", os.path.join(self.lib, "Acid", "B - Second.mp3"), "B", "Second")
        self.row("C:/Set aside/B - Second.mp3", "B", "Second", last, "C", "Third")
        self.plays({webapp.name_key("a", "first"): dict(song="a - first", plays=1, first="", last="2026-11-01T10:00:00"),
                    webapp.name_key("B", "Second"): dict(song="B - Second", plays=2, first="", last="2026-11-02T10:00:00")})
        c = self.collection()
        self.assertEqual((self.song(c, "Third")["plays"], self.song(c, "Third")["played"]), (3, "2026-11-02T10:00:00"))

    def test_a_playlist_finds_a_renamed_song_under_its_name_now(self):
        new = self.renamed_organic()
        with open(webapp.own_lists_path(self.paths), "w", encoding="utf-8") as f:
            json.dump({"p1": dict(name="Games", entries=[dict(key=OLD, name="Unreal Tournament OST - Organic", file="Unreal Tournament OST - Organic.mp3")])}, f)
        c = self.collection()
        c._read_own()
        games = next(p for p in own_playlists.listed(c) if p["name"] == "Games")
        self.assertEqual((games["ids"], games["away"]), ([self.song(c, "Organic")["id"]], []))
        self.assertTrue(os.path.exists(new))

    def listed(self, c, entries):
        with open(webapp.own_lists_path(self.paths), "w", encoding="utf-8") as f:
            json.dump({"p1": dict(name="Mine", entries=entries)}, f)
        c._read_own()
        return next(p for p in own_playlists.listed(c) if p["name"] == "Mine")

    def test_a_playlist_follows_a_rename_though_the_download_still_has_the_old_name(self):
        download = write_mp3(os.path.join(self.inbox, "A - Song (Remastered).mp3"), artist="A", title="Song (Remastered)", album="", genre="", year="", discogs="")
        self.row(download, "A", "Song (Remastered)", os.path.join(self.lib, "Acid", "A - Song (Remastered).mp3"), "A", "Song (Remastered)")
        self.row(download, "A", "Song (Remastered)", self.library_song("Acid", "A", "Song"), "A", "Song")  # written again as the record has it; the old copy set aside
        c = self.collection()
        mine = self.listed(c, [dict(key=webapp.name_key("A", "Song (Remastered)"), name="A - Song (Remastered)", file="A - Song (Remastered).mp3")])
        self.assertEqual((mine["ids"], mine["away"]), ([self.song(c, "Song")["id"]], []), "the song you put in, not its download")

    def test_a_song_written_again_from_its_download_keeps_its_place_and_count(self):
        download = write_mp3(os.path.join(self.inbox, "Dj X - Woops (Original Remastered Mix).mp3"), artist="Dj X", title="Woops (Original Remastered Mix)", album="", genre="", year="", discogs="")
        self.row(download, "Dj X", "Woops (Original Remastered Mix)", os.path.join(self.lib, "Techno", "X - Woops (Original Remastered Mix).mp3"), "X", "Woops (Original Remastered Mix)")
        self.row(download, "Dj X", "Woops (Original Remastered Mix)", self.library_song("Techno", "D.J. X", "Woops"), "D.J. X", "Woops")
        old = webapp.name_key("X", "Woops (Original Remastered Mix)")
        self.plays({old: dict(song="X - Woops (Original Remastered Mix)", plays=3, first="", last="2026-11-30T10:00:00")})
        c = self.collection()
        mine = self.listed(c, [dict(key=old, name="X - Woops (Original Remastered Mix)", file="X - Woops (Original Remastered Mix).mp3")])
        self.assertEqual((mine["ids"], mine["away"], self.song(c, "Woops")["plays"]), ([self.song(c, "Woops")["id"]], [], 3),
                         "its name in your library before, which its download never had, is this song too")

    def test_the_key_of_a_file_the_log_names_is_the_one_the_page_works_out(self):
        self.assertEqual(webapp.tags_key("", "", "D:/Downloads\\The Martian - Stardancer.mp3"), webapp.name_key("The Martian", "Stardancer"))
        self.assertEqual(webapp.tags_key("A", "", "D:/x/Whatever.mp3"), webapp.name_key("A", "Whatever"))  # an artist and no title: the file's name is the title
        self.assertEqual(webapp.tags_key("Unknown", "Song", "D:/x/A - B.mp3"), webapp.text_key("A - B"))  # "Unknown" is no artist, as the reader has it


if __name__ == "__main__":
    unittest.main()
