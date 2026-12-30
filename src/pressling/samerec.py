#!/usr/bin/env python3
"""Decide whether two files are the same recording, even if one plays at a different speed or was
cut / faded early. Uses Chromaprint fingerprints (fpcompare) and chunk alignment (fpdrift).

Verdict "same" when either:
  - the whole-file bit error rate is < 0.2, or
  - >= 70% of 20 s chunks align (BER < 0.3) and the alignment moves in step (robust slope 0.97-1.03,
    or an edit: sections cut out, or put in another order),
    directly or after undoing the speed difference (up to 20% slow or 25% fast): like a turntable (tempo and pitch together),
    or the tempo alone (a copy sped up with its pitch kept).
Usage: pressling same <copy> <reference> [--tmp DIR]
The reference is a file, or a YouTube link: that's fetched for the comparison and deleted after it.
"""
import contextlib
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import threading
import time

from . import fpcompare as fp
from . import fpdrift
from .config import ytdlp_python

HERE = os.path.dirname(os.path.abspath(__file__))
# How far off a copy's speed can be and still be undone: up to 20% slow or 25% fast (a factor and its inverse). A turntable goes 8% either way,
# and an uploader can go further: an upload of Charanjit Singh's Raga Bhairavi, pitched down to its uploader's liking, plays 14.5% slow.
SLOWEST, FASTEST = 0.8, 1.25


def _probe(p, entry):
    return subprocess.run(["ffprobe", "-v", "quiet", "-select_streams", "a:0", "-show_entries", entry, "-of", "csv=p=0", p],
                          capture_output=True, text=True).stdout.strip()


def duration(p):
    """The file's length in seconds. ValueError when ffprobe can't give one, with ffprobe's reason."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")  # the reason names the file, in UTF-8
    try:
        return float(r.stdout)
    except ValueError:
        raise ValueError(f"no length for {os.path.basename(p)}: {r.stderr.strip()[-200:] or 'ffprobe said nothing'}") from None


RUN_SLACK_S = 1.5  # how far a chunk may be found from where the chunk before it says it should be


def _runs(rows):
    """The stretches of the copy found in one piece in the reference: matched chunks in a row whose places in the reference move on as far as
    the chunks do. Only stretches of two chunks or more count. A different track that shares a loop with the reference matches chunk after
    chunk at the one place in it, so it has none."""
    runs = []
    for before, row in zip([None, *rows], rows):
        if row["ber"] >= 0.3:
            continue
        if runs and runs[-1][-1] is before and abs((row["t_b"] - before["t_b"]) - (row["t_a"] - before["t_a"])) <= RUN_SLACK_S:
            runs[-1].append(row)
        else:
            runs.append([row])
    return [run for run in runs if len(run) >= 2]


def _aligned(rows, slope):
    good = [r for r in rows if r["ber"] < 0.3]
    frac = f"{len(good)}/{len(rows)}"
    if not rows or len(good) / len(rows) < 0.7:
        return False, frac
    if slope is not None and 0.97 <= slope <= 1.03:
        return True, frac
    # an edit (a section cut out): consecutive matched chunks advance in step, with forward jumps only
    steps = [(b["t_b"] - a["t_b"]) / (b["t_a"] - a["t_a"]) for a, b in zip(good, good[1:]) if b["t_a"] > a["t_a"]]
    in_step = sum(0.95 <= s <= 1.05 for s in steps)
    forward = all(s > 0 for s in steps)
    if steps and forward and in_step / len(steps) >= 0.7:
        return True, frac + " (edited)"
    # an edit that puts sections in another order, or a track that repeats itself, so a chunk is found in an earlier repeat (Samarkande's Daydream):
    # at least half of the copy is found in stretches of 40 s or more, and one of them is a minute or more and close
    runs = _runs(rows)
    if sum(map(len, runs)) * 2 >= len(rows) and any(len(run) >= 3 and statistics.median(r["ber"] for r in run) <= 0.2 for run in runs):
        return True, frac + " (edited, in pieces)"
    return False, frac + " (edited)"


def _undo_speed(copy, factor, how, out):
    """The copy played `factor` times slower: like a turntable (tempo and pitch together), or the tempo alone (a copy sped up with its pitch kept)."""
    if how == "turntable":
        sr = int(_probe(copy, "stream=sample_rate"))
        change = f"asetrate={round(sr / factor)},aresample={sr}"
    else:
        change = f"atempo={1 / factor:.6f}"  # factor is between SLOWEST and FASTEST, inside what one atempo can do (0.5 to 100)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", copy, "-af", change, out], check=True)
    return out


def same_recording(copy, ref, tmp):
    a, b = fp.fingerprint(copy), fp.fingerprint(ref)
    ber, off, n = fp.compare(a, b)
    info = {"ber": round(ber, 3)}
    if ber < 0.2:
        return True, {**info, "how": "fingerprints match"}
    rows, slope = fpdrift.analyse(a, b)
    ok, frac = _aligned(rows, slope)
    info.update({"chunks": frac, "slope": round(slope, 3) if slope else None})
    if ok:
        return True, {**info, "how": "chunks align (copy cut or faded)"}
    # speed difference: estimate it from how fast matched chunks advance (robust to cuts), else from the
    # length ratio; then undo it on the copy, turntable-style, else the tempo alone, and try again. Pieces are found as they are only while
    # the speed is near (a copy 14.5% slow is 2.7 semitones down too, and none of its pieces is found), so further off the length says it
    good = [r for r in rows if r["ber"] < 0.3]
    steps = sorted((b["t_b"] - a["t_b"]) / (b["t_a"] - a["t_a"]) for a, b in zip(good, good[1:])
                   if b["t_a"] > a["t_a"] and 0.88 < (b["t_b"] - a["t_b"]) / (b["t_a"] - a["t_a"]) < 1.12)
    factor = steps[len(steps) // 2] if len(steps) >= 3 else duration(ref) / duration(copy)
    if SLOWEST < factor < FASTEST and abs(factor - 1) > 0.004:
        os.makedirs(tmp, exist_ok=True)
        info["speed_factor"] = round(factor, 4)
        plays = f"your copy plays {abs(factor - 1) * 100:.1f}% {'fast' if factor > 1 else 'slow'}"
        for how, said, prefix in (("turntable", plays, "adjusted"), ("tempo", plays + " with its pitch kept", "tempo_adjusted")):
            rows2, slope2 = fpdrift.analyse(fp.fingerprint(_undo_speed(copy, factor, how, os.path.join(tmp, "speed_adjusted.wav"))), b)
            ok2, frac2 = _aligned(rows2, slope2)
            info.update({f"{prefix}_chunks": frac2, f"{prefix}_slope": round(slope2, 3) if slope2 else None})
            if ok2:
                return True, {**info, "how": f"same recording; {said}"}
    return False, {**info, "how": "no match"}


def hf_db(p):
    """Mean level above 16 kHz (dB): low values mean a low-quality source with the top end cut off."""
    out = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", p, "-af", "highpass=f=16000,volumedetect",
                          "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr  # ffmpeg prints the song's tags too, in UTF-8: read as Windows text, a Cyrillic title lost the whole answer
    for line in out.splitlines():
        if "mean_volume" in line:
            return float(line.split("mean_volume:")[1].split("dB")[0])
    return None


# Audio from the web is only ever fetched to compare it with a file you have. It doesn't outlive the comparison.

@contextlib.contextmanager
def scratch(parent):
    """A new, empty folder for fetched audio. It and everything in it are gone afterwards, whatever happened."""
    os.makedirs(parent, exist_ok=True)
    folder = tempfile.mkdtemp(prefix="comparing_", dir=parent)
    try:
        yield folder
    finally:
        shutil.rmtree(folder, ignore_errors=True)
        if os.path.exists(folder):
            print(f"Couldn't delete {folder}: please remove it by hand.", file=sys.stderr)


# YouTube refuses a download now and then, and gives the same one moments later: Nico's Anouk was refused twice in 20 s and came 15 s after that. yt-dlp tries
# again by itself after a site's own errors and a lost connection, but not after this one. (A sign-in, age or bot check is no refusal of this kind: it isn't asked again.)
REFUSED = re.compile(r"\b403\b")  # "HTTP Error 403: Forbidden"
WAITS_S = (5, 15, 30)  # before each further try


def tries(stopping=None):
    """The tries a refused download gets, numbered: the first at once, then one after each of WAITS_S. Setting `stopping` ends the wait and the tries."""
    yield 1
    stopping = stopping or threading.Event()
    for n, wait in enumerate(WAITS_S, 2):
        until = time.monotonic() + wait
        while (left := until - time.monotonic()) > 0:
            if stopping.wait(min(left, fp.CHECK_EVERY_S)):  # in short steps: on Windows, Ctrl+C has to wait for one to end
                return
        yield n


def fetch_audio(video_id, folder, timeout=None, stopping=None):
    """A video's audio, into a scratch() folder (with the yt-dlp interpreter from the config), asked for again when it's refused (tries). A try past `timeout` is
    given up on, and so is everything once `stopping` is set."""
    for _ in tries(stopping):
        got = _fetch_audio(video_id, folder, timeout, stopping)
        if not REFUSED.search(got.get("error") or ""):
            break
    return got


def _fetch_audio(video_id, folder, timeout, stopping):
    try:
        out, err = fp.run_or_give_up([ytdlp_python(), "-I", os.path.join(HERE, "ytdlp_helper.py"), "audio", video_id, folder], timeout, stopping, text=True, encoding="utf-8", errors="replace")
    except fp.GaveUp as ex:
        return {"error": str(ex)}
    except OSError as ex:
        return {"error": str(ex)[:300]}
    try:
        return json.loads(out.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"error": (err or "no output")[-300:]}


@contextlib.contextmanager
def local(reference, parent):
    """The reference as a file to compare with. A YouTube link is fetched for the comparison and deleted after it."""
    if not re.match(r"https?://", reference):
        yield reference
        return
    video = re.search(r"(?:v=|youtu\.be/)([A-Za-z0-9_-]{11})", reference)
    if not video:
        sys.exit(f"Only YouTube links can be compared: {reference}")
    with scratch(parent) as folder:
        info = fetch_audio(video[1], folder)
        if info.get("error") or not os.path.exists(info.get("file", "")):
            sys.exit(f"Couldn't fetch {reference}: {info.get('error', 'no file came back')}")
        yield info["file"]


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    same, details = same_recording(argv[0], argv[1], argv[2])
    print(json.dumps({"same": same, **details}))


if __name__ == "__main__":
    main()
