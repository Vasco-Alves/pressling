"""To check's player: after Listen through these, playing a song from the list goes on within that queue (Next still works), and a song played with
anything else on starts the songs to decide from that one. Standard library only, and node when it's there:

    python -m unittest discover -s tests
"""
import json
import os
import re
import shutil
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import _no_real_settings  # noqa: E402,E702,F401  first of all: keeps the tests away from your own settings, music and token

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "pressling", "web")


def read(name):
    with open(os.path.join(WEB, name), encoding="utf-8") as f:
        return f.read()


def body_of(app, head):
    start = app.index(head)
    return app[start:app.index("\n}\n", start) + 3]


HARNESS = r"""
const isDone = (it) => !!it.done;
let S, P, loads, plays;
const loadCurrent = () => { loads += 1; };
const playQueue = (ids, start, label) => { plays.push({ ids: [...ids], start, label }); };
%(checkQueue)s
%(hearOnCheck)s
const fresh = (label, queue, i, listen) => { S = { listen }; P = { label, queue: [...queue], i }; loads = 0; plays = []; };
const state = () => ({ listen: S.listen, label: P.label, queue: P.queue, i: P.i, loads, plays });
const out = {};
const list = [{ s: { id: "a" } }, { s: { id: "x" }, done: true }, { s: { id: "b" } }, { s: { id: "b" } }, { s: { id: "c" } }, { s: { id: "d" } }];
out.toDecide = checkQueue(list);
out.withADecidedOne = checkQueue(list, "x");

fresh("To check", ["a", "b", "c", "d"], 0, true);  // Listen through these, then a song further down the list
hearOnCheck("c", checkQueue(list, "c"));
out.within = state();

fresh("Songs", ["s1", "s2"], 1, false);  // something else was on
hearOnCheck("c", checkQueue(list, "c"));
out.fromThere = state();

fresh("To check", ["a", "b"], 1, true);  // a To check queue from before a song came onto the list
hearOnCheck("d", checkQueue(list, "d"));
out.notInTheQueue = state();

fresh("", [], -1, false);  // a decided song, shown with Show what's decided
hearOnCheck("x", checkQueue(list, "x"));
out.decided = state();

fresh("", [], -1, false);  // a song the list doesn't give (it can't happen, but it plays that song, not another)
hearOnCheck("z", ["a", "b"]);
out.stray = state();
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "needs node to run the page's own code")
class PlayingFromTheList(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app = read("app.js")
        cls.app = app
        helpers = dict(checkQueue=re.search(r"^const checkQueue = .*$", app, re.M).group(0), hearOnCheck=body_of(app, "\nfunction hearOnCheck("))
        run = subprocess.run(["node", "-e", HARNESS % helpers], capture_output=True, text=True, encoding="utf-8", timeout=60)
        if run.returncode:
            raise AssertionError(run.stderr)
        cls.out = json.loads(run.stdout)

    def test_the_songs_to_decide_once_each_in_the_lists_order(self):
        self.assertEqual(self.out["toDecide"], ["a", "b", "c", "d"])
        self.assertEqual(self.out["withADecidedOne"], ["a", "x", "b", "c", "d"])

    def test_after_listen_through_a_song_from_the_list_plays_within_that_queue(self):
        got = self.out["within"]
        self.assertEqual((got["label"], got["queue"], got["i"]), ("To check", ["a", "b", "c", "d"], 2))  # the queue is kept: Next goes on to d
        self.assertEqual((got["loads"], got["plays"]), (1, []))
        self.assertTrue(got["listen"])

    def test_with_something_else_on_it_plays_the_songs_to_decide_from_that_one(self):
        got = self.out["fromThere"]
        self.assertEqual(got["plays"], [dict(ids=["a", "b", "c", "d"], start=2, label="To check")])
        self.assertTrue(got["listen"])  # answering it moves on, as after Listen through these

    def test_a_song_the_to_check_queue_doesnt_have_starts_the_list_from_it(self):
        self.assertEqual(self.out["notInTheQueue"]["plays"], [dict(ids=["a", "b", "c", "d"], start=3, label="To check")])

    def test_a_decided_song_plays_then_the_ones_to_decide_after_it(self):
        self.assertEqual(self.out["decided"]["plays"], [dict(ids=["a", "x", "b", "c", "d"], start=1, label="To check")])

    def test_it_never_plays_another_song_than_the_one_you_chose(self):
        self.assertEqual(self.out["stray"]["plays"], [dict(ids=["z", "a", "b"], start=0, label="To check")])

    def test_the_lists_play_buttons_and_quick_mode_go_through_it(self):
        card = body_of(self.app, "\nfunction itemCard(")
        self.assertIn("hearOnCheck(it.s.id, queue ? queue(it.s.id) : [it.s.id])", card)
        self.assertNotIn("playQueue([it.s.id]", card)
        self.assertIn("hearOnCheck(id, order)", body_of(self.app, "\nfunction pageQuick("))


if __name__ == "__main__":
    unittest.main()
