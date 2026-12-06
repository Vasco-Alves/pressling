"""`pressling curate`: curate with no AI, from the command line or the page's Curate button.

Every song waiting in your downloads folders is looked up on Discogs. A song is copied into your library, with clean tags, name and
cover, only when the evidence settles it: its artist and name match a track on a record and, when the record lists a length, so does the
length. It also has to play all the way through: a broken download still has a good name. With nobody double-checking, these rules are
stricter than an agent's. Everything else waits on To check with the reason and the versions found, for you to settle by ear. Originals
are never changed, and every write is logged.

With comparing audio turned on, To check also says when a file is strongly the same recording as a video on its record. That's for you to
weigh: a video can be mislabelled, so nothing goes in because of it.

Unless that's turned off, Curate also asks AcoustID (acoustid.py) what a song is by its sound. A song whose name finds nothing is looked up under the name its
sound has; it goes in by itself only when that's the file's own name spelled another way, and otherwise waits for you to pick the version. On
To check, the version the sound names is marked, and an added song's notes say whether its sound agrees. People link sounds to recordings by
hand, and they can be wrong, so here too the sound is evidence and not a decision.

Game and film music never goes in by itself either: Curate leaves a card on To check saying how it would go in, for you to pick (games.py).
"""
import collections
import datetime
import hashlib
import http.client
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse

from . import acoustid, apply, config, discogs, folders, fpcompare, games, genres, keys, parse, resolve, saving, tagwriter, videos, webapp

MAX_GAP_S = 20  # how far a file's length may be from the record's. Past it the file may be another edit (on a real library, the first wrong match came at 55 s)
DECODE_TIMEOUT_S = 120  # a song takes about a second to play through
MOST_LOST_S = 1  # how far what really plays may fall short of the length a file states. On 588 real songs the most was 0.07 s; two seconds of noise lose 1.8
MOST_DECODE_ERRORS = 10  # on those songs the most was 2 (old rips have the odd one); two seconds of noise make 12 to 32
AUTO_NOTE, PICK_NOTE = tagwriter.AUTO_NOTE, tagwriter.PICK_NOTE  # in the log's notes; the page shows these songs as Auto-matched
CHECKED_ON_THE_PAGE = "you checked it on the page"  # how the page's Looks right is written in the log, after "verified: "
SAVE_EVERY = 10  # songs between saves of what's waiting, so a run that's cut off loses little
GUESS_FROM = 3  # songs of one genre in a playlist before it's a guess for the playlist's others (Smokin' had two of yours, both Trance, and 50 reggae songs had Trance offered)
GUESS_SHARE = 0.1  # and the share of the playlist's songs of yours it has to be
GIVE_UP_AFTER = 3  # lookups failing in a row before the network is assumed to be down
STOP_FETCHING_AFTER = 5  # videos failing in a row before comparing is given up for the run
STOP_HEARING_AFTER = 3  # AcoustID lookups failing in a row before it's given up for the run
SPELLED_APART = (5, 10)  # names this long or longer may be a letter apart and still be one name, and two from the second ("Sandstrom" is Sandstorm)
NOT_CURATABLE = "Only MP3, FLAC and M4A files can be curated for now."
NOT_LOOKED_UP = {
    "mix": "Looks like a DJ mix or a full album, so it wasn't looked up.",
    "ost": "Looks like game or film music, which Discogs rarely lists by track, so it wasn't looked up.",
    "nightcore": "Nightcore edits aren't on Discogs, so it wasn't looked up.",
    "nonmusic": "Doesn't look like a song, so it wasn't looked up.",
}


class Stop(Exception):
    """Curate can't go on; the message says why, in words for the person."""


def missing(paths):
    """What has to be in place before Curate can run, in words for the person ("" when it's ready)."""
    if not paths["library"] or not paths["log"] or not paths["inbox"]:
        return "Choose your library and downloads folders first, under Settings."
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        return "Curate needs ffmpeg and ffprobe. Install ffmpeg, add it to your PATH, then restart this app."
    try:
        discogs.token()
    except SystemExit as ex:
        if "can't be right" in str(ex):
            return str(ex)
        return f"Curate looks songs up on Discogs, which needs a free token. Create one at discogs.com/settings/developers, then save a text file called .env in {os.path.dirname(config.env_file())} with one line: DISCOGS_TOKEN=your token. Then refresh this page."
    return ""


def _wrong_name(named, really):
    """What to say about a file whose ending doesn't match what's inside it."""
    right = next((ending for ending, inside in tagwriter.KINDS.items() if really in inside), "")
    return f"It's named .{named}, but it's really {really}. " + (f"Rename it to {right} and press Curate again." if right else NOT_CURATABLE)


def _no_token_in(text):
    """Error messages can quote a request's headers. The token must never reach a file or the page."""
    return text.replace(discogs._tok[0], "(token)") if discogs._tok[0] else text


class _OneAtATime:
    """Only one run per library, even from a second window or the command line. The system lets go of this when the process ends, however it ends."""

    def __init__(self, path, wait=0, said=None):
        """wait: how many seconds to keep trying, for something that only needs the turn for a moment. said: what to say when it can't be had."""
        self.path, self.file, self.wait, self.said = path, None, wait, said

    def __enter__(self):
        self.file = open(self.path, "a+b")
        until = time.monotonic() + self.wait
        while True:
            try:
                self.file.seek(0)
                if os.name == "nt":
                    import msvcrt
                    msvcrt.locking(self.file.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(self.file, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return self
            except OSError as ex:
                if time.monotonic() >= until:
                    self.file.close()
                    raise Stop(self.said or "Curate is already running on this library, in another window or command. Wait for it to finish.") from ex
                time.sleep(.05)

    def __exit__(self, *_):
        self.file.close()


# ---------------- is the evidence enough? ----------------

def name_notes(title):
    """What a file's title says in brackets, other than who's featured or a browser's copy number: "(Slowed)", "[Acid Mix]".
    A note with a dash in it says two things, and each has to be true: "(Future Breeze Mix - Edit)" is that mix, and an edit of it."""
    notes, title = [], title or ""
    while True:  # the inner ones first: "(Extended Version [Remastered])" says both
        inner = re.findall(r"[(\[]([^()\[\]]*)[)\]]", title)
        if not inner:
            break
        notes += [n.strip() for n in inner]
        title = re.sub(r"[(\[][^()\[\]]*[)\]]", " ", title)
    notes += [piece.strip() for n in notes if " - " in n for piece in n.split(" - ")]
    return [n for n in notes if n and not n.isdigit() and not re.match(r"(?:feat|ft|featuring)\b", n, re.I)]


def _span(seconds):
    return f"{seconds} seconds" if seconds < 90 else f"{seconds // 60}:{seconds % 60:02d}"


def audio_trouble(path, secs, stopping=None):
    """What's wrong with a file's audio, in words for the person. "" if it plays properly, None if Stop was pressed before that could be told.
    A broken download still has its tags and states its length, so only playing it through can tell."""
    if os.path.isfile(path) and os.path.getsize(path) == 0:
        return "This file is empty: there's no sound in it at all. It needs a new copy, so it wasn't added."
    try:
        said = fpcompare.run_or_give_up(["ffmpeg", "-hide_banner", "-nostdin", "-v", "error", "-stats", "-i", path, "-map", "0:a:0", "-f", "null", "-"], DECODE_TIMEOUT_S, stopping, text=True, encoding="utf-8", errors="replace")[1]
    except (fpcompare.GaveUp, OSError):
        return None if stopping and stopping.is_set() else "This file couldn't be played all the way through, so it may be damaged. It wasn't added."
    times = re.findall(r"time=(\d+):(\d\d):(\d\d(?:\.\d+)?)", said)
    played = int(times[-1][0]) * 3600 + int(times[-1][1]) * 60 + float(times[-1][2]) if times else 0
    if played < 1:
        return "This file is damaged: none of it can be played. It needs a new copy, so it wasn't added."
    if secs and secs - played > MOST_LOST_S:
        return f"This file is damaged or was cut off: only {int(played) // 60}:{int(played) % 60:02d} of its {int(secs) // 60}:{int(secs) % 60:02d} can be played. It needs a new copy, so it wasn't added."
    errors = sum(1 for line in said.splitlines() if line.strip() and "time=" not in line and not re.match(r"\[(?:png|mjpeg)\b", line))  # a broken cover picture says nothing about the sound
    return "This file is damaged in places, so it may have glitches or noise. It needs a new copy, so it wasn't added." if errors > MOST_DECODE_ERRORS else ""


def _credited(artist):
    """The people credited, each as a set of name words."""
    parts = re.split(r"\s*(?:&|,|/|\+|;|\band\b|\bx\b|\bvs\.?(?=\s)|\bversus\b|\bfeat\.?(?=\s)|(?<!\d )\bft\.?(?=\s)|\bfeaturing\b)\s*", artist or "", flags=re.I)  # ("10 Ft. Ganja Plant" is one act)
    return [words for words in (resolve.tokens(p) for p in parts) if words]


def same_artist(named, credited):
    """Is the artist on the record the one the file names? One credited name has to match whole: "Eve" isn't "Steven Wilson", "John Smith" isn't "John Williams"."""
    if resolve.plain(named) and resolve.plain(named) == resolve.plain(credited):
        return True
    named, credited = (resolve._no_notes(name).strip() or name for name in (named or "", credited or ""))  # "BTS (방탄소년단)" is BTS: what's in brackets after a name says it again another way, or where they're from
    mine, theirs = _credited(named), _credited(credited)
    return bool(mine and theirs) and (any(name in theirs for name in mine) or set().union(*mine) == set().union(*theirs))


def _reasons(found):
    """Why the lookup itself didn't settle it."""
    said = []
    for reason in found.get("reasons") or ["it couldn't be confirmed"]:
        m = re.match(r"(probably )?already in library: (.+)$", reason)
        said.append(f"{'probably a' if m[1] else 'a'}lready in your library: {os.path.basename(m[2])}" if m else reason)
    return "; ".join(said)


def _year_in(value):
    """The year in something that may be a number, a date or nothing."""
    m = re.match(r"\s*((?:19|20)\d\d)(?!\d)", str(value or ""))
    return int(m[1]) if m else None


def judge(item, found):
    """Why this song shouldn't go in with nobody double-checking, in words for the person. "" means the evidence is enough."""
    heard = found.get("by_sound")
    if heard and not heard.get("agrees"):  # found under the name AcoustID gives its sound, not the file's: a sound can be linked to the wrong recording
        said = f"Its name found nothing on Discogs, but by its sound it's {heard['artist']} - {heard['title']} (AcoustID)"
        return f"{said}: {_reasons(found)}." if found["status"] == "dup" else f"{said}. Discogs has that, so pick the version if it's right."
    if found["status"] != "ready":
        return _reasons(found)
    how, gap, title = found.get("how") or "", found.get("dur_diff"), found.get("title") or ""
    if not any(same_artist(item.get("artist"), found.get(k)) for k in ("artist", "artist_names", "label_artist")):  # (as printed, or by their names: "3 Drives On A Vinyl" is Three Drives;
        return f'The closest record is by {found.get("artist")}, not the artist your file names.'  # or the record's label, the name your file gives: resolve.on_the_label)
    if item.get("year_left_out") and abs(int(found.get("year") or 0) - item["year_left_out"]) > 1:  # found only without the year at the end of its name: "Stella 1999" as the "Stella" of 1992
        return f'Your file\'s name ends in {item["year_left_out"]} and the record is from {found.get("year")}, so it could be a later version of the song.'
    noted, pressed = _year_in(item.get("year_hint")), _year_in(found.get("year"))
    if noted and pressed and abs(noted - pressed) > 1:  # a year written as a note names a version too: "(Remix 2000)", "(Hardtrance) 1999". In a real library every one of sixty such names was within a year of the record that was right
        return f"Your file's name says {noted} and the record is from {pressed}, so it could be another version of the song."
    if "file says" in how:
        what = f'Your file says "{item["mix"]}", and the record doesn\'t list that.' if item.get("mix") else "The record has several untitled tracks, and your file doesn't say which side it is."
        return f'{what} By length it\'s closest to "{title}".'
    if how.startswith("length matches") and any(o.get("gap") is None for o in found.get("options") or []):
        return "The record lists several versions and not all of them have a length, so the length can't settle which this is."
    if gap is not None and abs(gap) > MAX_GAP_S:
        return f"Your file is {_span(abs(gap))} {'longer' if gap > 0 else 'shorter'} than the record lists, so it could be a different version."
    notes = [n for n in map(keys.unmastered, (*name_notes(item.get("title")), *(item.get("extra") or []), *(item.get("noted") or []))) if n]  # "(Slowed)", "- Slowed", or said in a reading of the name that didn't work. A remaster is the same recording: "(Original Remastered)" says "Original"
    listed = {resolve.plain(n) for n in name_notes(title)}  # all the record says in brackets: "Everybody On The Floor (Pump It) (Radio Edit)" says "Pump It" too
    for note in notes:
        if resolve.subtitle(note) or (resolve.cut_only(note) and "the cut your file calls" in how):  # part of its name ("Tribute To Amelia"), or the record's cut at its length by another name
            continue
        dated = keys.dated_only(note)
        if not resolve.mix_matches(note, title) and resolve.plain(note) not in listed and not (dated and pressed and abs(dated - pressed) <= 1):  # "(1995 Remix)" on a record from 1995: that's the remix the record is
            return f'Your file says "{note}", and the record doesn\'t list that.'
    notes = [n for n in notes if not resolve.subtitle(n) or resolve.plain(n) in listed]  # (a subtitle names no mix; what the record lists in brackets is its version)
    if (how.startswith("only version") or "share this exact title" in how) and resolve.paren(title) and not notes:
        return f'The record only lists "{title}", and your file doesn\'t name a mix.'
    options = [o for o in found.get("options") or [] if isinstance(o, dict)]
    if how.startswith("length matches") and not notes and not item.get("mix") and options and all(o.get("remix") for o in options):  # (and no other pressing or record has the song itself at its length)
        return f'Your file doesn\'t name a mix, and the record has only remixes of the song. By length it\'s closest to "{title}".'
    return ""


def compare_on():
    return config.get("curate", "compare_audio", False) is True


def has_chromaprint():
    """Whether ffmpeg can make fingerprints."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return False
    try:
        return "chromaprint" in subprocess.run([ffmpeg, "-hide_banner", "-muxers"], capture_output=True, text=True, errors="replace", timeout=20, creationflags=folders.NO_WINDOW).stdout
    except (OSError, subprocess.SubprocessError):
        return False


def can_compare():
    """Comparing needs yt-dlp, and an ffmpeg that can make fingerprints."""
    if not has_chromaprint():
        return False
    try:
        return subprocess.run([config.ytdlp_python(), "-I", "-c", "import yt_dlp"], capture_output=True, timeout=30, creationflags=folders.NO_WINDOW).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def worth_comparing(item, found):
    """Comparing is for a song found on a record, by the artist the file names, when what's open is which version it is."""
    if found.get("status") not in ("ready", "review") or not found.get("options") or not found.get("genre") or not found.get("release") or not item.get("secs"):
        return False
    return not item.get("artist") or same_artist(item["artist"], found.get("artist")) or same_artist(item["artist"], found.get("artist_names"))


def option_id(o):
    return f"{o['pos']}|{o['title']}"


def version_on_video(video, options):
    """Which version on the record a video is, if the video itself says. "" if it doesn't."""
    if len(options) == 1:
        return option_id(options[0])
    notes = name_notes(video.get("title"))
    named = [o for o in options if any(resolve.mix_matches(n, o["title"]) for n in notes)]
    if len(named) == 1:
        return option_id(named[0])
    timed = [o for o in named or options if video.get("duration") and resolve.secs(o["dur"]) and abs(resolve.secs(o["dur"]) - video["duration"]) <= videos.STRONG_WITHIN_S]
    return option_id(timed[0]) if len(timed) == 1 else ""


def letters_apart(a, b):
    """How many letters two spellings are apart: one left out, one added, one changed, or two the wrong way round each count as one."""
    before, last = None, list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        now = [i] + [0] * len(b)
        for j, y in enumerate(b, 1):
            now[j] = min(last[j] + 1, now[j - 1] + 1, last[j - 1] + (x != y))
            if i > 1 and j > 1 and x == b[j - 2] and a[i - 2] == y:
                now[j] = min(now[j], before[j - 2] + 1)
        before, last = last, now
    return last[-1]


def spelled_alike(a, b):
    """Are two plain spellings one name? A letter apart in one of five letters or more, two in one of ten or more: "Sandstrom" is Sandstorm, and "Sogn"
    isn't Song (too short to tell)."""
    shortest = min(len(a), len(b))
    return bool(a and b) and letters_apart(a, b) <= (0 if shortest < SPELLED_APART[0] else 1 if shortest < SPELLED_APART[1] else 2)


def sound_agrees(item, heard):
    """Is what AcoustID heard the song the file names, only spelled another way? The same artist, and the same title but for a letter (two in a long
    one), with the same numbers in it: "Sandstrom" is Sandstorm, "Sogn" isn't Song (too short to tell) and "Song 2" isn't Song. Discogs's search can
    miss a name spelled another way."""
    if not (item.get("artist") and same_artist(item["artist"], heard["artist"])):
        return False
    mine, theirs = (resolve.plain(resolve._no_notes(title)) for title in (item.get("title"), heard["title"]))
    if not (mine and theirs) or re.sub(r"\D", "", mine) != re.sub(r"\D", "", theirs):
        return False
    return spelled_alike(mine, theirs)


def _credited_alike(heard_artist, artist):
    """Is the artist MusicBrainz credits the one the file names? As same_artist says, or spelled a letter or two apart, or with "The" in front:
    "Analogue Dynamix" is Analoge Dynamix, and "The Pagemaster" is Page Master."""
    if same_artist(heard_artist, artist):
        return True
    return spelled_alike(*(resolve.plain(re.sub(r"(?i)^the\s+", "", name or "")) for name in (heard_artist, artist)))


def _surest(heard):
    """The recordings AcoustID is surest of: its best match, and any about as sure."""
    return [h for h in heard if h["score"] >= heard[0]["score"] - 0.05] if heard else []


def _mix_named(heard_title):
    """The version a recording's title on MusicBrainz names, leaving out what only says it was remastered: "Song (Remastered Crash Mix)" names the Crash
    Mix, and "Song (2013 Remaster)" names none."""
    return keys.unmastered(resolve.paren(heard_title)).strip()


def _unmastered_title(title):
    """A title without what only says it was remastered: "Song (Remastered)" is Song, and "Song (Remastered Crash Mix)" is Song (Crash Mix)."""
    left = keys.unmastered(resolve.paren(title)).strip()
    return re.sub(r"\s*\(([^()]*)\)\s*$", lambda _: f" ({left})" if left else "", title) if resolve.paren(title) else title


def _names_version(heard_title, track_title, loosely=False):
    """Does a recording's title on MusicBrainz name this version on the record? One with no mix in its title is the song itself, or its original mix,
    and so is one that only says "Original". What only says a recording was remastered, on either side, names nothing."""
    track_title = _unmastered_title(track_title)
    mix = _mix_named(heard_title)
    if not mix or resolve.norm(mix) in resolve.ORIGINAL_WORDS:
        return resolve.names_the_mix("Original Mix", track_title)
    return resolve.mix_matches(mix, track_title) if loosely else resolve.names_the_mix(mix, track_title)


def version_by_sound(heard, options, artist=""):
    """The version on the record (its id) that the recordings AcoustID is surest of name, if they name exactly one: by its name, else loosely. "" if not.
    Only a recording whose title names its mix counts. MusicBrainz often lists an edit under the song's bare title (DJ E.B.O.'s One More (T Edit) and
    Lochi's London Acid City (Jon The Dentist Remix) are "One More" and "London Acid City" there), so a bare title doesn't say which version it is."""
    mixed = [h for h in _surest(heard) if _mix_named(h["title"])]
    for loosely in (False, True):
        named = {option_id(o) for h in mixed for o in options
                 if resolve.same_title(o["title"], h["title"]) and same_artist(h["artist"], o.get("artist") or artist) and _names_version(h["title"], o["title"], loosely)}
        if named:
            return named.pop() if len(named) == 1 else ""
    return ""


def sound_note(heard, artist, title):
    """The log's note on what AcoustID says a song going in is: that its sound agrees (its mix named loosely, or its artist spelled a letter apart, will do:
    it's a note, not a decision); that it's this song, when what AcoustID heard of it names no version; or what it says instead. "" when it didn't know
    the sound. In a library of a thousand songs, more than a third of the notes that said otherwise only spelled a name another way or gave the song's bare title."""
    if not heard:
        return ""
    song = [h for h in _surest(heard) if _credited_alike(h["artist"], artist) and resolve.same_title(title, h["title"])]
    agrees = next((h for h in song if _names_version(h["title"], title) or _names_version(h["title"], title, loosely=True)), None)
    if agrees:
        return f"its sound agrees (AcoustID): {agrees['link']}"
    if song and not any(_mix_named(h["title"]) for h in song):  # MusicBrainz often lists an edit under the song's bare title: it's the song, in a version it doesn't name
        return f"its sound is this song, AcoustID doesn't say which version: {song[0]['link']}"
    said = next((h for h in song if _mix_named(h["title"])), heard[0])  # another version of the song, before anything else it heard
    return f'by its sound, AcoustID says "{said["artist"]} - {said["title"]}": {said["link"]}'


def _heard(entry):
    """What comparing the audio found out about a waiting song."""
    audio = entry.get("audio")
    return audio if isinstance(audio, dict) else {}


def with_names(item, artist, title):
    """The same song under another reading of its name."""
    info = parse.parse(f"{artist} - {title}", {})
    return dict(item, **{k: info[k] for k in ("artist", "title", "search_artist", "search_title", "mix", "extra", "alt_title")})


def _without_year(reading, noted):
    """The same reading with the year left off the end of its title, or None if it has no year there that may only say when the song is from: "Analog Mind 1995"."""
    year = re.search(r"\d{4}$", reading.get("title") or "")
    if not reading.get("alt_title") or not year:
        return None
    return dict(with_names(reading, reading.get("artist") or "", reading["alt_title"]), noted=noted, year_left_out=int(year[0]))


def other_readings(item):
    """Other ways to read a name that found nothing, in the order they're tried: without the year at its end, then the file's own tags (and those without a year at
    the end), then the name the other way round. One with no artist comes last: a bare title matches anything of that name. What the file's name notes still counts."""
    noted = [*name_notes(item.get("title")), *(item.get("extra") or [])]
    readings = [_without_year(item, noted)]
    if item.get("tag_artist") and item.get("tag_title"):
        tagged = dict(with_names(item, item["tag_artist"], item["tag_title"]), noted=noted)
        readings += [tagged, _without_year(tagged, noted)]
    if item.get("artist") and item.get("search_title"):  # a title with no words of its own, "(A1)", has nothing to turn round
        readings.append(dict(with_names(item, item["title"], item["artist"]), noted=[]))  # its notes moved with the words
    tried, found = {(resolve.plain(item.get("search_artist")), resolve.plain(item.get("search_title")))}, []
    for reading in sorted((r for r in readings if r), key=lambda r: not resolve.plain(r["search_artist"])):
        names = (resolve.plain(reading["search_artist"]), resolve.plain(reading["search_title"]))
        if names not in tried and names[1] and (names[0] or reading.get("year_left_out")):  # only the name without its year may be a title with no artist, like the name itself
            tried.add(names)
            found.append(reading)
    return found


def spotify_spelling(item, entry):
    """A song brought from Spotify, looked up under its artist as Spotify spells the name when the file's name can't: "A*S*Y*S" is "ASYS" in a file name, and
    Discogs finds the artist only the first way. The file's spelling is tried after it."""
    from . import bring
    named, credit = item.get("search_artist") or "", bring.credit_of(entry)
    if not credit or not named or credit[0] == named or keys.plain(credit[0]) != keys.plain(named):
        return item
    return dict(item, search_artist=credit[0], alt_artist=named, artist=(item.get("artist") or named).replace(named, credit[0], 1))


def with_album(item, entry):
    """A song brought from Spotify, with the album its official upload is from (as Bring kept it) for the lookup to read too: a search for the track can miss it,
    or bring back only later singles (Bob Marley's Natural Mystic and Three Little Birds are on Exodus, of 1977). resolve reads it as `album_hint`."""
    from . import bring
    album = bring.store_album(((entry or {}).get("upload") or {}).get("album"))
    return dict(item, album_hint=album) if album else item


def lookup(item, history, library_keys):
    """(the reading of the name that worked, what the lookup found). The history isn't changed: a song only counts once it's in."""
    found = resolve.resolve(item, dict(history), library_keys)
    if found["status"] == "notfound":
        for reading in other_readings(item):
            again = resolve.resolve(reading, dict(history), library_keys)
            if again["status"] != "notfound":
                return reading, again
    return item, found


def release_kind(title, artist, compilations=False):
    """What Discogs says a release is, by its title and who made it: "single" (its title isn't a song's album: a B-side's single is named after the A-side),
    "compilation", or "" for an album or EP, or a release Discogs doesn't know. Whether it's somebody else's compilation is only asked with `compilations`."""
    want = resolve.d.base_title(title)
    if not want:
        return ""
    named = lambda r: (r.get("title") or "").split(" - ", 1)[-1]  # noqa: E731  ("Artist - Title")
    try:
        theirs = [r for r in discogs.search(artist=artist, release_title=title) if resolve.artist_ok(artist, resolve.result_artist(r))] if artist else []
        same = [r for r in theirs if resolve.norm(named(r)) == resolve.norm(title)] or [r for r in theirs if resolve.d.base_title(named(r)) == want]
        if same:
            first = min(same, key=lambda r: (any(x in (r.get("format") or []) for x in resolve.SPECIAL), resolve.year_of(r)))
            if discogs.is_comp(first.get("format")):
                return "compilation"
            got = discogs.get(f"/releases/{first['id']}")
            if not got:
                return ""
            rel = discogs.cond_release(got)
            others = resolve.counted_by_tracks(rel, [(r["id"], r.get("format") or []) for r in same if r is not first and resolve.year_of(r) <= resolve.year_of(first) + resolve.FIRST_YEARS
                                                     and not any(x in (r.get("format") or []) for x in resolve.SPECIAL)])  # what the record's other pressings call it (resolve.album_for)
            return "" if resolve.album_for(rel, others)[0] else "single"
        if compilations:
            others = [r for r in discogs.search(release_title=title) if resolve.d.base_title(named(r)) == want]
            if others and all(resolve.result_artist(r) == "Various" or discogs.is_comp(r.get("format")) for r in others):
                return "compilation"
    except Exception:  # noqa: BLE001  what Discogs can't say just now is only a release it doesn't know
        return ""
    return ""


RELEASES_READ = 3  # releases of a name read for a brought song's very version (upload_release, whole_on_a_record)


def _has_it(rel, artist, title, secs=None):
    """Has this release (discogs.cond_release) this very version of the song (bring.same_version), credited to that artist, at about `secs` if that's given?"""
    from . import bring
    return any(t.get("type") in (None, "track") and bring.same_version(t.get("title") or "", title)
               and resolve.artist_ok(artist, resolve.artists_text(t.get("artists") or rel["artists"]))
               and (secs is None or (resolve.secs(t.get("dur")) and abs(resolve.secs(t["dur"]) - secs) <= resolve.SAME_LENGTH_S)) for t in rel["tracklist"])


def upload_release(album, artist, title, various=False, history=None):
    """The release a brought song's upload is from, as Discogs has it: the earliest of that name by that artist with this very version of the song on it, or None.
    When the record the lookup found for a brought song doesn't have it, the one its upload is from may. Gigi D'Agostino's Tanzen Vision remix of L'Amour
    Toujours is on Tecno Fes, of 2000, though its upload is a reissue of 2016, and Cocooma's Yellow Base is a single of 2018 and a 12" of 1997, "The Yellow Base".
    A name is looked for as the release has it, then without a number's leading zeros ("Hydraulix 09 (Remastered)" is Hydraulix 9); by that artist, then
    by anyone of that name (Discogs knows Cherrymoon Trax as Cherry Moon Trax too). With `various`, a release of several artists counts too when none of the
    artist's own has it, the song on it credited to that artist: a search for DJ Sharpnel's Take Cover finds nothing, and it's track 4 of Mokum's compilation
    Fucking Hardcore Tokyo, of 2021. `history`: the genre your library gives each artist (resolve.pick_genre), for the order of its styles.
    {year, title, link, cover_url, styles, various, compilation}: its year ("" if Discogs gives none), its title as Discogs writes it, its page (its master's
    when it has one), its picture, its styles best first, whether it's of several artists, and whether Discogs calls it a compilation."""
    from . import bring
    bare = re.sub(r"\s*[(\[]([^()\[\]]*)[)\]]", lambda m: "" if keys.mastering_only(m.group(1)) else m.group(0), album or "").strip()  # without "(Remastered)"
    want = keys.plain(bring.released_as(bare))
    if not want or not artist:
        return None
    named = lambda r: (r.get("title") or "").split(" - ", 1)[-1]  # noqa: E731  ("Artist - Title")

    def first(whose):  # the earliest release of that name with the song on it, of those `whose` accepts: (search result, release) or None
        same = []
        for name in dict.fromkeys((bare, bring.released_as(bare))):
            for by in (dict(artist=artist), {}):
                same = [r for r in discogs.search(release_title=name, **by) if whose(r) and keys.plain(bring.released_as(named(r))) == want
                        and "Unofficial Release" not in (r.get("format") or [])]
                if same:
                    break
            if same:
                break
        for r in sorted(same, key=lambda r: (any(x in (r.get("format") or []) for x in resolve.SPECIAL), resolve.year_of(r)))[:RELEASES_READ]:
            rel = discogs.get(f"/releases/{r['id']}")
            if rel and _has_it(c := discogs.cond_release(rel), artist, title):
                return r, c
        return None
    try:
        got = first(lambda r: resolve.artist_ok(artist, resolve.result_artist(r))) or (first(lambda r: resolve.result_artist(r) == "Various") if various else None)
    except Exception:  # noqa: BLE001  what Discogs can't say just now, it doesn't say
        return None
    if not got:
        return None
    r, c = got
    year = resolve.year_of(r) if resolve.year_of(r) < 9999 else resolve.year_of(c)
    pictures = sorted(c.get("images") or [], key=lambda i: i.get("type") != "primary")
    several = resolve.result_artist(r) == "Various" or resolve.of_several_artists(c)
    genre, options = resolve.pick_genre([r], c, artist, history or {})[:2]
    return dict(year=str(year) if year < 9999 else "", title=resolve.one_script(c.get("title") or ""),
                link=f"https://www.discogs.com/master/{c['master_id']}" if c.get("master_id") else f"https://www.discogs.com/release/{c['id']}",
                cover_url=pictures[0]["uri"] if pictures else "", styles=[g for g in dict.fromkeys([genre, *options]) if g], various=several,
                compilation=several or any("Compilation" in (f.get("desc") or []) for f in c.get("formats") or []))


def release_year(album, artist, title):
    """The year of the release a brought song's upload is from, by that artist (upload_release), or ""."""
    return (upload_release(album, artist, title) or {}).get("year", "")


def whole_on_a_record(artist, title, secs):
    """Has Discogs this very version of the song at about its length (resolve.SAME_LENGTH_S) on a record that isn't a DJ's mix, by that artist or of several
    artists? Then a song whose upload is from a DJ's mix is the whole track all the same: USAO's Tano*C Megamix closes the third mix CD of Tano*C Extra, which
    lists no lengths, and USAO Best has it at 6:08, two seconds longer than its upload. Promos and the like don't count."""
    if not (artist and title and secs):
        return False
    try:
        found = [r for r in discogs.search(artist=artist, track=title) if resolve.regular(r) and not any("Mixed" in x for x in r.get("format") or [])
                 and (resolve.artist_ok(artist, resolve.result_artist(r)) or resolve.result_artist(r) == "Various")]
        for r in sorted(found, key=resolve.year_of)[:RELEASES_READ]:
            rel = discogs.get(f"/releases/{r['id']}")
            if rel and _has_it(discogs.cond_release(rel), artist, title, secs):
                return True
    except Exception:  # noqa: BLE001  what Discogs can't say just now, it doesn't say: the song waits, as it would have
        return False
    return False


def dj_mix(title, year=None, artist=""):
    """Is a release a DJ's mix, by its name ("Trance Generator (Continuous DJ Mix by Pleasurehead)", "Nocturbulous Behavior - The Mix") or by Discogs' word for
    a release of that title ("Mixed")? A song on one is cut where the mix moves on: Underground Resistance's The Seawolf is 2:14 on Nocturbulous Behavior, and
    5:50 on its record. Discogs may give the title a subtitle Spotify leaves out (A State Of Trance 550 is "A State Of Trance 550: Invasion"), when it's from
    the `year` the release came out, give or take one (RomancePlanet's EVOLUTION of 2025 isn't Michael Duretto's mix Evolution: One of 2000), and an artist's
    own album with one mixed pressing among forty isn't a mix (ATB's Movin' Melodies): most of one artist's releases of that title have to say so. When the
    song's `artist` has releases of that title, only theirs count: rave tapes called Uprising, mixed by DJs, don't make Bob Marley's album a mix."""
    from . import bring
    if bring.DJ_MIX.search(title or ""):
        return True
    want = resolve.d.base_title(title)
    if not want:
        return False

    def named(r):  # its title, and without a subtitle ("Artist - Title: Subtitle")
        called = (r.get("title") or "").split(" - ", 1)[-1]
        then = not year or abs(resolve.year_of(r) - year) <= 1
        return {resolve.d.base_title(called), *([resolve.d.base_title(re.split(r":\s| - ", called, maxsplit=1)[0])] if then else [])}
    try:
        same = [r for r in discogs.search(release_title=title) if any(re.fullmatch(re.escape(want) + r"(?:vol(?:ume)?\d+)?", n) for n in named(r))]  # Spotify may leave out its "Volume 1"
    except Exception:  # noqa: BLE001  what Discogs can't say just now, it doesn't say
        return False
    own = [("Mixed" in (r.get("format") or [])) for r in same if artist and resolve.artist_ok(artist, resolve.result_artist(r))]
    if own:
        return sum(own) * 2 > len(own)
    whose = {}
    for r in same:
        whose.setdefault(resolve.norm(resolve.result_artist(r)), []).append("Mixed" in (r.get("format") or []))
    return any(sum(mixed) * 2 > len(mixed) for mixed in whose.values())


def mix_cut(album, secs, found):
    """Why a brought song whose official upload is from a DJ's mix waits, in words for the person."""
    lengths = [o["dur"] for o in found.get("options") or [] if isinstance(o, dict) and o.get("dur")]
    record = f", and its record has it at {' and '.join(lengths)}" if lengths else ""
    return (f"Its official upload is from a DJ mix, {album}, so it's likely cut where the mix moves on: it's {_span(round(secs))} long{record}. "
            "The full version is usually what's wanted.")


def fetch_cover(url, folder):
    """Save a record's cover (or a game's, from its Wikipedia page) and return the file, or "" if there isn't a usable one: no cover beats a broken one."""
    host = urllib.parse.urlsplit(url or "").hostname or ""
    if host == "i.ytimg.com":  # a song brought from Spotify: the art of its official upload
        from . import bring
        return bring.upload_art(url, folder)
    wikimedia = host == "upload.wikimedia.org"
    if host != "discogs.com" and not host.endswith(".discogs.com") and not wikimedia:
        return ""
    path = os.path.join(folder, hashlib.sha1(url.encode("utf-8")).hexdigest() + ".jpg")
    if os.path.exists(path):
        return path
    try:
        data = games.image(url) if wikimedia else discogs._request(url, binary=True)
        if not data or data[:3] != b"\xff\xd8\xff":
            return ""
        saving.write(path, lambda f: f.write(data), "wb")
    except Exception:  # noqa: BLE001  a song is never held up by its cover
        return ""
    return path


def _yours(found):
    """The song of yours a lookup says this one already is, from its reasons ("" if none)."""
    return next((m[2] for m in (re.match(r"(probably )?already in library: (.+)$", r) for r in found.get("reasons") or []) if m), "")


def _versions_to_pick(found):
    """Whether a lookup found versions on a record that a waiting song can be picked from (not when it's only what's in the library already)."""
    return bool(found.get("options") and found.get("genre") and (found["status"] != "dup" or "probably" in " ".join(found.get("reasons") or [])))


def tossed(found):
    """The genres a toss-up is between: the styles tied for first, not every style the record's pressings name (In And Out Of Love's came to ten)."""
    return list(found.get("genre_tied") or found.get("genre_options") or [])


def key_of(item):
    """The page's name for a song in a downloads folder."""
    return f"inbox/{item['dir']}/{item['file']}"


def said_names(note):
    """(artist, title) from what someone typed, or None if it isn't written that way."""
    note = parse.clean(" ".join(str(note or "").split()))
    return tuple(note.split(" - ", 1)) if " - " in note else None


class Run:
    def __init__(self, paths, dry_run=False, say=print, progress=None, stopping=None, retire=None):
        self.paths, self.dry, self.say = paths, dry_run, say
        self.progress = progress or (lambda **_: None)
        self.stopping = stopping or threading.Event()
        self.take_off_list = retire or self._take_off_list
        self.songs, self.added, self.loaded = {}, [], False
        self.looked, self.stopped = 0, False
        self.covers, self.writer, self.history, self.library_keys = None, None, {}, {}
        self.comparing, self.fetch_fails, self.said = False, 0, ""
        self.hearing, self.hear_fails, self.heard_now, self.asked_now, self.sound_cache = False, 0, {}, {}, None  # AcoustID: asked or not this run, failures in a row, what it said of each song and when
        self.brought, self.list_genres, self.spellings = None, None, None  # songs Bring to local fetched, the genres in your Spotify playlists, how your library spells its artists: read when first needed
        self.list_added, self.list_read_at = [], 0  # (playlists, genre) of each brought song added this run, and how many of those the playlists' genres were read with
        self.last_dup = None  # the song of yours the last write found already there

    # ---------------- files ----------------

    def _read_answers(self):
        path = self.paths["decisions"]
        try:
            with open(path, encoding="utf-8-sig") as f:
                loaded = json.load(f)
        except FileNotFoundError:
            return {}
        except (OSError, ValueError) as ex:
            raise Stop(f"Your answers file ({os.path.basename(path)}) can't be read, so Curate stopped there: {ex}") from ex
        return {k: v for k, v in loaded.items() if isinstance(v, dict)} if isinstance(loaded, dict) else {}

    def _read_waiting(self):
        path = webapp.curated_path(self.paths)
        try:
            with open(path, encoding="utf-8-sig") as f:
                songs = json.load(f)["songs"]
            return {k: v for k, v in songs.items() if isinstance(v, dict)}
        except FileNotFoundError:
            return {}
        except OSError as ex:  # there, but not readable just now: carrying on would end with an empty list written over what you said about these songs
            raise Stop(f"The list of waiting songs ({os.path.basename(path)}) can't be read just now ({ex.strerror or ex}), so Curate stopped before looking anything up.") from ex
        except (ValueError, KeyError, TypeError, AttributeError):  # damaged: nothing in it can be used. It's kept beside the new one in case what you'd typed for a song can be read out of it by hand
            if self.dry:  # a preview changes nothing, this file included
                return {}
            kept = f"{path}.{datetime.datetime.now():%Y-%m-%d %H-%M-%S}.unreadable"  # a name of its own, so a second damaged one can't take the place of the first
            try:
                os.replace(path, kept)
                self.also(f"The list of waiting songs couldn't be made sense of, so it starts again. The old one is kept as {os.path.basename(kept)}.")
            except OSError:
                self.also("The list of waiting songs couldn't be made sense of, so it starts again.")
            return {}

    def also(self, words):
        """Something worth telling at the end of the run, on the page as well as in a terminal."""
        self.said = " ".join(x for x in (self.said, words) if x)

    def _save_waiting(self):
        """True once the list is saved whole, or when there's nothing to save."""
        if self.dry or not self.loaded:  # a run that couldn't read your downloads has nothing to say about them
            return True
        path = webapp.curated_path(self.paths)
        try:
            saving.write(path, lambda f: json.dump(dict(when=datetime.datetime.now().isoformat(timespec="seconds"), songs=self.songs), f, ensure_ascii=False, indent=1), encoding="utf-8", errors="replace")
        except OSError as ex:
            self.say(f"Couldn't save the list of waiting songs ({ex.strerror or ex}). The next run makes it again.")
            return False
        return True

    def _take_off_list(self, key, answer):
        """Remove an answer that was carried out, if it's still the same one: the page may have saved a new one meanwhile."""
        path = self.paths["decisions"]
        for last_try in (False, False, True):  # read, change, save. If the page saved an answer in between, it's done again on the newer file
            was = saving.stamp(path)
            with open(path, encoding="utf-8-sig") as f:
                answers = json.load(f)
            if answers.get(key) == answer:
                del answers[key]
            try:
                return saving.write(path, lambda f: json.dump(answers, f, ensure_ascii=False, indent=1), read_as=was, encoding="utf-8", errors="replace")
            except saving.Changed:
                if last_try:
                    raise

    def _retire(self, key, answer):
        if self.dry:
            return
        try:
            problem = self.take_off_list(key, answer)
        except (OSError, ValueError, AttributeError, TypeError) as ex:
            problem = str(ex)
        if problem:  # the song has been dealt with by now, so this is only worth a word
            self.say(f"Its answer couldn't be taken off the list: {problem}")

    # ---------------- one song ----------------

    def hold(self, key, why, found=None, retry=False, said="", audio=None, sound=None):
        old = self.songs.get(key) or {}
        entry = {"why": _no_token_in(why)}
        if audio:
            entry["audio"] = audio
        if sound:
            entry["sound"] = sound  # what AcoustID says it is
        if found is None:  # a blip or a failed write says nothing about the song: what was found before still stands
            entry.update({k: old[k] for k in ("options", "record", "said", "audio", "sound") if k in old})
        elif _versions_to_pick(found):
            entry["options"] = [dict(o, id=o.get("id") or option_id(o)) for o in found["options"]]
            entry["record"] = {k: found.get(k) or "" for k in ("discogs", "release_title", "labels", "album", "year", "genre", "cover_url")}
            entry["record"].update({k: found[k] for k in ("folder", "game", "kind", "wiki") if found.get(k)})  # a game or film song: where it goes, and its page
            entry["record"]["toss"] = " / ".join(tossed(found)) if found.get("toss_up") else ""
        if said:
            entry["said"] = said  # the next run goes by what you said, not the file's name
        if retry:
            entry["retry"] = True  # worth another go: it counts as not looked at yet
        self.songs[key] = entry
        self.say(f"  waiting  {key.rsplit('/', 1)[-1]}: {entry['why']}")

    def add(self, key, item, tags, notes, said=""):
        """Write the song. False if it didn't go in: it's on the waiting list instead, unless Stop was pressed first. `said` is what you said it is, kept with it if it has to wait."""
        trouble = audio_trouble(item["src"], item.get("secs"), self.stopping)
        if trouble is None:
            return False
        if trouble:
            self.hold(key, trouble, said=said)
            return False
        cover = "" if self.dry else fetch_cover(tags.get("cover_url"), self.covers)
        entry = dict(key=item["key"], src=item["src"], artist=tags["artist"], title=tags["title"], album=tags.get("album") or "", year=str(tags.get("year") or ""),
                     genre=tags["genre"], discogs=tags.get("discogs") or "", cover=cover, notes="; ".join(n for n in notes if n),
                     **({"folder": tags["folder"]} if tags.get("folder") else {}))  # a game or film song goes where its card says
        try:
            row = self.writer.write(entry)
        except Exception as ex:  # noqa: BLE001  a naming rule that can't be filled in, a full disk: one song, not the whole run
            self.hold(key, f"The new copy couldn't be written: {ex}", said=said)
            return False
        status = row["status"]
        if status in ("ok", "dry") or status.startswith("check"):
            name = f"{tags['artist']} - {tags['title']}".strip(" -")
            self.songs.pop(key, None)
            self.added.append(name)
            resolve.remember_in_library(self.library_keys, os.path.splitext(os.path.basename(row["dest"]))[0], row["dest"])
            if self.spellings is not None and status == "ok":
                resolve.remember_spelling(self.spellings, tags["artist"])
            brought = self._brought(item) if self.brought is not None else None
            if brought and status == "ok":  # its playlists' genres count it from now on, the run's own songs too
                self.list_added.append(([n for n in brought.get("playlists") or [] if isinstance(n, str)], tags["genre"]))
            self.say(f"  added    {name}  ({tags['genre']})")
            return True
        m = re.match(r"skipped: already in library \((.+)\)$", status)
        self.last_dup = m[1] if m else None  # (for a song brought from Spotify: is it the very recording of the one there?)
        codec = re.match(r"skipped: source is (\w+), not (\w+)", status)
        self.hold(key, f"Already in your library: {os.path.basename(m[1])}" if m else _wrong_name(codec[2], codec[1]) if codec else status, said=said)
        return False

    def _compare(self, key, item, found):
        """How the file compares with the videos on the record, for the person to weigh. It never decides anything, and a file is only compared with a record once."""
        try:
            size = os.path.getsize(item["src"])
            old = _heard(self.songs.get(key) or {})
            if old and old.get("size") == size and old.get("release") == found.get("release"):
                return old
            if not self.comparing or not worth_comparing(item, found):
                return None
            self.progress(name=f"Comparing the audio: {item['file']}")
            outcome = videos.find_match(item["src"], item["secs"], videos.linked(found["release"], found["title"], found.get("master")), os.path.join(self.paths["work"], "videos"), self.stopping)
        except Exception:  # noqa: BLE001  this is extra: it never costs a song its place on the list
            return None
        self.fetch_fails = 0 if outcome["tried"] else self.fetch_fails + outcome["failed"]
        if self.fetch_fails >= STOP_FETCHING_AFTER:
            self.comparing, self.said = False, "The videos couldn't be fetched, so comparing stopped for this run. yt-dlp may need updating."
        known = dict(size=size, release=found["release"], tried=outcome["tried"])
        if outcome["match"]:
            return dict(known, match=dict(url=outcome["match"]["url"], option=version_on_video(outcome["match"], found["options"])))
        return None if outcome["failed"] or outcome["stopped"] or outcome["unreadable"] else known  # one that couldn't be compared gets another go next time

    def _kept_sound(self, key, size):
        """What AcoustID said of this file before, kept with the waiting song. None if nothing was, or the file has changed since."""
        kept = (self.songs.get(key) or {}).get("sound")
        return kept if isinstance(kept, dict) and kept.get("size") == size and isinstance(kept.get("heard"), list) else None

    def _by_sound(self, key, item):
        """What AcoustID says this song is: the recordings it heard ([] when it doesn't know the sound), or None when it wasn't asked. A file is asked about
        once: what it said waits with the song, and it's asked again when the file changes, or after a month if AcoustID didn't know the sound."""
        try:
            size = os.path.getsize(item["src"])
        except OSError:
            return None
        kept = self._kept_sound(key, size)
        if kept is not None:
            heard = [h for h in kept["heard"] if isinstance(h, dict) and all(isinstance(h.get(k), str) for k in ("artist", "title", "link")) and isinstance(h.get("score"), (int, float))]
            asked = kept.get("asked")
            if heard or not self.hearing or (isinstance(asked, (int, float)) and time.time() - asked < acoustid.ASK_AGAIN_S):  # people add to AcoustID every day
                return heard
        if key in self.heard_now:  # asked already this run (None: it couldn't be, and isn't asked again till the next)
            return self.heard_now[key]
        if not self.hearing:
            return None
        self.progress(name=f"Listening for what it is: {item['file']}")
        try:
            got = acoustid.lookup(item["src"], item.get("secs"), self.sound_cache, self.stopping)
        except Exception:  # noqa: BLE001  this is extra: it never costs a song its place on the list
            got = {"error": "it went wrong"}
        if "error" not in got:
            self.hear_fails, self.heard_now[key], self.asked_now[key] = 0, got["heard"], int(time.time())
            return got["heard"]
        self.heard_now[key] = None
        if "api key" in got["error"].lower() or "application" in got["error"].lower():
            self.hearing = False
            self.also(f"AcoustID turned the key down ({got['error']}), so songs weren't looked up by their sound.")
        elif got["error"] != acoustid.NO_FINGERPRINT:  # a file ffmpeg can't read says nothing about AcoustID
            self.hear_fails += 1
            if self.hear_fails >= STOP_HEARING_AFTER:
                self.hearing = False
                self.also("AcoustID couldn't be reached, so songs weren't looked up by their sound this time.")
        return None

    def _sound_kept(self, key, item, found):
        """What AcoustID says a waiting song is, to keep with it: what it heard, and the version on the record that names, if one does. None if it wasn't asked."""
        heard = self._by_sound(key, item)
        try:
            size = os.path.getsize(item["src"])
        except OSError:
            return None
        if heard is None:
            return None
        asked = self.asked_now.get(key) or (self._kept_sound(key, size) or {}).get("asked")  # when AcoustID last said: a sound it didn't know is asked about again a month on
        options = [o for o in found.get("options") or [] if isinstance(o, dict)] if found and _versions_to_pick(found) else []
        return dict(size=size, heard=heard[:3], option=version_by_sound(heard, options, found.get("artist") or "") if options else "",
                    asked=asked if isinstance(asked, (int, float)) else int(time.time()))

    def _found_by_sound(self, key, item, used, found):
        """A song its name found nothing for, looked up under the names AcoustID gives its sound, surest first. What's found that way says so
        (found["by_sound"]), and whether it's the file's own name spelled another way: judge lets only that in by itself."""
        tried = {(resolve.plain(used.get("search_artist")), resolve.plain(used.get("search_title")))}
        for heard in (self._by_sound(key, item) or [])[:3]:
            if not heard["artist"]:
                continue
            agrees = sound_agrees(item, heard)
            if agrees:  # the file's own song as MusicBrainz spells it: the mix and the notes are still the file's
                base = resolve._no_notes(heard["title"]).strip()
                reading = dict(with_names(item, heard["artist"], f"{base} ({item['mix']})" if item.get("mix") else base), noted=[*name_notes(item.get("title")), *(item.get("extra") or [])])
            else:
                reading = with_names(item, heard["artist"], heard["title"])
            names = (resolve.plain(reading.get("search_artist")), resolve.plain(reading.get("search_title")))
            if names in tried or not all(names):
                continue
            tried.add(names)
            again = resolve.resolve(reading, dict(self.history), self.library_keys)
            if again["status"] != "notfound":
                return reading, dict(again, by_sound=dict(heard, agrees=agrees))
        return used, found

    def _sound_said(self, key, item, found):
        """The log's note on what AcoustID says a song going in is ("" when it wasn't asked, or didn't know the sound)."""
        heard = found.get("by_sound")
        if heard:
            return f'found by its sound, as "{heard["artist"]} - {heard["title"]}" (AcoustID): {heard["link"]}'
        return sound_note(self._by_sound(key, item) or [], found["artist"], found["title"])

    def _judged(self, key, item, said=""):
        """Look the song up, then add it or leave it waiting. True once what you said has been dealt with: the song went in, or it waits with your words kept for the next run."""
        if not item.get("secs"):  # no length to be read: maybe an empty or broken file, and a lookup would only call it shorter than the record (Get Up, Stand Up, 0 bytes)
            trouble = audio_trouble(item["src"], 0, self.stopping)
            if trouble is None:
                return not said
            if trouble:
                self.hold(key, trouble, said=said)
                return True
        entry = None if said else self._brought(item)
        if entry:
            item = with_album(spotify_spelling(item, entry), entry)
        used, found = lookup(item, self.history, self.library_keys)
        self.looked += 1
        if found["status"] == "notfound" and not said and not entry:  # what you said it is, and Spotify's name for a song brought from there, come before the sound's
            used, found = self._found_by_sound(key, item, used, found)
        why = judge(used, found)
        if entry and found.get("status") == "dup":
            heard = self._brought_again(key, item, found, entry)
            if heard:
                return True
            reasons = found.get("reasons") or []
            if heard is False and reasons and all(r.startswith("probably already in library: ") for r in reasons) and used.get("search_artist"):  # only its name is like one of yours, and by its sound it's another recording: the record says what it is
                mine = os.path.splitext(os.path.basename(_yours(found)))[0]
                found = dict(found, status="ready", reasons=[], notes=[*(found.get("notes") or []), f"not the same recording as your {mine} (by their sound)"])
                why = judge(used, found)
        if entry and found.get("status") != "dup" and (why or "Compilation" in (found.get("album_why") or "")):
            if self._as_brought(key, item, found, why, entry) is not None:
                return True
        if why:
            self.hold(key, f'You said "{said}". {why}' if said else why, found, said=said, audio=self._compare(key, used, found), sound=self._sound_kept(key, item, found))
            return True
        how = found.get("how") or ""
        gap = found.get("dur_diff")
        length = "no length on the record" if gap is None else "length matches the record" if abs(gap) <= 1 else f"length within {abs(gap)} s of the record"
        toss = "genre toss-up: " + " / ".join(tossed(found)) if found.get("toss_up") else ""
        if entry and "Compilation" in (found.get("album_why") or ""):  # the compilation its upload is from: its styles are its own, and the genre your library gives the artist
            genres, whence = self._genres_for(found, entry, used.get("title") or "")  # comes first (Yatsuzaki DJ Sharpnel Megamax is J-Core, like DJ Sharpnel's others)
            if genres and not whence and genres[0] != found.get("genre"):
                found, toss = dict(found, genre=genres[0]), f"genre toss-up: {' / '.join(genres)}" if len(genres) > 1 else ""
        if entry:  # its upload may be older than every record Discogs has of it
            from . import bring
            found = bring.released_earlier(found, entry)
        found = dict(found, artist=self._as_library_writes(found["artist"]))
        remastered = next((n for n in (*name_notes(used.get("title")), *(used.get("extra") or [])) if keys.unmastered(n) != n.strip()), "")
        remaster = f'the record\'s recording, remastered ("{remastered}" in its name)' if remastered else ""
        if self.add(key, item, found, [f"{AUTO_NOTE}: {how}, {length}", self._sound_said(key, item, found), remaster, *found.get("notes", []), toss], said):
            if not toss:
                self.history.setdefault(resolve.norm(found["artist"]), found["genre"])  # a genre nobody has judged doesn't decide the next song's
            return True
        return not said or (self.songs.get(key) or {}).get("said") == said  # Stop was pressed before it could go in: your answer stays for the next run

    # ---------------- songs brought from Spotify ----------------

    def _brought(self, item):
        """What Bring to local kept about the song it fetched into this file, or None if it didn't fetch it."""
        if self.brought is None:
            from . import bring
            self.brought = bring.index(self.paths)
        return self.brought.get(webapp.norm(item["src"]))

    def _as_brought(self, key, item, found, why, entry):
        """A song Bring to local fetched that Discogs can't settle, or has only on a compilation: it goes in as its official upload has it, the release Spotify streams.
        It's credited as on Spotify; its genre is the record's, or the one your library gives its artist, or else one of those in the playlists it came from, to choose
        between on the page. True or False as add() answers; None when there's nothing to go by, and it's dealt with the usual way."""
        from . import bring
        try:
            details = bring.official_details(entry)
        except bring.Unreachable:
            return None
        heard = item.get("secs") or 0
        if not details or not any(type(s) in (int, float) and abs(heard - s) <= bring.NEAR_S + 1 for s in (entry.get("secs"), details.get("secs"))):  # not the very file that was brought
            return None
        album, title = bring.store_album(details.get("album")), bring.as_title(details.get("title") or entry.get("title") or "")
        credit = bring.LABEL_NOTE.sub("", (bring.credit_of(entry) or details.get("artists") or [""])[0])
        if (album and not bring.named_after(album, title) and not bring.own_record(found, title) and dj_mix(album, _year_in(details.get("released")), credit)
                and not whole_on_a_record(credit, title, heard)):  # its record doesn't have it at this length, nor does any but a DJ's mix
            self.hold(key, mix_cut(album, heard, found), found)
            return True
        tags = bring.official_tags(entry, details, found, spellings=self._spellings())
        if not why and resolve.d.base_title(tags["album"]) == resolve.d.base_title(found.get("album") or ""):  # the compilation is where its upload is from: the record says it all
            return None
        listed = bring.on_the_record(found, title)
        its = (upload_release(album, credit, title, various=found.get("status") == "notfound", history=self.history)  # the release its upload is from, when the record found
               if album and not listed else None)  # doesn't have it (a compilation of several artists only when Discogs has nothing else)
        dated = its["year"] if its and not its["various"] else ""  # the artist's own may be older than the upload; a compilation's year isn't the song's
        kind = release_kind(tags["album"], credit, compilations=bring.own_record(found, tags["title"])) if tags["album"] else ""
        if kind or dated:  # a single's title, or a compilation's when Discogs has the song's own record, isn't the song's album
            tags = bring.official_tags(entry, details, found, kind, spellings=self._spellings(), its_release=dated)
        if its:  # on Discogs as the release its upload is from: its page, and the picture of an artist's own (a compilation's isn't the song's: the upload's art stays)
            tags["discogs"] = its["link"]
            if its["cover_url"] and not its["various"]:
                tags["cover_url"] = its["cover_url"]
        genres, whence = self._genres_for(found, entry, title, its=its)
        if not genres or not tags["artist"] or not tags["title"]:
            return None
        made = ", ".join(x for x in (details.get("label") or "", f"released {details['released']}" if details.get("released") else "") if x)
        reason = ("Discogs doesn't have it" if found.get("status") == "notfound" else f"Discogs has it only on a compilation, {found.get('release_title') or found.get('album')}"
                  if not why else f"on Discogs: {why.replace(';', ',').rstrip('.')}")  # (the notes' clauses are split at semicolons)
        if its:
            reason = f"Discogs has it only on a compilation, {its['title']}" if its["various"] else f"Discogs has it on {its['title']}, the release its upload is from"
        notes = [f"{AUTO_NOTE}: the official upload of a song brought from Spotify{f' ({made})' if made else ''}, as {reason}",
                 f"genre toss-up: {' / '.join(genres)}" if len(genres) > 1 else "", whence]
        self.last_dup = None
        done = self.add(key, item, dict(tags, genre=genres[0]), notes)
        if not done and self.last_dup:  # a song of that name is in your library: perhaps this very recording
            self._brought_again(key, item, dict(reasons=[f"already in library: {self.last_dup}"]), entry)
        return done

    def _as_library_writes(self, artist):
        """A credit with each name in the capitals your library writes it in, where that's the only difference ("Sharon Den Adel" is Sharon den Adel, as your
        library has her; bring.as_your_library_writes). A name your library writes several ways stays as the record prints it."""
        from . import bring
        joiner = config.rule("artist_joiner")
        return joiner.join(bring.as_your_library_writes(n, self._spellings()) for n in (artist or "").split(joiner)) if artist else artist

    def _spellings(self):
        """How your library writes its artists (resolve.artist_spellings), read from the log once a run, when first needed."""
        if self.spellings is None:
            self.spellings = resolve.artist_spellings(self.paths["log"])
        return self.spellings

    def _brought_again(self, key, item, found, entry):
        """A song Bring to local fetched that the lookup takes for one already in your library. If they're the very same recording, by their sound, that's noted
        with its Spotify track, so the playlists that stream it know your copy is that song, and it waits as a copy of yours (True). False: they sound different.
        None: they couldn't be compared. Either way it's not dealt with here."""
        from . import bring, samerec
        mine = _yours(found)
        if not mine or not os.path.isfile(mine):
            return None
        try:
            with tempfile.TemporaryDirectory(prefix="comparing_") as tmp:
                same, info = samerec.same_recording(item["src"], mine, tmp)
        except Exception:  # noqa: BLE001  comparing is extra: without it, the song waits as it always did
            return None
        if not same:
            return False
        if not self.dry:
            bring.mark_same(self.paths, entry["id"], mine)
        self.hold(key, f"The same recording as your {os.path.splitext(os.path.basename(mine))[0]} (by their sound), so it isn't added again. "
                       "Your Spotify playlists that stream it now count your copy.", found)
        return True

    def _genres_for(self, found, entry, title="", its=None):
        """The genres a brought song could go under, best first, and where a guess came from: the record Discogs found for it, the one your rules pick from it
        first (your library's genre for its artist: Kai Tracid's Too Many Times is Acid like his Destructions, though more of its pressings say Hard Trance);
        the genre your library gives its artists; or else the commonest in the Spotify playlists it was brought from. A compilation's styles are its own, not
        the song's (Gusted's Jet Plane is Dance-pop only as a track of Techno Rave 2023), and so are a record's with only remixes of a song whose title names
        none (Contacreast's Melody From Heaven is on Discogs only as Devin Millar's remix of 2015, Electro House): they come after the others.
        `its`: the release its upload is from (upload_release), when that's where Discogs has it: its styles are the record's (DJ Sharpnel's Take Cover is
        J-Core like his other songs, and Gabber only as a track of Fucking Hardcore Tokyo)."""
        from . import bring
        record = list(dict.fromkeys(([found["genre"]] if found.get("genre") else []) + list(found.get("genre_options") or [])))
        versions = [o for o in found.get("options") or [] if isinstance(o, dict)]
        remixes = bool(versions and all(o.get("remix") for o in versions) and not bring._a_mix(title))
        compiled = remixes or "Compilation" in (found.get("album_why") or "")
        if its and its.get("styles"):
            record, remixes, compiled = list(its["styles"]), False, its["compilation"]
        mine = [g for g in (self.history.get(resolve.norm(a)) for a in bring.credit_of(entry)) if g]
        options = list(dict.fromkeys(mine + record if compiled else record + mine))
        if options and (mine or not compiled):
            return options[:4], ""
        names = [n for n in entry.get("playlists") or [] if isinstance(n, str)]
        lists = self._list_genres()
        guess = list(dict.fromkeys(g for n in names for g in lists.get(n, [])))[:3]
        options = list(dict.fromkeys(guess + record))[:4]
        whence = (f"the genre is a guess from the playlist it came from ({', '.join(names)})" if guess
                  else "the genre is the style of a remix of it on Discogs" if options and remixes
                  else f"the genre is the style of a compilation it's on ({(its or {}).get('title') or found.get('album')})" if options else "")
        return options, whence

    def _list_genres(self):
        """The genres of your songs in each of your Spotify playlists, commonest first: {playlist: [genre, ...]}, with the songs this run added from it. Your
        library is read once a run, and only when needed. A genre counts only with GUESS_FROM songs and GUESS_SHARE of the playlist's: Smokin' had two songs of
        yours, U96's and Safri Duo's, both Trance, and that's no guess for the reggae brought from it."""
        if self.list_genres is None:
            from . import spotify
            self.list_genres, cache, self.list_read_at = {}, spotify._read_cache(self.paths) or {}, len(self.list_added)
            if cache:
                collection = webapp.Collection(self.paths)
                collection.refresh()
                songs = list(collection.songs.values())
                by_id = {s["id"]: s for s in songs}
                for playlist in spotify.playable(songs, cache, collection.brought_links()):
                    self.list_genres[playlist["name"]] = collections.Counter(by_id[i]["genre"] for i in playlist["ids"] if by_id[i]["area"] == "library" and by_id[i]["genre"])
        out = {}
        for name, counts in self.list_genres.items():
            counts = counts + collections.Counter(genre for lists, genre in self.list_added[self.list_read_at:] if name in lists and genre)
            total = sum(counts.values())
            out[name] = [g for g, n in counts.most_common(3) if n >= GUESS_FROM and n >= GUESS_SHARE * total]
        return out

    def one(self, item):
        key = key_of(item)
        if not os.path.exists(item["src"]):
            self.songs.pop(key, None)
            return
        answer_key, answer = f"waiting:{key}", self._read_answers().get(f"waiting:{key}") or {}  # read now, not at the start: you may have answered during the run
        action = answer.get("action")
        if action in ("drop", "keep"):  # "not worth keeping" and "leave it for now": it stays as it is
            return
        if action == "pick":
            if self._pick(key, item, answer):
                self._retire(answer_key, answer)
            return
        if action == "identify":
            names = said_names(answer.get("note"))
            if not names:  # "anything that helps" is for a person or an agent to read
                return
            record = (self.songs.get(key) or {}).get("record") or {}
            if record.get("game") and record.get("folder") and record.get("genre"):  # typed on a game song's card: it goes in as you named it, where the card says
                if self.add(key, item, dict(record, artist=names[0], title=names[1]), [f"{games.NOTE}: named by you on its card", f"{PICK_NOTE} on To check"]):
                    self._retire(answer_key, answer)
                return
            if self._judged(key, with_names(item, *names), " - ".join(names)):
                if (self.songs.get(key) or {}).get("said") and not self._save_waiting():  # it waits with what you typed. That's saved before the answer that carried it is taken off the list, or closing the app now would lose it
                    return
                self._retire(answer_key, answer)
            return
        if action == "game":  # "It's game music…": from the game, film or show you named
            game = " ".join(str(answer.get("note") or "").split())
            if game:
                self._game(key, item, game)
                if not self._save_waiting():  # what you said is kept with the song before the answer that carried it goes
                    return
                self._retire(answer_key, answer)
            return
        if self._game_said(key):
            self._game(key, item, self._game_said(key))
            return
        remembered = said_names((self.songs.get(key) or {}).get("said"))
        if remembered:
            self._judged(key, with_names(item, *remembered), " - ".join(remembered))
            return
        if "back" in item:
            self._taken_back(key, item)
            return
        if item["cat"] not in ("candidate", "ost") and self._brought(item):  # a song brought from Spotify is a song, whatever its name sounds like
            item = dict(item, cat="candidate")
        if item["cat"] == "ost":
            self._game(key, item)
            return
        if item["cat"] != "candidate":
            self.hold(key, NOT_LOOKED_UP[item["cat"]])
            return
        self._judged(key, item)

    def _game_said(self, key):
        """The game you said this song is from, kept with it on the waiting list ("" if you didn't say)."""
        said = str((self.songs.get(key) or {}).get("said") or "")
        return said[len(games.SAID):] if said.startswith(games.SAID) else ""

    def _game(self, key, item, said=""):
        """Game or film music: looked up, then left on To check with what was found and the ways it can go in, for you (or your agent) to
        check and pick. It never goes in by itself."""
        self.progress(name=f"Looking up game music: {item['file']}")
        found = games.look_up(item, self.history, self.library_keys, self.paths["cache"], said, self.stopping)
        self.looked += 1
        self.hold(key, found["why"], found, retry=bool(found.get("retry")), said=games.SAID + said if said else "")

    def _taken_back(self, key, item):
        """You said Curate's match was wrong and its copy left the library. The song is looked up again for the versions on the record, but only your answer puts it back."""
        said = item["back"]
        why = f"You said Curate's match wasn't right{f': {said}' if said else ''}."
        if item["cat"] != "candidate":
            self.hold(key, f"{why} Say what it really is.")
            return
        used, found = lookup(item, self.history, self.library_keys)
        self.looked += 1
        self.hold(key, f"{why} {'Pick the version it is, or say what it really is.' if _versions_to_pick(found) else 'Say what it really is.'}", found, audio=self._compare(key, used, found),
                  sound=self._sound_kept(key, item, found))

    def _pick(self, key, item, answer):
        """You said which version on the record this is, or how a game song goes in. True once the answer has been dealt with."""
        old = self.songs.get(key) or {}
        record, option = old.get("record") or {}, next((o for o in old.get("options") or [] if o.get("id") == answer.get("note")), None)
        if record.get("game") and record.get("folder"):  # a game or film song: all of how it goes in is on its card
            if not option or not record.get("genre"):
                self._game(key, item, self._game_said(key))  # the card has changed since you chose: looked up again, and it waits for you
                return True
            return self.add(key, item, dict(record, artist=option["artist"], title=option["title"]), [f"{games.NOTE}: {option.get('why') or 'as you picked it'}", f"{PICK_NOTE} on To check"])
        if not option or not record.get("genre"):
            self._judged(key, item)  # the list has changed since you chose: look it up again
            return True
        toss = "genre toss-up: " + record["toss"] if record.get("toss") else ""
        heard = _heard(old)
        match = heard.get("match") if isinstance(heard.get("match"), dict) else {}
        same = f"same recording as a video on the record: {match['url']}" if match.get("url") and match.get("option") in ("", option["id"]) and heard.get("size") == os.path.getsize(item["src"]) else ""
        sound = old.get("sound") if isinstance(old.get("sound"), dict) else {}
        heard = [h for h in sound.get("heard") or [] if isinstance(h, dict) and h.get("link") and isinstance(h.get("title"), str)]
        named = next((h for h in heard if resolve.same_title(option["title"], h["title"])), heard[0]) if heard else None
        agrees = f"its sound agrees (AcoustID): {named['link']}" if named and sound.get("option") == option["id"] and sound.get("size") == os.path.getsize(item["src"]) else ""
        return self.add(key, item, dict(record, artist=option["artist"], title=option["title"]), [f"{PICK_NOTE} from the versions on the record", same, agrees, toss])

    # ---------------- a whole run ----------------

    def summary(self):
        return dict(added=len(self.added), waiting=len(self.songs), looked=self.looked, stopped=self.stopped, names=self.added[:12], when=datetime.datetime.now().isoformat(timespec="seconds"),
                    strong=sum(1 for entry in self.songs.values() if _heard(entry).get("match")), said=self.said)

    def _will_compare(self):
        if self.dry or not compare_on():  # a preview has no use for it: comparing never changes what goes in
            return False
        if can_compare():
            return True
        self.said = "Comparing audio is on, but it needs yt-dlp and an ffmpeg with chromaprint, so it was skipped."
        return False

    def _will_hear(self):
        """Whether songs are looked up by their sound this run (a preview too: it can change what goes in)."""
        if not acoustid.on():
            return False
        if has_chromaprint():
            return True
        self.also("Songs weren't looked up by their sound: AcoustID needs an ffmpeg with chromaprint.")
        return False

    def go(self):
        paths = self.paths
        problem = missing(paths)
        if problem:
            raise Stop(problem)
        if not os.path.isdir(paths["library"]):
            raise Stop("Your library folder can't be found. Is its drive connected?")
        self._read_answers()  # better to find out now than halfway through
        folders = [d for d in paths["inbox"] if os.path.isdir(d)]
        if not folders:
            raise Stop("Your downloads folder can't be found. Is its drive connected?")
        discogs.CACHE_DIR = os.path.join(paths["cache"], "discogs")
        self.covers = os.path.join(paths["work"], "covers")
        try:
            for folder in (discogs.CACHE_DIR, self.covers, os.path.dirname(paths["log"])):
                os.makedirs(folder, exist_ok=True)
        except OSError as ex:
            raise Stop(f"A working folder can't be made ({ex.strerror or ex}). Nothing was changed.") from ex
        self.comparing = self._will_compare()
        self.hearing, self.sound_cache = self._will_hear(), os.path.join(paths["cache"], "acoustid")
        if self.dry:
            return self._go(folders)
        with _OneAtATime(os.path.join(os.path.dirname(paths["log"]), "curate.lock")):
            return self._go(folders)

    def _go(self, folders):
        paths = self.paths
        try:
            self.writer = tagwriter.Writer(paths["library"], paths["log"], self.dry, say=lambda _: None)
        except OSError as ex:
            raise Stop(f"The log can't be written ({ex.strerror or ex}). If it's open in another program, close it and try again. Nothing was changed.") from ex
        try:
            self.progress(step="Reading your downloads", done=0, total=0, name="")
            try:
                items, others = parse.read_inbox(folders, paths["log"])
            except (OSError, ValueError) as ex:
                raise Stop(f"Your downloads couldn't be read ({getattr(ex, 'strerror', None) or ex}). Nothing was changed.") from ex
            todo = [it for it in items if it["cat"] != "done"]
            other_keys = {f"inbox/{os.path.basename(os.path.dirname(p))}/{os.path.basename(p)}" for p in others}
            still_here, read_now = {key_of(it) for it in todo} | other_keys, {os.path.basename(os.path.normpath(d)) for d in folders}
            # a folder that wasn't there this time (a drive that's unplugged) keeps what it had
            self.songs = {k: v for k, v in self._read_waiting().items() if k in still_here or (k.count("/") >= 2 and k.split("/", 2)[1] not in read_now)}
            self.loaded = True
            for key in other_keys:
                self.songs[key] = {"why": NOT_CURATABLE}
            self.history, self.library_keys = resolve.load_history(paths["log"], settled_only=True), resolve.load_library_keys([paths["library"]])
            fails = 0
            for n, item in enumerate(todo):
                if self.stopping.is_set():
                    self.stopped = True
                    break
                self.progress(step="Looking up", done=n, total=len(todo), name=item["file"])
                try:
                    self.one(item)
                    fails = 0
                except urllib.error.HTTPError as ex:
                    if ex.code in (401, 403):
                        raise Stop("Discogs turned your token down. Check the DISCOGS_TOKEN you saved, then restart this app.") from ex
                    fails += 1
                    self.hold(key_of(item), f"Discogs answered with an error ({ex.code}). Press Curate to try again.", retry=True)
                except (OSError, RuntimeError, http.client.HTTPException):
                    fails += 1
                    self.hold(key_of(item), "Discogs couldn't be reached. Press Curate to try again.", retry=True)
                except Stop:
                    raise
                except Exception as ex:  # noqa: BLE001  an odd answer about one song never stops the rest. The message itself isn't shown: it could quote the token
                    fails = 0
                    self.hold(key_of(item), f"Something went wrong looking this up ({type(ex).__name__}). Press Curate to try again.", retry=True)
                if fails >= GIVE_UP_AFTER:
                    raise Stop("Discogs isn't answering, so Curate stopped. Songs already added stay added. Press Curate to carry on later.")
                if (n + 1) % SAVE_EVERY == 0:
                    self._save_waiting()
            self.progress(step="Finishing", done=len(todo), total=len(todo), name="")
        finally:
            self.writer.close()
            if not self._save_waiting():
                self.also("The list of waiting songs couldn't be saved, so some songs on To check may show no reason. Press Curate again.")
        return self.summary()


# ---------------- from the page ----------------

def status(server):
    """What the page shows about Curate."""
    state = dict(server.curate_state or {})
    running = bool(state.get("running"))
    return dict(problem=missing(server.collection.paths) if server.collection else "", running=running, stopping=running and bool(server.curate_stop and server.curate_stop.is_set()), step=state.get("step", ""),
                done=state.get("done", 0), total=state.get("total", 0), name=state.get("name", ""), failed=state.get("failed", ""), result=state.get("result"),
                styles_missing=len(genres.wanted(server.collection)) if server.collection else 0)


def _work(server, run, lookups, set_aside):
    """All of it, in order: what's waiting in your downloads, then your other answers, then the genres the records list."""
    state, paths, collection = server.curate_state, run.paths, server.collection
    failed, result, first = "", None, None
    try:
        if apply.any_for_the_page(paths, set_aside, ("wrong",)):  # before the lookups, so the songs you said aren't right are looked at again in this same run
            state.update(step="Taking out what you said isn't right", done=0, total=0, name="")
            with _OneAtATime(os.path.join(os.path.dirname(paths["log"]), "curate.lock")):
                first = apply.carry_out(paths, set_aside, collection.update_answers, run.stopping, state.update, only=("wrong",))
        try:
            result = run.go() if lookups else run.summary()
        except Stop as ex:
            failed, result = _no_token_in(str(ex)), run.summary()
        if not run.stopping.is_set():
            state.update(step="Carrying out your answers", done=0, total=0, name="")
            with _OneAtATime(os.path.join(os.path.dirname(paths["log"]), "curate.lock")):
                result.update(apply.add_up(first, apply.carry_out(paths, set_aside, collection.update_answers, run.stopping, state.update)))
        elif first:
            result.update(first)
        if lookups and not failed and not run.stopping.is_set():
            state.update(step="Getting every genre Discogs lists", done=0, total=0, name="")
            collection.refresh()
            found = genres.fill(paths, genres.wanted(collection), state.update, run.stopping)
            collection.refresh()
            result.update(stopped=result.get("stopped") or found["stopped"], said=" ".join(x for x in (result.get("said"), found["said"]) if x))
        if run.stopping.is_set():
            result.update(stopped=True)
    except Stop as ex:
        failed = _no_token_in(str(ex))
    except (Exception, SystemExit) as ex:  # noqa: BLE001  the page must never be left saying "running" forever
        failed = f"Curate stopped unexpectedly ({type(ex).__name__}). Songs already added stay added."
    finally:
        collection.labels = None  # the records looked up in this run go into what the page knows about labels and tracks
        state.update(result=result or (dict(run.summary(), **first) if first else run.summary()), failed=failed, running=False)
        server.curate_lock.release()


def start(server, set_aside=False):
    """Begin a run in the background; the page follows it through status(). One at a time."""
    collection = server.collection
    if not collection:
        return dict(error="Choose your folders first.")
    if not server.curate_lock.acquire(blocking=False):
        return dict(error="Curate is already running.")
    try:
        problem = missing(collection.paths)  # your answers need no token or ffmpeg, so they can go ahead without them
        if problem and not (collection.paths["decisions"] and collection.paths["log"] and collection.paths["library"] and apply.any_for_the_page(collection.paths, set_aside)):
            server.curate_lock.release()
            return dict(error=problem)

        def retire(key, answer):
            return collection.update_answers(lambda answers: answers.pop(key, None) if answers.get(key) == answer else None)

        state = server.curate_state = dict(running=True, step="Starting", done=0, total=0, name="", failed="", result=None)
        server.curate_stop = threading.Event()
        run = Run(collection.paths, say=lambda _: None, progress=state.update, stopping=server.curate_stop, retire=retire)
        threading.Thread(target=_work, args=(server, run, not problem, set_aside), daemon=True).start()
    except BaseException:
        server.curate_lock.release()
        raise
    return dict(started=True)


def stop(server):
    """Finish the song in hand, then stop. Whatever was added stays."""
    if server.curate_stop:
        server.curate_stop.set()
    return dict(ok=True)


def compare_state():
    return dict(available=can_compare(), on=compare_on())


def set_compare(server, on):
    if not isinstance(on, bool):
        return dict(error="bad request")
    with server.settings_lock:
        try:
            config.save_table(config.target_path(), "curate", dict(compare_audio=on))
            config.load(config.target_path())
        except (OSError, ValueError) as ex:
            return dict(error=f"Couldn't save that: {ex}")
    return dict(on=on)


def sound_state():
    """For Settings: whether songs can be looked up by their sound here (a key, and an ffmpeg with chromaprint), and whether they are."""
    return dict(available=bool(acoustid.key()) and has_chromaprint(), on=acoustid.on())


def set_sound(server, on):
    if not isinstance(on, bool):
        return dict(error="bad request")
    with server.settings_lock:
        try:
            config.save_table(config.target_path(), "curate", dict(acoustid=on))
            config.load(config.target_path())
        except (OSError, ValueError) as ex:
            return dict(error=f"Couldn't save that: {ex}")
    return dict(on=on)


# ---------------- after a run: someone checked it properly ----------------

def _library_song(songs, name):
    """The one song a Genre/Artist - Title.mp3 or a file name means. If there isn't exactly one, says so and returns None."""
    wanted = name.replace("\\", "/").strip("/").casefold()
    found = [s for s in songs if s["_rel"].casefold() == wanted] or [s for s in songs if s["file"].casefold() == wanted]
    if len(found) == 1:
        return found[0]
    print(f"  {name}: {'more than one song has that name, so give its folder too' if found else 'not found in your library'}")
    return None


def leave_better_link(name, url, why, checked):
    """Put a link to a possibly better copy of a library song on To check. The song isn't touched: what happens next is the person's call."""
    why = " ".join(why.split())[:300]
    if not webapp.is_web_link(url) or not why:
        print("Give a web link (http:// or https://) and say in a few words why it's better.")
        return 1
    paths = webapp.app_paths()
    collection = webapp.Collection(paths)
    collection.refresh()
    song = _library_song([s for s in collection.songs.values() if s["area"] == "library"], name)
    if not song:
        return 1
    path = webapp.better_links_path(paths)
    links = {}
    try:
        if os.path.exists(path):
            with open(path, encoding="utf-8-sig") as f:
                links = json.load(f)
        if not isinstance(links, dict):
            raise ValueError("it isn't a list of links")
        links[song["key"]] = dict(url=url, why=why, checked=bool(checked), secs=song["secs"], when=datetime.datetime.now().isoformat(timespec="seconds"))
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        saving.write(path, lambda f: json.dump(links, f, ensure_ascii=False, indent=1), encoding="utf-8", errors="replace")
    except (OSError, ValueError) as ex:
        print(f"{path} couldn't be updated, so nothing was saved: {ex}")
        return 1
    print(f"  {name}: left on To check, for the person to open or ignore")
    return 0


def _parts(row):
    return [p.strip() for p in ((row or {}).get("notes") or "").split(";") if p.strip()]


def checked_row(row, how):
    """The log row that says an Auto-matched song was checked properly, or None if it wasn't Auto-matched."""
    notes = _parts(row)
    auto = [p for p in notes if p.startswith((AUTO_NOTE, PICK_NOTE))]
    if not auto:
        return None
    return dict(row, date=datetime.datetime.now().isoformat(timespec="seconds"), notes="; ".join([p for p in notes if p not in auto] + [f"verified: {how}"]))


def unchecked_row(rows):
    """Taking back a Looks right from the page: the notes from before it come back. None if the song's latest row isn't that."""
    if len(rows) < 2 or f"verified: {CHECKED_ON_THE_PAGE}" not in _parts(rows[-1]) or not any(p.startswith((AUTO_NOTE, PICK_NOTE)) for p in _parts(rows[-2])):
        return None
    return dict(rows[-1], date=datetime.datetime.now().isoformat(timespec="seconds"), notes=rows[-2].get("notes") or "")


def mark_verified(names, how):
    """Record that these Auto-matched songs were checked properly, so the page stops calling them Auto-matched. The log keeps what was checked."""
    from . import apply
    paths = webapp.app_paths()
    collection = webapp.Collection(paths)
    collection.refresh()
    songs = [s for s in collection.songs.values() if s["area"] == "library"]
    handle, writer = apply._open_log(paths["log"])
    done, problems = 0, 0
    try:
        for name in names:
            song = _library_song(songs, name)
            if not song:
                problems += 1
                continue
            row = checked_row(collection._log_row(song["_path"], song["_rel"]), how)
            if not row:
                print(f"  {name}: wasn't Auto-matched, so there's nothing to change")
                continue
            writer.writerow(row)
            handle.flush()
            print(f"  {name}: verified")
            done += 1
    finally:
        handle.close()
    print(f"{done} verified." + (f" {problems} not done." if problems else ""))
    return 1 if problems else 0


# ---------------- from the command line ----------------

def with_folders(paths, inbox=None, library=None, dry_run=False):
    """`pressling curate --from <folder> --to <folder>`: other folders for this one run, checked the way the app checks the ones in Settings.
    Gives the folders to use, and what's wrong with them in words for the person ("" when nothing is)."""
    paths = dict(paths)
    if library:
        got = folders.check("library", os.path.abspath(os.path.expanduser(library)))
        if not got["ok"]:
            return paths, f"--to {library}: {got['message']}"
        if got["create"]:
            if dry_run:
                return paths, f"--to {got['path']}: that folder doesn't exist yet. It's made when you run this without --dry-run."
            try:
                os.makedirs(got["path"], exist_ok=True)
            except OSError as ex:
                return paths, f"--to {got['path']}: the folder can't be made ({ex.strerror or ex})."
        paths["library"] = got["path"]
    if inbox:
        chosen = []
        for value in inbox:
            got = folders.check("inbox", os.path.abspath(os.path.expanduser(value)), paths["library"] or "")
            if not got["ok"]:
                return paths, f"--from {value}: {got['message']}"
            if not any(folders._same(got["path"], x) for x in chosen):
                chosen.append(got["path"])
        paths["inbox"] = chosen
    elif library:  # the downloads folders in Settings, with the library of this run
        for value in paths["inbox"] or []:
            if folders._same(value, paths["library"]) or folders._inside(value, paths["library"]):
                return paths, f"--to {library}: your downloads folder {value} would be inside that library, so its songs would count as library songs."
    if not paths["log"] and paths["library"]:  # no settings yet: the app's own files go where its first-run screen would put them
        home = folders._app_folder(paths["library"])
        paths.update(log=os.path.join(home, "log.csv"), cache=os.path.join(home, "cache"), work=os.path.join(home, "work"),
                     decisions=os.path.join(home, "decisions.json"))
    return paths, ""


def main(dry_run=False, inbox=None, library=None):
    settings = webapp.app_paths()
    paths = settings
    if inbox or library:
        paths, wrong = with_folders(settings, inbox, library, dry_run)
        if wrong:
            sys.exit(wrong)
    run = Run(paths, dry_run)
    if dry_run:
        print("Preview only: nothing is being changed.\n")
    try:
        done = run.go()
    except Stop as ex:
        sys.exit(_no_token_in(str(ex)))
    if not done["added"] and not done["waiting"]:
        print("Nothing is waiting in your downloads.")
        return 0
    where = f" to {paths['library']}" if library else ""
    print(f"\n{'Would add' if dry_run else 'Added'} {done['added']} song{'' if done['added'] == 1 else 's'}{where}. {done['waiting']} waiting for you: open Pressling, then To check.")
    if library and done["added"] and not (settings["library"] and folders._same(paths["library"], settings["library"])):
        print("Pressling shows the library set in Settings, so these songs show there once you choose this folder as your library.")
    if inbox and done["waiting"] and not all(any(folders._same(f, s) for s in settings["inbox"] or []) for f in paths["inbox"]):
        print("Songs waiting in a folder that isn't one of your downloads folders in Settings show on To check once you add it there.")
    if done["strong"]:
        print(f"{done['strong']} of those {'has' if done['strong'] == 1 else 'have'} a strong audio match for you to confirm.")
    if done["said"]:
        print(done["said"])
    return 0
