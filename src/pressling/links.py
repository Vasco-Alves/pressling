"""Songs from links: the links you paste on To check (or give your agent), fetched with your own downloader into your first downloads folder, for Curate.

One song per link. A link to a song inside a playlist (YouTube's list=, a radio "Mix", a SoundCloud set) is taken as that one song, and a link to a whole
playlist, album, channel or profile isn't taken at all: paste its songs' own links. A link that brings back several songs anyway leaves none of them.
Each song is fetched the way you chose in Settings, under Better copies, and saved under the name its video gives it (an official upload's "- Topic" channel
adds the artist), where Curate looks it up like any download: nothing goes into your library until it's checked.

What's been fetched is remembered by the song its link points at, so pasting a link again doesn't fetch it again, and neither does the link of a song brought
from Spotify from that very upload, or of a song your library has from it (the log says what each song was downloaded from). One link at a time; Stop (or
closing the app) finishes the one in hand.
"""
import csv
import datetime
import glob
import hashlib
import json
import os
import re
import shutil
import threading
import urllib.parse
import urllib.request

from . import bring, other_sources, samerec, spotify, swap, tagwriter, webapp

MOST_LINKS = 100  # pasted at once on the page: at about half a minute each, that's most of an hour
GIVE_UP_AFTER = 3  # downloads failing in a row before the downloader is taken to be broken
PAUSE_S = 1.5  # between songs, so the site isn't rushed
STATES = ("fetched", "failed")
FOUND = re.compile(r"(?:https?://|(?<![\w.@/-])(?:(?:www|m|music)\.)?(?:youtube\.com|youtu\.be|soundcloud\.com)/)[^\s\"'<>`]*", re.I)
TRAILING = ".,;:!?)]}>*"  # what a link pasted in a sentence or a list can end with that isn't the link's
YOUTUBE = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtube-nocookie.com", "www.youtube-nocookie.com"}
YOUTU_BE = {"youtu.be", "www.youtu.be"}
SOUNDCLOUD = {"soundcloud.com", "www.soundcloud.com", "m.soundcloud.com"}
SOUNDCLOUD_SITE = {"discover", "search", "stream", "charts", "you", "upload", "pages", "settings", "messages", "notifications", "people", "tags", "terms-of-use"}
SOUNDCLOUD_PAGES = {"tracks", "albums", "sets", "likes", "reposts", "popular-tracks", "followers", "following", "comments", "spotlight", "toptracks"}
TOPIC = " - Topic"  # YouTube's channel for an artist's official uploads: "Rexanthony - Topic"
PLAYLIST = "That's a whole playlist. Paste its songs' own links: one song per link."
SAID = {"got": "In your downloads, for Curate to look up", "fetched": "Fetched before, on {at}, as {name}", "brought": "Brought from Spotify before, as {name}",
        "there": "In your downloads already, as {name}", "library": "In your library already, as {name}"}
DOWNLOADED = re.compile(r"downloaded from\s+(https?://[^\s;]+)", re.I)  # how the log notes the link a song in your library was downloaded from (tagwriter)


class NotASong(ValueError):
    """A link that isn't one song's. The message says why, in words for the person."""


# ---------------- which song a link is ----------------

def find_links(text):
    """The links in what was pasted, in order and each once. Words around them, and the comma or bracket a link in a sentence ends with, are left out."""
    found = []
    for m in FOUND.finditer(text or ""):
        link = m.group(0)
        while link and link[-1] in TRAILING and not (link[-1] == ")" and link.count("(") >= link.count(")")):
            link = link[:-1]
        if not re.match(r"https?://", link, re.I):
            link = "https://" + link
        found.append(link)
    return list(dict.fromkeys(found))


def one_song(link):
    """The song a link points at: (the link your downloader is given, what the song is known by here). Raises NotASong for anything else."""
    link = re.sub(r"^https?://", lambda m: m.group(0).lower(), (link or "").strip(), flags=re.I)
    if not swap.WEB_LINK.fullmatch(link):
        raise NotASong("That isn't a web link.")
    try:
        parts = urllib.parse.urlsplit(link)
        host = (parts.hostname or "").lower().rstrip(".")
    except ValueError:
        raise NotASong("That isn't a web link.") from None
    segs, query = [s for s in parts.path.split("/") if s], urllib.parse.parse_qs(parts.query)
    if host in YOUTUBE or host in YOUTU_BE:
        vid = _video(host, segs, query)
        return f"https://www.youtube.com/watch?v={vid}", f"youtube:{vid}"
    if host in SOUNDCLOUD:
        if len(segs) >= 2 and segs[1].lower() == "sets":
            raise NotASong(PLAYLIST)
        if len(segs) < 2 or segs[0].lower() in SOUNDCLOUD_SITE or segs[1].lower() in SOUNDCLOUD_PAGES:
            raise NotASong("That's a SoundCloud page, not a song.")
        path = "/".join(segs[:3] if len(segs) > 2 and segs[2].startswith("s-") else segs[:2])  # (a private song's link keeps its secret part)
        return f"https://soundcloud.com/{path}", f"soundcloud:{path.lower()}"
    if host.endswith(".bandcamp.com"):
        if segs[:1] == ["track"] and len(segs) >= 2:
            return f"https://{host}/track/{segs[1]}", f"bandcamp:{host}/track/{segs[1].lower()}"
        if segs[:1] == ["album"]:
            raise NotASong("That's a whole album. Paste its songs' own links: one song per link.")
        raise NotASong("That's an artist's page, not a song.")
    if not host:
        raise NotASong("That isn't a web link.")
    whole = urllib.parse.urlunsplit((parts.scheme.lower(), parts.netloc, parts.path, parts.query, ""))  # a site Pressling doesn't know: the link as it is
    return whole, f"link:{whole}"


def _video(host, segs, query):
    """The video a YouTube link points at, whatever else it carries: the playlist or radio "Mix" it was played in, a start time, a share code."""
    if host in YOUTU_BE:
        vid = segs[0] if segs else ""
    elif segs[:1] == ["watch"]:
        vid = (query.get("v") or [""])[0]
        if not vid and query.get("list"):
            raise NotASong(PLAYLIST)
    elif len(segs) >= 2 and segs[0] in ("shorts", "embed", "live", "v", "e"):
        vid = segs[1]
    elif segs[:1] == ["playlist"] or (not segs and query.get("list")):
        raise NotASong(PLAYLIST)
    elif segs and (segs[0].startswith("@") or segs[0] in ("channel", "c", "user")):
        raise NotASong("That's a channel, not a song.")
    else:
        vid = ""
    if not bring.VIDEO.fullmatch(vid):
        raise NotASong("That YouTube link doesn't point at a song.")
    return vid


def plan(text):
    """What was pasted: ([(link, key)] to fetch, each song once, [what was left out, and why])."""
    todo, left, keys = [], [], set()
    for link in find_links(text):
        try:
            clean, key = one_song(link)
        except NotASong as ex:
            left.append(dict(link=link, name="", state="left", said=str(ex)))
            continue
        if key not in keys:
            keys.add(key)
            todo.append((clean, key))
    return todo, left


def about(link, key):
    """What the video calls itself: (title, channel). ("", "") when that can't be had: another site, or a video YouTube won't describe (one that can't be embedded)."""
    if not key.startswith("youtube:"):
        return "", ""
    url = "https://www.youtube.com/oembed?" + urllib.parse.urlencode(dict(url=link, format="json"))
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": other_sources.UA}), timeout=15) as r:
            data = json.loads(r.read(200_000).decode("utf-8", "replace"))
    except (OSError, ValueError):  # (urllib's errors are OSErrors)
        return "", ""
    if not isinstance(data, dict):
        return "", ""
    return " ".join(str(data.get("title") or "").split()), " ".join(str(data.get("author_name") or "").split())


def name_for(title, channel, got="", key=""):
    """What it's called in your downloads: the video's title, with the artist an official upload's "- Topic" channel is named after. With no title to go by, the name
    your downloader gave it, and with nothing better than that, the video's id."""
    if title:
        name = f"{channel[:-len(TOPIC)].strip()} - {title}" if channel.endswith(TOPIC) and channel[:-len(TOPIC)].strip() and " - " not in title else title
    else:
        name = os.path.splitext(os.path.basename(got))[0]
    name = tagwriter.safe_filename(name)[:bring.LONGEST_NAME].rstrip(". ")
    return name or tagwriter.safe_filename(key.split(":", 1)[-1])[:bring.LONGEST_NAME].rstrip(". ") or "Song"


# ---------------- what's been fetched ----------------

def record_path(paths):
    return os.path.join(os.path.dirname(paths["decisions"]), "fetched.json")


def read_record(paths):
    """The links fetched before: {song key: {state, link, name, file, at, ...}}. None if the file is there and couldn't be opened just now: that isn't an empty
    one, and saving as if it were would forget every link in it."""
    saved = spotify._load(record_path(paths))
    return None if saved is None else {k: v for k, v in saved.items() if isinstance(v, dict) and v.get("state") in STATES}


def _write_record(paths, record):
    return spotify._save(record_path(paths), record, ensure_ascii=False, indent=1)


def _brought(paths):
    """The songs brought from Spotify, by the upload each was fetched from: {song key: its name}."""
    out = {}
    for e in (bring.read_record(paths) or {}).values():
        if e.get("state") == "brought" and isinstance(e.get("url"), str):
            try:
                out[one_song(e["url"])[1]] = str(e.get("name") or "")
            except NotASong:
                pass
    return out


def _in_library(paths):
    """The songs in your library that the log says were downloaded from a link: {song key: the song's name}. Songs written before Get songs fetched any
    are among them. Each is followed through the log to where it is now: a genre changed moves it, a better copy can write it again. One no longer in your
    library (set aside, or taken out as not right) doesn't count."""
    try:
        with open(paths.get("log") or "", encoding="utf-8-sig", errors="replace", newline="") as f:
            rows = list(csv.DictReader(f, restval=""))
    except (OSError, ValueError, csv.Error):  # no log yet, or open in Excel right now: then only what was fetched is known
        return {}
    made, shown, came, library = {}, {}, {}, webapp.norm(paths.get("library") or "")
    for r in rows:
        status = r.get("status") or ""
        if not (r.get("src") and r.get("dest") and (status == "ok" or status.startswith("check"))):  # (a row that didn't write the song says nothing of it)
            continue
        src, dest = webapp.norm(r["src"]), webapp.norm(r["dest"])
        made[src], shown[dest] = dest, r["dest"]
        for link in DOWNLOADED.findall(r.get("notes") or ""):
            try:
                came[one_song(link)[1]] = src  # followed from the download, as the latest copy written from it can have another name
            except NotASong:
                pass
    out = {}
    for key, path in came.items():
        seen = {path}
        while made.get(path, path) not in seen:  # written again since, under another name or in another folder
            path = made[path]
            seen.add(path)
        if paths.get("library") and path.startswith(library + os.sep) and os.path.isfile(shown.get(path, path)):
            out[key] = os.path.splitext(os.path.basename(shown.get(path, path)))[0]
    return out


def _before(key, record, brought, library, again):
    """How the song was had before, in words, or "" if it's to be fetched."""
    seen = record.get(key) or {}
    if again:
        return ""
    if key in library:
        return SAID["library"].format(name=library[key] or "it")
    if seen.get("state") == "fetched":
        return SAID["fetched"].format(at=seen.get("at") or "an earlier day", name=seen.get("name") or "it")
    if key in brought:
        return SAID["brought"].format(name=brought[key] or "it")
    return ""


# ---------------- fetching ----------------

def _songs_in(folder):
    """How many songs a download left in its folder: one per length, as a downloader can leave the file it fetched beside the one it made of it."""
    lengths = []
    for p in glob.glob(os.path.join(glob.escape(folder), "**", "*"), recursive=True):
        if os.path.splitext(p)[1].lower() in swap.AUDIO:
            secs = bring._secs(p)
            if not any(abs(secs - s) <= bring.NEAR_S for s in lengths):
                lengths.append(secs)
    return len(lengths)


def _into_downloads(paths, folder, link, key, title, channel, how, command, stopping, fetch):
    """The song fetched into your downloads folder. Returns (where it is, whether it's new there). A song of that name and length there already is taken to be it;
    one of that name and another length is another song, and isn't saved over."""
    with samerec.scratch(os.path.join(paths["work"], "links")) as scratch:
        got = fetch(link, scratch, how, command, stopping)
        songs = _songs_in(scratch)
        if songs > 1:
            raise swap.Fail(f"That link brought back {songs} songs, so none were kept. Paste each song's own link.")
        if swap.unusable(got):  # kept, it would wait in your downloads for ever
            raise swap.Fail(swap.unusable(got))
        stem = name_for(title, channel, got, key)
        there = next((os.path.join(folder, stem + ext) for ext in tagwriter.KINDS if os.path.isfile(os.path.join(folder, stem + ext))), None)  # (a .webm of that name is no song Curate reads)
        if there:
            mine, this = bring._secs(there), bring._secs(got)
            if mine and this and abs(mine - this) > bring.NEAR_S:
                raise swap.Fail(f"Another song called {stem} is in your downloads already, {bring._length(mine)} long, so this one wasn't saved over it.")
            return there, False
        dest = os.path.join(folder, stem + os.path.splitext(got)[1].lower())
        part = os.path.join(folder, f"{bring.TEMP_PREFIX}{hashlib.sha1(key.encode('utf-8')).hexdigest()[:16]}{bring.TEMP_SUFFIX}")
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
    return dest, True


def get(paths, todo, how, command, stopping=None, progress=None, fetch=None, look=None, pause=None, again=False):
    """Fetch these songs ([(link, key)] from plan) into your first downloads folder, one at a time. A song fetched before isn't fetched again unless `again`.
    Returns {each: [{link, name, state: got | had | failed, said}], stopped, said}. Raises bring.Stop when it can't begin."""
    progress, stopping = progress or (lambda **_: None), stopping or threading.Event()
    fetch, look, pause = fetch or swap.fetch, look or about, PAUSE_S if pause is None else pause
    record, folder = read_record(paths), bring.downloads_folder(paths)
    if record is None:
        raise bring.Stop("The list of links fetched before couldn't be opened just now, so nothing was fetched. Try again in a moment.")
    if not folder:
        raise bring.Stop("Your downloads folder isn't there, so nothing was fetched. Check it in Settings.")
    brought, library, out, fails = _brought(paths), _in_library(paths), dict(each=[], stopped=False, said=""), 0
    for n, (link, key) in enumerate(todo):
        if stopping.is_set():
            out["stopped"] = True
            break
        had = _before(key, record, brought, library, again)
        if had:
            out["each"].append(dict(link=link, name=library.get(key) or (record.get(key) or {}).get("name") or brought.get(key, ""), state="had", said=had))
            continue
        progress(done=n, total=len(todo), name=link)
        title, channel = look(link, key)
        if title:
            progress(done=n, total=len(todo), name=name_for(title, channel, key=key))
        today = datetime.date.today().isoformat()
        try:
            dest, new = _into_downloads(paths, folder, link, key, title, channel, how, command, stopping, fetch)
        except swap.Fail as ex:
            if stopping.is_set():  # cut short by Stop: that's no fault of the link's
                out["stopped"] = True
                break
            fails += 1
            why = bring.plainly(ex)  # (some downloaders print colour codes)
            record[key] = dict(state="failed", link=link, why=why, at=today)
            out["each"].append(dict(link=link, name=name_for(title, channel, key=key) if title else "", state="failed", said=why))
        else:
            fails = 0
            name = os.path.splitext(os.path.basename(dest))[0]
            record[key] = dict(state="fetched", link=link, name=name, file=dest, at=today, **(dict(title=title, channel=channel) if title else {}))
            out["each"].append(dict(link=link, name=name, state="got" if new else "had", said=SAID["got" if new else "there"].format(name=name)))
        if not _write_record(paths, record):
            out["said"] = "What was fetched couldn't be noted down just now, so it stopped there. Try again in a moment."
            break
        if fails >= GIVE_UP_AFTER:
            out["said"] = f"Fetching failed {fails} times in a row, so it stopped there. The last time: {record[key]['why']}"
            break
        if n + 1 < len(todo) and stopping.wait(pause):
            out["stopped"] = True
            break
    progress(done=len(out["each"]), total=len(todo), name="")
    return out


def said(result, folder=""):
    """One run, in words for the person."""
    count = lambda state: sum(1 for e in result["each"] if e["state"] == state)  # noqa: E731
    got, had, failed, left = count("got"), count("had"), count("failed"), count("left")
    parts = ["Stopped early." if result.get("stopped") else "",
             f"Got {got} song{'' if got == 1 else 's'}{f' into {folder}' if folder else ''}: press Curate to check {'it' if got == 1 else 'them'}." if got else "Nothing new was fetched.",
             f"You had {had} already." if had else "",
             f"{failed} couldn't be fetched, and can be tried again." if failed else "",
             f"{left} {'link was' if left == 1 else 'links were'} left out." if left else "", result.get("said") or ""]
    return " ".join(p for p in parts if p)


# ---------------- what became of them ----------------

LATELY = 100  # songs the Get songs page lists under Fetched lately


def lately(collection, most=LATELY):
    """The songs fetched lately, from the links you pasted and from your Spotify playlists, newest first, each with what became of it:
    {songs: [{name, kind: link | spotify, playlist, link, at, state, said, id}], total}. The songs Bring to local found no official upload for weren't fetched,
    so they aren't here: each playlist lists those."""
    paths = collection.paths
    fetched, brought = read_record(paths) or {}, bring.read_record(paths) or {}
    with collection.lock:
        written = collection.written_from()
        here = {webapp.norm(s["_path"]): s for s in collection.songs.values() if s["area"] == "library"}
        inbox = {webapp.norm(s["_path"]): s for s in collection.songs.values() if s["area"] == "inbox"}
    found = []
    for n, (kind, e) in enumerate([("link", e) for e in fetched.values()] + [("spotify", e) for e in brought.values()]):
        if e.get("state") not in ("fetched", "brought", "failed"):
            continue
        link = str(e.get("link") or e.get("url") or "")
        lists = [str(p) for p in e.get("playlists") or [] if isinstance(p, str)] if isinstance(e.get("playlists"), list) else []
        found.append(dict(name=" ".join(str(e.get("name") or e.get("title") or "").split()) or link or "A song", kind=kind, playlist=lists[0] if lists else "",
                          link=link if re.match(r"https?://\S+$", link) else "", at=str(e.get("at") or "")[:10], n=n, **bring.became(e, written, here, inbox)))
    found.sort(key=lambda x: (x["at"], x["n"]), reverse=True)  # newest first: a day's songs in the order they were noted down, the last first
    for x in found:
        del x["n"]
    return dict(songs=found[:most], total=len(found))


# ---------------- from the page ----------------

def status(server):
    state, stop = dict(getattr(server, "links_state", None) or {}), getattr(server, "links_stop", None)
    running = bool(state.get("running"))
    return dict(running=running, stopping=running and bool(stop and stop.is_set()), done=state.get("done", 0), total=state.get("total", 0), name=state.get("name", ""),
                failed=state.get("failed", ""), said=state.get("said", ""), each=list(state.get("each") or []))


def start(server, text):
    """Get them, pressed with links pasted: their songs are fetched in the background, one at a time. The page follows it through status()."""
    collection = server.collection
    if not collection:
        return dict(error="Choose your folders first.")
    how, command = swap.setting()
    if not how:
        return dict(error="Choose how Pressling fetches songs first: Settings, under Better copies.", settings=True)
    if not isinstance(text, str) or len(text) > 200_000:
        return dict(error="bad request")
    todo, left = plan(text)
    if not todo:
        if not left:
            return dict(error="There are no links in that. Paste links that start with https://, one per line.")
        return dict(error=left[0]["said"] if len(left) == 1 else f"None of those links is one song's. The first: {left[0]['said']}")
    if len(todo) > MOST_LINKS:
        return dict(error=f"That's {len(todo)} songs. Paste at most {MOST_LINKS} at a time.")
    folder = bring.downloads_folder(collection.paths)
    if not folder:
        return dict(error="Your downloads folder isn't there. Check it in Settings.")
    lock = server.links_lock
    if not lock.acquire(blocking=False):
        return dict(error="Songs are being fetched from links already. Wait for that to finish, or stop it.")
    try:
        state = server.links_state = dict(running=True, done=0, total=len(todo), name="", failed="", said="", each=list(left))
        stop = server.links_stop = threading.Event()
        paths, shown = collection.paths, os.path.basename(os.path.normpath(folder))

        def work():
            try:
                result = get(paths, todo, how, command, stop, state.update)
                result["each"] = left + result["each"]
                state.update(each=result["each"], said=said(result, shown))
            except bring.Stop as ex:
                state.update(failed=str(ex))
            except Exception as ex:  # noqa: BLE001  the page must never be left saying it's running
                state.update(failed=f"Fetching stopped unexpectedly ({type(ex).__name__}). What was fetched stays.")
            finally:
                state.update(running=False)
                lock.release()

        threading.Thread(target=work, daemon=True, name="links").start()
    except BaseException:
        lock.release()
        raise
    return dict(started=True, total=len(todo), left=len(left))


def stop(server):
    """Finish the song in hand, then stop. What was fetched stays."""
    if getattr(server, "links_stop", None):
        server.links_stop.set()
    return dict(ok=True)


# ---------------- from a terminal ----------------

WORDS = {"got": "got", "had": "already had", "failed": "couldn't fetch", "left": "left out"}


def main(links, from_file=None, again=False, dry_run=False):
    """`pressling get LINK ... [--from FILE] [--again] [--dry-run]`: the same from a terminal, for you or your agent."""
    text = "\n".join(links or [])
    if from_file:
        try:
            with open(from_file, encoding="utf-8-sig") as f:
                text += "\n" + f.read()
        except OSError as ex:
            print(f"Couldn't read {from_file}: {ex.strerror or ex}")
            return 1
    todo, left = plan(text)
    for e in left:
        print(f"  left out: {e['link']}: {e['said']}")
    if not todo:
        print("No song links to fetch." if left else "No links given: name them, or a file of them with --from.")
        return 1
    paths = webapp.app_paths()
    how, command = swap.setting()
    if dry_run:
        record, brought, library = read_record(paths) or {}, _brought(paths), _in_library(paths)
        for link, key in todo:
            had = _before(key, record, brought, library, again)
            title, channel = ("", "") if had else about(link, key)
            print(f"  {link}: {had or (f'would be saved as {name_for(title, channel, key=key)}' if title else 'would be saved under the name your downloader gives it')}")
        return 0
    if not how:
        print("Choose how Pressling fetches songs first: Settings, under Better copies (or [better] fetch in pressling.toml).")
        return 1
    folder = bring.downloads_folder(paths) or ""
    shown = {"": None}

    def progress(done, total, name):
        if name and name != shown[""]:
            shown[""] = name
            print(f"[{min(done + 1, total)}/{total}] {name}", flush=True)

    try:
        result = get(paths, todo, how, command, progress=progress, again=again)
    except bring.Stop as ex:
        print(ex)
        return 1
    for e in result["each"]:
        print(f"  {WORDS[e['state']]}: {e['name'] or e['link']}" + ("" if e["state"] == "got" else f" ({e['said']})"))
    print(said(dict(result, each=left + result["each"]), os.path.basename(os.path.normpath(folder)) if folder else ""))
    return 1 if any(e["state"] == "failed" for e in result["each"]) else 0
