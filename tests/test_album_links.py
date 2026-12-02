"""Album names you can click: where a song's album is shown (the play bar, Now Playing, its panel, Double-check), it's a link to the very page the Albums
shelf opens for it. Standard library only, and node when it's there:

    python -m unittest discover -s tests
"""
import json
import os
import re
import shutil
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _no_real_settings  # noqa: E402,E702,F401  first of all: keeps the tests away from your own settings, music and token

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "pressling", "web")


def read(name):
    with open(os.path.join(WEB, name), encoding="utf-8") as f:
        return f.read()


def body_of(app, head):
    start = app.index(head)
    return app[start:app.index("\n}\n", start) + 3]


# The page's own code, run in node with a stand-in for the page: el() gives back what it was asked to make, so the test can look at it.
HARNESS = r"""
const el = (tag, attrs, ...kids) => ({ tag, attrs: attrs || {}, kids: kids.flat(Infinity), getAttribute: (k) => (attrs || {})[k] });
let fxFull = false, routed = 0;
const location = { hash: "" };
const route = () => { routed++; };
%(helpers)s
const S = { lib: [], lists: new Map(), inSpotify: new Set() };
%(block)s
%(matcher)s
const song = (id, artist, title, album, more) => ({ id, artist, title, album, year: "1995", genre: "Acid", area: "library", ...(more || {}) });
S.lib = [song("a1", "Hallucinogen", "LSD", "Twisted"), song("a2", "Hallucinogen", "Orphan", "Twisted"),
         song("g1", "Artist One", "Song A", "Greatest Hits"), song("g2", "Artist Two", "Song B", "Greatest Hits"),
         song("s1", "Kiraforte", "Acid House (Hardcore Mix)", "")];
const linkOf = (s) => { const l = albumLink(s); return l && [l.kids.join(""), l.attrs.href, l.attrs.class, l.attrs.draggable]; };
const out = {};
out.one = linkOf(S.lib[0]);
out.shelf = Object.fromEntries(albumItems().flatMap((a) => a.songs.map((s) => [s.id, a.href])));
out.links = Object.fromEntries(S.lib.map((s) => [s.id, albumHref(s)]));
out.shared = [linkOf(S.lib[2]), linkOf(S.lib[3])];
out.single = [albumLink(S.lib[4]), albumHref(S.lib[4])];
out.review = albumHref(song("r1", "Hallucinogen", "LSD", "Twisted", { area: "review" }));
out.found = {}; // each link, given to the Songs page's own filter: the songs of that record, and none of another one with the same title
for (const s of S.lib.filter((x) => x.album)) {
  const p = new URLSearchParams(albumHref(s).split("?")[1]);
  out.found[s.id] = S.lib.filter(matcher({ q: "", album: p.get("album"), artist: p.get("artist") || "", area: p.get("area") || "library" })).map((x) => x.id);
}
const click = (l) => { const did = []; l.attrs.onclick({ currentTarget: l, preventDefault: () => did.push("prevent"), stopPropagation: () => did.push("stop") }); return did; };
const one = albumLink(S.lib[0]);
out.click = click(one);
location.hash = one.attrs.href;
out.again = [click(one), routed];
fxFull = true;
out.full = click(one);
const line = { scrollLeft: 90 };
one.attrs.onblur({ currentTarget: { parentElement: line } });
out.blur = line.scrollLeft;
S.lib = [song("a1", "Hallucinogen", "LSD", "Twisted"), song("x1", "Somebody", "Other", "Twisted")]; // the library read again: another record called Twisted now
out.reread = albumHref(S.lib[0]);
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "needs node to run the page's own code")
class TheLinks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app = read("app.js")
        helpers = "\n".join(re.search(rf"^const {name} = .*$", app, re.M).group(0) for name in ("fmt", "plural", "fold", "q2", "genresOf", "byTitle", "yearsOf", "artistsOf"))
        block = app[app.index("/* ---------- artist names you can click ---------- */"):app.index("\nfunction labelItems(")]  # the names, the Albums shelf, and the album links
        script = HARNESS % dict(helpers=helpers, block=block, matcher=body_of(app, "\nfunction matcher("))
        run = subprocess.run(["node", "-e", script], capture_output=True, text=True, encoding="utf-8", timeout=60)
        if run.returncode:
            raise AssertionError(run.stderr)
        cls.out = json.loads(run.stdout)

    def test_an_album_is_a_link_to_its_page(self):
        self.assertEqual(self.out["one"], ["Twisted", "#/songs?album=Twisted", "artist-link album-link", "false"])

    def test_it_opens_the_page_the_albums_shelf_opens(self):
        for sid, href in self.out["shelf"].items():
            self.assertEqual(self.out["links"][sid], href, sid)

    def test_two_records_with_one_title_stay_apart(self):
        self.assertEqual([link[1] for link in self.out["shared"]], ["#/songs?album=Greatest+Hits&artist=Artist+One", "#/songs?album=Greatest+Hits&artist=Artist+Two"])
        self.assertEqual(self.out["found"], {"a1": ["a1", "a2"], "a2": ["a1", "a2"], "g1": ["g1"], "g2": ["g2"]}, "each link's page has its own record's songs only")

    def test_a_single_has_no_album_to_go_to(self):
        self.assertEqual(self.out["single"], [None, ""])

    def test_a_song_not_in_the_library_yet_finds_its_album_everywhere(self):
        self.assertEqual(self.out["review"], "#/songs?album=Twisted&area=all")

    def test_a_click_is_the_album_alone_as_for_an_artist(self):
        self.assertEqual(self.out["click"], ["stop"])
        self.assertEqual(self.out["again"], [["stop", "prevent"], 1], "on that page already: it's shown again")
        self.assertEqual(self.out["full"], ["prevent"], "in Full view it's only words")
        self.assertEqual(self.out["blur"], 0)

    def test_the_links_follow_the_library(self):
        self.assertEqual(self.out["reread"], "#/songs?album=Twisted&artist=Hallucinogen", "a second record called Twisted now: this one is named by its artist")


class WhereItShows(unittest.TestCase):
    def setUp(self):
        self.app = read("app.js")

    def test_the_play_bar_shows_the_playing_songs_album_as_a_link(self):
        bar = body_of(self.app, "\nfunction showSong(")
        self.assertIn("albumLink(s)", bar)
        self.assertIn('fold(P.label).trim() !== fold(s.album).trim()', bar, "played from its own album: the album isn't said twice")

    def test_now_playing_the_panel_and_double_check_open_the_same_page(self):
        self.assertIn('el("a", { href: albumHref(s) }, s.album)', self.app)  # Now Playing, under the artist
        self.assertIn('k === "Album" ? el("a", { class: "fact-link", href: albumHref(s) }, v)', body_of(self.app, "\nfunction songFacts("))  # the panel, and About this song
        self.assertIn('["Album", s.album ? albumLink(s) : "none (a single)"]', body_of(self.app, "\nfunction doubleLines("))
        self.assertNotIn("songs({ album: s.album })", self.app, "no album link by its name alone")


PLAYLISTS = r"""
const el = (tag, attrs, ...kids) => ({ tag, attrs: attrs || {}, kids: kids.flat(Infinity) });
%(helpers)s
const OWN = "own:";
const own = [{ id: "58f3e974", name: "Favourites", ids: ["s1", "s2"] }, { id: "8841d31e", name: "303 Hypnosis", ids: ["s2"] }];
const spotify = [{ name: "💊 Rave Master Mix 💊", ids: ["s2"] }, { name: "Techno", ids: [] }];
const show = (parts) => parts.map((p) => (typeof p === "string" ? p : [p.kids.join(""), p.attrs.href, p.attrs.class]));
console.log(JSON.stringify({ own: show(inLists(own, (p) => OWN + p.id, { id: "s2" })), spotify: show(inLists(spotify, (p) => p.name, { id: "s2" })), none: inLists(spotify, (p) => p.name, { id: "s9" }) }));
"""


@unittest.skipUnless(shutil.which("node"), "needs node to run the page's own code")
class APlaylistInTheSongsPanel(unittest.TestCase):
    """The panel's Local playlists and Spotify playlists (also Now Playing's About this song): each name a link to that playlist's page, as the menu's are."""

    @classmethod
    def setUpClass(cls):
        app = read("app.js")
        cls.app = app
        helpers = "\n".join(re.search(rf"^const {name} = .*$", app, re.M).group(0) for name in ("q2", "inLists"))
        run = subprocess.run(["node", "-e", PLAYLISTS % dict(helpers=helpers)], capture_output=True, text=True, encoding="utf-8", timeout=60)
        if run.returncode:
            raise AssertionError(run.stderr)
        cls.out = json.loads(run.stdout)

    def test_each_playlist_is_a_link_to_its_page(self):
        from urllib.parse import urlencode
        page = lambda key: "#/songs?" + urlencode({"playlist": key, "area": "all"})  # how the menu links them
        self.assertEqual(self.out["own"], [["Favourites", page("own:58f3e974"), "fact-link"], ", ", ["303 Hypnosis", page("own:8841d31e"), "fact-link"]])
        self.assertEqual(self.out["spotify"], [["💊 Rave Master Mix 💊", page("💊 Rave Master Mix 💊"), "fact-link"]])

    def test_a_song_in_none_has_no_links(self):
        self.assertEqual(self.out["none"], [])

    def test_the_panel_uses_them_for_both_kinds(self):
        facts = body_of(self.app, "\nfunction songFacts(")
        self.assertIn("inLists(S.meta.own_playlists, (p) => OWN + p.id, s)", facts)
        self.assertIn("inLists(S.meta.my_playlists, (p) => p.name, s)", facts)
        self.assertIn('(x.length ? x : "None")', facts, "a song in none of them still says so")


if __name__ == "__main__":
    unittest.main()
