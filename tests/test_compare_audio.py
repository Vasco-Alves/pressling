"""Comparing a song with the videos on its record: what it tells you, and what it never does. Nothing here reaches the network."""
import http.client
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _no_real_settings  # noqa: E402,E702,F401  first of all: keeps the tests away from your own settings, music and token
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from pressling import config, curate, discogs, fpcompare, samerec, videos, webapp  # noqa: E402
from test_apply import Base  # noqa: E402
from test_curate import KEY, LENGTH, WithDiscogs  # noqa: E402
from test_webapp import write_mp3  # noqa: E402

VIDEO, OTHER, THIRD, FOURTH = "abcdefghijk", "bbbbbbbbbbb", "ccccccccccc", "ddddddddddd"
URL = f"https://www.youtube.com/watch?v={VIDEO}"
FAR = "0:40"  # the test files run about 5 seconds, so a record listing this holds the song back
SONG = "A - Song"
FILE = SONG + ".mp3"
ONE_VIDEO = ((VIDEO, "A - Song", 5),)


class Comparing(WithDiscogs):
    def setUp(self):
        super().setUp()
        self.fetched, self.kept, self.there = [], [], []
        self.ber, self.items, self.video_secs, self.fetch_error, self.after_fetch = 0.1, 45, 5, None, None
        self.unreadable = lambda path: False
        for patcher in (mock.patch.object(samerec, "fetch_audio", self.fetch), mock.patch.object(videos.fpcompare, "fingerprint", self.fingerprint),
                        mock.patch.object(videos.fpcompare, "compare", lambda a, b: (self.ber, 0, self.items)), mock.patch.object(curate, "can_compare", return_value=True)):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.setting(True)

    def setting(self, on):
        patcher = mock.patch.dict(config.cfg()["curate"], {"compare_audio": on})
        patcher.start()
        self.addCleanup(patcher.stop)

    def fetch(self, video_id, folder, timeout=None, stopping=None):
        self.fetched.append(video_id)
        if self.after_fetch:
            self.after_fetch()
        if self.fetch_error:
            return {"error": self.fetch_error}
        path = os.path.join(folder, f"{video_id}.webm")
        with open(path, "wb") as f:
            f.write(b"audio")
        self.kept.append(path)
        return dict(id=video_id, file=path, duration=self.video_secs)

    def fingerprint(self, path, stopping=None):
        self.there.append(os.path.exists(path))
        return [] if self.unreadable(path) else [1, 2, 3]

    def record(self, tracks=(("A1", "Song", FAR),), linked=ONE_VIDEO, artist="A"):
        rid = self.fake.add(artist, "The Record", list(tracks))
        self.fake.releases[rid]["videos"] = [dict(uri=f"https://www.youtube.com/watch?v={v}", title=t, duration=d) for v, t, d in linked]
        return rid

    def check(self, name=FILE):
        return next(c for c in self.page_song(name)["checks"] if c["kind"] == "waiting")

    def strong_run(self):
        self.file(SONG)
        self.record()
        return self.run_it()[1]


class WhatItTellsYou(Comparing):
    def test_a_strong_match_never_adds_the_song(self):
        done = self.strong_run()
        self.assertEqual((done["added"], done["waiting"], done["strong"], self.in_library()), (0, 1, 1, []))

    def test_a_strong_match_shows_the_video_and_the_version(self):
        self.strong_run()
        self.assertEqual(self.check()["audio"], dict(strong=True, url=URL, option="A1|Song"))

    def test_the_reason_it_waits_stays_the_same(self):
        self.strong_run()
        self.assertIn("seconds shorter than the record", self.check()["why"])

    def test_no_match_says_how_many_were_compared(self):
        self.ber = 0.4
        self.file(SONG)
        self.record()
        _, done = self.run_it()
        self.assertEqual((done["strong"], self.check()["audio"]), (0, dict(strong=False, tried=1)))

    def test_a_record_with_no_videos_says_nothing(self):
        self.file(SONG)
        self.record(linked=())
        self.run_it()
        self.assertNotIn("audio", self.check())
        self.assertEqual(self.fetched, [])

    def test_several_versions_on_the_record_get_compared_too(self):
        self.file(SONG)
        self.record(tracks=(("A1", "Song (Barn Mix)", "0:05"), ("B1", "Song (Dub)", "0:05")), linked=((VIDEO, "A - Song (Dub)", 5),))
        _, done = self.run_it()
        self.assertEqual((done["added"], done["strong"]), (0, 1))
        self.assertEqual(self.check()["audio"]["option"], "B1|Song (Dub)")


class OnlyWhenItsWanted(Comparing):
    def test_a_song_the_rules_settle_goes_in_with_nothing_fetched(self):
        self.file(SONG)
        self.record(tracks=(("A1", "Song", LENGTH),))
        _, done = self.run_it()
        self.assertEqual((done["added"], self.fetched), (1, []))

    def test_off_fetches_nothing(self):
        self.setting(False)
        done = self.strong_run()
        self.assertEqual((done["waiting"], done["strong"], done["said"], self.fetched), (1, 0, "", []))
        self.assertNotIn("audio", self.check())

    def test_it_is_off_unless_someone_turns_it_on(self):
        self.assertIs(config.DEFAULTS["curate"]["compare_audio"], False)

    def test_only_a_real_true_turns_it_on(self):
        with mock.patch.dict(config.cfg()["curate"], {"compare_audio": "false"}):
            self.assertFalse(curate.compare_on())

    def test_with_no_ytdlp_curate_carries_on_and_says_so(self):
        with mock.patch.object(curate, "can_compare", return_value=False):
            done = self.strong_run()
        self.assertEqual((done["waiting"], self.fetched), (1, []))
        self.assertIn("yt-dlp", done["said"])

    def test_a_preview_fetches_nothing(self):
        self.file(SONG)
        self.record()
        self.run_it(dry_run=True)
        self.assertEqual(self.fetched, [])

    def test_a_different_artist_isnt_compared(self):
        self.file("Eve - Song")
        self.record(artist="Eve Nova")
        with mock.patch.object(discogs, "search", self.fake.everything):
            self.run_it()
        self.assertEqual(self.fetched, [])

    def test_a_song_already_in_the_library_isnt_compared(self):
        self.file(SONG)
        write_mp3(os.path.join(self.lib, "Acid", FILE), artist="A", title="Song", genre="Acid")
        self.record()
        self.run_it()
        self.assertEqual(self.fetched, [])

    def test_a_song_not_on_discogs_isnt_compared(self):
        self.file(SONG)
        self.run_it()
        self.assertEqual(self.fetched, [])


class WhichVideos(Comparing):
    def test_one_that_runs_much_longer_isnt_worth_fetching(self):
        self.file(SONG)
        self.record(linked=((VIDEO, "A - Song", 240),))
        self.run_it()
        self.assertEqual(self.fetched, [])

    def test_a_video_of_another_track_isnt_fetched(self):
        self.file(SONG)
        self.record(linked=((VIDEO, "A - Other Thing", 5),))
        self.run_it()
        self.assertEqual(self.fetched, [])

    def test_no_more_than_three_are_fetched(self):
        self.ber = 0.4
        self.file(SONG)
        self.record(linked=tuple((v, "A - Song", 5) for v in (VIDEO, OTHER, THIRD, FOURTH)))
        self.run_it()
        self.assertEqual(len(self.fetched), videos.MOST_TO_FETCH)

    def test_the_closest_in_length_goes_first(self):
        self.ber = 0.4
        self.file(SONG)
        self.record(linked=((VIDEO, "A - Song", 9), (OTHER, "A - Song", 5), (THIRD, "A - Song", 0)))
        self.run_it()
        self.assertEqual(self.fetched, [OTHER, VIDEO, THIRD])

    def test_it_stops_at_the_first_strong_match(self):
        self.file(SONG)
        self.record(linked=((VIDEO, "A - Song", 5), (OTHER, "A - Song", 5)))
        self.run_it()
        self.assertEqual(self.fetched, [VIDEO])


class WhatCountsAsStrong(unittest.TestCase):
    def test_same_length_and_matching_start_to_finish(self):
        self.assertTrue(videos.is_strong(0.1, 280, 300, 300))

    def test_a_few_seconds_of_silence_dont_matter(self):
        self.assertTrue(videos.is_strong(0.15, 280, 300, 304))

    def test_too_many_differences(self):
        self.assertFalse(videos.is_strong(0.2, 300, 300, 300))

    def test_a_shorter_edit_that_matches_for_as_long_as_it_lasts(self):
        self.assertFalse(videos.is_strong(0.05, 200, 200, 300))

    def test_matching_only_part_of_the_way(self):
        self.assertFalse(videos.is_strong(0.1, 120, 300, 300))

    def test_with_no_length_it_cant_be_sure(self):
        self.assertFalse(videos.is_strong(0.1, 300, 300, None))
        self.assertFalse(videos.is_strong(0.1, 300, 0, 300))


class NothingIsKept(Comparing):
    def left(self):
        return [os.path.join(where, name) for where, _, names in os.walk(config.path("work")) for name in names]

    def test_the_fetched_audio_is_there_for_the_comparison_and_gone_after(self):
        self.strong_run()
        self.assertEqual(self.there, [True, True])
        self.assertEqual([os.path.exists(p) for p in self.kept], [False])
        self.assertEqual(self.left(), [])

    def test_gone_even_when_comparing_blows_up(self):
        self.file(SONG)
        self.record()
        with mock.patch.object(videos.fpcompare, "compare", side_effect=ValueError("boom")):
            _, done = self.run_it()
        self.assertEqual((done["waiting"], self.left()), (1, []))

    def test_a_comparison_that_blows_up_keeps_the_songs_place_on_the_list(self):
        self.file(SONG)
        self.record()
        with mock.patch.object(videos, "linked", side_effect=OSError("no network")):
            self.run_it()
        self.assertIn("seconds shorter", self.check()["why"])
        self.assertTrue(self.check()["options"])


class OnceForEachFile(Comparing):
    def test_a_second_run_doesnt_fetch_again(self):
        self.strong_run()
        self.fetched.clear()
        _, done = self.run_it()
        self.assertEqual((self.fetched, done["strong"]), ([], 1))
        self.assertEqual(self.check()["audio"]["strong"], True)

    def test_no_match_isnt_fetched_again_either(self):
        self.ber = 0.4
        self.file(SONG)
        self.record()
        self.run_it()
        self.fetched.clear()
        self.run_it()
        self.assertEqual(self.fetched, [])

    def test_a_different_file_is_compared_again(self):
        path = self.file(SONG)
        self.record()
        self.run_it()
        self.fetched.clear()
        with open(path, "ab") as f:
            f.write(b"\xff" * 400)
        self.run_it()
        self.assertEqual(self.fetched, [VIDEO])

    def test_what_was_found_about_an_older_copy_isnt_shown(self):
        path = self.file(SONG)
        self.record()
        self.run_it()
        with open(path, "ab") as f:
            f.write(b"\xff" * 400)
        self.assertNotIn("audio", self.check())

    def test_a_video_that_couldnt_be_fetched_gets_another_go(self):
        self.fetch_error = "network"
        self.file(SONG)
        self.record()
        self.run_it()
        self.assertNotIn("audio", self.check())
        self.fetch_error, self.fetched[:] = None, []
        _, done = self.run_it()
        self.assertEqual((self.fetched, done["strong"]), ([VIDEO], 1))

    def test_what_was_found_stays_when_the_setting_goes_off(self):
        self.strong_run()
        self.setting(False)
        self.run_it()
        self.assertEqual(self.check()["audio"]["strong"], True)

    def test_after_telling_it_what_the_song_is_the_new_record_is_compared(self):
        self.file(SONG)
        self.record()
        self.run_it()
        self.fetched.clear()
        self.record(artist="B", linked=((OTHER, "B - Song", 5),))
        self.answer_for(SONG, "identify", "B - Song")
        self.run_it()
        self.assertEqual(self.fetched, [OTHER])
        self.assertEqual(self.check()["audio"]["url"], f"https://www.youtube.com/watch?v={OTHER}")


class WhenFetchingFails(Comparing):
    def many(self, n):
        for i in range(n):
            self.file(f"A - Song{i}")
            self.fake.releases[self.record(tracks=(("A1", f"Song{i}", FAR),), linked=())]["videos"] = [dict(uri=f"https://www.youtube.com/watch?v={chr(97 + i) * 11}", title=f"A - Song{i}", duration=5)]

    def test_it_gives_up_for_the_run_and_says_why(self):
        self.fetch_error = "blocked"
        self.many(8)
        _, done = self.run_it()
        self.assertEqual(len(self.fetched), curate.STOP_FETCHING_AFTER)
        self.assertEqual(done["waiting"], 8)
        self.assertIn("couldn't be fetched", done["said"])

    def test_stop_is_honoured_between_videos(self):
        self.ber = 0.4
        self.file(SONG)
        self.record(linked=((VIDEO, "A - Song", 5), (OTHER, "A - Song", 5)))
        stopping = threading.Event()
        self.after_fetch = stopping.set
        _, done = self.run_it(stopping=stopping)
        self.assertEqual(self.fetched, [VIDEO])
        self.assertNotIn("audio", self.check(), "half compared isn't an answer")
        self.assertEqual(done["waiting"], 1)

    def test_stopping_during_a_fetch_doesnt_count_against_the_videos(self):
        self.file(SONG)
        self.record()
        stopping = threading.Event()
        self.after_fetch = stopping.set
        self.fetch_error = "stopped"
        run, _ = self.run_it(stopping=stopping)
        self.assertEqual(run.fetch_fails, 0)

    def test_files_of_yours_that_cant_be_read_dont_blame_the_videos(self):
        self.unreadable = lambda path: True
        self.many(8)
        _, done = self.run_it()
        self.assertEqual((self.fetched, done["said"]), ([], ""))


class WhenThereIsNoFingerprint(Comparing):
    def yours(self, path):
        return path.endswith(".mp3")

    def theirs(self, path):
        return path.endswith(".webm")

    def test_your_own_file_is_no_answer_and_nothing_is_fetched(self):
        self.unreadable = self.yours
        self.file(SONG)
        self.record()
        self.run_it()
        self.assertEqual(self.fetched, [])
        self.assertNotIn("audio", self.check())

    def test_your_own_file_gets_another_go(self):
        self.unreadable = self.yours
        self.file(SONG)
        self.record()
        self.run_it()
        self.unreadable = lambda path: False
        _, done = self.run_it()
        self.assertEqual((self.fetched, done["strong"]), ([VIDEO], 1))

    def test_a_video_that_cant_be_heard_isnt_counted_as_compared(self):
        self.unreadable = self.theirs
        self.file(SONG)
        self.record()
        self.run_it()
        self.assertNotIn("audio", self.check())

    def test_a_video_that_cant_be_heard_gets_another_go(self):
        self.ber = 0.4
        self.unreadable = self.theirs
        self.file(SONG)
        self.record()
        self.run_it()
        self.unreadable, self.fetched[:] = (lambda path: False), []
        self.run_it()
        self.assertEqual(self.fetched, [VIDEO])
        self.assertEqual(self.check()["audio"], dict(strong=False, tried=1))

    def test_one_video_heard_and_one_not_is_still_no_final_answer(self):
        self.ber = 0.4
        self.unreadable = lambda path: path.endswith(f"{OTHER}.webm")
        self.file(SONG)
        self.record(linked=((VIDEO, "A - Song", 5), (OTHER, "A - Song", 5)))
        self.run_it()
        self.assertNotIn("audio", self.check())


class EndingAProgram(unittest.TestCase):
    SLEEPS = [sys.executable, "-c", "import time; time.sleep(30)"]

    def setUp(self):
        patcher = mock.patch.object(fpcompare, "CHECK_EVERY_S", 0.02)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.started = time.monotonic()

    def quickly(self):
        self.assertLess(time.monotonic() - self.started, 15, "it should have been ended, not left to finish its 30 seconds")

    def helper(self, code):
        """A stand-in for the yt-dlp helper, so the real way of starting it is what gets tested."""
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        with open(os.path.join(folder, "ytdlp_helper.py"), "w", encoding="utf-8") as f:
            f.write(code)
        for patcher in (mock.patch.object(samerec, "HERE", folder), mock.patch.object(samerec, "ytdlp_python", return_value=sys.executable)):
            patcher.start()
            self.addCleanup(patcher.stop)
        return folder

    def test_it_hands_back_what_the_program_said(self):
        said = fpcompare.run_or_give_up([sys.executable, "-c", "import sys; print('out'); print('err', file=sys.stderr)"], 30, text=True, encoding="utf-8")
        self.assertEqual([part.strip() for part in said], ["out", "err"])

    def test_one_that_runs_too_long_is_ended(self):
        with self.assertRaisesRegex(fpcompare.GaveUp, "too long"):
            fpcompare.run_or_give_up(self.SLEEPS, timeout=0.1)
        self.quickly()

    def test_stop_ends_it_without_waiting_for_the_time_limit(self):
        stopping = threading.Event()
        timer = threading.Timer(0.1, stopping.set)
        timer.start()
        self.addCleanup(timer.cancel)
        with self.assertRaisesRegex(fpcompare.GaveUp, "stopped"):
            fpcompare.run_or_give_up(self.SLEEPS, timeout=30, stopping=stopping)
        self.quickly()

    def test_a_fetch_that_hangs_comes_back_as_an_error(self):
        folder = self.helper("import time; time.sleep(30)")
        self.assertEqual(samerec.fetch_audio("x", folder, timeout=0.1), {"error": "it took too long"})
        self.quickly()

    def test_a_fetch_stopped_partway_comes_back_as_an_error(self):
        folder = self.helper("import time; time.sleep(30)")
        stopping = threading.Event()
        stopping.set()
        self.assertEqual(samerec.fetch_audio("x", folder, stopping=stopping), {"error": "stopped"})
        self.quickly()

    def test_a_fetch_still_reads_the_helpers_answer(self):
        folder = self.helper("print('progress'); print('{\"id\": \"x\", \"file\": \"a.webm\"}')")
        self.assertEqual(samerec.fetch_audio("x", folder, timeout=30), dict(id="x", file="a.webm"))

    def test_a_fetch_with_no_answer_says_what_went_wrong(self):
        folder = self.helper("import sys; print('no such video', file=sys.stderr)")
        self.assertIn("no such video", samerec.fetch_audio("x", folder, timeout=30)["error"])

    def refusing(self, times, error="ERROR: unable to download video data: HTTP Error 403: Forbidden"):
        """A helper that gets this error so many times, then the audio. Returns its folder, and what says how often it was asked."""
        folder = self.helper("import json, os, sys\nruns = os.path.join(sys.argv[3], 'runs.txt')\nwith open(runs, 'a') as f:\n    f.write('x')\n"
                             f"print(json.dumps(dict(id='x', error={error!r}) if os.path.getsize(runs) <= {times} else dict(id='x', file='a.webm')))")
        patcher = mock.patch.object(samerec, "WAITS_S", (0, 0, 0))
        patcher.start()
        self.addCleanup(patcher.stop)
        return folder, lambda: os.path.getsize(os.path.join(folder, "runs.txt"))

    def test_a_refused_fetch_is_asked_for_again(self):
        folder, asked = self.refusing(2)
        self.assertEqual(samerec.fetch_audio("x", folder, timeout=30), dict(id="x", file="a.webm"))
        self.assertEqual(asked(), 3)

    def test_a_fetch_refused_every_time_comes_back_with_the_error(self):
        folder, asked = self.refusing(9)
        self.assertIn("403", samerec.fetch_audio("x", folder, timeout=30)["error"])
        self.assertEqual(asked(), 4)

    def test_a_check_for_robots_is_never_asked_again(self):
        folder, asked = self.refusing(9, "ERROR: [youtube] x: Sign in to confirm you're not a bot")
        self.assertIn("not a bot", samerec.fetch_audio("x", folder, timeout=30)["error"])
        self.assertEqual(asked(), 1)

    def test_each_further_try_waits_first(self):
        with mock.patch.object(samerec, "WAITS_S", (0.1, 0.2)):
            self.assertEqual(list(samerec.tries()), [1, 2, 3])
        self.assertGreaterEqual(time.monotonic() - self.started, 0.3)

    def test_stop_ends_the_wait_for_the_next_try(self):
        stopping, asked = threading.Event(), []
        with mock.patch.object(samerec, "WAITS_S", (30, 30)):
            for n in samerec.tries(stopping):
                asked.append(n)
                timer = threading.Timer(0.1, stopping.set)
                timer.start()
                self.addCleanup(timer.cancel)
        self.assertEqual(asked, [1])
        self.quickly()

    def test_a_program_that_isnt_there_is_an_error_not_a_crash(self):
        with mock.patch.object(samerec, "ytdlp_python", return_value=os.path.join(tempfile.gettempdir(), "no_such_python_here")):
            self.assertIn("error", samerec.fetch_audio("x", tempfile.gettempdir(), timeout=30))

    def test_a_fingerprint_that_hangs_is_no_fingerprint(self):
        with mock.patch.object(fpcompare, "run_or_give_up", side_effect=fpcompare.GaveUp("it took too long")):
            self.assertEqual(fpcompare.fingerprint("a.mp3"), [])


class TheHelperWritesUtf8(unittest.TestCase):
    """yt-dlp's warnings name videos, and a pipe's own default on Windows is the ANSI code page: a "’" came back as a byte UTF-8 can't read,
    and what the helper said was lost. The real helper is run here, with a stand-in for yt-dlp beside it."""
    STAND_IN = """
class YoutubeDL:
    def __init__(self, opts): self.opts = opts
    def __enter__(self): return self
    def __exit__(self, *exc): return False
    def extract_info(self, url, download=False):
        self.opts["logger"].warning("Can\\u2019t play this one")
        return {"entries": [{"id": "abcdefghijk", "title": "It\\u2019s A Song", "channel": "Someone", "duration": 300, "view_count": 5}]}
"""

    def test_what_it_says_comes_back_as_utf8(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        shutil.copy(os.path.join(os.path.dirname(samerec.__file__), "ytdlp_helper.py"), folder)
        with open(os.path.join(folder, "yt_dlp.py"), "w", encoding="utf-8") as f:
            f.write(self.STAND_IN)
        # -E -s leave out your settings as -I does, but keep the helper's folder on the path, where the stand-in is
        said = subprocess.run([sys.executable, "-E", "-s", os.path.join(folder, "ytdlp_helper.py"), "search", "a song", "1"], capture_output=True, timeout=60)
        self.assertIn("Can’t play this one", said.stderr.decode("utf-8"))  # strictly: anything else isn't UTF-8
        self.assertEqual(json.loads(said.stdout.decode("utf-8"))[0]["title"], "It’s A Song")


class WhichVersionTheVideoIs(unittest.TestCase):
    OPTIONS = [dict(pos="A1", title="Song (Barn Mix)", dur="7:00"), dict(pos="B1", title="Song (Dub)", dur="6:00")]

    def video(self, title, duration=None):
        return dict(title=title, duration=duration)

    def test_the_only_version_on_the_record(self):
        self.assertEqual(curate.version_on_video(self.video("Anything"), self.OPTIONS[:1]), "A1|Song (Barn Mix)")

    def test_named_in_the_videos_title(self):
        self.assertEqual(curate.version_on_video(self.video("A - Song (Dub)", 420), self.OPTIONS), "B1|Song (Dub)")

    def test_told_by_the_videos_length(self):
        self.assertEqual(curate.version_on_video(self.video("A - Song", 361), self.OPTIONS), "B1|Song (Dub)")

    def test_when_the_video_doesnt_say(self):
        self.assertEqual(curate.version_on_video(self.video("A - Song [HD]", 500), self.OPTIONS), "")

    def test_when_two_versions_are_equally_long(self):
        same = [dict(o, dur="6:00") for o in self.OPTIONS]
        self.assertEqual(curate.version_on_video(self.video("A - Song", 360), same), "")


class YouDecide(Comparing):
    def test_picking_the_version_adds_it_with_the_evidence_in_the_log(self):
        self.strong_run()
        self.answer_for(SONG, "pick", "A1|Song")
        _, done = self.run_it()
        self.assertEqual((done["added"], self.in_library()), (1, ["Acid/A - Song.mp3"]))
        notes = self.log_rows()[-1]["notes"]
        self.assertIn(curate.PICK_NOTE, notes)
        self.assertIn(URL, notes)
        collection = webapp.Collection(self.paths)
        collection.refresh()
        self.assertEqual(next(s for s in collection.songs.values() if s["area"] == "library")["trust"], "auto", "a person picked it, but nobody has double-checked it")

    def test_picking_another_version_doesnt_claim_the_match(self):
        self.file(SONG)
        self.record(tracks=(("A1", "Song (Barn Mix)", "0:05"), ("B1", "Song (Dub)", "0:05")), linked=((VIDEO, "A - Song (Dub)", 5),))
        self.run_it()
        self.answer_for(SONG, "pick", "A1|Song (Barn Mix)")
        self.run_it()
        self.assertNotIn(URL, self.log_rows()[-1]["notes"])

    def test_leaving_it_for_now_adds_nothing(self):
        self.strong_run()
        self.answer_for(SONG, "keep")
        _, done = self.run_it()
        self.assertEqual((done["added"], self.in_library()), (0, []))

    def _edit_waiting(self, change):
        path = webapp.curated_path(self.paths)
        with open(path, encoding="utf-8") as f:
            saved = json.load(f)
        change(saved["songs"][KEY.format(SONG)]["audio"])
        with open(path, "w", encoding="utf-8") as f:
            json.dump(saved, f)

    def test_a_link_that_isnt_a_video_never_reaches_the_page(self):
        self.strong_run()
        self._edit_waiting(lambda audio: audio["match"].update(url="javascript:alert(1)"))
        self.assertNotIn("audio", self.check())

    def test_a_hand_edited_answer_of_the_wrong_shape_is_ignored(self):
        self.strong_run()
        self._edit_waiting(lambda audio: audio.update(match="yes"))
        self.assertNotIn("audio", self.check())


class WhatItNeeds(unittest.TestCase):
    def answers(self, muxers="chromaprint", imported=0):
        def run(command, **_):
            return subprocess.CompletedProcess(command, imported if "import yt_dlp" in command else 0, stdout=muxers)
        return run

    def can(self, **kw):
        with mock.patch.object(curate.shutil, "which", return_value="ffmpeg"), mock.patch.object(curate.subprocess, "run", self.answers(**kw)):
            return curate.can_compare()

    def test_both_there(self):
        self.assertTrue(self.can())

    def test_no_chromaprint_in_ffmpeg(self):
        self.assertFalse(self.can(muxers="mp3 wav"))

    def test_no_ytdlp(self):
        self.assertFalse(self.can(imported=1))

    def test_no_ffmpeg(self):
        with mock.patch.object(curate.shutil, "which", return_value=None):
            self.assertFalse(curate.can_compare())

    def test_a_python_that_isnt_there(self):
        with mock.patch.object(curate.shutil, "which", return_value="ffmpeg"), mock.patch.object(curate.subprocess, "run", side_effect=OSError("missing")):
            self.assertFalse(curate.can_compare())

    def test_a_python_that_hangs(self):
        with mock.patch.object(curate.shutil, "which", return_value="ffmpeg"), mock.patch.object(curate.subprocess, "run", side_effect=subprocess.TimeoutExpired("x", 1)):
            self.assertFalse(curate.can_compare())


class TheSetting(Base):
    def setUp(self):
        super().setUp()
        self.server = webapp.Server(("127.0.0.1", 0), webapp.Handler)
        self.server.settings_lock = threading.Lock()
        self.port = self.server.server_address[1]
        self.server.collection, self.server.hosts = webapp.Collection(webapp.app_paths()), {f"127.0.0.1:{self.port}"}
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        patcher = mock.patch.object(curate, "can_compare", return_value=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def call(self, method, route, body=None, headers=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        c.request(method, route, body=None if body is None else json.dumps(body), headers={"Content-Type": "application/json", **(headers or {})})
        r = c.getresponse()
        raw = r.read()
        c.close()
        return r.status, json.loads(raw) if raw.startswith(b"{") else raw

    def saved(self):
        with open(self.cfg, encoding="utf-8") as f:
            return f.read()

    def test_it_starts_off(self):
        self.assertEqual(self.call("GET", "/api/settings/compare"), (200, dict(available=True, on=False)))

    def test_the_page_can_tell_when_it_isnt_available(self):
        with mock.patch.object(curate, "can_compare", return_value=False):
            self.assertEqual(self.call("GET", "/api/settings/compare")[1]["available"], False)

    def test_turning_it_on_is_saved_and_takes_effect(self):
        self.assertEqual(self.call("POST", "/api/settings/compare", dict(on=True)), (200, dict(on=True)))
        self.assertIn("compare_audio = true", self.saved())
        self.assertTrue(curate.compare_on())
        config.load(self.cfg)
        self.assertTrue(curate.compare_on(), "still on after a restart")

    def test_turning_it_off_again(self):
        self.call("POST", "/api/settings/compare", dict(on=True))
        self.call("POST", "/api/settings/compare", dict(on=False))
        self.assertIn("compare_audio = false", self.saved())
        self.assertFalse(curate.compare_on())

    def test_the_rest_of_the_settings_stay_as_they_were(self):
        before = self.saved()
        self.call("POST", "/api/settings/compare", dict(on=True))
        self.assertTrue(self.saved().startswith(before.rstrip()))

    def test_a_comment_on_the_line_stays(self):
        out = config.edit_table("[curate]\ncompare_audio = false   # keep me\n", "curate", dict(compare_audio=True))
        self.assertEqual(out, "[curate]\ncompare_audio = true   # keep me\n")

    def test_only_true_or_false_will_do(self):
        for wrong in ("true", 1, None, []):
            with self.subTest(wrong):
                self.assertEqual(self.call("POST", "/api/settings/compare", dict(on=wrong))[0], 400)
        self.assertNotIn("compare_audio", self.saved())

    def test_another_site_cant_turn_it_on(self):
        self.assertEqual(self.call("POST", "/api/settings/compare", dict(on=True), headers={"Origin": "http://evil.example"})[0], 403)
        self.assertNotIn("compare_audio", self.saved())

    def test_a_settings_file_it_cant_read_is_left_alone(self):
        with open(self.cfg, "w", encoding="utf-8") as f:
            f.write("this is = not [valid")
        status, answer = self.call("POST", "/api/settings/compare", dict(on=True))
        self.assertEqual(status, 400)
        self.assertIn("Couldn't save", answer["error"])
        self.assertEqual(self.saved(), "this is = not [valid")


def chunks(*found):
    """fpdrift's rows: where each 20-second piece of the copy (t_a) is found in the reference (t_b), and how closely (ber)."""
    return [dict(t_a=a, t_b=b, ber=ber) for a, b, ber in found]


# Samarkande's Daydream, an edit about a minute shorter, sped up 9% with its pitch kept, once the tempo is undone. The track repeats itself, so a
# piece is often found in an earlier repeat: the pieces of the copy are in the reference, but not in one line.
DAYDREAM = chunks((0, 403.1, 0.263), (20, 18.4, 0.164), (40, 38.4, 0.173), (60, 58.2, 0.167), (80, 78.1, 0.291), (100, 214.3, 0.269), (120, 211.9, 0.286),
                  (140, 216.3, 0.298), (159, 157.6, 0.264), (179, 177.4, 0.235), (199, 36.8, 0.143), (219, 56.7, 0.155), (239, 76.5, 0.29), (259, 216.8, 0.303),
                  (279, 116.2, 0.301), (299, 136.1, 0.29), (319, 156.0, 0.258), (339, 175.9, 0.216))
# Acid Ted 2000 against Respec', the other side of its record: they share a loop, so most pieces are found, and closely, but all at much the same place.
SHARED_LOOP = chunks((0, 49.5, 0.164), (20, 49.8, 0.196), (40, 47.8, 0.197), (60, 50.3, 0.172), (80, 50.3, 0.224), (100, 50.8, 0.158), (120, 105.6, 0.176),
                     (140, 111.7, 0.203), (159, 103.9, 0.288), (179, 6.7, 0.393), (199, 93.0, 0.349), (219, 89.8, 0.337), (239, 79.7, 0.236), (259, 73.2, 0.236),
                     (279, 71.2, 0.247), (299, 225.2, 0.337), (319, 61.8, 0.238), (339, 51.4, 0.179))
# The Daydream copy before anything is undone: each piece is found 9% further on than the one before it.
FASTER = chunks((0, 0.0, 0.25), (20, 21.8, 0.25), (40, 43.6, 0.25), (60, 65.4, 0.25))


class AnEditInPieces(unittest.TestCase):
    def test_a_copy_whose_pieces_are_in_the_reference_in_another_order_is_the_same_recording(self):
        self.assertEqual(samerec._aligned(DAYDREAM, 0.102), (True, "16/18 (edited, in pieces)"))

    def test_a_track_that_only_shares_a_loop_with_it_is_not(self):
        self.assertFalse(samerec._aligned(SHARED_LOOP, 0.039)[0])

    def test_pieces_of_forty_seconds_are_not_enough_alone(self):
        pairs = chunks((0, 100, 0.15), (20, 120, 0.15), (40, 340, 0.15), (60, 360, 0.15), (80, 180, 0.15), (100, 200, 0.15), (120, 420, 0.15), (140, 440, 0.15),
                       (160, 10, 0.15), (180, 30, 0.15))
        self.assertEqual([len(run) for run in samerec._runs(pairs)], [2] * 5)
        self.assertFalse(samerec._aligned(pairs, None)[0])

    def test_nor_a_long_piece_that_is_only_roughly_alike(self):
        loose = chunks(*((r["t_a"], r["t_b"], max(r["ber"], 0.25)) for r in DAYDREAM))
        self.assertFalse(samerec._aligned(loose, 0.102)[0])

    def test_a_piece_counts_only_beside_the_one_before_it(self):
        gap = chunks((0, 10, 0.15), (20, 30, 0.35), (40, 50, 0.15))  # the middle piece isn't found, so the two either side of it aren't one stretch
        self.assertEqual(samerec._runs(gap), [])


class SpedUpWithItsPitchKept(unittest.TestCase):
    """Some uploads are sped up with the pitch kept. Undoing that like a turntable changes the pitch, so then only the tempo is undone."""

    def compare(self, adjusted):
        """same_recording on stand-ins: the copy as it is lines up 9% fast, and `adjusted` says what each way of undoing that finds."""
        tried = []

        def undo(copy, factor, how, out):
            tried.append((how, round(factor, 3)))
            return how

        with tempfile.TemporaryDirectory(prefix="same_") as tmp, mock.patch.object(samerec.fp, "fingerprint", side_effect=lambda path: path), \
                mock.patch.object(samerec.fp, "compare", return_value=(0.34, 0, 999)), mock.patch.object(samerec, "_undo_speed", side_effect=undo), \
                mock.patch.object(samerec.fpdrift, "analyse", side_effect=lambda fingerprint, reference: adjusted.get(fingerprint, (FASTER, 1.09))):
            same, info = samerec.same_recording("copy.mp3", "reference.webm", tmp)
        return same, info, tried

    def test_a_copy_sped_up_with_its_pitch_kept_is_the_same_recording(self):
        same, info, tried = self.compare({"turntable": (SHARED_LOOP, None), "tempo": (DAYDREAM, 0.102)})
        self.assertTrue(same)
        self.assertEqual(info["how"], "same recording; your copy plays 9.0% fast with its pitch kept")
        self.assertEqual(tried, [("turntable", 1.09), ("tempo", 1.09)])

    def test_a_turntable_copy_is_still_found_first(self):
        same, info, tried = self.compare({"turntable": (DAYDREAM, 1.0), "tempo": (SHARED_LOOP, None)})
        self.assertTrue(same)
        self.assertEqual(info["how"], "same recording; your copy plays 9.0% fast")
        self.assertEqual(tried, [("turntable", 1.09)], "the tempo alone isn't tried when the turntable way works")

    def test_when_neither_way_lines_it_up_it_is_another_recording(self):
        same, info, tried = self.compare({"turntable": (SHARED_LOOP, None), "tempo": (SHARED_LOOP, 0.039)})
        self.assertFalse(same)
        self.assertEqual(info["how"], "no match")
        self.assertEqual([how for how, _ in tried], ["turntable", "tempo"])

    def test_each_way_is_the_change_it_says(self):
        with mock.patch.object(samerec.subprocess, "run") as run, mock.patch.object(samerec, "_probe", return_value="48000"):
            samerec._undo_speed("copy.mp3", 1.09, "turntable", "out.wav")
            samerec._undo_speed("copy.mp3", 1.09, "tempo", "out.wav")
        filters = [call.args[0][call.args[0].index("-af") + 1] for call in run.call_args_list]
        self.assertEqual(filters, ["asetrate=44037,aresample=48000", "atempo=0.917431"])  # at the file's own rate (48 kHz here), then the tempo alone



# A copy slowed down further than a turntable goes: none of its pieces is found as it is, and once its speed is undone every one lines up.
NOTHING_FOUND = chunks(*((t, 0.0, 0.47) for t in range(0, 340, 20)))
IN_LINE = chunks(*((t, t, 0.06) for t in range(0, 300, 20)))


class SlowedDownByItsUploader(unittest.TestCase):
    """An uploader can pitch a song down to their own liking: Charanjit Singh's Raga Bhairavi came 14.5% slow. Up to a fifth slow or a
    quarter fast, the speed the length gives is undone and tried."""

    def compare(self, mine, theirs):
        tried = []

        def undo(copy, factor, how, out):
            tried.append((how, round(factor, 4)))
            return how

        with tempfile.TemporaryDirectory(prefix="same_") as tmp, mock.patch.object(samerec.fp, "fingerprint", side_effect=lambda path: path),                 mock.patch.object(samerec.fp, "compare", return_value=(0.47, 0, 999)), mock.patch.object(samerec, "_undo_speed", side_effect=undo),                 mock.patch.object(samerec, "duration", side_effect={"copy.mp3": mine, "reference.webm": theirs}.get),                 mock.patch.object(samerec.fpdrift, "analyse", side_effect=lambda fingerprint, reference: (IN_LINE, 1.0) if fingerprint == "turntable" else (NOTHING_FOUND, None)):
            same, info = samerec.same_recording("copy.mp3", "reference.webm", tmp)
        return same, info, tried

    def test_a_copy_slowed_down_by_a_seventh_is_the_same_recording(self):
        same, info, tried = self.compare(347.44, 297.14)
        self.assertTrue(same)
        self.assertEqual(info["how"], "same recording; your copy plays 14.5% slow")
        self.assertEqual(tried, [("turntable", 0.8552)])

    def test_so_is_one_sped_up_by_a_fifth(self):
        same, info, _ = self.compare(250.0, 300.0)
        self.assertEqual((same, info["how"]), (True, "same recording; your copy plays 20.0% fast"))

    def test_further_off_nothing_is_tried(self):
        same, info, tried = self.compare(450.0, 297.14)  # two thirds of the speed: another version, not this one slowed down
        self.assertEqual((same, info["how"], tried), (False, "no match", []))


if __name__ == "__main__":
    unittest.main()
