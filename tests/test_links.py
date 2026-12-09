"""Songs from links: the links you paste, fetched with your own downloader into your downloads for Curate, one song per link.
Nothing here goes on the web: YouTube's description of a video is a stand-in, and so are the downloaders."""
import contextlib
import http.client
import io
import json
import os
import sys
import threading
import time
import types
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _no_real_settings  # noqa: E402,E702,F401  first of all: keeps the tests away from your own settings, music and token
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from pressling import bring, cli, links, spotify, swap, webapp  # noqa: E402
from test_apply import Base  # noqa: E402
from test_webapp import write_mp3  # noqa: E402

IN_A_MIX = "https://youtu.be/Xy12Ab34Cd5?list=RDXy12Ab34Cd5"  # a song played in a YouTube Mix, as a share button gives it
SONG_A, SONG_B = "https://www.youtube.com/watch?v=abcdefghij0", "https://www.youtube.com/watch?v=klmnopqrst1"


class WhichSong(unittest.TestCase):
    def test_a_youtube_link_is_its_video_whatever_else_it_carries(self):
        want = ("https://www.youtube.com/watch?v=Xy12Ab34Cd5", "youtube:Xy12Ab34Cd5")
        for link in (IN_A_MIX, "https://www.youtube.com/watch?v=Xy12Ab34Cd5&list=RDXy12Ab34Cd5&start_radio=1&index=1", "https://music.youtube.com/watch?v=Xy12Ab34Cd5&si=abc",
                     "https://m.youtube.com/watch?app=desktop&v=Xy12Ab34Cd5&t=42s", "https://youtube.com/shorts/Xy12Ab34Cd5?feature=share",
                     "https://www.youtube-nocookie.com/embed/Xy12Ab34Cd5", "https://www.youtube.com/live/Xy12Ab34Cd5", "HTTPS://YOUTU.BE/Xy12Ab34Cd5"):
            self.assertEqual(links.one_song(link), want, link)

    def test_a_whole_playlist_album_or_channel_isnt_one_song(self):
        for link, said in (("https://www.youtube.com/playlist?list=PL0123456789", "whole playlist"), ("https://www.youtube.com/watch?list=PL0123456789&index=3", "whole playlist"),
                           ("https://www.youtube.com/@SomeArtist", "channel"), ("https://www.youtube.com/channel/UC0123456789", "channel"),
                           ("https://www.youtube.com/", "doesn't point at a song"), ("https://youtu.be/short", "doesn't point at a song"),
                           ("https://soundcloud.com/artist/sets/a-playlist", "whole playlist"), ("https://soundcloud.com/artist", "SoundCloud page"),
                           ("https://soundcloud.com/artist/tracks", "SoundCloud page"), ("https://artist.bandcamp.com/album/an-album", "whole album"),
                           ("https://artist.bandcamp.com/", "artist's page"), ("ftp://example.com/song.mp3", "isn't a web link"), ("a song", "isn't a web link")):
            with self.assertRaises(links.NotASong, msg=link) as caught:
                links.one_song(link)
            self.assertIn(said, str(caught.exception), link)

    def test_other_sites_one_song_each(self):
        self.assertEqual(links.one_song("https://soundcloud.com/artist/a-track?in=artist/sets/x&utm_source=clipboard"), ("https://soundcloud.com/artist/a-track", "soundcloud:artist/a-track"))
        self.assertEqual(links.one_song("https://soundcloud.com/artist/a-track/s-AbC123")[0], "https://soundcloud.com/artist/a-track/s-AbC123", "a private song's link keeps its secret part")
        self.assertEqual(links.one_song("https://artist.bandcamp.com/track/a-track?from=fanpub"), ("https://artist.bandcamp.com/track/a-track", "bandcamp:artist.bandcamp.com/track/a-track"))
        self.assertEqual(links.one_song("https://example.com/music/song?id=7#comments"), ("https://example.com/music/song?id=7", "link:https://example.com/music/song?id=7"),
                         "a site Pressling doesn't know: the link as it is, for your downloader")

    def test_the_links_in_what_was_pasted(self):
        text = f"""A Song: {IN_A_MIX},
        (https://www.youtube.com/watch?v=abcdefghij0)
        **www.youtube.com/watch?v=klmnopqrst1** and soundcloud.com/artist/a-track.
        https://en.wikipedia.org/wiki/Trance_(music)
        {IN_A_MIX}"""
        self.assertEqual(links.find_links(text), [IN_A_MIX, SONG_A, SONG_B, "https://soundcloud.com/artist/a-track", "https://en.wikipedia.org/wiki/Trance_(music)"])
        self.assertEqual(links.find_links("Polaris Dream, by Rexanthony"), [])

    def test_each_song_once_and_what_was_left_out_says_why(self):
        todo, left = links.plan(f"{IN_A_MIX} https://www.youtube.com/watch?v=Xy12Ab34Cd5 https://www.youtube.com/playlist?list=PL1")
        self.assertEqual(todo, [("https://www.youtube.com/watch?v=Xy12Ab34Cd5", "youtube:Xy12Ab34Cd5")], "two links to one song: fetched once")
        self.assertEqual([(e["link"], e["state"]) for e in left], [("https://www.youtube.com/playlist?list=PL1", "left")])
        self.assertIn("whole playlist", left[0]["said"])

    def test_the_name_curate_reads(self):
        self.assertEqual(links.name_for("Polaris Dream", "Rexanthony - Topic"), "Rexanthony - Polaris Dream", "an official upload: its channel is named after the artist")
        self.assertEqual(links.name_for("Rexanthony - Polaris Dream [HQ]", "Rave Uploads"), "Rexanthony - Polaris Dream [HQ]")
        self.assertEqual(links.name_for("Polaris Dream", "Rave Uploads"), "Polaris Dream", "an uploader's name is never taken for the artist")
        self.assertEqual(links.name_for("AC/DC - Thunderstruck", ""), "AC-DC - Thunderstruck")
        self.assertEqual(links.name_for("", "", got=os.path.join("w", "Kai Tracid - Life Is Too Short.mp3"), key="youtube:abcdefghij0"), "Kai Tracid - Life Is Too Short",
                         "no title to go by: the name your downloader gave it")
        self.assertEqual(links.name_for("", "", got="", key="youtube:abcdefghij0"), "abcdefghij0", "with nothing else, the video's id")
        self.assertLessEqual(len(links.name_for("Long " * 80, "")), bring.LONGEST_NAME)


class TheCommandLine(unittest.TestCase):
    def test_a_link_a_command_line_could_misread_needs_quotes_round_it(self):
        with mock.patch.object(swap.os, "name", "nt"), self.assertRaises(swap.Fail) as caught:
            swap.fetch("https://example.com/song?id=7&x=1", "folder", "command", "download.bat {url} {folder}")
        self.assertIn("Put quotes around {url}", str(caught.exception))

    def test_with_quotes_round_it_the_link_goes_to_your_downloader(self):
        with mock.patch.object(swap.os, "name", "nt"), mock.patch.object(swap.fp, "run_or_give_up", return_value=("", "")) as ran, self.assertRaises(swap.Fail) as caught:
            swap.fetch("https://example.com/song?id=7&x=1", os.path.dirname(os.path.abspath(__file__)) + "/no such folder", "command", 'download.bat "{url}" "{folder}"')
        self.assertIn('"https://example.com/song?id=7&x=1"', ran.call_args[0][0])
        self.assertIn("no song came back", str(caught.exception))

    def test_the_links_of_songs_never_need_it(self):
        for link in (IN_A_MIX, "https://soundcloud.com/artist/a-track?in=artist/sets/x&utm_source=clipboard", "https://artist.bandcamp.com/track/a-track?from=fanpub&x=1"):
            self.assertFalse(swap.CMD_READS.intersection(links.one_song(link)[0]), link)


class Getting(Base):
    def setUp(self):
        super().setUp()
        self.paths = webapp.app_paths()
        self.fetched = []
        self.titles = {SONG_A: ("Life Is Too Short", "Kai Tracid - Topic"), SONG_B: ("ASYS - Deeper [HQ]", "Rave Uploads")}

    def fetch(self, url, folder, how, command, stopping=None):
        self.fetched.append(url)
        return write_mp3(os.path.join(folder, f"{url[-11:]}.mp3"), frames=40, title="", artist="", album="", genre="")

    def look(self, link, key):
        return self.titles.get(link, ("", ""))

    def get(self, *texts, **how):
        todo, _ = links.plan(" ".join(texts))
        return links.get(self.paths, todo, "command", "x", fetch=how.pop("fetch", self.fetch), look=how.pop("look", self.look), pause=0, **how)

    def downloads(self):
        return sorted(os.listdir(self.inbox))

    def record(self):
        return links.read_record(self.paths)

    @staticmethod
    def states(result):
        return [(e["name"], e["state"]) for e in result["each"]]

    def test_each_song_lands_in_your_downloads_under_its_videos_name(self):
        result = self.get(SONG_A, SONG_B)
        self.assertEqual(self.states(result), [("Kai Tracid - Life Is Too Short", "got"), ("ASYS - Deeper [HQ]", "got")])
        self.assertEqual(self.downloads(), ["ASYS - Deeper [HQ].mp3", "Kai Tracid - Life Is Too Short.mp3"])
        kept = self.record()["youtube:abcdefghij0"]
        self.assertEqual((kept["state"], kept["link"], kept["file"]), ("fetched", SONG_A, os.path.join(self.inbox, "Kai Tracid - Life Is Too Short.mp3")))
        self.assertEqual((kept["title"], kept["channel"]), ("Life Is Too Short", "Kai Tracid - Topic"))
        self.assertIn("Got 2 songs into Downloads: press Curate to check them.", links.said(result, "Downloads"))

    def test_a_link_from_inside_a_playlist_fetches_only_its_song(self):
        self.get("https://www.youtube.com/watch?v=abcdefghij0&list=RDabcdefghij0&start_radio=1")
        self.assertEqual(self.fetched, [SONG_A], "your downloader is given the song's own link, with no playlist on it")

    def test_a_link_fetched_before_isnt_fetched_again(self):
        self.get(SONG_A)
        self.fetched.clear()
        os.remove(os.path.join(self.inbox, "Kai Tracid - Life Is Too Short.mp3"))  # Curate took it in, or you set it aside
        result = self.get("https://youtu.be/abcdefghij0?si=share")
        self.assertEqual((self.states(result), self.fetched), ([("Kai Tracid - Life Is Too Short", "had")], []))
        self.assertIn("Fetched before, on ", result["each"][0]["said"])
        self.assertEqual(links.said(result), "Nothing new was fetched. You had 1 already.")
        self.assertEqual(self.states(self.get(SONG_A, again=True)), [("Kai Tracid - Life Is Too Short", "got")], "unless you ask for it again")

    def test_a_song_brought_from_spotify_from_that_very_upload_isnt_fetched_again(self):
        bring._write_record(self.paths, {"spotifytrack0": dict(state="brought", name="Kai Tracid - Life Is Too Short", url=SONG_A, at="2026-11-30")})
        result = self.get("https://music.youtube.com/watch?v=abcdefghij0")
        self.assertEqual((result["each"][0]["said"], self.fetched), ("Brought from Spotify before, as Kai Tracid - Life Is Too Short", []))

    # a song your library has from that very link, written before Get songs fetched any: the log says what each song was downloaded from

    def test_a_song_your_library_has_from_that_very_link_isnt_fetched_again(self):
        self.song("Nightcore", "DJ THT & Scarlet - Live 2 Dance (Nightcore Mix)", notes=f"matched automatically; downloaded from {SONG_A}")
        result = self.get("https://youtu.be/abcdefghij0?list=RDGMEMabcdefghij0")  # as YouTube's share button gives it, from a Mix
        self.assertEqual((self.states(result), self.fetched), ([("DJ THT & Scarlet - Live 2 Dance (Nightcore Mix)", "had")], []))
        self.assertEqual(result["each"][0]["said"], "In your library already, as DJ THT & Scarlet - Live 2 Dance (Nightcore Mix)")
        self.assertEqual(links.said(result), "Nothing new was fetched. You had 1 already.")
        self.assertEqual(self.states(self.get(SONG_A, again=True)), [("Kai Tracid - Life Is Too Short", "got")], "unless you ask for it again")

    def test_one_moved_to_another_genre_since_is_had_where_it_is_now(self):  # a genre changed keeps the download it was written from as the row's source
        old = self.song("Techno", "A - One", notes=f"downloaded from {SONG_A}")
        moved = os.path.join(self.lib, "Acid", "A - One.mp3")
        os.makedirs(os.path.dirname(moved))
        os.replace(old, moved)
        self.rows.append(dict(self.rows[-1], date="2026-12-01T10:00:00", dest=moved, genre="Acid", notes=f"downloaded from {SONG_A}; genre chosen by you (was Techno)"))
        self.save_log()
        self.assertEqual(links._in_library(self.paths), {"youtube:abcdefghij0": "A - One"})

    def test_one_written_again_under_another_name_is_had_by_that_name(self):
        old = self.song("Techno", "A - One (Remastered)", notes=f"downloaded from {SONG_A}")
        new = write_mp3(os.path.join(self.lib, "Techno", "A - One.mp3"), frames=40, title="One", artist="A", album="", genre="Techno")
        os.remove(old)
        self.rows.append(dict(self.rows[-1], date="2026-12-01T10:00:00", dest=new, title="One", notes="written again as the record lists it"))
        self.save_log()
        self.assertEqual(links._in_library(self.paths), {"youtube:abcdefghij0": "A - One"})

    def test_one_taken_out_of_your_library_since_is_fetched(self):
        path = self.song("Techno", "A - One", notes=f"downloaded from {SONG_A}")
        aside = os.path.join(self.app, "Set aside", "A - One.mp3")
        os.makedirs(os.path.dirname(aside))
        os.replace(path, aside)
        self.rows.append(dict(self.rows[-1], date="2026-12-01T10:00:00", status="removed: not right (set aside in Set aside)", dest=aside))
        self.save_log()
        self.assertEqual(self.states(self.get(SONG_A)), [("Kai Tracid - Life Is Too Short", "got")])

    def test_only_a_copy_in_your_library_counts(self):
        elsewhere = write_mp3(os.path.join(self.review, "A - One.mp3"), frames=40, title="One", artist="A", album="", genre="Techno")
        self.song("Techno", "B - Two", notes=f"downloaded from {SONG_B}")
        self.rows.append(dict(self.rows[-1], src="C:/old/A - One.mp3", dest=elsewhere, notes=f"downloaded from {SONG_A}"))
        self.save_log()
        self.assertEqual(links._in_library(self.paths), {"youtube:klmnopqrst1": "B - Two"})

    def test_what_the_log_says_is_read_with_care(self):
        self.song("Techno", "A - One", notes="downloaded from https://www.youtube.com/@SomeChannel; downloaded from not a link")
        self.song("Techno", "B - Two", notes=f"downloaded from https://soundcloud.com/someone/a-song?si=x; genre toss-up: Techno / Acid")
        self.assertEqual(links._in_library(self.paths), {"soundcloud:someone/a-song": "B - Two"})
        self.assertEqual(links._in_library(dict(self.paths, log=os.path.join(self.root, "nowhere.csv"))), {}, "with no log, only what was fetched is known")
        self.assertEqual(links._in_library(dict(self.paths, library="")), {})

    def test_a_link_that_brings_back_several_songs_leaves_none(self):
        def a_playlist(url, folder, how, command, stopping=None):
            for n in range(3):
                write_mp3(os.path.join(folder, f"song{n}.mp3"), frames=40, title="", artist="", album="", genre="")
            return os.path.join(folder, "song2.mp3")

        with mock.patch.object(bring, "_secs", side_effect=lambda p: 200.0 + 60 * int(p[-5])):
            result = self.get(SONG_A, fetch=a_playlist)
        self.assertEqual(result["each"][0]["state"], "failed")
        self.assertIn("brought back 3 songs, so none were kept", result["each"][0]["said"])
        self.assertEqual(self.downloads(), [])

    def test_a_song_that_comes_back_in_a_kind_curate_cant_read_isnt_kept(self):
        def webm(url, folder, how, command, stopping=None):
            return write_mp3(os.path.join(folder, "abcdefghij0.webm"), frames=40)

        result = self.get(SONG_A, fetch=webm)
        self.assertEqual(result["each"][0]["state"], "failed")
        self.assertIn("a WEBM file, and Curate reads only MP3, M4A and FLAC", result["each"][0]["said"])
        self.assertEqual(self.downloads(), [])

    def test_a_webm_of_that_name_in_your_downloads_isnt_the_song(self):
        write_mp3(os.path.join(self.inbox, "Kai Tracid - Life Is Too Short.webm"), title="", artist="")
        with mock.patch.object(bring, "_secs", return_value=461.0):
            result = self.get(SONG_A)
        self.assertEqual(self.states(result), [("Kai Tracid - Life Is Too Short", "got")])
        self.assertEqual(self.downloads(), ["Kai Tracid - Life Is Too Short.mp3", "Kai Tracid - Life Is Too Short.webm"])

    def test_the_file_a_downloader_fetched_beside_the_one_it_made_is_the_same_song(self):
        def converted(url, folder, how, command, stopping=None):
            write_mp3(os.path.join(folder, "abcdefghij0.webm"), frames=40)
            return write_mp3(os.path.join(folder, "abcdefghij0.mp3"), frames=40, title="", artist="", album="", genre="")

        with mock.patch.object(bring, "_secs", return_value=461.0):
            result = self.get(SONG_A, fetch=converted)
        self.assertEqual(self.states(result), [("Kai Tracid - Life Is Too Short", "got")])
        self.assertEqual(self.downloads(), ["Kai Tracid - Life Is Too Short.mp3"])

    def test_with_no_title_to_go_by_it_keeps_your_downloaders_name(self):
        def named(url, folder, how, command, stopping=None):
            return write_mp3(os.path.join(folder, "Kai Tracid - Life Is Too Short (Original Mix).mp3"), frames=40, title="", artist="", album="", genre="")

        self.get(SONG_A, fetch=named, look=lambda link, key: ("", ""))
        self.assertEqual(self.downloads(), ["Kai Tracid - Life Is Too Short (Original Mix).mp3"])

    def test_a_song_of_that_name_and_length_in_your_downloads_is_taken_to_be_it(self):
        write_mp3(os.path.join(self.inbox, "Kai Tracid - Life Is Too Short.mp3"), title="", artist="")
        with mock.patch.object(bring, "_secs", return_value=461.0):
            result = self.get(SONG_A)
        self.assertEqual(result["each"][0]["said"], "In your downloads already, as Kai Tracid - Life Is Too Short")
        self.assertEqual(self.downloads(), ["Kai Tracid - Life Is Too Short.mp3"])

    def test_one_of_that_name_and_another_length_isnt_saved_over(self):
        mine = write_mp3(os.path.join(self.inbox, "Kai Tracid - Life Is Too Short.mp3"), title="", artist="")
        with open(mine, "rb") as f:
            before = f.read()
        with mock.patch.object(bring, "_secs", side_effect=lambda p: 210.0 if p == mine else 461.0):
            result = self.get(SONG_A)
        self.assertIn("Another song called Kai Tracid - Life Is Too Short is in your downloads already, 3:30 long", result["each"][0]["said"])
        with open(mine, "rb") as f:
            self.assertEqual(f.read(), before)

    def test_a_download_that_fails_is_noted_and_tried_again_next_time(self):
        def fails_once(url, folder, how, command, stopping=None):
            if not self.fetched:
                self.fetched.append(url)
                raise swap.Fail("The download didn't finish: HTTP Error 403")
            return self.fetch(url, folder, how, command)

        result = self.get(SONG_A, SONG_B, fetch=fails_once)
        self.assertEqual([e["state"] for e in result["each"]], ["failed", "got"])
        self.assertEqual(self.record()["youtube:abcdefghij0"]["state"], "failed")
        self.assertIn("1 couldn't be fetched, and can be tried again.", links.said(result))
        self.assertEqual(self.states(self.get(SONG_A, SONG_B)), [("Kai Tracid - Life Is Too Short", "got"), ("ASYS - Deeper [HQ]", "had")])

    def test_three_failures_in_a_row_stop_it(self):
        def broken(url, folder, how, command, stopping=None):
            self.fetched.append(url)
            raise swap.Fail("The downloader couldn't be started: no such file")

        result = self.get(*(f"https://youtu.be/song{n:07d}" for n in range(5)), fetch=broken)
        self.assertEqual(len(self.fetched), links.GIVE_UP_AFTER)
        self.assertIn("3 times in a row", result["said"])

    def test_stop_finishes_the_song_in_hand(self):
        stopping = threading.Event()

        def fetch(url, folder, how, command, stop=None):
            stopping.set()  # pressed while this one comes in
            return self.fetch(url, folder, how, command)

        result = self.get(SONG_A, SONG_B, fetch=fetch, stopping=stopping)
        self.assertEqual((self.states(result), result["stopped"]), ([("Kai Tracid - Life Is Too Short", "got")], True))

    def test_nothing_half_written_is_left_in_your_downloads(self):
        with mock.patch("shutil.copyfile", side_effect=OSError(28, "No space left on device")):
            result = self.get(SONG_A)
        self.assertEqual((result["each"][0]["state"], self.downloads()), ("failed", []))
        self.assertIn("No space left", self.record()["youtube:abcdefghij0"]["why"])

    def test_a_list_that_cant_be_opened_stops_it_before_anything_is_fetched(self):
        with mock.patch.object(spotify, "_load", return_value=None):
            with self.assertRaises(bring.Stop):
                self.get(SONG_A)
        self.assertEqual(self.fetched, [])


class FromThePage(Base):
    def setUp(self):
        super().setUp()
        self.collection = webapp.Collection(webapp.app_paths())
        self.collection.refresh()
        self.server = types.SimpleNamespace(collection=self.collection, links_lock=threading.Lock(), links_state=None, links_stop=None)
        script = os.path.join(self.root, "downloader.py")
        source = write_mp3(os.path.join(self.root, "fetched.mp3"), frames=40, title="", artist="", album="", genre="")
        with open(script, "w", encoding="utf-8") as f:
            f.write(f"import shutil, sys\nshutil.copy({source!r}, sys.argv[1])\n")
        self.command = f'"{sys.executable}" "{script}" "{{folder}}" "{{url}}"'
        for patcher in (mock.patch.object(links, "about", return_value=("Life Is Too Short", "Kai Tracid - Topic")), mock.patch.object(links, "PAUSE_S", 0)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def wait(self):
        until = time.monotonic() + 60
        while time.monotonic() < until:
            st = links.status(self.server)
            if not st["running"]:
                return st
            time.sleep(0.05)
        self.fail("it never finished")

    def test_the_links_pasted_are_fetched_in_the_background(self):
        self.assertIsNone(swap.save_setting({"fetch": "command", "command": self.command}))
        answer = links.start(self.server, f"{IN_A_MIX}\nhttps://www.youtube.com/playlist?list=PL0123456789\n")
        self.assertEqual((answer.get("started"), answer.get("total"), answer.get("left")), (True, 1, 1))
        st = self.wait()
        self.assertEqual(st["failed"], "")
        self.assertEqual(st["said"], "Got 1 song into Downloads: press Curate to check it. 1 link was left out.")
        self.assertEqual([e["state"] for e in st["each"]], ["left", "got"], "what was left out, and why, is listed too")
        self.assertEqual(os.listdir(self.inbox), ["Kai Tracid - Life Is Too Short.mp3"])
        self.assertTrue(self.server.links_lock.acquire(blocking=False), "and it can run again")
        self.server.links_lock.release()

    def test_with_no_way_to_fetch_it_says_where_to_choose(self):
        answer = links.start(self.server, IN_A_MIX)
        self.assertIn("Settings", answer["error"])
        self.assertTrue(answer["settings"])

    def test_what_isnt_a_song_link_is_said_before_anything_starts(self):
        self.assertIsNone(swap.save_setting({"fetch": "command", "command": self.command}))
        self.assertIn("There are no links in that", links.start(self.server, "Polaris Dream")["error"])
        self.assertEqual(links.start(self.server, "https://www.youtube.com/playlist?list=PL0123456789")["error"], links.PLAYLIST)
        self.assertIn("None of those links is one song's. The first: That's a channel", links.start(self.server, "https://www.youtube.com/@a https://www.youtube.com/@b")["error"])
        many = " ".join(f"https://youtu.be/song{n:07d}" for n in range(links.MOST_LINKS + 1))
        self.assertIn(f"Paste at most {links.MOST_LINKS} at a time", links.start(self.server, many)["error"])
        self.assertIsNone(self.server.links_state, "nothing started")

    def test_one_at_a_time(self):
        self.assertIsNone(swap.save_setting({"fetch": "command", "command": self.command}))
        with self.server.links_lock:
            self.assertIn("being fetched from links already", links.start(self.server, IN_A_MIX)["error"])

    def test_closing_the_app_stops_it_after_the_song_in_hand(self):
        slow = os.path.join(self.root, "slow.py")
        with open(slow, "w", encoding="utf-8") as f:
            f.write("import time\ntime.sleep(60)\n")
        self.assertIsNone(swap.save_setting({"fetch": "command", "command": f'"{sys.executable}" "{slow}" "{{folder}}" "{{url}}"'}))
        self.assertTrue(links.start(self.server, IN_A_MIX).get("started"))
        time.sleep(0.5)  # the download is under way
        started = time.monotonic()
        webapp._finish_jobs(self.server, 20)
        self.assertLess(time.monotonic() - started, 10, "it didn't wait out the download")
        self.assertFalse(self.wait()["running"])
        self.assertEqual(os.listdir(self.inbox), [], "nothing half done")


class ThroughTheApp(Base):
    """The page's own requests, to the app itself."""

    def setUp(self):
        super().setUp()
        self.server = webapp.Server(("127.0.0.1", 0), webapp.Handler)
        self.port = self.server.server_address[1]
        self.server.collection, self.server.hosts = webapp.Collection(webapp.app_paths()), {f"127.0.0.1:{self.port}"}
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def ask(self, method, path, body=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        c.request(method, path, body=body, headers={"Host": f"127.0.0.1:{self.port}", "Content-Type": "application/json"})
        r = c.getresponse()
        data = json.loads(r.read() or b"{}")
        c.close()
        return r.status, data

    def test_the_page_follows_a_run(self):
        status, everything = self.ask("GET", "/api/all")
        self.assertEqual(status, 200)
        self.assertFalse(everything["meta"]["links"]["running"])
        self.assertEqual(self.ask("GET", "/api/links")[1]["each"], [])
        status, answer = self.ask("POST", "/api/links/start", json.dumps(dict(text=IN_A_MIX)))
        self.assertEqual((status, answer.get("settings")), (400, True), "with no downloader chosen it says where to choose one")
        self.assertEqual(self.ask("POST", "/api/links/stop", "{}"), (200, dict(ok=True)))

    def test_only_from_this_computer(self):
        self.assertIn("/api/links/start", webapp.PC_ONLY)
        self.assertIn("/api/links/stop", webapp.PC_ONLY)

    def test_the_get_songs_page_asks_what_became_of_the_songs_fetched(self):
        self.assertEqual(self.ask("GET", "/api/fetched"), (200, dict(songs=[], total=0)))
        meta = self.ask("GET", "/api/all")[1]["meta"]
        self.assertFalse(meta["bring"]["running"], "a Bring to local run shows on Get songs whatever page started it")
        self.assertEqual(meta["downloads"], "Downloads", "where the songs you get go, by name")


class FetchedLately(Base):
    """The Get songs page's Fetched lately: the songs fetched from links and from Spotify, newest first, each with what became of it."""

    def setUp(self):
        super().setUp()
        self.paths = webapp.app_paths()

    def note(self, fetched=None, brought=None):
        for path, record in ((links.record_path(self.paths), fetched), (bring.record_path(self.paths), brought)):
            if record:
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(record, f)

    def download(self, name):
        return write_mp3(os.path.join(self.inbox, name + ".mp3"), frames=40, title="", artist="", album="", genre="")

    def written(self, src, dest):
        self.rows.append(dict(date="2026-12-01T10:00:00", status="ok", src=src, dest=dest, artist="A", title="B", genre="Trance"))
        self.save_log()

    def lately(self, **most):
        self.collection = webapp.Collection(self.paths)
        self.collection.refresh()
        return links.lately(self.collection, **most)

    def id_of(self, path):
        return next(s["id"] for s in self.collection.songs.values() if webapp.norm(s["_path"]) == webapp.norm(path))

    def test_each_song_says_what_became_of_it_newest_first(self):
        kept = self.download("Kai Tracid - Life Is Too Short")
        mine = write_mp3(os.path.join(self.lib, "Trance", "Kai Tracid - Life Is Too Short.mp3"), title="Life Is Too Short", artist="Kai Tracid", genre="Trance")
        self.written(kept, mine)
        waiting = self.download("ASYS - Deeper [HQ]")
        with open(webapp.curated_path(self.paths), "w", encoding="utf-8") as f:
            json.dump(dict(songs={"inbox/Downloads/ASYS - Deeper [HQ].mp3": dict(why="Three mixes on the record, and the lengths don't decide.")}), f)
        new = self.download("Rave Uploads - New One")
        old_name = os.path.join(self.lib, "Trance", "Rexanthony - Polaris Dream.mp3")  # the song of yours it's the same as, written again under another name since
        twin = write_mp3(os.path.join(self.lib, "Trance", "Rexanthony - Polaris Dream (Radio Version).mp3"), title="Polaris Dream (Radio Version)", artist="Rexanthony", genre="Trance")
        self.written("C:/old/polaris.mp3", old_name)
        self.written("C:/old/polaris.mp3", twin)
        failed = "https://www.youtube.com/watch?v=fail0000000"
        self.note(fetched={
            "abcdefghij0": dict(state="fetched", link=SONG_A, name="Kai Tracid - Life Is Too Short", file=kept, at="2026-12-01"),
            "klmnopqrst1": dict(state="fetched", link=SONG_B, name="ASYS - Deeper [HQ]", file=waiting, at="2026-12-02"),
            "Xy12Ab34Cd5": dict(state="fetched", link=IN_A_MIX, name="Rave Uploads - New One", file=new, at="2026-12-03"),
            "gone0000000": dict(state="fetched", link="https://www.youtube.com/watch?v=gone0000000", name="Gone Song", file=os.path.join(self.inbox, "Gone Song.mp3"), at="2026-11-20"),
            "fail0000000": dict(state="failed", link=failed, why="HTTP Error 403: Forbidden", at="2026-12-03")},
            brought={
            "track1": dict(state="brought", name="Rexanthony - Polaris Dream", secs=290, playlists=["Rave Master Mix", "Trance"], file=os.path.join(self.inbox, "Rexanthony - Polaris Dream.mp3"),
                           url="https://www.youtube.com/watch?v=PolarisDrm0", same_as=old_name, at="2026-12-03"),
            "track2": dict(state="none", name="No Upload - Anywhere", secs=200, playlists=["Trance"], why="No official upload names it", at="2026-12-04")})
        got = self.lately()
        self.assertEqual([(x["name"], x["kind"], x["state"]) for x in got["songs"]], [
            ("Rexanthony - Polaris Dream", "spotify", "same"), (failed, "link", "failed"), ("Rave Uploads - New One", "link", "downloads"),
            ("ASYS - Deeper [HQ]", "link", "waiting"), ("Kai Tracid - Life Is Too Short", "link", "library"), ("Gone Song", "link", "gone")],
            "a song Bring to local found no official upload for wasn't fetched: its playlist lists it")
        self.assertEqual(got["total"], 6)
        by = {x["state"]: x for x in got["songs"]}
        self.assertEqual((by["same"]["said"], by["same"]["id"]), ("The same recording as your Rexanthony - Polaris Dream (Radio Version)", self.id_of(twin)), "under its name today")
        self.assertEqual((by["same"]["playlist"], by["same"]["link"], by["same"]["at"]), ("Rave Master Mix", "https://www.youtube.com/watch?v=PolarisDrm0", "2026-12-03"))
        self.assertEqual((by["library"]["said"], by["library"]["id"]), ("In your library", self.id_of(mine)))
        self.assertEqual((by["waiting"]["said"], by["waiting"]["id"]), ("Waiting for you on To check", self.id_of(waiting)))
        self.assertEqual((by["downloads"]["said"], by["downloads"]["id"]), ("In your downloads, for Curate to look up", self.id_of(new)))
        self.assertEqual((by["gone"]["said"], by["gone"]["id"]), ("Not in your downloads any more", ""))
        self.assertEqual((by["failed"]["said"], by["failed"]["link"]), ("Couldn't be fetched: HTTP Error 403: Forbidden", failed))
        self.assertEqual([x["name"] for x in self.lately(most=2)["songs"]], ["Rexanthony - Polaris Dream", failed])
        self.assertEqual(self.lately(most=2)["total"], 6, "and how many there are in all")

    def test_a_copy_written_again_under_another_name_is_still_in_your_library(self):
        kept = self.download("Kai Tracid - Life Is Too Short")
        self.written(kept, os.path.join(self.lib, "Trance", "Kai Tracid - Life Is Too Short.mp3"))
        now = write_mp3(os.path.join(self.lib, "Acid", "Kai Tracid - Life Is Too Short (Original Mix).mp3"), title="Life Is Too Short (Original Mix)", artist="Kai Tracid", genre="Acid")
        self.written(kept, now)
        self.note(fetched={"abcdefghij0": dict(state="fetched", link=SONG_A, name="Kai Tracid - Life Is Too Short", file=kept, at="2026-12-01")})
        got = self.lately()["songs"]
        self.assertEqual([(x["state"], x["id"]) for x in got], [("library", self.id_of(now))])

    def test_only_web_links_are_links(self):
        self.note(fetched={"abcdefghij0": dict(state="fetched", link="javascript:alert(1)", name="  A   Song ", file=os.path.join(self.inbox, "A Song.mp3"), at="2026-12-01")})
        got = self.lately()["songs"]
        self.assertEqual([(x["name"], x["link"]) for x in got], [("A Song", "")])

    def test_with_nothing_fetched(self):
        self.assertEqual(self.lately(), dict(songs=[], total=0))

    def test_a_reason_comes_without_the_colour_codes_a_helper_printed(self):
        coloured = "YouTube couldn't be asked just now (\x1b[35m\"helper.py\"\x1b[0m, line \x1b[35m17\x1b[0m, \x1b[1;35mModuleNotFoundError\x1b[0m)."
        self.note(brought={"track1": dict(state="failed", name="Somebody - Left One", secs=333, playlists=["Rave Master Mix"], why=coloured, at="2026-12-04")})
        self.assertEqual(self.lately()["songs"][0]["said"], "Couldn't be fetched: YouTube couldn't be asked just now (\"helper.py\", line 17, ModuleNotFoundError).")
        self.assertEqual(bring._trouble(dict(error="\x1b[0;31mERROR:\x1b[0m  Unable to download\n")), "YouTube couldn't be asked just now (ERROR: Unable to download).")


WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "pressling", "web")


class ThePage(unittest.TestCase):
    """Get songs has a page of its own in the menu; the places that fetched songs before lead to it."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(WEB, "app.js"), encoding="utf-8") as f:
            cls.app = f.read()

    def body_of(self, head):
        start = self.app.index(head)
        return self.app[start:self.app.index("\n}\n", start) + 3]

    def test_a_page_in_the_menu_between_to_check_and_playlists(self):
        self.assertIn('["check", "To check", "ears", "#/check"], ["get", "Get songs", "import", "#/get"], ["add", "Playlists", "listadd", "#/add"]', self.app)
        self.assertRegex(self.app, r'const PAGES = \[[^\]]*"get"')
        self.assertIn("get: pageGet", self.app)
        self.assertIn('for (const page of ["check", "get", "progress"])', self.app, "it's the Curator's: hidden with it")

    def test_it_has_the_links_box_the_playlists_and_your_downloads(self):
        page = self.body_of("\nfunction pageGet(")
        for part in ("linksForm(ready, folder)", "bringPart(params, sp, folder)", "downloadsPart(folder)", "latelyPart()", "curateBar(true)", "linksBar()", "bringBar()"):
            self.assertIn(part, page)
        self.assertIn('fetch("/api/fetched"', self.body_of("\nfunction latelyPart("))
        self.assertIn('post("/api/links/start", { text: text.value })', self.body_of("\nfunction linksForm("))

    def test_with_dozens_of_playlists_only_the_first_few_show(self):
        fill = self.body_of("\nasync function fillBring(")
        self.assertRegex(self.app, r"const BRING_SHOWN = \d+;")
        self.assertIn("cards.slice(0, BRING_SHOWN)", fill)
        self.assertIn('open: asked >= BRING_SHOWN }, el("summary", {}, `Show ${plural(cards.length - BRING_SHOWN, "more playlist")}`)', fill, "the rest folded, open when the playlist asked for is among them")

    def test_the_old_places_lead_to_it(self):
        self.assertIn('href: "#/get"', self.body_of("\nfunction pageCheck("), "To check's Get songs button")
        self.assertIn("#/get?${q2({ list: name })}", self.app, "a playlist's Bring to local")
        self.assertIn('get("tab") === "bring"', self.body_of("\nfunction route("), "an old address of the Bring to local tab")
        self.assertNotIn("function askLinks(", self.app)
        self.assertNotIn('tab === "bring"', self.app)


class TheCommand(Base):
    def run_cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(["--config", self.cfg, "get", *args])
        return code, out.getvalue()

    def test_a_dry_run_says_what_each_link_is(self):
        with mock.patch.object(links, "about", return_value=("Polaris Dream", "Rexanthony - Topic")):
            code, said = self.run_cli(IN_A_MIX, "https://www.youtube.com/@SomeArtist", "--dry-run")
        self.assertEqual(code, 0, said)
        self.assertIn("left out: https://www.youtube.com/@SomeArtist: That's a channel, not a song.", said)
        self.assertIn("https://www.youtube.com/watch?v=Xy12Ab34Cd5: would be saved as Rexanthony - Polaris Dream", said)
        self.assertEqual(os.listdir(self.inbox), [])

    def test_a_dry_run_says_which_songs_your_library_has(self):
        self.song("Nightcore", "B - Two", notes=f"downloaded from {SONG_B}")
        with mock.patch.object(links, "about", return_value=("Two", "B - Topic")) as about:
            code, said = self.run_cli(SONG_B, "--dry-run")
        self.assertEqual(code, 0, said)
        self.assertIn(f"{SONG_B}: In your library already, as B - Two", said)
        about.assert_not_called()

    def test_getting_them_from_a_file_of_links(self):
        script = os.path.join(self.root, "downloader.py")
        source = write_mp3(os.path.join(self.root, "fetched.mp3"), frames=40, title="", artist="", album="", genre="")
        with open(script, "w", encoding="utf-8") as f:
            f.write(f"import shutil, sys\nshutil.copy({source!r}, sys.argv[1])\n")
        self.assertIsNone(swap.save_setting({"fetch": "command", "command": f'"{sys.executable}" "{script}" "{{folder}}" "{{url}}"'}))
        listed = os.path.join(self.root, "links.txt")
        with open(listed, "w", encoding="utf-8") as f:
            f.write(f"A Song\n{IN_A_MIX}\n")
        with mock.patch.object(links, "about", return_value=("A Song", "Rave Uploads")):
            code, said = self.run_cli("--from", listed)
        self.assertEqual(code, 0, said)
        self.assertIn("got: A Song", said)
        self.assertIn("Got 1 song into Downloads: press Curate to check it.", said)
        self.assertEqual(os.listdir(self.inbox), ["A Song.mp3"])

    def test_with_no_links(self):
        code, said = self.run_cli()
        self.assertEqual(code, 1)
        self.assertIn("No links given", said)


if __name__ == "__main__":
    unittest.main()
