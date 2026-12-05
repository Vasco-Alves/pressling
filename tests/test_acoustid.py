"""Looking songs up by their sound on AcoustID, and what Curate does with what it hears: a song whose name finds nothing is looked up under the name its
sound has, and goes in by itself only when that's the file's own name spelled another way; otherwise it waits for a pick, with the version the sound names
marked. Nothing here reaches AcoustID: its answers are stand-ins."""
import contextlib
import http.client
import io
import json
import os
import sys
import threading
import time
import unittest
import urllib.error
import uuid
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _no_real_settings  # noqa: E402,E702,F401  first of all: keeps the tests away from your own settings, music and token
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from pressling import acoustid, config, curate, webapp  # noqa: E402
from test_apply import Base  # noqa: E402
from test_curate import KEY, LENGTH, WithDiscogs  # noqa: E402
from test_webapp import write_mp3  # noqa: E402


def recording(artist, title, secs=None, sources=3, releases=()):
    """A recording on MusicBrainz, as AcoustID's answer gives it."""
    return dict(id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{artist}|{title}")), title=title, duration=secs, sources=sources,
                artists=[dict(id=str(uuid.uuid5(uuid.NAMESPACE_URL, artist)), name=artist)], releasegroups=[dict(id=str(uuid.uuid4()), title=r, type="Single") for r in releases])


def answer(*results):
    """AcoustID's answer: each result is (how alike the sound is, the recordings linked to it)."""
    return dict(status="ok", results=[dict(id=str(uuid.uuid4()), score=score, recordings=list(recordings)) for score, recordings in results])


class Answers(unittest.TestCase):
    def test_what_it_heard_most_likely_first(self):
        heard = acoustid.heard(answer((0.95, [recording("A", "Song (Club Mix)", 400, sources=2, releases=("The Record",)), recording("A", "Song (Radio Edit)", 210, sources=9)]),
                                      (0.5, [recording("B", "Other")])))
        self.assertEqual([(h["title"], h["sources"], h["score"]) for h in heard], [("Song (Radio Edit)", 9, 0.95), ("Song (Club Mix)", 2, 0.95)], "a sound only somewhat alike says nothing")
        self.assertEqual((heard[1]["releases"], heard[1]["secs"]), (["The Record"], 400))
        self.assertRegex(heard[0]["link"], r"^https://musicbrainz\.org/recording/[0-9a-f-]{36}$")

    def test_a_recording_with_no_name_says_nothing(self):
        nameless, odd = dict(recording("A", "Song"), title=""), dict(recording("A", "Song"), id="../not-an-id")
        self.assertEqual(acoustid.heard(answer((0.99, [nameless, odd]))), [])
        self.assertEqual(acoustid.heard(dict(status="ok", results=[dict(score="high"), "odd"])), [], "an odd answer says nothing either")

    def test_who_it_credits_is_as_musicbrainz_credits_them(self):
        two = dict(recording("A", "Song"), artists=[dict(name="A", joinphrase=" feat. "), dict(name="B", joinphrase="")])
        self.assertEqual(acoustid.heard(answer((1, [two])))[0]["artist"], "A feat. B")
        two = dict(recording("A", "Song"), artists=[dict(name="A"), dict(name="B")])
        self.assertEqual(acoustid.heard(answer((1, [two])))[0]["artist"], "A & B")


class Keys(Base):
    def setUp(self):
        super().setUp()
        for patcher in (mock.patch.dict(os.environ), mock.patch.object(acoustid.sys, "platform", "not-windows")):
            patcher.start()
            self.addCleanup(patcher.stop)
        os.environ.pop("ACOUSTID_KEY", None)

    def save(self, text):
        with open(os.path.join(self.root, ".env"), "w", encoding="utf-8") as f:
            f.write(text)

    def test_with_no_key_anywhere_it_says_how_to_get_one(self):
        with mock.patch.object(acoustid, "APP_KEY", ""):  # a copy of Pressling without one of its own
            self.assertEqual((acoustid.key(), acoustid.on()), ("", False))
            self.assertIn("acoustid.org/new-application", acoustid.state())
            self.assertIn(config.env_file(), acoustid.state())

    @unittest.skipUnless(acoustid.APP_KEY, "this copy of Pressling has no key of its own")
    def test_pressling_has_a_key_of_its_own(self):
        self.assertRegex(acoustid.APP_KEY, acoustid.KEY_SHAPE.pattern)
        self.assertEqual((acoustid.key(), acoustid.on()), (acoustid.APP_KEY, True), "on by itself")
        self.assertTrue(acoustid.state().startswith("on (it sends only a fingerprint"), acoustid.state())
        self.assertIn(f"turn it off in Settings, or with acoustid = false under [curate] in {config.target_path()}", acoustid.state())

    def test_yours_comes_first(self):
        with mock.patch.object(acoustid, "APP_KEY", "PresslingsOwn"):
            self.save("DISCOGS_TOKEN=abc\nACOUSTID_KEY=FromTheFile\n")
            self.assertEqual(acoustid.key(), "FromTheFile")
            self.assertIn("the ACOUSTID_KEY line in", acoustid.state())
            os.environ["ACOUSTID_KEY"] = "FromTheEnvironment"
            self.assertEqual(acoustid.key(), "FromTheEnvironment")

    def test_set_to_off_or_to_nothing_it_turns_lookups_by_sound_off(self):
        with mock.patch.object(acoustid, "APP_KEY", "PresslingsOwn"):
            self.save("ACOUSTID_KEY=\n")
            self.assertEqual((acoustid.key(), acoustid.on()), ("", False))
            self.assertIn("says nothing", acoustid.state())
            for off in ("off", "OFF", "none"):
                os.environ["ACOUSTID_KEY"] = off
                self.assertEqual((acoustid.key(), acoustid.state()), ("", f"off (the ACOUSTID_KEY environment variable says {off})"))

    def test_a_key_with_odd_letters_in_it_isnt_one(self):
        os.environ["ACOUSTID_KEY"] = "not a key!"
        self.assertEqual(acoustid.key(), "")
        self.assertIn("doesn't look like an AcoustID key", acoustid.state())

    def test_your_settings_can_turn_it_off(self):
        os.environ["ACOUSTID_KEY"] = "MyOwnKey"
        with open(self.cfg, "a", encoding="utf-8") as f:
            f.write("[curate]\nacoustid = false\n")
        config.load(self.cfg)
        self.assertEqual((acoustid.key(), acoustid.on()), ("MyOwnKey", False))
        self.assertIn("off in your settings", acoustid.state())


class Asking(Base):
    """What goes to AcoustID, and what's kept of its answers."""

    def setUp(self):
        super().setUp()
        self.sent, self.answers = [], []
        self.cache = os.path.join(self.root, "cache")
        for patcher in (mock.patch.object(acoustid, "key", return_value="TestKey1"), mock.patch.object(acoustid.urllib.request, "urlopen", self.urlopen),
                        mock.patch.object(acoustid, "GAP_S", 0)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def urlopen(self, request, timeout=None):
        self.sent.append(request)
        said = self.answers.pop(0)
        if isinstance(said, Exception):
            raise said
        return io.BytesIO(json.dumps(said).encode())

    def test_only_the_fingerprint_and_the_length_are_sent(self):
        self.answers.append(answer((0.97, [recording("A", "Song")])))
        got = acoustid.ask("AQADtJEkJU", 301.6, self.cache)
        self.assertEqual(got["status"], "ok")
        request = self.sent[0]
        self.assertEqual((request.full_url, request.get_method()), (acoustid.API, "POST"))
        sent = dict(acoustid.urllib.parse.parse_qsl(request.data.decode()))
        self.assertEqual(sent, dict(client="TestKey1", clientversion=acoustid.__version__, format="json", meta=acoustid.META, duration="302", fingerprint="AQADtJEkJU"))

    def test_an_answer_is_kept_and_not_asked_for_again(self):
        self.answers.append(answer((0.97, [recording("A", "Song")])))
        first = acoustid.ask("AQADtJEkJU", 300, self.cache)
        self.assertEqual((acoustid.ask("AQADtJEkJU", 300, self.cache), len(self.sent)), (first, 1))

    def test_a_sound_it_didnt_know_is_asked_about_again_after_a_month(self):
        self.answers += [answer(), answer(), answer((0.97, [recording("A", "Song")]))]
        acoustid.ask("AQADtJEkJU", 300, self.cache)
        acoustid.ask("AQADtJEkJU", 300, self.cache)
        self.assertEqual(len(self.sent), 1, "not straight away")
        kept = os.path.join(self.cache, os.listdir(self.cache)[0])
        month_ago = time.time() - acoustid.ASK_AGAIN_S - 60
        os.utime(kept, (month_ago, month_ago))
        acoustid.ask("AQADtJEkJU", 300, self.cache)
        self.assertEqual(len(self.sent), 2)

    def test_a_refusal_says_why_and_isnt_kept(self):
        said = io.BytesIO(json.dumps(dict(status="error", error=dict(code=4, message="invalid API key"))).encode())
        self.answers += [urllib.error.HTTPError(acoustid.API, 400, "Bad Request", {}, said), answer()]
        self.assertEqual(acoustid.ask("AQADtJEkJU", 300, self.cache), {"error": "invalid API key"})
        self.assertFalse(os.path.exists(self.cache) and os.listdir(self.cache))

    def test_no_network_isnt_taken_for_not_knowing_the_sound(self):
        self.answers.append(urllib.error.URLError("no network"))
        self.assertEqual(acoustid.ask("AQADtJEkJU", 300, self.cache), {"error": "AcoustID couldn't be reached (URLError)"})
        self.assertFalse(os.path.exists(self.cache) and os.listdir(self.cache))

    def test_a_file_is_fingerprinted_then_asked_about(self):
        self.answers.append(answer((0.97, [recording("A", "Song")])))
        with mock.patch.object(acoustid, "fingerprint", return_value="AQADtJEkJU"):
            got = acoustid.lookup("song.mp3", 300, self.cache)
        self.assertEqual([h["title"] for h in got["heard"]], ["Song"])
        with mock.patch.object(acoustid, "fingerprint", return_value=""):
            self.assertEqual(acoustid.lookup("song.mp3", 300, self.cache), {"error": acoustid.NO_FINGERPRINT})
        with mock.patch.object(acoustid, "key", return_value=""):
            self.assertEqual(acoustid.lookup("song.mp3", 300, self.cache), {"error": acoustid.NO_KEY})

    def test_the_command_prints_what_it_heard(self):
        with mock.patch.object(acoustid, "lookup", return_value={"heard": acoustid.heard(answer((0.97, [recording("A", "Song")])))}), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            code = acoustid.main([os.path.join(self.root, "A - Song.mp3")], self.cache)
        printed = json.loads(out.getvalue())
        self.assertEqual((code, printed[0]["file"], printed[0]["heard"][0]["title"]), (0, "A - Song.mp3", "Song"))


@unittest.skipUnless(curate.has_chromaprint(), "needs an ffmpeg with chromaprint")
class Fingerprints(Base):
    def test_a_fingerprint_as_acoustids_own_tool_makes_it(self):
        fp = acoustid.fingerprint(write_mp3(os.path.join(self.root, "A - Song.mp3")))
        self.assertRegex(fp, r"^AQA[A-Za-z0-9_-]+$", "compressed, in base64 for addresses, by the algorithm AcoustID uses")

    def test_a_file_that_isnt_sound_has_none(self):
        path = os.path.join(self.root, "notes.mp3")
        with open(path, "w", encoding="utf-8") as f:
            f.write("not a song")
        self.assertEqual(acoustid.fingerprint(path), "")


class Names(unittest.TestCase):
    def test_letters_apart(self):
        self.assertEqual([curate.letters_apart(a, b) for a, b in (("sandstrom", "sandstorm"), ("song", "sogn"), ("abc", "abc"), ("kitten", "sitting"))], [1, 1, 0, 3])

    def test_the_files_own_name_spelled_another_way(self):
        heard = dict(artist="A", title="Sandstorm")
        self.assertTrue(curate.sound_agrees(dict(artist="A", title="Sandstrom (Radio Edit)"), heard), "a letter apart, whatever the mix")
        self.assertTrue(curate.sound_agrees(dict(artist="M.C.D.", title="L' Ennemi"), dict(artist="M.C.D.", title="L'Ennemi")))
        self.assertFalse(curate.sound_agrees(dict(artist="A", title="Sogn"), dict(artist="A", title="Song")), "too short to tell")
        self.assertFalse(curate.sound_agrees(dict(artist="A", title="Song 2"), dict(artist="A", title="Song")), "another number is another song")
        self.assertFalse(curate.sound_agrees(dict(artist="B", title="Sandstorm"), heard), "another artist's")
        self.assertFalse(curate.sound_agrees(dict(artist="", title="Sandstorm"), heard), "a bare title says nothing of whose")

    def test_the_version_its_sound_names(self):
        options = [dict(pos="A1", title="Song (Club Mix)", artist="A"), dict(pos="B1", title="Song (Radio Edit)", artist="A"), dict(pos="B2", title="Song (Radio Mix)", artist="A")]
        heard = lambda *recs: acoustid.heard(answer((0.97, recs)))  # noqa: E731
        self.assertEqual(curate.version_by_sound(heard(recording("A", "Song (Radio Edit)")), options), "B1|Song (Radio Edit)", "by its name before loosely")
        self.assertEqual(curate.version_by_sound(heard(recording("A", "Song (Radio)")), options), "", "loosely, two versions")
        self.assertEqual(curate.version_by_sound(heard(recording("A", "Song (Club)")), options), "A1|Song (Club Mix)", "loosely, one")
        self.assertEqual(curate.version_by_sound(heard(recording("A", "Song")), [dict(pos="A", title="Song", artist="A"), dict(pos="B", title="Song (T Edit)", artist="A")]), "",
                         "a bare title doesn't say which version: MusicBrainz lists DJ E.B.O.'s One More (T Edit) as One More")
        self.assertEqual(curate.version_by_sound(heard(recording("A", "Song (radio edit)"), recording("A", "Song")), options), "B1|Song (Radio Edit)",
                         "as sure of a bare title, which says nothing of the version")
        self.assertEqual(curate.version_by_sound(heard(recording("B", "Song (Club Mix)")), options), "", "another artist's song of that name")
        self.assertEqual(curate.version_by_sound(heard(recording("A", "Song (Club Mix)"), recording("A", "Song (Radio Edit)")), options), "", "two as sure, two versions")
        self.assertEqual(curate.version_by_sound(heard(recording("A", "Song (Remastered Club Mix)")), options), "A1|Song (Club Mix)", "a remaster is the same recording")
        self.assertEqual(curate.version_by_sound(heard(recording("A", "Song (2013 Remaster)")), [dict(pos="A", title="Song", artist="A"), dict(pos="B", title="Song (T Edit)", artist="A")]), "",
                         "a title that only says it was remastered names no version")

    def test_the_logs_note(self):
        heard = acoustid.heard(answer((0.97, [recording("A", "Song")])))
        self.assertTrue(curate.sound_note(heard, "A", "Song (Original Mix)").startswith("its sound agrees (AcoustID): https://musicbrainz.org/recording/"))
        self.assertTrue(curate.sound_note(heard, "A", "Song (Club Mix)").startswith("its sound is this song, AcoustID doesn't say which version: https://musicbrainz.org/recording/"),
                        "MusicBrainz lists edits under the song's bare title")
        self.assertEqual(curate.sound_note([], "A", "Song"), "")

    def test_a_name_spelled_another_way_still_agrees(self):  # in a library of a thousand songs, nearly one in five of the notes that said otherwise were only these
        note = lambda artist, title, *recs: curate.sound_note(acoustid.heard(answer((0.97, recs))), artist, title).split(": http")[0]  # noqa: E731
        agrees = "its sound agrees (AcoustID)"
        self.assertEqual(note("Baby Doc & The Dentist", "Mantra (The Hardfloor Remix)", recording("Baby Doc and the Dentist", "Mantra (Hardfloor remix)")), agrees, "the mix named loosely")
        self.assertEqual(note("Analoge Dynamix", "The Tone", recording("Analog Dynamix", "The Tone")), agrees, "the artist a letter apart")
        self.assertEqual(note("Page Master", "Platonic Rain", recording("The Pagemaster", "Platonic Rain")), agrees, "with The in front")
        self.assertEqual(note("Accuface", "Millenium Bug (Crash Mix)", recording("Accuface", "Millenium Bug (Remastered Crash Mix)")), agrees, "a remaster is the same recording")
        self.assertEqual(note("Accuface", "Millenium Bug", recording("Accuface", "Millenium Bug (Remastered Original Mix)")), agrees)
        self.assertEqual(note("Genlog", "Eiskalt (Remastered)", recording("Genlog", "Eiskalt")), agrees)
        self.assertEqual(note("A", "Song (Remastered)", recording("A", "Song (Remastered)")), agrees)
        self.assertEqual(note("A", "Song (2025 Remastered Version)", recording("A", "Song (Club Mix)")), 'by its sound, AcoustID says "A - Song (Club Mix)"', "the original remastered isn't the Club Mix")
        self.assertEqual(note("ABC", "Song", recording("ABD", "Song")), 'by its sound, AcoustID says "ABD - Song"', "a short name a letter apart is another")
        self.assertEqual(note("A", "Song (Original Radio Edit)", recording("A", "Song (original)")), 'by its sound, AcoustID says "A - Song (original)"', "the original isn't its radio edit")
        self.assertEqual(note("A", "Song (Radio Version)", recording("A", "Song"), recording("A", "Song (On Air Mix)")), 'by its sound, AcoustID says "A - Song (On Air Mix)"',
                         "another version it names comes before the bare title")


class Curating(WithDiscogs):
    def setUp(self):
        super().setUp()
        self.sounds, self.asked = {}, []
        for patcher in (mock.patch.object(acoustid, "key", return_value="TestKey1"), mock.patch.object(curate, "has_chromaprint", return_value=True),
                        mock.patch.object(acoustid, "lookup", side_effect=self.listen)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def listen(self, path, secs=None, cache=None, stopping=None):
        name = os.path.basename(path)
        self.asked.append(name)
        said = self.sounds.get(name, ())
        return said if isinstance(said, dict) else {"heard": acoustid.heard(answer((0.97, said))) if said else []}

    def sounds_like(self, name, *recordings):
        self.sounds[name + ".mp3"] = list(recordings)

    def card(self, name):
        return next(c for c in self.page_song(name + ".mp3")["checks"] if c["kind"] == "waiting")

    def test_a_name_spelled_another_way_goes_in_as_its_sound_spells_it(self):
        self.file("A - Sandstrom")
        self.fake.add("A", "The Record", [("A1", "Sandstorm", LENGTH)])
        self.sounds_like("A - Sandstrom", recording("A", "Sandstorm"))
        _, done = self.run_it()
        row = self.log_rows()[-1]
        self.assertEqual((done["added"], row["artist"], row["title"]), (1, "A", "Sandstorm"))
        self.assertIn('found by its sound, as "A - Sandstorm" (AcoustID): https://musicbrainz.org/recording/', row["notes"])

    def test_a_file_named_as_another_song_waits_for_you_to_pick_the_version(self):
        name = "C - Something Else"
        self.file(name)
        self.fake.add("A", "The Record", [("A1", "Song (Club Mix)", LENGTH), ("B1", "Song (Radio Edit)", "3:30")])
        self.sounds_like(name, recording("A", "Song (Club Mix)"))
        _, done = self.run_it()
        entry = self.waiting()[KEY.format(name)]
        self.assertEqual((done["added"], self.in_library()), (0, []), "a sound can be linked to the wrong recording")
        self.assertIn("Its name found nothing on Discogs, but by its sound it's A - Song (Club Mix) (AcoustID). Discogs has that, so pick the version", entry["why"])
        self.assertEqual(sorted(o["id"] for o in entry["options"]), ["A1|Song (Club Mix)", "B1|Song (Radio Edit)"])
        self.assertEqual(entry["sound"]["option"], "A1|Song (Club Mix)")
        card = self.card(name)
        self.assertEqual((card["sound"]["artist"], card["sound"]["title"], card["sound"]["option"]), ("A", "Song (Club Mix)", "A1|Song (Club Mix)"))
        self.assertRegex(card["sound"]["link"], r"^https://musicbrainz\.org/recording/")
        self.answer_for(name, "pick", note="A1|Song (Club Mix)")
        _, done = self.run_it()
        row = self.log_rows()[-1]
        self.assertEqual((done["added"], row["artist"], row["title"]), (1, "A", "Song (Club Mix)"))
        self.assertIn("its sound agrees (AcoustID): https://musicbrainz.org/recording/", row["notes"])

    def test_a_short_name_a_letter_apart_waits_too(self):
        self.file("A - Sogn")
        self.fake.add("A", "The Record", [("A1", "Song", LENGTH)])
        self.sounds_like("A - Sogn", recording("A", "Song"))
        _, done = self.run_it()
        self.assertEqual(done["added"], 0)
        self.assertIn("by its sound it's A - Song", self.waiting()[KEY.format("A - Sogn")]["why"])

    def test_a_sound_discogs_doesnt_have_still_says_what_it_is(self):
        self.file("C - Something")
        self.sounds_like("C - Something", recording("D", "Unknown Song"))
        self.run_it()
        entry = self.waiting()[KEY.format("C - Something")]
        self.assertEqual((entry["sound"]["heard"][0]["title"], "options" in entry), ("Unknown Song", False))
        self.assertEqual((self.card("C - Something")["sound"]["artist"], self.card("C - Something")["sound"]["option"]), ("D", ""))

    def test_the_version_its_sound_names_is_marked(self):
        self.file("A - Song")
        self.fake.add("A", "The Record", [("A1", "Song (Club Mix)", ""), ("B1", "Song (Dub Mix)", "")])  # no lengths to settle it
        self.sounds_like("A - Song", recording("A", "Song (Dub Mix)"))
        _, done = self.run_it()
        self.assertEqual((done["added"], self.waiting()[KEY.format("A - Song")]["sound"]["option"]), (0, "B1|Song (Dub Mix)"))
        self.assertEqual(self.card("A - Song")["sound"]["option"], "B1|Song (Dub Mix)")

    def test_a_song_that_goes_in_says_whether_its_sound_agrees(self):
        self.file("A - Song")
        self.fake.add("A", "The Record", [("A1", "Song", LENGTH)])
        self.sounds_like("A - Song", recording("A", "Song"))
        self.run_it()
        self.assertIn("its sound agrees (AcoustID): https://musicbrainz.org/recording/", self.log_rows()[-1]["notes"])

    def test_a_song_whose_sound_says_otherwise_goes_in_with_a_note_saying_so(self):
        self.file("A - Song")
        self.fake.add("A", "The Record", [("A1", "Song", LENGTH)])
        self.sounds_like("A - Song", recording("B", "Other Song"))
        _, done = self.run_it()
        self.assertEqual(done["added"], 1)
        self.assertIn('by its sound, AcoustID says "B - Other Song": https://musicbrainz.org/recording/', self.log_rows()[-1]["notes"])

    def test_a_file_is_asked_about_once(self):
        self.file("C - Something")
        self.sounds_like("C - Something", recording("D", "Unknown Song"))
        self.run_it()
        self.run_it()
        self.assertEqual(self.asked, ["C - Something.mp3"], "what it said waits with the song")

    def test_a_waiting_song_acoustid_didnt_know_is_asked_about_again_a_month_on(self):
        key = KEY.format("C - Something")
        self.file("C - Something")
        self.run_it()
        self.run_it()
        self.assertEqual((self.asked, self.waiting()[key]["sound"]["heard"]), (["C - Something.mp3"], []), "not again within the month")
        path = webapp.curated_path(self.paths)
        with open(path, encoding="utf-8") as f:
            kept = json.load(f)
        kept["songs"][key]["sound"]["asked"] -= acoustid.ASK_AGAIN_S
        with open(path, "w", encoding="utf-8") as f:
            json.dump(kept, f)
        self.sounds_like("C - Something", recording("D", "Unknown Song"))  # people add to AcoustID every day
        self.run_it()
        self.run_it()
        self.assertEqual(self.asked, ["C - Something.mp3"] * 2, "a month on, once more, and what it says then is kept")
        self.assertEqual(self.waiting()[key]["sound"]["heard"][0]["title"], "Unknown Song")

    def test_with_no_key_nothing_is_asked(self):
        self.file("A - Sandstrom")
        self.fake.add("A", "The Record", [("A1", "Sandstorm", LENGTH)])
        self.sounds_like("A - Sandstrom", recording("A", "Sandstorm"))
        with mock.patch.object(acoustid, "key", return_value=""):
            _, done = self.run_it()
        self.assertEqual((self.asked, done["added"], done["said"]), ([], 0, ""))

    def test_your_settings_can_turn_it_off(self):
        with open(self.cfg, "a", encoding="utf-8") as f:
            f.write("[curate]\nacoustid = false\n")
        config.load(self.cfg)
        self.file("C - Something")
        self.run_it()
        self.assertEqual(self.asked, [])

    def test_with_no_chromaprint_it_says_so(self):
        self.file("C - Something")
        with mock.patch.object(curate, "has_chromaprint", return_value=False):
            _, done = self.run_it()
        self.assertEqual(self.asked, [])
        self.assertIn("AcoustID needs an ffmpeg with chromaprint", done["said"])

    def test_when_acoustid_cant_be_reached_it_stops_asking(self):
        for n in "ABCDE":
            self.file(f"C - Something {n}")
            self.sounds[f"C - Something {n}.mp3"] = {"error": "AcoustID couldn't be reached (URLError)"}
        _, done = self.run_it()
        self.assertEqual(len(self.asked), curate.STOP_HEARING_AFTER, "once for each song, and no more once it's given up")
        self.assertIn("AcoustID couldn't be reached", done["said"])
        self.assertEqual(len(self.waiting()), 5, "every song is still looked up by its name")

    def test_a_key_it_turns_down_stops_it_at_once(self):
        for n in "AB":
            self.file(f"C - Something {n}")
            self.sounds[f"C - Something {n}.mp3"] = {"error": "invalid API key"}
        _, done = self.run_it()
        self.assertEqual(len(self.asked), 1)
        self.assertIn("AcoustID turned the key down (invalid API key)", done["said"])

    def test_what_you_said_it_is_comes_before_its_sound(self):
        self.file("C - Something")
        self.fake.add("A", "The Record", [("A1", "Song", LENGTH)])
        self.sounds_like("C - Something", recording("A", "Song"))
        self.answer_for("C - Something", "identify", note="E - Mine")
        _, done = self.run_it()
        entry = self.waiting()[KEY.format("C - Something")]
        self.assertEqual(done["added"], 0)
        self.assertIn('You said "E - Mine"', entry["why"])
        self.assertNotIn("options", entry, "not looked up under the sound's name")


class TheSwitch(Base):
    """Settings' switch for it: on unless you say no, and only offered where it can work."""
    def setUp(self):
        super().setUp()
        self.server = webapp.Server(("127.0.0.1", 0), webapp.Handler)
        self.server.settings_lock = threading.Lock()
        self.port = self.server.server_address[1]
        self.server.collection, self.server.hosts = webapp.Collection(webapp.app_paths()), {f"127.0.0.1:{self.port}"}
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        for patcher in (mock.patch.object(acoustid, "key", return_value="TestKey1"), mock.patch.object(curate, "has_chromaprint", return_value=True)):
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

    def test_it_starts_on(self):
        self.assertEqual(self.call("GET", "/api/settings/sound"), (200, dict(available=True, on=True)))

    def test_the_page_offers_it_only_where_it_can_work(self):
        with mock.patch.object(acoustid, "key", return_value=""):
            self.assertEqual(self.call("GET", "/api/settings/sound")[1]["available"], False, "no key, or ACOUSTID_KEY=off")
        with mock.patch.object(curate, "has_chromaprint", return_value=False):
            self.assertEqual(self.call("GET", "/api/settings/sound")[1]["available"], False, "no fingerprints without chromaprint")

    def test_turning_it_off_is_saved_and_takes_effect(self):
        self.assertEqual(self.call("POST", "/api/settings/sound", dict(on=False)), (200, dict(on=False)))
        self.assertIn("acoustid = false", self.saved())
        self.assertFalse(acoustid.on())
        config.load(self.cfg)
        self.assertFalse(acoustid.on(), "still off after a restart")

    def test_and_on_again(self):
        self.call("POST", "/api/settings/sound", dict(on=False))
        self.assertEqual(self.call("POST", "/api/settings/sound", dict(on=True)), (200, dict(on=True)))
        self.assertIn("acoustid = true", self.saved())
        self.assertTrue(acoustid.on())

    def test_only_true_or_false_will_do(self):
        for wrong in ("false", 0, None, []):
            with self.subTest(wrong):
                self.assertEqual(self.call("POST", "/api/settings/sound", dict(on=wrong))[0], 400)
        self.assertNotIn("acoustid", self.saved())

    def test_another_site_cant_change_it(self):
        self.assertEqual(self.call("POST", "/api/settings/sound", dict(on=False), headers={"Origin": "http://evil.example"})[0], 403)
        self.assertNotIn("acoustid", self.saved())


if __name__ == "__main__":
    unittest.main()
