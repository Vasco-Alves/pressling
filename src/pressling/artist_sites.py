"""Where an artist is on other sites, for the top of their page (Find them on): their Discogs page, the sites Discogs lists for them, and their
Spotify page. Only that very artist, never a guess from a name: the Discogs artist is the one the records of your songs credit (most of them
agreeing), and the Spotify artist the one credited on the Spotify tracks Pressling knows are your songs (spotify.known_tracks). With no Discogs
artist to go by, the page gets a search for the name instead."""
import collections
import hashlib
import http.client
import json
import os
import re
import urllib.parse

from . import discogs, keys, spotify, webapp

FETCH_MOST = 3  # records not saved yet that one artist's page may ask Discogs for, when none of the saved ones names the artist (a second or so each)
LINKS_MOST = 10
WEBSITES_MOST = 2  # sites of no known kind: their own is usually listed first, and fans' blogs after it
ASK_MOST = 400  # songs one request may name: more only repeat what the first ones say
NOT_ARTISTS = {194, 355, 118760}  # Discogs's Various, Unknown Artist and No Artist
SPOTIFY_ID = re.compile(r"[A-Za-z0-9]{22}")
SPOTIFY_ARTIST = re.compile(r"https?://open\.spotify\.com/(?:intl-[a-z]{2}(?:-[a-z]{2})?/)?artist/([A-Za-z0-9]{22})(?:[/?#]\S*)?", re.I)
DISCOGS_ARTIST = re.compile(r"https://www\.discogs\.com/artist/\d{1,12}(?:-[^\s/?#]*)?")
LISTEN, WEBSITE, READ, SOCIAL = range(4)  # the order the page shows them in: where to hear them first, their own site, about them, and then the rest
SITES = (("open.spotify.com", "Spotify", "spotify", LISTEN), ("youtube.com", "YouTube", "youtube", LISTEN), ("youtu.be", "YouTube", "youtube", LISTEN),
         ("soundcloud.com", "SoundCloud", "link", LISTEN), ("bandcamp.com", "Bandcamp", "link", LISTEN), ("beatport.com", "Beatport", "link", LISTEN),
         ("music.apple.com", "Apple Music", "link", LISTEN), ("itunes.apple.com", "Apple Music", "link", LISTEN), ("deezer.com", "Deezer", "link", LISTEN),
         ("tidal.com", "Tidal", "link", LISTEN), ("mixcloud.com", "Mixcloud", "link", LISTEN), ("ra.co", "Resident Advisor", "link", READ),
         ("residentadvisor.net", "Resident Advisor", "link", READ), ("wikipedia.org", "Wikipedia", "link", READ), ("musicbrainz.org", "MusicBrainz", "link", READ),
         ("last.fm", "Last.fm", "link", READ), ("facebook.com", "Facebook", "link", SOCIAL), ("instagram.com", "Instagram", "link", SOCIAL),
         ("twitter.com", "X", "link", SOCIAL), ("x.com", "X", "link", SOCIAL), ("tiktok.com", "TikTok", "link", SOCIAL))
LEFT_OUT = ("myspace.com", "plus.google.com", "discogs.com")  # sites that are gone, and Discogs itself (their Discogs page is the first link already)
BRACKETS = re.compile(r"\s*[([][^)\]]*[)\]]")
LISTED = "Listed on their Discogs page"


def names_in(artist):
    """The artists of a song as the page splits them: "A & B" is two."""
    return [a.strip() for a in (artist or "").split(" & ") if a.strip()]


def find(collection, body):
    """{links: [{label, href, icon, why}]} for the artist `name` of the songs the page names (`ids`), or {error}."""
    name, ids = body.get("name"), body.get("ids")
    if not isinstance(name, str) or not name.strip() or len(name) > 500 or not isinstance(ids, list) or not all(isinstance(i, str) for i in ids):
        return dict(error="bad request")
    name = name.strip()
    with collection.lock:  # what's needed from the library, read at once; Discogs is asked after, with the library free again
        songs = [s for s in (collection.songs.get(i) for i in list(dict.fromkeys(ids))[:ASK_MOST]) if s and name in names_in(s["artist"])]
        on_spotify = spotify_artists(collection, name, songs)
        records = [(webapp.record_of(s["link"]), s["title"]) for s in songs]
        cache = collection.paths.get("cache")
    return dict(links=links_for(name, records, on_spotify, os.path.join(cache, "discogs") if cache else ""))


def links_for(name, records, on_spotify, cache_dir):
    """The links, in the order the page shows them: Discogs, Spotify, then their own sites as Discogs lists them."""
    votes, count = discogs_artists(name, records, cache_dir)
    artist = winner(votes)
    page = (saved(cache_dir, f"/artists/{artist}") or ask(cache_dir, f"/artists/{artist}")) if artist else None
    out, seen = [], set()

    def put(label, href, icon, why):
        if href and href not in seen and label not in {x["label"] for x in out}:
            seen.add(href)
            out.append(dict(label=label, href=href, icon=icon, why=why))

    if artist:
        uri = str((page or {}).get("uri") or "")
        put("Discogs", uri if DISCOGS_ARTIST.fullmatch(uri) else f"https://www.discogs.com/artist/{artist}", "disc",
            f"The artist credited on the Discogs record{'s' if count > 1 else ''} of {count} of your songs")
    else:
        put("Search Discogs", f"https://www.discogs.com/search/?q={urllib.parse.quote(name)}&type=artist", "search", "Discogs doesn't say which artist this is yet, so this searches for the name")
    listed = [u.strip() for u in (page or {}).get("urls") or [] if isinstance(u, str) and u.strip()]
    tracks = winner(on_spotify)
    if tracks:
        n = on_spotify[tracks]
        put("Spotify", f"https://open.spotify.com/artist/{tracks}", "spotify", f"The artist of {n} of your songs on Spotify")
    else:
        m = next((SPOTIFY_ARTIST.fullmatch(u) for u in listed if SPOTIFY_ARTIST.fullmatch(u)), None)
        if m:
            put("Spotify", f"https://open.spotify.com/artist/{m[1]}", "spotify", LISTED)
    sites = [(site, n) for n, site in enumerate(map(site_of, listed)) if site and site[0] != "Spotify"]  # (a Spotify album or playlist isn't the artist's page)
    others = 0
    for site, _ in sorted(sites, key=lambda x: (x[0][3], "wikipedia.org" in x[0][1] and "//en.wikipedia.org" not in x[0][1], x[1])):  # their English Wikipedia page before the others
        others += site[3] == WEBSITE
        if site[3] != WEBSITE or others <= WEBSITES_MOST:
            put(*site[:3], LISTED)
    return out[:LINKS_MOST]


def discogs_artists(name, records, cache_dir):
    """(Counter of the Discogs artist ids that the records credit as `name`, one vote a song; how many songs the winner has).
    Saved answers first. Only when none of them names the artist are a few records asked for."""
    votes, unsaved = collections.Counter(), []
    for record, title in records:
        if not record or not cache_dir:
            continue
        kind, rid = record.split("/")
        path = f"/{kind}s/{rid}"
        found = saved(cache_dir, path)
        who = credited(found, name, title) if found is not None else None
        if found is None:
            unsaved.append((path, title))
        elif who:
            votes[who] += 1
    if not votes:
        asked = {}
        for path, title in unsaved:
            if path not in asked:
                if len(asked) >= FETCH_MOST:
                    continue
                asked[path] = ask(cache_dir, path)
            who = credited(asked[path], name, title) if asked[path] else None
            if who:
                votes[who] += 1
    best = winner(votes)
    return votes, votes[best] if best else 0


def winner(votes):
    """The one most songs agree on, or None when there's none or two come out even."""
    top = votes.most_common(2)
    return top[0][0] if top and (len(top) == 1 or top[0][1] > top[1][1]) else None


def credits(record, title):
    """Who a record credits for this song: the track's own artists when it has them (on a compilation, a split record) and whoever the track
    features; otherwise the record's artists."""
    whole, bare = keys.plain(title or ""), keys.plain(BRACKETS.sub("", title or ""))
    tracks = []
    for t in record.get("tracklist") or []:
        if isinstance(t, dict):
            tracks += [t, *[x for x in t.get("sub_tracks") or [] if isinstance(x, dict)]]
    found = [t for t in tracks if keys.plain(str(t.get("title") or "")) == whole or (bare and keys.plain(BRACKETS.sub("", str(t.get("title") or ""))) == bare)]
    own = [a for t in found for a in t.get("artists") or [] if isinstance(a, dict)]
    guests = [a for t in found for a in t.get("extraartists") or [] if isinstance(a, dict) and "featuring" in str(a.get("role") or "").lower()]
    return (own or [a for a in record.get("artists") or [] if isinstance(a, dict)]) + guests


def credited(record, name, title):
    """The Discogs artist id a record credits as `name` for this song, by the name Discogs gives the artist or the one the record prints.
    None when it credits nobody of that name, or two artists of it."""
    want = keys.plain(name)
    ids = {a.get("id") for a in credits(record, title)
           if want in (keys.plain(discogs.clean_name(str(a.get("name") or ""))), keys.plain(discogs.clean_name(str(a.get("anv") or ""))))}
    ids = {i for i in ids if type(i) is int and i > 0 and i not in NOT_ARTISTS}
    return ids.pop() if want and len(ids) == 1 else None


def spotify_artists(collection, name, songs):
    """Counter of the Spotify artist ids credited as `name` on the Spotify tracks Pressling knows are these songs, as your playlists saved them (one vote a track)."""
    known = spotify.known_tracks(collection)
    uris = {known[s["id"]]["uri"] for s in songs if s["id"] in known}
    want, votes, counted = keys.plain(name), collections.Counter(), set()
    for playlist in (collection.saved_lists or {}).values():
        for e in (playlist.get("entries") if isinstance(playlist, dict) else None) or []:
            uri = e.get("uri") if isinstance(e, dict) else None
            if not isinstance(uri, str) or uri not in uris or uri in counted:
                continue
            artists, ids = e.get("artists"), e.get("artist_ids")
            if not isinstance(artists, list) or not isinstance(ids, list) or len(artists) != len(ids):
                continue  # (a playlist saved before Pressling kept the artists' ids: the next Check Spotify reads it again)
            counted.add(uri)
            found = {i for a, i in zip(artists, ids) if isinstance(a, str) and isinstance(i, str) and SPOTIFY_ID.fullmatch(i)
                     and want in (keys.plain(a), keys.plain(re.sub(r"\s*\([^()]*\)$", "", a)))}  # "Tim Taylor (Missile Records)" is how Spotify tells two Tim Taylors apart
            if want and len(found) == 1:
                votes[found.pop()] += 1
    return votes


def site_of(url):
    """(label, address, icon, group) for a site Discogs lists for an artist, or None for one that leads nowhere useful (not a web address, a site that's gone)."""
    if not re.match(r"(?i)https?://", url):
        if not re.match(r"(?i)(?:www\.)?[a-z0-9-]+(?:\.[a-z0-9-]+)+(?:[/?#]|$)", url):
            return None
        url = "https://" + url  # Discogs keeps some as they were typed: "www.example.com"
    try:
        host = (urllib.parse.urlsplit(url).hostname or "").lower()
    except ValueError:
        return None
    if not re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", host) or re.search(r"\s", url):
        return None
    bare = host.removeprefix("www.")
    if any(bare == end or bare.endswith("." + end) for end in LEFT_OUT):
        return None
    for end, label, icon, group in SITES:
        if bare == end or bare.endswith("." + end):
            return label, url, icon, group
    return bare, url, "link", WEBSITE


def saved(cache_dir, path):
    """A Discogs answer saved before (discogs.get keeps each one by its address), without asking Discogs."""
    if not cache_dir:
        return None
    try:
        with open(os.path.join(cache_dir, hashlib.sha1((discogs.API + path).encode("utf-8")).hexdigest() + ".json"), encoding="utf-8") as f:
            found = json.load(f)
    except (OSError, ValueError):
        return None
    return found if isinstance(found, dict) else None


def ask(cache_dir, path):
    """A Discogs answer, asked for now and kept like any other. None when it can't be had: no token, no network, Discogs not answering."""
    if not cache_dir:
        return None
    discogs.CACHE_DIR = cache_dir  # the folder Curate keeps its answers in too
    try:
        found = discogs.get(path)
    except (SystemExit, OSError, ValueError, RuntimeError, http.client.HTTPException):  # (no token is a SystemExit)
        return None
    return found if isinstance(found, dict) else None
