"""What the player remembers on the page: the queues you moved on from (to pick up again where each stopped), a day of History played again in
its order, which answered questions a song's panel stops showing, and the letters that are shortcuts only when they aren't part of one of the
app's words. Standard library only, and node when it's there:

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
from test_check_queue import body_of, read  # noqa: E402


def line(app, head):
    return re.search(rf"^{re.escape(head)}.*$", app, re.M).group(0)


def block(app, head):  # a const that's an arrow function over several lines
    start = app.index(head)
    return app[start:app.index("\n};\n", start) + 4]


HARNESS = r"""
const data = {}, room = { left: Infinity };
const localStorage = { setItem(k, v) { if (v.length > room.left) throw new Error("full"); data[k] = v; } };
const store = (k) => data[k];
const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;
const songName = (s) => s.title;
let S, P, said, loaded, earlier = [], queueHeard = false;
const audio = { currentTime: 0 };
const current = () => S.byId.get(P.queue[P.i]);
const toast = (w) => said.push(w);
const loadCurrent = (autoplay, at) => { loaded = { autoplay, at, id: P.queue[P.i] }; };
const paintQueues = () => {};
%(helpers)s
const songs = (...ids) => new Map(ids.map((id) => [id, { id, title: id.toUpperCase() }]));
const on = (queue, i, label, name, at) => { P = { queue: [...queue], i, label: label || "", name: name || "", original: null, radio: null }; audio.currentTime = at || 0; queueHeard = true; };
const reset = (...ids) => { S = { byId: songs(...ids), listen: true }; earlier = []; said = []; loaded = null; room.left = Infinity; for (const k in data) delete data[k]; };
const titles = () => earlier.map((q) => q.label || q.name);
const out = {};

out.spells = Object.fromEntries(["a", "al", "alien", "m", "mo", "moo", "war", "sto", "bo", "dan", "xl", "l", "o", "n"].map((t) => [t, spells(t, ["warp", "stop", "moo", "aliens", "dance", "bob", "acid"])]));

reset("a", "b", "c", "d");
on(["a", "b", "c"], 1, "Album", "", 42);
keepQueue({ name: "Other", ids: ["d"] });
out.kept = earlier.map((q) => ({ label: q.label, queue: q.queue, i: q.i, at: q.at, size: q.size, when: /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d$/.test(q.when) }));
out.saved = JSON.parse(data["curator-queues"]).length;

reset("a", "b");
on(["a", "b"], 0, "Album");
queueHeard = false;
keepQueue({ name: "Other", ids: ["b"] });
out.neverHeard = earlier.length;

reset("a", "b");
on(["a", "b"], 0, "To check");
keepQueue({ name: "Other", ids: ["b"] });
out.work = earlier.length;

reset("a", "b", "c");
on(["a", "b", "c"], 0, "", "All your songs");
keepQueue({ name: "All your songs", ids: ["c", "b", "a"] });
out.sameListOtherSong = earlier.length;
keepQueue({ name: "All your songs", ids: ["a", "b"] });
out.sameNameOtherSongs = earlier.length;

reset("a", "b", "c");
on(["a", "b"], 0, "Album");
keepQueue({ name: "x", ids: ["c"] });
on(["a", "b", "c"], 2, "Album");
keepQueue({ name: "y", ids: ["c"] });
out.oneOfEach = earlier.map((q) => [q.label, q.i]);

reset(...Array.from({ length: 25 }, (_, k) => `s${k}`));
for (let k = 0; k < 25; k++) { on([`s${k}`], 0, `List ${k}`); keepQueue({ name: "next", ids: ["zz"] }); }
out.twenty = [earlier.length, earlier[0].label, earlier[19].label];

reset(...Array.from({ length: 3000 }, (_, k) => `t${k}`));
on(Array.from({ length: 3000 }, (_, k) => `t${k}`), 2000, "Shuffle");
keepQueue({ name: "x", ids: ["q"] });
out.long = { length: earlier[0].queue.length, at: earlier[0].queue[earlier[0].i], size: earlier[0].size };

reset("a", "b", "c", "d", "e");
for (let k = 0; k < 5; k++) { on(["a", "b", "c"], 0, `List ${k}`); keepQueue({ name: "x", ids: ["z"] }); }
room.left = JSON.stringify(earlier.slice(0, 2)).length;
saveEarlier();
out.room = titles();

reset("a", "b", "c", "x", "y");
on(["a", "b", "c"], 1, "Album", "", 75);
keepQueue({ name: "x", ids: ["x"] });
on(["x", "y"], 0, "Radio: X", "", 10);
resumeQueue(earlier[0]);
out.resumed = { queue: P.queue, i: P.i, label: P.label, loaded, heard: queueHeard, earlier: titles(), said };

reset("a", "c", "x");
earlier = [{ label: "Album", name: "", queue: ["a", "b", "c"], i: 1, at: 75, size: 3, when: "2026-12-01T10:00:00" }];
on(["x"], 0, "", "", 5);
resumeQueue(earlier[0]);
out.itsSongHasGone = { queue: P.queue, i: P.i, loaded };

reset("x");
earlier = [{ label: "Album", name: "", queue: ["a", "b"], i: 0, at: 3, size: 2, when: "2026-12-01T10:00:00" }];
on(["x"], 0, "", "", 5);
resumeQueue(earlier[0]);
out.allGone = { left: earlier.length, said, still: P.queue };

reset("a", "b", "c");
out.title = [queueTitle({ label: "", name: "", queue: ["zz", "b", "c"], size: 3 }), queueTitle({ label: "", name: "Search \u201cacid\u201d", queue: ["a"], size: 1 }), queueTitle({ label: "Radio: A", name: "", queue: ["a"], size: 1 })];

data["curator-queues"] = JSON.stringify([{ label: "Fine", queue: ["a"], i: 0 }, { label: "No songs", queue: [], i: 0 }, { label: "Past the end", queue: ["a"], i: 3 }, null, "text"]);
out.read = readEarlier().map((q) => q.label);
data["curator-queues"] = "not json";
out.readBroken = readEarlier();

reset("a", "b", "c", "d");
const day = [{ id: "d", at: "5" }, { id: "b", at: "4" }, { id: "c", at: "3" }, { id: "gone", at: "2" }, { id: "b", at: "1" }, { id: "a", at: "0" }];
out.fromC = daySession(day, day[2]);
out.fromFirstB = daySession(day, day[4]);
out.fromLast = daySession(day, day[0]);

const ago = (hours) => { const d = new Date(Date.now() - hours * 36e5), z = (n) => String(n).padStart(2, "0"); return `${d.getFullYear()}-${z(d.getMonth() + 1)}-${z(d.getDate())}T${z(d.getHours())}:${z(d.getMinutes())}:${z(d.getSeconds())}`; };
out.longAgo = [answeredLongAgo({ action: "keep", at: ago(30) }), answeredLongAgo({ action: "added", at: ago(48) }), answeredLongAgo({ action: "keep", at: ago(2) }),
  answeredLongAgo({ action: "genre", at: ago(300) }), answeredLongAgo({ action: "add", at: ago(300) }), answeredLongAgo({ action: "keep" }), answeredLongAgo(null)];
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "needs node to run the page's own code")
class WhatThePlayerRemembers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app = read("app.js")
        parts = [line(app, "const QUEUES_KEPT = "), line(app, "const sameSongs = "), block(app, "const queueTitle = "), line(app, "const spells = "),
                 line(app, "const SETTLED = "), line(app, "const answeredLongAgo = ")]
        parts += [body_of(app, f"\nfunction {name}(") for name in ("readEarlier", "saveEarlier", "keepQueue", "resumeQueue", "daySession")]
        run = subprocess.run(["node", "-e", HARNESS % dict(helpers="\n".join(parts))], capture_output=True, text=True, encoding="utf-8", timeout=60)
        if run.returncode:
            raise AssertionError(run.stderr)
        cls.out = json.loads(run.stdout)

    def test_a_letter_that_carries_on_a_word_isnt_a_shortcut(self):
        spelled = {typed for typed, yes in self.out["spells"].items() if yes}
        self.assertEqual(spelled, {"al", "alien", "mo", "moo", "war", "sto", "bo", "dan"})

    def test_a_queue_you_move_on_from_is_kept_where_it_stopped(self):
        self.assertEqual(self.out["kept"], [dict(label="Album", queue=["a", "b", "c"], i=1, at=42, size=3, when=True)])
        self.assertEqual(self.out["saved"], 1)

    def test_a_queue_that_never_played_isnt_kept(self):
        self.assertEqual(self.out["neverHeard"], 0)

    def test_to_check_isnt_a_queue_to_go_back_to(self):
        self.assertEqual(self.out["work"], 0)

    def test_the_same_list_from_another_song_is_the_same_queue(self):
        self.assertEqual(self.out["sameListOtherSong"], 0)
        self.assertEqual(self.out["sameNameOtherSongs"], 1)

    def test_one_of_each_and_the_newest(self):
        self.assertEqual(self.out["oneOfEach"], [["Album", 2]])

    def test_the_last_twenty_newest_first(self):
        self.assertEqual(self.out["twenty"], [20, "List 24", "List 5"])

    def test_a_long_queue_keeps_the_part_around_where_it_stopped(self):
        self.assertEqual(self.out["long"], dict(length=1500, at="t2000", size=3000))

    def test_when_the_browser_runs_out_of_room_the_oldest_go(self):
        self.assertEqual(self.out["room"], ["List 4", "List 3"])

    def test_picking_one_up_again_starts_where_it_stopped_and_keeps_the_one_on_now(self):
        self.assertEqual(self.out["resumed"], dict(queue=["a", "b", "c"], i=1, label="Album", loaded=dict(autoplay=True, at=75, id="b"), heard=False, earlier=["Radio: X"], said=["Back to Album."]))

    def test_if_its_song_has_gone_it_goes_on_from_the_next(self):
        self.assertEqual(self.out["itsSongHasGone"], dict(queue=["a", "c"], i=1, loaded=dict(autoplay=True, at=0, id="c")))

    def test_a_queue_with_nothing_left_goes(self):
        self.assertEqual(self.out["allGone"], dict(left=0, said=["None of those songs are here any more."], still=["x"]))

    def test_a_queue_with_no_name_goes_by_its_first_song(self):
        self.assertEqual(self.out["title"], ["B and 2 more songs", "Search \u201cacid\u201d", "Radio: A"])

    def test_what_the_browser_kept_is_read_with_care(self):
        self.assertEqual(self.out["read"], ["Fine"])
        self.assertEqual(self.out["readBroken"], [])

    def test_a_day_plays_again_in_its_order_from_the_song_picked(self):
        self.assertEqual(self.out["fromC"], dict(ids=["a", "c", "b", "d"], start=1))
        self.assertEqual(self.out["fromFirstB"], dict(ids=["a", "b", "c", "d"], start=1))
        self.assertEqual(self.out["fromLast"], dict(ids=["a", "b", "c", "d"], start=3))

    def test_a_settled_answer_leaves_the_panel_after_a_day(self):
        self.assertEqual(self.out["longAgo"], [True, True, False, False, False, False, False])


if __name__ == "__main__":
    unittest.main()
