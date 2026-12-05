#!/usr/bin/env python3
"""What a song is by its sound: AcoustID (acoustid.org), the open database of audio fingerprints that MusicBrainz Picard and beets use. A fingerprint of the
first two minutes of a file, made as AcoustID's own tool makes it, is looked up there, and AcoustID says which recordings on MusicBrainz sound like it.

Usage: pressling acoustid <file> [<file> ...]
Prints, as JSON, what AcoustID says each file is: the recordings it heard, most likely first, each with its MusicBrainz link, how sure the sound
is (score, 1 = the very same) and how many people linked that recording to this sound (sources). It's evidence, like a video: never a decision by itself.

Only the fingerprint and the file's length are sent, with Pressling's application key: never the file, its name or its tags. Answers are kept in the
cache folder, so a file is asked about once (one AcoustID didn't know is asked about again after a month). ACOUSTID_KEY, in the environment or as a line
in the .env file beside your settings, is used instead of Pressling's own key; set to off, it turns lookups by sound off, and so does
`acoustid = false` under [curate] in your settings.
"""
import hashlib
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from . import __version__, config, fpcompare, saving

API = "https://api.acoustid.org/v2/lookup"
APP_KEY = "4XKdcnVtDO"  # Pressling's own application key, from acoustid.org/new-application. An application's key says which program asks, not who: it's public, as AcoustID means it to be
KEY_SHAPE = re.compile(r"[A-Za-z0-9_-]{4,64}")
OFF_WORDS = ("", "off", "no", "none", "false", "0")  # what ACOUSTID_KEY can say to turn lookups by sound off (Windows drops a variable set to nothing)
SECONDS = 120  # what's fingerprinted: the first two minutes, as AcoustID's fpcalc does
META = "recordings releasegroups sources"  # each recording, the releases it's on, and how many people linked it to the sound
MIN_SCORE = 0.8  # how alike the sounds must be: the same recording from another rip or master is about 0.9 and up
GAP_S = 0.34  # AcoustID asks for at most 3 requests a second
ASK_AGAIN_S = 30 * 86400  # a sound AcoustID didn't know is asked about again after a month: people add to it every day
UA = f"Pressling/{__version__}"
NO_KEY, NO_FINGERPRINT = "there's no AcoustID key", "no fingerprint could be made of it"  # why a file wasn't asked about: nothing to do with AcoustID itself
_last = [0.0]
_lock = threading.Lock()


def _given():
    """(what ACOUSTID_KEY says, where it's set), or (None, "") when it isn't set anywhere."""
    if "ACOUSTID_KEY" in os.environ:
        return os.environ["ACOUSTID_KEY"].strip(), "the ACOUSTID_KEY environment variable"
    if sys.platform == "win32":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                return str(winreg.QueryValueEx(k, "ACOUSTID_KEY")[0]).strip(), "your ACOUSTID_KEY environment variable"
        except OSError:
            pass
    found = config.env_value("ACOUSTID_KEY")
    if found is not None:
        return found, f"the ACOUSTID_KEY line in {config.env_file()}"
    return None, ""


def _says_off(given):
    return given is not None and given.lower() in OFF_WORDS


def key():
    """The application key AcoustID is asked with: ACOUSTID_KEY when it's set, else Pressling's own. "" when there's none, or it says off."""
    given, _ = _given()
    k = APP_KEY if given is None else given
    return k if KEY_SHAPE.fullmatch(k or "") and not _says_off(k) else ""


def on():
    """Whether Curate asks AcoustID what songs are: once there's a key, unless your settings say no ([curate] acoustid = false)."""
    return config.get("curate", "acoustid", True) is not False and bool(key())


def state():
    """What `pressling doctor` says about lookups by sound."""
    if config.get("curate", "acoustid", True) is False:
        return "off in your settings ([curate] acoustid = false)"
    given, where = _given()
    if _says_off(given):
        return f"off ({where} says {given or 'nothing'})"
    if given is not None:
        return f"on, with {where}" if KEY_SHAPE.fullmatch(given) else f"off: {where} doesn't look like an AcoustID key"
    if APP_KEY:
        return f"on (it sends only a fingerprint of each song and its length; turn it off in Settings, or with acoustid = false under [curate] in {config.target_path()})"
    return (f"off: no key yet (optional). Register an application at https://acoustid.org/new-application, then put a line ACOUSTID_KEY=its_key "
            f"in {config.env_file()}")


def fingerprint(path, stopping=None):
    """The fingerprint AcoustID asks for: of the first two minutes, compressed and in base64, as its fpcalc makes it. "" if ffmpeg couldn't make one."""
    try:
        out = fpcompare.run_or_give_up(["ffmpeg", "-hide_banner", "-loglevel", "error", "-t", str(SECONDS), "-i", path, "-f", "chromaprint", "-fp_format", "base64", "-"],
                                       fpcompare.FINGERPRINT_TIMEOUT_S, stopping)[0]
    except (fpcompare.GaveUp, OSError):
        return ""
    fp = out.decode("ascii", "replace").strip()
    return fp if re.fullmatch(r"[A-Za-z0-9_-]+", fp) else ""


def _message(answer):
    """Why AcoustID gave no answer, in its own words when it said ("invalid API key")."""
    error = answer.get("error") if isinstance(answer, dict) else None
    if isinstance(error, dict):
        return str(error.get("message") or "AcoustID gave no answer")
    return str(error or "AcoustID gave no answer")


def ask(fp, secs, cache=None):
    """AcoustID's answer for a fingerprint of a file `secs` long, or {"error": why}. A good answer is kept in `cache`."""
    secs = int(round(secs or 0))
    kept = None
    if cache:
        kept = os.path.join(cache, hashlib.sha1(f"{secs}|{fp}".encode("ascii")).hexdigest() + ".json")
        try:
            with open(kept, encoding="utf-8") as f:
                answer = json.load(f)
            if isinstance(answer, dict) and answer.get("status") == "ok" and (answer.get("results") or time.time() - os.path.getmtime(kept) < ASK_AGAIN_S):
                return answer
        except (OSError, ValueError):  # nothing kept yet, or a file cut short
            pass
    body = urllib.parse.urlencode(dict(client=key(), clientversion=__version__, format="json", meta=META, duration=secs, fingerprint=fp)).encode("ascii")
    request = urllib.request.Request(API, data=body, headers={"User-Agent": UA, "Content-Type": "application/x-www-form-urlencoded"})  # sent in the body: a fingerprint is too long for an address
    with _lock:
        wait = GAP_S - (time.monotonic() - _last[0])
        if wait > 0:
            time.sleep(wait)
        try:
            with urllib.request.urlopen(request, timeout=30) as r:
                answer = json.load(r)
        except urllib.error.HTTPError as ex:  # it says why in the answer: "invalid API key"
            try:
                answer = json.load(ex)
            except (OSError, ValueError):
                answer = {"error": f"AcoustID answered with an error ({ex.code})"}
        except Exception as ex:  # noqa: BLE001  no network, a timeout, an answer cut short: not "AcoustID doesn't know it", so nothing is kept
            answer = {"error": f"AcoustID couldn't be reached ({type(ex).__name__})"}
        finally:
            _last[0] = time.monotonic()
    if not isinstance(answer, dict) or answer.get("status") != "ok":
        return {"error": _message(answer)}
    if kept:
        try:
            os.makedirs(cache, exist_ok=True)
            saving.write(kept, lambda f: json.dump(answer, f), encoding="utf-8")
        except OSError:  # an answer that can't be kept is only asked for again next time
            pass
    return answer


def _credit(artists):
    """A recording's artists as MusicBrainz credits them: "A feat. B"."""
    artists = [a for a in artists or [] if isinstance(a, dict) and a.get("name")]
    if any("joinphrase" in a for a in artists):
        return "".join(a["name"] + str(a.get("joinphrase") or "") for a in artists).strip()
    return " & ".join(a["name"] for a in artists)


def heard(answer, min_score=MIN_SCORE):
    """The recordings AcoustID says a sound is, most likely first: [{artist, title, secs, link, sources, score, releases}]. Only a sound it's sure is
    alike counts (`min_score`), and a recording it has no name for says nothing."""
    out, seen = [], set()
    for result in answer.get("results") or []:
        if not isinstance(result, dict) or not isinstance(result.get("score"), (int, float)) or result["score"] < min_score:
            continue
        score = result["score"]
        for rec in result.get("recordings") or []:
            if not isinstance(rec, dict) or not rec.get("title") or not re.fullmatch(r"[0-9a-f-]{36}", str(rec.get("id"))) or rec["id"] in seen:
                continue
            seen.add(rec["id"])
            releases = [g["title"] for g in rec.get("releasegroups") or [] if isinstance(g, dict) and g.get("title")]
            out.append(dict(artist=_credit(rec.get("artists")), title=str(rec["title"]), secs=rec.get("duration"), link=f"https://musicbrainz.org/recording/{rec['id']}",
                            sources=int(rec.get("sources") or 0), score=round(float(score), 2), releases=list(dict.fromkeys(releases))[:3]))
    out.sort(key=lambda h: (-h["score"], -h["sources"]))
    return out


def lookup(path, secs=None, cache=None, stopping=None):
    """What AcoustID says a file is: {"heard": [...]}, empty when it doesn't know the sound, or {"error": why} when it couldn't be asked."""
    if not key():
        return {"error": NO_KEY}
    if not secs:
        from . import samerec
        try:
            secs = samerec.duration(path)
        except ValueError:
            return {"error": NO_FINGERPRINT}
    fp = fingerprint(path, stopping)
    if not fp:
        return {"error": NO_FINGERPRINT}
    answer = ask(fp, secs, cache)
    return answer if "error" in answer else {"heard": heard(answer)}


def main(files, cache):
    if not key():
        sys.exit(f"AcoustID is {state()}")
    out = []
    for path in files:
        out.append(dict(file=os.path.basename(path), **lookup(path, None, cache)))
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0 if all("error" not in o for o in out) else 1
