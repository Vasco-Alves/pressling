"""Bring to local: the songs in your Spotify playlists that you have no file of, fetched from their official uploads with your own downloader.

What's in each playlist is what the last Check Spotify found: nothing new is asked of Spotify. A song counts as yours when a file the app knows (in your library,
your downloads or your Review folder) has its name and about its length, or is the same song under another version's name with the very same length.

Each song is looked for on YouTube as its official upload: the copy YouTube makes from what the song's distributor delivers, the same files Spotify gets (a
"- Topic" channel, with "Provided to YouTube by" in its description). It has to name the song, its artist and its version, and last as long as Spotify's to within
a few seconds. Nothing else is taken: no fan upload, no video edit, no sped-up or slowed copy. It's fetched the way you chose in Settings, under Better copies, into
your first downloads folder as "Artist - Title (Version)", and what the upload says about its release is kept with it. From there Curate looks it up like any download;
when Discogs can't settle it, or has it only on a compilation, Curate goes by the upload instead (see curate.Run._as_brought). Nothing changes on Spotify.

What's been brought is remembered by its Spotify track, so a song is never fetched twice, whatever became of it. A song with no official upload is looked for again
after a month. One song at a time; Stop (or closing the app) finishes the song in hand.
"""
import datetime
import hashlib
import os
import re
import shutil
import subprocess
import threading
import urllib.error
import urllib.request

from . import curate, folders, keys, other_sources, resolve, samerec, spotify, swap, tagwriter, webapp

NEAR_S = 3  # an official upload this close to Spotify's length is the same release: both are made from the files its distributor delivers
LOOK_AGAIN_DAYS = 30  # a song with no official upload yet is looked for again after this long: uploads keep coming
PAUSE_S = 1.5  # between songs, so YouTube isn't rushed
GIVE_UP_AFTER = 3  # downloads failing in a row before the downloader is taken to be broken
TOPICS_TRIED = 4  # official uploads of the right length looked at closely for one song (each takes a request of its own)
LONGEST_NAME = 150  # characters in a file's name: Windows paths can't be much longer than 250
STATES = ("brought", "none", "failed")
TRACK = re.compile(r"spotify:track:([A-Za-z0-9]{10,40})")
VIDEO = re.compile(r"[A-Za-z0-9_-]{11}")
WATCH = re.compile(r"https://www\.youtube\.com/watch\?v=[A-Za-z0-9_-]{11}")
FEATURED = re.compile(r"(?:feat\.?|ft\.?|featuring|with)\s", re.I)
SAYS_NOTHING = {"original", "originalmix", "originalversion"}  # what a song is when its name says nothing about its version
CUT = re.compile(r"(?:radio|single|short|album)?(?:edit|mix|version|cut)|(?:(?:19|20)\d\d)?remaster(?:ed)?(?:(?:19|20)\d\d)?(?:version)?|mono|stereo")  # (as keys.plain writes them)
SAME_CUT_S = 1  # how close the lengths must be for a cut one service names and the other doesn't
ABOUT_AS_LONG_S = 20  # a version on a record this close to a brought song's length can be it (curate.MAX_GAP_S)
TEMP_PREFIX, TEMP_SUFFIX = ".tmp_bring_", ".part"  # a song on its way into your downloads: no player or Curate lists a name like that
COLOURS = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")  # a terminal's colour codes, which a helper or a downloader prints when colour is forced


def plainly(said):
    """What a helper or a downloader said, on one line and without colour codes."""
    return " ".join(COLOURS.sub("", str(said or "")).split())


class Stop(Exception):
    """Nothing more can be brought just now; the message says why, in words for the person."""


class Unreachable(Exception):
    """YouTube couldn't be asked just now: that says nothing about the song, so it's tried again next time."""


# ---------------- what's been brought ----------------

def record_path(paths):
    return os.path.join(os.path.dirname(paths["decisions"]), "brought.json")


def read_record(paths):
    """What's been brought or looked for before: {Spotify track id: {state, name, at, ...}}. None if the file is there and couldn't be opened just now:
    that isn't an empty one, and saving as if it were would forget every song in it."""
    saved = spotify._load(record_path(paths))
    return None if saved is None else {k: v for k, v in saved.items() if isinstance(v, dict) and v.get("state") in STATES}


def _write_record(paths, record):
    return spotify._save(record_path(paths), record, ensure_ascii=False, indent=1)


def settled(entry, today=None):
    """Is there nothing to do for this song for now? Brought: never again. No official upload: not until a month has gone by. A download that failed: next time."""
    if not entry:
        return False
    if entry.get("state") == "brought":
        return True
    if entry.get("state") == "none":
        try:
            return ((today or datetime.date.today()) - datetime.date.fromisoformat(str(entry.get("at"))[:10])).days < LOOK_AGAIN_DAYS
        except ValueError:
            return False
    return False


# ---------------- what's in your playlists ----------------

def song_name(song):
    who = " & ".join(song["artists"])
    return f"{who} - {song['name']}" if who else song["name"]


def song_id(entry):
    """What a streamed song in a playlist is known by here: its Spotify track. A playlist kept by an older Pressling has no track ids, and then it's its name and
    length. None for what isn't a song to bring: one of your own files, an episode, a song Spotify has lost, a mix."""
    if not isinstance(entry, dict) or entry.get("local"):
        return None
    artist, name, secs = spotify._saved_entry(entry)
    if not name.strip() or not secs or secs > spotify.LONGEST_SONG_S:
        return None
    m = TRACK.fullmatch(str(entry.get("uri") or ""))
    if m:
        return m[1]
    return f"{spotify._plain(artist)}|{spotify._plain(name)}|{round(secs)}" if entry.get("uri") is None else None


def _streamed(cache):
    """Each streamed song in your playlists once, in the order first met: ({song id: {id, artists, name, secs, playlists}}, {playlist name: [song id, ...]})."""
    songs, lists, known = {}, {}, {}
    playlists = [p for p in cache.values() if isinstance(p, dict) and isinstance(p.get("entries"), list) and isinstance(p.get("name"), str) and p["name"].strip()]
    for e in (e for p in playlists for e in p["entries"] if isinstance(e, dict) and TRACK.fullmatch(str(e.get("uri") or ""))):
        known.setdefault(song_id(dict(e, uri=None)), song_id(e))  # the same song in a playlist kept without ids is this track
    for playlist in playlists:
        ids = lists.setdefault(playlist["name"], [])
        for e in playlist["entries"]:
            sid = song_id(e)
            sid = known.get(sid, sid)
            if not sid:
                continue
            _, name, secs = spotify._saved_entry(e)
            song = songs.setdefault(sid, dict(id=sid, artists=[a.strip() for a in e.get("artists") or [] if isinstance(a, str) and a.strip()], name=name.strip(), secs=secs, playlists=[]))
            if playlist["name"] not in song["playlists"]:
                song["playlists"].append(playlist["name"])
            if sid not in ids:
                ids.append(sid)
    return songs, lists


def _yours(files):
    """The files you have: by full name, and by song whatever the version, each with its lengths. A file with no tags goes by its name, read as "Artist - Title"."""
    names, songs = {}, {}
    for s in files:
        artist, title = s["artist"], s["title"]
        if s.get("_tagless"):
            artist, dash, title = os.path.splitext(s["file"])[0].partition(" - ")
            artist, title = (artist, title) if dash else ("", artist)
        names.setdefault((spotify._plain(artist), spotify._plain(title)), []).append(s["secs"] or 0)
        if artist:
            songs.setdefault(spotify._any_version(artist, title), []).append(s["secs"] or 0)
    return names, songs


def have(song, yours):
    """Do you have this streamed song as a file? By its full name and about its length (the rule the Playlists page goes by), or as the same song under another
    version's name with the very same length: "Song (Original Mix)" is Spotify's "Song"."""
    names, songs = yours
    key = ("" if " ".join(song["artists"]) == "Unknown Artist" else spotify._plain(" ".join(song["artists"])), spotify._plain(song["name"]))
    if any(x and abs(x - song["secs"]) <= spotify.MAY_BE_GAP_S for x in names.get(key, ())):
        return True
    version = spotify._any_version(song["artists"][0] if song["artists"] else "", song["name"], streamed=True)
    return not version.endswith("|") and any(x and abs(x - song["secs"]) <= NEAR_S for x in songs.get(version, ()))


def survey(collection):
    """Your Spotify playlists as the last Check Spotify found them, against the files you have: {lists: {playlist name: [track id, ...]}, songs: {track id: song},
    yours: {the track ids you have as files}}. None when there's nothing to go by: Check Spotify hasn't been pressed, or what it kept can't be opened just now."""
    cache = spotify._read_cache(collection.paths)
    if not cache:
        return None
    songs, lists = _streamed(cache)
    yours = _yours(list(collection.songs.values()))
    return dict(lists=lists, songs=songs, yours={i for i, s in songs.items() if have(s, yours)})


def named(name, lists):
    """The playlist you mean, by its name as Spotify has it, in any capitals, or by its letters alone: "Rave Master Mix" is "💊 Rave Master Mix 💊"."""
    if name in lists:
        return name
    for same in (lambda n: n.casefold() == name.casefold(), lambda n: keys.plain(n) and keys.plain(n) == keys.plain(name)):
        found = [n for n in lists if same(n)]
        if len(found) == 1:
            return found[0]
    return None


def state_of(song_id, found, record, today=None):
    """Where one song stands: brought, yours (you have it as a file), none (no official upload, looked for lately), or left (still to bring, a failed download included)."""
    entry = record.get(song_id)
    if entry and entry.get("state") == "brought":
        return "brought"
    if song_id in found["yours"]:
        return "yours"
    return "none" if settled(entry, today) else "left"


def counts(found, record):
    """Each playlist's numbers, for the Bring to local list: [{name, songs, yours, left, brought, none, failed}], most left to bring first."""
    out = []
    for name, ids in found["lists"].items():
        states = [state_of(i, found, record) for i in ids]
        out.append(dict(name=name, songs=len(ids), yours=states.count("yours"), left=states.count("left"), brought=states.count("brought"), none=states.count("none"),
                        failed=sum(1 for i in ids if (record.get(i) or {}).get("state") == "failed")))
    return sorted(out, key=lambda p: (-p["left"], p["name"].casefold()))


def became(entry, written, here, inbox):
    """What became of a song fetched into your downloads, from Spotify or from a link: {state, said, id}. state is library (id: the song in your library), same
    (the same recording as a song of yours, id: that song), waiting (on To check), downloads (not looked up yet), gone or failed. written is the collection's
    written_from(); here and inbox are its songs in your library and in your downloads, by their paths (webapp.norm)."""
    if entry.get("state") == "failed":
        return dict(state="failed", said=f"Couldn't be fetched: {plainly(entry.get('why')) or 'no reason given'}", id="")
    made, source = written
    file = webapp.norm(entry["file"]) if isinstance(entry.get("file"), str) and entry["file"] else ""
    song, got = (here.get(made.get(file, "")), inbox.get(file)) if file else (None, None)  # (the latest copy written from it: it may have been written again since)
    if song or (got and got["done"]):
        return dict(state="library", said="In your library", id=song["id"] if song else "")
    if isinstance(entry.get("same_as"), str) and entry["same_as"]:
        was = webapp.norm(entry["same_as"])
        twin = here.get(was) or here.get(made.get(source.get(was, ""), ""))  # that song of yours, under its name today
        return dict(state="same", said=f"The same recording as your {os.path.splitext(twin['file'] if twin else os.path.basename(entry['same_as']))[0]}",
                    id=twin["id"] if twin else "")
    if got and got.get("looked"):
        return dict(state="waiting", said="Waiting for you on To check", id=got["id"])
    if got or (file and os.path.isfile(entry["file"])):
        return dict(state="downloads", said="In your downloads, for Curate to look up", id=got["id"] if got else "")
    return dict(state="gone", said="Not in your downloads any more", id="")


def rows(collection, playlist):
    """One playlist's songs you have no file of, and those brought before, in its order: [{id, name, secs, state, said, url}], or None if there's no such playlist."""
    found, record = survey(collection), read_record(collection.paths) or {}
    name = named(playlist, found["lists"]) if found else None
    if not name:
        return None
    with collection.lock:
        written = collection.written_from()
        here = {webapp.norm(s["_path"]): s for s in collection.songs.values() if s["area"] == "library"}
        inbox = {webapp.norm(s["_path"]): s for s in collection.songs.values() if s["area"] == "inbox"}
    out = []
    for i in found["lists"][name]:
        state, entry, song = state_of(i, found, record), record.get(i) or {}, found["songs"][i]
        if state == "yours":
            continue
        said = (became(entry, written, here, inbox)["said"] if state == "brought" else entry.get("why") or "No official upload on YouTube." if state == "none"
                else f"Couldn't be fetched last time: {plainly(entry.get('why'))}" if entry.get("state") == "failed" else "")
        url = str(entry.get("url") or "")
        out.append(dict(id=i, name=song_name(song), secs=song["secs"], state=state, said=said, url=url if WATCH.fullmatch(url) else ""))
    return dict(playlist=name, songs=out)


# ---------------- finding the official upload ----------------

def _version(title):
    """A title's song and what it says about its version, the way either service writes it: "Song (feat. B) - X Remix" is ("song", {"xremix"}).
    Who's featured isn't a version, and "Original Mix" is what a song is when its name says nothing."""
    notes, m = [], spotify.VERSION_TAIL.search(title)
    if m:
        tail = title[m.start():].strip(" -")  # "X's Remix [Remastered]" says two things, as "(X's Remix) [Remastered]" does
        notes.append(re.sub(r"\s*[(\[][^)\]]*[)\]]", "", tail))
        notes += re.findall(r"[(\[]([^)\]]*)[)\]]", tail)
        title = title[:m.start()]
    notes += re.findall(r"[(\[]([^)\]]*)[)\]]", title)
    base = re.sub(r"\s*[(\[][^)\]]*[)\]]", "", title)
    return keys.plain(base), {keys.plain(n) for n in notes if n.strip() and not FEATURED.match(n.strip())} - SAYS_NOTHING - {""}


def _a_cut(words):
    """Do these version words only say how the same recording was cut or mastered? "Radio Edit", "Single Version", "Remastered 2011"."""
    return bool(words) and all(CUT.fullmatch(w) for w in words)


def same_song(line, song, gap=0):
    """Does an official upload's own line ("Title · Artist · ...") name this song: the same title and version, with its first artist among those credited?
    One service may leave out what the other says about a cut ("Valhalla" and "Valhalla (Radio Edit)", 3:58 both): with the very same length, that's the same."""
    (mine, said), (theirs, says) = _version(song["name"]), _version(line["title"])
    if mine != theirs or not song["artists"] or not curate.same_artist(song["artists"][0], " & ".join(line["artists"])):
        return False
    return said == says or (abs(gap) <= SAME_CUT_S and ((not said and _a_cut(says)) or (not says and _a_cut(said))))


def _trouble(answer):
    """What went wrong asking YouTube, in a few words."""
    why = plainly(answer.get("error")) if isinstance(answer, dict) else ""
    return f"YouTube couldn't be asked just now ({why[:160]})." if why else "YouTube couldn't be asked just now."


def _looked_at(yt, vid, song):
    """(the upload with this id, if it's an official one of this song and as long: {url, title, artist, secs, label}, else None; and whether it's an official upload
    at all). Raises Unreachable."""
    info = yt("info", vid)
    if not isinstance(info, dict) or info.get("error"):
        raise Unreachable(_trouble(info))
    secs, line = info.get("duration"), other_sources.topic_line(str(info.get("description") or ""))
    if type(secs) not in (int, float) or abs(secs - song["secs"]) > NEAR_S or not line or not same_song(line, song, secs - song["secs"]):
        return None, bool(line)
    return dict(url=f"https://www.youtube.com/watch?v={vid}", artist=" & ".join(line["artists"]), secs=secs, **line), True


def upload_for(song, yt=None):
    """(the song's official upload {url, title, artist, secs, label}, or None; and when there's none, why, in words for the person). Looks on YouTube, nowhere else:
    first among YouTube Music's songs, which are all official uploads, then in YouTube's own search, where an official one can sit under the artist's channel.
    Raises Unreachable when YouTube couldn't be asked: that isn't the same as it having no upload."""
    yt = yt or other_sources.yt
    base, title = _version(song["name"])[0], re.sub(r"\s+-\s+", " ", song["name"])
    first, everyone = (" ".join(x for x in (who, title) if x) for who in (song["artists"][0] if song["artists"] else "", " ".join(song["artists"][:3])))
    tried, asked, searched, trouble, best, official = set(), 0, 0, "", None, False
    for kind, query in dict.fromkeys([("songs", first), ("songs", everyone), ("search", first)]):  # with all its artists named, a song can come up that didn't
        found = yt(kind, query, "10")
        if not isinstance(found, list):
            trouble = _trouble(found)
            continue
        searched += 1
        picks = []
        for v in found:
            vid, title, secs = (str(v.get("id") or ""), str(v.get("title") or ""), v.get("duration")) if isinstance(v, dict) else ("", "", None)
            if not VIDEO.fullmatch(vid) or vid in tried or (type(secs) in (int, float) and abs(secs - song["secs"]) > NEAR_S):  # another version, or another edit of it
                continue
            if (_version(title)[0] == base) if kind == "songs" else (base and base in keys.plain(title)):  # a song by its own name; a video named after it
                picks.append(vid)
        for vid in picks[:TOPICS_TRIED]:
            tried.add(vid)
            try:
                got, one = _looked_at(yt, vid, song)
            except Unreachable as ex:
                trouble = str(ex)
                continue
            asked, official = asked + 1, official or one
            if got and (best is None or abs(got["secs"] - song["secs"]) < abs(best["secs"] - song["secs"])):
                best = got
        if best:
            return best, ""
    if not searched or len(tried) > asked:  # YouTube couldn't be asked, or not about every likely one: that says nothing yet about the song
        raise Unreachable(trouble)
    return None, ("YouTube's official uploads of that name are another version or another length." if official else "YouTube has no official upload of it.")


BARE_CUT = re.compile(r"\s+((?:(?:original|club|radio|extended|vocal|instrumental|dub|single|album|short|long|video|main|full)\s+)+(?:re-?mix|mix|edit|version|cut|rmx|dub))\s*$", re.I)


def as_title(name):
    """A title with its version in brackets, the way your library writes one: Spotify's "Song - X Remix" is "Song (X Remix)", and "Song - Extended Version [Remastered]"
    is "Song (Extended Version) [Remastered]": one bracket inside another reads as a name cut short. A cut named with no dash or bracket at the end of a title goes in
    brackets too: LiL LuLu's "You Are The Sun Club Remix" is "You Are The Sun (Club Remix)"."""
    name = name or ""
    m = spotify.VERSION_TAIL.search(name)
    if not m:
        bare = BARE_CUT.search(name)
        return name[:bare.start()].rstrip() + f" ({bare[1]})" if bare and name[:bare.start()].strip() else name
    tail = name[m.start():].strip(" -")
    version, more = re.sub(r"\s*[(\[][^)\]]*[)\]]", "", tail).strip(), "".join(f" {x}" for x in re.findall(r"[(\[][^)\]]*[)\]]", tail))
    return name[:m.start()].rstrip() + (f" ({version})" if version else "") + more


def unmastered(title):
    """A title without what only says the recording was remastered, wherever it says it: "Big Poppa (2005 Remaster)" is Big Poppa, "Pachinco Man (Remaster 2023)"
    Pachinco Man, and "Song (Club Mix - Remastered 2009)" Song (Club Mix). That's the same recording, and no record lists it as another version."""
    def note(m):
        left = keys.unmastered(m[2])
        return "" if not left else f" {m[1]}{left}{m[3]}"
    return re.sub(r"\s*([(\[])([^()\[\]]*)([)\]])", note, title or "").strip()


def as_the_record_writes(title, found):
    """A brought song's title as the record Discogs found for it writes it, when they differ only in their brackets: Spotify's "[It Goes Like] Nanana" is
    Peggy Gou's "(It Goes Like) Nanana"."""
    round_ = (title or "").replace("[", "(").replace("]", ")")
    if round_ == title:
        return title
    for o in [o for o in (found or {}).get("options") or [] if isinstance(o, dict)] + [dict(title=(found or {}).get("title") or "")]:
        if (o.get("title") or "") == round_:
            return round_
    return title


def file_name(song):
    """What it's called in your downloads, the way Curate reads names best: "Artist & Other - Title (Version)"."""
    return tagwriter.safe_filename(song_name(dict(song, name=as_title(song["name"]))))[:LONGEST_NAME].rstrip(". ")


# ---------------- for Curate ----------------

def index(paths):
    """The songs brought before, by the file each went into (its path as the app compares paths): {path: its entry, with its id}."""
    return {webapp.norm(e["file"]): dict(e, id=sid) for sid, e in (read_record(paths) or {}).items() if e.get("state") == "brought" and e.get("file")}


def credit_of(entry):
    """Who Spotify credits for a song brought before: the artists kept with it, or for one brought by 0.1.18, as read off the name it was brought under."""
    artists = entry.get("artists")
    if isinstance(artists, list) and any(isinstance(a, str) and a.strip() for a in artists):
        return [a.strip() for a in artists if isinstance(a, str) and a.strip()]
    who, dash, _ = str(entry.get("name") or "").partition(" - ")
    return [a.strip() for a in who.split(" & ") if a.strip()] if dash else []


def official_details(entry, yt=None):
    """What a brought song's official upload says about its release: {title, artists, album, released, year, label, secs}. Kept from when it was brought, or for one
    brought by 0.1.18 asked of YouTube now. None if the upload doesn't read as an official one. Raises Unreachable when YouTube can't be asked."""
    kept = entry.get("upload")
    if isinstance(kept, dict) and kept.get("title"):
        return kept
    if not WATCH.fullmatch(str(entry.get("url") or "")):
        return None
    info = (yt or other_sources.yt)("info", entry["url"][-11:])
    if not isinstance(info, dict) or info.get("error"):
        raise Unreachable(_trouble(info))
    line = other_sources.topic_line(str(info.get("description") or ""))
    return dict(line, secs=info.get("duration")) if line else None


GENERIC_PART = re.compile(r"(?:19|20)\d\d|remaster(?:ed)?|original|extended|radio|single|club|fulllength|album|short|long|mix|version|edit|cut")  # (as keys.plain writes them)
NEWER = re.compile(r"re-?work|remake|\bvip\b|re-?edit|bootleg", re.I)  # a version made later than the song: the copyright line can be the song's, not this version's
VERSION_WORD = re.compile(r"mix|edit|version|dub|work|vip|extended|instrumental|vocal|bootleg|cut|rmx|remaster")  # (as keys.plain writes them)


def _versions(title):
    """What a title says about its version, without what only adds to its name: "Everybody on the Floor (Pump It) (Radio Edit)" says "radioedit"."""
    return {w for w in _version(title)[1] if VERSION_WORD.search(w)}


def _a_mix(title):
    """Does the title name a particular mix, rather than only how the song was cut or mastered? "(Hardtrance 1997 Mix)" does; "(Remastered Original Mix)" doesn't."""
    return any(GENERIC_PART.sub("", w) for w in _versions(title))


CUT_TAIL = re.compile(r"(?:radio|video|single|short|album|club|extended|fulllength|original)?(?:edit|cut|version|remix|rmx|mix)$")  # how a mix was cut, at the end of its name (as keys.plain writes it)


def released_as(name):
    """A song's or a release's name as records and stores both write it: without a leading "The" or a number's leading zeros. Cocooma's Yellow Base is the
    12" of 1997's "The Yellow Base", and D.A.V.E. The Drummer's Hydraulix 09 the Hydraulix 9 of 2001."""
    return re.sub(r"(?<!\d)0+(?=\d)", "", re.sub(r"^\s*the\s+", "", name or "", flags=re.I))


def _mix_name(word):
    """What a mix is called, without how it was cut: "legendbvideocut" (Legend B Video Cut) and "legendbremix" (Legend B. Remix) are both the Legend B mix.
    A mix with no other name stays as it is: a "Remix" is still one."""
    name = word
    while (shorter := CUT_TAIL.sub("", name)) and shorter != name:
        name = shorter
    return name


def _one_mix(a, b):
    """Do two mixes' names (_mix_name) name one mix? A letter more in a long name is only its spelling: the Flotation Mix is the Floatation Mix."""
    short, long = sorted((a, b), key=len)
    return a == b or (len(short) >= 6 and len(long) == len(short) + 1 and any(long[i].isalpha() and long[:i] + long[i + 1:] == short for i in range(len(long))))


def same_version(track, title):
    """Is a record's track this very song, in this very mix if the title names one? However the mix was cut (Cenith X's Legend B Video Cut is a cut of the
    record's Legend B. Remix) or spelled (The Pump Panel's Flotation Mix is its Floatation Mix). A remaster is the same recording. A title that names no mix
    is the song itself, not someone's remix of it: Contacreast's Melody From Heaven isn't the Devin Millar Remix, the one Discogs has."""
    if _version(released_as(track))[0] != _version(released_as(title))[0]:
        return False
    if not _a_mix(title):
        return not resolve.REMIXED.search(" ".join(re.findall(r"[(\[]([^)\]]*)[)\]]", track)) + " " + " ".join(_version(track)[1]))
    mine, theirs = ({_mix_name(w) for w in _versions(t) if not keys.mastering_only(w)} for t in (title, track))
    return all(any(_one_mix(a, b) for b in theirs) for a in mine) and all(any(_one_mix(a, b) for a in mine) for b in theirs)


def _its_versions(found, title):
    """The versions on the record Discogs found for a brought song that are that very song, in that very mix if the title names one ({title, gap, ...}).
    A remix (someone credited for remixing it) isn't the song itself when the title names no mix, whatever the record calls it: IOSYS's ごっすんリミックス
    アイン is thirteen remixes of 魔理沙は大変なものを盗んでいきました, named "(Detroit Marisa City)" and the like, and not the song's own record. One the title
    names as the record does is that remix."""
    if not found or not found.get("year"):
        return []
    tracks = [o for o in found.get("options") or [] if isinstance(o, dict)] or [dict(title=found.get("title") or "")]
    mixed, named = _a_mix(title), keys.plain(released_as(title))
    return [o for o in tracks if same_version(o.get("title") or "", title) and (mixed or not o.get("remix") or keys.plain(released_as(o.get("title") or "")) == named)]


def on_the_record(found, title):
    """Is the record Discogs found for a brought song that very song, in that very mix if the title names one?"""
    return bool(_its_versions(found, title))


def original_year(title, details, found=None, its_release=""):
    """The year a brought song first came out, as far as the evidence goes. Its upload gives the date the release was put online, and a digital reissue keeps that
    date (Polaris Dream, from 1996, is dated 2006), so an earlier year wins: one in its title (not a remaster's), the record Discogs found for it (for its very mix,
    when the title names one), the earliest release Discogs has by the name of the upload's with this very version on it (`its_release`, curate.release_year:
    Gigi D'Agostino's Tanzen Vision remix of L'Amour Toujours is on Tecno Fes, of 2000, and its upload is a reissue of 2016), or the upload's copyright line
    (not for a rework, which is younger than the song it reworks)."""
    released = str(details.get("released") or "")
    years = [int(released[:4])] if re.match(r"(?:19|20)\d\d", released) else []
    dated, its_release = on_the_record(found, title), str(its_release or "")
    if not dated and not its_release.isdigit():  # with a record of this very version, a year in its name is only a name: "The House Of House (1994 Remix By Thomas Schumacher)" came out in 2023
        years += [int(y) for y in re.findall(r"(?<!\d)((?:19|20)\d\d)(?!\d)", title) if not re.search(rf"{y}\s*remaster|remaster(?:ed)?\s*{y}", title, re.I)]
    copyright = str(details.get("year") or "")  # (the earlier of the copyright line and the release date)
    if copyright.isdigit() and not NEWER.search(title):
        years.append(int(copyright))
    if dated:
        years.append(int(found["year"]))
    if its_release.isdigit():
        years.append(int(its_release))
    return str(min(years)) if years else ""


DOWNLOADS_FROM = 2004  # when dance music began to come out as downloads (Beatport opened): an upload dated before that is a reissue's, or a guess


def released_earlier(found, entry):
    """A brought song that goes in as Discogs has it, dated by its official upload when that came out before every record Discogs has of it: 009 Sound System's
    Dreamscape was released in 2008, and Discogs has it only on a CD of 2009. Only the date kept with it when it was brought counts, only from when songs came out
    as downloads (an upload of a song of the nineties is dated by its reissue or a guess: Air Liquide's Mind Trip says 1970, Sound Structure's No Limits 1996, a
    year before its record), and only for the song as it first came out: a mix the record names is as old as the record (Spotify dates Paul van Dyk's For An Angel
    1994, and its PvD Angel In Heaven Radio Edit is on the record of 1998; Reflekt's Need To Feel Loved is dated 2004, and its Adam K & Soha Vocal Mix came out
    in 2009). `found` as it was, or with that year."""
    released = str(((entry or {}).get("upload") or {}).get("released") or "")
    year = str((found or {}).get("year") or "")
    if _a_mix((found or {}).get("title") or "") or not (re.match(r"(?:19|20)\d\d", released) and year.isdigit() and DOWNLOADS_FROM <= int(released[:4]) < int(year)):
        return found
    return dict(found, year=int(released[:4]), notes=[*(found.get("notes") or []), f"year from its official upload, released {released}"])


LABEL_NOTE = re.compile(r"\s*\([^()]*\b(?:records?|recordings|music|label|productions)\b[^()]*\)\s*$", re.I)  # how Spotify tells two artists of one name apart: "Tim Taylor (Missile Records)"
MIXED_BY = re.compile(r"\b(?:re-?mix|mix|edit|re-?work|version|dub|bootleg|rmx|vip|re-?fix|remake)\b", re.I)
ALBUM_KIND = re.compile(r"\s+-\s+(?:EP|Single)\s*$", re.I)  # "Senseless - EP": the store's word for the release, not its title
EDITION = re.compile(r"(?:deluxe|expanded|anniversary)(?:\s+(?:version|edition))?|(?:special|bonus tracks?)\s+(?:version|edition)", re.I)  # (not a "(Special)" of its own)
LAST_NOTE = re.compile(r"\s*[(\[]([^()\[\]]*)[)\]]\s*$")


def store_album(album):
    """An upload's album without the store's words for the release: "Senseless - EP" is Senseless, and "Behind The Sun (Deluxe Version) (Remastered)" is
    Chicane's album Behind The Sun."""
    album = ALBUM_KIND.sub("", str(album or ""))
    while (m := LAST_NOTE.search(album)) and album[:m.start()].strip() and (keys.mastering_only(m[1]) or EDITION.fullmatch(m[1].strip())):
        album = album[:m.start()]
    return album.strip()
DJ_MIX = re.compile(r"\bDJ[ -]?Mix(?:es|ed)?\b|\bMixed\s+by\b|\(\s*(?:DJ\s+)?Mixed\s*\)|\s[-–]\s+(?:DJ\s+)?Mixed\s*$|\s[-–:]\s+The\s+Mix\s*$"
                    r"|\bContinuous(?:ly)?\s+(?:DJ\s+)?Mix(?:ed)?\b|\bNon-?Stop\s+(?:DJ\s+)?Mix\b|\bMegamix\b", re.I)  # a release that's a DJ's mix, by its name


def _without_remixers(credit, title):
    """Spotify's credit without whoever the title says made its mix: "Soundgrabber & The Crow" for "Acid Fighter (The Crow Remix)" is Soundgrabber's song, and
    a remixer stays in the mix's name. The first name stays, whatever the title says."""
    said = resolve.tokens(" ".join(note for note in re.findall(r"\(([^()]*)\)", title or "") if MIXED_BY.search(note)))
    return credit[:1] + [a for a in credit[1:] if not (resolve.tokens(a) and resolve.tokens(a) <= said)]


def named_after(album, title):
    """Is a release named after this song, or after its songs ("Song / Other Song")? Then it's a single, as a rule: no album."""
    return _version(album)[0] == _version(title)[0] or _version(title)[0] in (_version(part)[0] for part in album.split(" / "))


def _its_record(found, album, details=None):
    """The album of the record Discogs found for a brought song, when that's the release its upload is from ("" if not). Its album is only there when Discogs
    says it's an EP or an album (resolve.album_for): a release named after its first track can be one all the same (Lilly Palmer's We Control is an EP of four).
    The record has to be from the year that release came out (`details`, the upload's): a Fall From The Sky of 2009 isn't RomancePlanet's single of 2023."""
    if not (found and found.get("album") and found.get("status") in ("ready", "review") and "Compilation" not in (found.get("album_why") or "")):
        return ""
    came_out, year = str((details or {}).get("released") or (details or {}).get("year") or "")[:4], str(found.get("year") or "")
    if came_out.isdigit() and year.isdigit() and abs(int(came_out) - int(year)) > resolve.FIRST_YEARS:
        return ""
    plain = lambda t: keys.plain(re.sub(r"\s+E\.?P\.?\s*$", "", t or "", flags=re.I))  # noqa: E731  ("Escape" is the Escape EP)
    return found["album"] if plain(found["album"]) == plain(album) else ""


def official_tags(entry, details, found=None, kind="", spellings=None, its_release=""):
    """The tags a brought song goes in with when its official upload is what there is to go by: credited as on Spotify, titled as its release has it, the release's
    album unless it's a single, and the year it first came out (original_year, with `its_release`). The link is the upload, and the cover its art.
    `kind` is what Discogs says that release is (curate.release_kind). A single is named after a song (this one, or the A-side of a B-side's), or after its songs
    ("Song / Other Song"), so it's no album, unless it's the record Discogs found and Discogs says that's an EP (_its_record: We Control, of four tracks, is
    named after the first). A compilation isn't the song's album either when Discogs has the song's own record with this very version on it
    (`found`): that record's album and cover are the song's. A mix no record of the song's own has may well be from the compilation. With the song's own record,
    the link and the cover are the record's (the upload stays as where it came from).
    The title says nothing of a remaster ("Big Poppa (2005 Remaster)" is Big Poppa), and has the record's round brackets where Spotify has square ones.
    The credit leaves out the label Spotify adds to tell two artists of one name apart, and the remixers the title names. A name in a store's capitals is
    written as your library writes it (`spellings`: resolve.artist_spellings): "NOSTRUM" is Nostrum when your library says so. A way your library already
    writes it stays ("REXANTHONY", "DJ ARNE L II"), and so does any other difference: each record prints a name its own way ("Gary D." and "Gary D")."""
    title = as_the_record_writes(unmastered(as_title(details.get("title") or entry.get("title") or "")), found)  # (a remaster is the same recording)
    album = store_album(details.get("album"))
    link, cover = entry["url"], f"https://i.ytimg.com/vi/{entry['url'][-11:]}/maxresdefault.jpg"
    if own_record(found, title):
        link, cover = found.get("discogs") or link, found.get("cover_url") or cover
    if album and named_after(album, title) and _its_record(found, album, details):
        album = _its_record(found, album, details)
    elif not album or named_after(album, title) or kind == "single":
        album = ""
    elif kind == "compilation" and own_record(found, title):
        album = found.get("album") or ""
    spelled = {keys.plain(a): a for a in details.get("artists") or [] if isinstance(a, str) and a.strip()}  # Spotify's credit, each name as the release spells it: "GIGI D'AGOSTINO" is Gigi D'Agostino
    credit = [LABEL_NOTE.sub("", a) for a in credit_of(entry)]
    credit = [as_your_library_writes(spelled.get(keys.plain(a), a), spellings or {}) for a in credit] or list(spelled.values())
    return dict(artist=" & ".join(_without_remixers(credit, title)), title=title, album=album, year=original_year(title, details, found, its_release), discogs=link,
                cover_url=cover)


def as_your_library_writes(name, spellings):
    """A name in a store's capitals ("NOSTRUM"), as your library writes it ("Nostrum"). A way your library already writes it stays, as does a name that differs
    in more than capitals."""
    ways = spellings.get(keys.plain(name)) or []
    same = [w for w in ways if w.casefold() == name.casefold()]
    return name if name in ways or not same else same[-1]


def own_record(found, title):
    """Did the lookup find the song's own record, a pressing of its own rather than a compilation, with this very version of it at about this length (whatever it
    couldn't settle)? Franchino's 999 single has the Imperiale Remix at 6:42, and the 5:44 cut brought by that name is the compilation's own."""
    if not (found and found.get("release") and found.get("status") in ("ready", "review") and found.get("options") and "Compilation" not in (found.get("album_why") or "")):
        return False
    return any(type(o.get("gap")) is not int or abs(o["gap"]) <= ABOUT_AS_LONG_S for o in _its_versions(found, title))  # (no length on the record: nothing says otherwise)


def mark_same(paths, song_id, path):
    """Note that a song brought before is the very recording of one of yours (`path`): your Spotify playlists then know your copy is that track. False if it couldn't be noted."""
    record = read_record(paths)
    if record is None or song_id not in record:
        return False
    record[song_id] = dict(record[song_id], same_as=path)
    return _write_record(paths, record)


ART = re.compile(r"https://i\.ytimg\.com/vi/([A-Za-z0-9_-]{11})/maxresdefault\.jpg")


def upload_art(url, folder):
    """The release's own art from its official upload, as a JPEG file in `folder`: YouTube shows it as a square in the middle of the video's frame.
    "" if there's none to be had: no cover beats a broken one."""
    m = ART.fullmatch(url or "")
    if not m:
        return ""
    path = os.path.join(folder, f"upload_{m[1]}.jpg")
    if os.path.isfile(path):
        return path
    frame = os.path.join(folder, f"upload_{m[1]}.frame.jpg")
    try:
        with urllib.request.urlopen(url, timeout=30) as answer:
            data = answer.read()
        if data[:3] != b"\xff\xd8\xff":
            return ""
        with open(frame, "wb") as f:
            f.write(data)
        size = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", frame],
                              capture_output=True, text=True, creationflags=folders.NO_WINDOW).stdout.strip()
        width, height = (int(x) for x in size.split(",")[:2])
        side = min(width, height)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", frame, "-vf", f"crop={side}:{side}:{(width - side) // 2}:{(height - side) // 2}", "-q:v", "2", path],
                       capture_output=True, creationflags=folders.NO_WINDOW)
        with open(path, "rb") as f:
            return path if f.read(3) == b"\xff\xd8\xff" else ""
    except (OSError, ValueError, urllib.error.URLError):
        return ""
    finally:
        try:
            os.remove(frame)
        except OSError:
            pass


# ---------------- fetching ----------------

def downloads_folder(paths):
    """The first of your downloads folders, where brought songs go for Curate. None if it isn't there."""
    inbox = paths.get("inbox") or []
    first = ([inbox] if isinstance(inbox, str) else list(inbox) or [""])[0]
    return first if first and os.path.isdir(first) else None


def _secs(path):
    try:
        return samerec.duration(path)
    except (OSError, ValueError):  # no length to be had: that's not a reason to fetch over it
        return 0


def _into_downloads(paths, folder, song, url, how, command, stopping, fetch):
    """The song fetched into your downloads folder under its name. Returns where it is. A song of that name and length there already is taken to be it, and isn't
    fetched; one of that name and another length is another song, and nothing is fetched over it."""
    stem = file_name(song)
    there = next((os.path.join(folder, stem + ext) for ext in tagwriter.KINDS if os.path.isfile(os.path.join(folder, stem + ext))), None)  # (a .webm of that name is no song Curate reads)
    if there:
        secs = _secs(there)
        if secs and abs(secs - song["secs"]) > NEAR_S:
            raise swap.Fail(f"Another song called that is in your downloads already, {_length(secs)} long, so this one wasn't fetched over it.")
        return there
    with samerec.scratch(os.path.join(paths["work"], "brought")) as scratch:
        got = fetch(url, scratch, how, command, stopping)
        if swap.unusable(got):  # kept, it would wait in your downloads for ever: as a failed one, it's fetched again next time
            raise swap.Fail(swap.unusable(got))
        dest = os.path.join(folder, stem + os.path.splitext(got)[1].lower())
        part = os.path.join(folder, f"{TEMP_PREFIX}{hashlib.sha1(song['id'].encode('utf-8')).hexdigest()[:16]}{TEMP_SUFFIX}")
        try:
            shutil.copyfile(got, part)  # under a name nothing lists, then its own in one step: Curate never meets half a song
            if os.path.exists(dest):
                os.remove(part)
            else:
                os.replace(part, dest)
        except OSError as ex:
            try:
                os.remove(part)
            except OSError:
                pass
            raise swap.Fail(f"It couldn't be saved in your downloads folder: {ex.strerror or ex}") from ex
    return dest


def bring(paths, songs, how, command, stopping=None, progress=None, find=None, fetch=None, pause=None):
    """Fetch these songs (from survey) into your first downloads folder, one at a time, skipping those settled already.
    Returns {brought, none, failed: [names], stopped, said}. Raises Stop when it can't begin."""
    progress, stopping = progress or (lambda **_: None), stopping or threading.Event()
    find, fetch, pause = find or upload_for, fetch or swap.fetch, PAUSE_S if pause is None else pause
    record, folder = read_record(paths), downloads_folder(paths)
    if record is None:
        raise Stop("The list of songs brought before couldn't be opened just now, so nothing was fetched. Try again in a moment.")
    if not folder:
        raise Stop("Your downloads folder isn't there, so nothing was fetched. Check it in Settings.")
    out, todo, fails = dict(brought=[], none=[], failed=[], stopped=False, said=""), [s for s in songs if not settled(record.get(s["id"]))], 0
    for n, song in enumerate(todo):
        if stopping.is_set():
            out["stopped"] = True
            break
        name, today = song_name(song), datetime.date.today().isoformat()
        progress(done=n, total=len(todo), name=name)
        about = dict(name=name, secs=song["secs"], playlists=song["playlists"], at=today)
        try:
            upload, why, unreachable = *find(song), False
        except Unreachable as ex:
            upload, why, unreachable = None, str(ex), True
        if stopping.is_set():
            out["stopped"] = True
            break
        if unreachable:  # nothing learnt about the song: it's tried again next time
            fails += 1
            record[song["id"]] = dict(about, state="failed", why=why)
            out["failed"].append(name)
        elif not upload:
            record[song["id"]] = dict(about, state="none", why=why)
            out["none"].append(name)
        else:
            try:
                dest = _into_downloads(paths, folder, song, upload["url"], how, command, stopping, fetch)
            except swap.Fail as ex:
                if stopping.is_set():  # cut short by Stop: that's no fault of the song's
                    out["stopped"] = True
                    break
                fails += 1
                record[song["id"]] = dict(about, state="failed", why=str(ex), url=upload["url"])
                out["failed"].append(name)
            else:
                fails = 0
                kept = {k: upload.get(k) for k in ("title", "artists", "album", "released", "year", "label", "secs")}  # what the release says about itself, for Curate
                record[song["id"]] = dict(about, state="brought", file=dest, url=upload["url"], artists=song["artists"], title=song["name"], upload=kept)
                out["brought"].append(name)
        if not _write_record(paths, record):
            out["said"] = "What was brought couldn't be noted down just now, so it stopped there. Try again in a moment."
            break
        if fails >= GIVE_UP_AFTER:
            out["said"] = f"Fetching failed {fails} times in a row, so it stopped there. The last time: {record[song['id']]['why']}"
            break
        if n + 1 < len(todo) and stopping.wait(pause):
            out["stopped"] = True
            break
    progress(done=len(out["brought"]) + len(out["none"]) + len(out["failed"]), total=len(todo), name="")
    return out


def said(result, folder=""):
    """One run, in words for the person."""
    got, none, failed = len(result["brought"]), len(result["none"]), len(result["failed"])
    parts = ["Stopped early." if result.get("stopped") else "",
             f"Brought {got} song{'' if got == 1 else 's'}{f' into {folder}' if folder else ''}: press Curate to check {'it' if got == 1 else 'them'}." if got else "Nothing new was brought.",
             f"{none} {'has' if none == 1 else 'have'} no official upload on YouTube." if none else "",
             f"{failed} couldn't be fetched, and will be tried again next time." if failed else "", result.get("said") or ""]
    return " ".join(p for p in parts if p)


# ---------------- from the page ----------------

def overview(server):
    """What Get songs shows of Bring to local: whether songs can be fetched, each playlist's numbers, and the run in progress or the last one."""
    collection = server.collection
    how, _ = swap.setting()
    folder = downloads_folder(collection.paths) if collection else None
    found = survey(collection) if collection else None
    record = (read_record(collection.paths) if collection else None) or {}
    return dict(ready=bool(how), folder=os.path.basename(os.path.normpath(folder)) if folder else "", checked=str(spotify.read_state(collection.paths).get("checked") or "") if collection else "",
                playlists=counts(found, record) if found else None, job=status(server))


def status(server):
    state, stop = dict(getattr(server, "bring_state", None) or {}), getattr(server, "bring_stop", None)
    running = bool(state.get("running"))
    return dict(running=running, stopping=running and bool(stop and stop.is_set()), playlist=state.get("playlist", ""), done=state.get("done", 0), total=state.get("total", 0),
                name=state.get("name", ""), failed=state.get("failed", ""), said=state.get("said", ""))


def start(server, playlist):
    """Bring to local, pressed on a playlist: its songs are fetched in the background, one at a time. The page follows it through status()."""
    collection = server.collection
    if not collection:
        return dict(error="Choose your folders first.")
    how, command = swap.setting()
    if not how:
        return dict(error="Choose how Pressling fetches songs first: Settings, under Better copies.", settings=True)
    found = survey(collection)
    if not found:
        return dict(error="Press Check Spotify first, so Pressling knows what's in your playlists.")
    name = named(str(playlist or ""), found["lists"])
    if not name:
        return dict(error="That playlist isn't in what Check Spotify last found. Press Check Spotify, then try again.")
    record = read_record(collection.paths)
    if record is None:
        return dict(error="The list of songs brought before couldn't be opened just now. Try again in a moment.")
    todo = [found["songs"][i] for i in found["lists"][name] if state_of(i, found, record) == "left"]
    if not todo:
        return dict(error=f"There's nothing left to bring from {name}.")
    lock = server.bring_lock
    if not lock.acquire(blocking=False):
        return dict(error="Songs are being brought already. Wait for that to finish, or stop it.")
    try:
        state = server.bring_state = dict(running=True, playlist=name, done=0, total=len(todo), name="", failed="", said="")
        stop = server.bring_stop = threading.Event()
        paths, folder = collection.paths, os.path.basename(os.path.normpath(downloads_folder(collection.paths) or ""))

        def work():
            try:
                state.update(said=said(bring(paths, todo, how, command, stop, state.update), folder))
            except Stop as ex:
                state.update(failed=str(ex))
            except Exception as ex:  # noqa: BLE001  the page must never be left saying it's running
                state.update(failed=f"Bringing stopped unexpectedly ({type(ex).__name__}). What was brought stays.")
            finally:
                state.update(running=False)
                lock.release()

        threading.Thread(target=work, daemon=True, name="bring").start()
    except BaseException:
        lock.release()
        raise
    return dict(started=True, total=len(todo), playlist=name)


def stop(server):
    """Finish the song in hand, then stop. What was brought stays."""
    if getattr(server, "bring_stop", None):
        server.bring_stop.set()
    return dict(ok=True)


# ---------------- from a terminal ----------------

def _length(secs):
    return f"{int(secs) // 60}:{int(secs) % 60:02d}"


def main(names, list_them=False, most=None, dry_run=False):
    """`pressling bring [PLAYLIST ...] [--list] [--most N] [--dry-run]`: the same from a terminal, for you or your agent."""
    paths = webapp.app_paths()
    collection = webapp.Collection(paths)
    collection.refresh()
    found = survey(collection)
    if not found:
        print("Nothing to go by yet: press Check Spotify on the Playlists page first, so Pressling knows what's in your playlists.")
        return 1
    record = read_record(paths)
    if record is None:
        print("The list of songs brought before couldn't be opened just now. Try again in a moment.")
        return 1
    checked = str(spotify.read_state(paths).get("checked") or "")[:16].replace("T", " ")
    if not names:
        rows_ = [p for p in counts(found, record) if p["left"] or p["brought"] or p["none"]]
        for p in rows_:
            print(f"  {p['name']}: {p['left']} to bring ({p['yours']} of {p['songs']} as files" + (f", {p['brought']} brought" if p["brought"] else "") + (f", {p['none']} with no official upload" if p["none"] else "") + ")")
        print(("Nothing to bring: you have every song in your Spotify playlists as a file." if not rows_ else f'Bring one with: pressling bring "<playlist>"') + (f" (as Check Spotify found them on {checked})" if checked else ""))
        return 0
    chosen = []
    for want in names:
        name = named(want, found["lists"])
        if not name:
            close = [n for n in found["lists"] if keys.plain(want) and keys.plain(want) in keys.plain(n)]
            print(f'No Spotify playlist called "{want}" in what Check Spotify last found.' + (f" Did you mean: {', '.join(close[:5])}?" if close else ""))
            return 1
        chosen.append(name)
    if list_them:
        for name in chosen:
            listed = rows(collection, name)
            p = next(x for x in counts(found, record) if x["name"] == name)
            print(f"{name}: {p['songs']} songs on Spotify, {p['yours']} as files, {p['left']} to bring")
            for r in listed["songs"]:
                print(f"  {r['state']:8} {r['name']} ({_length(r['secs'])})" + (f": {r['said']}" if r["said"] else ""))
        return 0
    todo = list({i: found["songs"][i] for name in chosen for i in found["lists"][name] if state_of(i, found, record) == "left"}.values())[:most or None]
    if not todo:
        print("Nothing left to bring from " + ", ".join(chosen) + ".")
        return 0
    if dry_run:
        for n, song in enumerate(todo, 1):
            try:
                upload, why = upload_for(song)
            except Unreachable as ex:
                upload, why = None, str(ex)
            print(f"  [{n}/{len(todo)}] {song_name(song)} ({_length(song['secs'])}): " + (f"{upload['url']} ({upload['artist']} - {upload['title']}, {_length(upload['secs'])})" if upload else f"no official upload: {why}"), flush=True)
        print("Nothing was fetched (a dry run).")
        return 0
    how, command = swap.setting()
    if not how:
        print("Choose how Pressling fetches songs first: Settings, under Better copies.")
        return 1

    def shown(done, total, name):
        if name:
            print(f"  [{done + 1}/{total}] {name}", flush=True)

    try:
        result = bring(paths, todo, how, command, progress=shown)
    except Stop as ex:
        print(ex)
        return 1
    except KeyboardInterrupt:
        print("Stopped. What was brought stays.")
        return 1
    print(said(result, os.path.basename(os.path.normpath(downloads_folder(paths) or ""))))
    for word, names_ in (("No official upload", result["none"]), ("Couldn't fetch", result["failed"])):
        for n in names_:
            print(f"  {word}: {n}")
    return 0 if not result["failed"] else 1
