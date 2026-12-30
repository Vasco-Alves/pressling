# AGENTS.md — Pressling

Instructions for an AI agent (Claude Code, Codex, Cursor, Gemini CLI, …) helping a person curate their
local music library with this toolkit. Humans: see `README.md`.

## What you are doing

The person has music files (often downloads with messy names and tags). Your job is to turn each one into a
verified library entry: the right artist, title (with the exact mix/version), album, year, genre and cover,
saved as a clean copy in their library folder, with every change logged. You decide only what the
evidence settles; everything else goes to the person as a short, clear question or a "held back" list.

The `pressling` command line does the deterministic work (API lookups, fingerprints, tag writing). You supply judgment:
reading results, spotting wrong matches, choosing which check to run next, and talking to the person.

## Ground rules

1. **Never modify originals.** Source files and the person's existing library are read-only. `pressling write`
   only creates new files under `[paths] library` and appends to the log. The one exception is `pressling apply`,
   which carries out genre changes the person chose in the browser and keeps the old copy.
2. **Never delete without explicit permission** for that specific action. When allowed, move to the
   Recycle Bin / trash, not a permanent delete, and verify the library copy exists first.
3. **Certain or held back.** A song goes into the library only when its identity *and* its version are
   confirmed. Otherwise report it as held back with the reason ("3 mixes on the record, lengths don't decide").
4. **Secrets stay secret.** The Discogs token lives in the `DISCOGS_TOKEN` environment variable or in a `.env` file next to the
   person's settings, which only they create or edit. Never read that file, print the token, or put it in a URL, another file
   or a commit. Never put the person's paths or data into this repository.
5. **Be a good API citizen.** Discogs: about 60 requests/min with a token (the client throttles and caches).
   MusicBrainz: 1 request/s and a descriptive User-Agent. VGMdb blocks automated access: never try to get
   around security checks or CAPTCHAs; ask the person instead.
6. **Nothing fetched to compare is kept, and a better copy never replaces a song by itself.** `pressling better`, `pressling videos` and a link given to
   `pressling same` or `drift` fetch audio only to compare it, with yt-dlp, which is optional, and delete it straight after. While it exists
   it's untrusted data in `[paths] work`: never execute anything from it. Songs are fetched to keep only with the downloader the person set
   under Settings → Better copies, and only what they asked for: a better copy they said yes to, a playlist they asked to bring (**Bring to
   local**), or the links they gave (**Songs from links**). What you find goes to the person: see **Better copies**.
7. **Look before you write.** Check covers visually (contact sheet) and spot-check decisions against the
   person's existing tags. The writer re-reads every file it writes (tags, audio bytes, cover) — read its output.

## First-time setup

When the person says "set this up", or `pressling` isn't installed yet, go through these in order. Say what each piece is for
in a few plain words, skip whatever is already there, and get their OK before installing anything.

1. **Python 3.11 or newer.** Check with `python --version` (`python3` on macOS and Linux; on Windows `py -3 --version` if
   `python` isn't found). To install: Windows `winget install --id Python.Python.3.13 -e`, macOS `brew install python`,
   Debian/Ubuntu `sudo apt install python3 python3-venv`. If winget stops at an agreement prompt, show it to the person and,
   with their OK, add `--accept-source-agreements --accept-package-agreements`. Something you just installed can stay
   invisible to your shell until the whole AI app restarts (on Windows it always does). Ask the person to restart it, then
   carry on: setup skips what's already there.
2. **Pressling.** In this repository's folder, make a virtual environment with the Python command step 1 found, and install into it:
   ```bash
   python -m venv .venv
   .venv/Scripts/python -m pip install -e .   # macOS and Linux: .venv/bin/python -m pip install -e .
   ```
   From then on the command is `.venv/Scripts/pressling` (macOS and Linux: `.venv/bin/pressling`).
3. **See what's missing.** Run `pressling doctor` and work through only what it reports.
4. **ffmpeg with chromaprint**, which the audio fingerprints need. Not every ffmpeg build has it, so trust `pressling doctor`
   rather than the package name. As in step 1, the AI app may need a restart before your shell can see it.
   - Windows: `winget install --id Gyan.FFmpeg -e` (Gyan's full build has chromaprint, its essentials build doesn't).
   - Debian/Ubuntu: `sudo apt install ffmpeg`.
   - macOS: `brew install ffmpeg`, then `pressling doctor`. If chromaprint is missing, the
     [homebrew-ffmpeg tap](https://github.com/homebrew-ffmpeg/homebrew-ffmpeg) offers it as an option; check the current
     flag with `brew options homebrew-ffmpeg/ffmpeg/ffmpeg`.
5. **A Discogs token** (free; it's how songs get looked up). Only the person can do this, and the token must never pass
   through you (ground rule 4).
   - Send them to <https://www.discogs.com/settings/developers>, where a free account is enough, to click **Generate new token**.
   - The easiest way: `pressling doctor` names a folder. Have them make a text file called `.env` there, in **their own** editor,
     with one line: `DISCOGS_TOKEN=their token`.
   - Or as an environment variable, from **their own** terminal window, with their token in place of `PASTE_HERE`:
     - Windows: `setx DISCOGS_TOKEN "PASTE_HERE"`
     - macOS: `echo 'export DISCOGS_TOKEN="PASTE_HERE"' >> ~/.zshrc`
     - Linux: `echo 'export DISCOGS_TOKEN="PASTE_HERE"' >> ~/.bashrc`
   - `pressling doctor` should now say `DISCOGS_TOKEN: set`. With the file, or on Windows, that works straight away. On macOS and
     Linux a shell variable is only seen after a restart, so they may need to restart their AI app.
   - If they paste the token into the chat anyway, don't repeat it or use it. Ask them to generate a new one on Discogs and
     save that one themselves.
6. **Folders.** If `pressling doctor` shows `library (not set)`, run `pressling serve` in the background (it keeps running). The
   page opens on a first-run screen where they pick their library and downloads folders. Let them choose; picking a folder
   never moves any music.
7. **yt-dlp is optional, so ask.** Without it `pressling other` can't look for official YouTube uploads and `videos` doesn't work, so
   some songs get held back that could have been verified, and a better copy can only be left as a link nobody has compared with their file. It's only used to compare: nothing it fetches is kept. To add it: `.venv/Scripts/python -m pip install -e ".[compare]"`
   (macOS and Linux: `.venv/bin/python`).
8. **Finish.** Run `pressling doctor` again; it should end with `OK`. Then tell them it's ready, give them the exact command that
   opens their library later (the full path to `pressling serve` in `.venv`), and say what they can ask for next.

By hand: the same virtual environment as step 2 (a plain `pip install` is refused on recent Linux and with Homebrew's Python),
then `pressling` (the app) asks for the folders and saves them in the person's usual settings. `pressling init` writes an example
`pressling.toml` in the current folder instead, and that file takes over from the usual settings whenever Pressling starts from that
folder, so only use it for a separate setup. Without installing: `python -m pressling ...` with `src` on `PYTHONPATH`. To keep yt-dlp in a
separate Python, set `[ytdlp] python`.

## What the person might ask

- "Curate my new downloads": run `pressling curate`, then do everything under **After Curate**.
- "Open my library": `pressling serve`, in the background.
- "Apply my answers": see **The browser app**.
- "Bring my <playlist> to local": see **Bring to local**.
- "Get these songs" with links: see **Songs from links**.

## The workflow

Start with `pressling curate`, unless the person just pressed **Curate** on the page. It's the plain version of these steps with no AI: it adds
only what it's sure of, marks those notes `matched automatically`, and leaves the rest in the downloads folder, with its reasons and the versions
it found in `curated.json` next to the log. That's a first pass. These steps are how you finish the job: see **After Curate** below.

1. **Parse** — `pressling parse items.json` reads the inbox folders (filenames + existing tags) and prints one
   line per file. Only MP3, FLAC and M4A can be curated: it names any other audio it skipped, so tell the person. Fix bad parses by editing `items.json` (fields: `artist`, `title`, `search_artist`,
   `search_title`, `mix`, `pos_hint`, `year_hint`, `alt_title`, `cat`). Typical fixes: reversed "Title - Artist", labels or
   uploader names glued to the end, vinyl side codes ("B2 Untitled" → title `Untitled`, `pos_hint` `B2`),
   placeholder artists ("Trance - …", "Nightcore - …"). Categories: `candidate`, `mix`, `ost`, `nonmusic`,
   `nightcore`, `done`. Files over 15 minutes are marked `mix` — check them, some are long tracks.
   A year at the very end of a name stays in the title when it follows the title's own words ("Greece 2000" is called that),
   and `alt_title` then holds the title without it ("Analog Mind 1995" is only from 1995). `pressling curate` tries `alt_title`
   by itself when the whole title finds nothing, and only lets the song in when the record is from that year; `pressling resolve`
   doesn't, so when that's the reading you want, put it in `title` and `search_title` yourself.
2. **Resolve** — `pressling resolve items.json out.json` matches every candidate on Discogs and decides tags:
   artist as credited (one joiner), title exactly as listed (mix name included), album per the album rule,
   year = earliest pressing, genre = Discogs *style* by votes across pressings (a specific style beats its
   parent: Hard Trance beats Trance). Status: `ready`, `review` (versions can't be told apart, the file names a
   mix Discogs doesn't list, the length is off by >90 s, no year/style), `notfound`, `dup`.
3. **Check the ready ones** — compare decisions with the person's existing tags and flag disagreements
   (artist/title changes, year ±2, length differences >10 s, albums taken from compilations). Re-check
   "only version on the record" picks when the filename has no mix name: the release found may hold only a
   remix while the original is on another record.
4. **Settle the review ones**
   - `pressling scan items.json` — every pressing and version with lengths (other pressings, compilations,
     spelling variants). Often decides it by length alone.
   - `pressling videos items.json out.json` — fingerprints the file against the YouTube videos Discogs links on
     the release; the video that matches names the version. By elimination is fine when only one version is
     left *and* you have ruled out speed differences (`pressling same`).
   - `pressling same COPY REF` / `pressling drift COPY REF` — same recording? handles speed changes (resamples) and
     cuts (chunk alignment). `REF` is a file or a YouTube link (`videos` lists the `url` of each one it checked). Read `how`:
     "fingerprints match", "chunks align (copy cut or faded)", "same recording; your copy plays 3.4% fast", or "no match".
5. **Not found** — retry `resolve` with the file's existing tags as search terms, and under the name its sound has:
   `pressling acoustid FILE` lists the MusicBrainz recordings AcoustID links the file to, surest first (`score`), with how many
   people linked each (`sources`). That's a name to search under, not proof: people link sounds by hand, and `pressling doctor`
   says whether it's on. Then `pressling other items.json out.json` (MusicBrainz, then official "Provided to YouTube by …" uploads from auto-generated "- Topic" channels —
   their ℗ year is usually the original year). Game and film music: see **Game and film songs** below (`pressling game FILE`
   shows the card Curate would make; `pressling ost` looks up a list of soundtrack files on Discogs).
6. **Covers** — the primary image of the regular release. Skip promo / test pressing / white label / mispress
   images (use the master's main release). Build a contact sheet (e.g. ffmpeg `xstack`) and look at it:
   wrong record, barcodes and back sides happen. If you can't confirm a good one, leave the cover empty rather than guess.
7. **Write** — build `plan.json` (see `examples/plan.example.json`), run `pressling write plan.json --dry-run`,
   then `pressling write plan.json`. Every row in the log keeps the old tags and length next to the new ones.
8. **Better copies** — look for one on every song you check, and leave what you find for the person. See **Better copies** below.
9. **Report** — written songs, genre toss-ups (ties the person can settle by ear; genre changes are cheap),
   held-back songs with reasons, better copies found. A markdown report next to the log works well. Put the questions
   on the page too, or To check stays empty: give each toss-up in `plan.json` a note reading exactly
   `genre toss-up: A / B` (the options from `resolve`'s `genre_options`), and add a line `- **Artist - Title**: reason` to the
   `[paths] review_list` file for each held-back song.
10. **Switching players** — before pointing a player at the new library, list the tracks whose identity
    changed (from the log). Spotify local files match playlist entries by artist + album + title + duration,
    so those tracks must be re-added to playlists; genre, year and cover don't matter for matching.

## After Curate

Curate decides on names and lengths, and only checks that a file plays all the way through (a broken one waits on To check, with a reason that says it's damaged), so what it added is only a first pass. When the person works with you, everything gets the full treatment before you call it done.

**Every song Curate added** (the log marks it `matched automatically` or `picked by you`; the page says Auto-matched):

1. **Tags and metadata.** Compare artist, title and mix, album, year and genre with the Discogs record, as in step 3 above.
2. **Cover.** Check it's the right image, as in step 6 above.
3. **The audio.** Confirm it's that version with `pressling videos` or `pressling same`. The log's notes may say what AcoustID heard:
   "its sound agrees" is one more piece of evidence for it; "its sound is this song" says no more than that (MusicBrainz often lists an edit
   under the song's bare title); "by its sound, AcoustID says …" names something else, so look closer.
4. **A better copy.** Look for one: see **Better copies**.
5. **On Spotify?** If they use it, Check Spotify keeps its likely matches in `spotify_search.json` next to the log. Those are by name and length only, because Spotify gives apps no audio.
   Before saying a song is the same recording, compare it with the official upload ("Provided to YouTube by …"): `pressling same YOUR_FILE "<its link>"`.
6. **Record it.** `pressling verified "Genre/Artist - Title.mp3" --how "what you checked"` turns it into Verified on the page. If something failed, don't mark it: tell the person what's wrong.

The person can also check these themselves on the page's Double-check. **Looks right** writes the same log entry, with `verified: you checked it on the page`: that's their own check, so leave the song as it is unless they ask you to look too. **Not right** is a `wrong` answer (see **The browser app**).

**Every song Curate left** (in `curated.json`, still in the downloads folder): take it through **The workflow**, starting from the reason Curate gave. That includes other sources when Discogs doesn't have the song (step 5). Whatever you can verify gets the same checks before you call it done.
If the person turned on comparing audio (`[curate] compare_audio`), an entry may hold `audio`: how many videos on the record were compared and, under `match`, one that's the same recording from start to finish. Curate never adds a song because of it, and neither should you on that alone: a video can be mislabelled or be another mix from the same record. Use it as one piece of evidence.
With AcoustID on (`pressling doctor` says), an entry may also hold `sound`: the recordings AcoustID links the file to (`heard`, surest first, each with its MusicBrainz `link`) and, under `option`, the version on the record they name. A song whose name found nothing and that was found by its sound says so in its reason. That's evidence too, for the same reason: people link sounds to recordings by hand.

## Game and film songs

Curate never adds a song from a game, a film or a show by itself. It leaves a card on To check that says how it would go in: in
`curated.json` the entry's `record` has `game`, `folder` (`Game OST/<Game>` or `Movie & TV OST/<Show>`), `kind`, `wiki` and the genre
(`Video Game Music` or `Soundtrack`), and each option an `id` starting `game|` and a `why`. Its rules:
- Who made the track comes only from a source that lists that very track: the soundtrack on Discogs, at a length that agrees with the file's,
  or the official "Provided to YouTube by …" upload whose album is the soundtrack. Wikipedia gives only the game's name, year and cover; its
  composers say nothing about one track (Need for Speed II's page names three people, and none of them made "Menu").
- With nothing confirming it, the card offers `<Game> OST - <Track>`, the naming for that case.
- When two games go by the name and the file doesn't say which, it asks instead of choosing.
- A near name ("Menu" for "Main Menu") counts only at the file's length; with no length on Discogs the card only mentions it, for you
  to weigh. A pressing with no length doesn't count when another pressing of the same record lists the track at another length.

When the person works with you, **check every game card before they pick**:
1. Open its sources: the Discogs record, the official upload, the Wikipedia page. Is it this game, this edition, this year?
2. Is the credit right for this track? Look further where you can. VGMdb is the best source for game music but blocks automated browsing,
   so read it through the person's own browser if they let you. `pressling same FILE "<official upload>"` says whether the file is that recording.
3. Tell the person what you found, above all where you disagree with the card, and let them pick on the page. If they ask you to answer for
   them: `pick` with the option's `id` as the note; `identify` with `Artist - Title` puts it in as typed, where the card says; `game` with the
   game's name looks it up again as music from that game.

`pressling game FILE [--game NAME]` prints the card Curate would make for one file, as JSON.

## Better copies

Checking a song includes asking whether a better recording of it exists: first the YouTube videos linked on its Discogs page, then other official uploads. Whatever you find, **the person's file stays as it is until they say otherwise.** (If someone tells you to swap verified copies in without asking, do that, and note it in their rules file.)

1. **Look.** Run `pressling better items.json out.json` with one entry per song: `{"key": "1", "src": "<the file>", "artist": "...", "title": "...", "release": 123, "master": 456, "target_secs": 300, "reason": "low quality"}`.
   The ids come from the song's Discogs link in the log (for a link to a master, `pressling discogs master <id>` gives its `main_release`). Both can be null for a song Discogs doesn't have, and then only a YouTube search is tried. `target_secs` is the record's length, or null if it lists none. Add `"tries": 6` to compare more than the first 3 candidates.
   `"low quality"` asks for better sound: the same recording at that length with clearly more content above 16 kHz. Any other reason (`"cut short"`, `"wrong speed"`) asks only for the same recording at that length.
2. **Without yt-dlp** nothing can be fetched or compared. `better` still lists the Discogs-linked videos whose title and length fit, under `tried` with an `error` each, and the link is `https://www.youtube.com/watch?v=<id>`. Those are guesses, and so is anything you find with your own web search.
3. **Leave it on To check**, where the person can open the link or ignore it: `pressling maybe-better "Genre/Artist - Title.mp3" "<link>" --why "official upload; yours is 128 kbps"`. Add `--checked` only if `better` accepted that copy (its `accepted` entry has the `url`). One link per song: a second replaces the first.
4. **If they say yes** (a `better` answer with the link as its note, or they tell you):
   - If they set up **Settings → Better copies** (their own downloader, or yt-dlp), `pressling swap "Genre/Artist - Title.mp3" "<link>"` fetches it and does everything below; the page's **Use found version** does the same. Otherwise get the file from the person (or use their own downloader if they've told you to), and run `pressling swap "Genre/Artist - Title.mp3" --file <the copy> --why "..."`.
   - `swap` only goes ahead when the copy is the same recording (by fingerprint) and not worse above 16 kHz, and when the song's name is the one its tags give. It moves the old copy to the `Set aside` folder next to the log (nothing is deleted), writes the new one with the song's same tags, cover, name and folder, logs it with the original as `src` and with what the old row said about the song (Auto-matched until someone checks it, a genre question, unverified), and takes the link and the answer off To check. On any doubt it changes nothing and says why.
     It works while the song plays in the app: the music doesn't stop, and the player goes on from the same place with the new copy once the page reads the library again (at once after **Use found version**; after `swap`, at the page's next **Read the library again** or answer). If another program has the file open (a player, say), it can't be moved: `swap` says so and changes nothing, so ask the person to close it there and run it again.
   - If the length changed, tell them: Spotify matches local files by length too, so playlist entries for that song need adding again.

## Bring to local

The songs in the person's Spotify playlists that they don't have as files can be fetched from their official uploads, the copies YouTube makes from what each song's distributor delivers (the same files Spotify streams).

- On the page it's **Get songs**: each playlist with its **Bring** button, and under Fetched lately what became of each song fetched, from links too.
- `pressling bring` lists each playlist, as their last **Check Spotify** found it, with how many of its songs are left to bring. `pressling bring "<playlist>" --list` lists those songs and what became of the ones brought before. A playlist can be named by its letters alone: "Rave Master Mix" is "💊 Rave Master Mix 💊".
- `pressling bring "<playlist>"` fetches them one at a time, with the downloader set under **Settings → Better copies**, into their first downloads folder as "Artist - Title (Version)". Then run `pressling curate` and do everything under **After Curate**, as for any download. `--most N` brings a few, and `--dry-run` only finds the uploads.
- These are real downloads and slow (about half a minute a song): bring only what the person asked for, and ask before a big playlist.
- Only an official upload is taken: one that names the song, its artist and its version, and is as long as Spotify's to within 3 s. A song with none is left, with the reason, and looked for again after a month. Never fetch such a song some other way unless the person asks: a fan upload can be sped up, cut or another mix.
- A song in the library that was brought from Spotify is linked to its Spotify track through `brought.json` and the log, whatever it's called. Its playlists play it, Check Spotify and Send to Spotify count Spotify's own copy as the song being there, and Add to playlist says "Spotify's own copy is in it" (into the others it adds that copy itself, through Spotify). Don't put such a song on the to-do for a playlist that already streams it: that would put it in twice.
- Each song is fetched once: `brought.json`, next to the log, remembers it by its Spotify track (by its name and length in a playlist kept by an older Pressling), whatever became of it, along with what its official upload says about its release.
- Curate looks a brought song up on Discogs like any download. Spotify's names say things no record does, and Curate reads past them: "Remastered" (the record's recording, remastered: the notes say so; "Original Remastered" is the original, and in "Club Mix - Remastered 2009" the year is the remaster's), a remix's year when the record is from that year ("Goldener Raver (1995 Remix) (Rave Mix)" is the Rave Mix of the 1995 single), and a cut only a record's other pressing lists (Push's Universal Nation at 3:46 is the Radio Edit of the CD maxi-single, not on the 12-inch). It also looks up the album the upload is from, since a search for the song can bring back only later singles (Bob Marley's Natural Mystic and Three Little Birds are on Exodus of 1977, not on their singles of 1982 and 1980), and takes it when it has the song at the file's length (Kanye West's Through The Wire is 3:41 on The College Dropout; the single has three versions and no lengths). Only for a file that names no mix (Joachim Witt's Goldener Raver (1995 Remix) is a bonus on a reissue of Silberblick of 1980), when the record found has no version it can tell is the file's, or another edit, and not for a single's one version that lists no length (Alborosie's Herbalist 7" of 2006, before Soul Pirate); and only an album from no more than two years after that record, that credits all the song's artists (Shaggy & Rik Rok's It Wasn't Me, not Shaggy's Hot Shot) and isn't a remix edition. The title loses a remaster's words ("Big Poppa (2005 Remaster)" is Big Poppa) and has the record's round brackets for Spotify's square ones ("[It Goes Like] Nanana" is Peggy Gou's "(It Goes Like) Nanana").
- When Discogs doesn't have it, lists another cut, or has it only on a compilation, Curate adds it from its official upload instead: Spotify's credit spelled as the release spells it (a name in a store's capitals as the library writes it: "NOSTRUM" is Nostrum, while "REXANTHONY", written so in the library, stays), the release's title, album (without a store's " - EP") and release year, the upload as its link, and the release's art. The credit leaves out the label Spotify adds to tell two artists of one name apart ("Tim Taylor (Missile Records)") and the remixers the title names: a remixer stays in the mix's name. When Discogs has the song's own record with that version, the link and the cover are the record's. When the record Discogs found doesn't list the song, or it found none, the release the upload is from is looked for on Discogs by its name, since a search for the song can miss it: its page is the link, and when it's the artist's own (IOSYS's album 東方乙女囃子, though Discogs calls it a compilation), its cover and year count too. A compilation of several artists counts only when Discogs has nothing else of the song (DJ Sharpnel's Take Cover is on Mokum's Fucking Hardcore Tokyo), and gives only the link: its art and year aren't the song's (Code 38's Vision (Hardtrance 1997 Mix) is on a compilation of 2008). The album keeps the upload's spelling. There's no album when the release is a single: named after the song, after its songs ("Song / Other Song"), or a single Discogs knows by that title (a B-side's single is named after the A-side). A release named after the song keeps its title as the album when it's the record Discogs found, from the same year, and Discogs says that's an EP (Lilly Palmer's We Control is an EP of four, named after the first; a Fall From The Sky of 2009 isn't RomancePlanet's single of 2023). A compilation's title and art go when Discogs has the song's own record with that version at about its length: that record's album and cover are the song's (Franchino's 999 single has the Imperiale Remix at 6:42; the 5:44 cut Spotify calls that is the E.P.N. 6 compilation's own). The log's notes say so ("the official upload of a song brought from Spotify"). In **After Curate**, check these as well:
  - The year: Curate takes the earliest of the release date, a year in the title (not a remaster's), the Discogs record it found when that lists the very mix, the earliest release Discogs has under the upload's album name with that very version on it, and the copyright line (not for a rework). Gigi D'Agostino's Tanzen Vision remix came out on Tecno Fes in 2000, though its upload is a 2016 reissue; Discogs writes Hydraulix 09 as Hydraulix 9, and Yellow Base as The Yellow Base. A cut of a mix the record lists is that mix (Cenith X's Legend B Video Cut, of the record's Legend B. Remix), and so is one spelled a letter apart (the Flotation Mix, the record's Floatation Mix). What's left is the upload's date, which can be a reissue's: look for the original on Discogs when the notes give no record (a radio edit only a later compilation has, say: Aqualite's Outback 98 is on Waterworld in 1998 in other mixes).
  - A brought song the lookup takes for one already in the library is compared by its sound: the very same recording waits on To check as "The same recording as your …" (nothing to add; the person can mark it Not worth keeping), and its Spotify track then counts the library copy. One only named like a song of yours ("To Another Galaxy" beside your "To Another Galaxy (Galaxy Mix)") that sounds different goes in as the record has it, noted "not the same recording as your …".
  - A name Discogs spells otherwise (a remastered mix, say) can be written again in the record's words, as long as the fingerprint matches its video.
  - The genre is a guess when the notes say "the genre is a guess from the playlist it came from": the person picks it on the page. A genre of the playlist's counts only with three songs of yours, and a tenth of the playlist's songs of yours, the ones the run added from it included: Smokin' had two, U96's and Safri Duo's, both Trance, and its fifty reggae songs had Trance offered. A compilation's styles are its own, not the song's, so they come after the artist's genre in the library and the playlist's (Gusted's Jet Plane is Dance-pop only on Techno Rave 2023). The artist's genre in the library comes first even when the compilation is where the upload is from (Yatsuzaki DJ Sharpnel Megamax is J-Core, like DJ Sharpnel's others, not the compilation's Happy Hardcore).
  - A song whose official upload is from a DJ's mix (by its name, "Continuous DJ Mix", "- The Mix", "Mixed by", or because Discogs calls a release of that title Mixed) waits on To check, unless its record has the song at that length, or a record that isn't a mix has it whole at that length (USAO's Tano*C Megamix closes the third mix CD of Tano*C Extra, which lists no lengths, and USAO Best has it at 6:08): it's cut where the mix moves on (Underground Resistance's The Seawolf is 2:14 on Nocturbulous Behavior - The Mix, 5:50 on its record). The full version is usually what's wanted; ask. When the song's artist has releases of that title, only theirs count: rave tapes called Uprising, mixed by DJs, once made Bob Marley's album look like a mix.

## Songs from links

The person can paste links to songs on the page's **Get songs** or give them to you. `pressling get LINK ...` (or `--from FILE`, a text
file with links in it) fetches each link's song with the downloader set under **Settings → Better copies** into their first downloads folder, one at a
time. Then run `pressling curate` and do everything under **After Curate**, as for any download.

- One song per link. A link from inside a playlist or a YouTube Mix (`list=`, `start_radio=`) fetches only the song it points at, and a link to a
  whole playlist, album, channel or profile is left out, with the reason. A link that still brings back several songs keeps none of them.
- A song is saved under its video's title, and an official upload's "- Topic" channel adds the artist ("Rexanthony - Polaris Dream"). With no
  title to go by (a video YouTube won't describe), it keeps the name the downloader gave it. Curate reads past the rest ("[HQ]", uploader junk).
- Each song is fetched once: `fetched.json`, next to the log, remembers it by the song its link points at (its `file` and `link`), and a song
  brought from Spotify from that very upload counts too. So does a song in the library whose log row says `downloaded from` that link, followed
  through the log to where it is now ("In your library already, as …"). `--again` fetches it anyway; `--dry-run` only says which song each link is and what
  it would be called.
- Unlike **Bring to local**, a link can be anything the person chose: a fan upload, sped up, cut or another mix. Curate and your checks decide
  whether it goes in, as for any download: compare it with the record (`videos`, `same`) and hold it back when it isn't the version it says it is.
- Fetch only what the person asked for, and ask before a long list: each song takes about half a minute.

## The browser app

If your AI app has its own browser (the Claude desktop app's Browser pane, for example), open the page there, beside the conversation. You and the person then look at the same cards, and you can check how a change really looks. Reading the page is fine. Answering on it is theirs: don't click their answers for them unless they ask.

`pressling serve` gives the person a local page to explore the library and answer what only ears can settle. It's a music player
first: the Curator (Curate, To check, Get songs, Progress, Double-check) and Spotify are extras, turned on or off under Settings → Extras
(`[extras] curator` and `spotify` in `pressling.toml`; with no choice made, the Curator is on when there's a downloads folder or a log,
and Spotify once it's set up or has been checked). Off only hides that part of the page: the commands still work, so if the person
asks you to curate with the Curator off, say they'll see the results once they turn it on. With no config
it opens on a first-run screen where they pick their library folder and, if they like, a downloads folder; that saves `pressling.toml` to the per-user
location, `pressling/pressling.toml` (`--config` or `$PRESSLING_CONFIG` override it; settings made before 0.1.8, in
`music-curator/curator.toml`, are still found), and every command then finds it. To change folders, use its Settings page. It reads the
library, the log and (optional `[paths]` keys) a `review` folder and a `review_list` Markdown file with one
`- **Artist - Title**: reason` per song. The page never changes music (Looks right on Double-check only writes its check in the log); answers land in `decisions.json` next to the log, keyed
`<kind>:<area>/<relative path>`, and `pressling decisions` lists them. Play counts land in `plays.json` beside it, keyed by artist and title, so a count follows a song to another folder or a better copy. Each entry also has the time of each play since 0.1.47 (`times`) and what was known of the ones before (`earlier`, their first and last): the page's History reads them, so keep both if you ever edit an entry. Playlists made in the app are in `own_playlists.json`, keyed the same way: if you change a song's artist or title, it shows as not here in those playlists, so tell the person. A smart playlist there has no songs, only `smart`: its `rules` (the Songs page's filters, as its link writes them), its `sort` (`plays:-1`) and maybe `most`. The page works out which songs fit, so Save as files and Send to Spotify take its songs from the page. Change its rules with the person's say-so only, and never add songs to it by hand.

To act on them, run `pressling apply --dry-run`, show the person what it would do, and after their OK run `pressling apply`. Nothing
is deleted: old copies go to a `Set aside` folder next to the log, and every change is logged. The page's **Curate** button does the same work (and, if the person ticks the box, the `drop` answers too), so answers may already be done by the time you look.

Every style Discogs lists for a record is in `styles.json` next to the log, per record, filled by Curate or `pressling genres`. The page shows them and finds songs under them; the file's tag and folder still get the one genre.

- `genre`: `apply` does it. It changes the genre tag and nothing else, moves the song to the new genre's folder unless it's kept
  elsewhere (a soundtrack folder, say), and retires the question. Spotify matching doesn't depend on the genre or the folder. It works on
  MP3, FLAC and M4A files in the library; anything it can't do is reported as "not done" and stays on the list.
- `drop` (the page's "Not worth keeping"): `apply` moves these to `Set aside` only with `--set-aside`. Name the songs and ask first.
- `wrong` (kind `auto`, the page's "Not right" on Double-check): the person says Curate's match is wrong, and the note may say why. `apply` and the page's
  Curate take the copy out of the library: to `Set aside` while the original is still in the downloads folder, or else back to that folder under its
  old name. The log row says `removed: not right`, and from then on Curate holds the song on To check with the note. It's never added again by
  itself, only by the person's pick or by your verified write. Treat it as a song Curate left.
- `keep`: nothing to do. The entry stays; it marks the question as answered.
- `identify`: the person's note says what the song is. Research it like any other song; write it only once it's verified. `pressling curate` also acts on a note written as `Artist - Title`.
- `game` (the page's It's game music…, or It's from a game or film… under I know what this is…): the person says the song is music from the game, film or show the note names. `pressling curate` looks it up as such and leaves a card (see **Game and film songs**).
- `stream` (kind `spotify`): the person listened and added Spotify's version to playlists, from the page. Nothing to do; a `drop` noted "On Spotify" says their file isn't needed, and it only moves with `apply --set-aside`, on their OK.
- `pick`: the person chose a version from the ones in `curated.json` (the note is its id), or how a game song goes in (an id starting `game|`). `pressling curate` writes it; run that, or write the same version yourself.
- `add`: the person wants this song in the playlists the note names, one per line (from `pressling suggest`). `apply` lists these. Spotify doesn't let apps
  add local files, so they drag those in and click Added on the page's Playlists tab (`added` needs nothing from you); running `suggest` again
  with a newer playlist snapshot clears the ones that have arrived. Arrived means the playlist has the song under its own artist and name, mix and all:
  another version of it in the playlist doesn't count, here or in Check Spotify.
- `recheck`, `better`, `cover`, `flag`: follow the note, and ask before deleting anything. `apply` lists these and leaves them to you. A `better` answer whose note is a link means they want that copy: see **Better copies**.

Remove an entry you handled yourself (other than `keep`) once it's done; `apply` removes its own. Edit `decisions.json` with a
JSON-aware tool: if it stops being valid JSON, the page refuses to save answers until it's repaired.

## Lessons learned (real cases)

- **Nightcore and speed checks.** Compare ~10-second pieces in speed steps of 0.4% or less. A whole-track comparison
  in 2% steps misses a real match when the speed falls between two steps; a true match lines up in every piece, a cover
  of the same song only in a few.
- **Sped-up rips.** Many uploads play 3–8% fast (turntable pitch +8%). "Shorter than the record" can mean
  faster, not cut. `same` estimates the speed from how fast matched chunks advance and resamples. An uploader can go further
  than a turntable: an upload of Charanjit Singh's Raga Bhairavi was pitched down 14.5% to its uploader's liking, and none of its
  pieces was found as it was. `same` undoes up to 20% slow or 25% fast, going by the length when no piece is found.
- **Sped up with the pitch kept.** Some uploads change the tempo and keep the pitch (a key lock), so undoing them like a
  turntable fails. `same` then undoes the tempo alone and says so ("plays 9.0% fast with its pitch kept"). Samarkande's
  Daydream was one, and an edit a minute shorter too. That track repeats itself, so pieces of the edit were found in
  earlier repeats, out of order. `same` counts a copy as edited "in pieces" when at least half of it is found in
  stretches of 40 s or more and one of them, a minute or longer, matches closely. A track that only shares a loop
  (Acid Ted 2000 and Respec', the two sides of one record) is found at one place over and over, so it doesn't pass.
- **Clips.** `same` gets the speed from the matched pieces or the length ratio. A 90-second clip gives neither, so a
  fast clip isn't recognised (M.C.D.'s L'Ennemi, 5% fast): sweep the speeds by hand for those.
- **DJ-mix segments.** A file that exactly matches a track length on a *mixed* compilation is a mix cut
  (often pitched up). The full version is usually wanted; ask. A brought song whose official upload is from a DJ mix
  waits on To check for the same reason (see **Bring to local**). Not every mixed compilation says so in its name
  (Brain Compilation, Vol. 4 doesn't, and Discogs doesn't call it Mixed): an upload from a compilation much shorter
  than every version on the record is worth a listen. A release of several artists that Discogs calls only Mixed is a
  compilation however many tracks it has: Tano*C Extra, three mix CDs of 75 songs, once went in as an EP by its count of tracks.
- **Titles that end in a space.** Discogs' titles can end in one ("Ibun Denshou A La Carte "): album titles are trimmed,
  as track titles were.
- **Spelling and naming.** Discogs varies: Doctor/Doktor, Millenium/Millennium, "Meteor 7 Mix" vs "Meteor Seven
  Remix", "Kai Tracid Mix" vs "Kai Tracid Cut". Several acts can share a name (Discogs adds "(2)"; strip it).
  Search variants with `scan`.
- **Apostrophes.** Discogs's search finds "L'Ennemi" but not "L' Ennemi" (a file name's spacing) or "L’Ennemi" (a curly
  apostrophe), and an artist-and-track search finds none of them. That made M.C.D.'s Tempora E.P. look absent from
  Discogs. Searches now try the title as written, then as records write it (`discogs.spellings`).
- **Pressings without lengths.** A vinyl often lists no lengths and its CD does. With no length to go by, a 90-second
  clip passed for the whole song; `resolve` now takes the length from the master or another pressing.
- **Cuts only one pressing lists.** A radio edit is often only on the CD single. When the pressing read first has no
  version at the file's length, `resolve` reads up to 8 more of the record's pressings (CDs first) for one within 3 s,
  and takes it when they agree on one (names that only say the same cut two ways, "Radio Edit" and "Original Radio
  Mix", count as one, and so do the song's bare name and "Original Mix": Eli Brown's Escape is "Escape" at 3:10 on the
  EP's FLAC and "Escape (Original Mix)" at 3:11 on its WAV; the name most pressings give wins). A record whose first pressing writes the title its own way
  ("Song - Pump It" on a tape) gets two more pressings read before it's given up, and a mix found on a later record is
  looked for on an earlier one's other pressings first (Tokyo Ghetto Pussy's radio edit is on the 1994 CD single).
  Only pressings from the record's first year or the next count: a reissue names and cuts songs its own way (Polaris
  Dream's 2006 download calls its 4:53 cut the Radio Version), and the year stays the record's.
- **Mixes by name.** A mix the file names exactly comes before one only like it ("Original Vocal Radio Edit" is loosely
  an "Original Vocal Radio Remix" too: `resolve.names_the_mix`), and is looked for on other pressings before a loose
  match is taken. A pressing named after the mix is read first, and gives the mix its year: Thomas Schumacher's remix of
  The House Of House is a 2019 single, though the song is from 1994. The search brings back 50 pressings at most, so of
  the records the song was found on, the master's own list of its pressings is read too (three pages of a hundred):
  Charlotte de Witte & Enrico Sangiuliano's remix of The Age Of Love is a 2021 single filed under the record of 1990,
  one of its 148 pressings. A remix single has its own link, and its own styles for the genre. A year in a brought song's name ("(1994 Remix By
  Thomas Schumacher)", released 2023) counts only when no record has that very version.
- **B-sides of singles featuring someone.** Discogs often credits only the record: "Jam & Spoon Feat. Plavka". The
  featured singer belongs to the song the record is named after; another song on it with no credit of its own is
  credited without them, unless the file names them too.
- **Guests credited on the track only.** Discogs may list a track's guest only among the people on it ("Tab K,
  Featuring, Vocals" on Chris Liberator & Sam DFL's Wall Of Acid), not among its artists: `resolve` credits whoever a
  track's own credits say it features. The star Discogs puts after a name printed its own way goes: "A*S*Y*S*" is
  A*S*Y*S.
- **The first pressing names it.** A search can find only a reissue or a promo of a record, and those spell titles
  their own way: Hardfloor's 2001 remaster has "Lost In The Silverbox", the album of 1993 "Lost In The Silver Box";
  Shaft Punk's promo has "Squat Rock", the record "Squatt Rock". `resolve` reads the record's first regular pressing
  for that track (a letter or two apart, at the same place) and takes its spelling and year, noting "named as on its
  first pressing". Only a pressing credited to the same artists, or to them and more (Chicane's Saltwater is Chicane
  Featuring Maire Brennan's on its records of 1999, Chicane's alone on a US 12" of 2000), with the track within 10 s of
  the one found: Trope's Amphetamine came out a year before as Drax's (another name of its maker's), and Da Hool's
  Original Radio Edit is 3:14 on the single of 1997 and 3:32 on the one of 2001. The same cut by another cut's name
  counts too: a later CD's Original Radio Edit can be the first one's Original Radio Mix.
- **The song on another record.** When the record found first has no version at the file's length, another record
  found for the song may have it: Nostrum's Baby is 6:18 at most on the Baby remixes CD, and 8:14 on EP 4. Only a
  record from within two years of the first, and no live one (Planet Fuse's Best Of of 2020 has a radio cut of a song
  of 1995), and not when a pressing of the song's own record lists a version near the file's length (Rexanthony's
  Polaris Dream CD single has the Radio Version at 4:50: a 4:54 copy is that, not the 4:56 one on the album of 1996).
  Nor one whose track credits fewer of the song's artists than the record found: Shaggy & Rik Rok's It Wasn't Me isn't
  Shaggy's album Hot Shot's. The track's own credit counts: A$AP Rocky's Testing has Praise The Lord featuring Skepta.
- **Only remixes.** A file that names no mix isn't a remix just because one is as long as it: the remixes 12" of
  Raver's Nature's Bring Me Noise! has the Sharam-Mix at 5:32, and the CD maxi-single has the song itself at 5:32. When
  the pressing read lists only remixes of the song, the song is looked for at the file's length on the record's other
  pressings, then on another record. Without it, the file waits, whatever the length.
- **A record of only remixes isn't the song's own.** Discogs can name remixes like notes, with the remixer only among the
  credits: IOSYS's ごっすんリミックス アイン is thirteen remixes of 魔理沙は大変なものを盗んでいきました ("(Detroit Marisa City)" and
  the like), one about as long as the song, and a brought copy of the song took its link and cover. A remix counts only
  when the file names it as the record does.
- **Remixes filed under an old song.** Hardfloor's edit of Mory Kanté's Yéké Yéké is on the 1995 CD single, which
  Discogs files under the song of 1987. A remix found only on a pressing from years after the record has that
  pressing's year, and so has one on a release of the record's remixes the year after it (Josh Wink's Dex & Jonesey's
  Higher Stated Mix is on the '96 Remixes of the record of 1995; The Montini Experience's Timo Maas + Gary D remix is
  from 1996).
- **Records of several artists.** When Discogs has a song only on records of several artists, an EP or a single of
  theirs is read before compilations (DJ Mellow-D's Move Your Feet is on the EDM Allstars EP). A brought song found
  only on a compilation goes in from its official upload. Discogs calls some of an artist's own pressings
  compilations (Rob Acid's Acid Chronicles as a download): with another pressing of that record found, they count as it.
- **A search for the song can miss its release.** Discogs' search for an artist and a track found no record of DJ
  Sharpnel's Take Cover, though it's track 4 of Fucking Hardcore Tokyo, and none of IOSYS's song on their album
  東方乙女囃子 (a circle's album, which Discogs calls a compilation). A brought song's upload names its release: when the
  record found doesn't list the song, that's looked for by its title. The artist's own gives the link, the year and the
  cover; a compilation of several artists only the link, and only when Discogs has nothing else of the song.
- **Names a file can't hold.** "A*S*Y*S" is "ASYS" in a file name, and Discogs finds the artist only the first way:
  a brought song is looked up under its artist as Spotify spells it, then as the file does.
- **Popular artists.** The first pass fetches only the 3 earliest masters; artists with many releases can hide
  the right record. `scan` looks wider.
- **Uploader junk.** YouTube channel names end up as the artist tag; video titles carry "(Acid 1996)",
  "(CLASSIC 1994)", catalog numbers and "320 Kbps". None of it belongs in tags or filenames.
- **A music note for a dash.** An upload of DJ Sharpnel's Apetenodytes Disco Type.4.0 is called "APETENODYTES DISCO TYPE.4.0 ♪ DJ SHARPNEL":
  the title, a music note, the artist. In a name with no " - ", a note between two names, with a space on each side, counts as the dash, and the
  name turned round finds the song. A note at either end, or with no space beside it, is part of the name.
- **Mislabels.** Trance tracks are often uploaded under famous DJs' names. Fingerprint against official uploads
  before trusting an artist you can't find.
- **What AcoustID hears.** Over a library of 1,032 verified songs, AcoustID knew 596 (58%) and agreed with 493 of
  those (83%). What it said otherwise was mostly naming: MusicBrainz lists edits under the song's bare title (DJ E.B.O.'s
  One More (T Edit) is "One More" there), prints credits its own way ("Wink" for Josh Wink, "Hiscore" for High Score)
  and files game music under its composers. A few sounds were linked to the wrong recording by hand (House Of
  Insanity's Make A Start as a self-help audiobook's Track02). So what it says is a reason to look closer, never to
  hold a song back, and a version is marked from its sound only when the recording's title names one.
- **Special pressings.** Promos, test pressings and mispresses can have different tracklists and images;
  take album and cover from the regular release. What most pressings call a record, it is: `resolve` reads what the
  record's other pressings of that very title from its first years say they are. Eli Brown's Believe has three tracks,
  and only its FLAC says EP: an EP. Party Animals' Have You Ever Been Mellow? is a single on six pressings and an EP on
  one: a single. A 12" that says nothing still goes by its tracks, whatever its CD calls itself, and against a pressing
  that says single, one that says nothing counts as what its tracks make it. Acidphase's Innocence is a CD that says
  Maxi-Single and two 12"s of four songs that say nothing: the title track, found at its length on the CD, went in as a
  single while the other two were on the EP, and now all three are on Innocence. With one pressing each way (3 Steps
  Ahead's Drop It) the pressing read still decides. The main release doesn't: Groove Zone's Eisbaer would be an EP by
  its main 12", though most of its pressings say single.
- **Styles are per release.** An album listing Hip Hop and Trance doesn't make every track Hip Hop. Nor do a record's
  remix releases give the song theirs: Gorillaz's New Gold is Indie Pop, and Tech House only as Dom Dolla's remix.
- **A stray style.** A kind of a style only a pressing or two say doesn't take its parent's place: Darude's Feel The
  Beat is Trance on 29 of its 34 pressings and Hard Trance on 3, so it's Trance (it was UK Garage, which 3 say). One
  that more say counts its whole family: Rank 1's Breathing is Progressive Trance, not the Breaks of 6 pressings. A
  brought song goes by your rules' pick too, your library's genre for its artist included (Kai Tracid's Too Many Times
  is Acid, like his Destructions), and a toss-up is between the styles tied for first.
- **Nobody in particular.** Discogs credits an anonymous record to Unknown Artist, a compilation to Various, and a record
  with no artist to No Artist. That's no one, so the genre one such song has says nothing about the next: Blue Man
  Records' Mobular, a white label of 1996 whose record lists Abstract, Techno, Minimal and Acid alike, went in as Acid
  with no question because another anonymous record in the library is Acid. Such a song's tie is a toss-up.
- **The song's own record.** Promo samplers, advance copies, bootlegs, acetates and a CD-ROM edition aren't it: a
  record with a regular pressing is read first (Armin van Buuren's album Imagine, not Imagine (Sampler 2); U96's
  Club Bizarre, not its interactive CD-ROM), and one the search found only a promo of counts if its master lists a
  regular pressing (Shaft Punk's Squatt Rock of 1998). Of one year, the record named after the song comes first
  (Phenomania's single Jayjo, not their 12" He Chilled Out). A song of several artists is looked for first on records,
  and pressings, that credit them all: Taucher, Torsten Stenzel & York's Atlantis is from 2024, not Taucher's of 1993,
  and Fine Without You is Armin van Buuren & Jennifer Rene's single, not only his album Imagine. The song's own record
  from about then comes first all the same: Re-Con & Demand's Like A Rainbow is their single of 2010, though Spotify
  and their album of 2011 credit Mandy Edge too. A pressing named after the mix, read first, gives the mix its year:
  Lightforce & KSN's Join Me (Schranz Rework) is from 2025, though Discogs files it under the song of 2000.
- **Promos.** A promo from years before a record's first regular pressing doesn't date it: Alborosie's Soul Pirate is
  of 2008, its promo pack of 2006 (when the search finds only the promo, the master's list of pressings says). And a
  promo's name for the song itself isn't a version: Alok's Hear Me Now (Original Version) is only on a promo CD-R; the
  record and Spotify call it Hear Me Now.
- **Old artists' albums.** Discogs' search for a track of an old artist brings back mostly singles, and albums with
  no year or only as reissues: Steely Dan's Can't Buy A Thrill came back with no year, Kanye West's The College Dropout
  as a reissue of 2022. A record's year is then its master's. A brought song's upload names its album, which is
  looked up too (see **Bring to local**), but not when that's a compilation. So check the record of every old song:
  singles of the 1960s and 70s list no lengths, and Stir It Up (its upload is from Legend) and One Love went in as the
  Wailers' ska and rocksteady singles, not as Catch A Fire's and Exodus's. Curate still holds Waiting In Vain and Could
  You Be Loved: the pressings Discogs gives don't list them at their uploads' lengths.
- **The song before its dub.** A file that names no mix is the song itself when the record has it and a dub at about
  that length: Peggy Gou's (It Goes Like) Nanana is 6:07, its Nanadub 6:06.
- **Empty downloads.** A downloader can hand back an empty file (Bob Marley's Get Up, Stand Up, 0 bytes): Bring and
  Get songs don't keep it, and Curate holds one as empty, not as "185 s shorter than the record".
- **Refused downloads.** YouTube refuses a download now and then ("HTTP Error 403: Forbidden") and gives the same one moments later:
  Nico's Anouk was refused twice in 20 s and came 15 s after that. yt-dlp doesn't try again after that error, so every fetch (a swap, Bring,
  Get songs, and those only to compare) asks up to four times in about a minute. A sign-in, age or bot check isn't asked again: that's for
  the person. When nothing comes, the message gives the downloader's own error, wherever it prints it. If refusals go on, yt-dlp
  probably needs an update: say so, and let the person do it.
- **A remix on later pressings.** Reflekt's Need To Feel Loved has the Adam K & Soha Vocal Mix only on its pressings
  of 2009, titled like the forty of 2004 and 2005: when no pressing read lists the mix, a search for that very mix
  finds the ones that do, and it has their year. An upload's date (often the song's) never comes before a mix the
  record names: For An Angel's PvD Angel In Heaven Radio Edit is from 1998, though Spotify dates it 1994. Nor does
  one from before songs came out as downloads (2004): that's a reissue's or a guess (Air Liquide's upload says 1970).
- **The title a record goes by.** A coloured vinyl can have a title of its own ("The Final Solution EP Incl. 4 Mixes
  Of MusicMaker"): the album is the main release's title when that has the same songs. Only a title no other
  pressing has: Yves Deruyter's Rave City is that on six pressings, though its main release, the first 12", says "III".
  An upload's album loses the store's words for it: "Behind The Sun (Deluxe Version) (Remastered)" is Behind The Sun.
- **A cut named two ways.** A file's mix that only says how it was cut is the record's cut at the file's length,
  the vocal one if the file says so, when no pressing lists the file's name for it: Spotify's Radio Vocal Edit of
  Rank 1's Airwave is the Original Vocal Edit on one pressing (and the Radio Vocal Edit on another). A subtitle in brackets is part of a name, not a mix ("RAMelia (Tribute To Amelia)"), unless the
  record lists it (Accuface's "Tunnel Trance Force Full Length" is a version), and a part is
  looked for as records number it ("Ayla, Pt. 2" is "Ayla Part II"). Pressings disagree as well: Greece 2000's radio
  cut is the Original Radio Mix, Original Radio Edit or Radio Edit depending on the CD, and the first one read wins.
- **Names as printed.** Credits are as printed ("DJ Mangoo", "Maskara Onda", "Wink" for Josh Wink), and another name
  ("3 Drives On A Vinyl" for Three Drives) still counts as the artist. The name itself goes in when the print only
  writes it another way ("Cosmᴉc Gate", "Kamasutra™", "Spect-®", "A&E Dept" for A+E Dept: the person wanted one act under
  one name, as their remix of 1996 prints it), and when it gives only the name's first word or adds
  the record's number while the file gives the name: "Armin" for Armin van Buuren, as the person chose for
  Communication, and "Acidphase III" for Acidphase. A file that names them as printed keeps the print ("Nail", Nail
  Tolliday's; "Brain 6"). A name your library writes with other capitals goes in its way (Sharon den Adel). A nickname in
  quotes the print adds goes: Damian "Jr. Gong" Marley is Damian Marley, as the person chose. "Ft." after a number is
  feet, not featuring: 10 Ft. Ganja Plant is one act.
- **Mixes Discogs names otherwise.** Discogs gives A State Of Trance 550 a subtitle Spotify leaves out ("…: Invasion"),
  which counts only from the upload's year (Michael Duretto's Evolution: One of 2000 isn't RomancePlanet's EVOLUTION),
  and ATB's own album Movin' Melodies has one mixed pressing among many: it takes most of an artist's releases of a
  title saying Mixed for it to be a DJ's mix.
- **Bare titles.** A file with no artist ("Show Me.mp3", a trance track) matched a 1981 soul single by title alone.
  `resolve` now sends artist-less files to review; never write one from a title-only match.
- **Compilation names posing as artists.** Three "Goa Syndrome - ..." files were tracks from Cygnetic Records'
  *Goa Syndrome* compilation series (Anodynez, Imperial Project). When an "artist" has releases but none with the
  track, search release titles for the name: it may be a compilation or label.
- **A label posing as an artist.** An official upload credited "Planet Of Drums", the label of Tim Taylor & Dan
  Zamani's records, found only Avex's compilation Drumzilla of 1996 under that name, and went in as Tribal from it. When
  a song is found under the file's artist only on compilations, `resolve` looks for it on the label of that name: a
  record on it that isn't a compilation, lists the track and is no later than them is the song's own (the 12" Planet Of
  Drums 03 of 1995), credited as it prints them, and the compilations' length stands in for a 12" that lists none.
  Missile Records names such uploads "(Original Mix_1995)": the mix, and its year.
- **A master's year can be later than its first pressing** (a 1995 12" under a master dated 1996). Take the earliest
  pressing's year, and the master's only when no pressing found gives one, or only reissues do.
- **Lengths can point the wrong way.** A "2010 Refix" listed 3 s from the file turned out not to be it; the
  fingerprint matched the original on a compilation. When two versions exist, settle it with `videos`/`same`.
- **Remix names that don't exist.** A filename's mix name may not be on any record; if lengths and fingerprints
  don't settle it, hold it back.
- **Scraps at the edges of old rips.** Some files have a partial frame between the tag and the first real frame,
  or end in a cut-off frame followed by an ID3v1 tag. `write` drops the leading scrap (decoders skip it) and
  keeps the trailing one. The audio check accepts a difference only in the last packet, and only when the
  audio really ends in such a scrap. Anything else is flagged.

## Formats

`items.json` (from `parse`, input to `resolve`/`scan`/`videos`/`other`/`better`): see `examples/items.example.json`.
`plan.json` (input to `write`): see `examples/plan.example.json` — required `key`, `src`, `artist`, `title`,
`album`, `year`, `genre`; optional `folder`, `discogs` (comment/source link), `cover` (local JPEG), `audio`
(a verified better copy the person agreed to), `notes` (goes to the log).

## Talking to the person

- Ask only real decisions, each with its evidence: a version choice ("your copy matches the A-side video,
  not the Barn Mix"), a policy (unverifiable files, game music), a deletion.
- List genre toss-ups in a table in the report instead of asking one by one.
- Keep the rules in the person's own words in their config / rules file, and follow them.
