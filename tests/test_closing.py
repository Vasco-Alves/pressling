"""Closing Pressling while Curate, a swap or a copy runs: each finishes the song in hand and stops, so nothing is left halfway. And what a write left
in the library when the app was killed halfway is tidied away at the next start."""
import os
import sys
import tempfile
import threading
import time
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _no_real_settings  # noqa: E402,E702,F401  first of all: keeps the tests away from your own settings, music and token
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from music_curator import tagwriter, webapp  # noqa: E402


def server_with_a_job(stops_after=0.2):
    """A server whose Curate is running: it holds the lock until told to stop, then takes a moment to finish the song in hand."""
    server = types.SimpleNamespace(curate_lock=threading.Lock(), export_lock=threading.Lock(), curate_stop=threading.Event(), export_stop=threading.Event(),
                                   finished=threading.Event())
    server.curate_lock.acquire()

    def job():
        server.curate_stop.wait(30)
        time.sleep(stops_after)
        server.finished.set()
        server.curate_lock.release()
    threading.Thread(target=job, daemon=True).start()
    return server


class Closing(unittest.TestCase):
    def test_a_running_job_is_told_to_stop_and_waited_for(self):
        server = server_with_a_job()
        t = time.monotonic()
        webapp._finish_jobs(server, 10)
        self.assertTrue(server.curate_stop.is_set())
        self.assertTrue(server.finished.is_set(), "closing waited for the song in hand")
        self.assertLess(time.monotonic() - t, 5)

    def test_one_that_doesnt_stop_is_waited_for_only_so_long(self):
        server = server_with_a_job(stops_after=3)
        t = time.monotonic()
        webapp._finish_jobs(server, 0.4)
        self.assertLess(time.monotonic() - t, 2)
        self.assertFalse(server.finished.is_set())

    def test_with_nothing_running_nothing_is_stopped_or_waited_for(self):
        server = types.SimpleNamespace(curate_lock=threading.Lock(), export_lock=threading.Lock(), curate_stop=threading.Event(), export_stop=None)
        webapp._finish_jobs(server, 10)
        self.assertFalse(server.curate_stop.is_set())

    def test_a_server_with_only_curates_lock_is_fine(self):  # (as some tests make one)
        webapp._finish_jobs(types.SimpleNamespace(curate_lock=threading.Lock()), 1)


class LeftInTheLibrary(unittest.TestCase):
    def setUp(self):
        self.lib = tempfile.mkdtemp(prefix="pressling-sweep-")
        self.addCleanup(__import__("shutil").rmtree, self.lib, True)
        os.makedirs(os.path.join(self.lib, "Acid"))

    def put(self, name, hours_old=0):
        path = os.path.join(self.lib, "Acid", name)
        with open(path, "wb") as f:
            f.write(b"x")
        if hours_old:
            then = time.time() - hours_old * 3600
            os.utime(path, (then, then))
        return path

    def test_an_old_half_write_goes_and_everything_else_stays(self):
        old, young = self.put(".tmp_3.mp3", hours_old=2), self.put(".tmp_4.mp3")
        song, other = self.put("A - Song.mp3", hours_old=5), self.put(".tmp_notes.txt", hours_old=5)
        tagwriter.sweep_temps(self.lib)
        self.assertEqual([os.path.exists(p) for p in (old, young, song, other)], [False, True, True, True])

    def test_no_library_is_nothing(self):
        tagwriter.sweep_temps("")
        tagwriter.sweep_temps(None)


if __name__ == "__main__":
    unittest.main()
