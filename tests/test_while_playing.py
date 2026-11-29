"""A song that's playing can still be swapped for a better copy, moved to another genre or set aside. On Windows a file that's open can't
be moved, and the app keeps a song open for as long as it sends it to the browser: so it opens songs in a way that lets them go
(folders.open_shared), a move tries again for a moment when another program has the file open just then, and a swap says plainly when one
keeps it open."""
import os
import shutil
import sys
import tempfile
import threading
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _no_real_settings  # noqa: E402,E702,F401  first of all: keeps the tests away from your own settings, music and token
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from music_curator import apply, folders, swap  # noqa: E402
import test_webapp  # noqa: E402  (as a module, so its own tests aren't run again from here)
from test_swap import LINK, WithASong  # noqa: E402
from test_webapp import write_mp3  # noqa: E402


class Busy(PermissionError):
    winerror = 32  # what Windows says when another program has the file open


class OpenToPlay(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.song = os.path.join(self.tmp.name, "A - Song.mp3")
        with open(self.song, "wb") as f:
            f.write(b"the old copy" * 1000)

    def test_a_song_open_to_play_can_be_moved_and_goes_on_being_read(self):
        aside = os.path.join(self.tmp.name, "Set aside", "A - Song.mp3")
        os.makedirs(os.path.dirname(aside))
        with folders.open_shared(self.song) as playing:
            self.assertEqual(playing.read(12), b"the old copy")
            os.rename(self.song, aside)  # on Windows this is what failed while a song played
            with open(self.song, "wb") as f:
                f.write(b"the new copy")  # the better copy, in its place
            self.assertEqual(playing.read(), b"the old copy" * 999)  # the rest of the copy that was opened
        with open(self.song, "rb") as f:
            self.assertEqual(f.read(), b"the new copy")

    def test_one_that_isnt_there_says_so_as_usual(self):
        with self.assertRaises(FileNotFoundError):
            folders.open_shared(os.path.join(self.tmp.name, "gone.mp3"))

    def test_only_another_program_holding_on_counts_as_in_use(self):
        self.assertTrue(folders.in_use(Busy(13, "The process cannot access the file because it is being used by another process")))
        self.assertFalse(folders.in_use(PermissionError(13, "Access is denied")))
        self.assertFalse(folders.in_use(FileNotFoundError(2, "No such file")))


class SentToTheBrowser(unittest.TestCase):
    """While a song plays the app is sending it to the browser, and meanwhile it can be swapped or moved."""
    setUp, serve, request = test_webapp.App.setUp, test_webapp.App.serve, test_webapp.App.request

    def test_a_song_being_sent_can_be_moved_and_the_copy_that_was_opened_comes_whole(self):
        sid = self.by_title["Song"]["id"]
        with open(self.song, "rb") as f:
            old = f.read()
        real, sending, moved, got = folders.open_shared, threading.Event(), threading.Event(), {}

        def held(path):  # the song is open, and on its way, when it's moved
            f = real(path)
            read = f.read

            def slowly(n=-1):
                chunk = read(n)
                sending.set()
                moved.wait(10)
                return chunk
            f.read = slowly
            return f
        port = self.serve()
        with mock.patch.object(folders, "open_shared", held):
            listener = threading.Thread(target=lambda: got.update(body=self.request(port, "GET", f"/audio/{sid}")[1]))
            listener.start()
            self.assertTrue(sending.wait(10), "the song wasn't opened the way that lets it be moved")
            aside = os.path.join(self.tmp.name, "Set aside", "Artist - Song.mp3")
            os.makedirs(os.path.dirname(aside))
            try:
                os.rename(self.song, aside)  # on Windows this is what failed while the song played
                write_mp3(self.song, frames=20)  # the better copy, in its place
            finally:
                moved.set()
            listener.join(10)
        self.assertEqual(got.get("body"), old)


class Moving(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.src, self.dst = os.path.join(self.tmp.name, "A - B.mp3"), os.path.join(self.tmp.name, "Set aside", "A - B.mp3")
        with open(self.src, "wb") as f:
            f.write(b"all of the song")
        patcher = mock.patch.object(apply, "IN_USE_WAIT_S", 0)
        patcher.start()
        self.addCleanup(patcher.stop)

    def held(self, times, error=Busy):
        """Another program has the song open for the first `times` tries."""
        real, tries = shutil.move, []

        def move(src, dst, copy_function):
            tries.append(src)
            if len(tries) <= times:
                raise error(13, "The process cannot access the file because it is being used by another process")
            return real(src, dst, copy_function=copy_function)
        return mock.patch.object(apply.shutil, "move", move), tries

    def test_a_song_held_for_a_moment_is_moved_once_it_is_let_go(self):
        patch, tries = self.held(2)
        with patch:
            apply._move(self.src, self.dst)
        self.assertEqual(len(tries), 3)
        self.assertFalse(os.path.exists(self.src))
        with open(self.dst, "rb") as f:
            self.assertEqual(f.read(), b"all of the song")

    def test_a_song_kept_open_stays_where_it_was_and_the_error_says_why(self):
        patch, tries = self.held(99)
        with patch, self.assertRaises(PermissionError) as no:
            apply._move(self.src, self.dst)
        self.assertTrue(folders.in_use(no.exception))
        self.assertEqual(len(tries), apply.IN_USE_TRIES)
        self.assertTrue(os.path.exists(self.src))
        self.assertFalse(os.path.exists(os.path.dirname(self.dst)), "not even the folder made for it is left")

    def test_other_errors_are_not_tried_again(self):
        patch, tries = self.held(99, PermissionError)
        with patch, self.assertRaises(PermissionError):
            apply._move(self.src, self.dst)
        self.assertEqual(len(tries), 1)


class SwappingWhileItPlays(WithASong):
    def test_a_song_thats_playing_is_swapped_all_the_same(self):
        with folders.open_shared(self.song) as playing:
            self.assertEqual(playing.read(10), self.before[:10])
            result = swap.swap_in(self.paths, self.song, self.new, LINK)
            self.assertEqual(playing.read(), self.before[10:])  # what was playing goes on to its end, from your copy
        self.assertEqual(os.path.normcase(result["dest"]), os.path.normcase(self.song))
        self.assertEqual(self.sound(self.song), self.sound(self.new))
        self.assertEqual(len(self.aside()), 1)

    def test_one_another_program_keeps_open_is_left_and_it_says_so(self):
        with mock.patch.object(apply.shutil, "move", side_effect=Busy(13, "in use")), mock.patch.object(apply, "IN_USE_WAIT_S", 0), \
                self.assertRaises(swap.Fail) as no:
            swap.swap_in(self.paths, self.song, self.new, LINK)
        self.assertIn("Another program has your copy open", str(no.exception))
        self.unchanged()
        self.assertEqual([dp for dp, _, _ in os.walk(os.path.join(self.app, "Set aside"))][1:], [], "no empty folders left in Set aside")


if __name__ == "__main__":
    unittest.main()
