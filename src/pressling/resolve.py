#!/usr/bin/env python3
"""Resolve inbox items against Discogs and decide every tag automatically (see RULES.md).

Usage: pressling resolve <items.json> <out.json>
Status per item: ready | review | notfound | dup
"""
import csv
import difflib
import json
import os
import re
import sys
import unicodedata

from . import config, tagwriter
from . import discogs as d
from .keys import norm, plain as name_key, unmastered, words  # (name_key: for artist_spellings, as bring looks them up)

PARENTS = {
    "Trance": {"Hard Trance", "Goa Trance", "Psy-Trance", "Progressive Trance", "Tech Trance"},
    "Techno": {"Hard Techno", "Dub Techno", "Minimal Techno", "Acid Techno", "Detroit Techno"},
    "House": {"Deep House", "Acid House", "Tech House", "Hard House", "Progressive House", "Euro House",
              "Garage House", "Italo House", "Hip-House", "Ghetto House", "Chicago House"},
    "Hardcore": {"Gabber", "Happy Hardcore", "Speedcore", "Breakcore", "Terrorcore", "Frenchcore", "J-Core",
                 "UK Hardcore", "Makina"},
}
ORIGINAL_WORDS = {"original", "originalmix", "originalversion", "original12", "originalclubmix", "mainmix"}


def plain(s):
    """Like norm, but every letter counts, the Latin ones that norm leaves out too: "Mø" is mø here."""
    s = unicodedata.normalize("NFKD", s or "")
    return re.sub(r"[\W_]", "", "".join(c for c in s if not unicodedata.combining(c)).lower())


def _no_notes(s):
    return re.sub(r"\s*[\(\[][^\)\]]*[\)\]]", "", s or "")


def _either_way(title):
    """A title, and each half of one Discogs gives in two alphabets: "Cyclick = サイクリック". "Love = Pain" is one title, and so is "Cry ツ = Smile":
    one half has to be in Latin letters and the other to have none, whatever notes come after them."""
    halves = (title or "").split(" = ")
    if len(halves) > 1:  # (it can be given in three: "Song = 歌 = Песня")
        keys = [norm(_no_notes(h)) for h in halves]
        latin, others = [k for k in keys if k.isascii()], [k for k in keys if not k.isascii()]
        if len(latin) == 1 and latin[0] and others and not any("a" <= c <= "z" for k in others for c in k):
            return [title, *halves]
    return [title]


def _untitled(title):
    """Is this the name of a track with no name? Discogs may give the word in two alphabets too: "Untitled = 無題"."""
    return norm(one_script(title or "", all_latin_too=False)) == "untitled"


def same_title(track_title, searched):
    """Is this track the song searched for, whatever its mix? 東京 and 大阪 are not the same title."""
    want = d.base_title(searched)
    if want:
        return any(d.base_title(t) == want or want == norm(t) for t in _either_way(track_title))
    return bool(plain(_no_notes(searched))) and plain(_no_notes(track_title)) == plain(_no_notes(searched))


def tokens(s):
    return {t for t in words(s) if (len(t) > 1 or not t.isascii()) and t not in {"dj", "the", "and", "feat", "vs", "mc"}}  # one letter says nothing, but 花 is a whole name


def secs(dur):
    return d.dur_to_sec(dur)


def year_of(r):
    y = str(r.get("year") or "")
    return int(y) if y.isdigit() and int(y) > 0 else 9999


def artist_ok(parsed, discogs_text):
    a, b = norm(parsed), norm(discogs_text)
    if not a or not b:
        return False
    if b == "various":  # nobody in particular: that "Io" or "Ari" is inside the word says nothing about whose track it is
        return a == b
    if a in b or b in a:
        return True
    ta, tb = tokens(parsed), tokens(discogs_text)
    return bool(ta) and len(ta & tb) / len(ta) >= 0.5


def result_artist(r):
    t = r.get("title") or ""
    return re.sub(r"\*", "", t.split(" - ")[0]) if " - " in t else ""


def artists_text(arts):
    return " ".join(f"{a.get('name', '')} {a.get('anv', '')}" for a in arts or [])


NAMES = re.compile(r"\s*(?:&|,|(?<=\s)/(?=\s)|\+|;|\band\b|(?-i:\bx\b)|\bvs\.?(?=\s)|\bversus\b|\bfeat\.?(?=\s)|(?<!\d )\bft\.?(?=\s)|\bfeaturing\b)\s*", re.I)  # (as unify_joiners: only a small x, "DJ X" is one name; "AC/DC" is one; and "10 Ft. Ganja Plant")


LOOKALIKE = str.maketrans({"ᴉ": "i", "ı": "i", "ɐ": "a", "ǝ": "e", "ɹ": "r", "ʇ": "t", "ʎ": "y", "ɯ": "m", "ɔ": "c", "ɟ": "f", "ɥ": "h", "ʞ": "k", "ʍ": "w",
                           "ʌ": "v", "ᴀ": "a", "ʙ": "b", "ᴄ": "c", "ᴅ": "d", "ᴇ": "e", "ꜰ": "f", "ɢ": "g", "ʜ": "h", "ɪ": "i", "ᴊ": "j", "ᴋ": "k", "ʟ": "l", "ᴍ": "m",
                           "ɴ": "n", "ᴏ": "o", "ᴘ": "p", "ʀ": "r", "ꜱ": "s", "ᴛ": "t", "ᴜ": "u", "ᴠ": "v", "ᴡ": "w", "ʏ": "y", "ᴢ": "z"})  # turned letters and small capitals
MARKS = re.compile(r"[™®©℗]")
SPOKEN = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve"]


def _as_said(name):
    """A name as it's said, for telling whether a file names it: a number as its word ("3 Drives On A Vinyl" is Three Drives On A Vinyl), and no ™."""
    return plain(re.sub(r"(?<!\w)(\d{1,2})(?!\w)", lambda m: SPOKEN[int(m[1])] if int(m[1]) < len(SPOKEN) else m[1], MARKS.sub("", name or "")))


NICKNAME = re.compile(r'\s+["“”„][^"“”„]+["“”]\s+')  # 'Damian "Jr. Gong" Marley': a nickname in quotes inside a name


NUMBERED = re.compile(r"\s+(?:[IVX]{1,4}|[ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩⅪⅫ]|\d{1,2})$")  # "Acidphase III", "Brain 6": the record's number after the artist's name


def _typed_alike(anv, name):
    """Are these the same letters, written with lookalikes ("Cosmᴉc Gate"), other small letters, a ™, an ® for an R ("Spect-®" is Spect-R), or an & for a +
    ("A&E Dept" is A+E Dept, as you chose for The Rabbit's Name Was...: one act, one name)?"""
    def look(s):
        return re.sub(r"\s*[&+]\s*", "+", MARKS.sub("", s).casefold().translate(LOOKALIKE))
    return look(anv) == look(name) or look(anv.replace("®", "R")) == look(name)


def printed(a, named=""):
    """How a record prints an artist's name (Discogs' "ANV"), else their name: credits are as printed ("DJ Mangoo", "Maskara Onda", "3 Drives On A Vinyl" for
    Three Drives). The name itself when the print only writes it another way ("Cosmᴉc Gate", "Kamasutra™", "Spect-®", "A&E Dept"; a name in capitals stays as printed:
    "REXANTHONY"), and when it gives only the name's first word or adds the record's number to it, while `named`, the artists the file credits, gives the
    name: "Armin" is Armin van Buuren, as you chose for Communication, and "Acidphase III" is Acidphase. A file that names them as printed keeps the print
    ("Nail", Nail Tolliday's; "Brain 6"). A nickname in quotes the print adds goes: Damian "Jr. Gong" Marley is Damian Marley, as you chose."""
    name, anv = d.clean_name(a.get("name")), d.clean_name(a.get("anv"))
    if not anv or not name or anv == name:
        return anv or name
    if (_typed_alike(anv, name) and not anv.isupper()) or NICKNAME.sub(" ", anv) == name:
        return name
    said = {_as_said(n) for n in NAMES.split(named or "") if n and n.strip()}
    shorter = len(name.split()) > 1 and anv == name.split()[0]
    numbered = bool(NUMBERED.search(anv)) and NUMBERED.sub("", anv) == name
    if (shorter or numbered) and _as_said(name) in said and _as_said(anv) not in said:
        return name
    return anv


def credit(arts, way="printed", named=""):
    """The artists credited, whatever the file calls them: each as the record prints the name (Discogs' "ANV", as `printed` reads it, with `named` the artists
    the file credits); with `way` "anv", the ANV just as it is (how Pressling credited a song before 0.1.37); with "names", by their names on Discogs ("3 Drives
    On A Vinyl" is printed for Three Drives)."""
    names = []
    for a in arts or []:
        n = printed(a, named) if way == "printed" else d.clean_name(a.get("anv") or a.get("name")) if way == "anv" else d.clean_name(a.get("name") or a.get("anv"))
        if n and n not in names:
            names.append(n)
    return unify_joiners(config.rule("artist_joiner").join(names))


def unify_joiners(artist):
    """'A And B', 'A + B', 'A / B', 'A vs. B', 'A feat. B' and 'A x B' (one Discogs name for a duo) use the configured joiner too.
    Only a small x joins two names: the big one in "Mr. X & Mr. Y" or "Planet X Crew" is part of a name. A slash joins names with spaces round it ("AC/DC" is one).
    "Ft." after a number is feet, not featuring: 10 Ft. Ganja Plant is one act."""
    if config.rule("and_to_joiner"):
        artist = re.sub(r"\s+(?:And|\+|x|/|(?i:vs\.?|versus|feat\.?|(?<!\d )ft\.?|featuring))\s+", config.rule("artist_joiner"), artist or "")
    return artist


def paren(title):
    m = re.search(r"\(([^()]*)\)\s*$", title or "")
    return m.group(1) if m else ""


def _at_word_start(squashed, text):
    """Is this in the text once spaces are gone, starting where one of its words starts? "bmix" is inside "clubmix", but "B Mix" isn't "Club Mix"."""
    said, at, starts = words(text), 0, []
    for word in said:
        starts.append(at)
        at += len(word)
    joined = "".join(said)
    return any(joined.startswith(squashed, start) for start in starts)


def one_version(tracks):
    """Several of a record's tracks that are one version listed again, as when a record prints its mixes on both sides or on both its discs (Tokyo Ghetto
    Pussy's I Kiss Your Lips has its five mixes on A and again on B): the same title, at the same length where it says. The first of them, else None."""
    lengths = [secs(t["dur"]) for t in tracks if secs(t["dur"])]
    if len(tracks) > 1 and len({plain(t["title"]) for t in tracks}) == 1 and (not lengths or max(lengths) - min(lengths) <= SAME_LENGTH_S):
        return tracks[0]
    return None


def names_the_mix(mix, discogs_title):
    """Does the track's title give exactly this mix (and an original mix, as no mix at all)? mix_matches has looser ways, which come second:
    "Original Vocal Radio Edit" is loosely an "Original Vocal Radio Remix" too."""
    p, m = norm(paren(discogs_title)), norm(mix)
    return bool(m) and (p == m or (m in ORIGINAL_WORDS and (p == "" or p in ORIGINAL_WORDS)))


def mix_matches(mix, discogs_title):
    """Does the version named in the filename match this Discogs track title?"""
    text = paren(discogs_title)
    p, m = norm(text), norm(mix)
    if not m:
        return False
    if not (m.isascii() and p.isascii()):  # the loose ways of matching below only know Latin letters and words. In another alphabet a mix has to be called the same
        return m == p
    if m in ORIGINAL_WORDS and (p == "" or "original" in p):
        return True
    for w in ("remix", "mix", "version", "edit", "the"):
        m2 = m.replace(w, "")
        if len(m2) >= 3 and not m2.isdigit() and _at_word_start(m2, text):  # one or two letters left over would match almost anything, and so would a number by itself: "303 Mix" is not "303 Dub"
            return True
    generic = {"remix", "mix", "edit", "version", "dub", "vocal", "instrumental", "radioedit", "rmx"}
    return _at_word_start(m, text) or bool(p and p not in generic and _at_word_start(p, mix))


SINGLE_WORDS = ("Single", "Maxi-Single")  # what Discogs calls a single (album_for)
BY_ITS_TRACKS = "EP by its tracks"  # put among what a pressing says when it says nothing of what it is, and its tracks make it an EP (counted_by_tracks)


def _songs(rel):
    """A pressing's tracks, and the songs they are (untitled sides are different tracks, not mixes of one song)."""
    real = [t for t in rel.get("tracklist") or [] if (t.get("type") in (None, "track"))]
    return real, {d.base_title(t["title"]) + (t.get("pos") or "" if _untitled(t["title"]) else "") for t in real}


def of_several_artists(rel):
    """Is a record one of several artists' songs: by Various, or with most of its tracks credited to two or more others than whom it's by?"""
    whose = {plain(d.clean_name(a.get("name"))) for a in rel.get("artists") or []} - {""}
    if whose == {"various"}:
        return True
    real = [t for t in rel.get("tracklist") or [] if t.get("type") in (None, "track")]
    others = [names - whose for names in ({plain(d.clean_name(a.get("name"))) for a in t.get("artists") or []} - {""} for t in real)]
    return 2 * sum(1 for o in others if o) >= len(real) > 0 and len(set().union(*others)) >= 2


def album_for(rel, others=()):
    """The album a record gives its songs, and why. `others`: what the record's other pressings say they are, each as Discogs' words for it (["File", "FLAC", "EP"]).
    When more of its pressings say EP or album than say single, it's one: Eli Brown's Believe has three tracks, and only its FLAC says EP; Party Animals' Have
    You Ever Been Mellow? is a single on six pressings and an EP on one. Against a pressing read that says single, one that says nothing counts as what its
    tracks make it (counted_by_tracks): Acidphase's Innocence is an EP, two 12"s of four songs that say nothing against a CD that says Maxi-Single.
    Otherwise the pressing read decides, and with nothing said there, the count of tracks (a 12" of four songs is an EP, whatever its CD calls itself).
    A DJ's mix of several artists' songs is a compilation however many tracks it has, though Discogs may only say Mixed: Tano*C Extra, three mix CDs of
    75 songs, isn't an EP. A song on one may be cut where the mix moves on (curate.dj_mix)."""
    descs = [x for f in rel["formats"] for x in (f.get("desc") or [])]
    said = [descs, *(words or [] for words in others)]
    singles = sum(1 for words in said if any(x in words for x in SINGLE_WORDS))  # (one that says both is a single: Discogs' Single always came first)
    eps = sum(1 for words in said if any(x in words for x in (*ALBUM_WORDS, BY_ITS_TRACKS)) and not any(x in words for x in SINGLE_WORDS))
    real, distinct = _songs(rel)
    if any(x in descs for x in SINGLE_WORDS) and eps <= singles:
        album, why = "", "Discogs says single"
    elif "Mixed" in descs and "Compilation" not in descs and of_several_artists(rel):
        album, why = rel["title"], "Discogs says Mixed, a DJ's mix of several artists: a Compilation"
    elif any(x in descs for x in (*ALBUM_WORDS, "Compilation")):  # a compilation says so first, however else it's described ("MP3, Album, Compilation")
        album, why = rel["title"], "Discogs says " + ("Compilation" if "Compilation" in descs else next(x for x in descs if x in ALBUM_WORDS))
    elif eps > singles:
        word = next((x for words in said for x in words if x in ALBUM_WORDS), "")
        album, why = rel["title"], (("most of its pressings say " if singles else "another pressing says ") + word if word
                                    else "most of its pressings are EPs by their tracks" if singles else "another pressing is an EP by its tracks")
    elif len(distinct) <= 1 or len(real) <= 3:
        album, why = "", f"{len(real)}-track single"
    else:
        album, why = rel["title"], f"{len(real)} tracks, so EP"
    if not album and config.rule("album_for_singles") and "single" in why:
        album, why = rel["title"], why + " (album_for_singles is on)"
    if _untitled(album):
        album, why = "", "record is untitled"
    parts = [d.base_title(p) for p in album.split(" / ")] if " / " in album else []
    if parts and all(p in distinct for p in parts):
        album, why = "", "record is just named after its tracks"
    return one_script(album), why


def one_script(s, all_latin_too=True):
    """Discogs writes translated titles as 'A = B' ('Cyclick = サイクリック', '危ないベースライン = Bassline Crisis'):
    keep the Latin-script part, else the first part. With all_latin_too off, 'Love = Pain' stays whole: it may just be the title.
    Either way without the space a title can end in on Discogs ("Ibun Denshou A La Carte ")."""
    if " = " not in (s or ""):
        return s.strip() if s else s
    parts = [p.strip() for p in s.split(" = ") if p.strip()]
    latin = [p for p in parts if sum(c.isascii() and c.isalpha() for c in p) >= 0.5 * sum(c.isalpha() for c in p)]
    if not all_latin_too and len(latin) == len(parts):
        return s.strip()
    return (latin or parts)[0]


def clean_title(title, pos, artist):
    """Move '(feat. X)' into the artist, use '&' inside remix credits, number untitled sides."""
    title = one_script(title, all_latin_too=False).strip()  # Discogs titles sometimes end in a stray space
    m = re.search(r"\s*\((?:feat\.?|ft\.?|featuring)\s+([^()]+)\)", title, re.I)
    if m:
        artist = f"{artist}{config.rule('artist_joiner')}{m.group(1).strip()}"
        title = (title[: m.start()] + title[m.end():]).strip()
    title = re.sub(r"\(([^()]*)\)", lambda mm: "(" + re.sub(r"\s+(?:vs\.?|versus|feat\.?|ft\.?|featuring)\s+", config.rule("artist_joiner"), mm.group(1), flags=re.I) + ")", title)
    if norm(title) == "untitled" and pos:
        title = f"Untitled ({pos})"
    return title, artist


STRAY = 8  # a kind of a style that fewer than one in this many of the pressings saying that style also say is a stray, and doesn't take its place: Darude's Feel
# The Beat is Trance on 29 pressings, Hard Trance on 3 and Progressive Trance on 2; Rank 1's Breathing, Progressive Trance on 2 of its 16 Trance ones, is that
NOBODY = {norm(n) for n in ("Unknown Artist", "Various", "No Artist")}  # Discogs's names for no one in particular (artist_sites.NOT_ARTISTS)


def nobody(artist):
    """Is this Discogs's name for no one in particular: Unknown Artist (an anonymous record), Various (a compilation) or No Artist? The genre one such song
    has in your library says nothing about the next: Blue Man Records' Mobular, a white label of 1996 whose record lists Abstract, Techno, Minimal and Acid
    alike, went in as Acid with no question, because another anonymous record of yours is Acid."""
    return norm(artist or "") in NOBODY


def remember(history, artist, genre):
    """Keep the genre a song has as its artist's (history: {artist: genre}), for the next song of theirs. Nobody in particular has none."""
    if not nobody(artist):
        history.setdefault(norm(artist), genre)


def pick_genre(group_results, rel, artist, history, preferred=None):
    """The genre by your rules (RULES.md): your existing genre if Discogs lists it, the one your library gives the artist if it's among them, else what most
    pressings say, a kind of a style before the style itself (Hard Trance before Trance). Returns (genre, every style it could be, best first, toss-up?, why,
    the styles tied for first in a toss-up).
    A kind of a style counts every pressing of its family: a record that's Trance on 16 pressings and Progressive Trance on 8 is Progressive Trance, ahead of
    the Breakbeat 6 pressings say. A kind of a style only a stray pressing or two say (STRAY) doesn't take its place: Darude's Feel The Beat is Trance on 29 of
    its 34 pressings, and Hard Trance on 3 (UK Garage on 3 too), and it's Trance. It's still among the styles it could be, for your rules to pick.
    A record of nobody in particular (Unknown Artist, Various) has no genre of its artist's to go by: its tie is a toss-up."""
    listed = [set(r.get("style") or []) for r in group_results]
    votes, order = {}, []
    for styles in listed:
        for s in styles:
            votes[s] = votes.get(s, 0) + 1
    for s in rel.get("styles") or []:
        if s not in order:
            order.append(s)
        votes.setdefault(s, 1)
    cands, family_says = set(votes), {}
    for parent, kids in PARENTS.items():
        here = cands & kids
        if not here and parent not in cands:
            continue
        said = max(1, sum(1 for styles in listed if styles & ({parent} | kids)))  # the pressings that say any style of the family
        strong = {k for k in here if votes[k] * STRAY >= votes.get(parent, 0)}
        if strong:
            cands.discard(parent)
        for s in strong | ({parent} & cands):
            family_says[s] = said
    if not cands:
        return None, [], False, "no style on Discogs", []
    score = lambda s: (family_says.get(s, votes[s]), votes[s])  # noqa: E731  (the family's pressings, then its own)
    options = sorted(cands, key=lambda s: (-score(s)[0], -score(s)[1], order.index(s) if s in order else 99))
    if config.rule("prefer_existing_genre"):
        for p in preferred or []:
            if p and p in cands:
                return p, options, False, "kept your existing genre", []
    prev = None if nobody(artist) else history.get(norm(artist))
    if prev in cands:
        return prev, options, False, f"same as your other {artist} track", []
    top = [s for s in options if score(s) == score(options[0])]
    if len(top) == 1:
        return top[0], options, False, "most pressings agree" if len(options) > 1 else "only style", []
    if config.rule("prefer_existing_genre"):  # a tie goes to the style closest to your genre: its parent, else its one tied sibling
        for p in preferred or []:
            kids = [s for s in top if s in PARENTS.get(p, ())]  # your genre is a parent (Trance): its one tied child
            if len(kids) == 1:
                return kids[0], options, False, f"tie settled by your genre ({kids[0]} is a kind of {p})", []
            parent = next((par for par, kids in PARENTS.items() if p in kids), None)
            if not parent:
                continue
            if parent in top:
                return parent, options, False, f"tie settled by your genre ({parent} is the parent of {p})", []
            sibs = [s for s in top if s in PARENTS[parent]]
            if len(sibs) == 1:
                return sibs[0], options, False, f"tie settled by your genre ({sibs[0]} is in the same family as {p})", []
    return top[0], options, True, "toss-up", top


FEATURING = re.compile(r"feat\.?|featuring|ft\.?", re.I)
REMIXED = re.compile(r"re-?mix|\brmx\b|re-?work|bootleg|re-?fix|re-?edit|remake|\bvip\b", re.I)


def _roles(person):
    """What someone did on a track, each without its details: "Featuring, Drums [Uncredited]" is featuring and drums."""
    return [re.sub(r"\[[^\]]*\]", "", role).strip().casefold() for role in (person.get("role") or "").split(",")]


def featured(track):
    """Whom a track features by its own credits: Discogs may list them only among the people on it ("Tab K, Featuring, Vocals" on Chris Liberator & Sam DFL's
    Wall Of Acid), not in its artists."""
    return [dict(name=p.get("name") or "", anv=p.get("anv") or "", join="", id=None) for p in track.get("extra") or [] if "featuring" in _roles(p)]


def remixed(track):
    """Is this track a remix: someone credited for remixing it, or a title that says so ("Acid Space (Mindflux Remix)")?"""
    return any("remix" in role for p in track.get("extra") or [] for role in _roles(p)) or bool(REMIXED.search(" ".join(re.findall(r"\(([^()]*)\)", track.get("title") or ""))))


def track_credit(track, rel, named, guests=True):
    """Who a track on a record is by: its own credit, else the record's, and whoever its own credits say it features (unless `guests` is False). A record
    credited "A Feat. B" is named after the song B is on: another song on it, with no credit of its own, is A's, unless the file names B too ("Follow Me!", on
    Jam & Spoon Feat. Plavka's Right In The Night, is Jam & Spoon's)."""
    arts = track["artists"] or rel["artists"]
    cut = next((i for i, a in enumerate(arts) if FEATURING.fullmatch((a.get("join") or "").strip())), None)
    if not track["artists"] and cut is not None and d.base_title(track["title"]) != d.base_title(rel["title"]) and not any(tokens(a.get("anv") or a.get("name")) <= tokens(named or "") for a in arts[cut + 1:]):
        arts = arts[:cut + 1]
    have = {plain(d.clean_name(n)) for a in arts for n in (a.get("name"), a.get("anv")) if n}
    return arts + [p for p in (featured(track) if guests else []) if plain(p["name"]) not in have and plain(p["anv"] or p["name"]) not in have]


def option(t, rel, it):
    """One version on the record, named the way it would be written, for someone to choose by ear."""
    base = credit(track_credit(t, rel, it.get("artist")), named=it.get("artist")) if (t["artists"] or rel["artists"]) else it.get("artist", "")
    if norm(base) == "various":
        base = credit(t["artists"], named=it.get("artist")) if t["artists"] else it.get("artist", "")
    title, artist = clean_title(t["title"], t.get("pos"), base)
    length = secs(t["dur"])
    return {"pos": t.get("pos") or "", "artist": artist, "title": title, "dur": t["dur"] or "", "gap": round(it["secs"] - length) if length and it["secs"] else None,
            "remix": remixed(t)}


SPECIAL = ("Promo", "White Label", "Test Pressing", "Mispress", "Misprint", "Unofficial Release", "Sampler", "Advance", "Acetate")  # (an acetate is a one-off cut
# for a DJ or a check, like a test pressing: Chicane's Saltwater has one of 1999 credited to Chicane alone, and the record is Chicane Featuring Maire Brennan's)
VIDEO_OR_DATA = ("CD-ROM", "DVD", "DVD-Video", "VHS", "Blu-ray")  # a pressing in only these isn't a record of the song: U96's Club Bizarre Interactive CD-Rom
SOUND = ("CD", "CDr", "Vinyl", "File", "Cassette", "SACD", "Minidisc", "DAT", "Flexi-disc", "Shellac", "Acetate", "Lathe Cut", "Reel-To-Reel", "8-Track Cartridge", "Hybrid")


RECORD_KIND = ("Album", "Single", "Maxi-Single", "EP", "LP", "Mini-Album", "Compilation", '12"', '10"', '7"')


def special_version(v):
    """Is this entry of a master's list of its pressings a promo, a test pressing or the like? The list names an acetate only among its major formats."""
    return any(x in str(v.get("format") or "") or x in (v.get("major_formats") or []) for x in SPECIAL)


def regular(r):
    """Is this search result a regular pressing of a record, not a promo, a sampler, a test pressing, a bootleg or the like, nor a video or a CD-ROM? A CD-ROM
    is a CD too: a disc that's nothing else isn't a record of the song (U96's Club Bizarre Interactive CD-Rom, "CD, CD-ROM"), an album with one is."""
    formats = r.get("format") or []
    if any(x in formats for x in SPECIAL):
        return False
    return not any(x in formats for x in VIDEO_OR_DATA) or (any(x in formats for x in SOUND) and any(x in formats for x in RECORD_KIND))


REISSUED = ("Reissue", "Repress", "Remastered")


def first_year(key, rs, ask=False):
    """The year a record first came out, by the pressings the search found of it, and by its master's when those are only reissues or have no year (or when
    `ask`): Steely Dan's Can't Buy A Thrill of 1972 came back from a search with no year, and Kanye West's The College Dropout of 2004 as a reissue of 2022.
    A master's year can be later than its first pressing, so the earlier of the two."""
    found = min(year_of(r) for r in rs)
    if isinstance(key, int) and (ask or all(year_of(r) == 9999 or any(x in (r.get("format") or []) for x in REISSUED) for r in rs)):
        return min(found, year_of(d.get(f"/masters/{key}") or {}))
    return found


def records_in_order(groups, title="", years=None):
    """The records the search found, the one most likely the song's own first: records with a regular pressing before those with none (Armin van Buuren's
    album Imagine before the promo sampler Imagine (Sampler 2), the album Club Bizarre of 1995 before U96's interactive CD-ROM of 1994; a record the search
    found only a promo of has one if its master lists one: Shaft Punk's Squatt Rock of 1998, found as its promo, before the remix single of 2002), the earliest
    first, and of one year, the one named after the song `title` (Phenomania's single Jayjo before their 12" He Chilled Out), then the one with the most regular
    pressings (E-Rotic's album Missing You before the Japanese single Gimme Gimme Gimme, where In The Heat Of The Night is a bonus). `years`: each record's
    first_year, where that's known."""
    years = years or {}

    def has_regular(key, rs):
        return any(regular(r) for r in rs) or (isinstance(key, int) and any(regular(dict(format=_version_formats(v))) for v in _versions_of(key)))
    return sorted(groups.items(), key=lambda kv: (not has_regular(*kv), years.get(kv[0]) or min(year_of(r) for r in kv[1]), not named_after(kv[1], title), -sum(regular(r) for r in kv[1])))


def named_after(rs, title):
    """Is one of these search results a record named after the song (give or take an "EP" or a note in brackets: "Xpander EP" is Sasha's Xpander's)?"""
    want = _without_ep(_no_notes(title))
    return bool(want) and any(_without_ep(_no_notes((r.get("title") or "").split(" - ", 1)[-1])) == want for r in rs)


def several(artist):
    """The artists a file credits, when it credits more than one; else []."""
    names = [n for n in NAMES.split(artist or "") if tokens(n)]
    return names if len(names) > 1 else []


def credits_all(names, r):
    """Does this search result credit every one of these artists, as artist_ok reads a name ("Taucher x Torsten Stenzel x York - Atlantis" credits Taucher,
    Torsten Stenzel and York; "Chicane Featuring Maire Brennan - Saltwater" Chicane and Moya Brennan, another name of hers)?"""
    return bool(names) and all(artist_ok(n, result_artist(r)) for n in names)


def theirs_first(ordered, artist, title=""):
    """For a song the file credits to several artists, the records that credit them all before those that credit only some: Taucher, Torsten Stenzel & York's
    Atlantis is a song of 2024, not Taucher's Atlantis of 1993, and Armin van Buuren & Jennifer Rene's Fine Without You is the single that credits her, not
    only his album Imagine. Not the song's own record from about then (`title` names it), though: Re-Con & Demand's single Like A Rainbow of 2010 is the song
    Spotify credits to them and Mandy Edge, whose album of 2011 credits her too. Otherwise as they were."""
    names = several(artist)
    full = [min(year_of(r) for r in rs) for _, rs in ordered if any(credits_all(names, r) for r in rs)] if names else []
    if not full:
        return ordered

    def later(rs):
        return not any(credits_all(names, r) for r in rs) and not (named_after(rs, title) and min(year_of(r) for r in rs) >= min(full) - LATER_RECORD_YEARS)
    return sorted(ordered, key=lambda kv: later(kv[1]))  # (stable: the order stays within each)


READ_BEFORE_GIVING_UP = 3  # pressings of a record read for the song before deciding the record doesn't have it
ON_ANOTHER_PRESSING = 8  # pressings read when looking for a version at the file's length beyond the one looked at first
FIRST_YEARS = 1  # pressings this many years after a record first came out still count as it: later ones are reissues (Polaris Dream's 2006 download names its cuts anew)
SAME_LENGTH_S = 3  # a version on another pressing this close to the file's length is taken to be it
OFF_BY_S = 20  # a version this far from the file's length is likely another edit of it (curate.MAX_GAP_S)
JUST_A_CUT = re.compile(r"(?:original)?(?:(?:radio|single|short)(?:edit|version|cut|mix)|edit|cut)")  # (as norm writes them)
ALBUM_WORDS = ("EP", "Album", "LP", "Mini-Album")  # what Discogs calls a release that has an album's title (album_for)


CUT_WORDS = {"original", "radio", "vocal", "edit", "mix", "version", "extended", "club", "single", "short", "long", "cut", "full", "length", "album", "video", "main",
             "the", "12", "7", "inch"}
NOT_A_SUBTITLE = re.compile(r"live|acoustic|cappella|capella|instrumental|slowed|sped|speed|nightcore|reprise|intro|outro|interlude|demo|unplugged|clean|explicit|"
                            r"bonus|karaoke|\b8d\b|bass ?boost|reverb|lyric|video|audio|official|\bhq\b|\bhd\b|remaster|edit|mix|version|dub|rmx|work|vip|bootleg|cut|"
                            r"extended|vocal|radio|club|original|remake|refix|medley|mash-?up|\bfull\b|\blength\b|beatless|\bpart\b|\bpt\b|\bvol|\bfeat|\bft\b|featuring|\bwith\b", re.I)


def cut_only(note):
    """Does a version's name say no more than how the song was cut: "Radio Vocal Edit", "Extended Mix", "Original 12" Version", and not whose mix it is? Spotify and
    a record can name one cut two such ways: Rank 1's Radio Vocal Edit is the Original Vocal Edit of the CD of 2000, and the Extended Mix of Armin van Buuren's
    Serenity its single's Original Mix. A title with no version at all is the original: pass its note as "Original"."""
    said = [w.casefold() for w in re.findall(r"[^\W_]+", note or "")]
    return bool(said) and all(w in CUT_WORDS for w in said)


def same_cut(mix, title):
    """Is this track of the record the cut a file's mix calls by how it was cut (cut_only)? Its name says no more than that either, and that it's the vocal one when
    the file does: Rank 1's Radio Vocal Edit is the Original Vocal Edit of the CD of 2000, not the Radio Edit of 1999."""
    note = paren(title) or "Original"
    said = lambda s: {w.casefold() for w in re.findall(r"[^\W_]+", s or "")}  # noqa: E731
    return cut_only(note) and ("vocal" not in said(mix) or "vocal" in said(note))


def subtitle(note):
    """Is a note in brackets part of the song's name, not a version of it: two words or more, none of them about a version, how it was cut or made, or who's on it,
    and no number? "9 PM (Till I Come)", "RAMelia (Tribute To Amelia)", "Played-A-Live (The Bongo Song)". One word ("Hardstyle", "Live") may be a version."""
    said = re.findall(r"[^\W_]+", note or "")
    return len(said) >= 2 and not any(w.isdigit() for w in said) and not NOT_A_SUBTITLE.search(note or "")


def just_a_cut(title):
    """Does a track's title say nothing of its version but how it was cut, or that it's the original? "Song", "Song (Original Mix)" and "Song (Radio Edit)" can be
    one cut, named so on two pressings: Eli Brown's Escape is "Escape" at 3:10 on the EP's FLAC and "Escape (Original Mix)" at 3:11 on its WAV."""
    p = norm(paren(title))
    return not p or p in ORIGINAL_WORDS or bool(JUST_A_CUT.fullmatch(p))


def _pressings(rel, results):
    """The record's other pressings from when it first came out, those likely to list lengths first: regular ones before promos and the like, CDs before vinyl,
    older before newer. What the search found comes with the master's own list of every version. A reissue can name and cut a song its own way, and has
    another sleeve: what's only on one isn't the record's."""
    seen, found = {rel["id"]}, []
    for r in results:
        if r["id"] not in seen:
            seen.add(r["id"])
            formats = r.get("format") or []
            found.append((any(x in formats for x in SPECIAL), "CD" not in formats, year_of(r), r["id"]))
    if rel.get("master_id"):
        for v in (d.get(f"/masters/{rel['master_id']}/versions", per_page=100) or {}).get("versions") or []:
            if isinstance(v, dict) and isinstance(v.get("id"), int) and v["id"] not in seen:
                seen.add(v["id"])
                found.append((special_version(v), "CD" not in (v.get("major_formats") or []), year_of(dict(year=str(v.get("released") or "")[:4])), v["id"]))
    first = min([year_of(r) for r in results] + [year_of(rel)] + [year for _, _, year, _ in found])
    return [rid for *_, year, rid in sorted(found) if year <= first + FIRST_YEARS]


def _without_ep(title):
    return norm(re.sub(r"\s+E\.?P\.?\s*$", "", title or "", flags=re.I))


REMIXES = re.compile(r"\bre-?mix(?:es|ed)?\b", re.I)


def remix_release(r, results):
    """Is this search result a release of a record's remixes, by its title ("Higher State Of Consciousness ('96 Remixes)", "Astrosyn - Your House Is Mine
    (Remix)"), when the record first came out as something else? Josh Wink's record is of 1995, and Dex & Jonesey's mix is on the '96 Remixes alone."""
    def called(x):
        return (x.get("title") or "").split(" - ", 1)[-1]  # (a search result's title starts with the artist)
    first = min(year_of(x) for x in results)
    return bool(REMIXES.search(called(r))) and not all(REMIXES.search(called(x)) for x in results if year_of(x) == first)


def _versions_of(master, pages=1):
    """A master's list of its pressings, `pages` of a hundred at most (the first is what's read most often, and kept as it's always been asked for)."""
    found = []
    for page in range(1, pages + 1):
        got = d.get(f"/masters/{master}/versions", per_page=100, **({"page": page} if page > 1 else {})) or {}
        found += [v for v in got.get("versions") or [] if isinstance(v, dict) and isinstance(v.get("id"), int)]
        if page >= ((got.get("pagination") or {}).get("pages") or 1):
            break
    return found


def pressings_say(rel, results):
    """What the record's other regular pressings from when it first came out say they are, each in Discogs' words (["File", "FLAC", "EP"]), from the search
    results and the master's list of its pressings: for album_for. Only those of the record's very title (give or take an "EP"): a remix EP or a remix single
    of the same master is another release."""
    want, seen, said = _without_ep(rel.get("title")), {rel["id"]}, []
    for r in results:
        if r["id"] not in seen:
            seen.add(r["id"])
            said.append((r["id"], year_of(r), (r.get("title") or "").split(" - ", 1)[-1], list(r.get("format") or [])))
    if rel.get("master_id"):
        for v in _versions_of(rel["master_id"]):
            if v["id"] not in seen:
                seen.add(v["id"])
                said.append((v["id"], year_of(dict(year=str(v.get("released") or "")[:4])), v.get("title") or "",
                             [x.strip() for x in str(v.get("format") or "").split(",") if x.strip()]))
    said = [(rid, year, words) for rid, year, title, words in said if _without_ep(title) == want and not any(x in words for x in SPECIAL)]
    first = min([year_of(rel)] + [year for _, year, _ in said])
    return counted_by_tracks(rel, [(rid, words) for rid, year, words in said if year <= first + FIRST_YEARS])


def counted_by_tracks(rel, pressings):
    """What a record's other pressings say they are (`pressings`: their ids, each with Discogs' words for it), for album_for, with those that say nothing of what
    they are counted as what their tracks make them, when the pressing read (`rel`) says single and they could outnumber it: one record, one album, whichever
    of its pressings a song was found on. Acidphase's Innocence is a CD that says Maxi-Single and two 12"s of four songs that say nothing, so an EP: the title
    track, found at its length on the CD, went in as a single while the other two, found on a 12", were on the EP. A record with one pressing each way stays
    what the pressing read says, as it always was (3 Steps Ahead's Drop It), and so does one that most of its pressings call a single (Groove Zone's Eisbaer)."""
    said = [list(words) for _, words in pressings]
    if not any(x in (f.get("desc") or []) for f in rel.get("formats") or [] for x in SINGLE_WORDS):
        return said
    singles = 1 + sum(1 for words in said if any(x in words for x in SINGLE_WORDS))
    eps = sum(1 for words in said if any(x in words for x in ALBUM_WORDS) and not any(x in words for x in SINGLE_WORDS))
    unsaid = [n for n, words in enumerate(said) if not any(x in words for x in (*SINGLE_WORDS, *ALBUM_WORDS, "Compilation"))]
    for k, n in enumerate(unsaid):
        if eps > singles or eps + len(unsaid) - k <= singles:  # settled either way: no more to read
            break
        got = d.get(f"/releases/{pressings[n][0]}")
        if got and _ep_by_its_tracks(d.cond_release(got)):
            said[n].append(BY_ITS_TRACKS)
            eps += 1
    return said


def _ep_by_its_tracks(rel):
    """Do a pressing's tracks make it an EP: four or more, not all of one song (album_for)?"""
    real, distinct = _songs(rel)
    return len(real) > 3 and len(distinct) > 1


def _named_after(master, results, mix, matches, pages=3):
    """The pressings of a master that are named after the mix (as `matches` says) and that the search didn't bring back, as search results: a remix single can be
    one of a hundred and fifty pressings of the song's record. Charlotte de Witte & Enrico Sangiuliano's remix of The Age Of Love came out alone in 2021, filed
    under the record of 1990."""
    if not isinstance(master, int):
        return []
    have = {r["id"] for r in results}
    who = (results[0].get("title") or "").split(" - ", 1)[0] if results and " - " in (results[0].get("title") or "") else ""
    found = []
    for v in _versions_of(master, pages):
        if v["id"] not in have and matches(mix, v.get("title") or ""):
            have.add(v["id"])
            title = v.get("title") or ""
            found.append(dict(id=v["id"], title=f"{who} - {title}" if who else title, year=str(v.get("released") or "")[:4], master_id=master,
                              format=_version_formats(v)))
    return found


def _version_formats(v):
    """An entry of a master's list of its pressings, its formats as a search result gives them: what it says ('12", 33 ⅓ RPM') and what it is (Vinyl)."""
    return [x.strip() for x in str(v.get("format") or "").split(",") if x.strip()] + list(v.get("major_formats") or [])


def on_another_pressing(rel, results, it, search_artist, search_title, mix, songs_only=False, cuts_only=""):
    """A version as long as the file on another pressing of the record, when the one looked at first has none: a radio edit is often only on the CD.
    With `songs_only`, no remix; with `cuts_only` (the file's name for its cut), only the cut it names that way (same_cut). (that pressing, the track) or None.
    Two versions at that length could be either, unless they only name the same cut two ways ("Radio Edit", "Original Radio Mix", or just the song's name:
    just_a_cut): then it's called what most pressings call it."""
    hits = []
    for rid in _pressings(rel, results)[:ON_ANOTHER_PRESSING]:
        got = d.get(f"/releases/{rid}")
        if not got:
            continue
        c = d.cond_release(got)
        for t in c["tracklist"]:
            if t.get("type") not in (None, "track") or not same_title(t["title"], search_title) or (mix and not mix_matches(mix, t["title"])) or (songs_only and remixed(t)):
                continue
            if cuts_only and not same_cut(cuts_only, t["title"]):
                continue
            arts = t["artists"] or c["artists"]
            if search_artist and not artist_ok(search_artist, artists_text(arts)) and not artist_ok(it.get("artist", search_artist), artists_text(arts)):
                continue
            length = secs(t["dur"])
            if length and abs(length - it["secs"]) <= SAME_LENGTH_S:
                hits.append((c, t))
    names = [norm(t["title"]) for _, t in hits]
    if not hits or (len(set(names)) > 1 and not all(just_a_cut(t["title"]) or (cuts_only and same_cut(cuts_only, t["title"])) for _, t in hits)):
        return None
    most = max(names, key=names.count)  # (the first of those listed most often, in the order the pressings were read)
    return next(h for h in hits if norm(h[1]["title"]) == most)


def _look_further(ordered, fetched, search_title, mix, matches, most=8, search_artist=""):
    """The named mix on another pressing or a later record than the ones read first, the mix found as `matches` says: (key, search results, that pressing,
    its versions) and the year it first came out when a pressing is named after it (a remix single decades after the record: The House Of House (Thomas
    Schumacher Remix), 2019), or when it's a remix on a pressing from years after the record (Hardfloor's edit of Yéké Yéké is on the CD single of 1995, filed
    under the song of 1987), else None. Pressings named after the mix are read first, then each record's regular ones, CDs (which list the most versions)
    before the rest and the earliest first: `most` of them in all. Of the records the song was found on, the master's own list of its pressings is looked
    through for ones named after the mix that the search didn't bring back (_named_after). When none of those lists it, a search for the very mix (with
    `search_artist`) finds the pressings of those records that do, and the earliest two regular ones are read: Reflekt's Need To Feel Loved has the Adam K &
    Soha Vocal Mix only on its pressings of 2009, named like the forty of 2004 and 2005."""
    def has_it(mkey, rs, r):
        got = d.get(f"/releases/{r['id']}")
        if not got:
            return None
        c = d.cond_release(got)
        tracks = [t for t in c["tracklist"] if t.get("type") in (None, "track") and same_title(t["title"], search_title)]
        hits = [t for t in tracks if matches(mix, t["title"])]
        if not hits:
            return None
        named = [year_of(x) for x in rs if names_the_mix(mix, x.get("title") or "")]
        after = 0 if remix_release(r, rs) else FIRST_YEARS  # a release of the record's remixes is from its own year, even the year after the record's
        later = year_of(r) < 9999 and year_of(r) > min(year_of(x) for x in rs) + after and all(remixed(t) for t in hits)
        return (mkey, rs, c, tracks), (min(named) if names_the_mix(mix, r.get("title") or "") and named else year_of(r) if later else None)

    read = 0
    for mkey, rs in ordered:
        if read < most and any(g[0] == mkey for g in fetched):
            rs = rs + _named_after(mkey, rs, mix, matches)
        for r in sorted(rs, key=lambda r: (not matches(mix, r.get("title") or ""), any(x in (r.get("format") or []) for x in SPECIAL), "CD" not in (r.get("format") or []), year_of(r)))[:4]:
            if read >= most or any(g[2]["id"] == r["id"] for g in fetched):
                continue
            read += 1
            found = has_it(mkey, rs, r)
            if found:
                return found
    if search_artist and mix:
        records = dict(ordered)
        listed = [r for r in d.search(artist=search_artist, track=f"{search_title} ({mix})") if regular(r) and (r.get("master_id") or f"r{r['id']}") in records]
        for r in sorted(listed, key=lambda r: (year_of(r), "CD" not in (r.get("format") or [])))[:2]:
            if any(g[2]["id"] == r["id"] for g in fetched):
                continue
            mkey = r.get("master_id") or f"r{r['id']}"
            found = has_it(mkey, records[mkey], r)
            if found:
                return found
    return None, None


def _mix_on_an_earlier_record(earlier, it, search_artist, search_title, mix, matches, most=4):
    """The first of these records (each as (key, search results, the pressing read, its versions)) to list the mix on another of its pressings: CDs first, `most`
    of them each, the mix found as `matches` says (names_the_mix when the later record names it exactly). None if none does."""
    for mkey, rs, read, _ in earlier:
        first = min(year_of(r) for r in rs)
        others = sorted((r for r in rs if r["id"] != read["id"] and year_of(r) <= first + FIRST_YEARS), key=lambda r: (any(x in (r.get("format") or []) for x in SPECIAL), "CD" not in (r.get("format") or []), year_of(r)))
        for r in others[:most]:
            got = d.get(f"/releases/{r['id']}")
            if not got:
                continue
            c = d.cond_release(got)
            tracks = [t for t in c["tracklist"] if t.get("type") in (None, "track") and same_title(t["title"], search_title)
                      and (not search_artist or artist_ok(search_artist, artists_text(t["artists"] or c["artists"])) or artist_ok(it.get("artist", search_artist), artists_text(t["artists"] or c["artists"])))]
            if any(matches(mix, t["title"]) for t in tracks):
                return mkey, rs, c, tracks
    return None


def various_record(r):
    """Is this search result an EP or a single of several artists, rather than a compilation or a DJ's mix? It's where their songs first came out."""
    formats = r.get("format") or []
    return result_artist(r) == "Various" and not d.is_comp(formats) and not any("Mixed" in f for f in formats) and any(x in formats for x in ("EP", "Single", "Maxi-Single", "Mini-Album"))


def on_the_label(name, title, compilations):
    """The song's own record when the name a file gives as the artist is a label's. Found under that name only on compilations (Avex's Drumzilla of 1996 is
    credited to Planet Of Drums), the song is looked for on the label of that name: [(master key, its pressings)] of the records on it that list the track and
    aren't compilations, from no later than those (Tim Taylor & Dan Zamani's 12" Planet Of Drums 03 of 1995), earliest first. [] when there's none."""
    groups, kept = {}, []
    for r in d.search(label=name, track=title):  # (the search also brings back records whose credits only mention the name: Drumzilla, on Avex Trax)
        if not d.is_comp(r.get("format")) and result_artist(r) != "Various" and any(norm(label) == norm(name) for label in r.get("label") or []):
            groups.setdefault(r.get("master_id") or f"r{r['id']}", []).append(r)
    since = min(year_of(r) for r in compilations)
    for key, rs in sorted(((k, rs) for k, rs in groups.items() if min(year_of(r) for r in rs) <= since), key=lambda kv: min(year_of(r) for r in kv[1])):
        rel = d.get(f"/releases/{min(rs, key=lambda r: (not regular(r), year_of(r)))['id']}")  # the search finds tracks by their words: only a record that lists this
        if rel and any(t.get("type") in (None, "track") and same_title(t["title"], title) for t in d.cond_release(rel)["tracklist"]):  # very one counts (the compilations stand otherwise)
            kept.append((key, rs))
    return kept


LATER_RECORD_YEARS = 2  # another record of a song this many years after its first can be where a cut of it came out (Future Breeze's album Why?, two years after
# the single, has Read My Lips at 5:57); later ones are best-ofs and remasters (Planet Fuse's Best Of of 2020, Ray & G.O.D.'s remastered single of 2025)
LIVE = re.compile(r"\blive\b", re.I)


def _only_remixes(track, how, versions, mix):
    """Was a remix taken by its length alone, from a pressing with nothing but remixes of the song, for a file that names no mix? The song itself may be on
    another pressing or record at the file's length: Raver's Nature's Bring Me Noise! has it at 5:32 on the CD maxi-single, and its remixes 12" the Sharam-Mix
    at 5:32 too."""
    return bool(track) and not mix and (how or "").startswith(("length matches", "only version")) and all(remixed(t) for t in versions)


def at_the_files_length(groups, it, since=9999, songs_only=False, years=None, look_up=False):
    """The first of these records (each as (key, search results, the pressing read, its versions)) with a version as long as the file, and that version: when
    the record found first has none, the song may be on another (Nostrum's Baby is 6:18 at most on the Baby remixes CD, and 8:14 on EP 4). Only a record from
    within LATER_RECORD_YEARS of `since` (the year the song's first record came out), and no live one; with `songs_only`, no remix. None if none has one.
    `years`: each record's first_year, where that's known. With `look_up`, a track the pressing read lists no length for has the one its master or another
    pressing gives (listed_length): an LP often lists none."""
    for g in groups:
        if ((years or {}).get(g[0]) or min(year_of(r) for r in g[1])) > since + LATER_RECORD_YEARS or LIVE.search(g[2].get("title") or ""):
            continue
        tracks = [t if secs(t["dur"]) or not look_up else dict(t, dur=listed_length(g[2], g[1], t["title"])) for t in g[3]]
        timed = [t for t in tracks if secs(t["dur"]) and abs(secs(t["dur"]) - it["secs"]) <= SAME_LENGTH_S and not (songs_only and remixed(t))]
        if len(timed) == 1 or one_version(timed):
            return g, timed[0]
    return None


def near_on_the_record(rel, versions, results, it, search_title):
    """Has the song's own record a version near the file's length (within OFF_BY_S), on the pressing read or another from when it came out? Then that's the
    song, listed a little longer or shorter, and no other record is looked at: Rexanthony's Polaris Dream CD single has the Radio Version at 4:50, and a 4:54
    copy is that, not the 4:56 one on the album of 1996."""
    def near(tracks):
        return any(secs(t.get("dur")) and abs(secs(t["dur"]) - it["secs"]) <= OFF_BY_S for t in tracks if t.get("type") in (None, "track") and same_title(t["title"], search_title))
    if near(versions):
        return True
    for rid in _pressings(rel, results)[:ON_ANOTHER_PRESSING]:
        got = d.get(f"/releases/{rid}")
        if got and near(d.cond_release(got)["tracklist"]):
            return True
    return False


SAME_CUT_S = 10  # two pressings of a record list one cut this close: a vinyl's label and a CD's index disagree by a few seconds, another edit by more (Da Hool's
# Original Radio Edit is 3:14 on the single of 1997 and 3:32 on the one of 2001)


def _same_track(tracks, track):
    """The track on another pressing that is this one: written the same but for spaces, capitals and accents, or a letter or two apart at the same place on the
    record (or the only one that near), within SAME_CUT_S where both list a length. Or the one cut of the song as long as it, by another name for a cut
    (just_a_cut): 3 Drives On A Vinyl's Greece 2000 is the "Original Radio Edit" on a CD of 1998 and the "Original Radio Mix" on those of 1997. None if there isn't one."""
    want, at = plain(track["title"]), (track.get("pos") or "").upper()
    real = [t for t in tracks if t.get("type") in (None, "track")]
    same = [t for t in real if plain(t["title"]) == want]
    if not same:
        near = [t for t in real if difflib.SequenceMatcher(None, plain(t["title"]), want).ratio() >= 0.9]
        same = [t for t in near if (t.get("pos") or "").upper() == at] or (near if len(near) == 1 else [])
    if not same and just_a_cut(track["title"]) and secs(track.get("dur")):
        cut = [t for t in real if d.base_title(t["title"]) == d.base_title(track["title"]) and just_a_cut(t["title"])
               and secs(t.get("dur")) and abs(secs(t["dur"]) - secs(track["dur"])) <= SAME_CUT_S]
        same = cut if len(cut) == 1 else []
    for t in same:
        here, there = secs(t.get("dur")), secs(track.get("dur"))
        if not (here and there) or abs(here - there) <= SAME_CUT_S:
            return t
    return None


def _credited(rel, track):
    """Who a pressing credits for a track, by Discogs' names for them, however the pressing prints them."""
    return {plain(d.clean_name(a.get("name"))) for a in track.get("artists") or rel.get("artists") or []} - {""}


def crediting(groups, it, names, rs, **kw):
    """at_the_files_length, but not a record whose track credits fewer of the song's artists (`names`, the file's) than the record found (its search results
    `rs`) did: Shaggy & Rik Rok's It Wasn't Me is their single's, not Shaggy's album Hot Shot's, and Armin van Buuren & Jennifer Rene's Fine Without You not
    only his album Imagine's. The track's own credit counts: A$AP Rocky & Skepta's Praise The Lord is on A$AP Rocky's album Testing, featuring Skepta."""
    while groups:
        found = at_the_files_length(groups, it, **kw)
        if not found or not names or not any(credits_all(names, r) for r in rs):
            return found
        if all(artist_ok(n, artists_text(track_credit(found[1], found[0][2], it.get("artist")))) for n in names):
            return found
        groups = [g for g in groups if g is not found[0]]
    return None


def record_year(key, rs, known=9999):
    """The year a record came out, from the pressings the search found of it (and `known`, its first_year): the earliest, except a promo or the like from
    years before its first regular pressing, by those found and its master's list of them: Alborosie's Soul Pirate came out in 2008, and its promo pack in
    2006. A promo from the year before still counts. 0 when none gives a year."""
    dated = [r for r in rs if year_of(r) < 9999]
    regulars = [year_of(r) for r in dated if regular(r)]
    if isinstance(key, int) and any(not regular(r) for r in dated):
        regulars += [year_of(dict(year=str(v.get("released") or "")[:4])) for v in _versions_of(key) if not special_version(v)]
    first = min(regulars + [9999])
    years = [year_of(r) for r in dated if regular(r) or first == 9999 or year_of(r) >= first - FIRST_YEARS]
    years += [known] if rs and known < min(year_of(r) for r in rs) else []  # (its master's year, earlier than any pressing found)
    return min(years) if years else (first if first < 9999 else 0)  # (the search found only the promo: the master's list is all there is. Only then, as it
    # may hold pressings credited to another name: Trope's Amphetamine came out a year before as Drax's)


def _special(rel):
    """Is this pressing (discogs.cond_release) a promo, a test pressing or the like?"""
    return any(x in " ".join(x for f in rel.get("formats") or [] for x in [f.get("name") or "", *(f.get("desc") or [])]) for x in SPECIAL)


def first_pressing(rel, track):
    """The record's first regular pressing with this very track on it, when it was found on a later one or on a promo, a test pressing or the like: that's where
    the song first came out, as it was written then. Hardfloor's 2001 remaster has "Lost In The Silverbox", the album of 1993 "Lost In The Silver Box"; Shaft
    Punk's promo has "Squat Rock", the record "Squatt Rock" (and the promo's picture is its info sheet). Only a pressing that credits the same artists, or them
    and more (Chicane's Saltwater is Chicane Featuring Maire Brennan's on its records of 1999, and Chicane's alone on a US 12" of 2000): Trope's Amphetamine came
    out a year before as Drax's, another name of its maker's, and DuMonde's Never Look Back as JamX & De Leon's. (that pressing, its track) or None."""
    if not rel.get("master_id") or not track:
        return None
    versions = [v for v in (d.get(f"/masters/{rel['master_id']}/versions", per_page=100) or {}).get("versions") or [] if isinstance(v, dict) and isinstance(v.get("id"), int)]
    year = lambda v: year_of(dict(year=str(v.get("released") or "")[:4]))  # noqa: E731
    first = min([year(v) for v in versions] or [9999])
    described = " ".join(x for f in rel.get("formats") or [] for x in [f.get("name") or "", *(f.get("desc") or [])])
    if first == 9999 or (year_of(rel) <= first and not any(x in described for x in SPECIAL)):
        return None
    earliest = sorted((v for v in versions if year(v) == first and v["id"] != rel["id"] and not special_version(v)),
                      key=lambda v: "CD" not in (v.get("major_formats") or []))
    for v in earliest[:READ_BEFORE_GIVING_UP]:
        got = d.get(f"/releases/{v['id']}")
        if got:
            c = d.cond_release(got)
            t = _same_track(c["tracklist"], track)
            if t and _credited(rel, track) <= _credited(c, t):
                return c, t
    return None


def main_title(rel):
    """The title a record goes by, for a pressing with one of its own: its main release's, when that has the very same songs. Antaris & Casseopaya's yellow
    vinyl is "The Final Solution EP Incl. 4 Mixes Of MusicMaker", the record "Musicmaker (The Final Solution EP)". The pressing's own title otherwise, and when
    another pressing has it too: Yves Deruyter's Rave City is that on six pressings, and "III" only on the first 12", the main release."""
    master = (d.get(f"/masters/{rel['master_id']}") or {}) if rel.get("master_id") else {}
    main = master.get("main_release")
    if not isinstance(main, int) or main == rel["id"] or _without_ep(master.get("title")) == _without_ep(rel["title"]):
        return rel["title"]
    if sum(_without_ep(v.get("title")) == _without_ep(rel["title"]) for v in _versions_of(rel["master_id"])) > 1:
        return rel["title"]
    got = d.get(f"/releases/{main}")
    if not got:
        return rel["title"]
    c = d.cond_release(got)
    described = " ".join(x for f in c.get("formats") or [] for x in [f.get("name") or "", *(f.get("desc") or [])])
    songs = lambda r: [plain(t["title"]) for t in r["tracklist"] if t.get("type") in (None, "track")]  # noqa: E731
    return c["title"] if c.get("title") and not any(x in described for x in SPECIAL) and songs(c) == songs(rel) else rel["title"]


def listed_length(rel, pressings, title, also=()):
    """The track's length as the record's master or another of its pressings lists it, for a release that lists none. "" if none of them does.
    also: other releases to read last, the compilations credited to the name a file gives as the artist when that's the record's label (on_the_label)."""
    where = [f"/masters/{rel['master_id']}"] if rel.get("master_id") else []
    where += [f"/releases/{r['id']}" for r in pressings if r["id"] != rel["id"]][:2]
    where += [f"/releases/{r['id']}" for r in also][:2]
    for path in where:
        for t in (d.get(path) or {}).get("tracklist") or []:
            if plain(t.get("title")) == plain(title) and secs(t.get("duration")):
                return t["duration"]
    return ""


def resolve(it, history, library_keys):
    out = {"key": it["key"], "src": it["src"], "file": it["file"], "secs": it["secs"], "kbps": it["kbps"],
           "status": "notfound", "reasons": [], "notes": []}
    sa, st = it.get("search_artist") or "", it.get("search_title") or ""
    tries, spelled = [], d.spellings(st)  # the title as the file has it, then as records write it ("L' Ennemi" is found as "L'Ennemi", "Ayla Pt. 2" as "Ayla Part II")
    if sa:  # the artist as named, then as written another way (alt_artist), before a free-text search, which finds anything with those words: every way of writing the title is tried so first
        tries += [(s, dict(artist=sa, track=s)) for s in spelled] + [(s, dict(artist=it["alt_artist"], track=s)) for s in spelled if it.get("alt_artist")] + [(s, dict(q=f"{sa} {s}")) for s in spelled]
    else:
        tries += [(s, t) for s in spelled for t in (dict(q=s), dict(track=s))]
    results = []
    for s, t in tries:
        res = d.search(**t)
        good = [r for r in res if (sa and artist_ok(sa, result_artist(r))) or result_artist(r) == "Various"
                or (not sa)]
        if good:
            results, st = good, s  # (the title as it was found: its tracks are looked for by that)
            break
    if not results:
        out["reasons"].append("not found on Discogs")
        return out
    results = [r for r in results if "Unofficial Release" not in (r.get("format") or [])] or results  # a bootleg isn't the song's record when there's an official one: Reflekt's Need To Feel Loved remix is from 2009, not a pressing of 2025
    named_mix = norm(unmastered(it.get("mix"))) not in ORIGINAL_WORDS | {""}  # a mix may be new on a reissue or on a later album: the album an upload is from, and a record's master's year, are the song's
    hint, hinted = d.base_title(it.get("album_hint") or "") if not named_mix else "", set()  # (Joachim Witt's Goldener Raver (1995 Remix) is a bonus on a reissue of Silberblick of 1980)
    called = lambda r: d.base_title((r.get("title") or "").split(" - ", 1)[-1])  # noqa: E731  ("Artist - Title")
    if hint and sa and hint != d.base_title(st):  # the album a brought song's upload is from: a search for the track can miss it (Bob Marley's Natural Mystic came back on
        have = {r["id"] for r in results}  # singles only, not on Exodus), and a record it found with no length isn't the song when that album lists it (Stir It Up of 1967)
        results += [r for r in d.search(artist=sa, release_title=it["album_hint"]) if r["id"] not in have and called(r) == hint and artist_ok(sa, result_artist(r))
                    and not d.is_comp(r.get("format")) and "Unofficial Release" not in (r.get("format") or [])]
        hinted = {r.get("master_id") or f"r{r['id']}" for r in results if called(r) == hint and not d.is_comp(r.get("format"))}

    noncomp = [r for r in results if not d.is_comp(r.get("format")) and result_artist(r) != "Various"]
    comp = [r for r in results if r not in noncomp]
    groups = {}
    for r in noncomp:
        groups.setdefault(r.get("master_id") or f"r{r['id']}", []).append(r)
    for r in comp:  # a pressing of one of those records that Discogs calls a compilation is that record all the same: Rob Acid's Acid Chronicles came out so as a download, before its vinyl
        if r.get("master_id") in groups and result_artist(r) != "Various":
            groups[r["master_id"]].append(r)
    years = {} if named_mix else {k: first_year(k, rs, ask=k in hinted) for k, rs in groups.items()}  # (Energy 52's Café Del Mar is of 1993, Three 'N One's mix of 1997)
    ordered = theirs_first(records_in_order(groups, st, years), it.get("artist"), st)
    most, labelled = 3, set()
    if not ordered and comp and sa:  # under that name only on compilations: it may be a label's, and the song's own record one of the label's (on_the_label)
        ordered = on_the_label(sa, st, comp)
        labelled = {k for k, _ in ordered}  # (who made it is whoever the record credits: the file names the label)
    if not ordered and comp:  # records of several artists: an EP or single of theirs first, where a song first comes out (DJ Mellow-D's Move Your Feet is on the EDM Allstars EP), then compilations
        own = {}
        for r in comp:
            if various_record(r):
                own.setdefault(r.get("master_id") or f"r{r['id']}", []).append(r)
        ordered = sorted(own.items(), key=lambda kv: min(year_of(r) for r in kv[1]))[:2] + [(f"r{r['id']}", [r]) for r in sorted((r for r in comp if not various_record(r)), key=year_of)[:2]]
        most = len(ordered)

    fetched, names = [], several(it.get("artist"))
    for mkey, rs in ordered[:most] + [g for g in ordered[most:] if g[0] in hinted][:1]:  # (and the album its upload is from)
        # read data from a regular pressing when one exists (promos/test pressings can differ), one that credits all the file's artists if there's one (Chicane
        # Featuring Maire Brennan's Saltwater, not Chicane's); the year still comes from the earliest pressing of any kind. Of one year, the search's order
        # stands: it brings first the pressing that lists the song best (the record's main release first would miss Kai Tracid's Video Cut of Liquid Skies)
        rs.sort(key=lambda r: (not regular(r), not credits_all(names, r), year_of(r)))
        for r in rs[:READ_BEFORE_GIVING_UP]:  # a pressing can write the title its own way ("Song - Mix" on a tape): the next is read before the record is given up
            rel = d.get(f"/releases/{r['id']}")
            if not rel:
                continue
            c = d.cond_release(rel)
            matches = []
            for t in c["tracklist"]:
                if t.get("type") not in (None, "track"):
                    continue
                if not same_title(t["title"], st):
                    continue
                arts = t["artists"] or c["artists"]
                if sa and mkey not in labelled and not artist_ok(sa, artists_text(arts)) and not artist_ok(it.get("artist", sa), artists_text(arts)):
                    continue
                matches.append(t)
            if matches:
                fetched.append((mkey, rs, c, matches))
                break
    if not fetched:
        out["reasons"].append("artist found on Discogs, but not this track")
        out["candidates"] = [r["title"] for r in results[:5]]
        return out

    mix = unmastered(it.get("mix")) or None  # a remaster is the same recording: no record names it
    chosen_group, mix_year = fetched[0], None
    if mix:
        exact, mix_year = next((g for g in fetched if any(names_the_mix(mix, t["title"]) for t in g[3])), None), None
        if not exact:  # the very mix may sit on another pressing or a later record: looked for before one only like it is taken
            exact, mix_year = _look_further(ordered, fetched, st, mix, names_the_mix)
        hit = exact or next((g for g in fetched if any(mix_matches(mix, t["title"]) for t in g[3])), None)
        at = next((n for n, g in enumerate(fetched) if g is hit), None)
        if at:  # a later record has the mix: an earlier one may too, on another of its pressings (the CD of a single often has the radio edit its tape lacks)
            earlier = _mix_on_an_earlier_record(fetched[:at], it, sa, st, mix, names_the_mix if exact else mix_matches)
            if earlier:
                hit, mix_year = earlier, None
        if not hit:
            hit, mix_year = _look_further(ordered, fetched, st, mix, mix_matches, search_artist=sa)
        if hit:
            chosen_group = hit
            named = [year_of(x) for x in hit[1] if paren(x.get("title") or "") and names_the_mix(mix, x.get("title") or "")]
            if not mix_year and named and paren(hit[2].get("title") or "") and names_the_mix(mix, hit[2].get("title") or ""):  # the mix's own release, read first (it credits
                mix_year = min(named)  # all the file's artists): its year, as _look_further gives it (Lightforce & KSN's Join Me (Schranz Rework) is from 2025, not 2000)
    mkey, rs, rel, versions = chosen_group
    track, how, probable, mix_conflict, close = None, None, None, False, []
    if mix:
        mm = [t for t in versions if names_the_mix(mix, t["title"])] or [t for t in versions if mix_matches(mix, t["title"])]
        if len(mm) == 1 or one_version(mm):
            track, how = mm[0], "mix name matches"
        elif not mm:
            mix_conflict = True
    if mix_conflict and cut_only(mix):  # a mix named only by how it was cut is the record's cut at the file's length, whatever the record calls it: Rank 1's Radio Vocal Edit is its Original Vocal Edit
        timed = [t for t in versions if secs(t["dur"]) and abs(secs(t["dur"]) - it["secs"]) <= SAME_LENGTH_S and same_cut(mix, t["title"])]
        other = None if (len(timed) == 1 or one_version(timed)) else on_another_pressing(rel, rs, it, sa, st, None, cuts_only=mix) if it.get("secs") else None
        if timed and (len(timed) == 1 or one_version(timed)):
            track, how, mix_conflict = timed[0], f"length matches {timed[0]['title']}, the cut your file calls {mix}", False
        elif other:
            rel, track = other
            versions = [t for t in rel["tracklist"] if t.get("type") in (None, "track") and same_title(t["title"], st)]
            label = " ".join(x for x in ((rel["labels"] or [{}])[0].get("name"), (rel["labels"] or [{}])[0].get("catno")) if x)
            how, mix_conflict = f"length matches {track['title']} on another pressing" + (f" ({label})" if label else "") + f", the cut your file calls {mix}", False
    if not track and _untitled(versions[0]["title"]) and len(versions) > 1:
        side = [t for t in versions if (t.get("pos") or "").upper() == (it.get("pos_hint") or "").upper()]
        if len(side) == 1:
            track, how = side[0], f"untitled track, side {side[0]['pos']} as in your filename"
        else:
            mix_conflict = True  # several untitled sides and no side in the filename: can't tell
    if not track and not mix_conflict and len(versions) == 1:
        track, how = versions[0], "only version on the record"
    if not track and len({t["title"] for t in versions}) == 1 and not mix_conflict:
        track, how = versions[0], f"{len(versions)} tracks on the record share this exact title"
    if not track:
        timed = [(t, abs(secs(t["dur"]) - it["secs"])) for t in versions if secs(t["dur"])]
        close = [t for t, dd in timed if dd <= 6]
        bare = [t for t, dd in timed if dd <= SAME_LENGTH_S and not paren(t["title"])]
        if not mix and not mix_conflict and len(close) > 1 and len(bare) == 1 and not remixed(bare[0]):  # the file names no mix: the song itself, not its dub at about
            close = bare  # its length (Peggy Gou's (It Goes Like) Nanana is 6:07, its Nanadub 6:06)
        if (len(close) == 1 or one_version(close)) and (not mix_conflict or len(timed) >= 2):
            track = close[0]
            how = "length matches" + (f" (file says '{mix}')" if mix_conflict else "")
            mix_conflict = False
    off = bool(track and secs(track["dur"]) and abs(it["secs"] - secs(track["dur"])) > OFF_BY_S)
    remixes = _only_remixes(track, how, versions, mix)
    if it.get("secs") and not mix_conflict and len(close) < 2 and (not track or off or remixes):  # this pressing has no version at the file's length, or only remixes: another may
        other = on_another_pressing(rel, rs, it, sa, st, mix, songs_only=remixes)
        if other and not mix and _special(other[0]) and norm(paren(other[1]["title"])) in ORIGINAL_WORDS:  # a promo's name for the song itself: Hear Me Now's "Original
            bare = [t for t in versions if not paren(t["title"])]  # Version" is only on a promo of Universal's; its record and Spotify call it Hear Me Now
            track = dict(bare[0] if len(bare) == 1 else other[1], title=re.sub(r"\s*\([^()]*\)\s*$", "", other[1]["title"]), dur=other[1]["dur"])
            how = f"length matches {other[1]['title']} on a promo, the song itself"
        elif other:
            rel, track = other
            versions = [t for t in rel["tracklist"] if t.get("type") in (None, "track") and same_title(t["title"], st)]
            label = " ".join(x for x in ((rel["labels"] or [{}])[0].get("name"), (rel["labels"] or [{}])[0].get("catno")) if x)
            how = f"length matches {track['title']} on another pressing" + (f" ({label})" if label else "")
    off = bool(track and secs(track["dur"]) and abs(it["secs"] - secs(track["dur"])) > OFF_BY_S)
    remixes = _only_remixes(track, how, versions, mix)
    listed = (secs(track["dur"]) or secs(listed_length(rel, rs, track["title"]))) if track and hinted else 0
    other = None
    if it.get("secs") and hinted and not mix_conflict and len(close) < 2 and (not track or (listed and abs(it["secs"] - listed) > OFF_BY_S)):  # no version of the song the
        # record found can be told to be the file's, or it's another edit: the album its upload is from may list it at the file's length (Kanye West's Through The Wire
        # single has three versions and no lengths, The College Dropout 3:41). Not when the record has cuts near the file's length (which one, not where), nor for one a
        # few seconds off (Emmanuel Top's Turkish Bazar, 6:28 on the Mini LP of 1994 and 6:32 on the album Release of 1995), nor for the one version on a single named
        # after the song that lists no length (Alborosie's Herbalist 7" of 2006, before Soul Pirate), nor from a remix edition of an album (Safri Duo's Episode II - The
        # Remix Edition is of 2002, a year on)
        pool = [g for g in fetched if g is not chosen_group and g[0] in hinted and not REMIXES.search(g[2].get("title") or "")]
        other = crediting(pool, it, names, rs, since=years.get(mkey) or min(year_of(r) for r in rs),
                          songs_only=not mix, years=years, look_up=True)  # (not an album years later: X-Cabs' Neuro is of 1995, the album Chemistry of 1998)
        if other:
            chosen_group, track = other
            mkey, rs, rel, versions = chosen_group
            how, mix_year = f"length matches {track['title']} on the album its upload is from ({rel['title']})", None
    if not other and it.get("secs") and not mix and not mix_conflict and len(close) < 2 and (not track or off or remixes) and (remixes or not near_on_the_record(rel, versions, rs, it, st)):  # nor has any pressing of it: another record of the song may
        other = crediting([g for g in fetched if g is not chosen_group], it, names, rs, since=years.get(mkey) or min(year_of(r) for r in rs), songs_only=remixes, years=years)
        if other:
            chosen_group, track = other
            mkey, rs, rel, versions = chosen_group
            how = f"length matches {track['title']} on another record ({rel['title']})"
    label = sa if mkey in labelled else ""  # the name the file gives as the artist is the record's label
    as_found = track
    first = first_pressing(rel, track) if track else None
    if first:  # found on a reissue or a promo: the record is its first pressing
        rel, track = first
        versions = [t for t in rel["tracklist"] if t.get("type") in (None, "track") and d.base_title(t["title"]) == d.base_title(track["title"])]
    out["options"] = [option(t, rel, it) for t in versions]
    if not track:
        unmixed = [t for t in versions if not paren(t["title"])]
        probable = unmixed[0]["title"] if (len(unmixed) == 1 and not mix) else None
        out["status"] = "review"
        listing = "; ".join(f"{t['pos']} {t['title']} [{t['dur'] or '?'}]" for t in versions)
        if mix_conflict:
            out["reasons"].append(f"file says '{mix}', Discogs has: {listing}")
        else:
            out["reasons"].append(f"{len(versions)} versions on the record, can't tell which this is: {listing}")
        out["probable"] = probable
        track = None

    alone = bool(mix and mix_year and not first and names_the_mix(mix, rel.get("title") or ""))  # the mix's own release, a remix single: its link, its styles
    out["release"] = rel["id"]
    out["master"] = rel.get("master_id")
    out["discogs"] = (f"https://www.discogs.com/master/{rel['master_id']}" if rel.get("master_id") and not alone
                      else f"https://www.discogs.com/release/{rel['id']}")
    out["release_title"] = rel["title"]
    out["labels"] = "; ".join(f"{l['name']} {l['catno']}" for l in rel["labels"][:2])
    year = record_year(mkey, rs, years.get(mkey, 9999)) or rel.get("year") or 0  # (for a version found on another pressing too: only some pressings are read for it, and a reissue can list a length the first one doesn't)
    if mix_year and mix_year < 9999 and not first:  # a mix with a release named after it came out with that: Thomas Schumacher's remix of The House Of House is from 2019, not 1994
        year = mix_year
    if first and year_of(rel) < 9999:  # (the search may only have found the reissue: it writes the title its own way)
        year = min(year or 9999, year_of(rel))
    out["year"] = year
    if not year:
        out["status"] = "review"
        out["reasons"].append("no year on Discogs")
    album, album_why = album_for(rel, pressings_say(rel, rs))
    called = main_title(rel) if album else rel["title"]
    if called != rel["title"]:  # a pressing with a title of its own: the album is what the record's called
        album, album_why = album_for(dict(rel, title=called), pressings_say(rel, rs))
        album_why += ", as its main release calls it"
    out["album"], out["album_why"] = album, album_why

    whose = track_credit(track or versions[0], rel, it.get("artist")) if rel["artists"] else []
    base_artist = credit(whose, named=it.get("artist")) if whose else it.get("artist", "")
    if norm(base_artist) == "various":
        base_artist = credit(track["artists"], named=it.get("artist")) if track and track["artists"] else it.get("artist", "")
    t_title = track["title"] if track else (versions[0]["title"])
    title, artist = clean_title(t_title, (track or versions[0]).get("pos"), base_artist)
    out["artist"], out["title"] = artist, title
    out["artist_names"] = clean_title(t_title, None, credit(whose, way="names"))[1] if whose else artist  # who that is by their names on Discogs, for curate.judge
    seen = as_found or track or versions[0]  # how Pressling named it before 0.1.30, for the check against your library below: as printed on the pressing the search
    if rel["artists"]:  # found, without the guests only the track's credits name
        then = credit(track_credit(seen, rel, it.get("artist"), guests=False), way="anv")
        then_title, then_artist = clean_title(seen["title"], seen.get("pos"), then if norm(then) != "various" else base_artist)
    else:
        then_title, then_artist = clean_title(seen["title"], seen.get("pos"), base_artist)
    out["how"] = how
    if first and as_found["title"] != track["title"]:
        out["notes"].append(f"named as on its first pressing ({year}), not \"{as_found['title']}\"")
    if label:
        out["label_artist"] = label
        out["notes"].append(f"your file names its label, {label}, as the artist")
    if track and not secs(track["dur"]):  # a vinyl often lists no lengths and its CD does: without one, a 90-second clip passed for the song
        track = dict(track, dur=listed_length(rel, rs, track["title"], also=comp if label else ()))
    if track and secs(track["dur"]):
        diff = round(it["secs"] - secs(track["dur"]))
        out["dur_diff"] = diff
        if abs(diff) > 90:
            out["status"] = "review"
            out["reasons"].append(f"file is {abs(diff)}s {'longer' if diff > 0 else 'shorter'} than the record ({track['dur']}): different edit?")
        elif abs(diff) > 20:
            out["notes"].append(f"rip is {abs(diff)}s {'longer' if diff > 0 else 'shorter'} than the record ({track['dur']})")
            if diff < 0:
                out["better_copy"] = "cut short"
    if it["kbps"] and it["kbps"] < 128:
        out["better_copy"] = out.get("better_copy") or f"low quality ({it['kbps']} kbps)"

    voters = [r for r in rs if r["id"] == rel["id"] or names_the_mix(mix, r.get("title") or "")] if alone else rs  # a remix single's styles are its own, not the song's record's
    if not alone and not (track and remixed(track)):  # nor are a record's remix releases': Gorillaz's New Gold is Indie Pop, Tech House only as Dom Dolla's remix
        voters = [r for r in voters if not remix_release(r, rs)] or voters
    genre, options, toss, gwhy, tied = pick_genre(voters, rel, artist, history, preferred=[it.get("tag_genre"), it.get("folder_genre")])
    out["genre"], out["genre_options"], out["toss_up"], out["genre_why"], out["genre_tied"] = genre, options, toss, gwhy, tied
    if not genre:
        out["status"] = "review"
        out["reasons"].append("no style on Discogs")

    imgs = sorted(rel.get("images") or [], key=lambda i: 0 if i.get("type") == "primary" else 1)
    if not imgs:
        for r in rs[1:3]:
            other = d.get(f"/releases/{r['id']}")
            imgs = sorted((other or {}).get("images") or [], key=lambda i: 0 if i.get("type") == "primary" else 1)
            if imgs:
                break
    out["cover_url"] = imgs[0]["uri"] if imgs else None
    if not imgs:
        out["notes"].append("no image on Discogs")

    names = [f"{artist} - {title}", f"{then_artist} - {then_title}"]  # (the second: a song an older Pressling wrote is still yours)
    key = next((k for k in (plain(n) for n in names) if k in library_keys), plain(names[0]))
    loose = next((k for k in ("~" + plain(re.sub(r"\([^()]*\)", "", n)) for n in names) if k in library_keys), None)
    if key in library_keys:
        out["status"] = "dup"
        out["reasons"].append("already in library: " + library_keys[key])
    elif out["status"] != "review" and loose in library_keys and mix is None and not paren(title):
        out["status"] = "dup"
        out["reasons"].append("probably already in library: " + library_keys[loose])
    if not sa and out["status"] in ("notfound", "ready"):  # a bare title matches anything with that name
        out["status"] = "review"
        out["reasons"].append(f"no artist in the file name or tags: the title-only match ({artist} - {title}) needs checking")
    if out["status"] == "notfound":
        out["status"] = "ready"
    if out["status"] == "ready" and genre:
        remember(history, artist, genre)
    return out


def load_history(log_path, settled_only=False):
    """{artist: the genre you last gave them}, from the log. settled_only leaves out genres that are still a toss-up nobody has judged."""
    history = {}
    if os.path.exists(log_path):
        newest = {}  # a song written twice counts once, as it is now: the person may have changed its genre
        with open(log_path, encoding="utf-8-sig", errors="replace", newline="") as f:
            for n, r in enumerate(csv.DictReader(f, restval="")):
                if r.get("status") == "ok":
                    newest[r.get("src") or n] = r
                elif (r.get("status") or "").startswith(tagwriter.TAKEN_BACK):
                    newest.pop(r.get("src"), None)  # the match was wrong, so what it said about the artist doesn't count
        for r in newest.values():
            if not (settled_only and "genre toss-up" in (r.get("notes") or "").lower()):
                remember(history, r.get("artist"), r.get("genre"))
    return history


def artist_spellings(log_path):
    """How your library spells each artist ({key: [the ways it's written, newest last]}, by the name's letters), from the songs in the log. Each song keeps
    the name its record printed, so an artist can be written several ways ("Gary D." and "Gary D"). A song whose match was wrong doesn't count."""
    newest = {}
    if os.path.exists(log_path):
        with open(log_path, encoding="utf-8-sig", errors="replace", newline="") as f:
            for n, r in enumerate(csv.DictReader(f, restval="")):
                src = tagwriter.path_key(r.get("src")) or n  # (one song, however its path was written: "D:/Music\Song.mp3" is "D:\Music\Song.mp3")
                if r.get("status") == "ok":
                    newest.pop(src, None)
                    newest[src] = r
                elif (r.get("status") or "").startswith(tagwriter.TAKEN_BACK):
                    newest.pop(src, None)
    spelled = {}
    for r in newest.values():
        remember_spelling(spelled, r.get("artist"))
    return spelled


def remember_spelling(spellings, artist):
    """Note how a song just written spells its artists."""
    for n in (n.strip() for n in NAMES.split(artist or "")):
        if n and name_key(n):
            ways = spellings.setdefault(name_key(n), [])
            if n in ways:
                ways.remove(n)
            ways.append(n)


def remember_in_library(library_keys, name, path):
    library_keys.setdefault(plain(name), path)
    library_keys.setdefault("~" + plain(re.sub(r"\([^()]*\)", "", name)), path)  # a separate key: "A - Song" isn't "A - Song (Club Mix)", only probably the same


def load_library_keys(libs):
    library_keys = {}
    for lib in libs:
        for dp, _, fns in os.walk(lib):
            for fn in fns:
                if fn.lower().endswith((".mp3", ".wav", ".flac", ".m4a")):
                    remember_in_library(library_keys, os.path.splitext(fn)[0], os.path.join(dp, fn))
    return library_keys


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    items_path, out_path, log_path, cache = argv[0:4]
    libs = argv[4:]
    d.CACHE_DIR = cache
    items = json.load(open(items_path, encoding="utf-8"))
    history, library_keys = load_history(log_path), load_library_keys(libs)
    results = []
    for n, it in enumerate(items, 1):
        try:
            r = resolve(it, history, library_keys)
        except Exception as ex:  # noqa: BLE001
            r = {"key": it["key"], "src": it["src"], "file": it["file"], "status": "review",
                 "reasons": [f"lookup error: {ex}"], "notes": []}
        results.append(r)
        print(f"[{n}/{len(items)}] {r['status']:<8} {it['file'][:70]}", flush=True)
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
