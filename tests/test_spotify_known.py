"""Spotify's own copy of a song, when Pressling knows its very track: the song's panel links it (Find it on), and Add to playlist puts that copy straight
into a Spotify playlist of yours, since Spotify takes its own copies from apps though never your files. Standard library only:

    python -m unittest discover -s tests
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _no_real_settings  # noqa: E402,E702,F401  first of all: keeps the tests away from your own settings, music and token
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from pressling import bring, spotify, webapp  # noqa: E402
from test_apply import Base  # noqa: E402
from test_spotify import OTHER, RAVE, FakeSpotify  # noqa: E402

ID = "abcdefghij0123456789ab"
WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "pressling", "web")


class KnowingTheTrack(Base):
    def setUp(self):
        super().setUp()
        for name in ("A - One", "B - Two"):
            self.song("Acid", name=name, notes="")  # (written from C:/old/<name>.mp3, the log says)
        self.paths = webapp.app_paths()
        self.fake = FakeSpotify({RAVE: [dict(name="One", artists=["A"], secs=5, local=False, uri=f"spotify:track:{ID}")], OTHER: []})
        self.run_check(self.fake)

    def client(self, fake):
        client = spotify.Client("id", self.paths, fetch=fake, sleep=lambda s: None)
        client.access, client.expires = "token", time.monotonic() + 999
        return client

    def run_check(self, fake):
        return spotify.check(self.client(fake), webapp.Collection(self.paths))

    def collection(self):
        c = webapp.Collection(self.paths)
        c.refresh()
        return c

    def sid(self, c, title):
        return next(s["id"] for s in c.songs.values() if s["title"] == title)

    def changing(self):
        client = self.client(self.fake)
        client.scope = spotify.TO_CHANGE
        return client

    def test_a_song_one_of_your_playlists_streams_is_known(self):
        c = self.collection()
        known = spotify.known_tracks(c)
        self.assertEqual(known[self.sid(c, "One")]["uri"], f"spotify:track:{ID}")
        self.assertNotIn(self.sid(c, "Two"), known, "nothing says where Two is on Spotify")

    def test_the_page_gets_each_songs_track(self):
        c = self.collection()
        self.assertEqual(c.snapshot()["meta"]["spotify_tracks"], {self.sid(c, "One"): ID})

    def test_another_length_is_another_cut(self):
        self.run_check(FakeSpotify({RAVE: [dict(name="One", artists=["A"], secs=60, local=False, uri=f"spotify:track:{ID}")], OTHER: []}))
        self.assertEqual(spotify.known_tracks(self.collection()), {})

    def test_the_page_hears_when_a_brought_songs_track_is_another_cut(self):
        track = "t" * 22
        bring._write_record(self.paths, {track: dict(state="brought", name="B - Two", file="C:/old/B - Two.mp3", secs=60, artists=["B"], title="Two")})  # Spotify's edit; the file became the full mix
        c = self.collection()
        meta = c.snapshot()["meta"]
        self.assertEqual(meta["spotify_tracks"][self.sid(c, "Two")], track, "still that song's track: its playlists count the file")
        self.assertEqual(meta["spotify_cuts"], {self.sid(c, "Two"): 60}, "One's track is as long as its file, so it isn't listed")

    def test_a_song_brought_from_spotify_is_that_track(self):
        track = "t" * 22
        bring._write_record(self.paths, {track: dict(state="brought", name="B - Two", file="C:/old/B - Two.mp3", secs=5, artists=["B"], title="Two")})  # (the log has it written from there)
        c = self.collection()
        self.assertEqual(spotify.known_tracks(c)[self.sid(c, "Two")]["uri"], f"spotify:track:{track}")

    def test_add_to_playlist_puts_spotifys_own_copy_in(self):
        c = self.collection()
        result = spotify.add_known(self.changing(), c, self.sid(c, "One"), [OTHER])
        self.assertEqual(self.fake.posts, [(OTHER, [f"spotify:track:{ID}"])])
        self.assertIn(f"Added to {OTHER}", result["message"])
        c = self.collection()
        other = next(p for p in spotify.playable(c.songs.values(), c.saved_lists, c.brought_links()) if p["name"] == OTHER)
        self.assertIn(self.sid(c, "One"), other["ids"], "the page counts it there at once, before the next Check Spotify")

    def test_a_song_whose_track_isnt_known_is_never_added(self):
        c = self.collection()
        result = spotify.add_known(self.changing(), c, self.sid(c, "Two"), [OTHER])
        self.assertEqual(self.fake.posts, [])
        self.assertIn("doesn't know", result["message"])

    def test_a_playlist_that_has_it_already_says_so(self):
        c = self.collection()
        result = spotify.add_known(self.changing(), c, self.sid(c, "One"), [RAVE])
        self.assertEqual(self.fake.posts, [])
        self.assertIn(f"Already in {RAVE}", result["message"])


def read(name):
    with open(os.path.join(WEB, name), encoding="utf-8") as f:
        return f.read()


def block(app, head, end="\n}\n"):
    start = app.index(head)
    return app[start:app.index(end, start) + len(end)]


HARNESS = r"""
const fold = (t) => (t || "").normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
const S = { meta: { spotify_tracks: { known: "%(id)s", cut: "%(id)s", longer: "%(id)s" }, spotify_cuts: { cut: 209, longer: 463 } } };
%(code)s
const show = (s) => findItOn(s).map((l) => [l.label, l.href, l.icon]);
console.log(JSON.stringify({
  record: show({ id: "known", artist: "Nostrum", title: "Polaris", link: "https://www.discogs.com/master/24464", notes: "matched by hand; downloaded from https://www.youtube.com/watch?v=ZFM1HLLhkzo; verified: x" }),
  upload: show({ id: "x", artist: "Kiraforte", title: "Acid House (Hardcore Mix)", link: "https://www.youtube.com/watch?v=2LUosE4AAQE", notes: "" }),
  bandcamp: show({ id: "x", artist: "xntxnxv", title: "My flesh decays", link: "https://xntxnxv.bandcamp.com/track/x", notes: "" }),
  byhand: show({ id: "x", artist: "Rank 1", title: "Airwave (Original Vocal Edit)", link: "https://www.discogs.com/master/7380", notes: "matched by hand" }),
  nothing: show({ id: "x", artist: "", title: "", link: "", notes: "" }),
  cut: findItOn({ id: "cut", artist: "Voodoo & Serano", title: "Blood Is Pumpin' (Original Club Mix)", secs: 463, link: "https://www.discogs.com/master/108907", notes: "" }).map((l) => [l.label, l.why]),
  longer: findItOn({ id: "longer", artist: "A", title: "B (Edit)", secs: 209, link: "", notes: "" }).map((l) => [l.label, l.why]),
  same: findItOn({ id: "known", artist: "Nostrum", title: "Polaris", secs: 300, link: "", notes: "" }).map((l) => [l.label, l.why]),
  swapped: show({ id: "x", artist: "Frost", title: "Acid Phase (Club Version)", link: "https://www.discogs.com/master/86008", notes: "better copy from https://www.youtube.com/watch?v=cgEPZPuf7mE, on your yes: the full Club Version; verified: by its sound; downloaded from https://www.youtube.com/watch?v=0W2LFZmOftI" }),
}));
"""


@unittest.skipUnless(shutil.which("node"), "needs node to run the page's own code")
class FindItOn(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app = read("app.js")
        code = "\n".join((block(app, "\nfunction clock("), block(app, "const siteOf = ", "\n};\n"), block(app, "\nfunction shopLink("), block(app, "\nfunction findItOn(")))
        run = subprocess.run(["node", "-e", HARNESS % dict(id=ID, code=code)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        if run.returncode:
            raise AssertionError(run.stderr)
        cls.out = json.loads(run.stdout)

    def test_a_song_with_its_record_its_upload_and_its_spotify_track(self):
        self.assertEqual([link[0] for link in self.out["record"]], ["Discogs", "Buy", "YouTube", "Spotify"])
        self.assertEqual(self.out["record"][2][1], "https://www.youtube.com/watch?v=ZFM1HLLhkzo", "the upload it was downloaded from")
        self.assertEqual(self.out["record"][3][1], f"https://open.spotify.com/track/{ID}")

    def test_a_song_from_its_upload_searches_discogs(self):
        self.assertEqual([link[0] for link in self.out["upload"]], ["Search Discogs", "YouTube"])
        self.assertTrue(self.out["upload"][0][1].startswith("https://www.discogs.com/search/?q=Kiraforte%20Acid%20House"))

    def test_another_site_is_named_by_its_address(self):
        self.assertEqual([link[0] for link in self.out["bandcamp"]], ["Search Discogs", "Search YouTube", "xntxnxv.bandcamp.com"])

    def test_youtube_is_searched_with_the_mix_when_no_upload_is_known(self):
        self.assertEqual([link[0] for link in self.out["byhand"]], ["Discogs", "Buy", "Search YouTube"])
        self.assertEqual(self.out["byhand"][2][1:], ["https://www.youtube.com/results?search_query=Rank%201%20Airwave%20(Original%20Vocal%20Edit)", "search"])

    def test_a_known_upload_is_not_searched_for_too(self):
        self.assertNotIn("Search YouTube", [link[0] for link in self.out["record"] + self.out["upload"]])

    def test_a_swapped_song_links_the_copy_it_is_now(self):
        self.assertEqual([link[1] for link in self.out["swapped"] if link[0] == "YouTube"], ["https://www.youtube.com/watch?v=cgEPZPuf7mE"],
                         "not the short cut it was first downloaded as")

    def test_spotify_says_when_its_track_is_a_shorter_cut(self):
        label, why = self.out["cut"][-1]
        self.assertEqual(label, "Spotify (3:29 cut)")
        self.assertEqual(why, "Spotify's track is a 3:29 cut of this song, and yours is 7:43")

    def test_spotify_says_when_its_track_is_a_longer_version(self):
        self.assertEqual(self.out["longer"][-1][0], "Spotify (7:43 version)")

    def test_the_same_cut_is_plain_spotify(self):
        self.assertEqual(self.out["same"][-1], ["Spotify", None])

    def test_spotify_only_when_known_and_nothing_to_search_for_without_a_name(self):
        self.assertEqual(self.out["nothing"], [])


class ThePanel(unittest.TestCase):
    def setUp(self):
        self.app = read("app.js")

    def test_three_buttons_then_find_it_on(self):
        panel = block(self.app, "\nfunction paintPanel(")
        self.assertIn("favButton(s), listButton([s.id], songName(s) || s.file), radioButton(s)),\n    findLine(s),", panel.replace("\r\n", "\n"))
        self.assertNotRegex(self.app, r"spotifyButton|addToSpotify\(", "Add to playlist has the Spotify playlists now")

    def test_add_to_playlist_has_spotifys_playlists_for_one_song(self):
        lists = block(self.app, "\nfunction addToList(")
        self.assertIn("spotifySection(one, fromSpotify)", lists)
        self.assertIn('post("/api/spotify/add", { id: s.id, playlists: [n] })', block(self.app, "\nfunction spotifySection("))

    def test_both_lists_have_room(self):
        """Yours keep about six rows and Spotify's take the rest of a taller box, so neither is squeezed to two rows by the other."""
        self.assertIn('if (spotify) box.classList.add("two-lists");', block(self.app, "\nfunction addToList("))
        self.assertIn('class: "modal-list own"', block(self.app, "\nfunction addToList("))
        self.assertIn('class: "modal-list on-spotify"', block(self.app, "\nfunction spotifySection("))
        css = read("style.css")
        self.assertRegex(css, r"\.modal\.two-lists \.modal-list\.own \{ flex: none; max-height: [^}]+\}")
        self.assertRegex(css, r"\.modal\.two-lists \.modal-list\.on-spotify \{ flex: 1 1 auto; min-height: \d+px; \}")

    def test_the_box_at_the_top_finds_your_playlists(self):
        """Someone typed a playlist's name in the box at the top and nothing happened: it only named a new playlist. Now it finds yours as you
        type, and Make it still starts a new one. Enter starts one only when none of yours has that in its name, so typing to find one never
        makes a stray playlist, and Enter doesn't also press the row it lands on."""
        lists = block(self.app, "\nfunction addToList(")
        self.assertIn('placeholder: "Find a playlist, or name a new one"', lists)
        self.assertIn("mine.filter((p) => nameFits(p.name, name.value))", lists)
        self.assertIn('name.addEventListener("input", paint);', lists)
        self.assertIn("if (!paint().length) return make();", lists)
        self.assertIn("e.preventDefault();", lists)
        self.assertNotIn('if (e.key === "Enter") make();', lists)
        self.assertIn("names.filter((n) => nameFits(n, find.value))", block(self.app, "\nfunction spotifySection("), "Spotify's box finds them the same way")


FINDS = r"""
const fold = (t) => (t || "").normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase();
%(code)s
const lists = ["Raw Acid Techno · Squat Party", "Acid", "Nonstop Hard Trance · Peak Hour", "Hardcore, Hard Acid & Frenchcore · Flat Out", "Favourites"];
const found = (typed) => lists.filter((n) => nameFits(n, typed));
console.log(JSON.stringify({ squat: found("squat"), anyOrder: found("party  RAW"), acid: found("acid"), accents: nameFits("Café del Mar", "cafe"), blank: found("  ").length, nothing: found("dubstep") }));
"""


@unittest.skipUnless(shutil.which("node"), "needs node to run the page's own code")
class FindingYourPlaylists(unittest.TestCase):
    """What the box in Add to playlist finds, with the page's own nameFits."""

    @classmethod
    def setUpClass(cls):
        code = re.search(r"^const nameFits = .*$", read("app.js"), re.M).group(0)
        run = subprocess.run(["node", "-e", FINDS % dict(code=code)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        if run.returncode:
            raise AssertionError(run.stderr)
        cls.out = json.loads(run.stdout)

    def test_part_of_a_name_finds_it(self):
        self.assertEqual(self.out["squat"], ["Raw Acid Techno · Squat Party"])

    def test_words_in_any_order_and_any_capitals(self):
        self.assertEqual(self.out["anyOrder"], ["Raw Acid Techno · Squat Party"])

    def test_a_word_finds_every_list_with_it(self):
        self.assertEqual(self.out["acid"], ["Raw Acid Techno · Squat Party", "Acid", "Hardcore, Hard Acid & Frenchcore · Flat Out"])

    def test_accents_aside(self):
        self.assertTrue(self.out["accents"])

    def test_nothing_typed_shows_them_all_and_a_new_name_none(self):
        self.assertEqual(self.out["blank"], 5)
        self.assertEqual(self.out["nothing"], [])


if __name__ == "__main__":
    unittest.main()
