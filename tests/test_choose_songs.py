"""Several songs at once on the Songs page: Ctrl+click selects a song or unselects it, Shift+click selects every song from the last one
picked, and on a phone, once a song is held, a tap selects too. The bar under the list then acts on them all (checked in the browser).
Standard library only, and node when it's there:

    python -m unittest discover -s tests
"""
import json
import os
import shutil
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _no_real_settings  # noqa: E402,E702,F401  first of all: keeps the tests away from your own settings, music and token
from test_check_queue import body_of, read  # noqa: E402
from test_player_memory import line  # noqa: E402

HARNESS = r"""
const S = { list: ["a", "b", "c", "d", "e"] };
const rows = S.list.map((id) => ({ dataset: { song: id }, classList: { on: false, toggle(c, v) { if (c === "chosen") this.on = v; } } }));
const document = { querySelectorAll: () => rows };
%(helpers)s
let painted = 0;
chosenPaint = () => { painted += 1; };
const ctrl = { ctrlKey: true }, meta = { metaKey: true }, shift = { shiftKey: true }, both = { ctrlKey: true, shiftKey: true }, plain = {};
const now = () => S.list.filter((id) => chosen.has(id)); // as the list has them
const marked = () => rows.filter((r) => r.classList.on).map((r) => r.dataset.song);
const fresh = (pointer) => { unchoose(); lastPointer = pointer || "mouse"; painted = 0; };
const out = {};

fresh();
out.ctrl = [chooseClick(ctrl, "b"), now(), chooseClick(meta, "d"), now(), chooseClick(ctrl, "b"), now(), chosenFrom, marked()];

fresh(); chooseClick(ctrl, "b");
out.down = [chooseClick(shift, "d"), now(), chosenFrom];
fresh(); chooseClick(ctrl, "d");
out.up = [chooseClick(shift, "a"), now(), chosenFrom, chooseClick(shift, "e"), now()];
fresh(); chooseClick(ctrl, "a"); chooseClick(ctrl, "d");
out.added = [chooseClick(both, "e"), now()];
fresh();
out.nothingYet = [chooseClick(shift, "c"), now(), chosenFrom];
fresh(); chooseClick(ctrl, "b"); chosen.delete("b"); S.list = ["a", "c", "d", "e"]; // a filter took the last one picked away
out.fromGone = [chooseClick(shift, "d"), now(), chosenFrom];
S.list = ["a", "b", "c", "d", "e"];

fresh();
out.plain = [chooseClick(plain, "c"), now()];
chooseClick(ctrl, "a");
out.plainWithSome = [chooseClick(plain, "c"), now()];

fresh("touch");
out.tapAlone = [chooseClick(plain, "c"), now()];
choose(["a"], true); chosenFrom = "a"; // held
out.taps = [chooseClick(plain, "c"), now(), chooseClick(plain, "a"), now(), chooseClick(plain, "c"), now(), chooseClick(plain, "e"), now()];

fresh(); chooseClick(ctrl, "b"); chooseClick(shift, "d");
out.marks = [marked(), painted];
unchoose();
out.none = [now(), marked(), chosenFrom, painted];

out.range = [chooseRange(["a", "b", "c", "d", "e"], "d", "b"), chooseRange(["a", "b", "c"], "a", "a"), chooseRange(["a", "b", "c"], "x", "b")];
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "node isn't installed")
class ChoosingSongs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app = read("app.js")
        parts = [line(app, "const chosen = "), line(app, "let chosenFrom = "), body_of(app, "\nfunction chooseRange("), body_of(app, "\nfunction choose("),
                 line(app, "function unchoose() "), body_of(app, "\nfunction chooseClick(")]
        run = subprocess.run(["node", "-e", HARNESS % dict(helpers="\n".join(parts))], capture_output=True, text=True, encoding="utf-8", timeout=60)
        if run.returncode:
            raise AssertionError(run.stderr)
        cls.out = json.loads(run.stdout)

    def test_ctrl_click_selects_a_song_and_unselects_it(self):  # ⌘ on a Mac
        self.assertEqual(self.out["ctrl"], [True, ["b"], True, ["b", "d"], True, ["d"], "b", ["d"]])

    def test_shift_click_selects_every_song_from_the_last_one_picked(self):
        self.assertEqual(self.out["down"], [True, ["b", "c", "d"], "b"])

    def test_either_way_round_and_from_the_same_song_again(self):  # Shift+click again counts from the song picked, not from the end of the last range
        self.assertEqual(self.out["up"], [True, ["a", "b", "c", "d"], "d", True, ["a", "b", "c", "d", "e"]])

    def test_a_range_adds_to_what_is_selected(self):
        self.assertEqual(self.out["added"], [True, ["a", "d", "e"]])

    def test_shift_click_with_nothing_picked_yet_selects_that_song(self):
        self.assertEqual(self.out["nothingYet"], [True, ["c"], "c"])

    def test_when_the_last_one_picked_isnt_listed_any_more_only_that_song(self):
        self.assertEqual(self.out["fromGone"], [True, ["d"], "d"])

    def test_a_plain_click_does_what_a_click_does(self):  # opens the song's panel, and leaves what's selected as it was
        self.assertEqual(self.out["plain"], [False, []])
        self.assertEqual(self.out["plainWithSome"], [False, ["a"]])

    def test_on_a_phone_a_tap_selects_once_a_song_is_held(self):
        self.assertEqual(self.out["tapAlone"], [False, []])
        self.assertEqual(self.out["taps"], [True, ["a", "c"], True, ["c"], True, [], False, []])  # with none left, a tap opens a song again

    def test_the_rows_show_it_and_the_bar_hears_of_it(self):
        self.assertEqual(self.out["marks"], [["b", "c", "d"], 2])
        self.assertEqual(self.out["none"], [[], [], None, 3])

    def test_a_range_is_in_the_lists_order(self):
        self.assertEqual(self.out["range"], [["b", "c", "d"], ["a"], ["b"]])


if __name__ == "__main__":
    unittest.main()
