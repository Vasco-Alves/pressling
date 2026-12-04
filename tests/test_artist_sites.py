"""Find them on, at the top of an artist's page: their Discogs page, the sites Discogs lists for them and their Spotify page. Only that very artist: the one
the records of your songs credit, and the one Spotify credits on the tracks Pressling knows are your songs. Never a guess from the name. Standard library only:

    python -m unittest discover -s tests
"""
import hashlib
import http.client
import json
import os
import re
import sys
import threading
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _no_real_settings  # noqa: E402,E702,F401  first of all: keeps the tests away from your own settings, music and token
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from pressling import artist_sites, bring, discogs, spotify, webapp  # noqa: E402
from test_apply import Base  # noqa: E402

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "pressling", "web")
ARMIN_ON_SPOTIFY = "0SfsnGyD8FpIN4U4WCkBZ5"


def credit(name, number, anv="", role=""):
    return dict(name=name, anv=anv, id=number, join="", role=role, tracks="")


def record(number, artists, *tracks):
    return dict(id=number, artists=artists, tracklist=[dict(position=str(n + 1), title=t[0], duration="", **({"artists": t[1]} if len(t) > 1 and t[1] else {}),
                                                         **({"extraartists": t[2]} if len(t) > 2 else {})) for n, t in enumerate(tracks)])


ARMIN_PAGE = dict(id=12, name="Armin van Buuren", uri="https://www.discogs.com/artist/12-Armin-van-Buuren",
                  urls=["https://www.facebook.com/arminvanbuuren", "http://www.arminvanbuuren.com", "https://de.wikipedia.org/wiki/Armin_van_Buuren",
                        "https://en.wikipedia.org/wiki/Armin_van_Buuren", "https://www.myspace.com/arminvanbuuren", f"https://open.spotify.com/artist/{ARMIN_ON_SPOTIFY}",
                        "www.youtube.com/user/arminvanbuuren", "javascript:alert(1)", "https://open.spotify.com/album/aaaaaaaaaaaaaaaaaaaaaa", "https://soundcloud.com/arminvanbuuren"])


class WithRecords(Base):
    def setUp(self):
        super().setUp()
        self.paths = webapp.app_paths()
        self.cache = os.path.join(self.paths["cache"], "discogs")
        os.makedirs(self.cache, exist_ok=True)
        self.online, self.asked = {}, []  # what Discogs would answer for what isn't saved yet, and what it was asked
        patcher = mock.patch.object(discogs, "_request", side_effect=self.discogs)  # never the network
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(setattr, discogs, "CACHE_DIR", discogs.CACHE_DIR)

    def discogs(self, url, binary=False):
        self.asked.append(url.removeprefix(discogs.API))
        return self.online.get(url.removeprefix(discogs.API))

    def save(self, path, answer):
        with open(os.path.join(self.cache, hashlib.sha1((discogs.API + path).encode("utf-8")).hexdigest() + ".json"), "w", encoding="utf-8") as f:
            json.dump(answer, f)

    def add(self, name, link):
        self.song("Trance", name=name, notes="")
        self.rows[-1]["discogs"] = link
        self.save_log()

    def collection(self):
        c = webapp.Collection(self.paths)
        c.refresh()
        return c

    def ids(self, c, artist):
        return [s["id"] for s in c.songs.values() if artist in artist_sites.names_in(s["artist"])]

    def links(self, artist):
        c = self.collection()
        return artist_sites.find(c, dict(name=artist, ids=self.ids(c, artist)))["links"]

    def shown(self, artist):
        return [(link["label"], link["href"]) for link in self.links(artist)]


class OnDiscogs(WithRecords):
    def test_the_artist_the_record_credits_and_the_sites_their_discogs_page_lists(self):
        self.add("Armin van Buuren - Communication", "https://www.discogs.com/release/100-Armin-Communication")
        self.save("/releases/100", record(100, [credit("Armin van Buuren", 12, anv="Armin")], ("Communication",)))
        self.save("/artists/12", ARMIN_PAGE)
        self.assertEqual(self.shown("Armin van Buuren"), [
            ("Discogs", "https://www.discogs.com/artist/12-Armin-van-Buuren"),
            ("Spotify", f"https://open.spotify.com/artist/{ARMIN_ON_SPOTIFY}"),
            ("YouTube", "https://www.youtube.com/user/arminvanbuuren"),
            ("SoundCloud", "https://soundcloud.com/arminvanbuuren"),
            ("arminvanbuuren.com", "http://www.arminvanbuuren.com"),
            ("Wikipedia", "https://en.wikipedia.org/wiki/Armin_van_Buuren"),
            ("Facebook", "https://www.facebook.com/arminvanbuuren")], "where to hear them, their site, about them, the rest; the English Wikipedia; no MySpace, no script, no album for an artist")
        self.assertEqual(self.links("Armin van Buuren")[0]["why"], "The artist credited on the Discogs record of 1 of your songs")
        self.assertEqual(self.asked, [], "it was all saved: Discogs wasn't asked")

    def test_two_sites_of_no_known_kind_at_most(self):
        self.add("Rank 1 - Airwave", "https://www.discogs.com/release/500")
        self.save("/releases/500", record(500, [credit("Rank 1", 31)], ("Airwave",)))
        self.save("/artists/31", dict(id=31, urls=["https://www.rank-1.com", "https://ffm.bio/rank1official", "https://rank1fanblog.blogspot.com/", "https://twitter.com/rank1official"]))
        self.assertEqual([label for label, _ in self.shown("Rank 1")], ["Discogs", "rank-1.com", "ffm.bio", "X"], "their own site, not every fan's blog")

    def test_the_name_the_record_prints_is_that_artist_too(self):
        self.add("Armin - Communication", "https://www.discogs.com/release/100")
        self.save("/releases/100", record(100, [credit("Armin van Buuren", 12, anv="Armin")], ("Communication",)))
        self.save("/artists/12", ARMIN_PAGE)
        self.assertEqual(self.shown("Armin")[0], ("Discogs", "https://www.discogs.com/artist/12-Armin-van-Buuren"))

    def test_a_compilation_credits_each_track_its_own_artist(self):
        self.add("Rank 1 - Breathing (Airwave) (Full Vocal Mix)", "https://www.discogs.com/release/200")
        self.save("/releases/200", record(200, [credit("Various", 194)], ("Airwave", [credit("Rank 1 (2)", 32)]),
                                          ("Breathing (Airwave) (Vocal Mix)", [credit("Rank 1", 31)])))
        self.assertEqual(self.shown("Rank 1"), [("Discogs", "https://www.discogs.com/artist/31")], "its own track, by its name without the mix; no page saved, so no sites")
        self.assertEqual(self.asked, ["/artists/31"])

    def test_a_song_the_compilation_doesnt_list_gets_a_search_not_a_guess(self):
        self.add("Rank 1 - Something Else", "https://www.discogs.com/release/200")
        self.save("/releases/200", record(200, [credit("Various", 194)], ("Airwave", [credit("Rank 1", 31)])))
        self.assertEqual(self.shown("Rank 1"), [("Search Discogs", "https://www.discogs.com/search/?q=Rank%201&type=artist")])

    def test_two_artists_of_one_name_coming_out_even_give_no_guess(self):
        self.add("Equator - One", "https://www.discogs.com/release/301")
        self.add("Equator - Two", "https://www.discogs.com/release/302")
        self.save("/releases/301", record(301, [credit("Equator (3)", 50)], ("One",)))
        self.save("/releases/302", record(302, [credit("Equator (5)", 51)], ("Two",)))
        self.assertEqual(self.shown("Equator")[0][0], "Search Discogs")
        self.add("Equator - Three", "https://www.discogs.com/release/303")
        self.save("/releases/303", record(303, [credit("Equator (3)", 50)], ("Three",)))
        self.assertEqual(self.shown("Equator")[0], ("Discogs", "https://www.discogs.com/artist/50"), "two songs of three")

    def test_a_guest_the_track_features(self):
        self.add("Chris Liberator & Sam DFL & Tab K - Wall Of Acid", "https://www.discogs.com/release/400")
        self.save("/releases/400", record(400, [credit("Chris Liberator", 70), credit("Sam DFL", 71)], ("Wall Of Acid", None, [credit("Tab K", 77, role="Featuring, Vocals")])))
        self.assertEqual(self.shown("Tab K")[0], ("Discogs", "https://www.discogs.com/artist/77"))
        self.assertEqual(self.shown("Sam DFL")[0], ("Discogs", "https://www.discogs.com/artist/71"))

    def test_a_record_crediting_another_artist_says_nothing_about_this_one(self):
        self.add("Rank 1 - Airwave", "https://www.discogs.com/release/500")
        self.save("/releases/500", record(500, [credit("Rank 2", 33)], ("Airwave",)))
        self.assertEqual(self.shown("Rank 1")[0][0], "Search Discogs")

    def test_records_not_saved_yet_are_asked_for_a_few_at_most(self):
        for n in range(5):
            self.add(f"Nostrum - Song {n}", f"https://www.discogs.com/release/60{n}")
            self.online[f"/releases/60{n}"] = record(600 + n, [credit("Nostrum", 60)], (f"Song {n}",))
        links = self.links("Nostrum")
        self.assertEqual(links[0]["href"], "https://www.discogs.com/artist/60")
        self.assertEqual(links[0]["why"], f"The artist credited on the Discogs records of {artist_sites.FETCH_MOST} of your songs")
        self.assertEqual(len([p for p in self.asked if p.startswith("/releases/")]), artist_sites.FETCH_MOST)
        self.asked.clear()
        self.links("Nostrum")
        self.assertEqual([p for p in self.asked if p.startswith("/releases/")], [], "those are kept now, so that's enough to go by")

    def test_a_saved_record_naming_the_artist_is_enough(self):
        self.add("Nostrum - Baby", "https://www.discogs.com/release/700")
        self.add("Nostrum - Brainstorm", "https://www.discogs.com/release/701")
        self.save("/releases/700", record(700, [credit("Nostrum", 60)], ("Baby",)))
        self.links("Nostrum")
        self.assertEqual(self.asked, ["/artists/60"], "the other record isn't asked for")

    def test_without_a_token_or_the_network_it_gives_what_it_has(self):
        self.add("Nostrum - Baby", "https://www.discogs.com/release/700")
        for trouble in (SystemExit("No Discogs token found."), OSError("no network"), RuntimeError("Discogs request kept failing")):
            with self.subTest(trouble=trouble), mock.patch.object(discogs, "_request", side_effect=trouble):
                self.assertEqual(self.shown("Nostrum"), [("Search Discogs", "https://www.discogs.com/search/?q=Nostrum&type=artist")])

    def test_only_the_artists_own_songs_count(self):
        self.add("Armin van Buuren - Communication", "https://www.discogs.com/release/100")
        self.add("Someone Else - Communication", "https://www.discogs.com/release/800")
        self.save("/releases/100", record(100, [credit("Armin van Buuren", 12)], ("Communication",)))
        self.save("/releases/800", record(800, [credit("Armin van Buuren", 13)], ("Communication",)))  # (a song the page wrongly sent along)
        c = self.collection()
        everyone = [s["id"] for s in c.songs.values()]
        self.assertEqual(artist_sites.find(c, dict(name="Armin van Buuren", ids=everyone))["links"][0]["href"], "https://www.discogs.com/artist/12")

    def test_a_bad_request_is_refused(self):
        c = self.collection()
        for body in (dict(), dict(name="", ids=[]), dict(name="A", ids="x"), dict(name=["A"], ids=[]), dict(name="A", ids=[1])):
            with self.subTest(body=body):
                self.assertEqual(artist_sites.find(c, body), dict(error="bad request"))


class OnSpotify(WithRecords):
    def setUp(self):
        super().setUp()
        self.add("Armin van Buuren - Communication", "https://www.discogs.com/release/100")
        self.secs = round(next(s for s in self.collection().songs.values() if s["title"] == "Communication")["secs"])

    def playlists(self, *entries):
        with open(spotify.cache_path(self.paths), "w", encoding="utf-8") as f:
            json.dump({"id0": dict(snapshot="v1", name="Trance", entries=list(entries))}, f)

    def entry(self, artists, ids, name="Communication", track="t" * 22, **more):
        return dict(name=name, artists=artists, artist_ids=ids, album="", secs=self.secs, local=False, uri=f"spotify:track:{track}", **more)

    def test_the_artist_spotify_credits_on_your_songs_track(self):
        self.add("Armin van Buuren & Ferry Corsten - Exhale", "")
        self.playlists(self.entry(["Armin van Buuren", "Ferry Corsten"], [ARMIN_ON_SPOTIFY, "f" * 22], name="Exhale"))
        armin = next(link for link in self.links("Armin van Buuren") if link["label"] == "Spotify")
        self.assertEqual(armin["href"], f"https://open.spotify.com/artist/{ARMIN_ON_SPOTIFY}", "not the other artist on the track")
        self.assertEqual(armin["why"], "The artist of 1 of your songs on Spotify")
        self.assertIn(("Spotify", "https://open.spotify.com/artist/" + "f" * 22), self.shown("Ferry Corsten"))

    def test_it_comes_before_the_one_discogs_lists(self):
        self.save("/releases/100", record(100, [credit("Armin van Buuren", 12)], ("Communication",)))
        self.save("/artists/12", dict(ARMIN_PAGE, urls=["https://open.spotify.com/artist/" + "z" * 22]))
        self.playlists(self.entry(["Armin van Buuren"], [ARMIN_ON_SPOTIFY]))
        self.assertEqual([link["href"] for link in self.links("Armin van Buuren") if link["label"] == "Spotify"], [f"https://open.spotify.com/artist/{ARMIN_ON_SPOTIFY}"])

    def test_a_playlist_kept_without_artists_ids_gives_none(self):
        entry = self.entry(["Armin van Buuren"], [ARMIN_ON_SPOTIFY])
        del entry["artist_ids"]
        self.playlists(entry)
        self.assertNotIn("Spotify", [link["label"] for link in self.links("Armin van Buuren")])

    def test_a_song_brought_from_spotify_under_a_name_spotify_tells_apart(self):
        self.add("Tim Taylor - Bang", "")
        track = "b" * 22
        bring._write_record(self.paths, {track: dict(state="brought", name="Tim Taylor - Bang", file="C:/old/Tim Taylor - Bang.mp3", secs=self.secs,
                                                     artists=["Tim Taylor (Missile Records)"], title="Bang")})  # (the log has it written from there)
        self.playlists(self.entry(["Tim Taylor (Missile Records)"], ["m" * 22], name="Bang", track=track))
        self.assertIn(("Spotify", "https://open.spotify.com/artist/" + "m" * 22), self.shown("Tim Taylor"))

    def test_a_track_of_another_song_says_nothing(self):
        self.playlists(self.entry(["Armin van Buuren"], [ARMIN_ON_SPOTIFY], name="Something Else"))
        self.assertNotIn("Spotify", [link["label"] for link in self.links("Armin van Buuren")])


class FromThePage(WithRecords):
    def test_the_page_asks_and_gets_them(self):
        self.add("Armin van Buuren - Communication", "https://www.discogs.com/release/100")
        self.save("/releases/100", record(100, [credit("Armin van Buuren", 12)], ("Communication",)))
        self.save("/artists/12", ARMIN_PAGE)
        c = self.collection()
        server = webapp.Server(("127.0.0.1", 0), webapp.Handler)
        port = server.server_address[1]
        server.collection, server.hosts = c, {f"127.0.0.1:{port}"}
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        conn.request("POST", "/api/artist/links", body=json.dumps(dict(name="Armin van Buuren", ids=self.ids(c, "Armin van Buuren"))),
                     headers={"Host": f"127.0.0.1:{port}", "Content-Type": "application/json"})
        r = conn.getresponse()
        answer = json.loads(r.read())
        conn.close()
        self.assertEqual(r.status, 200)
        self.assertEqual(answer["links"][0]["href"], "https://www.discogs.com/artist/12-Armin-van-Buuren")

    def test_the_artists_page_shows_them_under_the_name(self):
        with open(os.path.join(WEB, "app.js"), encoding="utf-8") as f:
            js = f.read()
        head = re.search(r"function artistHead\(name, songs\) \{.*?\n\}", js, re.S)[0]
        self.assertIn("below: findThemOn(name, songs)", head)
        find = re.search(r"function findThemOn\(name, songs\) \{.*?\n\}", js, re.S)[0]
        self.assertIn('post("/api/artist/links"', find)
        self.assertIn('"Find them on"', find)
        self.assertIn("elsewhere.delete(name)", find, "a failed ask is asked again next time")
        self.assertIn("/^https?:\\/\\//i.test(l.href", find, "only web links")


if __name__ == "__main__":
    unittest.main()
