# Pressling

A free, open-source companion for your own music files: a player with a curator built in, which checks every song
like a test pressing before it goes on the shelf. Install it as `pressling` and start it with `pressling`; the same
command runs its tools in a terminal too (`pressling curate`, `pressling doctor` and more), for you, scripts and AI agents.

Curate a local music library, on its own or with an AI agent: every song is checked against
[Discogs](https://www.discogs.com), the exact version is settled by track length (and, with an agent, audio
fingerprints and other sources), and a clean copy is written with consistent tags, filename and cover. Nothing is
changed in place, and every change is logged.

Built for people who keep their own files — vinyl-era electronic music, rips, rare tracks — and play them in
Spotify (local files), Plex, Navidrome, foobar2000, a phone, …

> Status: early (0.1). The workflow was developed on a real library of 90s acid/trance. Only Windows has had real use so far; the tests pass on macOS and Linux too.

![The library overview, with a song open in the side panel](https://raw.githubusercontent.com/Vasco-Alves/pressling/main/docs/img/overview.jpg)

<sub>The screenshots show a made-up library.</sub>

## Try it

The quickest way is one line. It installs what Pressling needs (asking before each thing), offers to set up your Discogs token,
checks everything and opens Pressling; run it again any time to update it and open it.

Windows (in PowerShell):

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://raw.githubusercontent.com/Vasco-Alves/pressling/main/install.ps1 | iex"
```

macOS and Linux:

```bash
curl -LsSf https://raw.githubusercontent.com/Vasco-Alves/pressling/main/install.sh | sh
```

From a copy of this repository it is `install.ps1` or `sh install.sh` (with `-DryRun` / `--dry-run` it only says what it would do).
It installs uv if it's missing (with uv's own installer, once you say yes), then Pressling (from PyPI once it is there, else the
newest code on GitHub), ffmpeg only if you want it (winget on Windows, Homebrew on macOS; on Linux it tells you the command),
opens the Discogs page and an empty `.env` file for you to paste your token into (the token never goes through the script),
runs `pressling doctor` and opens Pressling.

Or by hand, with no programming needed: three commands, about ten minutes.

1. **Install uv**, a small free tool that installs Python apps, and Python itself if you don't have it. Open a terminal
   (on Windows, PowerShell from the Start menu) and paste the line for your computer:

   Windows:

   ```powershell
   powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
   ```

   macOS and Linux:

   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

   Then close the terminal and open a new one.

2. **Install Pressling:**

   ```
   uv tool install pressling
   ```

   For the newest code before it is released, use
   `uv tool install "pressling @ https://github.com/Vasco-Alves/pressling/archive/refs/heads/main.zip"` instead
   (add `--reinstall` after `install` to update a copy installed that way).

3. **Start it:**

   ```
   pressling
   ```

   Your browser opens. Pick the folder your music is in, and it plays your music straight away (a downloads folder is
   optional, for the Curator). Keep the terminal open while you use it. If it says `pressling` isn't found, run `uv tool update-shell`
   and open a new terminal.

Next time, only step 3. If Pressling is already running, `pressling` just opens it in your browser again instead of starting
a second copy. `uv tool upgrade pressling` gets the newest version (`pressling --version` says which one you have), and
`uv tool uninstall pressling` removes it. Your music and settings stay where they are.

It's a music player first. The **Curator**, which looks up new downloads and files them into your library, and **Spotify**
are extras: they're on once you give them what they need, and **Settings → Extras** turns either off again (that only hides
it). **To let it curate**, tick Curator under Settings → Extras, pick a downloads folder further down the same page, and
give it two more things:

- **ffmpeg**, to check that each song plays all the way through, to draw its waveform and to find a quiet start or end: `winget install Gyan.FFmpeg`
  on Windows, `brew install ffmpeg` on macOS, `sudo apt install ffmpeg` on Debian and Ubuntu.
- **A free Discogs token**, for the lookups. Sign in at <https://www.discogs.com/settings/developers>, press
  **Generate new token** and copy it. On Windows, save it with this command, then reload the page:

  ```powershell
  setx DISCOGS_TOKEN "paste your token here"
  ```

  On macOS and Linux, see [Your Discogs token](#your-discogs-token).

`pressling doctor` says what's still missing.

## Two ways to use it

You can mix them:

- **On its own.** Press **Curate** on the page. The app looks up each song and adds the ones it's sure of, and you settle the rest by ear.
  Then **Double-check** what it added, if you like: listen, look over what it wrote, and say whether it's right.
  See [Try it](#try-it) and [Curate with no AI](#curate-with-no-ai).
- **With an AI app** that can run commands on your computer, such as Claude Code, Codex, Cursor or Gemini CLI. It does the hard
  cases too, and it can do the whole setup for you:

1. Download this repository and unzip it (or `git clone` it).
2. Open the folder in your AI app.
3. Say **"Set up Pressling for me."**

It checks what's missing and asks before installing anything. The one part only you can do is getting a free Discogs token, and
it walks you through that. Then your library opens in your browser and you pick your folders.

After that, just say what you want:

| Say | What happens |
|---|---|
| "Curate my new downloads" | The app's Curate goes first, then your AI app double-checks everything: tags, cover, that the audio is the right version, and other sources when Discogs doesn't have a song. A clean copy goes into your library. Anything it can't verify waits for you in To check, and so does any better-sounding copy it finds, with a link: your file only changes if you say so. |
| "Open my library" | The page opens in your browser. |
| "Apply my answers" | What you decided in To check gets carried out. |

## What makes it different

Taggers like Mp3tag, MusicBrainz Picard and beets match metadata. This toolkit also answers *"is this file really
that version?"*:

- **Version proof.** Compares your file's audio fingerprint with a reference recording, so "A-side or Barn Mix?" is
  answered from the audio, not guessed. (Using the videos linked on a Discogs release as the reference needs the optional yt-dlp.)
- **Speed and edit detection.** Finds rips that play a few percent fast (a common upload trick) or were cut
  short, by aligning 20-second fingerprint chunks.
- **Human in the loop.** Clear "held back" reasons, genre toss-ups to settle by ear, a report per batch.
- **Player switch-overs.** The log keeps old vs new tags, so you know which playlist entries to re-add.

## How it works

```
inbox files ──parse──▶ items.json ──resolve──▶ ready / review / notfound
                                       │            │          │
                                       │       scan · videos   other (MusicBrainz, YouTube)
                                       │       same · drift    ost (game music)
                                       ▼            ▼          ▼
                                   plan.json ──write──▶ library/<genre>/<artist> - <title>.mp3
                                                       + log.csv (old → new) + report
```

The Curate button runs the plain version of these steps by itself. An AI agent runs all of them and talks to you; see
[AGENTS.md](https://github.com/Vasco-Alves/pressling/blob/main/AGENTS.md) for the full workflow it follows. You can also run every step by hand.

## Requirements

- Python 3.11+ (standard library only)
- `ffmpeg` and `ffprobe` on PATH, built with **chromaprint** (`ffmpeg -hide_banner -muxers` lists `chromaprint`)
- A free Discogs personal access token (<https://www.discogs.com/settings/developers>), saved as described
  [below](#your-discogs-token)
- Optional: [yt-dlp](https://github.com/yt-dlp/yt-dlp), to compare your files with videos online and find official YouTube uploads. Whatever it fetches is deleted right after the comparison

It curates MP3, FLAC and M4A files. Each stays the type of file it is, and the audio is copied as it is, never re-encoded. Other formats still show up and play on the page, but they're skipped when curating.

## Install from the source code

For changing the code, or if you'd rather not use uv. Install it into a virtual environment: a private copy of Python just for
this app, so nothing else on your computer changes.
(On recent Linux, and with Homebrew's Python on macOS, a plain `pip install` is refused anyway.) In this repository's folder:

Windows:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -e .
.venv\Scripts\pressling
```

macOS and Linux (on Debian and Ubuntu, `sudo apt install python3-venv` first if `venv` isn't there):

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/pressling
```

`pressling` opens your browser, where you pick your library and downloads folders. `pressling doctor`, run the same way,
checks that everything is in place. From then on, that full path is how you start the app. If you'd rather type just `pressling`,
activate the environment first in each new terminal: `.venv\Scripts\activate` on Windows, `source .venv/bin/activate` on macOS and Linux.

You don't need a settings file: the app saves your folders in your usual settings, `%APPDATA%\pressling\pressling.toml` on
Windows and `~/.config/pressling/pressling.toml` on macOS and Linux. (Settings made before 0.1.8 are called `curator.toml`, in a
`music-curator` folder, and are still found.) For a second, separate setup, `pressling init` writes an example `pressling.toml`
in the current folder. Pressling uses that one whenever it's started from that folder (it comes before your usual settings), and
from anywhere with `pressling --config <file> <command>`.

**How it fits together:** you put downloaded songs in your downloads folder and press **Curate**, or ask your AI app to curate
them. Finished songs are copied into your library, sorted by genre, and your originals stay in downloads until you say they can
go. Songs that can't be settled stay put and show up in To check.

### Your Discogs token

Lookups need a free token from <https://www.discogs.com/settings/developers>. The easiest place for it is a text file called
`.env` next to your settings, with one line (`pressling doctor` says which folder, and so does the page):

```
DISCOGS_TOKEN=your token here
```

An environment variable called `DISCOGS_TOKEN` works too, and wins if you have both. The app only ever reads the token and sends
it to Discogs. Keep the file out of anything you share: `.env` is already in this repository's `.gitignore`.

## Curate with no AI

**Curate** on the page (or `pressling curate` in a terminal, with `--dry-run` for a preview) looks up everything waiting in your downloads
folders. `pressling curate --from <folder> --to <folder>` does it for other folders, just this once: `--from` a downloads folder (give
it again for more), `--to` the library the songs go into (made if it doesn't exist). Without them it uses the folders in Settings.
With nobody double-checking, the rules are strict. A song goes in only when:

- its artist and title match a track on a record, and any mix named in the file is the one on the record
- a file that names no mix has the song itself on the record, not only remixes of it
- the length is within 20 seconds of the record's, when the record lists one
- it isn't already in your library
- it plays all the way through: a broken download still has a good name, so each song is played through first, which takes about a second

Those songs are marked **Auto-matched**, so you can tell them from the ones checked more closely. Everything else waits on To check
with the reason and the versions found: listen, then click the one it is, or type what it really is, and press Curate again.

**Double-check** (on To check, and in each song's panel) is where you check the Auto-matched songs yourself. Each one shows what Curate
wrote: the old and new file names, the tags, the cover and its size, the record it matched, and the versions on that record with their
lengths next to yours. The ones worth a closer look come first, with the reason: a length further off, a version picked from several by
length, one you picked yourself, a genre toss-up, a low bitrate, a small cover or a better copy found. **Looks right** marks the song
Verified straight away, the way `pressling verified` does, and only writes that in the log. **Not right**, with a note if you like, takes
it out of your library the next time you press Curate. The copy goes to the Set aside folder while your original is still in your downloads,
or back to your downloads under its old name if it isn't. Then the song is looked up again and waits on To check with your note, and only
your answer puts it back. Quick mode works here too: 1 for Looks right, 2 for Not right, U to undo.

On one real library of 518 songs, replayed from their original messy names, 55% went in by themselves and one disagreed with the
verified answer, only in how the title was spelled. The rules were tuned on that same library, so expect a little less on yours.
Files nobody can look up, like nightcore edits or unofficial remixes, always wait for you or an agent. An agent adds what Curate can't
do: reading odd names, settling versions from the audio, checking other sources, and looking for better-sounding copies.

**Comparing audio (optional).** If you have yt-dlp, Settings has a switch for this, off by default (`compare_audio = true` under `[curate]` does the same). When Curate finds the record but can't tell which version your file is, it fetches the video linked on that record, compares it with your file, and deletes it straight after. A match is never treated as proof, because a video can be mislabelled or be another mix from the same record. So nothing goes in because of it: To check says when the app is strongly sure your file is the same recording, and you decide.

**What a song is by its sound.** Curate also asks [AcoustID](https://acoustid.org), the open fingerprint database MusicBrainz Picard uses, what each song is by its sound. Only a fingerprint of the first two minutes and the file's length are sent, never the file, its name or its tags, and each file is asked about once. A song whose name finds nothing on Discogs is looked up under the name its sound has. It goes in by itself only when that's its own name spelled another way (a file called "Sandstrom" goes in as Sandstorm), and otherwise waits on To check for you to pick the version. On To check, the version its sound names is marked, and an added song's notes say whether its sound agrees. People link sounds to recordings by hand and can get it wrong, so this too is evidence for you, never a decision by itself. In a library of 1,032 songs it knew 58%, and agreed with 83% of those; most of the rest only named a song another way. Pressling asks with a key of its own, so there's nothing to set up. To turn it off, untick **What songs are by their sound** in Settings (or put `acoustid = false` under `[curate]` in your settings file, or a line `ACOUSTID_KEY=off` in the `.env` beside it). A key of your own, from <https://acoustid.org/new-application>, goes in that `.env` as `ACOUSTID_KEY=your key`.

## See it in your browser

`pressling` opens a small local page (127.0.0.1 only, nothing to install):

![To check: songs waiting for your ears, with the versions found](https://raw.githubusercontent.com/Vasco-Alves/pressling/main/docs/img/check.jpg)

- **Overview**: a wall of your covers, what you added and played last, your peak years, top genres, artists, labels and countries. Once you've played a few songs it also shows what you listen to most. A song counts as played once you've heard half of it, or 4 minutes if that comes first.
- **History**: every play, newest first, a day at a time, with how long you listened (Recently played on Overview opens it). The play button on a song plays that day again from there, in the order you heard it. The time of each play is kept since 0.1.47: from before, only each song's first and last play are known, and the page says where that starts.
- **Songs**: search and filter everything, play it, see how each song was verified and what the file used to be called, and open it wherever else it is: **Find it on** in its panel links its Discogs record (or a Discogs search, when it has none) and the copies on sale there, the upload it came from (the better copy's, once one is swapped in, or a YouTube search for it, mix and all, when there's none), and Spotify's own copy when Pressling knows that very track, with its length when that's another cut than your file ("Spotify (3:29 cut)"). **Export** takes whatever you've filtered: an M3U playlist, a spreadsheet, or copies in a folder or on a USB drive, with a playlist that goes along with them, for your phone, car or another player.
- **Artists**, **Albums** and **Labels**: browse your library by cover, play a whole record, and click through to its songs. An artist's page says where else they are: **Find them on** links their Discogs page, the sites Discogs lists for them (where to hear them first, then their own site, then the rest), and their Spotify page. Only that very artist: the one the records of your songs credit, and the one Spotify credits on the tracks Pressling knows are your songs (after a Check Spotify). When neither says, it offers a Discogs search for the name instead.
- **Playlists**: make your own, add songs to them from anywhere in the app (**Add to playlist** finds yours as you type a few words of the name, or makes a new one called what you typed) and drag them into the order you want, or **Import** `.m3u` and `.m3u8` files from another player. Each line of a file is matched to a song you already have, and you're told which ones it couldn't find. Once you've pressed Check Spotify, your Spotify playlists play here too, as far as you have the songs as files. Each song's details say which of them it's on, and the Songs page can show just the songs that are on none. Streamed songs you don't have are left out. **Save as files** writes them all as `.m3u8` playlists that other players can open.
- **Now Playing**: click the cover in the play bar for the big view. Beside the record is what's up next, which you can drag into another order, or **About this song** with everything known about it; the x folds that side away and leaves the record the whole page. A song that came out on CD shows as a CD in its case,
read by a laser that moves out from the middle as the song plays, instead of a record and its tonearm; a cassette is a tape
pulled from its box, its reels winding the tape across as the song goes; and a download is just its cover. The seek bar shows the shape of the song, so you can jump straight to a breakdown or a drop.
- **Crossfade**: a button on the play bar blends each song into the next over 3, 6 or 10 seconds. It leaves songs from the same record alone, since they may run into each other on purpose.
- **Quiet starts and ends**: a song that opens or closes with a second or more of near silence starts where its sound does, and the next one comes as soon as its sound is over, with the crossfade or without. Previous and repeat go back to where the sound starts, too. Each song is measured with ffmpeg the first time it plays, quiet in the middle of a song is left alone, and the file isn't changed. **Playing** in Settings turns it off, and To check always plays the whole file.
- **Effects**: pictures made from the sound on Now Playing, in the colors of the record: Ribbon, Bars, Trails, Stars, Halo and Space, Psychedelic (a kaleidoscope, a plasma, an endless fractal fall, and three fractals proper, each a journey that lasts the song: a flight through the spirals of a Julia set, into one and on to a smaller one for as long as the song plays, and back out to the whole set on a drop; a fall into the Mandelbrot set from place to place, going in through a tiny copy of the whole set each time; and Newton's method as a well of rings that never ends, into the beads on the chains where its colors meet and on from inside them. Their colors travel as they go, the picture breathes with the bass, a quiet break folds it into a mirror and then a flower that opens when the kick comes back, each kick leaves an after-image, and in hardcore, gabber and their kin every kick sends a ring out through the picture), Journeys (under the sea, a neon road into a striped sun, the northern lights), 3D (falling down an endless tube of light that bends as you go, big heads drawn in neon that nod to the kick and sing along, sometimes in glasses (shades, round ones, stars, or a visor with the sound running along it) that they take off and change as the song goes, a sphere of sound, the five regular solids floating past, and a neon city whose towers stand as tall as their part of the sound), Visions (faces inside faces, drawn in glowing lines, whose eyes open pair by pair as the song gathers and look at you on the drop; the forms seen with closed eyes: tunnels, spirals and rays that flow into honeycombs and cobwebs; and beings, whose bodies are the shadows of four-dimensional shapes turning through themselves, with eyes that open as their corners come towards you, gathering through a build and looking at you on the drop, and in each one's great eye the next being, which the view falls into) and Pixel (pixel art in a world picked by the kind of music: places worth looking at for a whole song, a fjord under the northern lights for trance, a city at night for techno, a volcano over a lake of lava for hardcore, a marsh under a dripping moon for acid, a mushroom garden under a ringed planet for psytrance and goa, whose mushrooms hop to the kick, a boardwalk with a big wheel for house, the open sea for ambient and a meadow for anything else, each with a sky that turns through the hours, small things on the hi-hat, the kick and the bass, and one grand thing kept for the drop; a little runner whose hops land on the kick, who floats when the path falls away in a break and leaps through a gate into another sky on the drop; and an arcade game that plays itself, a ship whose shots leave on the hi-hat and land on the kick, one foe a beat, with a great foe that comes down through the build and bursts on the drop; and a living grid, the oldest games that play themselves, cells that live and die by their neighbours, sand that falls, ants that turn, crystals that grow into mandalas, planted by the kick and the bass and cleared by a ring on the drop, with a ring of light running out from the middle on every kick while the cells flash with it; visitors to a pixel world, and the 303's singer, are drawn in its own big square dots) and Aero (the glossy, hopeful look of the 2000s: Frutiger Aero, a bright sky over clear water where glossy bubbles and glass orbs rise, tropical fish and a butterfly cross and the sun flares on the drop, with bubbles that drift from the mouse and pop when you click them; and Aqua, a bright aquarium with light rippling through it, gel capsules and a school of fish that turns on the kick, swims away from the mouse and gathers to food flakes where you click; Dark Aero, the same gloss on black, glass orbs and panels over a mirror floor with long streaks of light, whose orbs turn their shine toward the mouse, whose versions go further as the song goes on (veils of light like an aurora behind the glass, a floor of lines of light or of dark water, balls turned into hoops of glass, the colors of another hour of the night), and which turns red for hard music (hardcore, gabber, frenchcore and their kin): deep reds and hot whites on black glass, with red slashes of light on the kick, the red coming in and going over seconds, never flashed; Technozen, the calm one, still water and stacked stones under a glowing ring, where a click drops a pebble in; DORFic, daylight futurism in white, orange and yellow, swooshes, a sun disc and rings, where a click blooms a sun (with the app's dark theme it turns to night: a black page lit by the sun, glowing swooshes and far-off lights); and Frutiger Eco, a sunny meadow under a canopy of glossy leaves, a stream, wind turbines and dandelion seeds, where the mouse is a breath of wind and a click grows a sprout; with the app's dark theme Frutiger Aero, Aqua and Frutiger Eco go to night too, as DORFic does: a moonlit sky over a city by the sea with the bubbles lit from within, deep water where plankton glows and the fish carry little lights along their bellies, and the meadow by moonlight with fireflies), each with its own list of styles, from LEDs and an oscilloscope to fireworks, and sliders under **Adjust** for each one, with 100% as the default. Some are one setting for every effect, under **For every effect**: Hard kicks, Glints on the hi-hats, Answers to sounds, Color tricks (how often, how long and how strong), Dreamy lights, Visitors, Singing to the 303, and Crowd and dancers; an effect where you had changed one of them keeps yours (it says **this effect only**) until **Back to default**. The fractals have three of their own there: **Colors that travel**, **After-images** and **Breathing**; and **Answers to sounds** sets how much they answer particular sounds: the ring a hard kick sends through them, and, where the page hears them, a 303's squelch opening and shutting the middle of the picture, a clap snapping it round a few degrees, a snare roll making it shiver and a riser swelling it toward you. Every effect has **Color tricks** too: now and then, chosen by the music, the whole picture takes another look for a few bars (mostly a bar after a drop, sometimes at the start of a phrase deep in a long groove, now and then softly in a long breakdown): a negative, an x-ray, a duotone in the record's colors, night vision, a glitch, a mirror, its colors turned halfway round, a cheap lens's color fringes, old red-and-blue 3D glasses, blocks knocked sideways, a tear, split colors or a stutter, coming and going on the beat by a wipe, a circle from the middle, sweeping slices, a fold, a fade or a slow tilt. Each starts faint and grows over a bar or two, and sometimes two to four follow one another before the picture is itself again. **Color tricks, how long** sets how long they hold and how often they follow one another, and **Color tricks, how strong** how far they go; both at 0 give short, plain looks. On a snare roll or a fill a thin band of the picture can tear for a moment. They keep within limits for flashing light (never more than three large flashes a second, never a large red flash, a negative of a dark picture never near white, no edge sweeping across the picture in under four seconds), so the busiest pictures only get the gentlest ones; at 0 nothing changes. In hard music every effect also gets **Hard kicks**: on each kick the whole picture jumps a few percent nearer, tips and shakes and is back within a tenth of a second, its colors tear apart into yellow and blue, and on the big kicks (at most two a second) its lines and highlights flash white and glow and a pale band flashes along its edges; hardstyle and its kin get it fullest, the hardcore family a little less, and nothing red ever flashes. Space is a flight past nebulas, galaxies, planets and black holes, seen from the cockpit of a ship, that changes course on the beat, with shooting stars on the hi-hats. Now and then a planet comes up dead ahead and the ship falls into it: in through the fire of the entry, down through three decks of cloud with lightning on the kick, to whatever is underneath, and back out to the stars, at once if a drop lands on the way. There are six, each with its own air: a gas giant in amber bands, a water world in the rain, a lava world full of embers, an ice world in the snow, a toxic one where the lightning hardly stops, and one in the colors of the song. **Falling into planets** in **Adjust** makes it rarer, more often, or stops it. Visitors come by in any of them now and then (saucers, jellyfish, a face peeking up, an astronaut, a cow, and things too: neon tubes that buzz on, wireframe shapes, a glowing sea that swells with the bass; at a drop, lasers, a disco ball or confetti). The effect moves them: the bars bounce them, the ribbon's wave carries them, a build draws them in and the drop throws them out. They stay when the picture changes, and one effect turns into the next in a fade, a spin, a melt or like an old TV switching off, the old one still moving to the music until it is gone (never frozen on its last frame), in time with the beat, with Brightness gliding from the one to the other; a drop that lands during a change hurries it, so the drop lands on the new one. **Morph** makes that happen by itself every minute or so, choosing effects that suit the music playing and never the same one twice in a row: best of all in a breakdown or as a build begins, and a change made in a breakdown is followed by another as the build starts, so the drop lands on a big picture; never just after a drop. Every effect also keeps changing a little by itself, so it never looks quite the same twice: how many, what shape, folded like a mirror or a kaleidoscope, a moon instead of the sun, a city on the skyline, a lake under the northern lights, the sea at night, and the colors turned round the wheel. A drop changes it all on the beat, and now and then in the groove one thing changes, or the whole effect slowly becomes another version of itself over eight bars or more: a ring bends into a star, a mirror comes over the picture, three ribbons become four and then five, and the colors move round. **Another version** (or **N**) changes it now, and **Changes by itself** in **Adjust** makes that rarer, more often, or stops it. **Recipes** are effects written as data, so anyone can make one: a few layers of shapes (rings, polygons, stars, lines, dots, sparkles, the waveform), each with little formulas over the time and the sound, like `0.5 + 0.2 * bass` or `sin(t + i) * band(u)`; `lead` and `tune` say how much of a melody is playing. Seven come with the app. **Recipe** shows how the one playing is made: change it and the picture changes as you type, save it as yours, **Export** it as a `.pressling-effect.json` file to give to someone, and **Import** theirs. The formulas are read by the app's own small reader, which knows numbers, a few names and functions and nothing else, so a recipe can't run anything. **Record** (or **R**) saves what the effect does, with the sound, as a WebM video in your downloads. **V** picks the next one and **F** shows just the picture, with the controls coming back when you move the mouse, and with them the song's album, year, genre and label, and **Favourite** and **Add to playlist**; **Keep controls** there (or **K**) keeps them on screen while the mouse rests. Clicking the picture itself sends a soft ring out from where you clicked, in the record's colors, that the kick pushes on, and the visitors in it answer the mouse too (they turn to look, lean away or come to a click near them); **Answers to the mouse** in **Adjust** sets how much the pictures answer it, and at 0 only the ring goes out. **All pages** keeps it going faintly behind the rest of the app. How much of it shows behind the page, and how soft it is there, are two sliders under **Adjust** (for every effect) and in Settings under **The picture behind the page**; Full view always shows it whole and sharp. The pictures follow how the song goes, too: a calm part slows them down, a build sends sparks up faster and faster, and the drop lands with a flash and a wave. A drop is the kick coming back as big as it was, so the toms, bass notes and soft thumps of a break don't set it off early, and it has to be earned within the song (after its groove, or through a build), so a new song starting on its kick isn't one; it also needs a real break before it (the low end gone for over a second) after the kick has run a while, which takes away about half of the false drops on real songs and none of the real ones. They keep the beat as well: a clock on the song's own time (so a pause or a seek doesn't throw it off) finds the beat, the bar and the phrase from how well the kicks fit, a hit half-way between two beats of a sure clock is a bass note and not a kick, versions of an effect change on the start of a bar, and small things keep the beat softly through a break. They hear chords and leads too, and how euphoric or intense each part is next to what is usual for that song: in a euphoric part the colors get a little lighter and warmer and a warm light comes down over the background, in an intense one they deepen and its edges darken, and under a 303 the acid glow rises and sinks with the filter. And they hear a melody: when a big held lead comes in, the kind hard trance, trance and hardstyle are built on, soft beams of light come down from above, circles of light drift up, glints fly and the colors turn paler; an acid line, a stab or chords bring the same lights in the song's own colors, each beam following its part of the notes; drums alone bring none. **Dreamy lights** in **Adjust** sets how much, down to none. And when a 303 line squelches in an acid, hard trance, goa or psytrance song (going by its genres, since elsewhere another sound can pass for one), every effect sings it in its own way: ribbons swell and kink on each note, bars and rings light where the squelch sits, the neon road's grid rolls in waves, the northern lights climb, nebulas turn orange to lime as the filter opens, the faces mouth the line, the runner's scarf waves with it, and so on through every style (slider **Answers to sounds**). Now and then a small smiley comes in and sings it too, from the right, the left, the bottom, hanging from the top or as a duet, with one of six faces and five ribbons: its mouth opens and shuts with the filter and the line pours out of it across the picture as a glowing ribbon, over whatever effect is showing. Now and then it goes through the rainbow, and its ribbon with it, the colors streaming out of its mouth quicker the more the filter opens; a drop while it sings sends it there too. Other sounds bring company of their own: when claps come in a steady pattern, a few people come up along the foot of the picture, seen from behind (two of them in glasses that catch the lights on the kick), each dancing in their own way (nodding and bouncing to the kick, swaying, fists or open hands up, clapping over their heads), raising their arms one after another through a build, shaking their hands through a snare roll and jumping on the drop, and swaying with a light held up when it goes calm; in hardcore, gabber, hardstyle and their kin a dancer stamps on a pair of speakers to the kick; and when a riser climbs, a rocket climbs with it and bursts at the top. Each stays a while and then rests, and in a pixel world they are drawn in its own big dots. **Crowd and dancers** in **Adjust** sets how long they stay and how soon they come back, down to never. It listens for two things at once, how the brightest place in the sound leaps up and glides back on every note and how a sharp peak rides on it, and believes a 303 only when both agree, so a singer, a lead or a pad never brings it; a 303 that doesn't squelch, a slow wah or a dark bass, won't either. It stays half a minute at most and then rests for over a minute, so it comes now and then (about one line in three) and not for the whole track. **Singing to the 303** in **Adjust** sets how long it stays and how soon it comes back, down to never. The glow and flash on the app get softer or harder with it, and the play button jumps when the beat comes back.
- **Your color**: Settings changes the green of the buttons to another color, or to the strongest color on the record that's playing.
- **Favourites**: the heart on the play bar, Now Playing, the song panel and song rows adds to a local playlist called Favourites, which sits first on the Playlists page and works like any other.
- **Smart playlists**: a playlist that fills itself. Choose songs with the Songs page's filters (**More filters** adds years, how often and how lately you played a song, when you added it, and favourites), pick an order and, if you like, how many it holds, and press **Save as smart playlist**: Most played, the first 50, or Hard Trance you haven't heard for three months. Songs join it as they come to fit and leave when they stop. Its page shows its rules; change the filters there and **Save** makes them its rules. It plays, saves as a file and goes to Spotify like any other playlist, but songs aren't added to it by hand. Only its rules are kept, in `own_playlists.json`.
- **Several songs at once**: on Songs, Ctrl+click (⌘ on a Mac) selects a song, Shift+click every song from the last one you selected to that one, and Ctrl+A every song listed. A bar under the list then plays them, puts them next or at the end of the queue, adds them to a playlist, or takes them out of the playlist you're in. Esc clears the selection. On a phone, hold a song, then tap the others.
- **More than one genre**: a file keeps the one genre you settled on, but the app also shows every style Discogs lists for its record, after the file's own (Genres: Acid, Acid House, Techno), and finds the song under any of them. On a compilation those are the whole album's, so they're only shown, on a line of their own. Kept in `styles.json` next to the log; Curate fills it in.
- **Glow, Flash and Sparkle**: separate switches, on the play bar and on Now Playing. Glow makes the buttons light up softly on each kick, and Flash does the same to the background. Sparkle follows the hi-hats instead: the dots in the clock tick and now and then a glint catches the record or the play button. All three are off until you turn them on.
- **On your phone**: `pressling serve --lan` also opens the app on your home network and prints a private link. Open it once on the phone and it remembers. Only devices on that network with the link get in, and choosing folders, copying files and Spotify sign-in stay on the computer. It's plain HTTP, so keep it to a network you trust.
- **Packs**: under Settings you can export how you've set the app up as a small file, and import someone else's: jokes, road signs, which genre gets which mood, sliders and surprises. A pack only holds words, numbers and colors, so it can't run anything. See `examples/example.curator-pack.json` to write one by hand.
- **Surprises**: now and then the app nods along to the kick, and once in a while it dances. Visitors drop by the app itself too: a saucer borrows a cover and gives it back, a face peeks over the play bar, a cow gets taken from it, a little one hangs on a thread from the top. On acid the smileys come out, and now and then one trips: it sticks its tongue out, melts and drips, or runs through the rainbow. Settings says how often, how strong and how long, or turns them off, and the nodding can stay on all the time.
- **Mood**: the background and the way a kick lands change a little with the genre of what's playing: softer for trance, yellow for acid, darker and quicker for hardcore, for goa and psytrance every color at once, slowly going round, with each kick landing in the next one, and for nightcore sakura pink, cyan and lavender, with a starry tiled sky, petals drifting and a pale moon behind the page. Who visits follows the mood too: on psytrance a great eye opens and looks about, kaleidoscope flowers bloom, and toadstools hop across to the kick. On nightcore a lucky cat waves on the kick, paper cranes fly over, little windows of the early internet pop up and fold shut (a starry screen with a blinking cursor, a counter that ticks on the kick, a bar that fills), sparkle stars with faces hop, lanterns glow, a floppy disk smiles, a moon rises over waves with a gate in the water, and every drop lands in a burst of petals and sparkles with speed lines. Little windows like these drop by in every other mood too, now and then, dressed for it (acid yellow with a smiley on the screen, hard red and black with square corners, psytrance with a rainbow sliding along the title bar, euphoric in pastels, otherwise in the record's colors), each with a screen that follows the music: a starry sky, a counter that ticks on the kick, a page still being built, a little spectrum, a scope, stars rushing past, a bar that follows the song, or blocks typed on the beat; a click shuts one, and one may pop up in a corner of the app itself. So do the time and the record: late at night it gets darker and more neon, at dawn a sunrise comes up (most of all on psytrance), the evening is warm; a record from the seventies gets film grain, the eighties scanlines, the nineties a VHS wobble; the season sends snow, petals, fireflies or leaves through the pictures now and then; the pictures run with the tempo; and after a long session the visitors turn up more often, like a party. Settings turns each of these off.
- **White labels and stickers**: a song with no verified cover shows as a blank promo record with its name stamped on it. Sleeves carry small stickers for what the curator knows: a seal when every song on the record is verified, a yellow label when something waits for you on To check, and an orange one when a better copy may exist.
- **Radio**: Start radio on any song and it keeps playing others like it from your library, going by genre, label, year, artist and the playlists they share. Clear what's next to stop it.
- **Earlier queues**: start something else and the queue you were listening to is kept, at the song and the second it stopped. The last 20 are under Up next, in the playing song's panel and on Now Playing; click one to pick it up again, and the one on now takes its place. Kept in the browser, like the queue itself.
- **Keyboard**: Space plays and pauses, ← and → move 10 seconds, Shift+N and Shift+P (or Shift and an arrow) go to the next song or the one before, L adds the song playing to Favourites, M mutes, O opens Now Playing, F shows just the picture, / or Ctrl+K searches, Ctrl+click, Shift+click and Ctrl+A select songs, and ? lists them all. A letter that's part of one of the app's words, as you type it, isn't taken as a shortcut.
- **Even volume**: a button on the play bar that turns loud songs down to match the rest. It never raises a song, because nearly every file already reaches full scale and raising it would distort it, so quieter songs stay as they are. Each song is measured with ffmpeg the first time it's needed, and the file isn't changed.
- **To check**: the questions only ears can answer (genre toss-ups, songs that couldn't be verified), with the audio right there. **Quick mode** takes them one at a time: press a number to answer and the next song starts. A song's panel shows your answer, with Undo, for a day; **Show what's decided** keeps them all. **Double-check** has the songs Curate added with nobody checking, for you to confirm or take back out (see [Curate with no AI](#curate-with-no-ai)).
- **Get songs**: paste links to songs, or bring the ones you only have on Spotify, into your downloads folder for Curate. It lists what's in that folder waiting for Curate, and what became of each song fetched lately: in your library, waiting on To check, the same recording as a song you have, or not fetched, and why.
- **Progress**: what's waiting in the inbox, how sure each song is, library growth, latest changes.

![Progress: how sure each song is, library growth, what's left to check](https://raw.githubusercontent.com/Vasco-Alves/pressling/main/docs/img/progress.jpg)

The first time it asks where your library and downloads live, and you can change them later under Settings. Picking a
folder never moves any music. The app keeps its log, answers and cache in a `_curation` folder next to the library, and its
settings in your user profile. Browsing only ever reads your music. Your answers go to `decisions.json` next to the log, with play counts (and when each play was) in `plays.json` and the playlists you make in `own_playlists.json` beside it. The
one thing on the page that changes your library is the Curate button, and the only outside service it talks to is Discogs (plus YouTube, if you turn on comparing audio). Export never changes your library, and copying only ever adds files to the folder you pick.

When you've answered To check, press **Curate** at the top of that page. It adds the songs you identified and carries out your other answers that need no research: songs
you said aren't right on Double-check, genre changes, which also move the song to the new genre's folder, and, if you tick the box, the songs you marked not worth keeping. `pressling apply` does the same from a terminal (`--dry-run` to preview, `--set-aside` for those songs).
Nothing is deleted: old copies go to a `Set aside` folder next to the log, which you can empty whenever you like. Answers that need
research stay on the list for your agent.

**Game and film music.** Curate never adds a song from a game, a film or a show by itself. It looks it up and leaves a card on To check that
says exactly how it would go in, such as **Add as Rom Di Prisco - Menu**, into `Game OST/Need for Speed II` as Video Game Music, with the
game's year and cover. Who made a track only comes from a source that lists that very track: the soundtrack on Discogs, at your file's
length, or the official upload. Wikipedia gives the game's name, year and cover, never a track's composer. With nothing confirming who
made it, the card offers `<Game> OST - <Track>`; when two games go by the same name, it asks which. You pick, or your agent checks the card
first. A song whose name says game or film music (OST, soundtrack, a console's name) gets **It's game music…** on its card, to name the
game; on any other song it's **It's from a game or film…**, under **I know what this is…**.

**Better copies.** When a better copy of a song has been found (a clearer upload, the full version), To check shows it with **Use found
version**. Under **Settings → Better copies** you can let Pressling do the swap itself: choose how it fetches the copy, with your own
downloader (the command you'd type, with `{url}` where the link goes and `{folder}` where it saves the song) or with yt-dlp. Then that
button fetches it, checks that it's the same recording as yours and not worse, and swaps it in with the same tags, cover and name. Your
old copy goes to `Set aside`. If anything is doubtful nothing changes, and the song stays on To check with the reason. YouTube refuses
a download now and then, so a refused one is asked for again, up to four times in about a minute.

Optional `[paths]` keys feed the To check page: `review` (a folder of songs waiting for a decision) and `review_list` (a Markdown
file with one `- **Artist - Title**: reason` per song).

### Checking Spotify (optional)

Your local playlists live in the app, and Spotify is something it checks. Spotify doesn't let apps add or remove local files in playlists, so the **Spotify to-do** tab on the Playlists page lists what's for you to do by hand. **Add to playlist**
on a song lists your Spotify playlists under your own. When Pressling knows the song's very track on Spotify (one you brought from there, one a playlist of
yours already streams, or one Check Spotify matched and you said is the same), it puts Spotify's own copy into the playlist for you, since Spotify takes its
own copies from apps, just not your files (it asks for permission to change your playlists when you press it). Otherwise the song waits under To add, for you to
drag in, as do the songs you accept under Playlist ideas. The same list takes a song out of a playlist it's already in: it waits under To take out until you've removed it in Spotify, and **Never mind** or **Keep it** changes your mind. **Send to Spotify** on a local playlist makes it on Spotify and lists its songs the same way. It asks for permission to change your playlists when you press it, and if Spotify won't let your app make playlists, you make one with the same name yourself. A **Check Spotify** button confirms what arrived and what you took out, and lists under To
remove the local entries with no matching file (Spotify shows those greyed) and any second copies, with where they are in the playlist.
A song has arrived when the playlist has it under the same artists and name, mix and all, and for a streamed copy at about the same length: another version in the playlist isn't the song. When something there may be another version of it, the song's row under To add says what, and if that's the one you meant, press **Added** and it stays that way. A song you took out stays under To take out while Spotify's own copy of that recording may still be in the playlist.
Check Spotify only reads your playlists, the sign-in stays in memory until the app closes, and a playlist that hasn't changed isn't read twice. If entries to remove are spread through a playlist, **Move all to the bottom** gathers them so you can select them in one go. That button asks Spotify for permission to reorder your playlists when you press it, and it never removes anything.

Check Spotify also searches Spotify for the songs still waiting in your downloads and Review, once per song. Likely matches appear on To check as **Might be on Spotify**, going by name and length, because Spotify gives apps no audio to compare. Open it, listen, and if it's the same recording, choose playlists and the app adds the streamed song to them. Your file stays where it is until you say otherwise.

**Bring to local.** **Get songs**, in the menu, lists your Spotify playlists, as the last Check Spotify found them, each with the songs in it you don't have as files (a playlist's page links there too). **Bring** fetches them one at a time from their official uploads on YouTube: the copies YouTube makes from what each song's distributor delivers, the same files Spotify streams. One has to name the song, its artist and its version, and be as long as Spotify's to within a few seconds; nothing else is taken, so no fan uploads, video edits or sped-up copies. They're fetched the way **Settings → Better copies** says, into your first downloads folder as "Artist - Title (Version)", and Curate then looks them up like any download, reading past what only Spotify's names say: "Remastered" is the record's recording, "(1995 Remix) (Rave Mix)" is the Rave Mix of a 1995 record, and a radio edit only the CD single lists is found on the CD. When Discogs doesn't have one, lists another cut of it, or has it only on a compilation, Curate adds it as its official upload has it: credited as on Spotify (without the label Spotify adds to tell two artists of one name apart, or the remixers its title names, and a name in a store's capitals as your library writes it), with its release's album (none for a single, unless it's the record Discogs found, from the same year, and Discogs calls it an EP, and not a compilation's when Discogs has the song's own record) and the release's own art (the record's link and cover when Discogs has the song's own record), and the year it first came out (a digital reissue keeps the date it went online, so an earlier year in its title, on its Discogs record for that very mix, on the earliest release Discogs has by the name of the upload's with that very version, or in its copyright line wins). One that turns out to be the very recording of a song you already have, by its sound, isn't added again: it's noted as yours. Its genre comes from the record or from the artist's other songs in your library; failing those, Curate picks the commonest genres in the playlist it came from, for you to choose between on the page (a compilation's styles are the album's, not the song's, so they come last). One whose official upload is from a DJ's mix waits on To check instead, unless its record has it at that length: it's likely cut where the mix moves on, and the full version is usually what you want. Like everything Curate adds, these show as Auto-matched until they're checked. A song brought from Spotify is that very track, whatever it ends up called in your library: your Spotify playlists play it here, and **Add to playlist** says which of your Spotify playlists already have Spotify's own copy of it, so the song doesn't go in twice, and puts that copy into the others for you. A song with no official upload is left for you with the reason, and looked for again after a month. Each song is fetched once, whatever becomes of it, **Stop** finishes the song in hand, and nothing changes on Spotify. `pressling bring` does the same in a terminal.

**Songs from links.** **Get songs**, in the menu, takes the links you paste (YouTube, SoundCloud, Bandcamp, or any site your downloader can fetch from) and fetches each song the way **Settings → Better copies** says, into your first downloads folder, one at a time. Then press Curate. It's one song per link: a link from inside a playlist or a YouTube Mix gets only the song it points at, a whole playlist, album or channel isn't fetched, and a link that brings back several songs anyway keeps none of them. Each is saved under its video's title, with the artist added for an official upload from a "- Topic" channel, and Curate looks it up like any download, so nothing goes into your library until it's checked. A link fetched before isn't fetched again, and neither is a song brought from Spotify from that very upload, or a song in your library that was downloaded from it. **Stop** finishes the song in hand. `pressling get` does the same in a terminal.

To turn all this on, create an app at <https://developer.spotify.com/dashboard>, add
`http://127.0.0.1:8888/callback` as its redirect URI, and put its Client ID in your settings file (`pressling.toml`):

```toml
[spotify]
client_id = "your client id"
```

## Commands

`pressling` on its own opens the app. Followed by a command, it does one job in the terminal: `pressling --help` lists them all,
and `pressling <command> --help` explains one.

**Everyday**

| Command | What it does |
|---|---|
| `pressling` | open the app in your browser |
| `pressling serve [--port N] [--no-browser] [--lan]` | the same, on another port, without opening a tab, or also for your phone on your home network (behind a private link) |
| `pressling doctor` | check ffmpeg, the Discogs token, your folders, yt-dlp and AcoustID |
| `pressling curate` | what the Curate button does: add the songs the evidence settles, leave the rest on To check |
| `pressling curate --dry-run` | show what Curate would do, and change nothing |
| `pressling curate --from FOLDER --to FOLDER` | curate another downloads folder, or into another library, just this once (either one or both; `--from` can be given again for more folders) |
| `pressling decisions` | list what you answered on the page |
| `pressling apply [--dry-run] [--set-aside]` | carry out the answers that need no research, such as genre changes; with `--set-aside`, songs you marked not worth keeping go to the Set aside folder (nothing is deleted) |

**Looking things up and comparing audio**

| Command | What it does |
|---|---|
| `pressling discogs search ARTIST TRACK` | search Discogs (also `release ID`, `master ID`, `versions ID`, `image URL FILE`) |
| `pressling vgmdb search QUERY` | search VGMdb for game music through its mirror (also `album ID`, `product ID`; often unavailable) |
| `pressling game FILE [--game NAME]` | the card Curate would leave on To check for a game or film song: the game, who's credited for the track, and how it can go in (looks things up, changes nothing) |
| `pressling same COPY REFERENCE` | is your copy the same recording as the reference, a file or a YouTube link? Copes with speed changes and cuts; a video is deleted right after |
| `pressling compare A B` | quick whole-file fingerprint comparison |
| `pressling drift COPY REFERENCE` | piece-by-piece comparison, to tell "sped up" from "edited" |
| `pressling acoustid FILE…` | what each file is by its sound: the MusicBrainz recordings AcoustID links it to, surest first (sends only a fingerprint and the length) |

**Library extras**

| Command | What it does |
|---|---|
| `pressling genres` | get every style Discogs lists for the records in your library, for the page (files keep their one genre) |
| `pressling bring [PLAYLIST…] [--list] [--most N] [--dry-run]` | bring the songs of your Spotify playlists that you don't have as files, from their official uploads, into your downloads for Curate; with no playlist, how many each has left |
| `pressling get LINK… [--from FILE] [--again] [--dry-run]` | fetch the song each link points at, one song per link, with your downloader, into your downloads for Curate |
| `pressling suggest PLAYLISTS [NAME] [--count N]` | suggest playlists your songs are a confident fit for, to judge by ear on To check (experimental) |

**For AI agents, and for working step by step**

| Command | What it does |
|---|---|
| `pressling verified SONG… --how TEXT` | record that songs Curate added were checked properly, like Looks right on Double-check |
| `pressling maybe-better SONG URL --why TEXT [--checked]` | leave a link to a possibly better copy on To check, for you to open or ignore |
| `pressling swap SONG URL` or `pressling swap SONG --file FILE` | swap a better copy in for a library song, fetched the way Settings says or from a file you have; only when it's the same recording and not worse, and your copy goes to Set aside |
| `pressling write PLAN [--dry-run]` | write tagged copies with covers into the library, and add them to the log |
| `pressling parse`, `resolve`, `scan`, `videos`, `other`, `ost`, `better` | the steps Curate is made of: read the downloads, match on Discogs, every pressing, Discogs-linked videos, MusicBrainz and official uploads, game soundtracks, better copies |

**Settings**

| Command | What it does |
|---|---|
| `pressling --config FILE <command>` | use another settings file for that command |
| `pressling init` | write an example `pressling.toml` in the current folder, for a separate setup |
| `pressling --version` | show which version you have |

Some examples:

```powershell
pressling curate --dry-run
pressling curate --from "D:\Downloads\New music" --to "D:\Music\Library"
pressling same "D:\Music\Library\Trance\Artist - Title.mp3" "https://www.youtube.com/watch?v=..."
pressling discogs search "Marino Stephano" "Free Time"
pressling apply --set-aside
```

## Your rules

The defaults follow one person's taste; change them in your settings file (`[rules]` in `pressling.toml`) and
[docs/RULES.md](https://github.com/Vasco-Alves/pressling/blob/main/docs/RULES.md): filename pattern, folder layout, artist joiner, album for singles, keeping your
existing genres, game/TV soundtrack folders.

## Using it with AI agents

- **Any agent:** point it at [AGENTS.md](https://github.com/Vasco-Alves/pressling/blob/main/AGENTS.md).
- **An app with its own browser**, like the Claude desktop app: open the page right beside the chat, so you and the agent are looking at the same thing. This is the best way to use the two together.
- **Claude Code:** [CLAUDE.md](https://github.com/Vasco-Alves/pressling/blob/main/CLAUDE.md) imports AGENTS.md; a skill is in [skills/pressling](https://github.com/Vasco-Alves/pressling/tree/main/skills/pressling).

## Notes and limits

- Meant for files you already have. It doesn't download music for you to keep, except a better copy you choose to swap in, the songs
  of a Spotify playlist you choose to bring to local, or the links you give it, with the downloader you set under Settings → Better copies. The optional yt-dlp otherwise only fetches audio to compare it with your file, and
  that audio is deleted straight after. Using it is your responsibility; check the terms of the sites you use and your local law.
- Discogs data: use your own token, stay within the rate limits (the client throttles and caches), and credit
  Discogs where you display its data ("Data provided by Discogs"). Cover images are for your personal tags.
- MusicBrainz data is CC0; please keep its 1 request/second limit.
- VGMdb (game music) blocks automated access; the `vgmdb` client uses a volunteer mirror that is often down.
- Fingerprints come from [Chromaprint](https://acoustid.org/chromaprint) via ffmpeg.
- AcoustID: only a fingerprint of a song's first two minutes and its length are sent, at most 3 requests a second, and the
  answers are kept, so a file is asked about once (one AcoustID didn't know, again after a month). Its service is free for non-commercial use only.

## License

[MIT](https://github.com/Vasco-Alves/pressling/blob/main/LICENSE). Data from Discogs, MusicBrainz, AcoustID and Spotify stays under their own terms.
