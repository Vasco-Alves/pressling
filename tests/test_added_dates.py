"""When a song came into your library ("Newest in your library", Recently added), and which log row tells its story, through the ways the log
records a song changing: written again under another name, taken out of the library and later put back, a rename that only changes capitals."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _no_real_settings  # noqa: E402,E702,F401  first of all: keeps the tests away from your own settings, music and token
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from pressling import tagwriter, webapp  # noqa: E402
from test_apply import Base  # noqa: E402
from test_webapp import write_mp3  # noqa: E402


class WhenItCame(Base):
    def setUp(self):
        super().setUp()
        self.paths = webapp.app_paths()

    def logged(self, date, status, src, dest, artist="", title="", notes=""):
        self.rows.append(dict({k: "" for k in tagwriter.LOG_FIELDS}, date=date, status=status, src=src, dest=dest, artist=artist, title=title, notes=notes))
        self.save_log()

    def put(self, name, artist, title):
        return write_mp3(os.path.join(self.lib, "Acid", f"{name}.mp3"), artist=artist, title=title, genre="Acid")

    def song(self, name):
        c = webapp.Collection(self.paths)
        c.refresh()
        return next(s for s in c.songs.values() if s["area"] == "library" and s["file"] == f"{name}.mp3")

    def test_a_song_taken_out_and_put_back_is_new_when_it_comes_back(self):
        dest = self.put("A - Song", "A", "Song")
        self.logged("2026-11-07T16:38:53", "ok", "C:/Spotify_Local/A - Song.mp3", dest, "A", "Song")
        self.logged("2026-11-07T16:41:57", "removed: back in review on your request", "C:/Spotify_Local/A - Song.mp3", dest, "A", "Song")
        self.logged("2026-12-02T17:57:23", "ok", "D:/Downloads/A - Song.mp3", dest, "A", "Song", "matched by hand")
        self.assertEqual(self.song("A - Song")["added"], "2026-12-02T17:57:23", "it was in Review for weeks: Oizia's Possession, Kiraforte")

    def test_a_song_written_again_under_another_name_keeps_the_day_it_came(self):
        old = os.path.join(self.lib, "Acid", "A - Song (Remastered).mp3")
        self.logged("2026-11-30T22:09:31", "ok", "D:/Downloads/A - Song (Remastered).mp3", old, "A", "Song (Remastered)")
        new = self.put("A - Song", "A", "Song")
        self.logged("2026-12-01T23:47:47", "ok", "D:/Downloads/A - Song (Remastered).mp3", new, "A", "Song", "matched by hand: as Discogs lists it")
        self.logged("2026-12-01T23:47:56", "removed: renamed to A - Song", "", old)
        self.assertEqual(self.song("A - Song")["added"], "2026-11-30T22:09:31")

    def test_a_rename_that_only_changes_capitals_keeps_the_new_copys_row(self):
        old = os.path.join(self.lib, "Acid", "A - Piano in Trance.mp3")
        self.logged("2026-11-30T22:09:31", "ok", "D:/Downloads/A - Piano in Trance.mp3", old, "A", "Piano in Trance", "matched automatically")
        new = self.put("A - Piano In Trance", "A", "Piano In Trance")  # on Windows the very same file as the old name
        self.logged("2026-12-01T23:47:47", "ok", "D:/Downloads/A - Piano in Trance.mp3", new, "A", "Piano In Trance", "matched by hand: as Discogs lists it")
        self.logged("2026-12-01T23:47:56", "removed: renamed to A - Piano In Trance", "", old)
        song = self.song("A - Piano In Trance")
        self.assertEqual(song["notes"], "matched by hand: as Discogs lists it", "not the old name's empty 'removed' row: Cyclone Tracy showed as unchecked")
        self.assertEqual(song["added"], "2026-11-30T22:09:31")

    def test_a_song_set_aside_for_good_says_so(self):
        dest = self.put("A - Song", "A", "Song")
        self.logged("2026-11-07T16:38:53", "ok", "C:/Spotify_Local/A - Song.mp3", dest, "A", "Song")
        self.logged("2026-11-08T10:00:00", "removed: not worth keeping (set aside in X)", "C:/Spotify_Local/A - Song.mp3", dest, "A", "Song")
        c = webapp.Collection(self.paths)
        c.refresh()
        self.assertTrue(c.log_latest[webapp.norm(dest)]["status"].startswith("removed: not worth keeping"), "the row of the same name still says it left")


if __name__ == "__main__":
    unittest.main()
