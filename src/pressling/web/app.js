"use strict";

/* ---------- small helpers ---------- */
const $ = (s, r = document) => r.querySelector(s);
const view = $("#view");
const SVGNS = "http://www.w3.org/2000/svg";

function fill(n, attrs, kids) {
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") n.setAttribute("class", v);
    else if (k === "dataset") Object.assign(n.dataset, v);
    else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
    else if (k === "href" && !/^(#|blob:|https?:\/\/)/i.test(v)) continue; // a link goes somewhere in the app, to a file made here, or to the web: anything else (a script in a file's comment tag, say) is left out
    else n.setAttribute(k, v === true ? "" : v);
  }
  for (const c of kids.flat(Infinity)) if (c !== null && c !== undefined && c !== false) n.append(c.nodeType ? c : String(c));
  return n;
}
const el = (tag, attrs, ...kids) => fill(document.createElement(tag), attrs, kids); // text always goes in as text, never as HTML
const svg = (tag, attrs, ...kids) => fill(document.createElementNS(SVGNS, tag), attrs, kids);
document.addEventListener("error", (e) => { const t = e.target; if (t instanceof HTMLImageElement && t.closest(".mosaic, .four-up, .disc-label, #np-cover")) t.style.visibility = "hidden"; }, true); // a cover that won't load leaves an empty square, not the browser's broken-picture sign (a song's own cover gets a white label instead: coverEl)

const ICONS = {
  dots: "M5 10.4a1.6 1.6 0 1 0 0 3.2a1.6 1.6 0 1 0 0-3.2zM12 10.4a1.6 1.6 0 1 0 0 3.2a1.6 1.6 0 1 0 0-3.2zM19 10.4a1.6 1.6 0 1 0 0 3.2a1.6 1.6 0 1 0 0-3.2z", // More
  home: "M3 11.5 12 4l9 7.5M5.5 9.7V20h13V9.7", music: "M9 18V5l11-2v13M9 18a3 3 0 1 1-6 0 3 3 0 0 1 6 0zM20 16a3 3 0 1 1-6 0 3 3 0 0 1 6 0z",
  ears: "M4 15v-3a8 8 0 0 1 16 0v3M4 15h3v5H5a1 1 0 0 1-1-1zM20 15h-3v5h2a1 1 0 0 0 1-1z", bars: "M5 20v-6M12 20V5M19 20v-10",
  search: "M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14zM20 20l-4-4", grid: "M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z", rows: "M4 6h16M4 12h16M4 18h16",
  shield: "M12 3l7.5 3v5.5c0 4.6-3.1 7.8-7.5 9.5-4.4-1.7-7.5-4.9-7.5-9.5V6zM8.7 12l2.4 2.4 4.3-4.6",
  link: "M14 4h6v6M20 4l-9 9M19 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1h5", bag: "M6 8h12l1.2 12H4.800zM9 11V6a3 3 0 0 1 6 0v5", panel: "M4 5h16v14H4zM15 5v14", listadd: "M4 6h13M4 12h8M4 18h8M17 12v8M13 16h8",
  help: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM9.5 9.4a2.6 2.6 0 0 1 5 .6c0 1.7-2.5 2.2-2.5 3.7M12 17h.01", dash: "M5 12h14", x: "M6 6l12 12M18 6 6 18",
  sun: "M12 17a5 5 0 1 0 0-10 5 5 0 0 0 0 10zM12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4",
  moon: "M21 13A9 9 0 1 1 11 3a7 7 0 0 0 10 10z", refresh: "M20 11a8 8 0 0 0-14.3-4.3L4 9M4 4v5h5M4 13a8 8 0 0 0 14.3 4.3L20 15M20 20v-5h-5",
  vol: "M4 9.5v5h3.5L13 19V5L7.5 9.5zM16.5 9a4 4 0 0 1 0 6M19 6.5a8 8 0 0 1 0 11", tick: "M4.5 12.5 10 18 20 7", flag: "M5 21V4M5 4h12l-2 4 2 4H5",
  warn: "M12 4 2.5 20h19zM12 10v4.5M12 17.5h.01", sliders: "M4 7h9M17 7h3M4 17h3M11 17h9M15 5v4M9 15v4", shuffle: "M16 4h5v5M4 20 21 4M21 15v5h-5M15 15l6 5M4 4l5 5",
  play: "M8 5v14l11-7z", pause: "M7 5h3.5v14H7zM13.5 5H17v14h-3.5z", prev: "M19 6v12l-9-6zM6 6h2.2v12H6z", next: "M5 6v12l9-6zM15.8 6H18v12h-2.2z",
  repeat: "M17 2l4 4-4 4M3 11V9a3 3 0 0 1 3-3h15M7 22l-4-4 4-4M21 13v2a3 3 0 0 1-3 3H3", upnext: "M4 6h16M4 12h9M4 18h9M16 12.500v7l5.500-3.500z",
  kick: "M3 12h4l2.500-7 4 14 2.500-7h5", flash: "M13 3 5 14h6l-1 7 8-11h-6z", screen: "M3 5h18v12H3zM8 21h8M12 17v4", heart: "M12 20.500s-7.500-4.600-9.200-9.200C1.700 8.200 3.600 5 6.800 5c2.200 0 3.900 1.200 5.200 3 1.300-1.800 3-3 5.200-3 3.200 0 5.100 3.200 4 6.300-1.700 4.600-9.200 9.200-9.200 9.200z", sparkle: "M11 4l1.800 5.700L18.500 11.500l-5.700 1.800L11 19l-1.800-5.700L3.500 11.500l5.700-1.800zM19 3v4M17 5h4", grip: "M9 6h.01M15 6h.01M9 12h.01M15 12h.01M9 18h.01M15 18h.01", fade: "M3 6c7 0 11 12 18 12M3 18c7 0 11-12 18-12", radio: "M12 13.5a1.500 1.500 0 1 0 0-3 1.500 1.500 0 0 0 0 3zM8.200 8a5.500 5.500 0 0 0 0 8M15.800 8a5.500 5.500 0 0 1 0 8M5.200 5a10 10 0 0 0 0 14M18.800 5a10 10 0 0 1 0 14", plus: "M12 5v14M5 12h14", minus: "M5 12h14", rec: "M12 6.500a5.500 5.500 0 1 0 0 11 5.500 5.500 0 0 0 0-11z", code: "M8 7l-5 5 5 5M16 7l5 5-5 5M13.500 5l-3 14", import: "M12 4v11M8 11l4 4 4-4M5 14v5a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-5", chevron: "M6 9l6 6 6-6", expand: "M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5", even: "M6 9v6M10 9v6M14 9v6M18 9v6M3 5h18M3 19h18", user: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4.500 20a7.500 7.500 0 0 1 15 0",
  morph: "M4 12a8 8 0 0 1 8-8h8v8a8 8 0 0 1-8 8H4zM9 12h6", pin: "M9 4h6M10 4v6l-3 4h10l-3-4V4M12 14v6", disc: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 14.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z", tag: "M4 4h7.5l8.500 8.500-7.500 7.500L4 11.500zM8 8h.01", export: "M12 15V4M8 8l4-4 4 4M5 14v5a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-5",
  youtube: "M2.5 12c0-2.6.2-4.3.5-5.2.3-1 1-1.6 2-1.8C6.6 4.7 9.4 4.5 12 4.5s5.4.2 7 .5c1 .2 1.7.8 2 1.8.3.9.5 2.6.5 5.2s-.2 4.3-.5 5.2c-.3 1-1 1.6-2 1.8-1.6.3-4.4.5-7 .5s-5.4-.2-7-.5c-1-.2-1.7-.8-2-1.8-.3-.9-.5-2.6-.5-5.2zM10 9.2v5.6l4.8-2.8z",
  spotify: "M12 3a9 9 0 1 0 0 18 9 9 0 1 0 0-18zM7.4 9.4c3.3-1 6.9-.7 9.6.9M8 12.4c2.7-.8 5.6-.5 7.9.8M8.7 15.3c2.1-.5 4.2-.3 6 .6", // Find it on
};
const FILLED = new Set(["play", "pause", "prev", "next", "dots"]);
function icon(name, size = 18, cls) {
  const solid = FILLED.has(name);
  return svg("svg", { viewBox: "0 0 24 24", width: size, height: size, "aria-hidden": "true", class: cls, fill: solid ? "currentColor" : "none",
    stroke: solid ? "none" : "currentColor", "stroke-width": 1.9, "stroke-linecap": "round", "stroke-linejoin": "round" }, svg("path", { d: ICONS[name] }));
}

const genresOf = (s) => [s.genre, ...(s.wide ? [] : s.also || [])].filter(Boolean); // the one on the file, then the others Discogs lists. A compilation's are the whole album's, so they don't count
const logo = () => el("span", { class: "logo", "aria-hidden": "true" }); // drawn by the stylesheet, because a picture in a file can't take the app's color
const fmt = (n) => Number(n).toLocaleString("en-US");
const plural = (n, one, many) => `${fmt(n)} ${n === 1 ? one : many || one + "s"}`;
const sum = (xs) => xs.reduce((a, b) => a + (b || 0), 0);
const fold = (t) => (t || "").normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase();
const songName = (s) => [s.artist, s.title].filter(Boolean).join(" - ");
const coverUrl = (s) => `/cover/${s.id}?v=${s.v}`;
const q2 = (o) => new URLSearchParams(Object.entries(o).filter(([, v]) => v !== "" && v !== null && v !== undefined)).toString();
const exactTime = (iso) => String(iso || "").replace("T", " ").slice(0, 16); // 2026-11-12 23:49, for a tooltip
function ago(iso) { // when, in words: "just now", "today at 14:02", "16 days ago", and past a month the date. The app keeps times as 2026-11-12T23:49 (local)
  const then = new Date(iso), day = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime();
  if (!iso || isNaN(then)) return iso || "";
  const mins = Math.round((Date.now() - then) / 60000), days = Math.round((day(new Date()) - day(then)) / 86400000), at = String(iso).slice(11, 16);
  if (mins < 1) return "just now";
  if (mins < 60) return `${plural(mins, "minute")} ago`;
  if (days <= 0) return at ? `today at ${at}` : "today";
  if (days === 1) return at ? `yesterday at ${at}` : "yesterday";
  if (days < 31) return `${days} days ago`;
  return then.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
}

function clock(secs) {
  if (secs === null || secs === undefined || !isFinite(secs)) return "–";
  const s = Math.round(secs), h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), ss = String(s % 60).padStart(2, "0");
  return h ? `${h}:${String(m).padStart(2, "0")}:${ss}` : `${m}:${ss}`;
}
function longTime(secs) {
  const mins = Math.round(secs / 60), d = Math.floor(mins / 1440), h = Math.floor((mins % 1440) / 60), m = mins % 60; // whole minutes first: rounded at the end, two hours less a few seconds read "1 h 60 min"
  if (d) return `${plural(d, "day")} ${h} h`;
  return h ? `${h} h ${m} min` : `${m} min`;
}
function tally(items) {
  const m = new Map();
  for (const k of items) if (k) m.set(k, (m.get(k) || 0) + 1);
  return [...m].sort((a, b) => b[1] - a[1] || String(a[0]).localeCompare(String(b[0])));
}
function niceMax(v) { // a clean top for the axis whose half is clean too, close enough that the data fills the chart
  if (v <= 10) return Math.max(2, 2 * Math.ceil(v / 2));
  const p = Math.pow(10, Math.floor(Math.log10(v))), m = v / p;
  return [1, 1.2, 1.6, 2, 3, 4, 5, 6, 8, 10].find((x) => m <= x) * p;
}

/* ---------- state ---------- */
const S = { songs: [], byId: new Map(), lib: [], decisions: {}, progress: {}, meta: {}, songView: "list", sort: { key: "artist", dir: 1 }, list: [], listen: false, observers: [], lists: new Map(), inSpotify: new Map(), inOwn: new Map() };
const TRUST = {
  verified: { label: "Verified", long: "Confirmed against Discogs or MusicBrainz.", icon: "shield", cls: "good" },
  auto: { label: "Auto-matched", long: "Matched to a Discogs record by the app, by name and length, or you picked the version. Nobody has double-checked it.", icon: "tick", cls: "auto" },
  source: { label: "From the source", long: "Taken from the artist's own upload or an official video, not a record database.", icon: "link", cls: "warn" },
  unverified: { label: "Unverified", long: "No source confirms it. It's in your library because you kept it.", icon: "help", cls: "serious" },
  unknown: { label: "No record", long: "Not in the log, so there's no note on how it was checked.", icon: "dash", cls: "muted" },
};
const KINDS = {
  genre: { label: "Genre by ear", hint: "More than one genre could fit." },
  waiting: { label: "Not in the library yet", hint: "Couldn't be verified." },
  auto: { label: "Double-check", one: "Added by Curate", hint: "Curate added these with nobody checking. Listen, look, and say if it's right." },
  flag: { label: "Flagged by you", hint: "You marked this one." },
  problem: { label: "Something looked off", hint: "The last write needs a look." },
  quality: { label: "Low quality", hint: "A better copy might exist." },
  better: { label: "Maybe a better copy", hint: "Found online. Yours stays unless you say otherwise." },
  unverified: { label: "Unverified, kept on purpose", hint: "Only if you change your mind." },
  cover: { label: "No cover", hint: "Empty until a verified one turns up." },
  spotify: { label: "Might be on Spotify", hint: "Listen and compare before saying it's the same." },
  playlist: { label: "Playlist ideas", one: "Playlist idea", hint: "Songs that might belong in one of your playlists." },
};
const ORDER = Object.keys(KINDS);
const NEEDS = new Set(["genre", "waiting", "flag", "problem"]);
const allItems = () => S.songs.flatMap((s) => s.checks.map((c) => ({ s, c, key: `${c.kind}:${s.key}` })));
const checkedNow = new Set(); // the Double-check songs you said look right since the page was loaded, so they show as answered, with Undo
const isDone = (it) => it.c.kind !== "flag" && (!!S.decisions[it.key] || checkedNow.has(it.key));
const needsYou = () => allItems().filter((it) => NEEDS.has(it.c.kind) && !isDone(it)).length;
const extra = (name) => !S.meta || !S.meta.extras || S.meta.extras[name] !== false; // the Curator and Spotify are extras: on unless they're turned off in Settings
const SPOTIFY_KINDS = new Set(["spotify", "playlist"]);
function hideExtras(d) { // what an extra that's off would show isn't handed to the page at all
  if (!extra("curator")) { d.songs.forEach((s) => { s.checks = []; }); d.meta.curate = null; } // nothing to check, and nothing to curate
  if (!extra("spotify")) {
    d.songs.forEach((s) => { s.checks = s.checks.filter((c) => !SPOTIFY_KINDS.has(c.kind)); });
    Object.assign(d.meta, { my_playlists: [], spotify: { ready: false, playlists: [], to_remove: [] } });
  }
}
function paintExtras() { // the menu shows the Curator's pages only while it's on
  for (const page of ["check", "get", "progress"]) { const n = $(`.nav[data-page="${page}"]`); if (n) n.hidden = !extra("curator"); }
}

async function load() {
  const r = await fetch("/api/all", { cache: "no-store" });
  if (!r.ok) throw new Error(`server said ${r.status}`);
  const d = await r.json();
  S.setup = d.setup || null;
  document.body.classList.toggle("setup", !!S.setup);
  if (S.setup) return;
  S.songs = d.songs; S.decisions = d.decisions; S.progress = d.progress; S.meta = d.meta;
  hideExtras(d);
  paintExtras();
  checkedNow.clear(); // the songs come back verified now, with nothing left to double-check
  const was = S.byId;
  S.byId = new Map(d.songs.map((s) => [s.id, s]));
  reconcile(was); // what's queued follows any song whose file has moved
  const playing = current(), after = S.byId.get(P.queue[upNext()]);
  if (quietOn(playing)) learnEdges(playing); // these are new songs to the page now: where their sound starts and ends is asked again. The server knows each file by its name and size, so a moved file keeps what was measured and a better copy is measured afresh
  if (quietOn(after)) learnEdges(after);
  S.lib = d.songs.filter((s) => s.area === "library");
  indexLists();
  $("#genres").replaceChildren(...tally(S.lib.map((s) => s.genre)).map(([g]) => el("option", { value: g })));
  badge();
  if (S.meta.curate && S.meta.curate.running) watchCurate(); // the page was reloaded during a run
  if (S.meta.export && S.meta.export.running) watchExport();
}

const OWN = "own:"; // how the Songs page tells a playlist made here from a Spotify one, which can have the same name
const ownList = (key) => (S.meta.own_playlists || []).find((p) => OWN + p.id === key);
const isSmart = (p) => !!(p && p.smart); // a smart playlist keeps rules, not songs: its songs are the ones they let through now
const smartHref = (p) => `#/songs?${q2({ smart: p.id })}`;
const listName = (key) => (key.startsWith(OWN) ? (ownList(key) || { name: "A deleted playlist" }).name : key);
function indexLists() {
  const own = S.meta.own_playlists || [], spotify = S.meta.my_playlists || [], places = (ids) => new Map(ids.map((id, i) => [id, i]));
  S.lists = new Map([...spotify.map((p) => [p.name, places(p.ids)]), ...own.filter((p) => !isSmart(p)).map((p) => [OWN + p.id, places(p.ids)])]);
  const whereIs = (lists, key = "ids") => { const m = new Map(); for (const p of lists) for (const id of p[key] || []) m.set(id, [...(m.get(id) || []), p.name]); return m; };
  S.inSpotify = whereIs(spotify);
  S.streamedIn = whereIs(spotify, "streamed"); // the playlists that have a song only as Spotify's own copy: your file isn't in them
  for (const p of own.filter(isSmart)) { // a smart playlist's songs, from its rules: after the others, since its rules can look in them (your favourites too)
    p.ids = smartSongs(p).map((s) => s.id);
    S.lists.set(OWN + p.id, places(p.ids));
  }
  S.inOwn = whereIs(own);
  paintHearts();
  paintRailLists();
}
function paintRailLists() { // the space under the menu: Favourites first, then the playlists made here, then Spotify's
  const box = $("#rail-lists");
  if (!box || !S.meta) return;
  const shown = new URLSearchParams(location.hash.split("?")[1] || ""), here = shown.get("smart") ? OWN + shown.get("smart") : shown.get("playlist") || "";
  const row = (key, name, count, mark, href = `#/songs?${q2({ playlist: key, area: "all" })}`, title = name) => el("a", { class: `rail-list${here === key ? " on" : ""}`, href, title }, mark || null, el("span", { class: "rail-name" }, name), el("span", { class: "rail-count" }, fmt(count)));
  const own = [...(S.meta.own_playlists || [])].sort((a, b) => (b.name === FAVOURITES) - (a.name === FAVOURITES)), spotify = (S.meta.my_playlists || []).filter((p) => p.ids.length).sort((a, b) => a.name.localeCompare(b.name));
  box.replaceChildren(...[own.length ? el("div", { class: "rail-head" }, "Local") : null, ...own.map((p) => (isSmart(p) ? row(OWN + p.id, p.name, p.ids.length, icon("sparkle", 13, "rail-smart"), smartHref(p), ((w) => (w === p.name ? w : `${p.name}: ${w}`))(rulesWords(p.smart.rules) || "Every song in your library"))
      : row(OWN + p.id, p.name, p.ids.length, p.name === FAVOURITES ? icon("heart", 13, "rail-heart") : null))),
    spotify.length ? el("div", { class: "rail-head", title: "Your Spotify playlists, with only the songs you have as files" }, "On Spotify") : null, ...spotify.map((p) => row(p.name, p.name, p.ids.length))].filter(Boolean));
}
const playlistChores = () => !extra("spotify") ? 0 : [...waitingToAdd(), ...waitingToTakeOut()].reduce((n, [, d]) => n + lines(d.note).length, 0) + sum(((S.meta.spotify || {}).to_remove || []).map((r) => r.count));
function badge() { // the menu's counts are things waiting for you (style.css draws them as badges), and say what they count when pointed at
  const c = $("#check-count"), g = $("#get-count"), a = $("#add-count"), n = needsYou(), f = freshSongs(), m = playlistChores();
  if (c) { c.textContent = n || ""; c.title = n ? `${plural(n, "song")} waiting for you` : ""; }
  if (g) { g.textContent = f || ""; g.title = f ? `${plural(f, "new song")} in your downloads, for Curate` : ""; }
  if (a) { a.textContent = m || ""; a.title = m ? `${plural(m, "song")} to drag in or take out on Spotify` : ""; }
}
const lines = (text) => (text || "").split("\n").filter(Boolean);
const waitingToAdd = () => Object.entries(S.decisions).filter(([, d]) => d.action === "add");
const waitingToTakeOut = () => Object.entries(S.decisions).filter(([, d]) => d.kind === "unlist" && d.action === "remove"); // songs you said to take out of a Spotify playlist
const emptyNote = (text, ...more) => el("div", { class: "empty" }, el("p", {}, text), more.some(Boolean) ? el("div", { class: "empty-go" }, more) : null); // nothing to show: a blank record (drawn in style.css), the words, and what you can do about it
let toastTimer;
function toast(msg) {
  const t = $("#toast");
  t.textContent = msg; t.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (t.hidden = true), 4200);
}

/* ---------- tooltips ---------- */
const tipBox = $("#tip");
function showTip(x, y, value, rest) {
  tipBox.replaceChildren(el("strong", {}, value), " ", rest);
  tipBox.hidden = false;
  const r = tipBox.getBoundingClientRect();
  tipBox.style.left = `${Math.max(8, Math.min(innerWidth - r.width - 8, x + 12))}px`;
  tipBox.style.top = `${Math.max(8, y - r.height - 10)}px`;
}
const hideTip = () => (tipBox.hidden = true);
function hoverable(node, value, rest) {
  node.addEventListener("pointermove", (e) => showTip(e.clientX, e.clientY, value, rest));
  node.addEventListener("pointerleave", hideTip);
  node.addEventListener("focus", () => { const r = node.getBoundingClientRect(); showTip(r.left + r.width / 2, r.top, value, rest); });
  node.addEventListener("blur", hideTip);
}

/* ---------- charts ---------- */
function responsive(box, draw) {
  let w = 0;
  const go = () => { const n = box.clientWidth; if (n && n !== w) { w = n; box.replaceChildren(); draw(n); } };
  const ro = new ResizeObserver(go);
  ro.observe(box);
  S.observers.push(ro);
  go();
}
function twin(head, rows, label = "Show as a table") {
  return el("details", { class: "twin" }, el("summary", {}, label),
    el("div", { class: "scroll" }, el("table", { class: "mini" }, el("thead", {}, el("tr", {}, head.map((h) => el("th", {}, h)))),
      el("tbody", {}, rows.map((r) => el("tr", {}, r.map((c) => el("td", {}, c))))))));
}
function columns(box, data, opts) {
  responsive(box, (W) => {
    const H = 214, P = { l: 30, r: 4, t: 20, b: 22 }, iw = W - P.l - P.r, ih = H - P.t - P.b;
    const peak = Math.max(...data.map((d) => d.y)), top = niceMax(peak), base = P.t + ih;
    const sy = (v) => base - (v / top) * ih, band = iw / data.length, bw = Math.min(24, Math.max(3, band - 2));
    const stride = opts.ticks ? Math.max(1, Math.ceil(data.length / Math.max(2, Math.floor(iw / opts.ticks)))) : 0; // else: every fifth year
    const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, height: H, role: "group", "aria-label": opts.label });
    const axis = svg("g", { class: "axis" });
    for (const v of [top / 2, top]) {
      root.append(svg("line", { class: "gridline", x1: P.l, x2: W - P.r, y1: sy(v), y2: sy(v) }));
      axis.append(svg("text", { x: P.l - 6, y: sy(v) + 4, "text-anchor": "end" }, fmt(v)));
    }
    root.append(svg("line", { class: "baseline", x1: P.l, x2: W - P.r, y1: base, y2: base }), axis);
    let capped = false;
    data.forEach((d, i) => {
      const x = P.l + band * i + (band - bw) / 2, y = Math.min(sy(d.y), base - (d.y ? 2 : 0)), r = Math.min(4, bw / 2, base - y);
      const can = opts.pick && (!opts.only || opts.only(d));
      const hit = svg("rect", { class: `hit${can ? "" : " still"}`, x: P.l + band * i, y: P.t, width: band, height: ih, tabindex: 0, role: can ? "button" : "img", "aria-label": `${d.x}: ${plural(d.y, "song")}` });
      hoverable(hit, plural(d.y, "song"), String(d.x));
      if (can) {
        hit.addEventListener("click", () => opts.pick(d));
        hit.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); opts.pick(d); } }); // Space as well, like any button
      }
      root.append(hit);
      if (d.y) root.append(svg("path", { class: `col${d.hi ? " hi" : ""}`, d: `M${x} ${base}V${y + r}Q${x} ${y} ${x + r} ${y}H${x + bw - r}Q${x + bw} ${y} ${x + bw} ${y + r}V${base}Z` }));
      if (stride ? i % stride === 0 : d.x % 5 === 0) axis.append(svg("text", { x: P.l + band * i + band / 2, y: H - 6, "text-anchor": "middle" }, String(d.tick ?? d.x)));
      if (d.y === peak && !capped) { capped = true; root.append(svg("text", { class: "cap", x: x + bw / 2, y: y - 6, "text-anchor": "middle" }, fmt(d.y))); }
    });
    box.append(root);
  });
}
function growth(box, points, label) {
  responsive(box, (W) => {
    const H = 190, P = { l: 34, r: 34, t: 14, b: 22 }, iw = W - P.l - P.r, ih = H - P.t - P.b, top = niceMax(points[points.length - 1].total), base = P.t + ih;
    const sx = (i) => P.l + (points.length > 1 ? (i / (points.length - 1)) * iw : iw / 2), sy = (v) => base - (v / top) * ih;
    const root = svg("svg", { viewBox: `0 0 ${W} ${H}`, height: H, role: "img", "aria-label": `Songs in the library over time, reaching ${points[points.length - 1].total}` });
    const axis = svg("g", { class: "axis" });
    for (const v of [top / 2, top]) {
      root.append(svg("line", { class: "gridline", x1: P.l, x2: W - P.r, y1: sy(v), y2: sy(v) }));
      axis.append(svg("text", { x: P.l - 6, y: sy(v) + 4, "text-anchor": "end" }, fmt(v)));
    }
    const stride = Math.max(1, Math.ceil(points.length / Math.max(2, Math.floor(iw / 90))));
    points.forEach((p, i) => { if (i % stride === 0) axis.append(svg("text", { x: sx(i), y: H - 6, "text-anchor": "middle" }, label(p.t, true))); });
    const line = points.map((p, i) => `${i ? "L" : "M"}${sx(i)} ${sy(p.total)}`).join("");
    const lastI = points.length - 1, last = points[lastI];
    const cross = svg("line", { class: "cross", y1: P.t, y2: base, visibility: "hidden" });
    const dot = svg("circle", { class: "dot", r: 5, visibility: "hidden" });
    root.append(svg("line", { class: "baseline", x1: P.l, x2: W - P.r, y1: base, y2: base }), axis,
      svg("path", { class: "area", d: `${line}L${sx(lastI)} ${base}L${sx(0)} ${base}Z` }), svg("path", { class: "line", d: line }), cross,
      svg("circle", { class: "dot", cx: sx(lastI), cy: sy(last.total), r: 5 }),
      svg("text", { class: "cap", x: sx(lastI) + 9, y: sy(last.total) + 4 }, fmt(last.total)), dot);
    root.addEventListener("pointermove", (e) => {
      const r = root.getBoundingClientRect(), x = ((e.clientX - r.left) / r.width) * W;
      const i = Math.max(0, Math.min(lastI, Math.round(((x - P.l) / iw) * lastI))), p = points[i];
      cross.setAttribute("x1", sx(i)); cross.setAttribute("x2", sx(i)); cross.setAttribute("visibility", "visible");
      dot.setAttribute("cx", sx(i)); dot.setAttribute("cy", sy(p.total)); dot.setAttribute("visibility", "visible");
      showTip(e.clientX, e.clientY, plural(p.total, "song"), `${label(p.t)} (+${fmt(p.added)})`);
    });
    root.addEventListener("pointerleave", () => { cross.setAttribute("visibility", "hidden"); dot.setAttribute("visibility", "hidden"); hideTip(); });
    box.append(root);
  });
}
function ranks(rows, href) {
  const max = rows.length ? rows[0][1] : 1;
  return el("div", { class: "ranks" }, rows.map(([name, n]) => {
    const bar = el("span", { class: "bar" });
    bar.style.width = `${(n / max) * 84}%`;
    return el("a", { class: "rank", href: href(name) }, el("span", { class: "name", title: name }, name), el("span", { class: "track" }, bar, el("span", { class: "val" }, fmt(n))));
  }));
}

/* ---------- covers and shared bits ---------- */
/* A song with no verified cover looks like a promo record with nothing printed on it: a plain sleeve, a white label, and its name stamped on by hand. */
const STAMP_INK = ["#1d2a6b", "#262622", "#5d2a86", "#9c2a25"];
function whiteLabel(s) {
  const seed = [...s.id].reduce((a, c) => (a * 31 + c.charCodeAt(0)) >>> 0, 7), name = s.title || s.file || "";
  return el("span", { class: "white-label", "aria-hidden": "true", style: `--tilt:${(seed % 9) - 4}deg;--stamp:${STAMP_INK[seed % STAMP_INK.length]}` },
    el("span", { class: "wl-artist" }, s.artist || ""), el("span", { class: "wl-title" }, name), el("span", { class: "wl-word" }, name.split(/\s+/)[0].slice(0, 10)));
}
function coverEl(s, play, label) {
  const c = el("div", { class: `cover${s.cover ? "" : " blank"}` }, s.cover ? null : whiteLabel(s));
  if (s.cover) {
    const img = el("img", { src: coverUrl(s), alt: "", loading: "lazy", decoding: "async" });
    img.addEventListener("error", () => { img.remove(); c.classList.add("blank"); c.prepend(whiteLabel(s)); });
    c.append(img);
  }
  if (play) c.append(el("button", { class: "over", type: "button", title: "Play", "aria-label": label || `Play ${songName(s)}`, onclick: (e) => { e.stopPropagation(); play(); } }, icon("play", 20)));
  return c;
}
/* What the curator knows about a record, stuck on its sleeve: a seal once every song on it is verified, a price label for what still needs you, another for a better copy. */
const BETTER_KINDS = new Set(["better"]), GOLD_PLAYS = 100;
const stillOpen = (s, kinds) => s.checks.some((c) => kinds.has(c.kind) && !isDone({ s, c, key: `${c.kind}:${s.key}` }));
function stickers(songs) {
  const toCheck = songs.some((s) => stillOpen(s, NEEDS)), better = songs.some((s) => stillOpen(s, BETTER_KINDS));
  return [toCheck || better ? el("span", { class: "stickers" },
    toCheck ? el("span", { class: "sticker to-check", title: "Waiting for you on To check" }, "To check") : null,
    better ? el("span", { class: "sticker better-copy", title: "A better copy may be out there. Yours stays unless you say otherwise." }, "Better copy") : null) : null,
  extra("curator") && songs.length && songs.every((s) => s.trust === "verified") ? el("span", { class: "sticker seal", title: TRUST.verified.long }, icon("shield", 13)) : null,
  songs.some((s) => (s.plays || 0) >= GOLD_PLAYS) ? el("span", { class: "sticker gold", title: `A gold record: played ${GOLD_PLAYS} times or more` }) : null].filter(Boolean);
}
const stuck = (cover, songs) => { cover.append(...stickers(songs)); return cover; };
function trustTag(s) {
  const t = TRUST[s.trust] || TRUST.unknown;
  return el("span", { class: `trust ${t.cls}`, title: t.long }, icon(t.icon, 15), t.label);
}
/* How sure a song is, as a short list. The log keeps a song's notes as one line of clauses: how it was matched, the genre to choose, where it came from and,
   last, what was checked. The page sorts them out, and folds a long one away. */
const NOTE_KINDS = [[/^matched automatically:\s*/i, "Matched", "By Curate: "], [/^matched by hand:\s*/i, "Matched", "By hand: "], [/^picked by you:?\s*/i, "Matched", "Picked by you "],
  [/^genre toss-up:\s*/i, "Genre", "To choose: "], [/^year:\s*/i, "Year", ""]];
function noteFacts(notes) {
  const facts = [];
  let checked = null;
  for (const part of String(notes || "").split(/;\s+/).map((p) => p.trim()).filter(Boolean)) {
    if (checked) { checked.push(part); continue; } // everything after "verified:" is what was checked
    const from = /^downloaded from\s+(https?:\/\/\S+)$/i.exec(part), kind = NOTE_KINDS.find(([re]) => re.test(part));
    if (from) facts.push(["From", { link: from[1] }]);
    else if (/^verified:\s*/i.test(part)) facts.push(["Checked", (checked = [part.replace(/^verified:\s*(?:checked\s+)?/i, "")])]); // ("Checked: checked 2026-12-01 ..." says it twice)
    else facts.push(kind ? [kind[1], (kind[2] + part.replace(kind[0], "")).trim()] : ["Note", part]);
  }
  return facts;
}
const capital = (text) => (text ? text[0].toUpperCase() + text.slice(1) : "");
function folded(text) { // a long note shows its first two lines, and the rest on a click
  const words = el("span", { class: "fold" }, capital(text));
  if (text.length <= 140) return words;
  words.classList.add("folded");
  const more = el("button", { class: "linkish", type: "button", onclick: () => { words.classList.remove("folded"); more.remove(); } }, "More");
  return el("span", {}, words, " ", more);
}
const siteName = (link) => ({ discogs: "Discogs", musicbrainz: "MusicBrainz", youtube: "YouTube", spotify: "Spotify", wikipedia: "Wikipedia" })[siteOf(link)] || (() => { try { return new URL(link).hostname.replace(/^www\./, ""); } catch { return "Link"; } })();
function howSure(s) {
  const t = TRUST[s.trust] || TRUST.unknown, facts = noteFacts(s.notes);
  const value = (v) => (typeof v === "object" && !Array.isArray(v) && v ? el("a", { class: "fact-link", href: v.link, target: "_blank", rel: "noreferrer noopener", title: v.link }, siteName(v.link), " ", icon("link", 12))
    : Array.isArray(v) ? el("ul", { class: "checked" }, v.filter(Boolean).map((x) => el("li", {}, icon("tick", 13), folded(x)))) : folded(v));
  return el("div", { class: "box how-sure" }, trustTag(s), el("div", { class: "note" }, t.long),
    facts.length ? el("dl", { class: "facts-list" }, facts.flatMap(([k, v]) => [el("dt", {}, k), el("dd", {}, value(v))])) : null);
}
function lazy(container, items, one, holder) {
  let i = 0;
  const sentinel = el("div", { class: "sentinel" });
  const add = () => {
    const frag = document.createDocumentFragment();
    items.slice(i, i + 80).forEach((x) => frag.append(one(x)));
    i += 80;
    container.append(frag);
    if (i >= items.length) { io.disconnect(); sentinel.remove(); }
    markPlaying();
  };
  S.more = () => i < items.length && (add(), true); // the next rows now, for coming back to a spot further down (scrollBackTo)
  const io = new IntersectionObserver((es) => { if (es.some((e) => e.isIntersecting)) add(); }, { root: view, rootMargin: "700px" });
  S.observers.push(io);
  (holder || container).append(sentinel);
  add();
  if (i < items.length) io.observe(sentinel);
}
function clearPage() {
  S.observers.forEach((o) => o.disconnect());
  S.observers = [];
  S.more = null;
  quickKeys = quickFollow = null;
  hideTip();
  chosen.clear(); chosenFrom = chosenPaint = null; document.body.classList.remove("choosing"); // a selection is the page's
}

/* ---------- overview ---------- */
function peakWindow(lib) {
  const by = new Map();
  lib.forEach((s) => { if (s.year) by.set(+s.year, (by.get(+s.year) || 0) + 1); });
  if (!by.size) return null;
  const min = Math.min(...by.keys()), max = Math.max(...by.keys());
  let best = null;
  for (let y = min; y <= Math.max(min, max - 2); y++) {
    const n = (by.get(y) || 0) + (by.get(y + 1) || 0) + (by.get(y + 2) || 0);
    if (!best || n > best.n) best = { y, n };
  }
  return { ...best, min, max, by, dated: sum([...by.values()]) };
}
function stats(lib) {
  const genreNames = new Set(lib.map((s) => s.genre).filter(Boolean));
  const names = lib.flatMap((s) => (s.artist || "").split(" & ")).map((a) => a.trim()).filter((a) => a && !genreNames.has(a) && !/ OST$/.test(a));
  return { secs: sum(lib.map((s) => s.secs)), bytes: sum(lib.map((s) => s.bytes)), genres: tally(lib.map((s) => s.genre)), artists: tally(names),
    labels: tally(lib.map((s) => s.label)), countries: tally(lib.map((s) => s.country)), peak: peakWindow(lib) };
}
function factCards(lib, st) {
  const out = [], n = lib.length, songs = (o) => `#/songs?${q2(o)}`;
  if (st.peak && st.peak.n) {
    const p = st.peak;
    out.push({ label: "Golden years", big: `${p.y}–${p.y + 2}`, sub: `${plural(p.n, "song")} from just three years, ${Math.round((p.n / p.dated) * 100)}% of everything with a date.`, href: songs({ from: p.y, to: p.y + 2 }) });
  }
  if (st.genres.length) {
    const [g, c] = st.genres[0], then = st.genres.slice(1, 3).map((x) => x[0]);
    const ratio = n / c;
    out.push({ label: "You mostly collect", big: g, sub: `${ratio < 1.5 ? "Most of your songs" : `1 in ${Math.round(ratio)} songs`}.${then.length ? ` Then ${then.join(" and ")}.` : ""}`, href: songs({ genre: g }) });
  }
  if (st.artists.length) out.push({ label: "Most collected", big: st.artists[0][0], sub: `${plural(st.artists[0][1], "song")}. ${st.artists[1] ? `${st.artists[1][0]} follows with ${st.artists[1][1]}.` : ""}`, href: songs({ artist: st.artists[0][0] }) });
  out.push({ label: "Start to finish", big: longTime(st.secs), sub: "to play it all without stopping." });
  const known = sum(st.countries.map((x) => x[1]));
  if (st.countries.length) out.push({ label: "Mostly pressed in", big: st.countries[0][0], sub: `${st.countries[0][1]} of the ${known} songs with a known country.`, href: songs({ country: st.countries[0][0] }) });
  if (st.labels.length) out.push({ label: "Top label", big: st.labels[0][0], sub: plural(st.labels[0][1], "song") + ".", href: songs({ label: st.labels[0][0] }) });
  const dated = lib.filter((s) => s.year).sort((a, b) => +a.year - +b.year);
  if (dated.length) out.push({ label: "Oldest song", big: dated[0].year, sub: songName(dated[0]), href: songs({ open: dated[0].id }) });
  const longest = lib.filter((s) => s.secs).sort((a, b) => b.secs - a.secs)[0];
  if (longest) out.push({ label: "Longest ride", big: clock(longest.secs), sub: songName(longest), href: songs({ open: longest.id }) });
  return out;
}
function listenCards(st, times, top) { // st counts each song once per play
  const out = [], songs = (o) => `#/songs?${q2(o)}`;
  if (st.genres.length) {
    const [g, c] = st.genres[0], then = st.genres.slice(1, 3).map((x) => x[0]);
    out.push({ label: "You mostly listen to", big: g, sub: `${Math.round((c / sum(st.genres.map((x) => x[1]))) * 100)}% of what you play.${then.length ? ` Then ${then.join(" and ")}.` : ""}`, href: songs({ genre: g }) });
  }
  out.push({ label: "On repeat", big: plural(top[0].plays, "play"), sub: songName(top[0]) || top[0].file, href: songs({ open: top[0].id }) });
  if (st.artists.length) {
    const [a, c] = st.artists[0], next = st.artists[1];
    out.push({ label: "Favourite artist", big: a, sub: `${plural(c, "play")}.${next ? ` ${next[0]} follows with ${next[1]}.` : ""}`, href: songs({ artist: a }) });
  }
  out.push({ label: "Listened for about", big: longTime(st.secs), sub: `${plural(times, "play")} of ${plural(top.length, "song")}.` });
  return out;
}
function shuffled(a) {
  const b = [...a];
  for (let i = b.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [b[i], b[j]] = [b[j], b[i]]; }
  return b;
}
function pageHome() {
  const lib = S.lib;
  if (!lib.length) return view.replaceChildren(el("div", {}, curateBar(), el("p", { class: "empty" }, extra("curator") ? "No songs in your library yet. Put songs in your downloads folder and press Curate, or ask your AI app to curate them."
    : "No songs in your library yet. Put some music in your library folder, then press the refresh button at the bottom of the menu.")));
  const st = stats(lib), left = needsYou();
  const hero = el("section", { class: "hero" },
    el("div", { class: "mosaic", "aria-hidden": "true" }, shuffled(lib.filter((s) => s.cover)).slice(0, 72).map((s) => el("img", { src: coverUrl(s), alt: "", loading: "lazy" }))),
    el("div", { class: "hero-copy" },
      el("p", { class: "eyebrow" }, "Your library"),
      el("h1", { class: "hero-num" }, fmt(lib.length), el("span", {}, lib.length === 1 ? "song" : "songs")),
      el("p", { class: "hero-sub" }, `${longTime(st.secs)} of music · ${plural(st.artists.length, "artist")} · ${plural(st.genres.length, "genre")} · ${(st.bytes / 1e9).toFixed(1)} GB`),
      el("div", { class: "hero-actions" },
        el("button", { class: "btn primary", type: "button", onclick: () => playQueue(shuffled(lib).map((s) => s.id), 0, "Shuffle") }, icon("shuffle", 16), "Play something"),
        left ? el("a", { class: "btn", href: "#/check" }, icon("ears", 16), `${fmt(left)} to check`) : null)));

  const factsBox = (cards) => el("div", { class: "facts" }, cards.map((f) => el(f.href ? "a" : "div", { class: "fact", href: f.href }, el("div", { class: "label" }, f.label), el("div", { class: "big" }, f.big), el("div", { class: "sub" }, f.sub))));
  const seeAll = (sort) => el("a", { class: "linkish see-all", href: `#/songs?sort=${sort}` }, "See all");
  const panel = (title, rows, key) => el("div", { class: "card" }, el("h2", {}, title), ranks(rows, (name) => `#/songs?${q2({ [key]: name })}`));
  const page = el("div", {}, curateBar(), hero);

  const newest = lib.filter((s) => s.added).sort((a, b) => b.added.localeCompare(a.added) || fold(songName(a)).localeCompare(fold(songName(b)))).slice(0, 20);
  if (newest.length) page.append(el("h2", { class: "section" }, "Recently added", seeAll("added")), el("div", { class: "strip" }, newest.map((s, i) => songTile(s, () => playQueue(newest.map((x) => x.id), i, "Recently added")))));
  const lately = lib.filter((s) => s.played).sort((a, b) => b.played.localeCompare(a.played)).slice(0, 20); // each song once, by when you last heard it
  if (lately.length) page.append(el("h2", { class: "section" }, "Recently played", el("a", { class: "linkish see-all", href: "#/history" }, "History")), el("div", { class: "strip" }, lately.map((s, i) => songTile(s, () => playQueue(lately.map((x) => x.id), i, "Recently played")))));

  page.append(el("h2", { class: "section" }, "What stands out"), factsBox(factCards(lib, st)), el("h2", { class: "section" }, "What you play"));
  const top = lib.filter((s) => s.plays).sort((a, b) => b.plays - a.plays || b.played.localeCompare(a.played));
  if (!top.length) page.append(el("p", { class: "note" }, "Nothing counted yet. A song counts once you've heard half of it, or 4 minutes if that comes first."));
  else {
    const listened = lib.flatMap((s) => Array(s.plays || 0).fill(s)), played = stats(listened), most = top.slice(0, 10), enough = listened.length >= 5; // a couple of plays say nothing about anyone's taste
    if (enough) page.append(factsBox(listenCards(played, listened.length, top)));
    page.append(el("div", { class: "cols" },
      el("div", { class: "card" }, el("h2", {}, "Most played", seeAll("plays")), el("div", { class: "rows" }, most.map((s, i) => el("div", { class: "row has-play", dataset: { song: s.id }, onclick: () => openDrawer(s.id) },
        coverEl(s, () => playQueue(most.map((x) => x.id), i, "Most played")),
        el("div", { class: "grow" }, el("div", { class: "now", title: songName(s) }, s.title || s.file), el("div", { class: "was", title: s.artist }, artistLinks(s))),
        el("span", { class: "time" }, plural(s.plays, "play")))))),
      enough && played.genres.length > 1 ? panel("Genres you play", played.genres.slice(0, 10), "genre") : null));
  }

  if (st.peak) {
    const p = st.peak, data = [];
    for (let y = p.min; y <= p.max; y++) data.push({ x: y, y: p.by.get(y) || 0, hi: y >= p.y && y < p.y + 3 });
    const box = el("div", { class: "chart" }), noYear = lib.length - p.dated;
    page.append(el("h2", { class: "section" }, "When your music came out"), el("div", { class: "card" },
      el("p", { class: "note" }, `Songs per release year. The three busiest years in a row are highlighted.${noYear ? ` ${plural(noYear, "song")} with no year ${noYear === 1 ? "isn't" : "aren't"} shown.` : ""}`), box,
      twin(["Year", "Songs"], data.filter((d) => d.y).map((d) => [d.x, d.y]))));
    columns(box, data, { label: "Songs per release year", pick: (d) => { location.hash = `#/songs?${q2({ from: d.x, to: d.x })}`; } });
  }
  const cols = el("div", { class: "cols" }, panel("Top genres", st.genres.slice(0, 10), "genre"), panel("Top artists", st.artists.slice(0, 10), "artist"));
  if (st.labels.length) cols.append(panel("Top labels", st.labels.slice(0, 8), "label"), panel("Where the records were pressed", st.countries.slice(0, 8), "country"));
  page.append(el("h2", { class: "section" }, "What's in it"), cols);
  view.replaceChildren(page);
}

/* ---------- history: each play, newest first, a day at a time ---------- */
function dayName(day, short) { // 2026-12-07 → "Today", "Yesterday", "Monday 7 December" (with the year when it isn't this one). short: "Mon 7 Dec", the same whenever it's read
  const [y, m, d] = day.split("-").map(Number), then = new Date(y, m - 1, d), now = new Date(), back = Math.round((new Date(now.getFullYear(), now.getMonth(), now.getDate()) - then) / 864e5);
  const year = y !== now.getFullYear() ? { year: "numeric" } : {};
  if (short) return then.toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short", ...year });
  return back === 0 ? "Today" : back === 1 ? "Yesterday" : then.toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long", ...year });
}
function daySession(plays, from) { // a day's plays (newest first) as a queue: in the order they were played, from the one picked, with what came before it ahead of it. Each song once
  const order = [...plays].reverse().filter((p) => S.byId.has(p.id)), k = Math.max(0, order.indexOf(from));
  const after = [...new Set(order.slice(k).map((p) => p.id))], later = new Set(after), before = [...new Set(order.slice(0, k).map((p) => p.id))].filter((id) => !later.has(id));
  return { ids: [...before, ...after], start: before.length };
}
async function pageHistory() {
  let most = 400, h = null;
  const box = el("div", {}, el("p", { class: "loading" }, "Reading your plays…")), sub = el("span", { class: "sub" });
  view.replaceChildren(el("div", { class: "history-page" }, el("div", { class: "page-head" }, el("h1", {}, "History"), sub), box));
  const sinceWords = (day) => { const w = dayName(day); return w === "Today" || w === "Yesterday" ? w.toLowerCase() : `on ${w}`; };
  const row = (p, day, plays) => {
    const s = S.byId.get(p.id), time = el("span", { class: "when", title: exactTime(p.at) }, p.at.slice(11, 16));
    if (!s) return el("div", { class: "row gone" }, time, el("div", { class: "cover blank" }), el("div", { class: "grow" }, el("div", { class: "now" }, p.song || "A song"), el("div", { class: "was" }, "Not here any more")));
    const again = () => { const { ids, start } = daySession(plays, p); playQueue(ids, start, `Played ${dayName(day, true)}`); };
    return el("div", { class: "row has-play", dataset: { song: s.id }, onclick: () => openDrawer(s.id) },
      time, coverEl(s, again, `Play ${dayName(day) === "Today" ? "today's" : "that day's"} songs again from ${songName(s)}`),
      el("div", { class: "grow" }, el("div", { class: "now", title: songName(s) }, s.title || s.file), el("div", { class: "was", title: s.artist }, artistLinks(s))),
      el("span", { class: "time" }, clock(s.secs)));
  };
  const paint = () => {
    const plays = h.plays;
    sub.textContent = h.total > plays.length ? `The last ${fmt(plays.length)} of ${fmt(h.total)} plays` : plural(h.total, "play");
    if (!plays.length) return box.replaceChildren(el("p", { class: "empty" }, "Nothing played yet. A song counts once you've heard half of it, or 4 minutes if that comes first."));
    const days = new Map();
    for (const p of plays) { const day = p.at.slice(0, 10); if (!days.has(day)) days.set(day, []); days.get(day).push(p); }
    let told = false; // where the plays from before every time was kept start, a word about them
    box.replaceChildren(...[...days].flatMap(([day, list]) => {
      const songs = list.map((p) => S.byId.get(p.id)).filter(Boolean), secs = sum(songs.map((s) => s.secs || 0));
      const note = !told && (!h.since || list.some((p) => p.at < h.since)) ? (told = true, el("p", { class: "note history-note" }, h.since
        ? `Every play is listed from ${sinceWords(h.since.slice(0, 10))} on. Before that, Pressling kept only each song's first and last play, so earlier days show some of what you heard.`
        : "From now on every play is listed. Before, Pressling kept only each song's first and last play, so these days show some of what you heard.")) : null;
      return [note, el("section", { class: "history-day" }, el("h2", { class: "section" }, dayName(day), el("span", { class: "day-sum" }, `${plural(list.length, "play")}${secs ? ` · ${longTime(secs)}` : ""}`)),
        el("div", { class: "rows" }, list.map((p) => row(p, day, list))))].filter(Boolean);
    }), ...(h.total > plays.length ? [el("div", { class: "actions history-more" }, el("button", { class: "btn small", type: "button", onclick: () => { most *= 2; load(); } }, "Show more"))] : [])); // (replaceChildren would write out a null)
    markPlaying();
  };
  const load = async () => {
    const got = await fetch(`/api/history?most=${most}`, { cache: "no-store" }).then((r) => r.json()).catch(() => null);
    if (!location.hash.startsWith("#/history")) return;
    if (!got || got.error) return box.replaceChildren(el("p", { class: "empty" }, (got && got.error) || "Couldn't read your plays. Is the app still running?"));
    h = got;
    paint();
  };
  await load();
}

/* ---------- songs ---------- */
const AREAS = { library: "In your library", review: "Not in the library yet", inbox: "In your downloads", all: "Everything" };
const daysSince = (iso) => (iso ? (Date.now() - new Date(iso)) / 864e5 : Infinity); // how many days ago it was. Never is the longest ago
function matcher(f) {
  const words = fold(f.q).split(/\s+/).filter(Boolean);
  return (s) => {
    if (f.area !== "all" && s.area !== f.area) return false;
    if (f.genre && !genresOf(s).includes(f.genre)) return false;
    if (f.trust && s.trust !== f.trust) return false;
    if (f.label && s.label !== f.label) return false;
    if (f.playlist && !(S.lists.get(f.playlist) || new Map()).has(s.id)) return false;
    if (f.spotify && S.inSpotify.has(s.id) !== (f.spotify === "yes")) return false;
    if (f.album && fold(s.album).trim() !== fold(f.album).trim()) return false;
    if (f.country && s.country !== f.country) return false;
    if (f.artist && !(s.artist || "").split(" & ").map((a) => a.trim()).includes(f.artist)) return false;
    if (f.decade === "none" && s.year) return false;
    if (f.decade && f.decade !== "none" && !(s.year && Math.floor(+s.year / 10) * 10 === +f.decade)) return false;
    if (f.from && !(s.year && +s.year >= +f.from)) return false;
    if (f.to && !(s.year && +s.year <= +f.to)) return false;
    if (f.plays && (f.plays === "never" ? s.plays > 0 : !(s.plays >= +f.plays))) return false;
    if (f.heard && (+f.heard > 0 ? !(daysSince(s.played) <= +f.heard) : daysSince(s.played) < -f.heard)) return false; // played lately, or not for a while (never played counts as a while)
    if (f.added && !(daysSince(s.added) <= +f.added)) return false;
    if (f.fav && isFavourite(s) !== (f.fav === "yes")) return false;
    if (words.length) {
      s._hay = s._hay || fold(`${s.artist} ${s.title} ${s.album} ${genresOf(s).join(" ")} ${s.label} ${s.file}`);
      if (!words.every((w) => s._hay.includes(w))) return false;
    }
    return true;
  };
}
function comparator({ key, dir }) {
  const num = key === "year" || key === "secs" || key === "kbps" || key === "plays";
  const rank = { verified: 0, auto: 1, source: 2, unverified: 3, unknown: 4 };
  const val = (s) => key === "trust" ? rank[s.trust] : num ? (s[key] ? +s[key] : null) : fold(s[key]);
  return (a, b) => {
    const x = val(a), y = val(b);
    const blankX = x === null || x === "", blankY = y === null || y === "";
    if (blankX || blankY) return blankX === blankY ? fold(songName(a)).localeCompare(fold(songName(b))) : blankX ? 1 : -1; // blanks stay last
    const c = num || key === "trust" ? x - y : x.localeCompare(y);
    return (c || fold(a.title).localeCompare(fold(b.title))) * dir;
  };
}
const NEWEST_FIRST = { plays: "Most played first", played: "Last played first", added: "Newest in your library first" }; // the orders that start with the biggest or latest
const SORT_WORDS = { artist: ["Artist, A to Z", "Artist, Z to A"], added: ["Oldest in your library", "Newest in your library"], played: ["Played longest ago", "Last played"], plays: ["Least played", "Most played"], year: ["Year, oldest first", "Year, newest first"], album: ["Album, A to Z", "Album, Z to A"], genre: ["Genre, A to Z", "Genre, Z to A"], secs: ["Shortest first", "Longest first"], kbps: ["Lowest quality first", "Best quality first"], trust: ["Most sure first", "Least sure first"], playlist: ["Playlist order", "Playlist order, turned round"] }; // each order in words: rising, then falling
const SORT_CHOICES = [["artist", 1], ["added", -1], ["played", -1], ["plays", -1], ["year", -1], ["year", 1], ["album", 1], ["genre", 1], ["secs", -1], ["kbps", -1], ["trust", 1]]; // the Songs page's Sort menu
const sortWords = ({ key, dir }) => (SORT_WORDS[key] || [key, key])[dir > 0 ? 0 : 1];
/* Smart playlists: the Songs page's filters kept under a name, with an order and, if you like, a most. The app only keeps the rules: which songs fit is worked out here, now */
const SMART_KEYS = ["q", "genre", "decade", "trust", "album", "artist", "label", "playlist", "country", "from", "to", "spotify", "area", "plays", "heard", "added", "fav"];
const rulesOf = (f) => Object.fromEntries(SMART_KEYS.map((k) => [k, String(f[k] || "").trim()]).filter(([k, v]) => v && !(k === "area" && v === "library"))); // the filters that are set, as the app keeps them
const filterOf = (rules) => ({ ...Object.fromEntries(SMART_KEYS.map((k) => [k, ""])), ...(rules || {}), area: (rules || {}).area || "library" });
const sameRules = (a, b) => SMART_KEYS.every((k) => (a[k] || "") === (b[k] || ""));
const sortOf = (text) => { const [key, dir] = String(text || "").split(":"); return SORT_WORDS[key] && key !== "playlist" ? { key, dir: dir === "-1" ? -1 : 1 } : { key: "artist", dir: 1 }; };
const sortText = ({ key, dir }) => `${key}:${dir}`;
function smartSongs(p) { // the songs that fit its rules now, in its order, as many as it holds
  const list = S.songs.filter(matcher(filterOf(p.smart.rules))).sort(comparator(sortOf(p.smart.sort)));
  return p.smart.most ? list.slice(0, p.smart.most) : list;
}
const spanWords = (days, a) => (days === 7 ? `${a ? "a " : ""}week` : days === 30 ? `${a ? "a " : ""}month` : days === 365 ? `${a ? "a " : ""}year` : days % 30 === 0 ? `${days / 30} months` : plural(days, "day"));
function rulesWords(r) { // a smart playlist's rules in a line: "Hard Trance · 1995–1998 · Played 10 times or more"
  r = r || {};
  const years = r.from && r.to ? (r.from === r.to ? r.from : `${r.from}–${r.to}`) : r.from ? `From ${r.from}` : r.to ? `Up to ${r.to}` : "";
  return [r.q ? `“${r.q}”` : "", r.genre, r.decade ? (r.decade === "none" ? "No year" : `The ${r.decade}s`) : "", years, r.artist ? `Artist: ${r.artist}` : "", r.album ? `Album: ${r.album}` : "", r.label ? `Label: ${r.label}` : "",
    r.country ? `Country: ${r.country}` : "", r.playlist ? `In ${listName(r.playlist)}` : "", r.trust && TRUST[r.trust] ? TRUST[r.trust].label : "", r.spotify ? (r.spotify === "yes" ? "On a Spotify list" : "On no Spotify list") : "",
    r.plays ? (r.plays === "never" ? "Never played" : r.plays === "1" ? "Played at least once" : `Played ${r.plays} times or more`) : "",
    r.heard ? (+r.heard > 0 ? `Played in the last ${spanWords(+r.heard)}` : `Not played for ${spanWords(-r.heard, true)}`) : "", r.added ? `Added in the last ${spanWords(+r.added)}` : "",
    r.fav ? (r.fav === "yes" ? "Favourites" : "Not favourites") : "", r.area && r.area !== "library" && !(r.playlist && r.area === "all") ? AREAS[r.area] : ""].filter(Boolean).join(" · "); // (a playlist's songs are looked for everywhere: no need to say so)
}
const orderWords = (smart) => `${sortWords(sortOf(smart.sort))}${smart.most ? `, the first ${fmt(smart.most)}` : ""}`;
function pageSongs(params) {
  const f = {}; for (const k of [...SMART_KEYS, "smart"]) f[k] = params.get(k) || "";
  if (!extra("curator")) f.trust = ""; // an old link can't filter by something that isn't shown
  if (!extra("spotify")) f.spotify = "";
  f.area = params.get("area") || "library";
  if (NEWEST_FIRST[params.get("sort")]) S.sort = { key: params.get("sort"), dir: -1 };
  let fresh = !params.has("edited"); // a smart playlist opened from its link shows its rules as they're saved. With "edited", the filters you were changing
  if (isSmart(ownList(f.playlist))) { f.smart = f.playlist.slice(OWN.length); fresh = true; } // a link to it as a playlist, from a song's panel
  let smart = f.smart ? ownList(OWN + f.smart) : null;
  if (f.smart && !isSmart(smart)) { toast("That smart playlist isn't there any more."); f.smart = ""; smart = null; }
  if (smart && fresh) Object.assign(f, filterOf(smart.smart.rules));
  if (f.playlist && !smart) S.sort = { key: "playlist", dir: 1 };
  if (smart) S.sort = sortOf(fresh ? smart.smart.sort : params.get("sort") || smart.smart.sort);
  const inScope = () => (f.area === "all" ? S.songs : S.songs.filter((s) => s.area === f.area));
  const results = el("div"), countLine = el("p", { class: "count-line" }), chips = el("div", { class: "actions" }), head = el("div");
  const exporter = exportControls(() => [listName(f.playlist), f.album, f.label, f.artist, f.genre, f.q.trim()].find(Boolean) || S.meta.library || "Library");
  const adder = el("button", { class: "btn small", type: "button", onclick: () => addToList(S.list, plural(S.list.length, "song")) }, icon("plus", 14), "Add to playlist");

  const edited = () => !!smart && !(sameRules(rulesOf(f), smart.smart.rules) && sortText(S.sort) === smart.smart.sort); // a smart playlist's filters changed here, and not saved
  const sync = () => {
    const qs = smart ? q2({ smart: f.smart, ...(edited() ? { edited: "1", ...rulesOf(f), sort: sortText(S.sort) } : {}) }) : q2({ ...f, area: f.area === "library" ? "" : f.area }); // a smart playlist as it's saved: its link says only which it is
    history.replaceState(history.state, "", `#/songs${qs ? `?${qs}` : ""}`);
  };
  const ownHere = () => (smart ? null : ownList(f.playlist)); // a playlist of songs you put in: they can be moved in it, and taken out
  async function saveRules() { // the filters as they are now become its rules
    const r = await post("/api/playlists/smart", { list: smart.id, rules: rulesOf(f), sort: sortText(S.sort), most: smart.smart.most || null });
    if (r.error) return toast(r.error);
    tookLists(r);
    smart = ownList(OWN + f.smart) || smart;
    toast(`Saved. ${smart.name} goes by these filters now.`);
    update();
  }
  const canMove = (list) => { // only with the whole playlist showing, in its own order, so "above that song" means one thing
    const own = ownHere();
    return !!own && S.songView !== "grid" && S.sort.key === "playlist" && list.length === own.ids.length;
  };
  async function moveRow(row, before) {
    const own = ownList(f.playlist), body = row.parentElement, lastShown = S.list.indexOf(body.lastElementChild.dataset.song); // a long list is only drawn as you scroll
    const r = await post("/api/playlists/move", { list: own.id, ids: [row.dataset.song], before: before ? before.dataset.song : S.list[lastShown + 1] || null });
    if (r.error) { toast(r.error); return update(); }
    const keyboard = row.contains(document.activeElement) ? document.activeElement : null; // moving a row takes the keyboard's place away from it
    body.insertBefore(row, before);
    if (keyboard) keyboard.focus();
    tookLists(r);
    S.list = [...ownList(f.playlist).ids];
  }
  function paintHead(list) {
    const own = ownHere();
    countLine.textContent = `${plural(list.length, "song")} · ${longTime(sum(list.map((s) => s.secs)))}${list.length > 1 && canMove(list) ? " · drag a song to move it" : ""}`;
    exporter.counted();
    adder.disabled = !list.length;
    head.replaceChildren(...(smart ? [smartHead(smart, list, { edited: edited(), save: saveRules, undo: () => { location.hash = smartHref(smart); }, f })] : own ? [ownHead(own, list)] : !list.length ? [] : f.playlist ? [playlistHead(f.playlist, list)] : f.album ? [albumHead(list)] : f.label ? [labelHead(f.label, list)] : f.artist ? [artistHead(f.artist, list)] : []));
  }
  async function takeOut(s, row) { // the row goes by itself, so you keep your place in a long list
    const own = ownList(f.playlist), r = await post("/api/playlists/remove", { list: own.id, ids: [s.id] });
    if (r.error) return toast(r.error);
    tookLists(r);
    toast(`Took ${songName(s) || s.file} out of ${own.name}.`);
    row.remove();
    S.list = S.list.filter((id) => id !== s.id);
    chosen.delete(s.id);
    if (S.list.length) { paintHead(S.list.map((id) => S.byId.get(id))); paintChosen(); } else update();
  }
  function takeOutChosen(own, ids) { // the selected songs out of this playlist: with more than one, a question first
    const go = async () => {
      const r = await post("/api/playlists/remove", { list: own.id, ids });
      if (r.error) return toast(r.error);
      tookLists(r);
      const one = ids.length === 1 ? S.byId.get(ids[0]) : null;
      toast(`Took ${one ? songName(one) || one.file : plural(ids.length, "song")} out of ${own.name}.`);
      const gone = new Set(ids), rows = [...results.querySelectorAll("tr[data-song]")].filter((row) => gone.has(row.dataset.song));
      ids.forEach((id) => chosen.delete(id));
      if (rows.length < ids.length) return update(); // some weren't drawn yet: the list again
      rows.forEach((row) => row.remove()); // the rows go by themselves, so you keep your place in a long list
      S.list = S.list.filter((id) => !gone.has(id));
      if (S.list.length) { paintHead(S.list.map((id) => S.byId.get(id))); paintChosen(); } else update();
    };
    if (ids.length === 1) return go();
    modal(`Take ${plural(ids.length, "song")} out of ${own.name}?`, (box) => [
      el("p", { class: "note" }, "Only the playlist changes. The songs stay in your library."),
      el("div", { class: "modal-go" }, el("button", { class: "linkish", type: "button", onclick: () => box.close() }, "Cancel"),
        el("button", { class: "btn primary small", type: "button", onclick: () => { box.close(); go(); } }, "Take them out"))]);
  }
  const chosenSaid = el("span", { class: "chosen-count", "aria-live": "polite" }), chosenBar = el("div", { class: "chosen-bar", role: "region", "aria-label": "Selected songs", hidden: true });
  const paintChosen = () => { // how many are selected, and what to do with them, in the list's order
    const ids = S.list.filter((id) => chosen.has(id)), n = ids.length, own = ownHere();
    document.body.classList.toggle("choosing", n > 0);
    chosenBar.hidden = !n;
    chosenSaid.textContent = n ? `${plural(n, "song")} selected` : "";
    const act = (words, ic, run, primary, said = words) => el("button", { class: `btn small${primary ? " primary" : ""}`, type: "button", title: said, "aria-label": said, onclick: run }, icon(ic, 14), el("span", { class: "chosen-word" }, words)); // (on a narrow window only the icons show)
    chosenBar.replaceChildren(chosenSaid, ...(!n ? [] : [
      act("Play", "play", () => playQueue(ids, 0, "", null, `${plural(n, "song")} from ${S.listName}`), true),
      act("Play next", "upnext", () => enqueue(ids, true)),
      act("Add to queue", "listadd", () => enqueue(ids)),
      act("Add to playlist", "plus", () => addToList(ids, plural(n, "song"))),
      ...(own ? [act("Take out", "minus", () => takeOutChosen(own, ids), false, `Take ${n === 1 ? "it" : "them"} out of ${own.name}`)] : []),
      el("button", { class: "icon-btn chosen-x", type: "button", title: "Clear the selection (Esc)", "aria-label": "Clear the selection", onclick: unchoose }, icon("x", 16))]));
  };
  chosenPaint = paintChosen; // (choose() repaints the bar of the page that's showing)
  function update() {
    sync();
    results.replaceChildren();
    S.observers.forEach((o) => o.disconnect()); S.observers = [];
    if ((!f.playlist || smart) && S.sort.key === "playlist") S.sort = smart ? sortOf(smart.smart.sort) : { key: "artist", dir: 1 };
    fromBox.value = f.from; toBox.value = f.to; // (a year's chip can take them away)
    const order = S.sort.key === "playlist" ? S.lists.get(f.playlist) : null; // a playlist stays in its own order until you sort it by a column
    const all = S.songs.filter(matcher(f)).sort(order ? (a, b) => order.get(a.id) - order.get(b.id) : comparator(S.sort)), list = smart && smart.smart.most ? all.slice(0, smart.smart.most) : all;
    S.list = list.map((s) => s.id);
    const listed = new Set(S.list);
    for (const id of chosen) if (!listed.has(id) || S.songView === "grid") chosen.delete(id); // only what the list shows stays selected (the covers don't show it)
    S.listName = smart ? smart.name : [listName(f.playlist), f.album, f.label, f.artist, f.genre, f.q.trim() ? `Search “${f.q.trim()}”` : "", f.country, f.from ? (f.from === f.to ? `${f.from}` : `${f.from}–${f.to}`) : "", f.decade && f.decade !== "none" ? `The ${f.decade}s` : ""].find(Boolean) || (f.area === "library" ? "All your songs" : AREAS[f.area]) || "Songs"; // what a queue played from here is called among the earlier ones
    paintHead(list);
    paintChosen();
    chips.replaceChildren(...[["playlist", "Playlist"], ["album", "Album"], ["artist", "Artist"], ["label", "Label"], ["country", "Country"]].filter(([k]) => f[k]).map(([k, w]) => chipOff(`${w}: ${k === "playlist" ? listName(f[k]) : f[k]}`, () => { f[k] = ""; update(); })),
      ...(f.from ? [chipOff(f.from === f.to ? `Year: ${f.from}` : `Years: ${f.from}–${f.to}`, () => { f.from = f.to = ""; update(); })] : [])); // (the order is the Sort menu's to show)
    paintSort();
    const own = ownHere();
    if (!list.length) { // and when a search or a filter is why, a way back out of it (a playlist stays chosen: it's what you're looking in)
      const searched = !!f.q.trim(), narrowed = ["genre", "decade", "trust", "spotify", "album", "artist", "label", "country", "from", "to", "plays", "heard", "added", "fav"].some((k) => f[k]);
      const clear = searched || narrowed ? el("button", { class: "btn small", type: "button", onclick: () => { const qs = q2({ playlist: f.playlist, area: f.area === "library" ? "" : f.area }); location.hash = `#/songs${qs ? `?${qs}` : ""}`; } },
        icon("x", 14), searched && narrowed ? "Clear the search and filters" : searched ? "Clear the search" : "Clear the filters") : null;
      return results.replaceChildren(emptyNote(smart ? "No songs fit these filters. Loosen one above." : own && !own.ids.length ? "Nothing in this playlist yet. Find a song and press + to add it." : Packs.words().empty.songs, smart ? null : clear));
    }
    S.songView === "grid" ? renderTiles(results, list) : renderTable(results, list, update, own ? takeOut : null, canMove(list) ? moveRow : null);
  }
  const chipOff = (text, off) => el("button", { class: "chip", type: "button", title: "Remove this filter", onclick: off }, text, " ", el("em", {}, "×"));
  const pick = (label, key, options) => el("select", { "aria-label": label, onchange: (e) => { f[key] = e.target.value; update(); } }, options.map(([v, t]) => el("option", { value: v, selected: f[key] === v }, t)));

  const decades = tally(inScope().map((s) => (s.year ? String(Math.floor(+s.year / 10) * 10) : ""))).sort((a, b) => +a[0] - +b[0]);
  const onLists = inScope().filter((s) => S.inSpotify.has(s.id)).length;
  const search = el("input", { type: "search", placeholder: "Search artist, title, album…", value: f.q, "aria-label": "Search", id: "song-search", oninput: (e) => { f.q = e.target.value; update(); } });
  const sorter = el("select", { "aria-label": "Sort", onchange: (e) => { const [key, dir] = e.target.value.split(":"); S.sort = { key, dir: +dir }; update(); } });
  const paintSort = () => { // the orders to pick from, the one in use picked: a playlist's own order in a playlist, and whatever order a column's heading made
    const choices = [...(f.playlist && !smart ? [["playlist", 1]] : []), ...SORT_CHOICES.filter(([k]) => k !== "trust" || extra("curator"))]; // (a smart playlist has an order of its own)
    if (!choices.some(([k, d]) => k === S.sort.key && d === S.sort.dir)) choices.push([S.sort.key, S.sort.dir]);
    sorter.replaceChildren(...choices.map(([key, dir]) => el("option", { value: `${key}:${dir}`, selected: key === S.sort.key && dir === S.sort.dir }, sortWords({ key, dir }))));
  };
  const toggle = el("div", { class: "view-toggle", role: "group", "aria-label": "View" });
  const paintToggle = () => toggle.replaceChildren(
    el("button", { type: "button", class: S.songView === "list" ? "on" : "", "aria-label": "List", title: "List", onclick: () => { S.songView = "list"; paintToggle(); update(); } }, icon("rows", 16)),
    el("button", { type: "button", class: S.songView === "grid" ? "on" : "", "aria-label": "Covers", title: "Covers", onclick: () => { S.songView = "grid"; paintToggle(); update(); } }, icon("grid", 16)));
  paintToggle();

  const yearBox = (key, words) => el("input", { type: "number", min: 1000, max: 2999, step: 1, placeholder: key === "from" ? "From" : "To", value: f[key], "aria-label": words,
    onchange: (e) => { const v = e.target.value.trim(); f[key] = /^\d{4}$/.test(v) ? v : ""; e.target.value = f[key]; update(); } });
  const fromBox = yearBox("from", "From the year"), toBox = yearBox("to", "Up to the year");
  const more = el("div", { class: "filters-more", hidden: !(params.get("more") === "1" || S.moreFilters || ["from", "to", "plays", "heard", "added", "fav"].some((k) => f[k])) }, // open whenever one of them is in use
    el("span", { class: "more-years" }, "Years", fromBox, "–", toBox),
    pick("Times played", "plays", [["", "Plays: any"], ["never", "Never played"], ["1", "Played at least once"], ["5", "Played 5 times or more"], ["10", "Played 10 times or more"], ["25", "Played 25 times or more"]]),
    pick("Last played", "heard", [["", "Last played: any"], ["7", "Played in the last week"], ["30", "Played in the last month"], ["90", "Played in the last 3 months"], ["-30", "Not played for a month"], ["-90", "Not played for 3 months"], ["-180", "Not played for 6 months"], ["-365", "Not played for a year"]]),
    pick("Added", "added", [["", "Added: any"], ["7", "Added in the last week"], ["30", "Added in the last month"], ["90", "Added in the last 3 months"], ["365", "Added in the last year"]]),
    pick("Favourites", "fav", [["", "Favourites: any"], ["yes", "Only favourites"], ["no", "Not favourites"]]));
  const moreButton = el("button", { class: "btn small more-filters", type: "button", "aria-expanded": String(!more.hidden), title: "Years, how often and how lately you played, when you added, favourites",
    onclick: () => { more.hidden = !more.hidden; S.moreFilters = !more.hidden; moreButton.setAttribute("aria-expanded", String(!more.hidden)); } }, icon("sliders", 14), "More filters");
  const smartSaver = el("button", { class: "btn small", type: "button", hidden: !!smart, title: "Keep these filters as a playlist that fills itself: songs join it as they come to fit, and leave when they stop", onclick: () => smartBox(null, f) }, icon("sparkle", 14), "Save as smart playlist");
  if (params.get("more") === "1") toast("Choose the songs with the filters, then press Save as smart playlist.");
  view.replaceChildren(el("div", {},
    el("div", { class: "page-head" }, el("h1", {}, "Songs")),
    el("div", { class: "filters" },
      el("div", { class: "search" }, icon("search", 16), search),
      pick("Where", "area", Object.entries(AREAS)),
      pick("Genre", "genre", [["", "All genres"], ...tally(S.songs.flatMap(genresOf)).sort((a, b) => a[0].localeCompare(b[0])).map(([g, c]) => [g, `${g} (${c})`])]),
      pick("Decade", "decade", [["", "All years"], ...decades.map(([d, c]) => [d, `${d}s (${c})`]), ["none", "No year"]]),
      extra("curator") ? pick("How sure", "trust", [["", "How sure: any"], ...Object.entries(TRUST).map(([k, t]) => [k, t.label])]) : null,
      (S.meta.my_playlists || []).length ? pick("Spotify lists", "spotify", [["", "Spotify lists: any"], ["yes", `On a Spotify list (${fmt(onLists)})`], ["no", `On no Spotify list (${fmt(inScope().length - onLists)})`]]) : null,
      moreButton, sorter, toggle), more,
    chips, head, el("div", { class: "list-head" }, countLine, el("div", { class: "actions" }, adder, smartSaver, exporter.button)), exporter.panel, results, chosenBar));
  update();
}
function sortable(box, selector, moved) { // drag a row to a new place, or use Alt and the arrow keys. moved(row, before): before is the row it now goes in front of, or null for the end
  let held = null, mark = null;
  const unmark = () => { if (mark) mark.classList.remove("drop-above", "drop-below"); mark = null; };
  const rowOf = (n) => (n.closest ? n.closest(selector) : null);
  const move = (row, before) => { if (before !== row && before !== row.nextElementSibling) moved(row, before); }; // those two would leave it where it is
  box.addEventListener("dragstart", (e) => {
    held = rowOf(e.target);
    if (!held) return;
    e.dataTransfer.effectAllowed = "move";
    e.dataTransfer.setData("text/plain", ""); // Firefox won't start a drag with nothing in it
    held.classList.add("held");
  });
  box.addEventListener("dragover", (e) => {
    const row = held && rowOf(e.target);
    if (!row) return;
    e.preventDefault();
    e.dataTransfer.dropEffect = "move";
    unmark();
    if (row === held) return;
    mark = row;
    mark.classList.add(e.clientY > row.getBoundingClientRect().top + row.offsetHeight / 2 ? "drop-below" : "drop-above");
  });
  box.addEventListener("drop", (e) => {
    if (!held || !mark) return;
    e.preventDefault();
    move(held, mark.classList.contains("drop-below") ? mark.nextElementSibling : mark);
  });
  box.addEventListener("dragend", () => { if (held) held.classList.remove("held"); held = null; unmark(); });
  box.addEventListener("keydown", (e) => {
    if (!e.altKey || (e.key !== "ArrowUp" && e.key !== "ArrowDown")) return;
    const row = rowOf(e.target);
    if (!row) return;
    e.preventDefault();
    const to = e.key === "ArrowUp" ? row.previousElementSibling : row.nextElementSibling;
    if (to) move(row, e.key === "ArrowUp" ? to : to.nextElementSibling);
  });
}
/* ---------- several songs at once. On Songs, Ctrl+click (⌘ on a Mac) selects a song or unselects it, Shift+click selects every song from
   the last one picked to this one, Ctrl+A every song listed, and Esc none. On a phone, hold a song, then tap the others. The bar under the
   list does what a song's own buttons do, for all of them ---------- */
const chosen = new Set(); // the songs selected, by id. Only songs the list shows: a filter that leaves one out lets it go
let chosenFrom = null, chosenPaint = null, lastPointer = "mouse"; // chosenFrom: where Shift+click counts from. chosenPaint: the bar of the page that's showing
function chooseRange(list, from, to) { // the songs from one to the other, either way round, in the list's order
  const a = list.indexOf(from), b = list.indexOf(to);
  return a < 0 || b < 0 ? [to] : list.slice(Math.min(a, b), Math.max(a, b) + 1);
}
function choose(ids, on) {
  for (const id of ids) on ? chosen.add(id) : chosen.delete(id);
  for (const row of document.querySelectorAll(".table tr[data-song]")) row.classList.toggle("chosen", chosen.has(row.dataset.song));
  if (chosenPaint) chosenPaint();
}
function unchoose() { chosenFrom = null; choose([...chosen], false); }
function chooseClick(e, id) { // true when the click selected songs, instead of doing what a click does
  const range = e.shiftKey, one = e.ctrlKey || e.metaKey, tap = lastPointer === "touch" && chosen.size > 0; // (once songs are selected on a phone, a tap selects too)
  if (!range && !one && !tap) return false;
  if (range && chosenFrom && S.list.includes(chosenFrom)) choose(chooseRange(S.list, chosenFrom, id), true);
  else { choose([id], !chosen.has(id)); chosenFrom = id; }
  return true;
}
function renderTable(box, list, update, takeOut, moved) {
  const head = (label, key, cls) => el("th", { class: cls }, el("button", { type: "button", class: S.sort.key === key ? "on" : "", onclick: () => {
    S.sort = { key, dir: S.sort.key === key ? -S.sort.dir : NEWEST_FIRST[key] ? -1 : 1 }; update();
  } }, `${label}${S.sort.key === key ? (S.sort.dir > 0 ? " ↑" : " ↓") : ""}`));
  const body = el("tbody");
  body.addEventListener("pointerdown", (e) => { lastPointer = e.pointerType || "mouse"; }, true);
  body.addEventListener("mousedown", (e) => { if ((e.shiftKey || e.ctrlKey || e.metaKey) && e.target.closest("tr[data-song]")) e.preventDefault(); }); // selecting songs selects no words, and drags nothing
  body.addEventListener("click", (e) => { const row = e.target.closest("tr[data-song]"); if (row && chooseClick(e, row.dataset.song)) { e.preventDefault(); e.stopPropagation(); } }, true); // first, so a button or a link in the row doesn't act as well
  body.addEventListener("contextmenu", (e) => { // on a phone, holding a song selects it
    const row = e.target.closest("tr[data-song]");
    if (!row || lastPointer !== "touch") return;
    e.preventDefault();
    choose([row.dataset.song], !chosen.has(row.dataset.song));
    chosenFrom = row.dataset.song;
  });
  const holder = el("div"), sure = extra("curator"); // how sure each song is only means something with the Curator on
  box.replaceChildren(el("table", { class: "table" },
    el("colgroup", {}, ["c-cover", "", "c-album", "c-genre", "c-year", "c-len", "c-kbps", "c-plays", ...(sure ? ["c-trust"] : [])].map((c) => el("col", { class: c }))), // the words on the left, the numbers together on the right
    el("thead", {}, el("tr", {}, el("th", { class: "c-cover" }), el("th", {}, el("button", { type: "button", class: S.sort.key === "artist" ? "on" : "", onclick: () => { S.sort = { key: "artist", dir: S.sort.key === "artist" ? -S.sort.dir : 1 }; update(); } }, `Artist${S.sort.key === "artist" ? (S.sort.dir > 0 ? " ↑" : " ↓") : ""}`), " · ", el("button", { type: "button", class: S.sort.key === "title" ? "on" : "", onclick: () => { S.sort = { key: "title", dir: S.sort.key === "title" ? -S.sort.dir : 1 }; update(); } }, `Title${S.sort.key === "title" ? (S.sort.dir > 0 ? " ↑" : " ↓") : ""}`)),
      head("Album", "album", "c-album"), head("Genre", "genre", "c-genre"), head("Year", "year", "c-year num"), head("Length", "secs", "c-len num"), head("kbps", "kbps", "c-kbps num"), head("Plays", "plays", "c-plays num"), sure ? head("How sure", "trust", "c-trust") : null)),
    body), holder);
  if (moved) sortable(body, "tr", moved);
  lazy(body, list, (s) => el("tr", { class: `has-play${moved ? " can-move" : ""}${isFavourite(s) ? " fav" : ""}${chosen.has(s.id) ? " chosen" : ""}`, draggable: moved ? "true" : null, dataset: { song: s.id }, onclick: () => openDrawer(s.id) },
    el("td", { class: "c-cover" }, coverEl(s, () => playFrom(s.id))),
    el("td", { class: "t-cell" }, el("button", { class: "t-main", type: "button", title: s.title, onclick: (e) => { e.stopPropagation(); openDrawer(s.id); } }, s.title), el("span", { class: "t-sub", title: s.artist }, artistLinks(s)),
      takeOut ? el("button", { class: "row-add row-out", type: "button", title: "Take out of this playlist", "aria-label": `Take ${songName(s)} out of this playlist`, onclick: (e) => { e.stopPropagation(); takeOut(s, e.currentTarget.closest("tr")); } }, icon("x", 15)) : null,
      el("button", { class: "row-add row-list", type: "button", title: "Add to a playlist", "aria-label": `Add ${songName(s)} to a playlist`, onclick: (e) => { e.stopPropagation(); addToList([s.id], songName(s) || s.file); } }, icon("plus", 15)),
      el("button", { class: "row-add", type: "button", title: "Add to queue", "aria-label": `Add ${songName(s)} to the queue`, onclick: (e) => { e.stopPropagation(); enqueue([s.id]); } }, icon("listadd", 15)),
      el("button", { class: `row-add row-heart${isFavourite(s) ? " on" : ""}`, type: "button", title: heartTitle(isFavourite(s)), "aria-label": `Favourite ${songName(s)}`, "aria-pressed": String(isFavourite(s)), dataset: { heart: s.id }, onclick: heartClick(s) }, icon("heart", 15))),
    el("td", { class: "c-album", title: s.album }, s.album), el("td", { class: "c-genre", title: s.genre }, s.genre), el("td", { class: "c-year num" }, s.year || "–"),
    el("td", { class: "c-len num" }, clock(s.secs)), el("td", { class: "c-kbps num" }, s.kbps || "–"), el("td", { class: "c-plays num", dataset: { plays: s.id } }, s.plays ? fmt(s.plays) : "–"), sure ? el("td", { class: "c-trust" }, trustTag(s)) : null), holder);
}
function renderTiles(box, list) {
  const grid = el("div", { class: "grid" }), holder = el("div");
  box.replaceChildren(grid, holder);
  lazy(grid, list, (s) => songTile(s, () => playFrom(s.id)), holder);
}

/* ---------- export: a playlist file, a spreadsheet, or copies in a folder ---------- */
let exportTimer = null, exportPaint = null;
/* The bar of a long job (Curate, a copy to a folder). It's built once and after that only its words and its meter change,
   so the Stop button under the mouse stays the same button from one moment to the next, and keeps the keyboard's focus. */
function runBar(stopAt) {
  const title = el("h2"), now = el("div", { class: "note curate-now" }), meter = el("div"), since = performance.now();
  const stop = el("button", { class: "btn small", type: "button", onclick: async () => {
    if (performance.now() - since < 600) return; // the second half of a double click on the button that started the job
    stop.disabled = true;
    stop.textContent = "Stopping…";
    const r = await post(stopAt, {});
    if (r.error) { stop.disabled = false; stop.textContent = "Stop"; toast(r.error); } // it didn't get through: the button is there to try again
  } }, "Stop");
  return {
    nodes: [el("div", { class: "curate-head" }, el("div", { class: "grow" }, title, now), stop), el("div", { class: "meter" }, meter)],
    show(head, name, share, stopping) {
      if (title.textContent !== head) title.textContent = head;
      if (now.textContent !== name) now.textContent = name;
      meter.style.width = `${(Math.max(0, Math.min(1, share || 0)) * 100).toFixed(1)}%`;
      if (stopping && !stop.disabled) { stop.disabled = true; stop.textContent = "Stopping…"; } // stopped from another window
    },
  };
}
function saveFile(name, text, type) {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = el("a", { href: url, download: name });
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
}
function exportWords(r) {
  return [r.copied ? `Copied ${plural(r.copied, "song")} to ${r.target}.` : `No new songs to copy to ${r.target}.`,
    r.already ? `${plural(r.already, "song was", "songs were")} already there.` : "", r.playlist ? `The playlist ${r.playlist} is in there too.` : "", r.stopped ? "Stopped before the end." : ""].filter(Boolean).join(" ");
}
function playlistSaver(count) { // every playlist at once, as files other players can open
  const box = el("div", { class: "export-folder" }), said = el("div", { class: "export-said" });
  let field = null;
  const go = el("button", { class: "btn primary small", type: "button", disabled: true, onclick: async () => {
    go.disabled = true;
    const r = await post("/api/export/playlists", { folder: field.value(), smart: Object.fromEntries((S.meta.own_playlists || []).filter(isSmart).map((p) => [p.id, p.ids])) }); // (a smart one's songs are worked out here)
    if (r.error) { go.disabled = false; return toast(r.error); }
    store("curator-playlist-folder", field.value());
    const words = `Saved ${plural(r.saved, "playlist")} to ${r.folder}.${r.left.length ? ` Left alone, because a different file already has that name: ${r.left.join(", ")}.` : ""}`;
    said.replaceChildren(el("p", { class: "note" }, words));
    toast(words);
    field.check(); // the folder may exist by now
  } }, `Save ${plural(count, "playlist")}`);
  const changed = () => { go.disabled = !field || !field.ok; };
  const panel = el("div", { class: "card export-panel", id: "playlist-saver", hidden: true }, el("h2", {}, "Save your playlists as files"),
    el("p", { class: "note" }, "One .m3u8 file for each playlist, with the songs you have as files. Players like foobar2000, VLC, Plex and Navidrome can open them, and they keep working if that folder and your music move together."),
    box, el("div", { class: "export-go" }, el("span", {}), go), said);
  const toggle = el("button", { class: "btn small", type: "button", "aria-expanded": "false", "aria-controls": "playlist-saver", onclick: async () => {
    panel.hidden = !panel.hidden;
    toggle.setAttribute("aria-expanded", String(!panel.hidden));
    if (panel.hidden || field) return;
    let picker = false;
    try { const r = await fetch("/api/settings", { cache: "no-store" }); if (r.ok) picker = !!(await r.json()).picker; } catch { picker = false; }
    if (field) return; // pressed twice while that was being asked
    field = folderField({ kind: "playlists", label: "Folder for the playlists", picker, value: store("curator-playlist-folder") || "", changed });
    box.replaceChildren(field.node);
    if (field.value()) field.check();
  } }, icon("export", 14), "Save as files");
  return { toggle, panel };
}
function exportControls(nameOf) { // works on whatever the Songs page is listing right now
  const heading = el("h2", {}), status = el("div"), folderBox = el("div", { class: "export-folder" });
  const keep = el("input", { type: "checkbox", checked: true });
  const fileButton = (label, format, ext, type) => el("button", { class: "btn small", type: "button", onclick: async (e) => {
    const b = e.currentTarget;
    b.disabled = true;
    const r = await post("/api/export/list", { ids: S.list, format });
    b.disabled = false;
    if (r.error) return toast(r.error);
    const name = `${nameOf().replace(/[\\/:*?"<>|]+/g, "-").trim() || "Library"}.${ext}`;
    saveFile(name, r.text, type);
    toast(`Saved ${name} to your browser's downloads.`);
  } }, label);
  const copy = el("button", { class: "btn primary small", type: "button", disabled: true, onclick: async () => {
    copy.disabled = true;
    const r = await post("/api/export/copy", { ids: S.list, folder: field.value(), keep: keep.checked, name: nameOf() });
    if (r.error) { toast(r.error); counted(); return; }
    store("curator-export-folder", field.value());
    S.meta.export = { running: true, stopping: false, done: 0, total: S.list.length, name: "", failed: "", result: null };
    paint();
    watchExport();
  } });
  const form = el("div", {}, heading,
    el("div", { class: "export-part" },
      el("div", { class: "note" }, "Save a list of these songs. It goes to your browser's downloads."),
      el("div", { class: "actions" }, fileButton("M3U playlist", "m3u", "m3u8", "audio/x-mpegurl"), fileButton("Spreadsheet (CSV)", "csv", "csv", "text/csv;charset=utf-8"))),
    el("div", { class: "export-part" },
      el("div", { class: "note" }, "Or copy the songs to a folder or USB drive, with a playlist of them. Your library stays as it is, and anything already in that folder is left alone."),
      folderBox,
      el("div", { class: "export-go" }, el("label", {}, keep, "Keep the genre folders"), copy)));
  const panel = el("div", { class: "card export-panel", id: "export-panel", hidden: true }, status, form);
  let field = null, building = false, wasRunning = false, bar = null;
  const button = el("button", { class: "btn small", type: "button", "aria-expanded": "false", "aria-controls": "export-panel", onclick: () => { panel.hidden = !panel.hidden; paint(); } }, icon("export", 14), "Export");
  function counted() {
    const n = S.list.length;
    heading.textContent = `Export ${plural(n, "song")}`;
    copy.textContent = `Copy ${plural(n, "song")}`;
    copy.disabled = !n || !field || !field.ok;
    button.disabled = !n && panel.hidden && !(S.meta.export || {}).running; // nothing listed, nothing to export (an open panel can still be closed)
  }
  async function buildField() {
    if (field || building) return;
    building = true;
    let picker = false;
    try { const r = await fetch("/api/settings", { cache: "no-store" }); if (r.ok) picker = !!(await r.json()).picker; } catch { picker = false; }
    field = folderField({ kind: "export", label: "Folder to copy to", picker, value: store("curator-export-folder") || "", changed: counted });
    folderBox.replaceChildren(field.node);
    if (field.value()) field.check();
    counted();
  }
  function paint() {
    const c = S.meta.export || {};
    if (wasRunning && !c.running && field) field.check(); // the folder may exist by now
    wasRunning = !!c.running;
    if (c.running) panel.hidden = false;
    form.hidden = !!c.running;
    button.setAttribute("aria-expanded", String(!panel.hidden));
    if (c.running) {
      if (!bar) { bar = runBar("/api/export/stop"); status.replaceChildren(...bar.nodes); }
      bar.show(`Copying ${fmt(Math.min(c.done + 1, c.total))} of ${fmt(c.total)}`, c.name || "Starting…", c.total ? c.done / c.total : 0, c.stopping);
      return;
    }
    bar = null;
    status.replaceChildren();
    if (!panel.hidden) buildField();
    if (c.failed || c.result) {
      const r = c.result || { problems: [], more: 0 };
      status.append(el("div", { class: "export-said" },
        c.result ? el("p", { class: "note" }, exportWords(r)) : null,
        c.failed ? el("p", { class: "note" }, c.failed) : null,
        r.problems.length ? el("ul", { class: "note" }, r.problems.map((p) => el("li", {}, p)), r.more ? el("li", {}, `and ${fmt(r.more)} more`) : null) : null));
    }
  }
  exportPaint = paint;
  paint();
  return { button, panel, counted };
}
function watchExport() {
  if (exportTimer) return;
  let missed = 0;
  const tick = async () => {
    let c = null;
    try { const r = await fetch("/api/export", { cache: "no-store" }); if (r.ok) c = await r.json(); } catch { c = null; }
    if (!c) { exportTimer = ++missed < 20 ? setTimeout(tick, 3000) : null; return; } // no answer: it asks again for a minute before it takes the app to be gone (the next load picks it up then)
    missed = 0;
    S.meta.export = c;
    if (exportPaint) exportPaint();
    if (c.running) { exportTimer = setTimeout(tick, 500); return; }
    exportTimer = null;
    toast(c.failed || (c.result ? exportWords(c.result) : "Copy finished."));
  };
  exportTimer = setTimeout(tick, 300);
}

/* ---------- albums and labels: the library, shelf by shelf ---------- */
function shelfCover(item, mosaic) {
  if (!item.songs.length) return el("div", { class: "cover vinyl" }); // a new playlist with nothing in it yet
  const play = () => playAll(item.songs, item.name), label = `Play ${item.name}`;
  const faces = [], seen = new Set();
  for (const s of item.songs) if (s.cover && !seen.has(s.link || s.id)) { seen.add(s.link || s.id); faces.push(s); }
  if (!mosaic || faces.length < 4) return coverEl(faces[0] || item.songs[0], play, label);
  const c = el("div", { class: "cover four-up" }, faces.slice(0, 4).map((s) => el("img", { src: coverUrl(s), alt: "", loading: "lazy", decoding: "async" })));
  c.append(el("button", { class: "over", type: "button", title: "Play", "aria-label": label, onclick: (e) => { e.stopPropagation(); play(); } }, icon("play", 20)));
  return c;
}
/* What a record came out on, as far as Discogs says, and that's how it looks: a CD in its jewel case, a cassette in its box, a download as just its cover,
   and anything else (vinyl, or not known) a record in its sleeve. A shelf of songs goes by what most of them came out on. */
const MEDIA = [[/^cdr?\b/i, "cd"], [/^cassette\b/i, "tape"], [/^file\b/i, "file"]];
function mediumOf(songs) {
  const list = [songs].flat().filter(Boolean), count = new Map();
  for (const s of list) { const m = (MEDIA.find(([re]) => re.test(s.format || "")) || [null, "vinyl"])[1]; count.set(m, (count.get(m) || 0) + 1); }
  const [best, n] = [...count].sort((a, b) => b[1] - a[1])[0] || ["vinyl", 0];
  return n * 2 > list.length ? best : "vinyl";
}
const sleeveClass = (medium) => `sleeve${medium !== "vinyl" ? ` ${medium}` : ""}`;
const hinge = (medium) => (medium === "cd" || medium === "tape" ? el("span", { class: `case-hinge${medium === "tape" ? " tape" : ""}`, "aria-hidden": "true" }) : null); // the ridged edge of a jewel case, the spine of a cassette's card
let tapes = 0;
function cassette() { // the tape, with its two reels behind the window: it winds from the left one onto the right as the song goes
  const clip = `tape-window-${++tapes}`;
  const reel = (cx) => svg("g", { class: "reel", style: `transform-origin: ${cx}px 26px` }, svg("circle", { cx, cy: 26, r: 4.4, fill: "#f4f1e8" }),
    [0, 60, 120, 180, 240, 300].map((a) => svg("rect", { x: cx - 0.6, y: 21.6, width: 1.2, height: 1.9, fill: "#2a2b30", transform: `rotate(${a} ${cx} 26)` })), svg("circle", { cx, cy: 26, r: 1.6, fill: "#2a2b30" }));
  const pack = (cx, side) => svg("circle", { class: `tape-pack ${side}`, cx, cy: 26, r: side === "left" ? 10 : 5.2, fill: "#3b2418" });
  return svg("svg", { viewBox: "0 0 100 64", class: "cassette", "aria-hidden": "true" },
    svg("rect", { x: 0.5, y: 0.5, width: 99, height: 63, rx: 4, fill: "#24262c", stroke: "rgba(255,255,255,.18)" }),
    svg("rect", { x: 6, y: 5, width: 88, height: 36, rx: 2.5, fill: "#efe9db" }), svg("rect", { x: 6, y: 9, width: 88, height: 3, fill: "#e0583a" }), svg("rect", { x: 6, y: 12.5, width: 88, height: 2, fill: "#f0a43a" }),
    svg("rect", { x: 20, y: 16, width: 60, height: 20, rx: 10, fill: "#0c0d10" }), svg("clipPath", { id: clip }, svg("rect", { x: 20, y: 16, width: 60, height: 20, rx: 10 })),
    svg("g", { "clip-path": `url(#${clip})` }, pack(32, "left"), pack(68, "right")), reel(32), reel(68),
    svg("path", { d: "M22 63.5 27 50h46l5 13.5", fill: "#2e3037", stroke: "rgba(255,255,255,.12)" }), [3.5, 96.5].map((x) => svg("circle", { cx: x, cy: 3.5, r: 1.2, fill: "#55585f" })), svg("circle", { cx: 50, cy: 57, r: 1.3, fill: "#55585f" }));
}
const disc = (art, medium = mediumOf(art)) => medium === "file" ? null // a download: only its cover
  : medium === "tape" ? el("div", { class: "disc tape" }, cassette())
  : medium === "cd" ? el("div", { class: "disc cd" }, el("div", { class: "disc-label" })) // the shiny side, with its clear hub: the cover is on the other side
  : el("div", { class: "disc" }, el("div", { class: `disc-label${art && !art.cover ? " blank" : ""}` }, art && art.cover ? el("img", { src: coverUrl(art), alt: "", decoding: "async" }) : null));
function laser() { // a CD player's pickup on its rail. It reads from the middle outwards, so it starts by the hub and works its way to the edge as the song goes on
  return el("div", { class: "laser", "aria-hidden": "true" }, el("div", { class: "laser-rail" }), el("div", { class: "laser-sled", onclick: (e) => { e.stopPropagation(); togglePlay(); } }, el("span", { class: "laser-lens" })));
}
/* The reflection on the glass shelf: the bottom of the cover, turned over and faded out. It's drawn small and stretched back up, which is what makes it soft, and it costs nothing once it's drawn. */
function reflection(cover) {
  const img = cover.querySelector("img");
  if (!img) return null;
  const c = el("canvas", { class: "reflection", width: 64, height: 20, "aria-hidden": "true" });
  const draw = () => {
    const g = c.getContext("2d"), w = img.naturalWidth, h = img.naturalHeight, part = h * 0.26;
    if (!w) return;
    g.save();
    g.translate(0, c.height);
    g.scale(1, -1);
    if ("filter" in g) g.filter = "blur(.9px)";
    g.drawImage(img, 0, h - part, w, part, 0, 0, c.width, c.height);
    g.restore();
    g.globalCompositeOperation = "destination-in";
    const down = g.createLinearGradient(0, 0, 0, c.height), across = g.createLinearGradient(0, 0, c.width, 0);
    for (const [at, strength] of [[0, 0.72], [0.3, 0.38], [0.65, 0.12], [1, 0]]) down.addColorStop(at, `rgba(0, 0, 0, ${strength})`); // it eases away rather than stopping
    for (const [at, strength] of [[0, 0], [0.07, 1], [0.93, 1], [1, 0]]) across.addColorStop(at, `rgba(0, 0, 0, ${strength})`); // and its sides are soft too
    for (const fade of [down, across]) {
      g.fillStyle = fade;
      g.fillRect(0, 0, c.width, c.height);
    }
  };
  if (img.complete) draw(); else img.addEventListener("load", draw, { once: true });
  return c;
}
const shelfTile = (item, mosaic, glass) => { // glass: a record on its glass plate on the Albums page, with its stickers and its reflection
  const cover = shelfCover(item, mosaic), medium = mosaic ? "vinyl" : mediumOf(item.songs); // an album that came out on CD is a CD on the shelf; an artist or a label is a pile of everything
  return el("div", { class: "tile has-play shelf", onclick: () => { location.hash = item.href; } },
    el("div", { class: sleeveClass(medium) }, disc(null, medium), hinge(medium), glass ? stuck(cover, item.songs) : cover, glass ? reflection(cover) : null),
    el("a", { class: "t-main", href: item.href, title: item.name, onclick: (e) => e.stopPropagation() }, item.name),
    item.lines.map((line) => el("span", { class: "t-sub", title: line }, line)));
};
const songTile = (s, play) => el("div", { class: "tile has-play shelf", dataset: { song: s.id }, onclick: () => openDrawer(s.id) }, // like an album on the shelf: the record slides out, and play is its own button
  el("div", { class: sleeveClass(mediumOf(s)) }, disc(null, mediumOf(s)), hinge(mediumOf(s)), stuck(coverEl(s, play), [s])), el("span", { class: "t-main", title: s.title }, s.title), el("span", { class: "t-sub", title: s.artist }, artistLinks(s)));
const byTitle = (a, b) => fold(a.title).localeCompare(fold(b.title));
const yearsOf = (songs) => songs.map((s) => +s.year).filter(Boolean);
const artistsOf = (s) => (s.artist || "").split(" & ").map((a) => a.trim()).filter(Boolean);
/* ---------- artist names you can click ---------- */
/* Wherever a song's artist is shown, each name is a link to the Songs page with that artist's songs ("A & B" is two names, so two links), and that page says so at its top (artistHead).
   A name that isn't really an artist stays plain words: a genre word, "Various", a game's or a film's "... OST", or nothing at all (the same rule as Overview's Top artists).
   The names look as they always did until the mouse is over one (style.css), and a click on one does only that: never also what a click on the row or the tile around it does.
   In Full view a name is only words, as before: a click on it goes on to what's around it. */
let notArtists = { of: null, words: new Set() }; // the genre names in the library (not in Review or the downloads, whose tags can be anything), as words that aren't artists: worked out again only when the library has been read again
function nameClick(e) { // a click on a name that's a link (an artist's, an album's): that alone, never also what a click on the row or the tile around it does
  if (fxFull) return e.preventDefault(); // Full view: only words, and the click goes on to the play bar as it always did
  e.stopPropagation(); // the name only: not the row's click (play, select, open the panel) as well
  if (location.hash === e.currentTarget.getAttribute("href")) { e.preventDefault(); route(); } // that page is open already: it's shown again from the top
}
function nameBlur(e) { if (e.currentTarget.parentElement) e.currentTarget.parentElement.scrollLeft = 0; } // the keyboard slid a cut-off line along to show a name: back to its start once it's gone
function artistLinks(s, shown = s.artist) { // the names in shown (the song's artist, or an album's), each a link where it's a real artist, joined by " & " as they were
  if (notArtists.of !== S.lib) notArtists = { of: S.lib, words: new Set(S.lib.map((x) => fold(x.genre).trim()).filter(Boolean)) };
  const real = (a) => !!a && !/ OST$/.test(a) && !/^various( artists)?$/i.test(a) && !notArtists.words.has(fold(a).trim());
  const area = s.area && s.area !== "library" ? "all" : ""; // a song not in the library yet: its artist's songs from everywhere, so it's there among them
  return (shown || "").split(" & ").flatMap((name, i) => [i ? " & " : "", real(name.trim()) ? el("a", { class: "artist-link", href: `#/songs?${q2({ artist: name.trim(), area })}`, draggable: "false", onclick: nameClick, onblur: nameBlur }, name) : name]).filter(Boolean);
}
const songLine = (s) => (s.artist ? [artistLinks(s), s.title ? ` - ${s.title}` : ""] : s.title || s.file); // "Artist - Title" as songName says it, with the artist's names as links
function albumItems() {
  const byName = new Map();
  for (const s of S.lib) if (s.album) {
    const k = fold(s.album).trim();
    if (!byName.has(k)) byName.set(k, []);
    byName.get(k).push(s);
  }
  const items = [];
  for (const group of byName.values()) { // the same title can be two different records: songs belong together if they share a record or an artist
    const parts = [];
    for (const s of group) {
      const names = artistsOf(s);
      let part = parts.find((p) => (s.link && p.links.has(s.link)) || names.some((a) => p.artists.has(a)));
      if (!part) parts.push(part = { songs: [], links: new Set(), artists: new Set() });
      part.songs.push(s);
      if (s.link) part.links.add(s.link);
      names.forEach((a) => part.artists.add(a));
    }
    for (const { songs } of parts) {
      const who = [...new Set(songs.map((s) => s.artist).filter(Boolean))], years = yearsOf(songs), year = years.length ? Math.min(...years) : 0, name = songs[0].album;
      items.push({ name, songs: songs.sort(byTitle), year, lines: [who.length === 1 ? who[0] : who.length ? "Various artists" : "", `${year ? `${year} · ` : ""}${plural(songs.length, "song")}`].filter(Boolean),
        href: `#/songs?${q2({ album: name, artist: parts.length > 1 ? artistsOf(songs[0])[0] : "" })}`, hay: fold(`${name} ${who.join(" ")} ${songs.map((s) => s.label).join(" ")}`) });
    }
  }
  return items;
}
let albumPages = { of: null, href: new Map() }; // each library song's album page, as the Albums shelf links it: worked out again only when the library has been read again
function albumHref(s) { // the page of a song's album: the Albums shelf's own link, so a title two records share opens this song's record alone
  if (!s.album) return "";
  if (albumPages.of !== S.lib) albumPages = { of: S.lib, href: new Map(albumItems().flatMap((a) => a.songs.map((x) => [x.id, a.href]))) };
  return albumPages.href.get(s.id) || `#/songs?${q2({ album: s.album, area: s.area && s.area !== "library" ? "all" : "" })}`; // (a song not in the library yet: its album's name, everywhere)
}
const albumLink = (s) => (s.album ? el("a", { class: "artist-link album-link", href: albumHref(s), draggable: "false", onclick: nameClick, onblur: nameBlur }, s.album) : null); // the way an artist's name is a link
function labelItems() {
  const byName = new Map();
  for (const s of S.lib) if (s.label) {
    if (!byName.has(s.label)) byName.set(s.label, []);
    byName.get(s.label).push(s);
  }
  return [...byName].map(([name, songs]) => {
    const years = yearsOf(songs), low = years.length ? Math.min(...years) : 0, high = years.length ? Math.max(...years) : 0, genre = (tally(songs.map((s) => s.genre))[0] || [""])[0];
    return { name, songs: songs.sort(byTitle), year: high, lines: [plural(songs.length, "song"), [low === high ? low : `${low}–${high}`, genre].filter(Boolean).join(" · ")].filter(Boolean),
      href: `#/songs?${q2({ label: name })}`, hay: fold(`${name} ${songs.map((s) => `${s.artist} ${s.genre}`).join(" ")}`) };
  });
}
function playlistItems() { // the ones made here, then your Spotify playlists as far as your files go
  const item = (p, key, line) => {
    const songs = p.ids.map((id) => S.byId.get(id)).filter(Boolean), genre = (tally(songs.map((s) => s.genre))[0] || [""])[0];
    const rules = isSmart(p) ? rulesWords(p.smart.rules) || "Every song in your library" : "";
    return { own: key !== p.name, name: p.name, songs, year: Math.max(0, ...yearsOf(songs)), lines: [line(songs.length), rules || genre, (p.description || "").replace(/\s+/g, " ")].filter(Boolean), // (a smart one's rules where the others have their genre. Your own description, on one line, cut short where the card ends)
      href: isSmart(p) ? smartHref(p) : `#/songs?${q2({ playlist: key, area: "all" })}`, hay: fold(`${p.name} ${p.description || ""} ${rules} ${songs.map((s) => `${s.artist} ${s.genre}`).join(" ")}`) };
  };
  return [...[...(S.meta.own_playlists || [])].sort((a, b) => (b.name === FAVOURITES) - (a.name === FAVOURITES)).map((p) => item(p, OWN + p.id, (n) => (isSmart(p) ? (n ? `Smart · ${plural(n, "song")}` : "Smart · none fit yet") : p.away.length ? `${fmt(n)} of ${fmt(n + p.away.length)} here` : n ? plural(n, "song") : "No songs yet"))),
    ...(S.meta.my_playlists || []).map((p) => item(p, p.name, (n) => `${fmt(n)} of ${fmt(p.total)} here`)).filter((x) => x.songs.length)];
}
function artistItems() {
  const byName = new Map();
  for (const s of S.lib) for (const a of artistsOf(s)) {
    if (!byName.has(a)) byName.set(a, []);
    byName.get(a).push(s);
  }
  return [...byName].map(([name, songs]) => {
    const years = yearsOf(songs), genre = (tally(songs.map((s) => s.genre))[0] || [""])[0];
    return { name, songs: songs.sort(byTitle), year: years.length ? Math.max(...years) : 0, lines: [plural(songs.length, "song"), [yearSpan(years), genre].filter(Boolean).join(" · ")].filter(Boolean),
      href: `#/songs?${q2({ artist: name })}`, hay: fold(`${name} ${songs.map((s) => `${s.genre} ${s.album} ${s.label}`).join(" ")}`) };
  });
}
function shelfHead(o) { // what the Songs page is showing, when that's one record or one label
  const face = o.songs.find((s) => s.cover) || o.songs[0], play = () => playAll(o.songs, o.name), ids = o.songs.map((s) => s.id);
  return el("div", { class: "card shelf-head" }, face ? coverEl(face) : el("div", { class: "cover vinyl" }),
    el("div", { class: "shelf-info" },
      el("h2", {}, o.name), o.by ? el("div", { class: "by" }, o.by) : null,
      el("dl", { class: "facts-list" }, o.facts.filter(([, v]) => v).map(([k, v]) => [el("dt", {}, k), el("dd", {}, v)])),
      el("div", { class: "actions" }, ids.length ? [el("button", { class: "btn primary small", type: "button", onclick: play }, icon("play", 14), "Play"), queueButtons(ids)] : null, o.links), o.below));
}
const namesIn = (songs, key, most) => tally(songs.map((s) => s[key])).slice(0, most).map(([v]) => v).join(", ");
const yearSpan = (years) => (!years.length ? "" : Math.min(...years) === Math.max(...years) ? String(years[0]) : `${Math.min(...years)}–${Math.max(...years)}`);
function albumHead(songs) {
  const who = [...new Set(songs.map((s) => s.artist).filter(Boolean))], record = songs.find((s) => siteOf(s.link) === "discogs") || songs[0], shop = shopLink(record);
  const onRecord = Math.max(...songs.map((s) => s.tracks || 0)), years = yearsOf(songs), verified = songs.filter((s) => s.trust === "verified").length;
  return shelfHead({ name: songs[0].album, by: who.length === 1 ? artistLinks(songs[0], who[0]) : who.length ? "Various artists" : "", songs,
    facts: [["Format", record.format], ["Year", years.length ? String(Math.min(...years)) : ""], ["Label", namesIn(songs, "label", 3)], ["Country", namesIn(songs, "country", 3)], ["Genre", namesIn(songs, "genre", 3)],
      ["You have", `${onRecord > songs.length ? `${songs.length} of ${onRecord} tracks` : plural(songs.length, "song")} · ${longTime(sum(songs.map((s) => s.secs)))}`], ["How sure", extra("curator") ? `${verified} of ${songs.length} verified` : ""]],
    links: [record.link ? el("a", { class: "btn small", href: record.link, target: "_blank", rel: "noreferrer noopener" }, icon("link", 14), sourceName(record.link)) : null,
      shop && /discogs\.com\/(sell)/.test(shop.href) ? el("a", { class: "btn small", href: shop.href, target: "_blank", rel: "noreferrer noopener" }, icon(shop.icon, 14), shop.label) : null] });
}
function labelHead(name, songs) {
  const artists = new Set(songs.flatMap(artistsOf)).size;
  return shelfHead({ name, by: plural(artists, "artist"), songs,
    facts: [["Years", yearSpan(yearsOf(songs))], ["Country", namesIn(songs, "country", 3)], ["Genres", namesIn(songs, "genre", 4)], ["You have", `${plural(songs.length, "song")} · ${longTime(sum(songs.map((s) => s.secs)))}`]] });
}
function artistHead(name, songs) {
  const records = new Set(songs.map((s) => fold(s.album).trim()).filter(Boolean)).size, plays = sum(songs.map((s) => s.plays));
  return shelfHead({ name, by: namesIn(songs, "genre", 3), songs, links: [el("a", { class: "btn small all-songs", href: "#/songs" }, icon("music", 14), "All songs")], below: findThemOn(name, songs),
    facts: [["You have", `${plural(songs.length, "song")} · ${longTime(sum(songs.map((s) => s.secs)))}`], ["Records", records ? String(records) : ""], ["Years", yearSpan(yearsOf(songs))], ["Labels", namesIn(songs, "label", 4)], ["Played", plays ? plural(plays, "time") : ""]] });
}
function playlistHead(name, songs) {
  const saved = (S.meta.my_playlists || []).find((p) => p.name === name), total = saved ? saved.total : songs.length, away = total - saved.ids.length;
  const bring = away && (S.meta.spotify || {}).ready && extra("curator") ? el("a", { class: "btn small", href: `#/get?${q2({ list: name })}`, title: "Fetch the songs you only have on Spotify, from their official uploads" }, icon("import", 14), "Bring to local") : null;
  return shelfHead({ name, by: plural(new Set(songs.flatMap(artistsOf)).size, "artist"), songs, links: [bring],
    facts: [["You have", `${away ? `${fmt(songs.length)} of ${fmt(total)} songs` : plural(songs.length, "song")} · ${longTime(sum(songs.map((s) => s.secs)))}`], ["Only on Spotify", away ? plural(away, "song") : ""], ["Genres", namesIn(songs, "genre", 4)], ["Years", yearSpan(yearsOf(songs))]] });
}
function aboutBox(p) { // what you wrote about one of your playlists, under its name at the top of its songs, and the way to write it or change it
  const box = el("div", { class: "list-about" });
  const show = (focus) => { // as it is now. focus: the keyboard goes back to its button
    const button = el("button", { class: "linkish", type: "button", onclick: write, "aria-label": p.description ? "Edit the description" : null }, p.description ? "Edit" : "Add a description");
    box.replaceChildren(...(p.description ? [el("p", { class: "list-about-text", dir: "auto" }, p.description)] : []), button); // (dir: Arabic or Hebrew reads right to left)
    if (focus) button.focus();
  };
  function write() { // a box to write in, tall enough for what's there (up to eight lines). Enter starts a new line, Ctrl+Enter saves, Esc puts it away unsaved
    const text = el("textarea", { rows: Math.min(8, Math.max(3, (p.description || "").split("\n").length + 1)), maxlength: 500, dir: "auto", placeholder: "A few words about this playlist", "aria-label": `About ${p.name}` }, p.description || "");
    const left = el("span", { class: "list-about-left" }), said = el("p", { class: "modal-said", role: "alert" });
    const counted = () => { const n = Math.max(0, 500 - text.value.length); left.textContent = n <= 100 ? `${plural(n, "letter")} left` : ""; }; // said only near the end
    const save = el("button", { class: "btn primary small", type: "button", onclick: async () => {
      save.disabled = true; // a second press before it's saved does nothing
      const r = await post("/api/playlists/describe", { list: p.id, text: text.value });
      save.disabled = false;
      if (r.error) return (said.textContent = r.error);
      tookLists(r);
      p = ownList(OWN + p.id) || p;
      show(true);
    } }, "Save");
    text.addEventListener("input", counted);
    text.addEventListener("keydown", (e) => {
      if (e.key === "Escape") { e.stopPropagation(); show(true); } // (not the page's own Esc as well)
      else if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); save.click(); }
    });
    counted();
    box.replaceChildren(text, said, el("div", { class: "list-about-go" }, left, el("button", { class: "linkish", type: "button", onclick: () => show(true) }, "Cancel"), save));
    text.setSelectionRange(text.value.length, text.value.length); // the cursor at the end, to add to what is there
    text.focus();
  }
  show(false);
  return box;
}
function listButtons(p, songs) { // Send to Spotify, Rename and Delete, for a playlist of yours
  const changed = (r) => { tookLists(r); route(); return ""; };
  const rename = el("button", { class: "btn small", type: "button", onclick: () => nameBox("Rename this playlist", "Rename", p.name, async (name) => {
    const r = await post("/api/playlists/rename", { list: p.id, name });
    return r.error || changed(r);
  }) }, "Rename");
  const remove = el("button", { class: "btn small", type: "button", onclick: () => modal(`Delete ${p.name}?`, (box) => [
    el("p", { class: "note" }, "Only the list goes. Your songs stay where they are."),
    el("div", { class: "modal-go" }, el("button", { class: "linkish", type: "button", onclick: () => box.close() }, "Cancel"),
      el("button", { class: "btn primary small", type: "button", onclick: async () => {
        const r = await post("/api/playlists/delete", { list: p.id });
        box.close();
        if (r.error) return toast(r.error);
        tookLists(r);
        location.hash = "#/add";
      } }, "Delete"))]) }, "Delete");
  const send = (S.meta.spotify || {}).ready && songs.length ? el("button", { class: "btn small", type: "button", title: "Make this playlist on Spotify, and list its songs for you to drag in", onclick: () => modal(`Send ${p.name} to Spotify?`, (box) => {
    const go = el("button", { class: "btn primary small", type: "button", onclick: async () => {
      go.disabled = true;
      go.textContent = "Sending…";
      const r = await post("/api/spotify/send", { list: p.id, ...(isSmart(p) ? { ids: songs.map((s) => s.id) } : {}) }); // (a smart one's songs are worked out here)
      box.close();
      if (!(await safeLoad())) return;
      if (r.sent) location.hash = "#/add?tab=todo"; else route();
      toast(r.error || r.message);
    } }, "Send");
    return [el("p", { class: "note" }, `This makes a private playlist called ${p.name} on your Spotify, if you don't have one already. Spotify doesn't let apps add local files, so its songs then wait on your Spotify to-do for you to drag in.`),
      el("p", { class: "note" }, "If a Spotify tab opens, approve it there."), el("div", { class: "modal-go" }, el("button", { class: "linkish", type: "button", onclick: () => box.close() }, "Cancel"), go)];
  }) }, icon("export", 14), "Send to Spotify") : null;
  return { changed, rename, remove, send };
}
function ownHead(p, songs) {
  const { changed, rename, remove, send } = listButtons(p, songs);
  const there = (S.meta.my_playlists || []).find((x) => fold(x.name) === fold(p.name)), both = there ? songs.filter((s) => there.ids.includes(s.id)).length : 0;
  const away = p.away.length ? el("details", { class: "twin" }, el("summary", {}, `Show the ${plural(p.away.length, "song")} you don't have`),
    el("div", { class: "scroll" }, el("ul", { class: "away-list" }, p.away.map((name) => el("li", {}, name)))),
    el("button", { class: "linkish", type: "button", onclick: async () => {
      const r = await post("/api/playlists/remove", { list: p.id, away: true });
      if (r.error) return toast(r.error);
      changed(r);
    } }, "Take them out of this playlist")) : null;
  const head = shelfHead({ name: p.name, by: songs.length ? plural(new Set(songs.flatMap(artistsOf)).size, "artist") : "", songs, links: [send, rename, remove], below: away,
    facts: [["You have", songs.length ? `${plural(songs.length, "song")} · ${longTime(sum(songs.map((s) => s.secs)))}` : ""], ["Not here", p.away.length ? plural(p.away.length, "song") : ""], ["On Spotify", there ? `${fmt(both)} of ${plural(songs.length, "song")}, in the playlist with this name` : ""], ["Genres", namesIn(songs, "genre", 4)], ["Years", yearSpan(yearsOf(songs))]] });
  (head.querySelector(".shelf-info .by") || head.querySelector(".shelf-info h2")).after(aboutBox(p)); // your description, under its name
  return head;
}
function smartHead(p, songs, o) { // a smart playlist over its songs: its rules, and a word when the filters above aren't them any more. o: { edited, save, undo, f }
  const { rename, remove, send } = listButtons(p, songs);
  const rules = o.edited ? rulesOf(o.f) : p.smart.rules, order = o.edited ? { sort: sortText(S.sort), most: p.smart.most } : p.smart; // with its filters changed here, it says what's shown, till you save or put them back
  const edit = el("button", { class: "btn small", type: "button", title: "Its name, the order its songs go in, and how many it holds", onclick: () => smartBox(p, o.f) }, icon("sliders", 14), "Edit");
  const below = o.edited ? el("div", { class: "smart-edited", role: "status" }, el("span", {}, "You've changed its filters. Make them its rules?"),
    el("div", { class: "actions" }, el("button", { class: "linkish", type: "button", onclick: o.undo }, "Put them back"), el("button", { class: "btn primary small", type: "button", onclick: o.save }, "Save")))
    : el("p", { class: "note smart-note" }, "It keeps itself up to date: songs join as they come to fit its rules, and leave when they stop. To change the rules, change the filters above.");
  const head = shelfHead({ name: p.name, by: songs.length ? plural(new Set(songs.flatMap(artistsOf)).size, "artist") : "", songs, links: [edit, o.edited ? null : send, rename, remove], below, // (Spotify gets it as it's saved)
    facts: [["Rules", rulesWords(rules) || "Every song in your library"], ["Order", orderWords(order)], ["You have", songs.length ? `${plural(songs.length, "song")} · ${longTime(sum(songs.map((s) => s.secs)))}` : ""], ["Genres", namesIn(songs, "genre", 4)], ["Years", yearSpan(yearsOf(songs))]] });
  head.classList.add("smart-head");
  (head.querySelector(".shelf-info .by") || head.querySelector(".shelf-info h2")).after(aboutBox(p)); // your description, under its name
  return head;
}
function smartBox(p, f) { // a smart playlist's name, the order of its songs and how many it holds. Which songs go in is up to the Songs page's filters (f), kept as its rules
  const rules = rulesOf(f), fits = S.songs.filter(matcher(f)).length, sort = S.sort.key === "playlist" ? { key: "artist", dir: 1 } : S.sort;
  modal(p ? `Edit ${p.name}` : "New smart playlist", (box) => {
    const said = el("p", { class: "modal-said", role: "alert" });
    const name = el("input", { type: "text", maxlength: 100, value: p ? p.name : (rulesWords(rules) || sortWords(sort)).slice(0, 100), placeholder: "Playlist name", "aria-label": "Playlist name", spellcheck: "false", autocomplete: "off" });
    const choices = SORT_CHOICES.filter(([k]) => k !== "trust" || extra("curator"));
    if (!choices.some(([k, d]) => k === sort.key && d === sort.dir)) choices.push([sort.key, sort.dir]);
    const order = el("select", { "aria-label": "In this order" }, choices.map(([key, dir]) => el("option", { value: `${key}:${dir}`, selected: key === sort.key && dir === sort.dir }, sortWords({ key, dir }))));
    const most = el("input", { type: "number", min: 1, max: 10000, step: 1, value: p && p.smart.most ? p.smart.most : "", placeholder: "Every one", "aria-label": "At most this many songs" });
    const count = el("p", { class: "note smart-count" }), counted = () => { const n = +most.value > 0 ? Math.min(fits, Math.round(+most.value)) : fits; count.textContent = `${plural(n, "song")} ${n === 1 ? "fits" : "fit"} now.`; };
    most.addEventListener("input", counted);
    counted();
    const save = async (asNew) => {
      const r = await post("/api/playlists/smart", { list: p && !asNew ? p.id : "", name: name.value, rules, sort: order.value, most: Math.round(+most.value) > 0 ? Math.round(+most.value) : null });
      if (r.error) { said.textContent = r.error; return; }
      box.close();
      tookLists(r);
      const made = r.made || p, to = smartHref(made);
      toast(r.made ? `Made ${r.made.name}. It keeps itself up to date.` : `Saved ${made.name}.`);
      if (location.hash === to) route(); else location.hash = to;
    };
    name.addEventListener("keydown", (e) => { if (e.key === "Enter") save(false); });
    return [el("label", { class: "modal-field" }, el("span", {}, "Name"), name),
      el("div", { class: "smart-rules" }, el("span", {}, "Songs that fit"), el("p", {}, rulesWords(rules) || "Every song in your library")),
      el("p", { class: "note" }, "Which songs fit is up to the filters on the Songs page: change them there, then save again."),
      el("div", { class: "smart-fields" }, el("label", {}, el("span", {}, "In this order"), order), el("label", {}, el("span", {}, "At most"), el("span", { class: "smart-most" }, most, "songs"))),
      count, said,
      el("div", { class: "modal-go" }, el("button", { class: "linkish", type: "button", onclick: () => box.close() }, "Cancel"),
        p ? el("button", { class: "btn small", type: "button", onclick: () => save(true) }, "Save as a new one") : null, el("button", { class: "btn primary small", type: "button", onclick: () => save(false) }, p ? "Save" : "Make it"))];
  });
}
function pageShelf(params, o) {
  const f = { q: params.get("q") || "", sort: params.get("sort") || "most", many: params.get("many") === "1" }, all = o.items();
  const results = el("div"), countLine = el("p", { class: "count-line" });
  const names = (a, b) => fold(a.name).localeCompare(fold(b.name));
  const sorters = { most: (a, b) => b.songs.length - a.songs.length || names(a, b), name: names, year: (a, b) => b.year - a.year || names(a, b) };
  function update() {
    const qs = q2({ q: f.q, sort: f.sort === "most" ? "" : f.sort, many: f.many ? "1" : "" });
    history.replaceState(history.state, "", `#/${o.page}${qs ? `?${qs}` : ""}`);
    S.observers.forEach((x) => x.disconnect()); S.observers = [];
    const words = fold(f.q).split(/\s+/).filter(Boolean);
    const list = all.filter((x) => (!f.many || x.songs.length > 1) && words.every((w) => x.hay.includes(w))).sort(sorters[f.sort] || sorters.most);
    countLine.textContent = o.count(list.length);
    if (!list.length) return results.replaceChildren(all.length ? emptyNote(Packs.words().empty.shelves, f.q.trim() ? el("button", { class: "btn small", type: "button", onclick: () => { search.value = ""; f.q = ""; update(); search.focus(); } }, icon("x", 14), "Clear the search") : null) : emptyNote(o.none));
    results.replaceChildren();
    for (const [title, has, none, note] of o.groups || [["", () => true]]) {
      const items = list.filter(has);
      if (!items.length && (f.q || !none)) continue; // a search with nothing in this group doesn't need its heading
      if (title) results.append(el("h2", { class: "section" }, title));
      if (!items.length) { results.append(el("p", { class: "note" }, none)); continue; }
      if (note) results.append(el("p", { class: "note section-note" }, note));
      const glass = o.page === "albums", grid = el("div", { class: `grid${glass ? " on-shelf" : ""}${o.page === "artists" ? " artist-shelf" : ""}` }), holder = el("div"); // (artists are round, so they don't look like records)
      results.append(grid, holder);
      lazy(grid, items, (x) => shelfTile(x, o.mosaic, glass), holder);
    }
  }
  const search = el("input", { type: "search", placeholder: o.placeholder, value: f.q, "aria-label": "Search", id: "song-search", oninput: (e) => { f.q = e.target.value; update(); } });
  const order = el("select", { "aria-label": "Sort", onchange: (e) => { f.sort = e.target.value; update(); } }, [["most", "Most songs"], ["name", "A to Z"], ["year", "Newest first"]].map(([v, t]) => el("option", { value: v, selected: f.sort === v }, t)));
  view.replaceChildren(el("div", {},
    el("div", { class: `page-head${o.tools ? " add-page-head" : ""}` }, el("h1", {}, o.title), o.tools),
    o.tabs,
    el("div", { class: "filters" }, el("div", { class: "search" }, icon("search", 16), search), order,
      o.many ? el("label", { class: "filter-check" }, el("input", { type: "checkbox", checked: f.many, onchange: (e) => { f.many = e.target.checked; update(); } }), o.many) : null),
    countLine, results));
  update();
}
function pageAlbums(params) {
  const loose = S.lib.filter((s) => !s.album).length;
  pageShelf(params, { page: "albums", title: "Albums", items: albumItems, placeholder: "Search albums and artists…", many: "Only ones with 2 or more songs", none: "No albums yet. Songs from a single have no album.",
    count: (n) => `${plural(n, "album or EP", "albums and EPs")}${loose ? ` · ${plural(loose, "single")} not shown` : ""}` });
}
function pageArtists(params) {
  pageShelf(params, { page: "artists", title: "Artists", items: artistItems, mosaic: true, placeholder: "Search artists, albums and genres…", many: "Only ones with 2 or more songs", none: "No artists yet.", count: (n) => plural(n, "artist") });
}
function pageLabels(params) {
  const loose = S.lib.filter((s) => !s.label).length;
  pageShelf(params, { page: "labels", title: "Labels", items: labelItems, mosaic: true, placeholder: "Search labels, artists and genres…", none: "No labels yet. They come from the Discogs records of your songs.",
    count: (n) => `${plural(n, "label")}${loose ? ` · ${plural(loose, "song")} with no label on file` : ""}` });
}

/* ---------- decisions ---------- */
async function decide(song, kind, action, extra = {}) {
  let r;
  try {
    r = await fetch("/api/decision", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ id: song.id, kind, action, ...extra }) });
  } catch { r = null; }
  if (!r) { toast("Couldn't save that. Is the server still running?"); return false; }
  if (!r.ok) { const data = await r.json().catch(() => ({})); toast(data.error || "Couldn't save that."); return false; }
  const key = `${kind}:${song.key}`, waited = needsYou();
  if (action === null) delete S.decisions[key];
  else S.decisions[key] = { kind, action, genre: extra.genre || "", note: extra.note || "" };
  badge();
  if (cards.has(key)) cards.get(key)(false); // the same question can be on the page and in the panel: both show the answer
  if (drawerSong === song.id) paintPanel();
  repaintCurate();
  if (waited && !needsYou()) recordsFall();
  return true;
}
function recordsFall() { // the very last one answered: a few small records come down, once
  if (calm.matches || !surprises.falling) return;
  for (let i = document.body.classList.contains("gentle") ? 8 : 16; i > 0; i--) {
    const record = el("div", { class: "falling", "aria-hidden": "true" }), size = 22 + Math.random() * 26;
    record.style.cssText = `left:${(Math.random() * 100).toFixed(1)}vw;width:${size.toFixed(0)}px;height:${size.toFixed(0)}px`;
    document.body.append(record);
    record.animate([{ transform: "translateY(-70px) rotate(0deg)" }, { transform: `translateY(${innerHeight + 70}px) rotate(${(720 + Math.random() * 720).toFixed(0)}deg)` }], { duration: 1500 + Math.random() * 1300, delay: Math.random() * 500, easing: "cubic-bezier(.4,.1,.7,1)", fill: "backwards" }).finished.then(() => record.remove(), () => record.remove());
  }
}
function decidedText(d) {
  return { keep: d.kind === "playlist" ? "Doesn't fit" : d.kind === "waiting" ? "Left for now" : d.kind === "spotify" ? "Not the same" : "Keep it as it is", genre: `Change the genre to ${d.genre}`, identify: `You said: ${d.note}`, drop: d.note === "On Spotify" ? "It's on Spotify, so your file isn't needed" : "Not worth keeping", stream: `On Spotify, in ${lines(d.note).join(", ")}`, pick: (d.note || "").startsWith("game|") ? `Add as ${d.note.split("|").slice(1).join(" - ")}. Press Curate to add it.` : `It's ${(d.note || "").split("|").slice(1).join("|")}. Press Curate to add it.`, game: `It's from ${d.note}. Press Curate to look it up.`,
    recheck: `Look at it again${d.note ? `: ${d.note}` : ""}`, better: d.kind === "better" ? "Use the found version" : "Find a better copy", cover: "Find a cover", add: `Add it to ${lines(d.note).join(", ")}`, added: `Added to ${lines(d.note).join(", ")}`,
    right: "Looks right. It's marked verified.", wrong: `Not right${d.note ? `: ${d.note}` : ""}. Press Curate to take it out and look at it again.` }[d.action] || d.action;
}
async function looksRight(song, on) { // written down at once, like `pressling verified`: no music changes
  const key = `auto:${song.key}`, r = await post("/api/verified", on ? { id: song.id } : { id: song.id, undo: true });
  if (r.error) { toast(r.error); return false; }
  if (on) checkedNow.add(key); else checkedNow.delete(key);
  song.trust = r.trust; song.notes = r.notes;
  if (cards.has(key)) cards.get(key)(false);
  if (drawerSong === song.id) paintPanel();
  return true;
}
const undoAnswer = (song, kind, d) => (d && d.action === "right" ? looksRight(song, false) : decide(song, kind, null));
const answerOf = (key) => S.decisions[key] || (checkedNow.has(key) ? { kind: "auto", action: "right" } : null);
const SETTLED = new Set(["keep", "added", "stream", "right"]), SHOWN_FOR = 864e5; // answers with nothing left to do, and how long a song's panel goes on showing one
const answeredLongAgo = (d) => !!(d && SETTLED.has(d.action) && d.at && Date.now() - new Date(d.at) > SHOWN_FOR); // (an answer still waiting to be carried out stays, and To check's Show what's decided keeps them all)
function doubleLines(s, c, inPanel) { // what to look at before saying it's right: the names, the tags, the cover, the record and how sure Curate was
  if (c.kind !== "auto") return null;
  const cover = ["Cover", c.px ? `${c.px[0]} × ${c.px[1]}` : s.cover ? "yes" : "none"]; // the panel lists the rest already
  const tags = inPanel ? [cover] : [["Artist", s.artist && artistLinks(s)], ["Title", s.title], ["Album", s.album ? albumLink(s) : "none (a single)"], ["Year", s.year], ["Genre", s.genre], ["Label", s.label], cover];
  const disc = c.disc ? [c.disc.title, [c.disc.label, c.disc.year].filter(Boolean).join(", ")].filter(Boolean) : [];
  return el("div", { class: "double" },
    s.was && s.was !== s.file ? el("div", { class: "item-also double-names" }, el("span", { class: "was" }, s.was), " → ", el("b", {}, s.file)) : null,
    el("dl", { class: "double-tags" }, tags.filter(([, v]) => v).map(([k, v]) => el("div", {}, el("dt", {}, k), el("dd", {}, v)))),
    s.link ? el("div", { class: "item-also" }, "On ", el("a", { href: s.link, target: "_blank", rel: "noreferrer noopener" }, disc[0] || (siteOf(s.link) === "discogs" ? "its record on Discogs" : "the page it was found on")), disc[1] ? ` (${disc[1]})` : "") : null,
    c.versions && c.versions.length ? el("div", { class: "double-versions" }, c.versions.map((v) => el("div", { class: `double-version${v.this ? " this" : ""}` },
      el("span", { class: "pos" }, v.pos || "·"), el("span", { class: "name" }, v.title), el("span", { class: "len" }, versionNote(v) || "no length"), v.this ? el("em", {}, "this one") : null))) : null,
    c.closer && c.closer.length ? el("div", { class: "double-closer" }, c.closer.map((w) => el("span", { class: "closer" }, icon("warn", 13), w))) : el("div", { class: "item-also double-calm" }, icon("tick", 13), "Nothing stood out to Curate."));
}
const alreadyIn = (c) => (c.also && c.also.length ? el("div", { class: "item-also" }, `Already in ${c.also.join(", ")} (this version or another)`) : null); // the ideas go by who and what, so a remix counts where the original is
const spotifyLine = (c) => (c.kind === "spotify" && c.link ? el("div", { class: "item-also" }, el("a", { href: c.link, target: "_blank", rel: "noreferrer noopener" }, "Open it on Spotify"), " to compare") : null);
const betterLine = (c) => (c.kind === "better" && c.link ? el("div", { class: "item-also better-open" }, el("a", { class: "btn small", href: c.link, target: "_blank", rel: "noreferrer noopener" }, icon("link", 14), "Open it to compare"), el("span", {}, c.checked ? "Checked: it's the same recording as yours" : "A guess: nobody has compared it with your file")) : null);
function playlistForm(names, chosen, already, label, save, cancel) {
  const search = el("input", { type: "search", placeholder: "Find a playlist", "aria-label": "Find a playlist" }), list = el("div", { class: "pick-list" });
  const paintList = () => list.replaceChildren(...names.filter((n) => fold(n).includes(fold(search.value))).map((n) => el("label", { class: "pick" }, // one it may already be in can still be chosen: what's there could be another version, and only you can tell
    el("input", { type: "checkbox", checked: chosen.has(n), onchange: (e) => { if (e.target.checked) chosen.add(n); else chosen.delete(n); } }), n, already.has(n) ? el("em", { title: "This song, or another version of it, is already in this playlist" }, "may be in it") : null)));
  search.addEventListener("input", paintList);
  paintList();
  return { search, form: el("div", { class: "pick-form" }, search, list, el("div", { class: "actions" },
    el("button", { class: "btn primary small", type: "button", onclick: (e) => (chosen.size ? save(e.currentTarget) : search.focus()) }, label),
    el("button", { class: "linkish", type: "button", onclick: cancel }, "Cancel"))) };
}
const SOUNDTRACK = /\b(o\.?s\.?t|soundtracks?|original (sound|score|music)|video ?games?|game music|vgm|bgm|main (menu|theme)|title (screen|theme)|end(ing)? (credits|theme)|theme from|boss (battle|theme)|stage \d+|level \d+|ps[1-5x]|playstation|n64|nintendo|snes|sega|mega ?drive|dreamcast|amiga|c64|game ?boy|gba|xbox|arcade|from the (game|film|movie|motion picture|series|show)|motion picture|film score)\b/i;
const looksLikeSoundtrack = (s) => SOUNDTRACK.test([s.file, s.title, s.album, s.folder, s.where].filter(Boolean).join(" ")); // a name that says game or film music: To check then asks about it with a button of its own
const gameLine = (c) => (c.game && c.game.wiki ? el("div", { class: "item-also" }, c.game.kind === "film" ? "The film's page: " : "The game's page: ", el("a", { href: c.game.wiki, target: "_blank", rel: "noreferrer noopener" }, `${c.game.name} on Wikipedia`)) : null); // for checking a game song's card
const recordLine = (c) => (c.record ? el("div", { class: "item-also" }, "Closest record: ", el("a", { href: c.record.discogs, target: "_blank", rel: "noreferrer noopener" }, c.record.title || "on Discogs"), c.record.labels ? ` (${c.record.labels})` : "") : null);
function audioLine(c) { // what comparing the audio found. Evidence for you to weigh: nothing goes in because of it
  const a = c.kind === "waiting" ? c.audio : null;
  if (!a) return null;
  if (!a.strong) return el("div", { class: "item-also" }, `Compared with ${plural(a.tried, "video")} on this record. ${a.tried === 1 ? "It isn't" : "None is"} clearly the same recording, which doesn't rule it out.`);
  return el("div", { class: "item-also audio-sure" }, el("b", {}, "Strongly sure: "), "your file and ", el("a", { href: a.url, target: "_blank", rel: "noreferrer noopener" }, "the video on this record"),
    ` are the same recording, start to finish. ${a.option ? "It looks like the version marked below, but the call is yours." : "The video doesn't say which version it is, so that's your call."}`);
}
const markedVersion = (c) => (c.audio && c.audio.strong && c.audio.option) || (c.sound && c.sound.option) || ""; // the version a card marks: the video's, else the one the sound names
function soundLine(c) { // what AcoustID says the song is, by its sound. Evidence for you to weigh: people link sounds to recordings by hand, so nothing goes in because of it
  const s = c.kind === "waiting" ? c.sound : null;
  if (!s) return null;
  return el("div", { class: "item-also" }, "By its sound it's ", el("a", { href: s.link, target: "_blank", rel: "noreferrer noopener" }, `${s.artist} - ${s.title}`),
    ` on MusicBrainz (AcoustID).${s.option && markedVersion(c) === s.option ? " That's the version marked below, but the call is yours." : ""}`);
}
function versionNote(o) { // how this version on the record compares with your file
  if (o.gap === null || o.gap === undefined) return o.dur || null;
  const off = Math.abs(o.gap);
  return off <= 6 ? `${o.dur}, same length as yours` : `${o.dur}, yours is ${off < 90 ? `${off} s` : clock(off)} ${o.gap > 0 ? "longer" : "shorter"}`;
}
function controls(song, check, after) {
  const key = `${check.kind}:${song.key}`, d = answerOf(key);
  if (d && check.kind !== "flag") {
    return el("div", { class: "decided" }, icon("tick", 15), el("span", {}, decidedText(d)),
      el("button", { class: "linkish", type: "button", onclick: async () => { if (await undoAnswer(song, check.kind, d)) after(false); } }, "Undo"));
  }
  const row = el("div", { class: "actions" });
  let busy = false; // an answer is on its way: a second press before it's saved (a double click, two keys at once) does nothing
  const once = (fn) => async () => { if (busy) return; busy = true; try { await fn(); } finally { busy = false; } };
  const act = (action, extra) => once(async () => { if (await decide(song, check.kind, action, extra)) after(true); });
  const back = () => { if (cards.has(key)) cards.get(key)(false); if (drawerSong === song.id) paintPanel(); }; // the buttons again, wherever this question is showing
  const chip = (label, fn, note, cls) => el("button", { class: `chip${cls ? ` ${cls}` : ""}`, type: "button", onclick: fn }, label, note ? el("em", {}, note) : null);
  const ask = (placeholder, action, field, list, optional, more) => () => { // more: another way to answer, offered beside Cancel
    const input = el("input", { type: "text", placeholder, "aria-label": placeholder, list: list || null });
    const save = async () => { const v = input.value.trim(); if (!v && !optional) return input.focus(); await act(action, { [field]: v })(); };
    input.addEventListener("keydown", (e) => { if (e.key === "Enter") save(); else if (e.key === "Escape") { e.stopPropagation(); back(); } });
    row.replaceChildren(el("div", { class: "inline-form" }, input, el("button", { class: "btn small", type: "button", onclick: save }, "Save"), el("button", { class: "linkish", type: "button", onclick: back }, "Cancel"), more ? more() : null));
    input.focus();
  };
  switch (check.kind) {
    case "genre": {
      const opts = check.options.length ? check.options : [song.genre].filter(Boolean);
      opts.forEach((g) => row.append(chip(g, g === song.genre ? act("keep") : act("genre", { genre: g }), g === song.genre ? "now" : null)));
      row.append(chip("Other…", ask("Which genre?", "genre", "genre", "genres")));
      break;
    }
    case "waiting": {
      if (check.game) { // a game or film song: each way it can go in, said whole, with where its credit comes from. Nothing goes in until one is picked
        (check.options || []).forEach((o) => row.append(chip(`Add as ${o.artist} - ${o.title}`, act("pick", { note: o.id }), o.note || null)));
      } else {
        const sure = markedVersion(check);
        [...(check.options || [])].sort((a, b) => (b.id === sure) - (a.id === sure)).forEach((o) => {
          const c = chip(`It's ${o.pos ? `${o.pos} ` : ""}${o.title}`, act("pick", { note: o.id }), versionNote(o));
          if (o.id === sure) { c.classList.add("sure"); c.prepend(icon("tick", 13)); }
          row.append(c);
        });
      }
      const game = ask("Which game, film or show?", "game", "note"), hinted = !!check.game || looksLikeSoundtrack(song); // its own button on a game card, or where the name says soundtrack; otherwise it waits inside "I know what this is…"
      row.append(...[chip("I know what this is…", ask("Artist - Title", "identify", "note", null, false, hinted ? null : () => el("button", { class: "linkish", type: "button", onclick: game }, "It's from a game or film…"))),
        hinted ? chip(check.game ? "Another game or film…" : "It's game music…", game) : null, chip("Not worth keeping", act("drop")), chip("Leave it for now", act("keep"), null, "quiet")].filter(Boolean));
      break;
    }
    case "quality":
      row.append(chip("Fine as it is", act("keep")), chip("Find a better copy", act("better")));
      break;
    case "better":
      row.append(chip("Fine as it is", act("keep")), chip("Use found version", S.meta.fetch ? once(() => swapNow(song, row)) : act("better", { note: check.link })));
      if (!S.meta.fetch && extra("curator")) row.append(el("span", { class: "note swap-hint" }, "Pressling can swap it in itself: choose how it fetches better copies in Settings."));
      break;
    case "cover":
      row.append(chip("Leave it empty", act("keep")), chip("Find a cover", act("cover")));
      break;
    case "playlist": {
      const chosen = new Set(), already = new Set(check.also || []);
      const done = el("button", { class: "btn primary small", type: "button", disabled: true, onclick: () => { if (chosen.size) act("add", { note: [...chosen].join("\n") })(); } }, "Done");
      (check.fits || []).forEach(({ name, why }) => { // click the ones that fit, then Done
        const c = chip(name, () => {
          const on = !chosen.has(name);
          if (on) chosen.add(name); else chosen.delete(name);
          c.classList.toggle("on", on);
          c.setAttribute("aria-pressed", String(on));
          done.disabled = !chosen.size;
        });
        c.title = why;
        c.setAttribute("aria-pressed", "false");
        row.append(c);
      });
      row.append(done, chip("None fit", act("keep")), chip("Other playlists…", () => {
        const back = () => { if (cards.has(key)) cards.get(key)(false); if (drawerSong === song.id) paintPanel(); };
        const { form, search } = playlistForm(S.meta.playlists || [], chosen, already, "Add to these", () => act("add", { note: [...chosen].join("\n") })(), back);
        row.replaceChildren(form);
        search.focus();
      }));
      break;
    }
    case "spotify":
      row.append(chip("It's the same…", () => {
        const chosen = new Set(), back = () => { if (cards.has(key)) cards.get(key)(false); if (drawerSong === song.id) paintPanel(); };
        const { form, search } = playlistForm((S.meta.spotify || {}).playlists || [], chosen, new Set(), "Add it to these", async (button) => {
          button.disabled = true;
          button.textContent = "Adding…";
          const r = await post("/api/spotify/stream", { id: song.id, playlists: [...chosen] });
          if (r.error) { toast(r.error); button.disabled = false; button.textContent = "Add it to these"; return; }
          if (await safeLoad()) { route(); toast(r.message || "Added."); }
        }, back);
        row.replaceChildren(form);
        search.focus();
      }), chip("Not the same", act("keep")));
      break;
    case "flag":
      row.append(chip("Done with this", once(async () => { if (await decide(song, "flag", null)) { song.checks = song.checks.filter((c) => c.kind !== "flag"); badge(); after(true); } })));
      break;
    case "auto":
      row.append(chip("Looks right", once(async () => { if (await looksRight(song, true)) after(true); })), chip("Not right…", () => {
        const input = el("input", { type: "text", placeholder: "What's wrong? (you can leave this empty)", "aria-label": "What's wrong with it", maxlength: 300 });
        const save = () => act("wrong", { note: input.value.trim() })();
        input.addEventListener("keydown", (e) => { if (e.key === "Enter") save(); else if (e.key === "Escape") { e.stopPropagation(); back(); } });
        row.replaceChildren(el("div", { class: "not-right" },
          el("div", { class: "inline-form" }, input, el("button", { class: "btn small", type: "button", onclick: save }, "Take it out"), el("button", { class: "linkish", type: "button", onclick: back }, "Cancel")),
          el("p", { class: "note" }, `When you press Curate, ${check.original ? "this copy goes to the Set aside folder and your original comes back on To check" : "this copy goes back to your downloads, under its old name, and waits on To check"}, with the versions on its record to pick from. Nothing is deleted.`)));
        input.focus();
      }));
      break;
    default:
      row.append(chip("Fine as it is", act("keep")), chip("Look at it again", ask("What's off? (optional detail helps)", "recheck", "note", null, true)));
  }
  return row;
}

/* ---------- to check ---------- */
const inCheckKind = (kind) => (it) => (kind === "needs" ? NEEDS.has(it.c.kind) : kind === "all" ? true : it.c.kind === kind);
const checkOrder = (a, b) => ORDER.indexOf(a.c.kind) - ORDER.indexOf(b.c.kind) || (b.c.closer || []).length - (a.c.closer || []).length || fold(songName(a.s)).localeCompare(fold(songName(b.s))); // on Double-check, the ones worth a closer look come first
const checkQueue = (list, also) => [...new Set(list.filter((it) => it.s.id === also || !isDone(it)).map((it) => it.s.id))]; // the songs still to decide, in the list's order, and `also`: a decided one you chose to hear
/* Playing a song on To check: within the To check queue when that has it (after Listen through these, Next goes on from there), else the songs to
   decide from that one on. Either way you're listening through: answering the song that's on moves on to the next. */
function hearOnCheck(id, ids) {
  S.listen = true;
  const k = P.label === "To check" ? P.queue.indexOf(id) : -1;
  if (k >= 0) { P.i = k; loadCurrent(); return; }
  const from = ids.includes(id) ? ids : [id, ...ids];
  playQueue(from, from.indexOf(id), "To check");
}
function pageCheck(params) {
  if (params.get("quick") === "1") return pageQuick(params);
  const kind = params.get("kind") || "needs", showDone = params.get("done") === "1", items = allItems(), inKind = inCheckKind(kind);
  const link = (k, done) => `#/check?${q2({ kind: k === "needs" ? "" : k, done: done ? "1" : "" })}`;
  const list = items.filter(inKind).filter((it) => showDone || !isDone(it)).sort(checkOrder);
  const left = (f) => items.filter(f).filter((it) => !isDone(it)).length;
  const pill = (k, label, f) => { const n = left(f); return n || k === kind ? el("a", { class: `pill${k === kind ? " on" : ""}`, href: link(k, showDone) }, label, el("b", {}, fmt(n))) : null; };

  const counter = el("span", { class: "sub" }), meterFill = el("div");
  const paintMeter = () => {
    const scope = items.filter(inKind).filter((it) => it.c.kind !== "flag"), done = scope.filter(isDone).length;
    counter.textContent = scope.length ? `${fmt(done)} of ${fmt(scope.length)} decided` : "";
    meterFill.style.width = scope.length ? `${(done / scope.length) * 100}%` : "0";
  };
  cards.clear();
  const queue = (also) => checkQueue(list, also);
  const box = el("div", { class: "check-list" }), holder = el("div");
  view.replaceChildren(el("div", {},
    el("div", { class: "page-head" }, el("h1", {}, "To check"), counter),
    el("div", { class: "meter" }, meterFill),
    curateBar(false, true),
    el("div", { class: "pills" }, pill("needs", "Needs you", (it) => NEEDS.has(it.c.kind)), ORDER.map((k) => pill(k, KINDS[k].label, (it) => it.c.kind === k))),
    el("div", { class: "check-tools" },
      list.length ? el("button", { class: "btn small", type: "button", onclick: () => { S.listen = true; const q = queue(); if (q.length) playQueue(q, 0, "To check"); } }, icon("play", 14), "Listen through these") : null,
      queue().length ? el("a", { class: "btn small", href: `#/check?${q2({ kind: kind === "needs" ? "" : kind, quick: "1" })}`, title: "One song at a time, answered from the keyboard" }, icon("ears", 14), "Quick mode") : null,
      el("label", {}, el("input", { type: "checkbox", checked: showDone, onchange: (e) => { location.hash = link(kind, e.target.checked); } }), "Show what's decided"),
      el("a", { class: "btn small links-go", href: "#/get", title: "Fetch songs from links, or bring the ones you only have on Spotify" }, icon("import", 14), "Get songs")),
    list.length ? box : el("p", { class: "empty" }, Packs.words().empty.check), holder,
    el("p", { class: "hintbar" }, "Your answers are saved as you go. Nothing in your music changes until you press Curate at the top of this page, or ask your AI app to apply them.")));
  paintMeter();
  lazy(box, list, (it) => itemCard(it, paintMeter, queue), holder);
}
const cards = new Map();
function itemCard(it, paintMeter, queue) {
  const card = el("div", { class: "item has-play", dataset: { song: it.s.id } });
  const paint = (advance) => {
    const k = KINDS[it.c.kind];
    card.replaceChildren(coverEl(it.s, () => hearOnCheck(it.s.id, queue ? queue(it.s.id) : [it.s.id])),
      el("div", { class: "item-body" },
        el("button", { class: "item-title", type: "button", onclick: () => openDrawer(it.s.id) }, songName(it.s) || it.s.file),
        el("div", { class: "item-kind" }, it.s.genre ? `${k.one || k.label} · filed under ${it.s.genre}${it.s.year ? `, ${it.s.year}` : ""}` : k.one || k.label),
        el("div", { class: "item-why" }, it.c.why), doubleLines(it.s, it.c), alreadyIn(it.c), recordLine(it.c), gameLine(it.c), audioLine(it.c), soundLine(it.c), spotifyLine(it.c), betterLine(it.c),
        controls(it.s, it.c, paint)));
    if (paintMeter) paintMeter();
    if (advance && S.listen && current() && current().id === it.s.id) step(1);
  };
  cards.set(it.key, paint);
  paint(false);
  return card;
}

/* ---------- quick to check: one song at a time, answered from the keyboard ---------- */
let quickKeys = null, quickFollow = null; // what the keyboard and the player do while this page is open
function pageQuick(params) {
  const kind = params.get("kind") || "needs", back = `#/check?${q2({ kind: kind === "needs" ? "" : kind })}`;
  const items = allItems().filter(inCheckKind(kind)).filter((it) => !isDone(it)).sort(checkOrder), total = items.length, answered = [];
  const open = (it) => !isDone(it) && it.s.checks.includes(it.c); // "Done with this" on a flag takes it off the song
  const order = [...new Set(items.map((it) => it.s.id))], count = el("span", { class: "sub" }), meter = el("div"), card = el("div", { class: "card quick-card" });
  let at = 0;
  function hear() { // only if it's another song: a second question about one song doesn't start it again
    const id = items[at].s.id;
    if (current() && current().id === id && P.label === "To check") return;
    hearOnCheck(id, order);
  }
  function paint() {
    const left = items.filter(open).length, it = items[at];
    count.textContent = `${fmt(left)} of ${fmt(total)} left`;
    meter.style.width = `${total ? ((total - left) / total) * 100 : 0}%`;
    cards.clear();
    if (!left || !it) return card.replaceChildren(el("div", { class: "quick-body" }, el("p", {}, total ? Packs.words().empty.answered : Packs.words().empty.check), el("a", { class: "btn small", href: back }, "Back to the list")));
    cards.set(it.key, () => paint());
    const k = KINDS[it.c.kind], answers = controls(it.s, it.c, (advance) => {
      if (!advance) return paint();
      if (answerOf(it.key)) answered.push(it);
      go(1);
    });
    [...answers.querySelectorAll("button")].slice(0, 9).forEach((b, n) => { b.dataset.key = n + 1; b.prepend(el("kbd", {}, n + 1)); });
    card.replaceChildren(coverEl(it.s), el("div", { class: "quick-body" },
      el("div", { class: "item-kind" }, it.s.genre ? `${k.one || k.label} · filed under ${it.s.genre}${it.s.year ? `, ${it.s.year}` : ""}` : k.one || k.label),
      el("h2", {}, songLine(it.s)), el("div", { class: "item-why" }, it.c.why), doubleLines(it.s, it.c), alreadyIn(it.c), recordLine(it.c), gameLine(it.c), audioLine(it.c), soundLine(it.c), spotifyLine(it.c), betterLine(it.c), answers));
  }
  function go(way) { // the next one still waiting for an answer, going round to the start if need be
    for (let n = 1; n <= items.length; n++) {
      const i = (at + way * n + items.length * n) % items.length;
      if (open(items[i])) { at = i; paint(); hear(); return; }
    }
    paint(); // all answered
    audio.pause();
  }
  async function undo() {
    const it = answered.pop();
    if (!it) return toast("Nothing to undo.");
    if (await undoAnswer(it.s, it.c.kind, answerOf(it.key))) { at = items.indexOf(it); paint(); hear(); }
  }
  quickFollow = (s) => { // the song changed some other way: it finished, or Next was pressed
    if (P.label !== "To check" || (items[at] && items[at].s.id === s.id && open(items[at]))) return;
    const i = items.findIndex((it) => it.s.id === s.id && open(it));
    if (i >= 0) { at = i; paint(); } else if (items.some(open)) go(1);
  };
  quickKeys = (e) => {
    if (e.ctrlKey || e.altKey || e.metaKey) return false;
    const k = e.key.toLowerCase(), press = /^[1-9]$/.test(k) && card.querySelector(`[data-key="${k}"]`);
    if (e.repeat && (press || ["n", "b", "u", "r", "escape"].includes(k))) return true; // a key held down counts once: it doesn't answer one song after another
    if (press) press.click();
    else if (k === "n") go(1);
    else if (k === "b") go(-1);
    else if (k === "u") undo();
    else if (k === "r") { if (audio.src) { audio.currentTime = 0; listenAgain(); } }
    else if (k === "escape") location.hash = back;
    else return false;
    return true;
  };
  const hint = (keys, what) => el("span", {}, el("kbd", {}, keys), ` ${what}`);
  view.replaceChildren(el("div", {},
    el("div", { class: "page-head" }, el("h1", {}, "Quick To check"), count, el("a", { class: "linkish add-check", href: back }, "Back to the list")),
    el("div", { class: "meter" }, meter), card,
    el("p", { class: "quick-keys" }, hint("1–9", "answer"), hint("N", "skip"), hint("B", "back"), hint("U", "undo"), hint("R", "start again"), hint("Space", "pause"), hint("← →", "10 seconds"), hint("Esc", "leave"))));
  paint();
  if (items.length) hear();
}

/* ---------- to add: playlist answers waiting to be dragged in ---------- */
async function markAdded(s, name, added) {
  const d = S.decisions[`playlist:${s.key}`];
  const waiting = d && d.action === "add" ? lines(d.note) : [];
  const left = added ? waiting.filter((n) => n !== name) : [...new Set([...waiting, name])];
  return decide(s, "playlist", left.length ? "add" : "added", { note: left.length ? left.join("\n") : name });
}
function addRow(s, name, paintCounts) {
  const action = el("div", { class: "add-action" });
  const paint = (added) => {
    action.replaceChildren(...(added
      ? [el("span", { class: "state" }, icon("tick", 14, "good-i"), "Added"), el("button", { class: "linkish", type: "button", onclick: async (e) => { e.stopPropagation(); if (await markAdded(s, name, false)) { paint(false); paintCounts(name, 1); } } }, "Undo")]
      : [el("button", { class: "chip", type: "button", onclick: async (e) => { e.stopPropagation(); if (await markAdded(s, name, true)) { paint(true); paintCounts(name, -1); } } }, "Added")]));
  };
  paint(false);
  const there = ((S.meta.spotify || {}).other_versions || []).find((h) => h.file === s.key && h.playlist === name); // what the last Check Spotify found in the playlist that may be this song in another version
  const seen = !there ? null : there.secs ? `${name} has it at ${clock(there.secs)}, and your file is ${clock(s.secs)}: that may be another cut.` : `${name} has "${there.name}", which may be another version of it.`;
  return el("div", { class: "row has-play", dataset: { song: s.id }, onclick: () => openDrawer(s.id) },
    coverEl(s, () => playQueue([s.id], 0, "To add")),
    el("div", { class: "grow" }, el("div", { class: "now", title: s.file }, songLine(s)), el("div", { class: "was" }, [S.meta.library, s.folder].filter(Boolean).join(" / ")),
      seen ? el("div", { class: "item-also" }, `${seen} If that's the one you meant, press Added.`) : null),
    action);
}
async function markTakenOut(s, name, out) { // the other way from Added: taken out, it's off the to-do; Undo puts it back on
  const d = S.decisions[`unlist:${s.key}`], left = d && d.action === "remove" ? lines(d.note) : [], next = out ? left.filter((n) => n !== name) : [...new Set([...left, name])];
  return decide(s, "unlist", next.length ? "remove" : null, { note: next.join("\n") });
}
function takeOutRow(s, name, paintCounts) {
  const action = el("div", { class: "add-action" });
  const paint = (out) => {
    action.replaceChildren(...(out
      ? [el("span", { class: "state" }, icon("tick", 14, "good-i"), "Taken out"), el("button", { class: "linkish", type: "button", onclick: async (e) => { e.stopPropagation(); if (await markTakenOut(s, name, false)) { paint(false); paintCounts(name, 1); } } }, "Undo")]
      : [el("button", { class: "chip", type: "button", onclick: async (e) => { e.stopPropagation(); if (await markTakenOut(s, name, true)) { paint(true); paintCounts(name, -1); } } }, "Taken out")]));
  };
  paint(false);
  return el("div", { class: "row has-play", dataset: { song: s.id }, onclick: () => openDrawer(s.id) },
    coverEl(s, () => playQueue([s.id], 0, "To take out")),
    el("div", { class: "grow" }, el("div", { class: "now", title: s.file }, songLine(s)), el("div", { class: "was" }, [S.meta.library, s.folder].filter(Boolean).join(" / "))),
    action);
}
function removeCard(r) {
  return el("section", { class: "card" }, el("div", { class: "add-head" }, el("h2", {}, r.playlist), el("span", { class: "sub" }, `${fmt(r.count)} to remove`)),
    el("p", { class: "note" }, r.at_end ? (r.count === 1 ? "It's the last one in the playlist." : `They're the last ${fmt(r.count)} in the playlist.`) : "They're spread through the playlist, and the numbers below match the # column in Spotify. Move all to the bottom gathers them so you can select them in one go."),
    twin(["#", "Song", "Why"], r.songs.map((x) => [x.pos, x.song, x.why]), "Show which"));
}
/* ---------- your own playlists: made here, or brought in from a file ---------- */
function modal(title, build) { // a small box over the page. Esc or a click outside it closes it
  const inner = el("div", { class: "modal-in" }, el("h2", {}, title));
  const box = el("dialog", { class: "modal", "aria-label": title, onclose: () => box.remove(), onclick: (e) => { if (e.target === box) box.close(); } }, inner);
  document.body.append(box);
  fill(inner, {}, build(box));
  box.showModal();
}
function nameBox(title, word, start, save) { // save answers with what went wrong, or nothing
  modal(title, (box) => {
    const said = el("p", { class: "modal-said", role: "alert" });
    const input = el("input", { type: "text", value: start, maxlength: 100, placeholder: "Playlist name", "aria-label": "Playlist name", spellcheck: "false", autocomplete: "off" });
    const go = async () => {
      const name = input.value.trim();
      if (!name) return input.focus();
      const problem = await save(name);
      if (problem) said.textContent = problem; else box.close();
    };
    input.addEventListener("keydown", (e) => { if (e.key === "Enter") go(); });
    return [input, said, el("div", { class: "modal-go" }, el("button", { class: "linkish", type: "button", onclick: () => box.close() }, "Cancel"), el("button", { class: "btn primary small", type: "button", onclick: go }, word))];
  });
}
function tookLists(r) { // the app answers every change with your playlists as they are now
  S.meta.own_playlists = r.lists;
  indexLists();
  if (drawerSong) paintPanel();
}
const nameFits = (name, typed) => fold(typed).split(/\s+/).filter(Boolean).every((word) => fold(name).includes(word)); // a playlist found by what you type: each word somewhere in its name, in any order, capitals and accents aside
function addToList(ids, what) { // one song or a whole list, into a playlist you have or a new one
  if (!ids.length) return toast("There are no songs to add.");
  const landed = (r, p) => {
    tookLists(r);
    toast(`Added ${plural(r.added, "song")} to ${p.name}.${r.already ? ` ${fmt(r.already)} ${r.already === 1 ? "was" : "were"} already in it.` : ""}`);
    if (new URLSearchParams(location.hash.split("?")[1] || "").get("playlist") === OWN + p.id) route();
  };
  const one = ids.length === 1 ? S.byId.get(ids[0]) : null, spotify = !!one && canSpotify(one); // one song: its Spotify playlists are here too
  modal(spotify ? `Add ${what} to a playlist` : `Add ${what} to a local playlist`, (box) => {
    if (spotify) box.classList.add("two-lists");
    const said = el("p", { class: "modal-said", role: "alert" });
    const name = el("input", { type: "text", maxlength: 100, placeholder: "Find a playlist, or name a new one", "aria-label": "Find a playlist, or name a new one", spellcheck: "false", autocomplete: "off" }); // it finds yours as you type, and Make it starts one called what's typed
    const make = async () => {
      if (!name.value.trim()) return name.focus();
      const r = await post("/api/playlists/new", { name: name.value, ids });
      if (r.error) { said.textContent = r.error; return; }
      box.close();
      landed(r, r.made);
    };
    const row = (p) => {
      const have = S.lists.get(OWN + p.id), inside = ids.filter((id) => have.has(id)), missing = ids.length - inside.length;
      const add = el("button", { class: "modal-row", type: "button", disabled: !missing, onclick: async () => {
        const r = await post("/api/playlists/add", { list: p.id, ids });
        if (r.error) { said.textContent = r.error; return; }
        box.close();
        landed(r, p);
      } }, el("span", {}, p.name), !inside.length ? null : el("em", {}, !missing ? "already in" : `${fmt(inside.length)} already in`),
        missing ? el("span", { class: "modal-add" }, icon("plus", 13), inside.length ? `Add ${fmt(missing)}` : "Add") : null); // what pressing the row does, said on it
      if (!inside.length) return add;
      return el("div", { class: "modal-pair" }, add, el("button", { class: "btn small quiet", type: "button", title: `Take ${ids.length === 1 ? "it" : plural(inside.length, "song")} out of ${p.name}`, onclick: async () => { // what's in it already can come out again from here
        const r = await post("/api/playlists/remove", { list: p.id, ids: inside });
        if (r.error) { said.textContent = r.error; return; }
        box.close();
        tookLists(r);
        paintHearts();
        toast(`Took ${ids.length === 1 ? what : plural(inside.length, "song")} out of ${p.name}.`);
        if (new URLSearchParams(location.hash.split("?")[1] || "").get("playlist") === OWN + p.id) route();
      } }, icon("minus", 14), "Take out"));
    };
    const mine = (S.meta.own_playlists || []).filter((p) => !isSmart(p)), yours = el("div", { class: "modal-list own" }), none = el("p", { class: "note", hidden: true }, "None of your playlists has that in its name. Make it starts a new one.");
    const paint = () => { const found = mine.filter((p) => nameFits(p.name, name.value)); yours.replaceChildren(...found.map(row)); none.hidden = found.length > 0; return found; };
    name.addEventListener("input", paint);
    name.addEventListener("keydown", (e) => { // Enter starts a new playlist only when none of yours has that in its name. Otherwise it goes to the first one found, and Enter again adds it there
      if (e.key !== "Enter") return;
      e.preventDefault(); // (so this Enter doesn't also press the row it lands on)
      if (!paint().length) return make();
      const first = yours.querySelector(".modal-row:not(:disabled)");
      if (first) first.focus();
    });
    paint();
    const fromSpotify =(words, again) => { box.close(); toast(words); if (again) safeLoad().then((ok) => ok && route()); }; // (Spotify's own copy went in: the page reads the playlist again)
    return [el("div", { class: "inline-form" }, name, el("button", { class: "btn small", type: "button", onclick: make }, "Make it")), spotify ? el("h3", { class: "modal-head" }, "Your playlists") : null,
      mine.length ? yours : null, mine.length ? none : null, said, ...(spotify ? spotifySection(one, fromSpotify) : [])];
  });
}
/* Favourites: a playlist like any other, with a button of its own. So it plays, exports and goes to Spotify the same way. */
const FAVOURITES = "Favourites";
const favouritesList = () => (S.meta.own_playlists || []).find((p) => p.name === FAVOURITES);
function isFavourite(s) {
  const list = favouritesList(), have = list && S.lists && S.lists.get(OWN + list.id);
  return !!have && have.has(s.id);
}
const heartTitle = (on) => (on ? "In your favourites. Click to take it out" : "Add to your favourites");
function paintHearts() {
  document.querySelectorAll("[data-heart]").forEach((b) => {
    const s = S.byId.get(b.dataset.heart), on = !!s && isFavourite(s), row = b.closest("tr");
    b.classList.toggle("on", on);
    b.setAttribute("aria-pressed", String(on));
    b.title = heartTitle(on);
    if (row) row.classList.toggle("fav", on);
  });
}
async function toggleFavourite(s, button) {
  const list = favouritesList(), on = isFavourite(s), r = await post(!list ? "/api/playlists/new" : on ? "/api/playlists/remove" : "/api/playlists/add", list ? { list: list.id, ids: [s.id] } : { name: FAVOURITES, ids: [s.id] });
  if (r.error) return toast(r.error);
  tookLists(r);
  paintHearts();
  if (!on && !calm.matches) button.animate({ scale: [1, 1.45, 1] }, { duration: 320, easing: "ease-out" });
  const now = favouritesList();
  if (now && new URLSearchParams(location.hash.split("?")[1] || "").get("playlist") === OWN + now.id) route();
}
const heartClick = (s) => (e) => { e.stopPropagation(); toggleFavourite(s, e.currentTarget); };
const favButton = (s) => { const on = isFavourite(s); return el("button", { class: `btn small heart${on ? " on" : ""}`, type: "button", title: heartTitle(on), "aria-pressed": String(on), dataset: { heart: s.id }, onclick: heartClick(s) }, icon("heart", 14), "Favourite"); };
const listButton = (ids, what) => el("button", { class: "btn small", type: "button", onclick: () => addToList(ids, what) }, icon("plus", 14), "Add to playlist");
function spotifySection(s, done) { // a song's Spotify playlists, in Add to playlist: when Pressling knows its very track, Spotify's own copy goes in for you; otherwise your file goes on your to-do, to drag in
  const names = (S.meta.spotify || {}).playlists || [], on = new Set(S.inSpotify.get(s.id) || []), streamed = new Set((S.streamedIn && S.streamedIn.get(s.id)) || []), said = S.decisions[`playlist:${s.key}`], waiting = said && said.action === "add" ? lines(said.note) : [], gone = S.decisions[`unlist:${s.key}`], leaving = gone && gone.action === "remove" ? lines(gone.note) : [];
  const known = (S.meta.spotify_tracks || {})[s.id];
  const find = el("input", { type: "text", placeholder: "Find a Spotify playlist", "aria-label": "Find a Spotify playlist", spellcheck: "false", autocomplete: "off" }), list = el("div", { class: "modal-list on-spotify" });
  const row = (n) => {
    const out = leaving.includes(n), there = on.has(n) && !out, queued = waiting.includes(n);
    const add = el("button", { class: "modal-row", type: "button", disabled: there || queued || out, onclick: async (e) => {
      const button = e.currentTarget;
      if (!known) {
        if (await decide(s, "playlist", "add", { note: [...waiting, n].join("\n") })) done(`It's on your Spotify to-do, for you to drag into ${n}.`);
        return;
      }
      button.disabled = true; // Spotify's own copy, added for you
      const r = await post("/api/spotify/add", { id: s.id, playlists: [n] });
      if (r.error) { button.disabled = false; return toast(r.error); }
      done(r.message || `Added to ${n}.`, true);
    } }, el("span", {}, n), there ? el("em", { title: streamed.has(n) ? "Adding your file too would put the song in it twice" : null }, streamed.has(n) ? "Spotify's own copy is in it" : "already on it") : queued ? el("em", {}, "on your to-do") : out ? el("em", {}, "to take out")
      : el("span", { class: "modal-add" }, icon(known ? "plus" : "listadd", 13), known ? "Add" : "To-do"));
    const other = queued ? el("button", { class: "btn small", type: "button", title: `Take it off your to-do, so it doesn't go into ${n}`, onclick: async () => { const rest = waiting.filter((x) => x !== n); if (await decide(s, "playlist", rest.length ? "add" : null, { note: rest.join("\n") })) done(`It won't go into ${n}.`); } }, "Never mind")
      : out ? el("button", { class: "btn small", type: "button", title: `Leave it in ${n} after all`, onclick: async () => { const rest = leaving.filter((x) => x !== n); if (await decide(s, "unlist", rest.length ? "remove" : null, { note: rest.join("\n") })) done(`It stays in ${n}.`); } }, "Keep it")
      : there ? el("button", { class: "btn small", type: "button", title: `Put it on your to-do, to take out of ${n}`, onclick: async () => { if (await decide(s, "unlist", "remove", { note: [...leaving, n].join("\n") })) done(`It's on your Spotify to-do, for you to take out of ${n}.`); } }, icon("minus", 14), "Take out")
      : null;
    return other ? el("div", { class: "modal-pair" }, add, other) : add;
  };
  const paint = () => list.replaceChildren(...names.filter((n) => nameFits(n, find.value)).map(row));
  find.addEventListener("input", paint);
  paint();
  return [el("h3", { class: "modal-head" }, "On Spotify"),
    el("p", { class: "note" }, known ? "Spotify has this very song, so its own copy goes in." : "Spotify doesn't let apps add your file, so it goes on your Spotify to-do, for you to drag in."), find, list];
}
const canSpotify = (s) => s.area === "library" && ((S.meta.spotify || {}).playlists || []).length > 0;
const newListButton = () => el("button", { class: "btn primary small", type: "button", onclick: () => nameBox("New playlist", "Make it", "", async (name) => {
  const r = await post("/api/playlists/new", { name });
  if (r.error) return r.error;
  tookLists(r);
  location.hash = `#/songs?${q2({ playlist: OWN + r.made.id, area: "all" })}`;
  return "";
}) }, icon("plus", 14), "New playlist");
const newSmartButton = () => el("a", { class: "btn small", href: "#/songs?more=1", title: "Choose songs with the Songs page's filters, then keep them as a playlist that fills itself" }, icon("sparkle", 14), "New smart playlist");
const IMPORT_MOST_BYTES = 7 << 20; // the app takes 8 MB at a time, and sending a file makes it a little longer
let lastImport = null; // what the last import found, for the page it repaints
async function playlistText(file) { // an .m3u8 is UTF-8. Older .m3u files are mostly in the Windows encoding
  const bytes = await file.arrayBuffer();
  try { return new TextDecoder("utf-8", { fatal: true }).decode(bytes); } catch { return new TextDecoder("windows-1252").decode(bytes); }
}
function importedLine(r) {
  if (r.error) return el("p", { class: "import-one" }, r.error.includes(r.name) ? r.error : `${r.name}: ${r.error}`);
  const lost = r.total - r.found;
  return el("div", { class: "import-one" }, el("a", { class: "fact-link", href: `#/songs?${q2({ playlist: OWN + r.made.id, area: "all" })}` }, r.made.name), ` · found ${fmt(r.found)} of ${plural(r.total, "song")}`,
    lost ? el("details", { class: "twin" }, el("summary", {}, `Show the ${plural(lost, "song")} it couldn't find`),
      el("div", { class: "scroll" }, el("ul", { class: "away-list" }, r.missing.map((name) => el("li", {}, name)), r.more ? el("li", {}, `and ${fmt(r.more)} more`) : null))) : null);
}
function playlistImporter() { // only the text of the file goes to the app, which matches its lines to songs it already knows
  const said = lastImport ? el("section", { class: "card import-said" }, el("h2", {}, "Imported"), lastImport.map(importedLine)) : null;
  lastImport = null;
  const input = el("input", { type: "file", accept: ".m3u,.m3u8", multiple: true, hidden: true, "aria-label": "Playlist files to import", onchange: async () => {
    const files = [...input.files], got = [];
    input.value = ""; // so the same file can be chosen again
    button.disabled = true;
    for (const file of files) {
      const name = file.name.replace(/\.m3u8?$/i, "");
      const r = file.size > IMPORT_MOST_BYTES ? { error: `${name} is too big to import.` } : await post("/api/playlists/import", { name, text: await playlistText(file) });
      if (r.lists) S.meta.own_playlists = r.lists;
      got.push({ name, ...r });
    }
    indexLists();
    lastImport = got;
    route();
  } });
  const button = el("button", { class: "btn small", type: "button", title: "Bring in .m3u or .m3u8 playlists from another player", onclick: () => input.click() }, icon("import", 14), "Import");
  return { input, button, said };
}
function pageAdd(params) {
  const shelves = playlistItems(), chores = playlistChores(), sp = S.meta.spotify || {}, tabbed = sp.ready || chores, tab = params.get("tab") || "", listening = !tabbed || tab !== "todo";
  const tabs = tabbed ? el("div", { class: "pills" },
    el("a", { class: `pill${listening ? " on" : ""}`, href: "#/add" }, "Playlists", el("b", {}, fmt(shelves.length))),
    el("a", { class: `pill${tab === "todo" ? " on" : ""}`, href: "#/add?tab=todo", title: "What's left for you to do by hand in Spotify" }, "Spotify to-do", chores ? el("b", {}, fmt(chores)) : null)) : null;
  const groups = new Map();
  for (const [key, d] of waitingToAdd()) {
    const file = key.slice(key.indexOf(":") + 1), s = S.lib.find((x) => x.key === file);
    if (s) lines(d.note).forEach((n) => groups.set(n, [...(groups.get(n) || []), s]));
  }
  const names = [...groups.keys()].sort((a, b) => fold(a).localeCompare(fold(b))), left = new Map(names.map((n) => [n, groups.get(n).length]));
  const counts = new Map(names.map((n) => [n, el("span", { class: "sub" })])), total = el("span", { class: "sub" });
  const paintCounts = (name, change) => {
    if (name) left.set(name, left.get(name) + change);
    counts.forEach((c, n) => { c.textContent = left.get(n) ? `${fmt(left.get(n))} to add` : "All added"; });
    const sum = [...left.values()].reduce((a, b) => a + b, 0);
    total.textContent = sum ? plural(sum, "song") + " left to add" : "All added";
  };
  paintCounts();
  const outs = new Map(); // and the ones you said to take out of a playlist, the same way round
  for (const [key, d] of waitingToTakeOut()) {
    const file = key.slice(key.indexOf(":") + 1), s = S.lib.find((x) => x.key === file);
    if (s) lines(d.note).forEach((n) => outs.set(n, [...(outs.get(n) || []), s]));
  }
  const outNames = [...outs.keys()].sort((a, b) => fold(a).localeCompare(fold(b))), outLeft = new Map(outNames.map((n) => [n, outs.get(n).length])), outCounts = new Map(outNames.map((n) => [n, el("span", { class: "sub" })]));
  const paintOut = (name, change) => {
    if (name) outLeft.set(name, outLeft.get(name) + change);
    outCounts.forEach((c, n) => { c.textContent = outLeft.get(n) ? `${fmt(outLeft.get(n))} to take out` : "All taken out"; });
  };
  paintOut();
  const shown = (iso) => (iso.slice(0, 10) === new Date().toLocaleDateString("sv") ? iso.slice(11, 16) : iso.slice(0, 16).replace("T", " "));
  const said = el("span", { class: "sub", title: !sp.wait_until && sp.checked ? exactTime(sp.checked) : null }, sp.wait_until ? `Spotify asked to wait until ${shown(sp.wait_until)}` : sp.checked ? `Last checked ${ago(sp.checked)}` : "");
  const checking = el("span", {}, "Check Spotify");
  const checker = sp.ready ? el("button", { class: "btn small", type: "button", disabled: !!sp.wait_until, onclick: async () => {
    checker.disabled = true;
    checking.textContent = "Checking…";
    said.textContent = "If a Spotify tab opens, approve it there.";
    const r = await post("/api/spotify/check", {});
    if (await safeLoad()) { route(); toast(r.message || r.error || "Checked."); }
  } }, icon("refresh", 14), checking) : null;
  if (listening) {
    const filled = shelves.filter((x) => x.songs.length).length, saver = playlistSaver(filled), importer = playlistImporter();
    return pageShelf(params, { page: "add", title: "Playlists", items: () => shelves, groups: [["Local playlists", (x) => x.own, "None yet. Press New playlist, or Import one from another player."], ["Spotify playlists", (x) => !x.own, sp.ready ? "None yet. Press Check Spotify to see yours here." : "",
      `Your Spotify playlists, but only the songs you have as files, so you can play them here. The rest stay on Spotify.${sp.ready ? " Check Spotify brings in any changes." : ""}`]], mosaic: true, placeholder: "Search playlists, artists and genres…", none: sp.ready ? "No playlists yet. Make one, import one from another player, or press Check Spotify to bring yours in." : "No playlists yet. Make one, or import one from another player.", tabs: [tabs, saver.panel, importer.said],
      tools: el("div", { class: "add-check" }, checker ? said : null, checker, filled ? saver.toggle : null, importer.input, importer.button, newSmartButton(), newListButton()), count: (n) => plural(n, "playlist") });
  }
  const removing = (sp.to_remove || []).filter((r) => r.count), removeTotal = sum(removing.map((r) => r.count));
  const odd = (sp.to_remove || []).flatMap((r) => (r.odd || []).map((x) => [r.playlist, x.pos, x.song]));
  const moving = el("span", {}, "Move all to the bottom"), movingSaid = el("span", { class: "sub" }, "Asks Spotify for permission to reorder");
  const mover = sp.ready && removing.some((r) => !r.at_end) ? el("button", { class: "btn small", type: "button", disabled: !!sp.wait_until, onclick: async () => {
    mover.disabled = true;
    if (checker) checker.disabled = true;
    moving.textContent = "Moving…";
    movingSaid.textContent = "If a Spotify tab opens, approve it there.";
    const r = await post("/api/spotify/move", {});
    if (await safeLoad()) { route(); toast(r.message || r.error || "Done."); }
  } }, moving) : null;
  view.replaceChildren(el("div", {},
    el("div", { class: "page-head add-page-head" }, el("h1", {}, "Playlists"), checker ? el("div", { class: "add-check" }, said, checker) : null),
    tabs,
    !shelves.length && sp.ready ? el("p", { class: "note" }, "Press Check Spotify once to play your playlists here.") : null,
    el("div", { class: "add-head add-part" }, el("h2", {}, "To add"), names.length ? total : null),
    names.length ? el("p", { class: "lead add-help" }, sp.ready
      ? "Spotify doesn't let apps add local files, so these are for you to drag in. In Spotify, open Local Files, find the song and drag it onto the playlist. Then click Added, or Check Spotify to confirm them all."
      : "Spotify doesn't let apps add local files, so these are for you to drag in. In Spotify, open Local Files, find the song and drag it onto the playlist, then click Added here.") : null,
    names.length ? el("div", { class: "stack" }, names.map((n) => el("section", { class: "card" }, el("div", { class: "add-head" }, el("h2", {}, n), counts.get(n)),
      el("div", { class: "rows" }, groups.get(n).sort((a, b) => fold(songName(a)).localeCompare(fold(songName(b)))).map((s) => addRow(s, n, paintCounts))))))
      : el("p", { class: "empty" }, "Nothing to add. Songs you say fit a playlist show up here."),
    outNames.length ? [
      el("div", { class: "add-head add-part" }, el("h2", {}, "To take out")),
      el("p", { class: "lead add-help" }, `You said these shouldn't be in these playlists. Spotify doesn't let apps remove local files, so in Spotify, find the song in the playlist, right-click it and choose Remove from this playlist. Then click Taken out${sp.ready ? ", or Check Spotify to confirm them all" : " here"}.`),
      el("div", { class: "stack" }, outNames.map((n) => el("section", { class: "card" }, el("div", { class: "add-head" }, el("h2", {}, n), outCounts.get(n)),
        el("div", { class: "rows" }, outs.get(n).sort((a, b) => fold(songName(a)).localeCompare(fold(songName(b)))).map((s) => takeOutRow(s, n, paintOut)))))),
    ] : null,
    removeTotal || sp.ready ? [
      el("div", { class: "add-head add-part" }, el("h2", {}, "To remove"), removeTotal ? el("span", { class: "sub" }, `${plural(removeTotal, "entry", "entries")} in ${plural(removing.length, "playlist")}`) : null, mover ? el("div", { class: "add-check" }, movingSaid, mover) : null),
      removeTotal ? el("p", { class: "lead add-help" }, "No file in your folders matches these, so Spotify can't play them, or they're second copies of a song. Spotify doesn't let apps remove local files, so these are for you: click the first, Shift+click the last, right-click and choose Remove from this playlist. If one of them still plays, leave it. Check Spotify again to update this list.") : el("p", { class: "empty" }, sp.checked ? "Nothing to remove. Every local song in your playlists has a file behind it." : "Press Check Spotify, at the top of this page, to see what's left to remove from your playlists."),
      removeTotal ? el("div", { class: "stack" }, removing.map(removeCard)) : null,
      odd.length ? el("section", { class: "card add-odd" }, el("div", { class: "add-head" }, el("h2", {}, "Worth a look"), el("span", { class: "sub" }, plural(odd.length, "entry", "entries"))),
        el("p", { class: "note" }, "These match one of your files by name, but Spotify remembers a different length, usually because the file changed after Spotify last read it. If they play, they're fine. If one is greyed out, remove it and add the song again."),
        twin(["Playlist", "#", "Song"], odd, "Show which")) : null,
    ] : null));
}

/* ---------- get songs: what brings songs into your downloads folder for Curate, the links you paste and the songs you only have on Spotify, and what became of them ---------- */
const BRING_EACH_S = 25; // about how long one song takes: looking for its upload, then your downloader
const BRING_SHOWN = 6; // playlists shown before "Show more": with dozens of them, your downloads and what became of each song would be far down the page
let bringTimer = null, bringHidden = "", linksDraft = ""; // the run being watched; the last run's words, once you've hidden them; links pasted and not sent yet
const bringHead = (j) => `Bringing ${fmt(Math.min(j.done + 1, j.total))} of ${fmt(j.total)} from ${j.playlist}`;
const isFresh = (s) => s.area === "inbox" && !s.done && !s.looked && !S.decisions[`waiting:${s.key}`]; // in your downloads, and Curate hasn't looked at it yet
function dayWords(day) { // a day the app noted (2026-12-04), in words: "today", "3 days ago", and past a month the date
  const then = new Date(`${day}T00:00`), now = new Date();
  if (!day || isNaN(then)) return "";
  const days = Math.round((new Date(now.getFullYear(), now.getMonth(), now.getDate()) - then) / 86400000);
  return days <= 0 ? "today" : days === 1 ? "yesterday" : days < 31 ? `${days} days ago` : then.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
}
function pageGet(params) {
  const ready = Boolean(S.meta.fetch), folder = S.meta.downloads || "your downloads folder", sp = S.meta.spotify || {};
  const part = (title) => el("div", { class: "add-head add-part" }, el("h2", {}, title));
  view.replaceChildren(el("div", { class: "get-page" },
    el("div", { class: "page-head" }, el("h1", {}, "Get songs"), S.meta.downloads ? el("span", { class: "sub" }, `Into ${S.meta.downloads}`) : null),
    el("p", { class: "lead add-help" }, "Songs come in through your downloads folder: fetch them from links, or bring the ones you only have on Spotify. Then press Curate. What it can check goes into your library, and the rest waits for you on To check."),
    ready ? null : el("section", { class: "card get-setup" }, el("h2", {}, "First, choose how Pressling fetches songs"),
      el("p", { class: "note" }, "It fetches them with your own downloader, the one you choose in Settings, under Better copies. Until then nothing can be fetched."),
      el("div", { class: "actions" }, el("a", { class: "btn small", href: "#/settings" }, icon("sliders", 14), "Settings"))),
    curateBar(true),
    linksBar(),
    bringBar(),
    part("From links"),
    linksForm(ready, folder),
    extra("spotify") ? [part("From your Spotify playlists"), bringPart(params, sp, folder)] : null,
    part("In your downloads folder"),
    downloadsPart(folder),
    part("Fetched lately"),
    latelyPart()));
}
function linksForm(ready, folder) {
  const running = Boolean((S.meta.links || {}).running), said = el("p", { class: "modal-said", role: "alert" }), busy = "Songs are being fetched from links now. Paste more once that's done.";
  const hint = el("p", { class: "note" }, running ? busy : "One song per link: a link from inside a playlist or a YouTube Mix gets only the song it points at, and a whole playlist or channel isn't fetched.");
  const text = el("textarea", { class: "links-text", rows: 5, spellcheck: "false", autocomplete: "off", placeholder: "Paste links here, one per line", "aria-label": "Links to songs", oninput: () => { linksDraft = text.value; } });
  text.value = linksDraft; // (a page drawn again when a run ends keeps what you were pasting)
  const go = el("button", { class: "btn primary small", type: "button", disabled: !ready || running, onclick: async () => {
    if (!text.value.trim()) return text.focus();
    go.disabled = true;
    go.textContent = "Starting…";
    said.textContent = "";
    const r = await post("/api/links/start", { text: text.value });
    go.textContent = "Get them";
    if (r.error) { go.disabled = false; said.textContent = r.error; return; }
    text.value = linksDraft = "";
    hint.textContent = busy; // (the button stays off until it's done)
    linksHidden = "";
    S.meta.links = { running: true, stopping: false, done: 0, total: r.total, name: "", failed: "", said: "", each: [] };
    repaintLinks(); // its bar, at the top of the page
    watchLinks();
    const bar = $("#links-bar");
    if (bar) bar.scrollIntoView({ block: "nearest", behavior: "smooth" });
  } }, "Get them");
  text.addEventListener("keydown", (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) go.click(); });
  return el("section", { class: "card get-links" },
    el("p", { class: "note" }, `Links to songs on YouTube, SoundCloud or any site your downloader can fetch from. They're fetched into ${folder} one at a time, about half a minute each.`),
    text,
    el("div", { class: "get-go" }, hint, go),
    said);
}
const bringBars = new WeakMap(); // the bar of the run in each box, for as long as the run lasts
function paintBring(box) {
  const j = S.meta.bring || {};
  if (j.running) {
    let bar = bringBars.get(box);
    if (!bar) { bar = runBar("/api/bring/stop"); bringBars.set(box, bar); box.replaceChildren(...bar.nodes); }
    box.hidden = false;
    bar.show(bringHead(j), j.name || "Starting…", j.total ? j.done / j.total : 0, j.stopping);
    watchBring();
    return;
  }
  bringBars.delete(box);
  const said = j.failed || j.said || "";
  box.hidden = !said || said === bringHidden;
  if (box.hidden) { box.replaceChildren(); return; }
  box.replaceChildren(el("div", { class: "curate-head" },
    el("div", { class: "grow" }, el("h2", {}, j.playlist ? `Brought from ${j.playlist}` : "Bring to local"), el("div", { class: "note" }, said)),
    el("button", { class: "linkish", type: "button", onclick: () => { bringHidden = said; paintBring(box); } }, "Hide")));
}
function bringBar() {
  if (!S.meta.bring) return null;
  const box = el("div", { class: "card curate-bar bring-bar", id: "bring-bar" });
  paintBring(box);
  return box;
}
function repaintBring() { const box = $("#bring-bar"); if (box) paintBring(box); }
function watchBring() {
  if (bringTimer) return;
  let missed = 0;
  const tick = async () => {
    const j = await fetch("/api/bring?job=1", { cache: "no-store" }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
    if (!j) { bringTimer = ++missed < 20 ? setTimeout(tick, 3000) : null; return; } // no answer: it asks again for a minute before it takes the app to be gone
    missed = 0;
    S.meta.bring = j;
    repaintBring();
    if (j.running) { bringTimer = setTimeout(tick, 1500); return; }
    bringTimer = null;
    toast(j.failed || j.said || "Done.");
    if (await safeLoad()) route(); // the songs brought are new downloads, for Curate
  };
  bringTimer = setTimeout(tick, 800);
}
function bringPart(params, sp, folder) {
  const body = el("div", { class: "get-bring" });
  if (!sp.ready) {
    body.append(el("p", { class: "note" }, "Spotify isn't set up, so Pressling doesn't know what's in your playlists. ", el("a", { href: "#/settings" }, "Settings"), ", under Extras, says what it needs."));
    return body;
  }
  body.append(el("p", { class: "note" }, "Looking at your playlists…"));
  fillBring(body, params.get("list") || "", folder);
  return body;
}
async function fillBring(body, open, folder) {
  const o = await fetch("/api/bring", { cache: "no-store" }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  if (!view.contains(body)) return; // you went to another page meanwhile
  if (!o) return body.replaceChildren(el("p", { class: "note" }, "Couldn't reach the app. Is it still running?"));
  const parts = [el("p", { class: "note add-help" }, "The songs in your playlists that you don't have as files, fetched from their official uploads on YouTube: the copies made from the same release Spotify streams. A song with no official upload is left for you, with the reason. Nothing changes on Spotify.")];
  if (!o.playlists) {
    parts.push(el("p", { class: "empty" }, "Press Check Spotify, on the Playlists page, so Pressling knows what's in your playlists."),
      el("div", { class: "actions" }, el("a", { class: "btn small", href: "#/add" }, icon("listadd", 14), "Playlists")));
    return body.replaceChildren(...parts);
  }
  const can = o.ready && !(o.job || {}).running, some = o.playlists.filter((p) => p.left || p.brought || p.none), all = o.playlists.filter((p) => !(p.left || p.brought || p.none));
  const cards = some.map((p) => bringCard(p, can, folder, Boolean(open) && fold(p.name) === fold(open))), asked = some.findIndex((p) => Boolean(open) && fold(p.name) === fold(open));
  parts.push(some.length ? el("div", { class: "stack" }, cards.slice(0, BRING_SHOWN)) : el("p", { class: "empty" }, "Nothing to bring: you have every song in your Spotify playlists as a file."));
  if (cards.length > BRING_SHOWN) parts.push(el("details", { class: "twin bring-rest", open: asked >= BRING_SHOWN }, el("summary", {}, `Show ${plural(cards.length - BRING_SHOWN, "more playlist")}`), el("div", { class: "stack" }, cards.slice(BRING_SHOWN)))); // (open when the playlist you came for is among them)
  if (some.length && all.length) parts.push(el("p", { class: "note bring-all" }, `You have every song of these as files: ${all.map((p) => p.name).join(", ")}.`));
  body.replaceChildren(...parts);
  const wanted = open && body.querySelector(".bring-card[open-card]");
  if (wanted) wanted.scrollIntoView({ block: "start" });
}
function bringCard(p, can, folder, open) {
  const sub = [`${fmt(p.left)} to bring`, `you have ${fmt(p.yours)} of its ${plural(p.songs, "streamed song")}`, p.brought ? `${fmt(p.brought)} brought` : "", p.none ? `${fmt(p.none)} with no official upload` : ""].filter(Boolean).join(" · ");
  const go = p.left ? el("button", { class: "btn small", type: "button", disabled: !can, onclick: () => askBring(p, folder) }, icon("import", 14), `Bring ${fmt(p.left)}`) : null;
  const list = el("div", { class: "bring-songs" });
  const more = el("details", { class: "twin bring-more", open, ontoggle: () => { if (more.open && !list.dataset.got) bringRows(p.name, list); } }, el("summary", {}, p.left ? "Show the songs" : "Show what became of them"), list);
  if (open) bringRows(p.name, list);
  return el("section", { class: "card bring-card", "open-card": open }, el("div", { class: "add-head" }, el("h2", {}, p.name), el("span", { class: "sub" }, sub), go ? el("div", { class: "add-check" }, go) : null), more);
}
async function bringRows(name, box) {
  box.dataset.got = "1";
  box.replaceChildren(el("p", { class: "note" }, "Looking…"));
  const r = await post("/api/bring/list", { playlist: name });
  if (r.error) { delete box.dataset.got; return box.replaceChildren(el("p", { class: "note" }, r.error)); }
  if (!r.songs.length) return box.replaceChildren(el("p", { class: "note" }, "You have every song in it as a file."));
  box.replaceChildren(el("ul", { class: "bring-list" }, r.songs.map((s) => el("li", { class: `bring-${s.state}` },
    el("span", { class: "bring-name" }, s.name), el("span", { class: "sub" }, ` ${clock(s.secs)}`),
    s.url ? el("a", { class: "fact-link bring-link", href: s.url, target: "_blank", rel: "noreferrer noopener" }, "Its upload") : null,
    s.said ? el("span", { class: "bring-said" }, s.said) : null))));
}
function askBring(p, folder) {
  const mins = Math.max(1, Math.round((p.left * BRING_EACH_S) / 60)), time = mins < 90 ? plural(mins, "minute") : `${Math.round(mins / 60)} hours`;
  modal(`Bring ${plural(p.left, "song")} from ${p.name}?`, (box) => {
    const go = el("button", { class: "btn primary small", type: "button", onclick: async () => {
      go.disabled = true;
      go.textContent = "Starting…";
      const r = await post("/api/bring/start", { playlist: p.name });
      box.close();
      if (r.error) return toast(r.error);
      bringHidden = "";
      S.meta.bring = { running: true, stopping: false, playlist: r.playlist || p.name, done: 0, total: r.total || p.left, name: "", failed: "", said: "" };
      if (location.hash === "#/get") route(); else location.hash = "#/get"; // the top of the page, where the run shows
    } }, "Bring them");
    return [el("p", { class: "note" }, `Pressling looks for each one's official upload on YouTube and fetches it with your downloader into ${folder}, one at a time. That takes about ${time}. You can stop whenever you like: what's brought stays, and the rest can be brought later.`),
      el("p", { class: "note" }, "A song with no official upload is left for you, with the reason. Then press Curate to check what came in."),
      el("div", { class: "modal-go" }, el("button", { class: "linkish", type: "button", onclick: () => box.close() }, "Cancel"), go)];
  });
}
function downloadsPart(folder) {
  const inbox = S.songs.filter((s) => s.area === "inbox" && !s.done), fresh = inbox.filter(isFresh).sort((a, b) => fold(a.file).localeCompare(fold(b.file))), waiting = inbox.length - fresh.length;
  const ids = fresh.map((s) => s.id), tagged = (s) => { const t = [s.artist, s.title].filter(Boolean).join(" - "); return t && fold(t) !== fold(s.file.replace(/\.[^.]+$/, "")) ? t : ""; }; // what its tags say, when that isn't its name
  const row = (s) => el("div", { class: "row has-play", dataset: { song: s.id }, onclick: () => openDrawer(s.id) },
    coverEl(s, () => playQueue(ids, ids.indexOf(s.id), "New downloads")),
    el("div", { class: "grow" }, el("div", { class: "now", title: s.file }, s.file), tagged(s) ? el("div", { class: "was" }, `Tagged ${tagged(s)}`) : null),
    el("span", { class: "time" }, clock(s.secs)));
  return el("section", { class: "card get-downloads" },
    el("p", { class: "note" }, fresh.length ? `${plural(fresh.length, "new song")} for Curate to look up.` : `No new songs in ${folder}.`,
      waiting ? [" ", el("a", { href: "#/check?kind=waiting" }, `${plural(waiting, "song")} Curate couldn't settle ${waiting === 1 ? "waits" : "wait"} for you on To check`), "."] : null),
    fresh.length ? el("div", { class: "rows scrolled" }, fresh.map(row)) : null);
}
function latelyPart() {
  const box = el("div", {}, el("p", { class: "note" }, "Looking…"));
  fetch("/api/fetched", { cache: "no-store" }).then((r) => (r.ok ? r.json() : null)).catch(() => null).then((o) => {
    if (!view.contains(box)) return; // you went to another page meanwhile
    if (!o) return box.replaceChildren(el("p", { class: "note" }, "Couldn't reach the app. Is it still running?"));
    if (!o.songs.length) return box.replaceChildren(el("p", { class: "empty" }, "Nothing fetched yet. The songs you get here show up in this list, with what became of each."));
    const row = (x) => { const bare = x.link && x.name === x.link; return el("li", { class: `got-${x.state}` }, // (bare: a link that couldn't be fetched goes by its link)
      x.id ? el("button", { class: "bring-name open-song", type: "button", onclick: () => openDrawer(x.id) }, x.name)
        : bare ? el("a", { class: "bring-name", href: x.link, target: "_blank", rel: "noreferrer noopener" }, x.name) : el("span", { class: "bring-name" }, x.name),
      el("span", { class: "sub" }, `${x.kind === "link" ? "from a link" : x.playlist ? `from ${x.playlist}` : "from Spotify"}, ${dayWords(x.at)}`),
      x.link && !bare ? el("a", { class: "fact-link bring-link", href: x.link, target: "_blank", rel: "noreferrer noopener" }, x.kind === "link" ? "Its link" : "Its upload") : null,
      el("span", { class: "bring-said" }, x.said)); };
    const first = o.songs.slice(0, 15), rest = o.songs.slice(15);
    box.replaceChildren(el("section", { class: "card get-lately" },
      el("ul", { class: "bring-list" }, first.map(row)),
      rest.length ? el("details", { class: "twin" }, el("summary", {}, `Show ${plural(rest.length, "more song")}`), el("ul", { class: "bring-list" }, rest.map(row))) : null,
      o.total > o.songs.length ? el("p", { class: "note" }, `And ${plural(o.total - o.songs.length, "earlier song")}.`) : null));
  });
  return box;
}

/* ---------- curate: what the app does with no AI ---------- */
let curateTimer = null;
const freshSongs = () => S.songs.filter(isFresh).length;
const answersToRun = () => Object.entries(S.decisions).filter(([k, d]) => k.startsWith("waiting:inbox/") && /\.(mp3|flac|m4a)$/i.test(k) && S.songs.some((s) => `waiting:${s.key}` === k && !s.done) && (d.action === "pick" || d.action === "game" || (d.action === "identify" && /\s[-–—]\s/.test(d.note || "")))).length;
function answersWaiting() { // what's been answered and not carried out yet, by who can do it
  const out = { genres: 0, drops: 0, wrong: 0, research: 0 }, songs = new Map(S.songs.map((s) => [s.key, s]));
  for (const [k, d] of Object.entries(S.decisions)) {
    const song = songs.get(k.slice(k.indexOf(":") + 1));
    if (!song || song.done) continue;
    if (d.action === "genre") { if (song.area === "library") out.genres++; else out.research++; }
    else if (d.action === "drop") out.drops++;
    else if (d.action === "wrong") { if (song.area === "library") out.wrong++; }
    else if (["better", "cover", "flag", "recheck"].includes(d.action)) out.research++;
    else if ((d.action === "identify" || d.action === "pick") && !(k.startsWith("waiting:inbox/") && (d.action === "pick" || /\s[-–—]\s/.test(d.note || "")))) out.research++;
  }
  return out;
}
function lastRunWords(r) {
  const did = [r.added || !(r.changed || r.aside || r.back) ? `Added ${plural(r.added, "song")}${r.waiting ? `, ${fmt(r.waiting)} waiting for you` : ""}` : "", r.back ? `Took ${plural(r.back, "song")} out of your library to look at again` : "", r.changed ? `Changed ${plural(r.changed, "genre")}` : "", r.aside ? `Set ${fmt(r.aside)} aside` : ""].filter(Boolean).join(". "), left = r.not_done || [];
  return `${r.stopped ? "Stopped early. " : ""}${did}.${r.strong ? ` ${fmt(r.strong)} of those ${r.strong === 1 ? "has" : "have"} a strong audio match for you to confirm.` : ""}${left.length ? ` ${plural(left.length, "answer")} couldn't be carried out. ${left[0]}` : ""}${r.said ? ` ${r.said}` : ""}`;
}
let curateAside = false; // the songs marked not worth keeping only leave if you tick the box
const curateBars = new WeakMap(); // the bar of the run in each box, for as long as the run lasts
function paintCurate(box) {
  const c = S.meta.curate || {}, fresh = freshSongs(), answers = answersToRun(), w = answersWaiting(), records = c.styles_missing || 0, aside = curateAside ? w.drops : 0, lookups = fresh + answers + records, here = w.genres + w.wrong + aside, todo = lookups + here;
  if (c.running) {
    let bar = curateBars.get(box);
    if (!bar) { bar = runBar("/api/curate/stop"); curateBars.set(box, bar); box.replaceChildren(...bar.nodes); }
    box.hidden = false;
    bar.show(c.total ? `${c.step === "Looking up" ? "Curating song" : `${c.step}:`} ${fmt(Math.min(c.done + 1, c.total))} of ${fmt(c.total)}` : c.step || "Curating", c.total ? c.name || "" : "This can take a few minutes: Discogs answers about once a second.", c.total ? c.done / c.total : 0, c.stopping);
    return;
  }
  curateBars.delete(box);
  const last = box.dataset.always ? c.result : null, research = box.dataset.check ? w.research : 0;
  box.hidden = !todo && !w.drops && !research && !last && !c.failed;
  if (box.hidden) { box.replaceChildren(); return; }
  const words = [fresh ? plural(fresh, "new song") : "", answers ? plural(answers, "answer") : "", w.wrong ? `${fmt(w.wrong)} to take out and look at again` : "", w.genres ? plural(w.genres, "genre change") : "", aside ? `${fmt(aside)} to set aside` : "", records ? `the genres of ${plural(records, "record")}` : ""].filter(Boolean).join(", ");
  const blocked = lookups && !here && c.problem, says = [w.wrong ? `Songs you said aren't right leave your library first and wait on To check again${c.problem ? "" : ", looked up afresh"}.` : "", fresh + answers ? "Looks each song up on Discogs and adds the ones it's sure of. The rest wait for you on To check." : "", w.genres || aside ? "Anything replaced or taken out is kept in the Set aside folder." : "", records && !(fresh + answers) ? "Looks up every genre Discogs lists for your records. The files keep the one they have." : ""].filter(Boolean).join(" ");
  box.replaceChildren(...[
    el("div", { class: "curate-head" },
      el("div", { class: "grow" },
        el("h2", {}, todo ? `To curate: ${words}` : "Curate"),
        el("div", { class: "note" }, blocked ? c.problem : todo ? says : w.drops || research ? "Nothing here for the button to do yet." : "Nothing new in your downloads.")),
      blocked ? (/DISCOGS_TOKEN/.test(c.problem) ? el("a", { class: "btn small", href: "https://www.discogs.com/settings/developers", target: "_blank", rel: "noreferrer noopener" }, icon("link", 14), "Get a token") : null)
        : todo ? el("button", { class: "btn primary", type: "button", onclick: startCurate }, "Curate") : null),
    w.drops ? el("label", { class: "filter-check curate-aside" }, el("input", { type: "checkbox", checked: curateAside, onchange: (e) => { curateAside = e.target.checked; repaintCurate(); } }), `Also move the ${plural(w.drops, "song")} marked not worth keeping to the Set aside folder. Nothing is deleted.`) : null,
    research ? el("p", { class: "note curate-said" }, `${plural(research, "answer")} ${research === 1 ? "needs" : "need"} some research, like finding a better copy. Ask your AI app to apply your answers.`) : null,
    c.failed ? el("p", { class: "note curate-said" }, c.failed) : null,
    last ? el("p", { class: "note curate-said" }, lastRunWords(last), last.waiting ? [" ", el("a", { href: "#/check" }, "See what's waiting")] : null,
      last.added && S.lib.some((s) => s.trust === "auto") ? [" ", el("a", { href: "#/check?kind=auto" }, "Double-check what went in")] : null) : null,
  ].filter(Boolean));
}
function curateBar(always, check) {
  if (!S.meta.curate) return null;
  const box = el("div", { class: "card curate-bar", id: "curate-bar", dataset: { always: always ? "1" : "", check: check ? "1" : "" } });
  paintCurate(box);
  return box;
}
function repaintCurate() { const box = $("#curate-bar"); if (box) paintCurate(box); }
let curateStarting = false;
async function startCurate() {
  if (curateStarting) return; // the second half of a double click on Curate
  curateStarting = true;
  try {
    const r = await post("/api/curate", { set_aside: curateAside });
    if (r.error) return toast(r.error);
    S.meta.curate = { ...S.meta.curate, running: true, step: "Starting", done: 0, total: 0, name: "", failed: "", result: null };
    repaintCurate();
    watchCurate();
  } finally { curateStarting = false; }
}
function watchCurate() {
  if (curateTimer) return;
  let missed = 0;
  const tick = async () => {
    let c = null;
    try { const r = await fetch("/api/curate", { cache: "no-store" }); if (r.ok) c = await r.json(); } catch { c = null; }
    if (!c) { curateTimer = ++missed < 20 ? setTimeout(tick, 3000) : null; return; } // no answer: it asks again for a minute before it takes the app to be gone (the next load picks it up then)
    missed = 0;
    S.meta.curate = c;
    repaintCurate();
    if (c.running) { curateTimer = setTimeout(tick, 900); return; }
    curateTimer = null;
    if (await safeLoad()) route();
    toast(c.failed || (c.result ? lastRunWords(c.result) : "Curate finished."));
  };
  curateTimer = setTimeout(tick, 400);
}

/* ---------- songs from links: pasted on Get songs, fetched with your downloader into your downloads, for Curate ---------- */
let linksTimer = null, linksHidden = ""; // the run being watched; the last run's words, once you've hidden them
const linksBars = new WeakMap(); // the bar of the run in each box, for as long as the run lasts
const linksHead = (j) => `Getting song ${fmt(Math.min(j.done + 1, j.total))} of ${fmt(j.total)}`;
function paintLinks(box) {
  const j = S.meta.links || {};
  if (j.running) {
    let bar = linksBars.get(box);
    if (!bar) { bar = runBar("/api/links/stop"); linksBars.set(box, bar); box.replaceChildren(...bar.nodes); }
    box.hidden = false;
    bar.show(linksHead(j), j.name || "Starting…", j.total ? j.done / j.total : 0, j.stopping);
    watchLinks();
    return;
  }
  linksBars.delete(box);
  const said = j.failed || j.said || "", each = j.each || [];
  box.hidden = !said || said === linksHidden;
  if (box.hidden) { box.replaceChildren(); return; }
  box.replaceChildren(
    el("div", { class: "curate-head" },
      el("div", { class: "grow" }, el("h2", {}, "Songs from links"), el("div", { class: "note" }, said)),
      el("button", { class: "linkish", type: "button", onclick: () => { linksHidden = said; paintLinks(box); } }, "Hide")),
    each.length ? el("details", { class: "twin links-each", open: each.some((e) => e.state === "failed" || e.state === "left") }, el("summary", {}, "What became of each link"),
      el("ul", { class: "bring-list" }, each.map((e) => el("li", { class: `links-${e.state}` },
        el("span", { class: "bring-name" }, e.name || e.link),
        el("a", { class: "fact-link bring-link", href: e.link, target: "_blank", rel: "noreferrer noopener" }, "Its link"),
        e.said ? el("span", { class: "bring-said" }, e.said) : null)))) : null);
}
function linksBar() {
  if (!S.meta.links) return null;
  const box = el("div", { class: "card curate-bar links-bar", id: "links-bar" });
  paintLinks(box);
  return box;
}
function repaintLinks() { const box = $("#links-bar"); if (box) paintLinks(box); }
function watchLinks() {
  if (linksTimer) return;
  let missed = 0;
  const tick = async () => {
    const j = await fetch("/api/links", { cache: "no-store" }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
    if (!j) { linksTimer = ++missed < 20 ? setTimeout(tick, 3000) : null; return; } // no answer: it asks again for a minute before it takes the app to be gone
    missed = 0;
    S.meta.links = j;
    repaintLinks();
    if (j.running) { linksTimer = setTimeout(tick, 1500); return; }
    linksTimer = null;
    toast(j.failed || j.said || "Done.");
    if (await safeLoad()) route(); // the songs fetched are new downloads, for Curate
  };
  linksTimer = setTimeout(tick, 800);
}

/* ---------- progress ---------- */
const WHY_WAITING = [ // the reasons Curate and the lookup give, in the groups the chart shows
  [/\bdamaged\b/i, "Damaged file"], [/wasn't looked up/i, "Mixes, nightcore and the like"], [/longer|shorter/i, "Length doesn't match"], [/file says|only lists/i, "Mix name doesn't match"],
  [/versions on the record/i, "Several versions"], [/but not this track/i, "Artist found, not this song"], [/not found on discogs/i, "Not on Discogs"],
  [/already in your library/i, "Already in your library"], [/only mp3/i, "File type not supported"], [/discogs (couldn't|answered)/i, "Couldn't reach Discogs"],
];
const STATES = [[/^ok$/, "Written", "tick", "good-i"], [/^removed/, "Removed", "dash", "mute-i"], [/^check/, "Needs a look", "warn", "warn-i"], [/^skipped/, "Skipped", "dash", "mute-i"], [/^error/, "Failed", "x", "bad-i"]];
function stateTag(status) {
  const hit = STATES.find(([re]) => re.test(status)) || [null, status, "dash", "mute-i"];
  return el("span", { class: "state", title: status }, icon(hit[2], 14, hit[3]), hit[1]);
}
function whenLabel(t, unit, short) {
  const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const [date, hour] = t.split("T"), [y, m, d] = date.split("-");
  if (unit === "hour") return short ? `${hour}:00` : `${months[+m - 1]} ${+d}, ${hour}:00`;
  if (unit === "month") return `${months[+m - 1]} ${y}`;
  return `${months[+m - 1]} ${+d}`;
}
function pageProgress() {
  const lib = S.lib, inbox = S.songs.filter((s) => s.area === "inbox" && !s.done), review = S.songs.filter((s) => s.area === "review"), P_ = S.progress;
  const count = (t) => lib.filter((s) => s.trust === t).length, left = needsYou(), verified = count("verified");
  const kpi = (label, value, sub, href) => el(href ? "a" : "div", { class: "kpi", href }, el("div", { class: "label" }, label), el("div", { class: "value" }, counter(value)), el("div", { class: "sub" }, sub));
  const fresh = freshSongs(), sure = lib.length ? Math.round((verified / lib.length) * 100) : 0;
  const page = el("div", { class: "progress-page" }, el("div", { class: "page-head" }, el("h1", {}, "Progress")), curateBar(true),
    el("div", { class: "progress-top" },
      el("a", { class: "card gauge", href: "#/songs", "aria-label": `${sure}% of your library is verified` },
        el("div", { class: "gauge-ring", style: `--v:${sure}` }, el("div", { class: "gauge-glass" }, counter(sure, 2), el("span", { class: "gauge-unit" }, "%"))),
        el("div", { class: "gauge-label" }, lib.length ? `${fmt(verified)} of ${plural(lib.length, "song")} verified` : "Nothing in the library yet")),
      el("div", { class: "kpis" },
        kpi("In your library", lib.length, lib.length ? `${sure}% verified${count("auto") ? `, ${fmt(count("auto"))} auto-matched` : ""}` : "", "#/songs"),
        kpi("Waiting in the inbox", inbox.length, !inbox.length ? "nothing new" : fresh ? `${fmt(fresh)} not looked at yet` : "all looked at"),
        kpi("Not in the library yet", review.length, "couldn't be verified", "#/songs?area=review"),
        kpi("Left to check", left, left ? "need your ears" : "all done", "#/check"))));

  const parts = Object.entries(TRUST).map(([k, t]) => ({ name: t.label, long: t.long, n: count(k), cls: t.cls })).filter((p) => p.n);
  const total = sum(parts.map((p) => p.n));
  if (total) {
    const bar = el("div", { class: "seg", role: "group", "aria-label": parts.map((p) => `${p.name}: ${p.n}`).join(", ") }, parts.map((p) => {
      const share = (p.n / total) * 100;
      const b = el("div", { class: `seg-part ${p.cls}`, tabindex: 0, "aria-label": `${p.name}: ${p.n} (${Math.round(share)}%)` }, share >= 7 ? `${Math.round(share)}%` : "");
      b.style.flexGrow = p.n; b.style.flexBasis = "0";
      hoverable(b, plural(p.n, "song"), p.name);
      return b;
    }));
    page.append(el("div", { class: "card" }, el("h2", {}, "How sure each song is"), bar,
      el("div", { class: "legend" }, parts.map((p) => el("span", { title: p.long }, el("i", { class: `swatch ${p.cls}` }), p.name))),
      twin(["How sure", "Songs", "Share"], parts.map((p) => [p.name, p.n, `${Math.round((p.n / total) * 100)}%`]))));
  }
  const draw = [], unitName = P_.unit[0] ? P_.unit[0].toUpperCase() + P_.unit.slice(1) : "";
  const over = el("div", { class: "cols" });
  if ((P_.timeline || []).length > 1) {
    const box = el("div", { class: "chart" }), perBox = el("div", { class: "chart" }), lab = (t, short) => whenLabel(t, P_.unit, short);
    over.append(el("div", { class: "card" }, el("h2", {}, "Library growth"), el("p", { class: "note" }, `Songs in the library, per ${P_.unit}.`), box,
      twin([unitName, "Added", "Total"], P_.timeline.map((p) => [lab(p.t), p.added, p.total]))),
    el("div", { class: "card" }, el("h2", {}, `Songs added per ${P_.unit}`), el("p", { class: "note" }, "When new songs went in."), perBox,
      twin([unitName, "Added"], P_.timeline.map((p) => [lab(p.t), p.added]))));
    draw.push(() => growth(box, P_.timeline, lab), () => columns(perBox, P_.timeline.map((p) => ({ x: lab(p.t), tick: lab(p.t, true), y: p.added })), { label: `Songs added per ${P_.unit}`, ticks: 90 }));
  }
  const health = el("div", { class: "cols" });
  const open = allItems().filter((it) => !isDone(it)), byKind = ORDER.map((k) => [KINDS[k].label, open.filter((it) => it.c.kind === k).length, k]).filter(([, n]) => n).sort((a, b) => b[1] - a[1]);
  if (byKind.length) {
    const kindOf = new Map(byKind.map(([label, , k]) => [label, k]));
    health.append(el("div", { class: "card" }, el("h2", {}, "What's left to check"), el("p", { class: "note" }, "Click one to go through it."),
      el("div", { class: "wide-ranks" }, ranks(byKind, (label) => `#/check?${q2({ kind: kindOf.get(label) })}`))));
  }
  const rated = lib.filter((s) => s.kbps);
  if (rated.length) {
    const qualityBox = el("div", { class: "chart" }), low = 128; // the page's line for "a better copy might exist"
    const quality = [["Under 128", 0, low], ["128 to 191", low, 192], ["192 to 255", 192, 256], ["256 to 319", 256, 320], ["320", 320, Infinity]]
      .map(([tick, from, to]) => ({ x: `${tick} kbps`, tick, y: rated.filter((s) => s.kbps >= from && s.kbps < to).length, hi: to === low }));
    health.append(el("div", { class: "card" }, el("h2", {}, "Sound quality"), el("p", { class: "note" }, "Songs by bitrate, in kbps. Highlighted: low enough that a better copy is worth looking for."), qualityBox,
      twin(["Bitrate (kbps)", "Songs"], quality.map((d) => [d.tick, d.y]))));
    draw.push(() => columns(qualityBox, quality, { label: "Songs by bitrate", ticks: 66, pick: () => { location.hash = "#/check?kind=quality"; }, only: (d) => d.hi && d.y }));
  }
  const waiting = el("div", { class: "cols" });
  if (inbox.length) {
    const why = tally(inbox.map((s) => { const c = s.checks.find((x) => x.kind === "waiting"); return c ? (WHY_WAITING.find(([re]) => re.test(c.why)) || [0, "Other reasons"])[1] : "Not looked at yet"; }));
    waiting.append(el("div", { class: "card" }, el("h2", {}, "Waiting in the inbox"),
      el("div", { class: "rows scrolled" }, inbox.sort((a, b) => fold(a.file).localeCompare(fold(b.file))).map((s) => el("div", { class: "row has-play", dataset: { song: s.id }, onclick: () => openDrawer(s.id) },
        coverEl(s, () => playQueue([s.id], 0, "Inbox")),
        el("div", { class: "grow" }, el("div", { class: "now", title: s.file }, s.file), el("div", { class: "was" }, s.checks.length ? s.checks[0].why : s.where)),
        el("span", { class: "time" }, clock(s.secs)))))),
    el("div", { class: "card" }, el("h2", {}, "Why they're waiting"), el("p", { class: "note" }, "Curate looks up new songs. The rest are yours to settle by ear."),
      el("div", { class: "wide-ranks" }, ranks(why, () => "#/check?kind=waiting")),
      why.some(([name]) => name !== "Not looked at yet") ? el("div", { class: "actions" }, el("a", { class: "btn small", href: "#/check?kind=waiting" }, icon("ears", 14), "Settle these on To check")) : null));
  }
  page.append(...[over, health, waiting].filter((row) => row.children.length));
  const recent = P_.recent || [];
  if (recent.length) {
    page.append(el("h2", { class: "section" }, "Latest changes"), el("div", { class: "card" }, el("div", { class: "rows" }, recent.map((r) => el("div", { class: "row" },
      el("span", { class: "when" }, r.when ? whenLabel(r.when.slice(0, 13), "hour") : ""),
      el("div", { class: "grow" }, el("div", { class: "now", title: r.now }, r.now.replace(/\.[^.]+$/, "")), r.was && r.was.replace(/\.[^.]+$/, "") !== r.now.replace(/\.[^.]+$/, "") ? el("div", { class: "was", title: r.was }, `was ${r.was.replace(/\.[^.]+$/, "")}`) : null),
      stateTag(r.status))))));
  }
  view.replaceChildren(page);
  draw.forEach((chart) => chart());
}

/* ---------- choosing folders: first run and settings ---------- */
async function post(path, body) {
  try {
    const r = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    const data = await r.json().catch(() => ({}));
    return r.ok ? data : { error: data.error || "That didn't work.", field: data.field };
  } catch {
    return { error: "Couldn't reach the app. Is it still running?" };
  }
}
const TONE_ICON = { good: "tick", warn: "warn", bad: "x" };
function folderField(o) {
  const input = el("input", { type: "text", value: o.value || "", placeholder: "Choose a folder, or paste its path", "aria-label": o.label, spellcheck: "false", autocomplete: "off" });
  const status = el("div", { class: "folder-status", role: "status" });
  const field = { input, ok: false, value: () => input.value.trim() };
  let timer, turn = 0;
  field.check = async () => {
    const mine = ++turn;
    field.ok = false;
    const r = await post("/api/settings/check", { kind: o.kind, path: input.value, library: o.library ? o.library() : "" });
    if (mine !== turn) return;
    const tone = r.error ? "bad" : r.tone;
    field.ok = !r.error && !!r.ok;
    status.className = `folder-status st-${tone}`;
    status.replaceChildren(...(TONE_ICON[tone] ? [icon(TONE_ICON[tone], 14)] : []), r.error || r.message || "");
    o.changed();
  };
  input.addEventListener("input", () => {
    field.ok = false;
    clearTimeout(timer);
    timer = setTimeout(field.check, 220);
    o.changed();
    if (o.kind === "library") o.again();
  });
  const pick = o.picker ? el("button", { class: "btn", type: "button", onclick: async () => {
    const label = pick.textContent;
    pick.disabled = true;
    pick.textContent = "Waiting for the folder window…";
    const r = await post("/api/settings/pick", { kind: o.kind, start: input.value });
    pick.disabled = false;
    pick.textContent = label;
    if (r.error) return toast(r.error);
    if (r.path) {
      input.value = r.path;
      await field.check();
      if (o.kind === "library") o.again();
    }
  } }, "Choose folder…") : null;
  const remove = o.remove ? el("button", { class: "icon-btn", type: "button", title: "Remove this folder", "aria-label": "Remove this folder", onclick: () => o.remove(field) }, icon("x", 16))
    : o.slot ? el("span", { class: "field-slot", "aria-hidden": "true" }) : null; // (slot: room where the downloads folders have their remove button, so all the Choose folder buttons line up)
  field.node = el("div", { class: "field-line" }, el("div", { class: "field-row" }, input, pick, remove), status);
  return field;
}
function folderForm(st, opts) {
  const inboxes = [], inboxBox = el("div", { class: "field-list" }), errorLine = el("p", { class: "form-error", role: "alert", hidden: true });
  let library, review = null, recheck;
  const original = JSON.stringify({ library: st.library, inbox: st.inbox, review: st.review });
  const values = () => ({ library: library.value(), inbox: inboxes.map((f) => f.value()).filter(Boolean), review: review ? review.value() : st.review });
  const saveBtn = el("button", { class: "btn primary", type: "button", disabled: true, onclick: async () => {
    saveBtn.disabled = true;
    errorLine.hidden = true;
    const r = await post("/api/settings", values());
    if (r.error) { errorLine.textContent = r.error; errorLine.hidden = false; paint(); return; }
    saveBtn.textContent = "Reading your library…";
    await opts.saved();
  } }, opts.button);
  const others = () => [...inboxes, ...(review ? [review] : [])];
  const paint = () => {
    const changed = !opts.requireChange || JSON.stringify(values()) !== original;
    saveBtn.disabled = !(library.ok && others().every((f) => f.ok) && changed);
  };
  const again = () => { clearTimeout(recheck); recheck = setTimeout(() => others().forEach((f) => f.check()), 260); };
  const shared = { picker: st.picker, library: () => library.value(), changed: paint, again, slot: (opts.downloads || "shown") !== "hidden" };
  library = folderField({ ...shared, kind: "library", label: "Your library folder", value: st.library, library: null });
  const addInbox = (value) => {
    const f = folderField({ ...shared, kind: "inbox", label: "Downloaded songs folder", value, remove: (gone) => {
      inboxes.splice(inboxes.indexOf(gone), 1);
      gone.node.remove();
      if (!inboxes.length) addInbox("");
      paint();
    } });
    inboxes.push(f);
    inboxBox.append(f.node);
    f.check();
  };
  (st.inbox.length ? st.inbox : [""]).forEach(addInbox);
  library.check();
  const section = (title, help, ...body) => el("section", { class: "field" }, el("h2", {}, title), el("p", { class: "note" }, help), body);
  const downloads = opts.downloads || "shown"; // "optional" on the first run, "hidden" in Settings while the Curator is off
  const form = el("div", {},
    section("Your library", "The folder your music is in. Your songs stay where they are, and with the Curator on, the songs it finishes go here too, sorted into genre folders.", library.node),
    downloads === "hidden" ? null : section(downloads === "optional" ? "Downloaded songs, if you like" : "Downloaded songs",
      downloads === "optional" ? "Optional, for the Curator: a folder of new downloads it can look up and file into your library. Leave it empty to just play your music."
        : "Where you put new downloads, ready to be curated. Subfolders are ignored. Originals stay here until you say they can go.", inboxBox,
      el("button", { class: "linkish add-folder", type: "button", onclick: () => addInbox("") }, "Add another folder")));
  if (opts.showReview) {
    review = folderField({ ...shared, kind: "review", label: "Songs waiting for a decision", value: st.review });
    form.append(section("Songs waiting for a decision", "Optional. Songs that couldn't be verified, kept apart from your library.", review.node));
    review.check();
  }
  form.append(el("div", { class: "form-foot" }, saveBtn, el("span", { class: "note" }, "Picking a folder doesn't move any music. It only sets where the app looks and where finished songs get written.")), errorLine);
  return form;
}
function pageSetup() {
  const st = S.setup, missing = st.reason === "missing";
  view.replaceChildren(el("div", { class: "setup-wrap" },
    el("div", { class: "setup-brand" }, logo(), "Pressling"),
    el("h1", {}, missing ? "Where did your library go?" : "Where does your music live?"),
    el("p", { class: "lead" }, missing ? `Couldn't find it at ${st.library}. If it's on a drive, plug it in and reload this page. If it moved, pick its new location.`
      : "Pick the folder your music is in. You can change it later."),
    folderForm(st, { button: missing ? "Use this folder" : "Start", requireChange: missing, showReview: !!st.review, downloads: missing ? "shown" : "optional", saved: async () => {
      if (!(await safeLoad())) return;
      if (location.hash === "#/") route(); else location.hash = "#/";
    } }),
    missing ? null : el("p", { class: "note setup-note" }, "The app keeps its own files, like play counts and playlists, in a _curation folder next to your library, so music players don't scan them.")));
}
const GUIDE = "https://github.com/Vasco-Alves/pressling#"; // the README, for what the page can't set up itself
function extrasSetting() { // the app is a music player; the Curator and Spotify are extras that can be turned off, which only hides them
  const box = el("div", { class: "card extras-setting" });
  const row = (name, title, what, needs) => {
    const input = el("input", { type: "checkbox", checked: extra(name), onchange: async () => {
      input.disabled = true;
      const r = await post("/api/settings/extras", { [name]: input.checked });
      input.disabled = false;
      if (r.error) { input.checked = !input.checked; return toast(r.error); }
      if (await safeLoad()) { route(); toast(`${title} is ${input.checked ? "on" : "off"}.`); }
    } });
    return el("label", { class: "extra-row" }, input, el("span", { class: "grow" }, el("strong", {}, title), el("span", { class: "note" }, what), needs));
  };
  const curate = S.meta.curate || {}, noToken = extra("curator") && /DISCOGS_TOKEN|Discogs token/i.test(curate.problem || "");
  box.append(el("h2", {}, "Extras"), el("p", { class: "note" }, "Pressling plays your music on its own. These add more. Turning one off only hides it: nothing is deleted."),
    row("curator", "Curator", "Looks new downloads up on Discogs, then names, tags and files them into your library, and asks you about the rest. Adds To check and Progress.",
      el("span", { class: "note extra-needs" }, noToken ? ["It needs a free Discogs token, and there isn't one yet: ", el("a", { href: "https://www.discogs.com/settings/developers", target: "_blank", rel: "noreferrer noopener" }, "get one"), ", then ", el("a", { href: `${GUIDE}your-discogs-token`, target: "_blank", rel: "noreferrer noopener" }, "save it like this"), "."] : "Needs a free Discogs token.")),
    row("spotify", "Spotify", "Checks your Spotify playlists, so the ones with your songs play here, and keeps a to-do of what to drag into Spotify by hand.",
      el("span", { class: "note extra-needs" }, (S.meta.spotify || {}).ready ? "Set up." : ["Needs a Spotify app ID in your settings file: ", el("a", { href: `${GUIDE}checking-spotify-optional`, target: "_blank", rel: "noreferrer noopener" }, "how to get one"), "."])));
  return box;
}
function playingSetting() { // how songs are played, kept on this device
  return el("div", { class: "card accent-setting" }, el("h2", {}, "Playing"),
    el("p", { class: "note" }, "A song that opens or closes with a second or more of near silence starts where its sound does, and the next one comes once it's over, with the crossfade or without. Each song is measured the first time it plays, and the file isn't changed. To check always plays the whole file."),
    el("label", { class: "filter-check vibe-note" }, el("input", { type: "checkbox", checked: skipQuiet, onchange: (e) => { skipQuiet = e.target.checked; store("curator-quiet", skipQuiet ? "on" : "off"); armedId = null; if (skipQuiet) { learnEdges(current()); learnEdges(S.byId.get(P.queue[upNext()])); } } }), "Skip a long quiet start or end"),
    el("div", { class: "actions" }, el("button", { class: "btn small", type: "button", title: "Or press ? anywhere", onclick: showKeys }, "Keyboard shortcuts"))); // at once: the next song is readied again, and with it on, this one and the next are measured
}
function behindSetting() { // how an effect shows behind the page, kept on this device
  return el("div", { class: "card accent-setting" }, el("h2", {}, "The picture behind the page"),
    el("p", { class: "note" }, "When an effect is on, how much of it shows behind Now Playing (and, with All pages on, a little less behind the other pages, as there is more to read) and how soft it is there. Full view always shows it whole and sharp, and so does a machine too slow for the blur. The same two are under Adjust on Now Playing."),
    ...behindKnobs("fx-knob vibe-note"));
}
function curatorOff() { // an old link to To check, Get songs or Progress, with the Curator off
  view.replaceChildren(el("div", {}, el("div", { class: "page-head" }, el("h1", {}, "The Curator is off")),
    el("p", { class: "empty" }, "To check, Get songs and Progress belong to the Curator. Turn it on in Settings, under Extras, to see them again."),
    el("div", { class: "actions" }, el("a", { class: "btn small", href: "#/settings" }, icon("sliders", 14), "Settings"))));
}
async function swapNow(song, row) { // Use found version, with a way to fetch it set in Settings: fetched, checked against yours, swapped in
  const r = await post("/api/better/swap", { id: song.id });
  if (r.error) return toast(r.error);
  const words = { fetching: "Fetching the better copy…", comparing: "Checking it's the same recording as yours…" }, until = Date.now() + 25 * 60 * 1000;
  const line = el("span", { class: "swap-line", role: "status" }, words.fetching);
  row.replaceChildren(line);
  while (Date.now() < until) {
    await new Promise((go) => setTimeout(go, 1500));
    const st = await fetch("/api/better/swaps", { cache: "no-store" }).then((x) => x.json()).catch(() => null).then((all) => all && all[r.key]);
    if (!st) continue;
    if (st.state === "failed") return line.replaceChildren(icon("warn", 14), " ", st.said); // nothing changed: the song stays on To check with the reason
    if (st.state === "done") {
      toast(st.said);
      if (await safeLoad()) route(); // (if it's the song that's on, it goes on with the new copy: followFile)
      return;
    }
    line.textContent = words[st.state] || "Working on it…";
  }
  line.textContent = "It's taking long. Look again later: the swap goes on by itself.";
}
function betterSetting() { // how Use found version fetches a better copy: nobody (you or your AI app swap it), your own downloader, or yt-dlp
  const box = el("div");
  fetch("/api/settings/better", { cache: "no-store" }).then((r) => (r.ok ? r.json() : null)).catch(() => null).then((b) => {
    if (!b) return;
    const choice = el("select", { "aria-label": "Fetch better copies with" }, [["", "Nobody: I or my AI app swap them"], ["command", "My own downloader"], ["ytdlp", "yt-dlp"]]
      .map(([v, t]) => el("option", { value: v, selected: b.fetch === v }, t)));
    const command = el("input", { type: "text", value: b.command || "", spellcheck: "false", "aria-label": "Your downloader's command", placeholder: '"C:\\Tools\\download.exe" "{url}" --out "{folder}"' });
    const own = el("div", { class: "better-own" }, command, el("p", { class: "note" }, "The command you'd type to download a song, with {url} where the link goes and {folder} where it saves the song."));
    const paint = () => { own.hidden = choice.value !== "command"; };
    choice.addEventListener("change", paint);
    paint();
    const save = el("button", { class: "btn small", type: "button", onclick: async () => {
      save.disabled = true;
      const r = await post("/api/settings/better", { fetch: choice.value, command: command.value });
      save.disabled = false;
      if (r.error) return toast(r.error);
      S.meta.fetch = r.fetch;
      toast("Saved.");
    } }, "Save");
    box.replaceChildren(el("div", { class: "card better-setting" }, el("h2", {}, "Better copies"),
      el("p", { class: "note" }, "When you press Use found version on To check, Pressling can fetch the better copy itself, check that it's the same recording as yours, and swap it in. Your old copy goes to the Set aside folder. Get songs, in the menu, fetches songs the same way: from links you paste, and the ones you only have on Spotify."),
      el("label", { class: "better-with" }, el("span", {}, "Fetch them with"), choice), own, save));
  });
  return box;
}
/* New downloads: while the page is open it asks once a minute whether songs arrived in your downloads that Curate hasn't looked at.
   It only tells you, with a Curate button: nothing runs until you press it. Settings, New downloads, turns it off. */
const NEW_NOTICE = "curator-new-notice";
let newSeen = "";
try { newSeen = sessionStorage.getItem("curator-new-seen") || ""; } catch { newSeen = ""; }
async function lookForDownloads() {
  if (document.hidden || !S.meta || !extra("curator") || store(NEW_NOTICE) === "off" || (S.meta.curate && S.meta.curate.running)) return;
  const d = await fetch("/api/downloads/new", { cache: "no-store" }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  const old = $("#new-downloads"), sig = d && d.count ? `${d.count}:${d.names.join("|")}` : "";
  if (!sig || sig === newSeen) return old && old.remove();
  const more = d.count > d.names.length ? `, and ${d.count - d.names.length} more` : "";
  const bar = el("div", { class: "new-downloads", id: "new-downloads", role: "status" },
    el("span", {}, `${d.count === 1 ? "A new song is" : `${d.count} new songs are`} in your downloads: ${d.names.join(", ")}${more}.`),
    el("button", { class: "btn small", type: "button", onclick: () => { bar.remove(); startCurate(); } }, "Curate"),
    el("button", { class: "linkish", type: "button", onclick: () => { newSeen = sig; try { sessionStorage.setItem("curator-new-seen", sig); } catch { /* only for this visit anyway */ } bar.remove(); } }, "Not now"));
  if (old) old.replaceWith(bar); else document.body.append(bar);
}
setInterval(lookForDownloads, 60000);
setTimeout(lookForDownloads, 5000);
document.addEventListener("visibilitychange", () => { if (!document.hidden) lookForDownloads(); });
function newDownloadsSetting() {
  const input = el("input", { type: "checkbox", checked: store(NEW_NOTICE) !== "off", onchange: () => {
    store(NEW_NOTICE, input.checked ? "on" : "off");
    if (input.checked) lookForDownloads(); else { const b = $("#new-downloads"); if (b) b.remove(); }
  } });
  return el("div", { class: "card new-setting" }, el("h2", {}, "New downloads"),
    el("label", { class: "pick" }, input, "Tell me when new songs arrive in my downloads folder"),
    el("p", { class: "note" }, "Pressling looks once a minute while it's open. It only tells you: nothing is curated until you press Curate."));
}
function compareSetting() { // only there for people who have what it needs
  const box = el("div");
  fetch("/api/settings/compare", { cache: "no-store" }).then((r) => (r.ok ? r.json() : null)).catch(() => null).then((c) => {
    if (!c || !c.available) return;
    const input = el("input", { type: "checkbox", checked: !!c.on, onchange: async () => {
      input.disabled = true;
      const r = await post("/api/settings/compare", { on: input.checked });
      input.disabled = false;
      if (r.error) { input.checked = !input.checked; toast(r.error); }
    } });
    box.replaceChildren(el("div", { class: "card compare-setting" }, el("h2", {}, "Comparing audio"),
      el("label", { class: "pick" }, input, "When Curate can't tell which version a song is, compare it with the videos on the record"),
      el("p", { class: "note" }, "It fetches the video linked on the record, compares it with your file, and deletes it straight after. It never adds a song by itself: To check tells you when it's strongly sure, and you decide.")));
  });
  return box;
}
function soundSetting() { // asking AcoustID what a song is by its sound: on unless you say no, so it's said here what goes out
  const box = el("div");
  fetch("/api/settings/sound", { cache: "no-store" }).then((r) => (r.ok ? r.json() : null)).catch(() => null).then((c) => {
    if (!c || !c.available) return;
    const input = el("input", { type: "checkbox", checked: !!c.on, onchange: async () => {
      input.disabled = true;
      const r = await post("/api/settings/sound", { on: input.checked });
      input.disabled = false;
      if (r.error) { input.checked = !input.checked; toast(r.error); }
    } });
    box.replaceChildren(el("div", { class: "card sound-setting" }, el("h2", {}, "What songs are by their sound"),
      el("label", { class: "pick" }, input, "Ask AcoustID what each song is by its sound"),
      el("p", { class: "note" }, "Curate sends AcoustID, the open database MusicBrainz Picard uses, a fingerprint of each song's first two minutes and its length: never the file or its name. What it hears is evidence for you, never a decision by itself.")));
  });
  return box;
}
async function pageSettings() {
  view.replaceChildren(el("p", { class: "loading" }, "Reading your settings…"));
  const st = await fetch("/api/settings", { cache: "no-store" }).then((r) => r.json()).catch(() => null);
  if (!location.hash.startsWith("#/settings")) return;
  if (!st) return view.replaceChildren(el("p", { class: "empty" }, "Couldn't read your settings. Is the app still running?"));
  view.replaceChildren(el("div", { class: "settings-wrap" },
    el("div", { class: "page-head" }, el("h1", {}, "Settings")),
    extrasSetting(),
    playingSetting(),
    accentSetting(),
    vibeSetting(),
    FX && !calm.matches ? behindSetting() : null,
    surprisesSetting(),
    packsSetting(),
    folderForm(st, { showReview: extra("curator"), requireChange: true, button: "Save folders", downloads: extra("curator") ? "shown" : "hidden", saved: async () => {
      if (!(await safeLoad())) return;
      toast("Folders saved.");
      if (location.hash === "#/") route(); else location.hash = "#/";
    } }),
    extra("curator") ? compareSetting() : null,
    extra("curator") ? soundSetting() : null,
    extra("curator") ? betterSetting() : null,
    extra("curator") ? newDownloadsSetting() : null,
    el("dl", { class: "facts-list about" },
      st.app_folder ? [el("dt", {}, "App files"), el("dd", {}, st.app_folder)] : null,
      el("dt", {}, "Settings file"), el("dd", {}, st.config_file))));
  trimNotes(view);
}
function trimNotes(root) { // a long explanation shows its first two lines, and More shows the rest
  root.querySelectorAll(".note").forEach((n) => {
    if (n.dataset.trimmed || n.textContent.length < 190 || n.closest("label") || n.querySelector("a, button, input, select, textarea")) return;
    n.dataset.trimmed = "1";
    n.classList.add("clamped");
    if (n.scrollHeight <= n.clientHeight + 2) return n.classList.remove("clamped"); // two lines hold it all
    const more = el("button", { class: "linkish more-link", type: "button", "aria-expanded": "false", onclick: () => {
      const shut = n.classList.toggle("clamped");
      more.textContent = shut ? "More" : "Less";
      more.setAttribute("aria-expanded", String(!shut));
    } }, "More");
    n.after(more);
  });
}

/* ---------- song drawer ---------- */
const siteOf = (link) => { // which known site a link really goes to: read from its address, not from a word somewhere in it
  let host = "";
  try { host = new URL(link).hostname; } catch { return ""; }
  return /(^|\.)discogs\.com$/.test(host) ? "discogs" : /(^|\.)musicbrainz\.org$/.test(host) ? "musicbrainz" : /(^|\.)(youtube\.com|youtu\.be)$/.test(host) ? "youtube" : "";
};
const sourceName = (link) => ({ discogs: "Open on Discogs", musicbrainz: "Open on MusicBrainz", youtube: "Open the upload" })[siteOf(link)] || "Open the source";
function findItOn(s) { // where else this very song is: a link only when Pressling knows that very page (Discogs and YouTube are searched for when it doesn't)
  const out = [], seen = new Set(), site = siteOf(s.link), shop = shopLink(s);
  const put = (label, href, ic, why = null) => { if (href && !seen.has(href)) { seen.add(href); out.push({ label, href, icon: ic, why }); } };
  if (site === "discogs") put("Discogs", s.link, "disc");
  if (shop) put(/\/sell\//.test(shop.href) ? "Buy" : "Search Discogs", shop.href, /\/sell\//.test(shop.href) ? "bag" : "search");
  if (site === "musicbrainz") put("MusicBrainz", s.link, "link");
  const video = (said) => (new RegExp(`(?:^|;\\s*)${said} (https://(?:www\\.)?youtube\\.com/watch\\?v=[\\w-]{11})`).exec(s.notes || "") || [])[1];
  const upload = site === "youtube" ? s.link : video("better copy from") || video("downloaded from"); // its upload, or the better copy swapped in (its first download is only where it came from), or the one it was downloaded from
  const query = [s.artist, s.title].filter(Boolean).join(" "); // the mix stays in: on YouTube it's what tells one version from another
  if (upload) put("YouTube", upload, "youtube");
  else if (query) put("Search YouTube", `https://www.youtube.com/results?search_query=${encodeURIComponent(query)}`, "search");
  if (s.link && !site) { let host = ""; try { host = new URL(s.link).hostname.replace(/^www\./, ""); } catch { host = ""; } put(host, s.link, "link"); } // a Bandcamp page, say
  const track = (S.meta.spotify_tracks || {})[s.id], cut = (S.meta.spotify_cuts || {})[s.id]; // cut: its length, when Spotify's track is another cut than your file
  const kind = cut ? (cut < s.secs ? "cut" : "version") : "";
  if (track) put(cut ? `Spotify (${clock(cut)} ${kind})` : "Spotify", `https://open.spotify.com/track/${track}`, "spotify",
    cut ? `Spotify's track is a ${clock(cut)} ${kind} of this song, and yours is ${clock(s.secs)}` : null);
  return out;
}
const findLinks = (label, links, row = el("div")) => { // "Find it on" and its links, quiet ones, not buttons (row: a place on the page already, to fill)
  row.className = "find-on";
  row.replaceChildren(el("span", { class: "find-on-label" }, label), ...links.map((l) => el("a", { class: "find-on-link", href: l.href, target: "_blank", rel: "noreferrer noopener", title: l.why || null }, icon(ICONS[l.icon] ? l.icon : "link", 14), l.label)));
  return row;
};
const findLine = (s) => { const links = findItOn(s); return links.length ? findLinks("Find it on", links) : null; };
const elsewhere = new Map(); // artist name → where else they are, as the app worked it out (artist_sites.py): asked for once a visit
function findThemOn(name, songs) { // under an artist's name: their Discogs page, their own sites as Discogs lists them, their Spotify page. Only that very artist, so it comes once the app has read their records
  const row = el("div");
  let asked = elsewhere.get(name);
  if (!asked) {
    asked = post("/api/artist/links", { name, ids: songs.slice(0, 400).map((s) => s.id) }).then((r) => {
      if (r.error) elsewhere.delete(name); // asked again next time
      return (r.links || []).filter((l) => l && /^https?:\/\//i.test(l.href || "") && l.label);
    });
    elsewhere.set(name, asked);
  }
  asked.then((links) => { if (links.length) findLinks("Find them on", links, row); });
  return row;
}
function shopLink(s) { // the record's own listings when Discogs knows it, otherwise a search that can find it
  const m = /discogs\.com\/(release|master)\/(\d+)/.exec(s.link || "");
  if (m) return { href: m[1] === "release" ? `https://www.discogs.com/sell/release/${m[2]}` : `https://www.discogs.com/sell/list?master_id=${m[2]}&format=Vinyl`, label: "Buy on Discogs", icon: "bag" };
  const q = [s.artist, (s.title || "").replace(/\s*[([][^)\]]*[)\]]/g, "")].filter(Boolean).join(" "); // Discogs finds nothing when "(Original Mix)" is in the search
  return q ? { href: `https://www.discogs.com/search/?q=${encodeURIComponent(q)}&type=all`, label: "Search Discogs", icon: "search" } : null;
}
const drawer = $("#drawer");
const roomy = matchMedia("(min-width: 1000px)"); // the same width as in style.css: below it the panel slides over the page, so it only opens when asked
let drawerFrom = null, drawerSong = null, overlayOpen = false, paintedSong = null, emptyAsked = false;
const panelShown = () => !S.setup && (roomy.matches ? store("curator-panel") !== "hidden" && (!!drawerSong || emptyAsked) : overlayOpen); // with nothing on the deck yet it stays out of the way, unless you open it yourself
function keepInPlace(id, change) { // the page changes width as the panel opens or closes: the song you're on stays where it was
  const row = id && document.querySelector(`[data-song="${id}"]`), top = row && row.getBoundingClientRect().top;
  change();
  if (!row) return;
  const page = $("#view"), until = performance.now() + 450; // the page glides to its new width, so hold the song still the whole way
  const hold = () => { page.scrollTop += row.getBoundingClientRect().top - top; if (row.isConnected && performance.now() < until) requestAnimationFrame(hold); };
  hold();
}
function showPanel() {
  const on = panelShown(), toggle = $("#panel-toggle");
  if (document.body.classList.contains("drawer-open") !== on) keepInPlace(drawerSong, () => document.body.classList.toggle("drawer-open", on));
  toggle.classList.toggle("active", on);
  toggle.setAttribute("aria-pressed", String(on));
  toggle.title = on ? "Hide the song panel" : "Show the song panel";
}
function setPanel(on) {
  if (roomy.matches) { store("curator-panel", on ? "shown" : "hidden"); emptyAsked = on && !drawerSong; } else overlayOpen = on;
  showPanel();
}
function closeDrawer() {
  if (!panelShown()) return;
  setPanel(false);
  if (!roomy.matches && drawerFrom && drawerFrom.isConnected) drawerFrom.focus({ preventScroll: true });
}
function openDrawer(id) { // show this song in the panel, opening the panel if it's hidden
  if (!S.byId.has(id)) return;
  if (!roomy.matches && !overlayOpen) drawerFrom = document.activeElement;
  drawerSong = id;
  paintPanel();
  setPanel(true);
  if (!roomy.matches) $("#drawer-close").focus();
}
function followPlaying() { // whatever starts playing takes over the panel, even a hidden one, so it's right when it's opened
  drawerSong = current().id;
  paintPanel();
  showPanel(); // (the first song brings the panel out, unless you've hidden it)
}
function recordSongs(s) { // the songs from this song's record that are in the library
  if (!s.album) return [];
  const k = fold(s.album).trim(), names = artistsOf(s);
  return S.lib.filter((x) => fold(x.album).trim() === k && (x.id === s.id || (s.link && x.link === s.link) || artistsOf(x).some((a) => names.includes(a)))).sort(byTitle);
}
const trackRow = (x, number, on, mixed, go, remove) => el("div", { class: `track${on ? " on" : ""}` },
  el("button", { class: "track-go", type: "button", title: songName(x), "aria-current": on ? "true" : null, onclick: go },
    el("span", { class: "track-n" }, on ? icon("play", 12) : number),
    el("span", { class: "track-name" }, (mixed ? songName(x) : x.title) || x.file),
    el("span", { class: "track-len" }, clock(x.secs))),
  remove ? el("button", { class: "track-x", type: "button", title: "Remove from the queue", "aria-label": `Remove ${x.title || x.file} from the queue`, onclick: remove }, icon("x", 13)) : null);
function queueList(s, tabbed) { // what's playing and what's coming, only on the panel of the song that's playing, and on Now Playing under Up next
  const now = current();
  if (!now || now.id !== s.id || P.queue.length < 2) return null;
  const big = P.queue.length > 60, from = big ? Math.max(0, P.i - 1) : 0, to = big ? Math.min(P.queue.length, P.i + 40) : P.queue.length; // a whole library is too long to list
  const mixed = new Set(P.queue.map((id) => (S.byId.get(id) || {}).artist)).size > 1, rows = [];
  for (let k = from; k < to; k++) {
    const x = S.byId.get(P.queue[k]);
    if (!x) continue;
    const row = trackRow(x, k + 1, k === P.i, mixed, () => { P.i = k; loadCurrent(); }, k === P.i ? null : () => removeFromQueue(k));
    row.draggable = true;
    row.dataset.at = k;
    row.prepend(el("span", { class: "track-grip", title: "Drag to move" }, icon("grip", 13)));
    rows.push(row);
  }
  const tracks = el("div", { class: "tracks" }, rows);
  sortable(tracks, ".track", (row, before) => moveInQueue(+row.dataset.at, before ? +before.dataset.at : +tracks.lastElementChild.dataset.at + 1));
  const named = P.label && P.label !== "Shuffle" ? P.label : ""; // under the Up next tab, the heading needn't say Up next again
  return [el("h3", { class: `queue-head${tabbed ? " tabbed" : ""}` }, tabbed ? [named, plural(P.queue.length, "song")].filter(Boolean).join(" · ") : `${named || "Up next"} · ${plural(P.queue.length, "song")}`,
    P.i < P.queue.length - 1 ? el("button", { class: "linkish", type: "button", onclick: clearUpcoming }, "Clear what's next") : null),
  tracks];
}
function recordList(s) { // the album this song is on, unless that's already what's playing
  const songs = recordSongs(s), now = current();
  if (songs.length < 2 || (now && now.id === s.id && P.label && fold(P.label).trim() === fold(s.album).trim())) return null;
  const ids = songs.map((x) => x.id), mixed = new Set(songs.map((x) => x.artist)).size > 1;
  return [el("h3", {}, `${s.album} · ${plural(songs.length, "song")}`),
    el("div", { class: "tracks" }, songs.slice(0, 200).map((x, i) => trackRow(x, i + 1, !!now && now.id === x.id, mixed, () => playQueue(ids, i, s.album))))];
}
const queueButtons = (ids) => [
  el("button", { class: "btn small", type: "button", onclick: () => enqueue(ids, true) }, icon("upnext", 14), "Play next"),
  el("button", { class: "btn small", type: "button", onclick: () => enqueue(ids) }, icon("listadd", 14), "Add to queue")];
const inLists = (lists, keyOf, s) => lists.filter((p) => (p.ids || []).includes(s.id)).flatMap((p, i) => [i ? ", " : "", el("a", { class: "fact-link", href: `#/songs?${q2({ playlist: keyOf(p), area: "all" })}` }, p.name)]).filter(Boolean); // the playlists a song is in, each a link to its page
function songFacts(s) { // what's known about a song: in its panel, and on Now Playing under About this song
  const genres = s.wide ? [s.genre].filter(Boolean) : [...new Set(genresOf(s))]; // the one on the file first, then the others Discogs lists for the record
  const facts = [["Album", s.album], ["Year", s.year],
    [genres.length > 1 ? "Genres" : "Genre", genres.flatMap((g, i) => [i ? ", " : "", el("a", { class: "fact-link", href: `#/songs?${q2({ genre: g })}`, title: g === s.genre ? "The genre on the file, and the folder it's in" : "Discogs lists this for the record too" }, g)])],
    ["On this album", s.wide && (s.also || []).length ? s.also.join(", ") : ""], // a compilation's genres are the whole album's, not this song's
    ["Label", s.label], ["Country", s.country], ["Length", clock(s.secs)],
    ["Quality", [(/\.(flac|m4a|aac|ogg|opus|wav)$/i.exec(s.file) || [])[1]?.toUpperCase(), s.kbps ? `${s.kbps} kbps` : ""].filter(Boolean).join(" · ")], ["Size", `${(s.bytes / 1e6).toFixed(1)} MB`],
    ["Where", s.area === "library" ? [S.meta.library, s.folder].filter(Boolean).join(" / ") : s.area === "review" ? ["Review", s.folder].filter(Boolean).join(" / ") : s.where],
    ["File", s.file], ["Added", s.added ? el("span", { title: exactTime(s.added) }, ago(s.added)) : ""], ["Played", playedWords(s)], ["Local playlists", (S.meta.own_playlists || []).length ? (x => (x.length ? x : "None"))(inLists(S.meta.own_playlists, (p) => OWN + p.id, s)) : ""], ["Spotify playlists", (S.meta.my_playlists || []).length ? (x => (x.length ? x : "None"))(inLists(S.meta.my_playlists, (p) => p.name, s)) : ""], ["Loudness", typeof s.lufs === "number" ? `${s.lufs.toFixed(1)} LUFS` : ""]];
  return el("dl", { class: "facts-list" }, facts.filter(([, v]) => v && v.length !== 0).map(([k, v]) => [el("dt", {}, k), el("dd", k === "Played" ? { dataset: { plays: s.id } } : {}, k === "Album" ? el("a", { class: "fact-link", href: albumHref(s) }, v) : k === "Label" ? el("a", { class: "fact-link", href: `#/songs?${q2({ label: v })}` }, v) : v)]));
}
function paintPanel() {
  paintNowQueue();
  const s = drawerSong && S.byId.get(drawerSong), now = current();
  const close = el("button", { class: "icon-btn drawer-close", type: "button", "aria-label": "Hide the panel", title: "Hide the panel", onclick: closeDrawer, id: "drawer-close" }, icon("x", 18));
  if (!s) {
    drawer.classList.remove("fresh");
    drawer.replaceChildren(close, el("div", { class: "panel-empty" }, emptyDeck()));
    return;
  }
  const isNow = now && now.id === s.id;
  const flagBox = el("div");
  const paint = () => {
    const flag = S.decisions[`flag:${s.key}`];
    flagBox.replaceChildren(flag ? el("div", { class: "decided" }, icon("flag", 15), el("span", {}, flag.note ? `Flagged: ${flag.note}` : "Flagged for another look"),
      el("button", { class: "linkish", type: "button", onclick: async () => { if (await decide(s, "flag", null)) { s.checks = s.checks.filter((c) => c.kind !== "flag"); badge(); paint(); } } }, "Undo"))
      : el("button", { class: "linkish", type: "button", onclick: () => {
        const input = el("input", { type: "text", placeholder: "What's wrong with it?", "aria-label": "What's wrong with it?" });
        const save = async () => { const note = input.value.trim(); if (await decide(s, "flag", "flag", { note })) { s.checks = [...s.checks.filter((c) => c.kind !== "flag"), { kind: "flag", why: note || "Flagged by you" }]; badge(); paint(); } };
        input.addEventListener("keydown", (e) => { if (e.key === "Enter") save(); });
        flagBox.replaceChildren(el("div", { class: "inline-form" }, input, el("button", { class: "btn small", type: "button", onclick: save }, "Flag it")));
        input.focus();
      } }, "Something wrong with this one?"));
  };
  paint();
  const checks = s.checks.filter((c) => c.kind !== "flag" && !answeredLongAgo(S.decisions[`${c.kind}:${s.key}`]));
  drawer.replaceChildren();
  fill(drawer, {}, [
    close,
    isNow ? el("div", { class: "panel-tag" }, "Now playing") : now ? el("button", { class: "linkish panel-tag", type: "button", onclick: () => openDrawer(now.id) }, "Back to what's playing") : null,
    el("div", { class: `${sleeveClass(mediumOf(s))}${isNow ? " now" : ""}` }, disc(isNow ? s : null, mediumOf(s)), hinge(mediumOf(s)), stuck(coverEl(s), [s])), el("h2", {}, s.title), el("div", { class: "by" }, artistLinks(s)),
    el("div", { class: "actions" },
      isNow ? null : el("button", { class: "btn primary small", type: "button", onclick: () => (S.list.includes(s.id) ? playFrom(s.id) : playQueue([s.id], 0, "")) }, icon("play", 14), "Play"),
      isNow ? null : queueButtons([s.id]),
      favButton(s), listButton([s.id], songName(s) || s.file), radioButton(s)),
    findLine(s),
    queueList(s), earlierQueues(s), recordList(s), songFacts(s),
    s.area === "library" && extra("curator") ? [el("h3", {}, "How sure"), howSure(s)] : null,
    s.was && s.was !== s.file && extra("curator") ? [el("h3", {}, "Your file was called"), el("div", { class: "box" }, s.was)] : null,
    checks.length ? [el("h3", {}, "To check"), checks.map((c) => el("div", { class: "box" }, el("strong", {}, KINDS[c.kind].label), el("div", { class: "item-why" }, c.why), doubleLines(s, c, true), alreadyIn(c), recordLine(c), gameLine(c), audioLine(c), soundLine(c), spotifyLine(c), betterLine(c),
      controls(s, c, (advance) => { if (advance && S.listen && current() && current().id === s.id && !checks.some((o) => o !== c && !answerOf(`${o.kind}:${s.key}`))) step(1); })))] : null, // on to the next song only once this one's last question here has its answer
    extra("curator") ? el("div", { class: "hintbar" }, flagBox) : null]); // a flag is something for the Curator to look at again
  drawer.classList.toggle("fresh", paintedSong !== drawerSong); // only a new song arrives with motion, not a repaint of the same one
  if (paintedSong !== drawerSong) { drawer.scrollTop = 0; paintedSong = drawerSong; }
  const playingRow = drawer.querySelector(".track.on");
  if (playingRow) playingRow.parentElement.scrollTop = playingRow.offsetTop - playingRow.parentElement.clientHeight / 3; // keep it in view on a long list
}

/* ---------- now playing: the whole window for what's on ---------- */
let beforeNow = "#/", openNext = ""; // openNext is a song for the panel once the page has changed: route() decides about the panel, so it has to be told
const onNowPage = () => location.hash.replace(/^#\/?/, "").split("?")[0] === "now";
function openNow() { if (!onNowPage()) { beforeNow = location.hash || "#/"; location.hash = "#/now"; } }
const closeNow = () => { location.hash = beforeNow; };
/* Now Playing's side: what's coming up, or more about the song, or nothing at all so the record has the page. Remembered in the browser. */
function paintNowQueue() { // on its own, so changing the queue doesn't pull the record back into its sleeve
  const box = $("#now-queue"), s = current();
  if (!box) return;
  const hidden = store("curator-now-hidden") === "1", about = store("curator-now-side") === "about", page = box.closest(".now-page");
  if (page) page.classList.toggle("side-off", hidden);
  const set = (key, value) => { store(key, value); paintNowQueue(); };
  if (hidden) return box.replaceChildren(el("button", { class: "btn small now-side-show", type: "button", title: "Show Up next and About this song again", onclick: () => set("curator-now-hidden", "") }, icon(about ? "tag" : "upnext", 14), about ? "About this song" : "Up next"));
  const tab = (on, label, value) => el("button", { class: `pill${on ? " on" : ""}`, type: "button", "aria-pressed": String(on), onclick: () => set("curator-now-side", value) }, label);
  const body = !s ? [] : about ? el("div", { class: "now-about-song" }, songFacts(s), s.area === "library" && extra("curator") ? el("div", { class: "now-sure" }, trustTag(s), el("span", { class: "note" }, (TRUST[s.trust] || TRUST.unknown).long)) : null, recordList(s))
    : [earlierQueues(s), queueList(s, true) || el("p", { class: "note" }, "Nothing after this song.")].flat(); // the queues before this one above it, as the list below fills the rest. (The queue is a heading and its list)
  box.replaceChildren(el("div", { class: "now-side-head" }, el("div", { class: "pills now-side-tabs", role: "group", "aria-label": "Show" }, tab(!about, "Up next", ""), tab(about, "About this song", "about")),
    el("button", { class: "icon-btn now-side-hide", type: "button", title: "Hide this side", "aria-label": "Hide this side", onclick: () => set("curator-now-hidden", "1") }, icon("x", 16))), ...[body].flat().filter(Boolean));
  const on = box.querySelector(".track.on");
  if (on && !about) on.parentElement.scrollTop = on.offsetTop - on.parentElement.offsetTop - 8;
}
const narrowNow = matchMedia("(max-width: 460px)");
narrowNow.addEventListener("change", () => { if (onNowPage() && current()) pageNow(); }); // (the buttons are decided as the page is drawn: a window that crosses the line gets them again)
function pageNow() {
  closeMenu(); // (a More menu of the song before goes with it)
  const s = current(), close = el("button", { class: "icon-btn now-close", type: "button", title: "Close (Esc)", "aria-label": "Close Now Playing", onclick: closeNow }, icon("chevron", 22));
  if (!s) return view.replaceChildren(el("div", { class: "now-page now-nothing" }, close, emptyDeck()));
  const songs = (o) => `#/songs?${q2(o)}`, dot = () => el("span", { class: "now-dot" }, "·");
  const place = el("input", { type: "range", min: 0, max: 1000, value: 0, "aria-label": "Position in the song" });
  wireSeek(place);
  const aboutLinks = () => [s.album ? el("a", { href: albumHref(s) }, s.album) : null, s.year ? el("a", { href: songs({ from: s.year, to: s.year }) }, s.year) : null, s.genre ? el("a", { href: songs({ genre: s.genre }) }, s.genre) : null, s.label ? el("a", { href: songs({ label: s.label }) }, s.label) : null].filter(Boolean), about = aboutLinks();
  const fullAbout = aboutLinks(); // the same again for Full view, which shows it under the artist with the buttons, while the mouse moves
  view.replaceChildren(el("div", { class: "now-page" }, close, fxBarShown(), el("div", { class: "fx-title" }, el("strong", {}, s.title || s.file), el("span", {}, s.artist),
    fullAbout.length ? el("div", { class: "fx-about" }, fullAbout.flatMap((a, i) => (i ? [dot(), a] : [a]))) : null,
    el("div", { class: "actions fx-actions" }, favButton(s), listButton([s.id], songName(s) || s.file))),
    el("div", { class: "now-stage" },
      mediumOf(s) === "cd" ? el("div", { class: "sleeve cd now" }, fill(disc(s, "cd"), {}, [laser()]), hinge("cd"), stuck(coverEl(s), [s])) // no tonearm on a CD: a laser reads it
        : mediumOf(s) === "tape" ? el("div", { class: "sleeve tape now" }, disc(s, "tape"), hinge("tape"), stuck(coverEl(s), [s])) // a cassette's reels show how far in it is
        : mediumOf(s) === "file" ? el("div", { class: "sleeve file now" }, stuck(coverEl(s), [s])) // a download is only its cover
        : el("div", { class: "sleeve now" }, tonearm(), disc(s), stuck(coverEl(s), [s])),
      el("div", { class: "now-info" },
        el("div", { class: "eyebrow" }, P.label && P.label !== "Shuffle" ? P.label : "Now playing"),
        el("h1", {}, s.title || s.file),
        el("div", { class: "by" }, artistLinks(s)),
        el("div", { class: "now-about" }, about.flatMap((a, i) => (i ? [dot(), a] : [a]))),
        el("div", { class: "actions" }, favButton(s), listButton([s.id], songName(s) || s.file), radioButton(s, "now-radio"), moreButton([["Song details", "tag", () => { openNext = s.id; closeNow(); }], // the main ones in one row, the rest under More
          narrowNow.matches ? ["Start radio", "radio", () => startRadio(s)] : null, // (on a phone Start radio goes there too: style.css hides its button)
s.link ? [sourceName(s.link), "link", () => window.open(s.link, "_blank", "noopener,noreferrer")] : null]))),
      el("div", { class: "wave-box wave-big", dataset: { bars: 300 } }, waveShape("wave-rest"), waveShape("wave-done"), place)),
    el("div", { class: "now-queue", id: "now-queue" })));
  paintNowQueue();
  showPlace(audio.duration ? audio.currentTime / audio.duration : 0);
  paintWave();
  syncFx();
  moveArm();
}
/* The tonearm: parked at the side, on the record while there's music, and working its way in towards the label as the song goes on. */
const ARM_PARKED = -3, ARM_START = 13, ARM_END = 29; // degrees
function tonearm() {
  const tube = "M16 6V56Q16 61 14 65";
  return svg("svg", { class: "tonearm", viewBox: "0 0 34 78", "aria-hidden": "true" },
    svg("g", { class: "arm" }, svg("path", { class: "arm-hit", d: "M16 6V56Q16 61 13 74", onclick: (e) => { e.stopPropagation(); togglePlay(); } }, svg("title", {}, "Lift the needle")), svg("rect", { class: "arm-weight", x: 13, y: 0, width: 6, height: 8, rx: 1.4 }), svg("path", { class: "arm-shade", d: tube }), svg("path", { class: "arm-tube", d: tube }), svg("rect", { class: "arm-head", x: 10.2, y: 64, width: 5.6, height: 10.5, rx: 1, transform: "rotate(14 13 69)" })),
    svg("circle", { class: "arm-base", cx: 16, cy: 12, r: 7.5 }), svg("circle", { class: "arm-cap", cx: 16, cy: 12, r: 3.6 }), svg("ellipse", { class: "arm-gleam", cx: 16, cy: 10.5, rx: 2.3, ry: 1.25 }));
}
function moveArm() {
  const reach = audio.duration ? audio.currentTime / audio.duration : 0;
  document.querySelectorAll(".sleeve.now .cassette").forEach((tape) => { // the tape winds from the left reel onto the right as the song goes
    const left = tape.querySelector(".tape-pack.left"), right = tape.querySelector(".tape-pack.right"), full = 10, empty = 5.2;
    left.setAttribute("r", (full - (full - empty) * reach).toFixed(2));
    right.setAttribute("r", (empty + (full - empty) * reach).toFixed(2));
  });
  const pickup = $(".now-stage .laser");
  if (pickup) { // a CD: the laser goes from the hub to the edge, and is lit while it's reading
    if (!pickup.dataset.reach || Math.abs(reach - +pickup.dataset.reach) >= 0.002) { pickup.dataset.reach = reach; pickup.style.setProperty("--reach", reach.toFixed(3)); }
    return;
  }
  const arm = $(".now-stage .tonearm");
  if (!arm) return;
  const angle = audio.paused || !audio.duration ? ARM_PARKED : ARM_START + (ARM_END - ARM_START) * (audio.currentTime / audio.duration);
  if (arm.dataset.angle && Math.abs(angle - +arm.dataset.angle) < 0.25) return; // it creeps in small steps, so it isn't always moving
  arm.dataset.angle = angle;
  arm.style.setProperty("--arm", `${angle.toFixed(2)}deg`);
}
function emptyDeck() { // nothing loaded yet: a turntable at rest, and one way to get going
  return [el("div", { class: "sleeve now bare" }, tonearm(), disc()), el("p", { class: "empty-line" }, "Nothing on the deck yet"), el("p", { class: "note" }, "Play a song, or click one, to see it here."),
    S.lib.length ? el("button", { class: "btn primary", type: "button", onclick: () => playQueue(shuffled(S.lib).map((x) => x.id), 0, "Shuffle") }, icon("shuffle", 16), "Play something") : null, earlierQueues(null, true)];
}

/* ---------- the color of the buttons: the usual green, one you pick, or the one on the record that's playing ---------- */
const ACCENTS = [["#4fe0a8", "Mint"], ["#4cc9f0", "Sky"], ["#7b8cff", "Indigo"], ["#c58bff", "Violet"], ["#ff7ac6", "Pink"], ["#ff6b5e", "Coral"], ["#ffb13d", "Amber"]];
let coverAccent = null;
function useAccent(rgb) { // one color, made safe for the theme: light enough on dark, dark enough on light
  const root = document.documentElement.style, light = document.documentElement.dataset.theme === "light";
  if (!rgb) return ["--accent", "--accent-ink", "--accent-soft", "--accent-glow", "--mark", "--readout"].forEach((n) => root.removeProperty(n));
  const [r, g, b] = rgb.map((x) => x / 255), top = Math.max(r, g, b), low = Math.min(r, g, b), span = top - low;
  const hue = span ? (((top === r ? (g - b) / span : top === g ? 2 + (b - r) / span : 4 + (r - g) / span) * 60) + 360) % 360 : 0, sat = span ? Math.min(95, Math.max(55, Math.round((span / (1 - Math.abs(top + low - 1) || 1)) * 100))) : 0;
  const shade = Math.round(((top + low) / 2) * 100), level = light ? Math.min(34, Math.max(24, shade)) : Math.min(78, Math.max(58, shade)); // as near the color you chose as the theme allows
  const tone = (l, a = 1) => `hsl(${Math.round(hue)} ${sat}% ${l}% / ${a})`;
  [["--accent", tone(level)], ["--accent-ink", light ? "#ffffff" : "#14160a"], ["--accent-soft", tone(level, 0.12)], ["--accent-glow", tone(level, 0.26)], ["--mark", tone(light ? 34 : 48)], ["--readout", tone(light ? 24 : 66)]].forEach(([n, v]) => root.setProperty(n, v));
}
const fromHex = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
let acidFor = ""; // set by typing the word: the song it lasts for, or "next" if nothing was playing
function paintAccent() {
  if (acidFor) return useAccent([245, 230, 40]);
  const pick = store("curator-accent") || "";
  useAccent(pick === "cover" ? coverAccent : /^#[0-9a-f]{6}$/i.test(pick) ? fromHex(pick) : null);
}
function accentSetting() {
  const box = el("div", { class: "card accent-setting" });
  const choose = (pick) => { store("curator-accent", pick); paintAccent(); paint(); };
  function paint() {
    const pick = store("curator-accent") || "", custom = pick.startsWith("#") && !ACCENTS.some(([hex]) => hex === pick) ? pick : "";
    const swatch = (hex, name, value) => el("button", { class: `swatch${pick === value ? " on" : ""}`, type: "button", title: name, "aria-label": name, "aria-pressed": String(pick === value), style: `background:${hex}`, onclick: () => choose(value) });
    box.replaceChildren(el("h2", {}, "Color"), el("p", { class: "note" }, "For the buttons and everything else that's green."),
      el("div", { class: "swatches", role: "group", "aria-label": "Color" }, swatch("#d4f03c", "The usual green", ""), ACCENTS.map(([hex, name]) => swatch(hex, name, hex)),
        el("label", { class: `swatch-any${custom ? " on" : ""}`, title: "Any color you like" }, el("input", { type: "color", value: custom || "#d4f03c", "aria-label": "Any color you like", oninput: (e) => { store("curator-accent", e.target.value); paintAccent(); }, onchange: () => paint() }), "Any color"),
        el("button", { class: `chip${pick === "cover" ? " on" : ""}`, type: "button", "aria-pressed": String(pick === "cover"), title: "Takes the strongest color of the record that's playing. A grey or black cover keeps the usual green", onclick: () => choose("cover") }, "From the song's cover")));
  }
  paint();
  return box;
}

/* ---------- effects: pictures from the sound on Now Playing, drawn by effects.js ---------- */
const FX = window.Effects || null, fxStyles = FX ? FX.styles : {}, familyOf = (name) => Object.keys(fxStyles).find((k) => fxStyles[k].some(([style]) => style === name)) || "", firstStyle = (family) => ((fxStyles[family] || [])[0] || [""])[0]; // each effect is one choice with several styles
/* Recipes: effects written as data (see effects.js). The ones you make or bring in are kept in this browser, and come back as styles of Recipes when the app starts. */
let myRecipes = {};
try { myRecipes = JSON.parse(store("curator-recipes") || "{}") || {}; } catch { myRecipes = {}; }
if (FX) for (const [key, raw] of Object.entries(myRecipes)) if (FX.recipes.keep(key, raw) && !FX.recipes.raw(key)) delete myRecipes[key]; // one that can't be read at all is left out
const saveRecipes = () => store("curator-recipes", JSON.stringify(myRecipes));
let fxName = familyOf(store("curator-fx")) ? store("curator-fx") : "", fxEverywhere = store("curator-fx-all") === "1", fxFull = false, fxIdle = 0, fxMorph = store("curator-fx-morph") === "1";
let fxKeep = store("curator-full-keep") === "1"; // in full view the controls stay on screen when the mouse rests
const shareKept = (key, fallback) => { const v = parseFloat(store(key)); return Number.isFinite(v) ? Math.min(1, Math.max(0, v)) : fallback; }; // a share from 0 to 1 kept on this device, or what it is when nothing was kept
let fxShow = shareKept("curator-fx-show", 0.5), fxBlur = shareKept("curator-fx-blur", 0); // the picture behind the page, for every effect: how much of it shows on Now Playing (behind the other pages three fifths of that) and how soft it is there. Full view always shows it whole and sharp
const FX_BLUR_MOST = 20; // the softest it gets, in dots of the screen
function paintBehind() { // puts both on the picture: its strength through style.css, its softness through the picture's own filter (with its Brightness). Full view shows it sharp, and so does a slow machine, where a blur over the whole window would cost too much
  document.documentElement.style.setProperty("--fx-show", fxShow.toFixed(2));
  if (FX) FX.soft(fxFull || document.body.classList.contains("gentle") ? 0 : Math.round(fxBlur * FX_BLUR_MOST * 10) / 10);
}
function behindKnobs(cls) { // its two sliders, the same in Adjust and in Settings
  const knob = (label, value, words, set) => {
    const shown = el("span", { class: "fx-value" }, words(value));
    return el("label", { class: cls }, el("span", {}, label), el("input", { type: "range", min: 0, max: 1, step: 0.05, value, oninput: (e) => { const v = +e.target.value; set(v); shown.textContent = words(v); paintBehind(); } }), shown);
  };
  return [
    knob("How much it shows", fxShow, (v) => `${Math.round(v * 100)}%`, (v) => { fxShow = v; store("curator-fx-show", String(v)); }),
    knob("Blur", fxBlur, (v) => (v < 0.001 ? "None" : `${Math.round(v * 100)}%`), (v) => { fxBlur = v; store("curator-fx-blur", String(v)); }),
  ];
}
const fxShowing = () => !!FX && !!fxName && !calm.matches && (fxEverywhere || onNowPage());
/* Sliders for the effect showing. 100% is how it was designed, each style remembers its own, and only what's been moved is saved. */
let fxTuning = {}, fxAdjusting = false;
try { fxTuning = JSON.parse(store("curator-fx-tuning") || "{}") || {}; } catch { fxTuning = {}; }
/* The settings every effect shares, kept as curator-effects: On the beat, Color tricks, Company and Dreamy lights. What each may be is in packs.js (Packs.EFFECTS), so a pack and
   this browser keep them alike. effects.js is still handed one flat list of sliders (tuningNow below), so it needs no change for any of this.
   Their ten sliders each have one value for every effect, which starts as designed. An effect that had one of them set before keeps its own (beside the shared settings, in
   the group's list for that slider: beat.own, beat.shine, beat.hear, tricks.play, tricks.hold, tricks.force, company.visit, company.sing, company.crowd and lights.glow), so the
   carry-over never draws any effect with other values than it had: a slider set higher, or lower, than an effect had was measured making some effects flash more often.
   "Back to default" in Adjust lets the effect follow the one for every effect. The old values also stay in curator-fx-tuning, unused here, where an older copy of the app reads them.
   An effect's own values are never lost on the way: a pack without own sliders leaves them here, and if curator-effects can no longer be read they are carried again from there. */
const FX_SHARED = { punch: ["beat", "punch", "own"], spark: ["beat", "spark", "shine"], sounds: ["beat", "sounds", "hear"], tricks: ["tricks", "often", "play"], stay: ["tricks", "long", "hold"], bold: ["tricks", "strong", "force"], dream: ["lights", "dream", "glow"], folk: ["company", "folk", "visit"], acid: ["company", "acid", "sing"], band: ["company", "band", "crowd"] }; // each shared slider of effects.js, where it is kept now, and where each effect's own value of it is kept
const QUICK_USUAL = 0; // Quick colors for anyone who has not moved their slider: none until they have passed the light counts, then 1 ("Sometimes"). Kept as null until moved, so this reaches them
const plainObject = (v) => !!v && typeof v === "object" && !Array.isArray(v);
const hadShared = (tuning) => Object.values(plainObject(tuning) ? tuning : {}).some((knobs) => plainObject(knobs) && Object.keys(knobs).some((key) => FX_SHARED[key])); // was one of the ten ever set on an effect
const ownOnly = (tuning) => Object.fromEntries(Object.entries(plainObject(tuning) ? tuning : {}).map(([style, knobs]) => [style, plainObject(knobs) ? Object.fromEntries(Object.entries(knobs).filter(([key]) => !FX_SHARED[key])) : knobs]).filter(([, knobs]) => !plainObject(knobs) || Object.keys(knobs).length)); // each effect's own sliders without the shared ones (an effect left with none is left out)
function tuningFor(shared, own, style = "") { // what the picture is handed for a style: its own sliders, then the shared ones as they act now. A group switched off gives 0, and each kind of company is How often times its own share
  const { beat, tricks, company, lights } = shared, out = {};
  const mine = (key) => { const [group, field, apart] = FX_SHARED[key]; return Object.hasOwn(shared[group][apart], style) ? shared[group][apart][style] : shared[group][field]; }; // the style's own value where it kept one, else the one for every effect
  const kind = (on, key) => (company.on && on ? Math.min(Packs.EFFECTS.company[key][2], company.often * mine(key)) : 0);
  if (plainObject(own)) for (const [key, v] of Object.entries(own)) if (!FX_SHARED[key]) out[key] = v; // (a shared one still kept on an effect, for an older copy of the app, is not used here)
  return Object.assign(out, {
    punch: beat.on ? mine("punch") : 0, spark: beat.on ? mine("spark") : 0, sounds: beat.on ? mine("sounds") : 0,
    tricks: tricks.on ? mine("tricks") : 0, stay: mine("stay"), bold: mine("bold"), quick: tricks.on ? (tricks.quick ?? QUICK_USUAL) : 0,
    cover: tricks.on ? tricks.cover : Math.min(1, tricks.cover), // (with Color tricks off, the record's colors are as they always were: only on songs without a mood)
    folk: kind(company.folkOn, "folk"), acid: kind(company.acidOn, "acid"), band: kind(company.bandOn, "band"),
    many: company.many, wild: company.wild, specs: company.specs, wins: company.on && company.windows ? 1 : 0, season: company.on && company.season ? 1 : 0,
    dream: lights.on ? mine("dream") : 0,
  });
}
function carryShared({ tuning, fx = "", last = "", morph = false, order = [], lastOf = () => "" }) { // the carry-over: once for this browser (below), and for a pack made before it.
  // Each shared slider for every effect starts as designed, and every effect that had one of them at another value keeps its own, read exactly as effects.js read it.
  // It also names the effect that was set up the most (from), for a pack made while a recipe shows
  const kept = plainObject(tuning) ? tuning : {}, raw = {};
  const setUp = order.filter((style) => plainObject(kept[style]) && Object.keys(kept[style]).length);
  const score = (style) => Object.keys(kept[style]).length + (style === fx && !morph ? 2 : 0) + (style === last ? 0.5 : 0) + (lastOf(style) === style ? 0.25 : 0); // sliders moved, and a little more for the one showing (unless Morph chose it), the last one picked and the style last used of its effect
  const ranked = setUp.map((style, i) => [style, score(style), i]).sort((a, b) => b[1] - a[1] || a[2] - b[2]).map(([style]) => style); // set up the most first; a draw goes to the first in the app's own order
  const styles = [...order, ...Object.keys(kept).filter((style) => !order.includes(style))].filter((style) => plainObject(kept[style])); // the styles in the app first, then ones that are gone (a list keeps 100 at most)
  for (const [key, [group, field, apart]] of Object.entries(FX_SHARED)) {
    const [, low, high] = Packs.EFFECTS[group][field];
    const read = (style) => { const n = Number(kept[style][key]); return Number.isFinite(n) ? Math.min(high, Math.max(low, n)) : 1; }; // left out (or words) is 1, a number is held to its range and not rounded, a kept null or "" is 0: exactly as effects.js read them
    raw[group] = { ...raw[group], [apart]: Object.fromEntries(styles.map((style) => [style, read(style)]).filter(([, v]) => v !== 1)) };
  }
  return { effects: Packs.cleanEffects({ ...raw, from: ranked[0] || "" }), from: ranked[0] || "" };
}
function forPack(shared, tuning, showing) { // what a pack is given: the shared settings, each effect's own sliders, and on each effect the shared sliders as the picture is handed them where they are not 1 (an older copy of the app reads only those)
  const own = ownOnly(tuning), at = [showing, shared.from].find((style) => /^[a-z]{2,20}$/.test(style || "")), now = tuningFor(shared, {}, at); // (a recipe's name is never kept in a pack: then the effect they were carried from)
  const add = Object.fromEntries(Object.keys(FX_SHARED).map((key) => [key, now[key]]).filter(([, v]) => v !== 1));
  if (at && Object.keys(add).length) own[at] = { ...(plainObject(own[at]) ? own[at] : {}), ...add };
  for (const [key, [group, , apart]] of Object.entries(FX_SHARED)) for (const style of Object.keys(shared[group][apart])) { const v = tuningFor(shared, {}, style)[key]; if (style !== at && /^[a-z]{2,20}$/.test(style) && v !== 1) own[style] = { ...(plainObject(own[style]) ? own[style] : {}), [key]: v }; } // (and on every other effect, its own ones)
  const order = [...new Set([...Object.keys(plainObject(tuning) ? tuning : {}), ...Object.keys(own)])].filter((style) => Object.hasOwn(own, style)); // in the order they were kept, as before, so a pack's limit of 60 effects leaves out the same ones
  return { effects: Packs.cleanEffects(shared), tuning: Object.fromEntries(order.map((style) => [style, own[style]])) };
}
function fromPack(s, order) { // a pack's settings in this shape: a newer pack's shared settings as they are, an older pack's carried over the way this browser's were. Its own sliders as they are (null: none, the ones here stay)
  const tuning = plainObject(s.tuning) ? s.tuning : null; // (the shared ones on them are not used here, but an older copy of the app reads them)
  if (!s.effects) return { effects: carryShared({ tuning: s.tuning, fx: s.effect || "", last: s.effect || "", morph: !!s.morph, order }).effects, tuning };
  return { effects: Packs.cleanEffects(s.effects), tuning };
}
function usePackEffects(s) { // a pack's shared settings, and its own sliders for each effect when it has them, kept here. A copy: the sliders must never write into the pack itself
  const got = fromPack(JSON.parse(JSON.stringify(s)), fxOrder());
  if (!got.tuning) for (const [group, , apart] of Object.values(FX_SHARED)) got.effects[group][apart] = { ...fxShared[group][apart], ...got.effects[group][apart] }; // a pack with no own sliders leaves each effect's own values here, as it leaves its other own sliders
  fxShared = Packs.cleanEffects(got.effects);
  store("curator-effects", JSON.stringify(fxShared));
  if (got.tuning) fxTuning = got.tuning;
}
const fxOrder = () => (FX ? FX.names.flatMap(([k]) => (fxStyles[k] || []).map(([style]) => style)) : []); // every style, in the app's own order
let fxShared = (() => { // read once as the app starts. The first time this version starts (no curator-effects yet) the shared sliders are carried over, once
  const kept = store("curator-effects");
  if (kept !== null) {
    const old = store("curator-fx-tuning");
    if (old !== null && store("curator-fx-tuning-v1") === null && hadShared(fxTuning)) store("curator-fx-tuning-v1", old); // (put aside now only if a full storage refused it then)
    let saved = null;
    try { saved = JSON.parse(kept); } catch { saved = null; }
    if (!plainObject(saved)) saved = {}; // unreadable (a broken storage or a hand edit)
    const lacking = Object.values(FX_SHARED).filter(([group, , apart]) => !plainObject(saved[group]) || !plainObject(saved[group][apart])); // each effect's own values it cannot give: none as this app writes it, all of them when it is unreadable
    if (lacking.length) { // they are carried again from curator-fx-tuning, which still has them (not written back, and nothing said); what it could give stays as it is
      const again = carryShared({ tuning: fxTuning, order: fxOrder() }).effects;
      for (const [group, , apart] of lacking) saved[group] = { ...(plainObject(saved[group]) ? saved[group] : {}), [apart]: again[group][apart] };
      if (!saved.from) saved.from = again.from;
    }
    return Packs.cleanEffects(saved);
  }
  const old = store("curator-fx-tuning");
  if (store("curator-fx-tuning-v1") === null) store("curator-fx-tuning-v1", old ?? "{}"); // first of all, the old sliders are put aside whole, and never written over ("{}" when there were none, so no later start puts other values aside as the old ones)
  if (!FX) return carryShared({ tuning: fxTuning }).effects; // no pictures this time (effects.js did not load): carried here only, not kept and not said, so a pack used or made now still has each effect's own values. A start with the pictures carries over for good
  const got = carryShared({ tuning: fxTuning, fx: fxName, last: store("curator-fx-last") || "", morph: fxMorph, order: fxOrder(), lastOf: (style) => store(`curator-fx-${familyOf(style)}`) || "" });
  store("curator-effects", JSON.stringify(got.effects)); // (curator-fx-tuning is left as it is: this version no longer reads the shared sliders there, an older copy still does)
  if (store("curator-effects") !== null && hadShared(fxTuning)) setTimeout(() => { // said once, when it was kept (a full browser storage refuses a write without a word): the next start finds curator-effects
    toast("Visitors, Color tricks, Hard kicks and Dreamy lights are now one setting for every effect. Effects where you had changed them keep yours.");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => ($("#toast").hidden = true), 10000); // (up for 10 seconds, not the usual 4: it is said only once)
  }, 1500);
  return got.effects;
})();
const tuningNow = () => tuningFor(fxShared, fxTuning[fxName], fxName); // what the picture is handed for the effect showing
function saveShared() {
  store("curator-effects", JSON.stringify(fxShared));
  if (FX) FX.tuning(tuningNow());
}
/* How long each style has been shown while music plays, in seconds (curator-fx-used), so "the effect used most" is known from now on. 80 styles at most: past that the least used goes. */
const fxUsed = (() => {
  let kept = {};
  try { kept = JSON.parse(store("curator-fx-used") || "{}"); } catch { kept = {}; }
  return Object.fromEntries(Object.entries(plainObject(kept) ? kept : {}).filter(([, s]) => typeof s === "number" && s >= 0 && s < 1e9).sort((a, b) => b[1] - a[1]).slice(0, 80));
})();
let usedAt = 0, usedSaved = 0, usedNew = false;
const saveUsed = () => { if (usedNew) store("curator-fx-used", JSON.stringify(Object.fromEntries(Object.entries(fxUsed).map(([style, s]) => [style, Math.round(s * 10) / 10])))); usedNew = false; };
function countUsed(now) { // from the sound's frame, while a picture shows and music plays
  const step = (now - usedAt) / 1000;
  usedAt = now;
  if (!fxName || !(step > 0 && step < 0.5)) return; // the first frame after a pause or a sleep counts nothing
  if (!Object.hasOwn(fxUsed, fxName) && Object.keys(fxUsed).length >= 80) delete fxUsed[Object.keys(fxUsed).reduce((a, b) => (fxUsed[b] < fxUsed[a] ? b : a))];
  fxUsed[fxName] = (fxUsed[fxName] || 0) + step;
  usedNew = true;
  if (now - usedSaved > 20000) { usedSaved = now; saveUsed(); } // written now and then, not on every frame
}
window.addEventListener("pagehide", saveUsed); // and as the page closes, so its last seconds are kept too
function saveTuning() {
  store("curator-fx-tuning", JSON.stringify(fxTuning));
  if (FX) FX.tuning(tuningNow());
}
function fxAdjust() { // the effect's own sliders, then the ones for every effect (they write to the shared settings), then the picture behind the page
  const apart = (key) => { const [group, , map] = FX_SHARED[key] || []; return !!map && Object.hasOwn(fxShared[group][map], fxName); }; // a shared slider it keeps a value of its own of, which it had before they were one setting
  const anyApart = () => Object.keys(FX_SHARED).some(apart);
  const reset = el("button", { class: "btn small", type: "button", disabled: !fxTuning[fxName] && !anyApart(), onclick: () => { if (anyApart()) { for (const [group, , map] of Object.values(FX_SHARED)) if (map) delete fxShared[group][map][fxName]; saveShared(); } delete fxTuning[fxName]; saveTuning(); paintFxBar(); } }, "Back to default");
  const knobs = FX.knobs(fxName), handed = tuningFor(fxShared, {}), own = ([key]) => !(key in handed) || apart(key), shared = knobs.filter((knob) => FX_SHARED[knob[0]] && !own(knob)); // (handed: every slider the shared settings give the picture, so none of them shows as the effect's own, unless it keeps a value of its own of it)
  const working = (key) => { const [group] = FX_SHARED[key], set = fxShared[group]; return set.on && (group !== "company" || set[`${key}On`]); }; // a group switched off (a pack can do that) rests its sliders until it is on again, and they say Off
  const every = ([key, label, min, max]) => { // only the ones this effect has
    const [group, field] = FX_SHARED[key], set = fxShared[group], on = working(key), shown = el("span", { class: "fx-value" }, on ? `${Math.round(set[field] * 100)}%` : "Off");
    return el("label", { class: "fx-knob" }, el("span", {}, label), el("input", { type: "range", min, max, step: 0.05, value: set[field], disabled: !on, title: on ? null : "Switched off for every effect", oninput: (e) => {
      set[field] = +e.target.value;
      shown.textContent = `${Math.round(set[field] * 100)}%`;
      saveShared();
    } }), shown);
  };
  return el("div", { class: "card fx-adjust" }, knobs.filter(own).map(([key, label, min, max]) => {
    const mine = apart(key) ? fxShared[FX_SHARED[key][0]][FX_SHARED[key][2]] : null, on = !mine || working(key); // (its own values of shared sliders are kept with the shared settings, until "Back to default")
    const value = mine ? mine[fxName] : (fxTuning[fxName] || {})[key] ?? 1, shown = el("span", { class: "fx-value" }, on ? `${Math.round(value * 100)}%` : "Off");
    return el("label", { class: "fx-knob" }, el("span", {}, mine ? `${label}, this effect only` : label), el("input", { type: "range", min, max, step: 0.05, value, disabled: !on, title: on ? null : "Switched off for every effect", oninput: (e) => {
      const v = +e.target.value;
      shown.textContent = `${Math.round(v * 100)}%`;
      if (mine) { mine[fxName] = v; saveShared(); return; }
      const set = (fxTuning[fxName] = fxTuning[fxName] || {});
      if (Math.abs(v - 1) < 0.001) delete set[key]; else set[key] = v;
      if (!Object.keys(set).length) delete fxTuning[fxName];
      saveTuning();
      reset.disabled = !fxTuning[fxName] && !anyApart();
    } }), shown);
  }), reset, shared.length ? el("div", { class: "fx-every" }, "For every effect") : null, shared.map(every), el("div", { class: "fx-behind" }, "Behind the page, for every effect"), ...behindKnobs("fx-knob")); // (not for this effect alone, and not put back by "Back to default")
}
const fxBar = () => (FX && !calm.matches ? el("div", { class: "fx-bar" },
  el("div", { class: "fx-picks", role: "group", "aria-label": "Effects" }, el("span", { class: "fx-label" }, "Effect"), [["", "None"], ...FX.names].map(([k, t]) => {
    const on = familyOf(fxName) === k;
    return el("button", { class: `chip${on ? " on" : ""}`, type: "button", "aria-pressed": String(on), onclick: () => setFx(k && familyOf(store(`curator-fx-${k}`)) === k ? store(`curator-fx-${k}`) : firstStyle(k)) }, t); // the style you last had of it, or its first: a family's own name is no style
  }), fxName ? el("select", { class: "fx-style", "aria-label": "Style", title: "Style", onchange: (e) => setFx(e.target.value) }, (fxStyles[familyOf(fxName)] || []).map(([k, t]) => el("option", { value: k, selected: fxName === k }, t))) : null),
  el("button", { class: `btn small${fxMorph ? " on" : ""}`, type: "button", "aria-pressed": String(fxMorph), title: fxMorph ? "Changes into another effect now and then, on the beat. Click to stay on this one" : "Change into another effect now and then, on the beat: any style of any of them", onclick: () => setMorph(!fxMorph) }, icon("morph", 14), "Morph"),
  fxName && FX.versions(fxName) ? el("button", { class: "btn small", type: "button", title: "Another version of this effect, now (or press N): how many, what shape, folded how, the colors. It changes by itself too as the song goes, which Adjust can slow down or stop", onclick: () => FX.another() }, icon("shuffle", 14), "Another version") : null,
  fxName ? el("button", { class: `btn small${fxAdjusting ? " on" : ""}`, type: "button", "aria-pressed": String(fxAdjusting), title: "Adjust this effect", onclick: () => { fxAdjusting = !fxAdjusting; paintFxBar(); } }, icon("sliders", 14), "Adjust") : null,
  fxName ? el("button", { class: `btn small${fxEverywhere ? " on" : ""}`, type: "button", "aria-pressed": String(fxEverywhere), title: fxEverywhere ? "Showing behind every page. Click to keep it to Now Playing" : "Show it behind every page", onclick: () => setFxEverywhere(!fxEverywhere) }, icon("grid", 14), "All pages") : null, // Glow, Flash, Sparkle and Full view are on the play bar, so they aren't here as well
  el("button", { class: `btn small fx-keep${fxKeep ? " on" : ""}`, type: "button", "aria-pressed": String(fxKeep), title: fxKeep ? "The controls stay on screen. Click to let them go when the mouse rests (or press K)" : "Keep the controls on screen when the mouse rests (or press K)", onclick: () => setFullKeep(!fxKeep) }, icon("pin", 14), "Keep controls"),
  fxName && canRecord() ? el("button", { class: `btn small rec${recorder ? " on" : ""}`, id: "fx-rec", type: "button", "aria-pressed": String(!!recorder), title: recorder ? "Stop, and save the video (or press R)" : "Record what the effect does, with the sound, as a video (or press R)", onclick: toggleRecord }, icon("rec", 14), el("span", {}, recordLabel())) : null,
  fxName && familyOf(fxName) === "recipes" ? el("button", { class: `btn small${fxWriting ? " on" : ""}`, type: "button", "aria-pressed": String(fxWriting), title: "See how this effect is made, change it as it plays, or make one of your own", onclick: () => { fxWriting = !fxWriting; fxAdjusting = false; paintFxBar(); } }, icon("code", 14), "Recipe") : null,
  fxName && fxAdjusting ? fxAdjust() : null,
  fxName && fxWriting && familyOf(fxName) === "recipes" ? recipeEditor() : null) : null);
const paintFxBar = () => { const b = $(".fx-bar"); if (b) b.replaceWith(fxBarShown()); };
const showPick = (bar) => { // on a phone the effects are one row that scrolls sideways: the one showing is brought into view
  const picks = bar.isConnected && bar.querySelector(".fx-picks"), on = picks && picks.querySelector(".chip.on");
  if (on && picks.scrollWidth > picks.clientWidth) picks.scrollLeft += on.getBoundingClientRect().left - picks.getBoundingClientRect().left - (picks.clientWidth - on.offsetWidth) / 2;
};
function fxBarShown() { const bar = fxBar(); if (bar) queueMicrotask(() => showPick(bar)); return bar; } // (once it's on the page: also in a tab that isn't being drawn)
/* The recipe editor: the recipe as text, tried as you type, so the effect behind changes with it. Yours can be saved, given to someone as a file, and brought in from one. */
let fxWriting = false, recipeDraft = null; // what's been typed and not saved, kept while the bar is drawn again
const slugOf = (text) => fold(String(text ?? "")).replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 40) || "recipe";
function freshRecipeKey(name) { let key; do key = `recipe-mine-${slugOf(name)}-${Math.random().toString(36).slice(2, 6)}`; while (myRecipes[key]); return key; }
function takeRecipes(text) { // a file someone gave you: one recipe, or a list of them. Says how many came in, and what was wrong
  let given;
  try { given = JSON.parse(text); } catch { return { added: [], problem: "That file isn't a recipe: it isn't JSON." }; }
  const list = (Array.isArray(given) ? given : [given]).slice(0, 50), added = [], problems = [];
  for (const raw of list) {
    const key = freshRecipeKey((raw && raw.name) || "recipe"), said = FX.recipes.keep(key, raw);
    if (!FX.recipes.raw(key)) { problems.push(...(said || ["One of them couldn't be read."])); continue; }
    if (said && said.length) problems.push(`${String(raw.name || "One of them").slice(0, 40)}: ${said[0]} Open its recipe to fix it.`); // it came in, drawing what's wrong as it would be by default
    myRecipes[key] = raw;
    added.push(key);
  }
  saveRecipes();
  return { added, problem: problems[0] || "" };
}
function recipeEditor() {
  const key = fxName, mine = !!myRecipes[key], example = FX.recipes.example(key), raw = FX.recipes.raw(key) || {};
  const text = el("textarea", { class: "recipe-text", rows: 16, spellcheck: "false", autocomplete: "off", "aria-label": "The recipe" });
  text.value = recipeDraft && recipeDraft.key === key ? recipeDraft.text : JSON.stringify(raw, null, 2);
  const said = el("p", { class: "recipe-said", role: "status" }), file = el("input", { type: "file", accept: ".json,application/json", hidden: true });
  let timer = 0;
  const tried = () => { // read what's typed, and show it straight away if it can be drawn
    let given;
    try { given = JSON.parse(text.value); } catch (ex) { said.textContent = `Not quite JSON yet: ${String(ex.message).replace(/^JSON\.parse: /, "")}`; said.classList.add("bad"); return null; }
    const problems = FX.recipes.keep(key, given) || [];
    said.textContent = problems.length ? problems.slice(0, 3).join(" ") : recipeDraft ? "Showing what you typed. It isn't saved yet." : "This is how it's made. Change anything and the effect changes as you type.";
    said.classList.toggle("bad", problems.length > 0);
    return problems.length ? null : given;
  };
  text.addEventListener("input", () => { recipeDraft = { key, text: text.value }; clearTimeout(timer); timer = setTimeout(tried, 350); });
  const save = () => { // yours is saved over; an example is saved as a new one of yours
    const given = tried();
    if (!given) return toast("Fix what's wrong first, then save it.");
    const to = mine ? key : freshRecipeKey(given.name || "recipe");
    myRecipes[to] = given;
    FX.recipes.keep(to, given);
    if (!mine && example) FX.recipes.drop(key); // the example goes back to how it came
    saveRecipes();
    recipeDraft = null;
    toast(mine ? "Saved." : `Saved as ${given.name || "a recipe"} of yours, under Recipes.`);
    if (to !== key) setFx(to); else paintFxBar();
  };
  file.addEventListener("change", async () => {
    const one = file.files[0];
    file.value = "";
    if (!one) return;
    if (one.size > 64 * 1024) return toast("That file is too big to be a recipe.");
    let r;
    try { r = takeRecipes(await one.text()); } catch { return toast("That file couldn't be read as a recipe."); } // whatever is in it, you're told
    if (!r.added.length) return toast(r.problem || "Nothing in that file could be used.");
    toast(`Brought in ${plural(r.added.length, "recipe")}.${r.problem ? ` ${r.problem}` : ""}`);
    recipeDraft = null;
    setFx(r.added[0]);
  });
  const ref = FX.recipes;
  const body = el("div", { class: "card fx-adjust fx-recipe" },
    el("div", { class: "recipe-head" }, el("strong", {}, raw.name || "Recipe"), mine ? el("span", { class: "note" }, "yours") : example ? el("span", { class: "note" }, "comes with the app") : null),
    text, said,
    el("div", { class: "recipe-tools" },
      el("button", { class: "btn small primary", type: "button", onclick: save }, mine ? "Save" : "Save as yours"),
      el("button", { class: "btn small", type: "button", title: "Save it as a file, to give to someone", onclick: () => { const given = tried(); if (given) saveFile(`${slugOf(given.name || "recipe")}.pressling-effect.json`, JSON.stringify(given, null, 2), "application/json"); } }, icon("export", 14), "Export"),
      el("button", { class: "btn small", type: "button", title: "Bring in a recipe someone gave you", onclick: () => file.click() }, icon("import", 14), "Import"), file,
      mine ? el("button", { class: "btn small", type: "button", onclick: () => { delete myRecipes[key]; saveRecipes(); FX.recipes.drop(key); recipeDraft = null; toast("Deleted."); setFx(firstRecipe()); } }, "Delete")
        : example && recipeDraft ? el("button", { class: "btn small", type: "button", onclick: () => { FX.recipes.drop(key); recipeDraft = null; paintFxBar(); } }, "Back to how it came") : null),
    el("details", { class: "recipe-help" }, el("summary", {}, "How recipes are made"),
      el("p", {}, "A recipe has a name, how much of the last picture stays (fade, 0 to 0.98), and up to 8 layers. Leave out zoom and turn, or give them formulas, and the last picture comes back bigger or turned, so everything streams."),
      el("p", {}, `Each layer has a shape (${ref.shapes.join(", ")}) and any of ${ref.parts.join(", ")}. Each is a number or a formula. x and y go from 0 to 1 across and down, size is a part of the shorter side, hue goes round the colors, light is 0 to 1, width is in pixels, x2 and y2 are a line's other end and amount is how tall a wave is.`),
      el("p", {}, `In a formula: ${ref.names.join(", ")}, pi and tau. t is the time in seconds, i is which one of the n in the layer, u goes from 0 to 1 along them, beat goes from 0 to 1 between kicks and aspect is the width over the height. mx and my are where the mouse is over the picture, from 0 to 1 across and down (a half when it is not there), and mnear is how much it is there, from 0 to 1. And these: ${ref.functions.join(", ")}. band(x) is the sound from the bass at 0 to the highs at 1, and wave(x) the waveform. + - * / % ^ and < > work too.`)));
  setTimeout(tried, 0);
  return body;
}
const firstRecipe = () => (fxStyles.recipes[0] || [""])[0];
/* Recording: what the effect does, as a video, with the song's sound when it can be had. The browser makes the file (WebM) and it's saved like any download. */
let recorder = null, recordStart = 0, recordTimer = 0, recordStarting = false;
const canRecord = () => !!(FX && window.MediaRecorder && window.HTMLCanvasElement && HTMLCanvasElement.prototype.captureStream);
const recordLabel = () => { if (!recorder) return "Record"; const s = Math.floor((Date.now() - recordStart) / 1000); return `Stop ${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`; };
const paintRecord = () => { const b = $("#fx-rec"); if (b) b.lastChild.textContent = recordLabel(); };
async function toggleRecord() {
  if (recorder) return recorder.stop();
  const picture = $("#fx");
  if (!picture || picture.hidden) return toast("Put an effect on first.");
  if (recordStarting) return; // a second press while the first is still getting going
  recordStarting = true;
  const wired = await wireSound(); // also when nothing has played yet: the sound is connected now, so the video has it once the music starts
  recordStarting = false;
  if (picture.hidden) return; // the effect went off meanwhile
  const tracks = [...picture.captureStream(30).getVideoTracks()];
  let sound = null;
  const heardFrom = () => (mixNode ? [mixNode] : deckSources); // the mix, before the volume slider: a recording doesn't follow it
  if (wired) { sound = kickContext.createMediaStreamDestination(); heardFrom().forEach((s) => s.connect(sound)); tracks.push(...sound.stream.getAudioTracks()); } // the song, as it comes out of the player
  const letGo = () => { if (sound) heardFrom().forEach((s) => { try { s.disconnect(sound); } catch { /* already gone */ } }); tracks.forEach((t) => t.stop()); };
  const type = ["video/webm;codecs=vp9,opus", "video/webm;codecs=vp8,opus", "video/webm"].find((t) => MediaRecorder.isTypeSupported(t));
  let made;
  try { made = new MediaRecorder(new MediaStream(tracks), { ...(type ? { mimeType: type } : {}), videoBitsPerSecond: 6000000 }); }
  catch { letGo(); return toast("This browser can't record the picture."); }
  const pieces = [], what = fxName;
  made.ondataavailable = (e) => { if (e.data && e.data.size) pieces.push(e.data); };
  made.onerror = () => { if (made.state !== "inactive") made.stop(); }; // what it has so far is saved
  made.onstop = () => {
    clearInterval(recordTimer);
    letGo();
    recorder = null;
    paintFxBar();
    const video = new Blob(pieces, { type: made.mimeType || "video/webm" }), name = `pressling-${what.replace(/^recipe-/, "")}-${new Date().toLocaleString("sv").replace(/[^\d]+/g, "-")}.webm`;
    if (!video.size) return toast("Nothing was recorded.");
    const url = URL.createObjectURL(video), link = el("a", { href: url, download: name });
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 60000);
    toast(`Saved ${name}, wherever your browser keeps downloads.`);
  };
  try { made.start(1000); } catch { letGo(); return toast("This browser can't record the picture."); } // before anything says a recording is on
  recorder = made;
  recordStart = Date.now();
  recordTimer = setInterval(() => { paintRecord(); if (Date.now() - recordStart > 30 * 60 * 1000 && recorder) recorder.stop(); }, 500); // half an hour at most: a video file that long is already big
  paintFxBar();
  if (!wired) toast("Recording the picture only: the sound couldn't be had.");
}
function syncFx() { // after anything that changes whether a picture should be showing
  if (!FX) return;
  const on = fxShowing(), here = onNowPage();
  document.body.classList.toggle("fx-on", on);
  document.body.classList.toggle("fx-around", on && !here); // behind the other pages it's fainter, because there's more to read
  FX.tuning(tuningNow());
  if (on) FX.show(fxName); else { FX.hide(); if (recorder) recorder.stop(); } // with the picture gone there's nothing left to record, so what was recorded is saved
  if (fxFull && !(on && here)) fullFx(false);
  startSound();
}
function setFxEverywhere(on) {
  fxEverywhere = on;
  store("curator-fx-all", on ? "1" : "");
  paintFxBar();
  syncFx();
}
function setFx(name) {
  if (!familyOf(name)) name = ""; // a name that is no style (an old saved one, a family's own name) means no effect, never a page that can't be drawn
  fxName = name;
  store("curator-fx", name);
  if (name) { store(`curator-fx-${familyOf(name)}`, name); store("curator-fx-last", name); } // the style you come back to it with next time
  if (!name && fxFull) fullFx(false);
  paintFxBar();
  syncFx();
}
/* Morph: the effect changes into another by itself now and then, in time with the music. effects.js says when, and which (what suits the song comes up more often: see its Morph block); this makes the change.
   Its settings and the starred styles are kept in this browser (of the settings, only what differs from the usual value), and handed to the picture. */
let morphSettings = {}, fxStars = [];
try { const kept = JSON.parse(store("curator-fx-morph-set") || "{}"); morphSettings = kept && typeof kept === "object" && !Array.isArray(kept) ? kept : {}; } catch { morphSettings = {}; }
try { const kept = JSON.parse(store("curator-fx-stars") || "[]"); fxStars = Array.isArray(kept) ? kept.filter((s) => typeof s === "string") : []; } catch { fxStars = []; }
function saveMorph() { // after a setting or a star changes: kept, and handed to the picture
  store("curator-fx-morph-set", JSON.stringify(morphSettings));
  store("curator-fx-stars", JSON.stringify(fxStars));
  if (FX) FX.morphSet({ ...morphSettings, stars: fxStars });
}
function morphFx(choice) { // the change Morph picked, { style, lead }: says whether it was made
  if (fxWriting && familyOf(fxName) === "recipes") return false; // not while a recipe is being written: the editor would go with the effect (Morph asks again later)
  if (!choice || !familyOf(choice.style)) return false;
  FX.slow(choice.lead);
  setFx(choice.style);
  return true;
}
function setMorph(on, now = true) {
  fxMorph = on;
  store("curator-fx-morph", on ? "1" : "");
  if (FX) FX.wander(on ? morphFx : null);
  const choice = on && now && FX ? FX.morphNow() : null; // straight away, so you see what it does
  if (!choice || !morphFx(choice)) paintFxBar();
}
if (FX) FX.morphSet({ ...morphSettings, stars: fxStars });
if (FX && fxMorph) FX.wander(morphFx);
function wakeFx() { // in full view the controls and the pointer go away until the mouse moves, unless they're kept
  if (!fxFull) return;
  document.body.classList.remove("idle");
  clearTimeout(fxIdle);
  if (!fxKeep) fxIdle = setTimeout(() => document.body.classList.add("idle"), 3000);
}
function setFullKeep(on) {
  fxKeep = on;
  store("curator-full-keep", on ? "1" : "");
  paintFxBar();
  wakeFx();
}
let fullFromDeck = false, wantFull = false; // gone straight to the picture from another page, so leaving it goes back there
function fullFx(on) {
  fxFull = on;
  FX.full(on);
  document.body.classList.toggle("fx-full", on);
  paintBehind(); // sharp in Full view, and as soft as asked behind the page again
  document.body.classList.remove("idle");
  clearTimeout(fxIdle);
  wakeFx();
  $("#full-toggle").classList.toggle("active", on);
  $("#full-toggle").setAttribute("aria-pressed", String(on));
  if (!on && fullFromDeck) { fullFromDeck = false; if (onNowPage()) closeNow(); }
}
function goFull() { // just the picture, from any page
  if (!FX || calm.matches) return;
  if (fxFull) return fullFx(false);
  if (!current()) return toast("Put a song on first.");
  if (!fxName) setFx(familyOf(store("curator-fx-last")) ? store("curator-fx-last") : "trails");
  if (onNowPage()) return fullFx(true);
  fullFromDeck = wantFull = true;
  openNow();
}
window.addEventListener("mousemove", wakeFx);
/* The mouse on the picture: on Now Playing and in full view the effects hear where it is and when it clicks, but only over the picture itself, never over the page's own buttons, words or the record. */
const PAGE_THINGS = "button, a, input, select, textarea, label, summary, [role=button], nav, aside, .player, .fx-bar, .fx-title, .now-stage, .now-queue, .now-close, .card, .toast, .modal, #drawer";
const overPicture = (e) => fxShowing() && (fxFull || onNowPage()) && !(e.target && e.target.closest && e.target.closest(PAGE_THINGS));
window.addEventListener("pointermove", (e) => { if (FX && fxName) FX.pointer(e.clientX, e.clientY, overPicture(e) ? "move" : "off", e.pointerType); }, { passive: true }); // (and what it is: a finger is never a hovering mouse)
window.addEventListener("pointerdown", (e) => { if (FX && fxName && e.button === 0 && overPicture(e)) FX.pointer(e.clientX, e.clientY, "down", e.pointerType); }, { passive: true });
document.addEventListener("mouseout", (e) => { if (!e.relatedTarget && FX) FX.pointer(0, 0, "off"); }); // out of the window
const fingerUp = (e) => { if (FX && e.pointerType !== "mouse") FX.pointer(0, 0, "off"); }; // a finger or a pen lifted: a tap is a click, and no hover is left behind where it was
window.addEventListener("pointerup", fingerUp, { passive: true });
window.addEventListener("pointercancel", fingerUp, { passive: true });

/* ---------- the background takes its colors from what's playing ---------- */
const ambient = (() => { // a tiny picture stretched over the window: it looks blurred, and moving it costs next to nothing, unlike a real blur
  const SIZE = 64, THUMB = 9, CAP = 112, FLOOR = 190; // how bright (dark theme) or how dark (light theme) it may get: the words on top have to stay readable
  const box = el("div", { class: "ambient", "aria-hidden": "true" }), layers = [0, 1].map(() => el("canvas", { width: SIZE, height: SIZE }));
  box.append(...layers, el("div", { class: "ambient-scrim" }), el("div", { class: "ambient-flash" }), ...Packs.MOODS.map((mood) => el("div", { class: `vibe vibe-${mood}` })), el("div", { class: "vibe vibe-moment vibe-lift" }), el("div", { class: "vibe vibe-moment vibe-heat" }), el("div", { class: "timeglow" }), el("div", { class: "era" }));
  document.body.prepend(box);
  const thumb = el("canvas", { width: THUMB, height: THUMB });
  let front = 0, turn = 0;
  function paint(canvas, img) {
    const small = thumb.getContext("2d", { willReadFrequently: true }), big = canvas.getContext("2d", { willReadFrequently: true });
    small.drawImage(img, 0, 0, THUMB, THUMB);
    big.imageSmoothingEnabled = true;
    big.imageSmoothingQuality = "high";
    big.drawImage(thumb, 0, 0, SIZE, SIZE);
    const picture = big.getImageData(0, 0, SIZE, SIZE), d = picture.data, light = document.documentElement.dataset.theme === "light";
    for (let i = 0; i < d.length; i += 4) {
      const grey = 0.3 * d[i] + 0.59 * d[i + 1] + 0.11 * d[i + 2];
      const scale = light ? 1 : grey > CAP ? CAP / grey : 1, lift = light && grey < FLOOR ? FLOOR - grey : 0;
      for (let c = 0; c < 3; c++) d[i + c] = Math.min(255, Math.max(0, (grey + (d[i + c] - grey) * 1.55) * scale + lift)); // richer color, within those limits
    }
    big.putImageData(picture, 0, 0);
  }
  return (s) => {
    const mine = ++turn;
    if (!s || !s.cover) { layers.forEach((l) => l.classList.remove("on")); box.classList.remove("lit"); if (FX) FX.cover(null); coverAccent = null; paintAccent(); return; } // back to the usual background
    const img = new Image();
    img.onload = () => {
      if (mine !== turn) return;
      coverAccent = FX ? FX.cover(img) : null;
      paintAccent();
      try { paint(layers[1 - front], img); } catch { return; }
      layers[1 - front].classList.add("on");
      layers[front].classList.remove("on");
      box.classList.add("lit");
      front = 1 - front;
    };
    img.src = coverUrl(s);
  };
})();

/* ---------- player ---------- */
let audio = $("#audio"); // the deck you're listening to. In a crossfade the song on its way out keeps playing on the other one
const decks = [audio, el("audio", { preload: "auto" })];
audio.after(decks[1]);
const P = { queue: [], i: -1, label: "", name: "", original: null, shuffle: false, repeat: "off", radio: null }; // original: the order to go back to when shuffle goes off. radio: the song a radio started from. name: what a queue with no label is called among the earlier ones (the Songs list it came from)
const current = () => S.byId.get(P.queue[P.i]);
let dragging = false, wanted = false; // wanted: the music is meant to be playing. Kept here because a file that fails to load already reads as paused by the time the page hears of it
function playQueue(ids, start, label, radio, name) {
  if (label !== "To check") S.listen = false;
  const list = [...ids]; // its own copy: the queue changes, the list it came from doesn't
  keepQueue({ name: label || name || "", ids: list });
  queueHeard = false;
  P.label = label || "";
  P.name = label ? "" : name || "";
  P.radio = radio || null;
  if (P.shuffle && list.length > 1 && label !== "To check" && label !== "Shuffle" && !radio) {
    P.original = list;
    P.queue = [list[start], ...shuffled(list.filter((_, k) => k !== start))];
    P.i = 0;
  } else {
    P.original = null;
    P.queue = list;
    P.i = start;
  }
  loadCurrent();
}
function playAll(songs, label) { // a whole album or label: with shuffle on, it shouldn't always start on the same song
  playQueue(songs.map((s) => s.id), P.shuffle ? Math.floor(Math.random() * songs.length) : 0, label);
}
function enqueue(ids, next) { // right after this song, or at the end
  if (!current()) return playQueue(ids, 0, "");
  const playing = P.queue[P.i], fresh = [...new Set(ids)].filter((id) => id !== playing);
  if (!fresh.length) return toast("That's what's playing.");
  const moving = new Set(fresh), without = (list) => list.filter((id) => !moving.has(id));
  P.i = without(P.queue.slice(0, P.i)).length;
  P.queue = without(P.queue);
  P.queue.splice(next ? P.i + 1 : P.queue.length, 0, ...fresh);
  if (P.original) {
    P.original = without(P.original);
    P.original.splice(next ? P.original.indexOf(playing) + 1 : P.original.length, 0, ...fresh);
  }
  toast(next ? `${plural(fresh.length, "song")} playing next.` : `${plural(fresh.length, "song")} added to the queue.`);
  paintPanel();
  saveSpot();
  if (audio.ended) step(1); // the queue had run out: carry on
}
function removeFromQueue(k) {
  const [id] = P.queue.splice(k, 1);
  if (k < P.i) P.i--;
  if (P.original) P.original = P.original.filter((x) => x !== id);
  paintPanel();
  saveSpot();
}
function moveInQueue(from, before) { // before: the place in the queue it goes in front of
  const playing = P.queue[P.i], [id] = P.queue.splice(from, 1);
  P.queue.splice(before > from ? before - 1 : before, 0, id);
  P.i = P.queue.indexOf(playing);
  const keyboard = document.activeElement.closest && document.activeElement.closest(".track");
  paintPanel();
  saveSpot();
  if (keyboard) { const row = document.querySelector(`.track[data-at="${P.queue.indexOf(id)}"] .track-go`); if (row) row.focus(); } // it's drawn again, so the keyboard needs its place back
}
function clearUpcoming() {
  P.radio = null; // clearing what's next is how a radio stops refilling itself
  const gone = new Set(P.queue.splice(P.i + 1));
  if (P.original) P.original = P.original.filter((x) => !gone.has(x));
  paintPanel();
  saveSpot();
}
function setShuffle(on) {
  P.shuffle = on;
  store("curator-shuffle", on ? "1" : "");
  const id = P.queue[P.i];
  if (id !== undefined && P.queue.length > 1 && P.label !== "To check") {
    if (on) {
      P.original = [...P.queue];
      P.queue = [...P.queue.slice(0, P.i + 1), ...shuffled(P.queue.slice(P.i + 1))]; // what's already played stays where it is
    } else if (P.original) {
      if (P.original.includes(id)) { P.queue = P.original; P.i = P.queue.indexOf(id); } // only if the song playing is in the old order: otherwise the queue stays as it is
      P.original = null;
    }
    paintPanel();
    saveSpot();
  }
  paintModes();
}
function setRepeat(mode) {
  P.repeat = mode;
  store("curator-repeat", mode);
  paintModes();
}
function paintModes() {
  const s = $("#shuffle"), r = $("#repeat"), words = { off: "Repeat", all: "Repeating the list", one: "Repeating this song" };
  s.classList.toggle("active", P.shuffle);
  s.setAttribute("aria-pressed", String(P.shuffle));
  s.title = P.shuffle ? "Shuffle is on" : "Shuffle";
  r.classList.toggle("active", P.repeat !== "off");
  r.classList.toggle("one", P.repeat === "one");
  r.title = words[P.repeat];
  r.setAttribute("aria-label", words[P.repeat]);
}
let resumeAt = 0, lastSaved = 0;
function saveSpot() { // where you are, so a reload or tomorrow picks up from here
  if (!P.queue.length) return;
  lastSaved = performance.now();
  store("curator-player", JSON.stringify({ queue: P.queue.slice(0, 8000), i: P.i, label: P.label, name: P.name, original: P.original ? P.original.slice(0, 8000) : null, radio: P.radio, at: Math.floor(audio.currentTime || resumeAt || 0) }));
}
function restoreSpot() {
  let saved = null;
  try { saved = JSON.parse(store("curator-player") || "null"); } catch { saved = null; }
  if (!saved || !Array.isArray(saved.queue)) return;
  const id = saved.queue[saved.i];
  if (!S.byId.has(id)) return; // moved or deleted since
  const known = (list) => list.filter((x) => S.byId.has(x));
  P.queue = known(saved.queue);
  P.i = P.queue.indexOf(id);
  P.label = typeof saved.label === "string" ? saved.label : "";
  P.name = typeof saved.name === "string" ? saved.name : "";
  P.original = Array.isArray(saved.original) ? known(saved.original) : null;
  P.radio = S.byId.has(saved.radio) ? saved.radio : null;
  queueHeard = true; // it was on the deck last time: changing it keeps it among the earlier ones
  loadCurrent(false, +saved.at || 0);
}
/* When the library is read again, a song whose file has moved (a genre change moves it to another folder) comes back under a new id.
   What's queued follows it there, by its artist and title. A song that has really gone leaves the queue, unless it's the one playing. */
function reconcile(was) {
  if (![P.queue, P.original || [], S.list, ...earlier.map((q) => q.queue)].some((list) => list.some((id) => !S.byId.has(id)))) return; // nothing moved: the usual case
  const name = (s) => `${s.area}\n${s.artist}\n${s.title}`, fresh = new Map(S.songs.filter((s) => !was.has(s.id)).map((s) => [name(s), s.id]));
  const now = (id) => (S.byId.has(id) ? id : (was.has(id) && fresh.get(name(was.get(id)))) || null), playing = P.queue[P.i], queue = [];
  const follow = (list) => list.map((id) => now(id) || (id === playing ? id : null)).filter((id) => id !== null);
  let at = -1;
  P.queue.forEach((id, k) => { const to = now(id) || (k === P.i ? id : null); if (k === P.i) at = queue.length; if (to !== null) queue.push(to); });
  P.queue = queue;
  P.i = at;
  if (P.original) P.original = follow(P.original);
  S.list = S.list.map(now).filter((id) => id !== null);
  if (P.radio) P.radio = now(P.radio);
  if (drawerSong) drawerSong = now(drawerSong) || drawerSong;
  earlier.forEach((q) => { // the earlier queues follow their songs too. One that has gone stays in them: picking the queue up again goes past it
    q.queue = q.queue.map((id) => now(id) || id);
    if (q.original) q.original = q.original.map((id) => now(id) || id);
    if (q.radio) q.radio = now(q.radio) || q.radio;
  });
  saveEarlier();
  saveSpot();
}
function playFrom(id) {
  const i = S.list.indexOf(id);
  i >= 0 ? playQueue(S.list, i, "", null, S.listName) : playQueue([id], 0, "");
}
/* ---------- earlier queues: the last 20 you moved on from, each kept at the song and the second it stopped, to pick up again ---------- */
const QUEUES_KEPT = 20, QUEUE_ROOM = 1500, NOT_KEPT = new Set(["To check", "To add", "To take out", "Inbox", "New downloads"]); // (those are work, not listening)
let earlier = readEarlier(), queueHeard = false, earlierOpen = false; // queueHeard: the queue on now has played (one changed before a note of it was heard isn't kept). earlierOpen: their fold, as you left it
function readEarlier() {
  let list = null;
  try { list = JSON.parse(store("curator-queues") || "[]"); } catch { list = null; }
  return Array.isArray(list) ? list.filter((q) => q && Array.isArray(q.queue) && q.queue.length && Number.isInteger(q.i) && q.i >= 0 && q.i < q.queue.length) : [];
}
function saveEarlier() { // when the browser's room for them runs out, the oldest go first
  for (let n = earlier.length; n >= 0; n--) {
    try { localStorage.setItem("curator-queues", JSON.stringify(earlier.slice(0, n))); earlier = earlier.slice(0, n); return; } catch { /* one fewer, and again */ }
  }
}
const sameSongs = (a, b) => { if (a.length !== b.length) return false; const set = new Set(a); return b.every((id) => set.has(id)); };
const queueTitle = (q) => { // what an earlier queue is called: its label, the list it came from, or its first song
  if (q.label || q.name) return q.label || q.name;
  const first = S.byId.get(q.queue.find((id) => S.byId.has(id)));
  return first ? `${first.title || first.file}${q.size > 1 ? ` and ${plural(q.size - 1, "more song")}` : ""}` : "A queue";
};
function keepQueue(next) { // the queue on now, about to make way for another, kept as it stands. next: what's coming instead ({name, ids}): the same songs under the same name are the same queue, started from another song
  if (!queueHeard || !P.queue.length || !current() || NOT_KEPT.has(P.label)) return;
  const all = P.original || P.queue;
  if (next && next.name === (P.label || P.name) && sameSongs(all, next.ids)) return;
  const from = Math.max(0, Math.min(P.i - 100, P.queue.length - QUEUE_ROOM)), d = new Date(), z = (n) => String(n).padStart(2, "0");
  const entry = { label: P.label, name: P.name, queue: P.queue.slice(from, from + QUEUE_ROOM), i: P.i - from, size: P.queue.length, at: Math.floor(audio.currentTime || 0), radio: P.radio || null,
    original: P.original && P.original.length <= QUEUE_ROOM ? [...P.original] : null, when: `${d.getFullYear()}-${z(d.getMonth() + 1)}-${z(d.getDate())}T${z(d.getHours())}:${z(d.getMinutes())}:${z(d.getSeconds())}` };
  const called = entry.label || entry.name, same = (q) => (called ? (q.label || q.name) === called : !(q.label || q.name) && sameSongs(q.original || q.queue, entry.original || entry.queue)); // one of each: the newest
  earlier = [entry, ...earlier.filter((q) => !same(q))].slice(0, QUEUES_KEPT);
  saveEarlier();
}
function resumeQueue(q) { // an earlier queue on again, at the song and the second it stopped at. The one on now takes its place among the earlier ones
  const here = q.queue.filter((id) => S.byId.has(id)), stopped = q.queue[q.i];
  earlier = earlier.filter((x) => x !== q);
  if (!here.length) { saveEarlier(); paintQueues(); return toast("None of those songs are here any more."); }
  let at = here.indexOf(stopped);
  if (at < 0) { const next = q.queue.slice(q.i + 1).find((id) => S.byId.has(id)); at = next ? here.indexOf(next) : here.length - 1; } // its song has gone: the one after it
  keepQueue({ name: queueTitle(q), ids: q.original || q.queue });
  S.listen = false;
  Object.assign(P, { queue: here, i: at, label: q.label || "", name: q.label ? "" : q.name || "", original: q.original ? q.original.filter((id) => S.byId.has(id)) : null, radio: S.byId.has(q.radio) ? q.radio : null });
  queueHeard = false;
  saveEarlier();
  loadCurrent(true, here[at] === stopped ? +q.at || 0 : 0);
  toast(`Back to ${queueTitle(q)}.`);
}
function paintQueues() { paintPanel(); if (onNowPage() && !current()) pageNow(); } // (the panel paints Now Playing's side as well)
function earlierQueues(s, open) { // under what's playing (in its panel and on Now Playing) and on an empty deck: the queues you moved on from
  if (s && (!current() || current().id !== s.id)) return null;
  const list = earlier.filter((q) => q.queue.some((id) => S.byId.has(id)));
  if (!list.length) return null;
  return el("details", { class: "twin earlier", open: open || earlierOpen, ontoggle: (e) => { if (!open) earlierOpen = e.target.open; } }, el("summary", {}, `Earlier queues · ${list.length}`),
    el("div", { class: "tracks earlier-list" }, list.map((q) => {
      const stopped = S.byId.get(q.queue[q.i]), name = queueTitle(q);
      return el("div", { class: "track earlier-q" },
        el("button", { class: "track-go", type: "button", title: `Pick it up again${stopped ? ` at ${songName(stopped) || stopped.file}` : ""}`, onclick: () => resumeQueue(q) },
          el("span", { class: "q-name" }, name), el("span", { class: "q-sub" }, [stopped ? `at ${stopped.title || stopped.file}` : null, plural(q.size || q.queue.length, "song"), ago(q.when)].filter(Boolean).join(" · "))),
        el("button", { class: "track-x", type: "button", title: "Forget this queue", "aria-label": `Forget ${name}`, onclick: () => { earlier = earlier.filter((x) => x !== q); saveEarlier(); paintQueues(); } }, icon("x", 13)));
    })));
}
function step(d) {
  const size = P.queue.length, round = (n) => (P.repeat === "all" && size ? ((n % size) + size) % size : n); // round again
  let n = round(P.i + d);
  for (let k = 1; k < size && n >= 0 && n < size && !S.byId.has(P.queue[n]); k++) n = round(n + (d < 0 ? -1 : 1)); // past a song that has left the library since it was queued
  if (!size || n < 0 || n >= size || !S.byId.has(P.queue[n])) { if (d < 0 && current()) startOver(); else audio.pause(); return; } // nothing before the first song: it starts over, and the music doesn't stop
  P.i = n;
  loadCurrent();
  if (S.listen) { const card = document.querySelector(`.item[data-song="${current().id}"]`); if (card) card.scrollIntoView({ block: "center", behavior: "smooth" }); }
}
/* A play counts once you've really listened to half the song, or 4 minutes if that comes first. Seeking doesn't add to it. */
const heard = { secs: 0, at: null, counted: false };
let playsWarned = false;
function listenAgain() { heard.secs = 0; heard.at = null; heard.counted = false; }
const playedWords = (s) => (s.plays ? `${plural(s.plays, "time")}, last ${ago(s.played)}` : "Not yet");
let repeats = { id: "", n: 0 }; // the same song this many times running
function countListening() {
  const t = audio.currentTime, gap = heard.at === null ? 0 : t - heard.at;
  heard.at = t;
  if (audio.paused || audio.seeking || gap <= 0 || gap >= 2) return; // a jump or a stall isn't listening
  heard.secs += gap;
  const s = current();
  if (heard.counted || !s || !audio.duration || heard.secs < Math.min(240, (soundTo(s, audio) - soundFrom(s)) / 2)) return; // half of what is played: a long quiet start or end doesn't count
  heard.counted = true;
  post("/api/played", { id: s.id }).then((r) => {
    if (r.error) { if (!playsWarned) toast(r.error); playsWarned = true; return; }
    s.plays = r.plays; s.played = r.played;
    repeats = repeats.id === s.id ? { id: s.id, n: repeats.n + 1 } : { id: s.id, n: 1 };
    const now = new Date();
    if (s.plays === GOLD_PLAYS) toast(`${s.title || s.file} just went gold: ${GOLD_PLAYS} plays.`);
    else if (surprises.notes && repeats.n === 5) toast(Packs.words().notes.again);
    else if (surprises.notes && now.getHours() === 3 && store("curator-3am") !== now.toDateString()) { store("curator-3am", now.toDateString()); toast(Packs.words().notes.late); } // once a night
    document.querySelectorAll(`td[data-plays="${s.id}"]`).forEach((n) => { n.textContent = fmt(s.plays); });
    document.querySelectorAll(`dd[data-plays="${s.id}"]`).forEach((n) => { n.textContent = playedWords(s); });
    if ((S.meta.own_playlists || []).some((p) => isSmart(p) && (p.smart.rules.plays || p.smart.rules.heard || /^play/.test(p.smart.sort)))) indexLists(); // a smart playlist that goes by your plays takes this one into account
  });
}
/* A long quiet start or end: a song that opens or closes with a second or more of near silence starts where its sound does, and is over once its sound is, crossfade or not.
   Where the sound starts and ends is measured once per file, which isn't changed. Not on To check, where you hear each file just as it is. */
let skipQuiet = store("curator-quiet") !== "off", quietFor = ""; // quietFor: a song started from the top before it was measured, moved on to its sound once it is
const QUIET_LEAD = 0.3, QUIET_TAIL = 0.5; // how much of the quiet is kept, just before the sound and just after it
const quietOn = (s) => skipQuiet && P.label !== "To check" && !(s && s.checks && s.checks.length && stillOpen(s, NEEDS)); // a song with questions still open on To check plays whole, however it was started
const soundFrom = (s) => (quietOn(s) && s && s.edges && s.edges[0] > QUIET_LEAD ? s.edges[0] - QUIET_LEAD : 0); // where a song is started from
const soundTo = (s, deck) => (quietOn(s) && s && s.edges ? Math.min(deck.duration, s.edges[1] + QUIET_TAIL) : deck.duration); // where it's over
async function learnEdges(s) { // where its sound starts and ends: measured the first time it's needed, then kept
  if (!s || s.edges !== undefined || s.askedEdges) return;
  s.askedEdges = true;
  const r = await fetch(`/api/edges/${s.id}`, { cache: "no-store" }).then((x) => (x.ok ? x.json() : null)).catch(() => null);
  s.askedEdges = false;
  if (!r) return;
  const kept = S.byId.get(s.id) || s; // the library may have been read again while this was measured, and then these are new objects
  kept.edges = r.edges;
  if (quietFor !== s.id || current() !== kept) return;
  quietFor = "";
  const from = soundFrom(kept);
  if (!from || outgoing || dragging) return;
  if (audio.readyState < 1) resumeAt = from; // not loaded yet: it starts there when it is
  else if (audio.currentTime < from) audio.currentTime = from;
}
function quietEnd() { // all that's left of the song is quiet: what comes next comes now, just as at its end
  const s = current();
  if (!s || !s.edges || outgoing || audio.paused || audio.seeking || dragging || !isFinite(audio.duration) || audio.currentTime >= audio.duration || audio.currentTime < soundTo(s, audio)) return;
  audio.currentTime = audio.duration;
}
const again = new Map(); // songs asked for afresh after their sound failed partway (their file may have changed under them, as when a better copy is swapped in from a terminal): once each
const audioUrl = (s) => `/audio/${s.id}?v=${s.v}${again.has(s.id) ? `-${again.get(s.id)}` : ""}`; // the file's version is in the address, so the browser never mixes the sound of two copies of a song
function carryOn() { // the song that's on goes on from where it is, from its file as it is now (moved by a genre change, or a better copy swapped in): the same play, still counted as one
  const counted = { ...heard };
  loadCurrent(wanted, audio.currentTime);
  Object.assign(heard, counted, { at: null });
}
function followFile() { // the library was read again: if the song that's on has a new file now (a better copy swapped in, here or from a terminal, or moved to another genre), it goes on from there
  const s = current(), src = audio.getAttribute("src");
  if (s && src && src !== audioUrl(s)) carryOn();
}
function loadCurrent(autoplay = true, at = 0) {
  const s = current();
  if (!s) return;
  endFade();
  dragging = false; // a seek bar held across the change can't freeze the clock
  resumeAt = at || soundFrom(s); // set on every load, so a spot that was never reached can't land on the next song. From the top, a song starts where its sound does
  quietFor = at || s.edges !== undefined ? "" : s.id;
  wanted = !!autoplay;
  listenAgain();
  topUpRadio();
  matchLevel(s);
  audio.src = audioUrl(s);
  if (autoplay) audio.play().catch(() => {});
  showSong(s);
}
function showSong(s) { // everything on the page that goes with the song that's on
  if (acidFor === "next") acidFor = s.id;
  else if (acidFor && acidFor !== s.id) { acidFor = ""; paintAccent(); }
  setVibe(s);
  $("#np-title").textContent = s.title || s.file;
  $("#np-heart").hidden = false;
  $("#np-heart").dataset.heart = s.id;
  $("#np-heart").setAttribute("aria-label", `Favourite ${songName(s) || s.file}`);
  paintHearts();
  $("#np-title").title = songName(s);
  const from = P.label && fold(P.label).trim() !== fold(s.album).trim() ? P.label : ""; // the playlist or album it's playing from (its own album is there already)
  $("#np-artist").replaceChildren(...[artistLinks(s), [albumLink(s)], [from]].map((p) => p.filter(Boolean)).filter((p) => p.length).flatMap((p, i) => (i ? [" · ", ...p] : p))); // each name a link, its album a link, then where it's playing from
  const c = $("#np-cover");
  c.replaceChildren(); c.className = `cover${s.cover ? "" : " blank"}`;
  c.append(s.cover ? el("img", { src: coverUrl(s), alt: "" }) : whiteLabel(s));
  ["#play", "#prev", "#next", "#seek"].forEach((x) => ($(x).disabled = false));
  showPlace(audio.duration ? audio.currentTime / audio.duration : 0);
  paintWave();
  learnWave(S.byId.get(P.queue[P.i + 1])); // ready before it's needed
  const after = S.byId.get(P.queue[upNext()]);
  if (quietOn(s)) learnEdges(s); // where its sound starts and ends, and the next one's
  if (quietOn(after)) learnEdges(after);
  if ("mediaSession" in navigator) navigator.mediaSession.metadata = new MediaMetadata({ title: s.title, artist: s.artist, album: s.album, artwork: s.cover ? [{ src: coverUrl(s), sizes: "512x512" }] : [] });
  markPlaying();
  $(".np").classList.add("ready");
  ambient(s);
  followPlaying();
  if (onNowPage()) {
    const was = document.activeElement, typing = was && was.matches(".recipe-text") ? [was.selectionStart, was.selectionEnd, was.scrollTop] : null;
    pageNow();
    const box = typing && $(".recipe-text"); // the page was drawn again for the new song: a recipe being typed keeps the keyboard and its place, so the next keys aren't taken as shortcuts
    if (box) { box.focus(); box.setSelectionRange(typing[0], typing[1]); box.scrollTop = typing[2]; }
  }
  saveSpot();
  if (quickFollow) quickFollow(s);
}
/* Crossfade: near the end of a song the next one starts on the other deck and the two trade places. The fade goes by the new song's own clock, so a pause holds it and seeking ahead finishes it.
   Not while you're judging songs on To check, and not between songs of the same record, which may run into each other on purpose. */
const FADES = [0, 3, 6, 10];
let fadeSecs = FADES.includes(+store("curator-fade")) ? +store("curator-fade") : 0, fadeLength = 0, fadeTimer = 0, outgoing = null, outGain = 1, fadeIn = 1, fadeOut = 1, armedId = null;
const upNext = () => (P.i + 1 < P.queue.length ? P.i + 1 : P.repeat === "all" && P.queue.length > 1 ? 0 : -1);
function watchFade() {
  const n = upNext(), now = current(), next = S.byId.get(P.queue[n]);
  if (!fadeSecs || outgoing || P.repeat === "one" || P.label === "To check" || !now || !next || !isFinite(audio.duration) || soundTo(now, audio) - soundFrom(now) < fadeSecs * 2) return; // a song with less sound than two fades isn't faded
  if (now.album && fold(now.album).trim() === fold(next.album).trim()) return;
  const left = soundTo(now, audio) - audio.currentTime, deck = decks.find((d) => d !== audio);
  if (left > fadeSecs + 12) return;
  if (armedId !== next.id || deck.getAttribute("src") !== audioUrl(next)) { // ready a little ahead, so it can start the moment it's needed (and again if its file has changed meanwhile)
    armedId = next.id;
    if (quietOn(next)) learnEdges(next); // it may have become next only now (Play next, the queue moved): it's measured before it comes in
    deck.preload = "auto";
    deck.src = audioUrl(next);
    const from = soundFrom(next); // past its own quiet start
    if (from) deck.addEventListener("loadedmetadata", () => { if (armedId === next.id && deck.getAttribute("src") === audioUrl(next)) deck.currentTime = from; }, { once: true });
    return;
  }
  if (left <= fadeSecs && !audio.paused && !audio.seeking && !dragging && deck.readyState >= 3 && soundTo(next, deck) - deck.currentTime >= fadeSecs) startFade(n, deck); // (never into a song with less sound left than the fade)
}
function startFade(n, deck) {
  const was = current();
  outgoing = audio;
  outGain = volGain;
  audio = deck;
  armedId = null;
  fadeLength = Math.max(0.5, Math.min(fadeSecs, isFinite(outgoing.duration) ? soundTo(was, outgoing) - outgoing.currentTime : fadeSecs)); // never longer than what is left of the old song
  const coming = S.byId.get(P.queue[n]), want = soundFrom(coming);
  if (want > audio.currentTime + 0.5) audio.currentTime = want; // measured after it was readied: it still comes in past its quiet start
  const from = audio.currentTime; // where the new song comes in: its start, or where its sound starts
  fadeIn = 0;
  dragging = false; // a seek bar held across the change can't freeze the clock
  P.i = n;
  const s = current();
  resumeAt = 0;
  listenAgain();
  topUpRadio();
  matchLevel(s);
  audio.play().catch(() => {});
  showTime($("#dur"), clock(audio.duration));
  let far = 0; // the furthest the fade has got: seeking back in the new song never brings the old one back up
  fadeTimer = setInterval(() => {
    const part = (far = Math.max(far, Math.min(1, (audio.currentTime - from) / fadeLength)));
    fadeIn = Math.sin((part * Math.PI) / 2); // equal power: the two together stay as loud as one all the way through
    fadeOut = Math.cos((part * Math.PI) / 2);
    setVolume();
    if (part >= 1) endFade();
  }, 40);
  showSong(s); // after the fade is under way, so nothing that goes wrong while painting can leave the new song silent
}
function endFade() {
  if (!outgoing) return;
  clearInterval(fadeTimer);
  const old = outgoing;
  outgoing = null;
  fadeIn = fadeOut = 1;
  old.pause();
  old.removeAttribute("src");
  old.load();
  setVolume();
}
function paintFade() {
  const b = $("#fade"), then = FADES[(FADES.indexOf(fadeSecs) + 1) % FADES.length];
  b.classList.toggle("active", !!fadeSecs);
  b.setAttribute("aria-pressed", String(!!fadeSecs));
  b.dataset.secs = fadeSecs || "";
  b.title = `${fadeSecs ? `Crossfade: ${fadeSecs} seconds.` : "Crossfade is off."} Click for ${then ? `${then} seconds` : "no crossfade"}.`;
}
/* The kick: the low end of what's playing is watched as it plays, and each kick makes the green things glow for a moment.
   Off until you turn it on, because to be watched the sound has to go through the browser's audio path. That only gets connected once it's known to be running, so it can't silence the music. */
const GLOWING = ".btn.primary, .play-btn, .pill.on, .chip.on, .icon-btn.active, .nav.active svg, [data-song].playing .cover .over, .wave-done";
const calm = matchMedia("(prefers-reduced-motion: reduce)");
let kickOn = store("curator-kick") === "on", flashOn = store("curator-flash") === "on", sparkleOn = store("curator-sparkle") === "on", kickContext = null, kickLevel = null, hatLevel = null, kickWide = null, kickHear = null, kickFrame = 0, deckSources = [];
const kick = { slow: 0, prev: 0, last: 0, size: 0, volume: -1, moved: 0 }, hat = { slow: 0, prev: 0, last: 0, glint: 0, orb: 0 };
let deckGains = null, mixNode = null, masterGain = null; // the audio path, once it's wired: a level for each deck, the two together, then the volume slider
const HEARD_AT = 0.8; // the volume everything that listens was tuned at: where the slider starts
const hearUp = () => HEARD_AT / Math.max(0.04, +$("#vol").value); // (only before the audio path is wired) the meters hear the sound after the volume slider. So for them it's turned back to what it is at the usual volume, and a quiet room gets the same picture. Twenty times at most: below that there's next to nothing to hear
function soundSince(meter, samples) { // the sound since the last look, so a slow machine that looks less often doesn't miss what came in between
  let lastLook = 0;
  return () => {
    const now = performance.now(), want = Math.max(samples.length >> 2, Math.min(samples.length, Math.round(((now - lastLook) / 1000) * kickContext.sampleRate)));
    lastLook = now;
    meter.getFloatTimeDomainData(samples);
    let all = 0;
    for (let i = samples.length - want; i < samples.length; i++) all += samples[i] * samples[i];
    return Math.sqrt(all / want);
  };
}
async function wireSound() { // true once the sound is going through it and can be watched
  try {
    kickContext = kickContext || new AudioContext();
    if (kickContext.state !== "running") await Promise.race([kickContext.resume(), new Promise((r) => setTimeout(r, 400))]);
    if (kickContext.state !== "running") return false;
    if (!kickLevel) {
      const low = kickContext.createBiquadFilter(), meter = kickContext.createAnalyser(), high = kickContext.createBiquadFilter(), hatMeter = kickContext.createAnalyser(), wide = kickContext.createAnalyser(), hear = kickContext.createGain();
      hear.gain.value = hearUp(); // only what's watched goes through this. What you hear doesn't
      hear.connect(low);
      hear.connect(high);
      hear.connect(wide);
      kickHear = hear;
      low.type = "lowpass";
      low.frequency.value = 130; // the kick, and not much else
      meter.fftSize = 2048;
      low.connect(meter);
      high.type = "highpass";
      high.frequency.value = 7500; // the hi-hats and the top of the claps
      hatMeter.fftSize = 1024;
      high.connect(hatMeter);
      wide.fftSize = 2048; // the whole sound, for the effects
      wide.smoothingTimeConstant = 0.6;
      wide.minDecibels = -90;
      wide.maxDecibels = -15;
      kickWide = wide;
      const mix = kickContext.createGain(), master = kickContext.createGain(); // each deck on its own level, then the two together, and the slider last: the meters and a recording hear the mix
      deckGains = decks.map((d) => { const g = kickContext.createGain(); g.gain.value = deckLevel(d); g.connect(mix); return g; });
      master.gain.value = Math.max(0, Math.min(1, +$("#vol").value));
      mix.connect(master);
      master.connect(kickContext.destination);
      mix.connect(hear);
      mixNode = mix;
      masterGain = master;
      deckSources = decks.map((d, i) => { const source = kickContext.createMediaElementSource(d); source.connect(deckGains[i]); return source; });
      setVolume(); // the volume moves off the players onto the path at once: each player at full, its level on its gain
      kickContext.addEventListener("statechange", () => { if (kickContext.state === "suspended" && !audio.paused) kickContext.resume().catch(() => {}); });
      kickLevel = soundSince(meter, new Float32Array(2048));
      hatLevel = soundSince(hatMeter, new Float32Array(1024));
    }
    return true;
  } catch { return false; }
}
/* The mood of what's playing. The genre says which, and it changes the background and how a kick lands, never what's on the page. */
const FEEL = { "": { ms: 240, lift: 0.1, blur: 7 }, euphoric: { ms: 430, lift: 0.08, blur: 13, flash: 480 }, acid: { ms: 320, lift: 0.1, blur: 8, wobble: true }, hard: { ms: 130, lift: 0.24, blur: 4, flash: 150 },
  psy: { ms: 380, lift: 0.12, blur: 12, flash: 420, wobble: true, trip: true }, nightcore: { ms: 200, lift: 0.16, blur: 9, flash: 220, tones: ["#ffb7d5", "#96e4ff", "#cdb5ff"] } }; // how long a kick lasts, how bright, how far the light spreads. On psy each kick lands in the next color round; on nightcore, quick and bright, in the next of three pastels
const DRIFT = { euphoric: 0.7, acid: 1.15, hard: 1.7, psy: 1.4, nightcore: 1.3 }; // how fast the background turns
let tripHue = 280; // the color the next psychedelic kick lands in
const moodOf = (s) => genresOf(s).map((g) => Packs.moodOf(g)).find(Boolean) || ""; // the genre on the file first, then the others it's listed under
let vibesOn = store("curator-vibes") !== "off", vibe = "", moodStrength = Number.isFinite(parseFloat(store("curator-mood"))) ? Math.min(1, Math.max(0, parseFloat(store("curator-mood")))) : 0.6;
document.documentElement.style.setProperty("--mood", String(moodStrength));
/* The time of day, the season and the record's era change the look too: night is darker and more neon, dawn brings a sunrise (most of all on psytrance), evening is warm;
   a record from the seventies gets film grain, the eighties scanlines, the nineties a VHS wobble. In the pictures the season sends snow, petals, fireflies or leaves now and then,
   and a long session turns into a party, with more visitors. Settings, under Mood, turns the time and the era off. */
let followTime = store("curator-time") !== "off", followEra = store("curator-era") !== "off", listened = 0;
const hourNow = (d = new Date()) => { const hr = d.getHours(); return hr >= 22 || hr < 5 ? "night" : hr < 8 ? "dawn" : hr >= 18 ? "dusk" : "day"; };
const seasonNow = (d = new Date()) => { const m = d.getMonth(); return m === 11 || m <= 1 ? "winter" : m <= 4 ? "spring" : m <= 7 ? "summer" : "autumn"; };
const eraOf = (s) => { const y = +((s && s.year) || 0); return !y ? "" : y < 1980 ? "70s" : y < 1990 ? "80s" : y < 2000 ? "90s" : ""; };
function paintTime() {
  const hour = followTime ? hourNow() : "", era = followEra ? eraOf(current()) : "";
  document.body.dataset.hour = hour;
  document.body.dataset.era = era;
  if (FX && FX.when) FX.when({ hour, season: followTime ? seasonNow() : "", era, party: listened > 7200 ? 2 : listened > 2700 ? 1 : 0 });
}
let lastPlayed = performance.now();
setInterval(() => { // once a minute: how long you've been listening (a pause of ten minutes ends the party), and the time of day
  if (!audio.paused) { listened += 60; lastPlayed = performance.now(); } else if (listened && performance.now() - lastPlayed > 600000) listened = 0;
  paintTime();
}, 60000);
if ($("#fx")) $("#fx").after(el("div", { class: "era fx-era", "aria-hidden": "true" })); // the era's look over the pictures too, which cover the background in Full view
paintBehind(); // the picture's strength and blur behind the page, as they were kept
(() => { // a little film grain for the seventies, drawn once
  const c = el("canvas", { width: 128, height: 128 }), g = c.getContext("2d"), img = g.createImageData(128, 128);
  for (let i = 0; i < img.data.length; i += 4) { const v = Math.random() * 255; img.data[i] = img.data[i + 1] = img.data[i + 2] = v; img.data[i + 3] = 60; }
  g.putImageData(img, 0, 0);
  document.documentElement.style.setProperty("--grain", `url(${c.toDataURL()})`);
})();
function setVibe(s) {
  vibe = acidFor ? "acid" : (vibesOn && s && moodOf(s)) || "";
  document.body.dataset.vibe = vibe;
  paintTime();
  if (FX) { FX.mood(vibe); FX.song(s ? songName(s) || s.file : "", s ? genresOf(s).join(", ") : ""); }
  document.querySelectorAll(".ambient canvas").forEach((c) => c.getAnimations().forEach((a) => { if (a.animationName === "ambient-turn") a.updatePlaybackRate(DRIFT[vibe] || 1); }));
  if (vibe !== "acid" && vibe !== "psy") $("#play").style.filter = "";
}
/* Packs: a way to share how you've set the app up, and try how others have. The rules are in packs.js. */
const packSettingsNow = () => ({ surprises, ...forPack(fxShared, fxTuning, fxName), accent: store("curator-accent") || "", moodStrength, vibes: vibesOn, glow: kickOn, flash: flashOn, sparkle: sparkleOn, effect: fxName, morph: fxMorph });
function usePackSettings(s) {
  if (s.surprises) {
    store("curator-surprises", JSON.stringify({ ontop: surprises.ontop, ...s.surprises })); // (a pack does not say whether things may come over the app: that stays as it is on this device)
    surprises = readSurprises();
    danceAfter = performance.now() + waitFor("dance", true);
    bobAfter = performance.now() + waitFor("bob", true);
    logoAfter = performance.now() + waitFor("logo", true);
    visitAfter = performance.now() + waitFor("visitors", true);
  }
  if (s.tuning || s.effects) { usePackEffects(s); saveTuning(); } // the settings every effect shares, and each effect's own sliders
  if (s.accent !== undefined) { store("curator-accent", s.accent); paintAccent(); }
  if (s.moodStrength !== undefined) { moodStrength = s.moodStrength; store("curator-mood", String(moodStrength)); document.documentElement.style.setProperty("--mood", String(moodStrength)); }
  if (s.vibes !== undefined) { vibesOn = s.vibes; store("curator-vibes", vibesOn ? "on" : "off"); }
  if (s.glow !== undefined) setKick(s.glow);
  if (s.flash !== undefined) setFlash(s.flash);
  if (s.sparkle !== undefined) setSparkle(s.sparkle);
  if (s.effect !== undefined && (s.effect === "" || familyOf(s.effect))) setFx(s.effect);
  if (s.morph !== undefined) setMorph(s.morph, false);
  setVibe(current());
  startSound();
}
function packsSetting() {
  const box = el("div", { class: "card accent-setting" }), refresh = () => { setVibe(current()); paint(); };
  const picker = el("input", { type: "file", accept: ".json,application/json", hidden: true, onchange: async (e) => {
    const file = e.target.files[0];
    e.target.value = "";
    if (!file) return;
    if (file.size > Packs.FILE_LIMIT) return toast("That file is too big to be a pack.");
    const r = Packs.add(await file.text());
    if (r.error) return toast(r.error);
    toast(`Added ${r.pack.name}.`);
    refresh();
  } });
  const exportIt = () => modal("Export my setup", (m) => {
    const name = el("input", { type: "text", maxlength: 60, placeholder: "Name for the pack", "aria-label": "Name for the pack", autocomplete: "off", spellcheck: "false" }), by = el("input", { type: "text", maxlength: 60, placeholder: "Your name (optional)", "aria-label": "Your name", autocomplete: "off", spellcheck: "false" });
    const go = () => {
      if (!name.value.trim()) return name.focus();
      saveFile(`${name.value.trim().replace(/[^\w-]+/g, "-").replace(/^-+|-+$/g, "").toLowerCase() || "my"}.curator-pack.json`, JSON.stringify(Packs.make(name.value, by.value, packSettingsNow()), null, 2), "application/json");
      m.close();
      toast("Saved. Anyone with the app can import that file.");
    };
    return [name, by, el("div", { class: "modal-go" }, el("button", { class: "linkish", type: "button", onclick: () => m.close() }, "Cancel"), el("button", { class: "btn primary small", type: "button", onclick: go }, "Export"))];
  });
  const row = (p) => el("div", { class: "pack-row" },
    el("label", { class: "filter-check grow" }, el("input", { type: "checkbox", checked: p.on, "aria-label": `Use ${p.name}`, onchange: (e) => { Packs.toggle(p.id, e.target.checked); setVibe(current()); } }),
      el("span", {}, el("strong", {}, p.name), p.by ? ` by ${p.by}` : "", el("span", { class: "note pack-holds" }, Packs.summary(p)))),
    Object.keys(p.settings).length ? el("button", { class: "btn small", type: "button", title: "Replaces your settings with the ones in this pack", onclick: () => { usePackSettings(p.settings); toast(`Using the settings from ${p.name}.`); route(); } }, "Use its settings") : null,
    el("button", { class: "btn small", type: "button", onclick: () => { Packs.remove(p.id); refresh(); } }, "Remove"));
  function yourOwn() {
    const mine = Packs.mine(), w = mine.words, names = [...new Set(S.songs.flatMap(genresOf))].sort((a, b) => a.localeCompare(b));
    const news = el("textarea", { rows: 3, maxlength: 2000, "aria-label": "Your own cockpit news", placeholder: "One per line", spellcheck: "false" }, ((w.banter || {})[""] || []).join("\n"));
    const signs = el("textarea", { rows: 2, maxlength: 800, "aria-label": "Your own road signs", placeholder: "One per line, with / for a new line on the sign", spellcheck: "false" }, (w.signs || []).map((s) => s.lines.join(" / ")).join("\n"));
    const nothing = el("input", { type: "text", maxlength: 80, "aria-label": "When a search finds nothing", placeholder: Packs.words().empty.songs, value: (w.empty || {}).songs || "" });
    const cleared = el("input", { type: "text", maxlength: 80, "aria-label": "When To check is empty", placeholder: Packs.words().empty.check, value: (w.empty || {}).check || "" });
    const save = () => {
      const was = Packs.mine().words;
      Packs.setMine({ words: { ...was, banter: { ...(was.banter || {}), "": lines(news.value) }, signs: lines(signs.value).map((line) => ({ lines: line.split("/") })), empty: { ...(was.empty || {}), songs: nothing.value, check: cleared.value } }, genres: Packs.mine().genres });
    };
    [news, signs, nothing, cleared].forEach((field) => field.addEventListener("change", save));
    const moodOptions = (genre) => [["", `As it comes (${Packs.builtInMood(genre) || "no mood"})`], ["euphoric", "Euphoric"], ["acid", "Acid"], ["hard", "Hard"], ["psy", "Psychedelic"], ["nightcore", "Nightcore"], ["none", "No mood"]];
    const genreRow = (genre) => el("label", { class: "pack-genre" }, el("span", {}, genre), el("select", { "aria-label": `Mood for ${genre}`, onchange: (e) => { const genres = { ...Packs.mine().genres }; if (e.target.value) genres[genre] = e.target.value; else delete genres[genre]; Packs.setMine({ words: Packs.mine().words, genres }); setVibe(current()); } }, moodOptions(genre).map(([value, word]) => el("option", { value, selected: (mine.genres[genre] || "") === value }, word))));
    return [el("h3", { class: "pack-own" }, "Your own touches"), el("p", { class: "note" }, "These go into your export, and they stay yours when you remove a pack."),
      el("label", { class: "pack-field" }, el("span", {}, "Cockpit news"), news), el("label", { class: "pack-field" }, el("span", {}, "Road signs"), signs),
      el("label", { class: "pack-field" }, el("span", {}, "When a search finds nothing"), nothing), el("label", { class: "pack-field" }, el("span", {}, "When To check is empty"), cleared),
      names.length ? el("details", { class: "pack-genres" }, el("summary", {}, "Which mood each genre gets"), names.map(genreRow)) : null];
  }
  function paint() {
    const added = Packs.added();
    box.replaceChildren(...[el("h2", {}, "Packs"), el("p", { class: "note" }, "Share how you've set the app up, or try someone else's. A pack is a small file of words, numbers and colors, so it can't run anything on your computer."),
      el("div", { class: "actions pack-actions" }, el("button", { class: "btn small", type: "button", onclick: () => picker.click() }, icon("import", 14), "Import a pack"), el("button", { class: "btn small", type: "button", onclick: exportIt }, icon("export", 14), "Export my setup"), picker),
      added.length ? added.map(row) : null, yourOwn()].flat(Infinity).filter(Boolean));
  }
  paint();
  return box;
}
function surprisesSetting() {
  const box = el("div", { class: "card accent-setting" }), save = () => store("curator-surprises", JSON.stringify(surprises));
  const soonest = { dance: () => { danceAfter = performance.now() + waitFor("dance", true); }, bob: () => { bobAfter = performance.now() + waitFor("bob", true); }, logo: () => { logoAfter = performance.now() + waitFor("logo", true); }, visitors: () => { visitAfter = performance.now() + waitFor("visitors", true); } };
  const slider = (label, min, max, step, value, words, change) => {
    const shown = el("span", { class: "fx-value" }, words(value));
    return el("label", { class: "fx-knob surprise-knob" }, el("span", {}, label), el("input", { type: "range", min, max, step, value, oninput: (e) => { change(+e.target.value); shown.textContent = words(+e.target.value); save(); } }), shown);
  };
  const percent = (v) => `${Math.round(v * 100)}%`, seconds = (v) => `${v} s`;
  const one = (key, name, about, tryIt) => {
    const how = surprises[key];
    return el("div", { class: "surprise" },
      el("div", { class: "surprise-head" }, el("div", { class: "grow" }, el("strong", {}, name), el("div", { class: "note" }, about)), el("button", { class: "btn small", type: "button", onclick: tryIt }, "Try it")),
      el("div", { class: "pills", role: "group", "aria-label": `How often: ${name}` }, [...OFTEN_WORDS, ...(key === "bob" ? [["always", "Always"]] : [])].map(([value, word]) => el("button", { class: `chip${how.often === value ? " on" : ""}`, type: "button", "aria-pressed": String(how.often === value), onclick: () => { how.often = value; soonest[key](); save(); startSound(); paint(); } }, word))),
      how.often === "off" || how.strength === undefined ? null : [slider("Strength", 0.3, 2, 0.05, how.strength, percent, (v) => { how.strength = v; }), how.often === "always" ? null : slider("Length", 2, 30, 0.5, how.secs, seconds, (v) => { how.secs = v; })]);
  };
  const tick = (key, words) => el("label", { class: "filter-check surprise-tick" }, el("input", { type: "checkbox", checked: surprises[key], onchange: (e) => { surprises[key] = e.target.checked; save(); if (key === "ontop") { if (e.target.checked) startSound(); else sendAway(); } } }), words); // (with "Things on top" turned off, whoever is over the app leaves at once; turned on again, the kick is listened for again, as when a how-often is pressed)
  function paint() {
    if (calm.matches) return box.replaceChildren(el("h2", {}, "Surprises"), el("p", { class: "note" }, "Your computer is set to show less motion, so none of these happen."));
    const changed = JSON.stringify(surprises) !== JSON.stringify(SURPRISE_DEFAULTS);
    box.replaceChildren(el("h2", {}, "Surprises"), el("p", { class: "note" }, "Things that happen by themselves now and then, on the kick of whatever's playing."),
      one("dance", "The dance", "The whole app dances for a few seconds.", letsDance),
      one("bob", "Bobbing", "Everything nods to the kick for a few seconds.", letsBob),
      one("logo", "The logo and name", "A spin, a scratch, a wave through the letters, a glint, a neon flicker, a shuffle.", logoTrick),
      one("visitors", "Visitors", "Somebody drops by the app itself: a saucer borrows a cover and gives it back, a face peeks over the play bar, a cow gets taken from it, a little one hangs on a thread from the top, an astronaut or a jellyfish floats past, a little window pops up in a corner for a moment. On nightcore a lucky cat waves over the play bar, a paper crane flies by.", tryVisit),
      el("div", { class: "surprise-ontop" }, tick("ontop", "Things on top"), el("p", { class: "note" }, "What comes in front in the pictures may also come over the app, not only in Full view: the visitors above, and now and then a few falling leaves, snowflakes, petals or fireflies for the season, a glass shape, or on nightcore petals on the wind and a sparkle star. Over the app they are rare, one at a time and gone in a few seconds, and they leave at once when the mouse comes near or a finger taps them. With this off, nothing comes over the app at all, not even the smiley that typing acid rolls along the play bar: they stay in the pictures. Full view is the same either way.")),
      tick("clock", "Jokes on the clock: 303 at 3:03 on acid tracks, and 11 at full volume"),
      tick("notes", "Small notes: late at night, or the same song over and over"),
      tick("falling", "Small records falling when To check is cleared"),
      el("p", { class: "note surprise-foot" }, "Who visits the effects themselves is under Adjust, on Now Playing, for each one."),
      el("button", { class: "btn small", type: "button", disabled: !changed, onclick: () => { surprises = JSON.parse(JSON.stringify(SURPRISE_DEFAULTS)); save(); soonest.dance(); soonest.bob(); soonest.logo(); soonest.visitors(); startSound(); paint(); } }, "Back to default"));
  }
  paint();
  return box;
}
function vibeSetting() {
  return el("div", { class: "card accent-setting" }, el("h2", {}, "Mood"), el("p", { class: "note" }, "The background, the way a kick lands and who visits change with the genre of what's playing: softer for trance, yellow for acid, darker and quicker for hardcore, every color at once for goa and psytrance, pastel stars and petals for nightcore. An effect covers the background, so it shows best with no effect on."),
    el("label", { class: "filter-check vibe-note" }, el("input", { type: "checkbox", checked: vibesOn, onchange: (e) => { vibesOn = e.target.checked; store("curator-vibes", vibesOn ? "on" : "off"); setVibe(current()); } }), "Let the look follow the music"),
    el("label", { class: "filter-check vibe-note" }, el("input", { type: "checkbox", checked: followTime, onchange: (e) => { followTime = e.target.checked; store("curator-time", followTime ? "on" : "off"); paintTime(); } }), "Follow the time of day and the season: darker late at night, a sunrise at dawn, snow in winter"),
    el("label", { class: "filter-check vibe-note" }, el("input", { type: "checkbox", checked: followEra, onchange: (e) => { followEra = e.target.checked; store("curator-era", followEra ? "on" : "off"); paintTime(); } }), "Give older records the look of their time: film grain, scanlines, a VHS wobble"),
    (() => { const shown = el("span", { class: "fx-value" }, `${Math.round(moodStrength * 100)}%`); return el("label", { class: "fx-knob vibe-note" }, el("span", {}, "Strength of the background"), el("input", { type: "range", min: 0, max: 1, step: 0.05, value: moodStrength, oninput: (e) => { moodStrength = +e.target.value; store("curator-mood", String(moodStrength)); document.documentElement.style.setProperty("--mood", String(moodStrength)); shown.textContent = `${Math.round(moodStrength * 100)}%`; } }), shown); })());
}
function glow(strength) { // soft and over quickly. Each runs by itself, so nothing is redrawn between kicks
  const feel = FEEL[vibe], light = feel.trip ? `hsl(${(tripHue = (tripHue + 47) % 360)} 95% 62%)` : feel.tones ? feel.tones[(feel.next = ((feel.next || 0) + 1) % feel.tones.length)] : "var(--accent)"; // (feel.next: which of its pastels the next kick takes)
  const rest = "brightness(1) drop-shadow(0 0 0 transparent)", peak = `brightness(${1 + feel.lift + 0.14 * strength}) drop-shadow(0 0 ${feel.blur}px ${light})`, again = `brightness(${1 + feel.lift / 2}) drop-shadow(0 0 ${feel.blur / 2}px ${light})`;
  document.querySelectorAll(GLOWING).forEach((n) => n.animate({ filter: feel.wobble ? [peak, rest, again, rest] : [peak, rest] }, { duration: feel.ms, easing: "ease-out" }));
}
function dropMoment() { // the beat's back after a break: one big one, and the orb jumps
  if (kickOn) glow(1.6);
  if (flashOn) flashBackground(1.6);
  if (!calm.matches) $("#play").animate([{ transform: "scale(1)" }, { transform: "scale(1.18)", offset: 0.25 }, { transform: "scale(1)" }], { duration: 700, easing: "ease-out" });
}
function flashBackground(strength) { // its own switch, because the whole window moving is a lot more noticeable than a few buttons
  const time = { duration: FEEL[vibe].flash || 300, easing: document.body.classList.contains("gentle") ? "steps(4, end)" : "ease-out" }, scrim = $(".ambient.lit .ambient-scrim"); // a slow machine can only redraw the whole window a few times, so there it fades in steps
  if (scrim) scrim.animate({ opacity: [0.86 - 0.1 * strength, 1] }, time); // the cover's colors come through a little more
  else $(".ambient-flash").animate({ opacity: [0.5 + 0.5 * strength, 0] }, time); // a song with no cover has no colors to bring out
  if (fxShowing()) $("#fx").animate({ filter: [FX.filterAt(1.12 + 0.22 * strength), FX.filterAt(1)] }, time); // an effect covers the background, so it takes the flash too
}
/* The dance: every so often, for a few seconds, the app loses itself in the music. It comes by itself now and then, and typing "dance" starts it whenever you like. */
const DANCERS = [ // who joins in, how far each moves, how long each waits for the one before it, and how many may join
  { who: ".nav svg", up: 4, rock: 7, wait: 18 },
  { who: ".logo", up: 2, rock: 18 },
  { who: ".buttons .icon-btn, .vol .icon-btn", up: 3, rock: 5, wait: 20 },
  { who: "#cur .digit, #dur .digit", up: 2, wait: 16 },
  { who: "#np-cover", rock: 5 },
  { who: "#view .cover:not(.now-stage .cover), .drawer .cover", up: 5, rock: 2.5, wait: 14, most: 36 },
  { who: "#view .chip, #view .pill, #view .btn", up: 3, rock: 2, wait: 12, most: 30 },
  { who: ".now-info h1 .letter", up: 9, rock: 6, wait: 24, most: 90 },
  { who: ".now-info .eyebrow, .now-info .by, .now-about", up: 4, wait: 60 },
  { who: ".now-stage .tonearm", up: 4, rock: 1.5 },
  { who: ".now-stage .sleeve", pump: 0.018 },
  { who: ".col", grow: "1 {}", most: 60 }, // the charts jump like a graphic equalizer
  { who: ".rank .bar", grow: "{} 1", most: 30 },
  { who: ".gauge-ring", pump: 0.035 },
];
const HOW_OFTEN = { dance: { rare: [25, 50], some: [10, 25], often: [4, 10] }, bob: { rare: [8, 15], some: [2, 6], often: [0.7, 2] }, logo: { rare: [8, 20], some: [2.5, 7], often: [0.7, 2] }, visitors: { rare: [12, 30], some: [4, 10], often: [1.5, 4] } }; // minutes between them, at random within the range
const OFTEN_WORDS = [["off", "Never"], ["rare", "Rarely"], ["some", "Sometimes"], ["often", "Often"]];
const SURPRISE_DEFAULTS = { dance: { often: "rare", strength: 1, secs: 6.5 }, bob: { often: "some", strength: 1, secs: 8 }, logo: { often: "some" }, visitors: { often: "some" }, clock: true, notes: true, falling: true, ontop: true }; // (ontop: "Things on top", whether anything may come over the app itself)
function readSurprises() { // Settings, under Surprises. Anything missing or odd is the default
  let saved;
  try { saved = JSON.parse(store("curator-surprises") || "{}"); } catch { saved = {}; }
  if (!saved || typeof saved !== "object") saved = {};
  const out = JSON.parse(JSON.stringify(SURPRISE_DEFAULTS));
  for (const key of ["dance", "bob", "logo", "visitors"]) {
    const one = saved[key] || {};
    if (one.often === "off" || HOW_OFTEN[key][one.often] || (key === "bob" && one.often === "always")) out[key].often = one.often;
    if (key === "logo" || key === "visitors") continue;
    if (Number.isFinite(one.strength)) out[key].strength = Math.min(2, Math.max(0.3, one.strength));
    if (Number.isFinite(one.secs)) out[key].secs = Math.min(30, Math.max(2, one.secs));
  }
  for (const key of ["clock", "notes", "falling", "ontop"]) if (typeof saved[key] === "boolean") out[key] = saved[key];
  return out;
}
let surprises = readSurprises();
function waitFor(key, first) { // the first one of a visit comes sooner
  const range = HOW_OFTEN[key][surprises[key].often];
  if (!range) return Infinity;
  const [low, high] = first ? [range[0] * 0.25, range[1] * 0.4] : range;
  return (low + Math.random() * (high - low)) * 60000;
}
let danceAfter = performance.now() + waitFor("dance", true), bobAfter = performance.now() + waitFor("bob", true), logoAfter = performance.now() + waitFor("logo", true), logoTurn = Math.floor(Math.random() * 6), bobUntil = 0, danceUntil = 0, danceBeat = 0, danceMoved = 0, danceTimer = 0;
let visitAfter = performance.now() + waitFor("visitors", true), visitTurn = Math.floor(Math.random() * 6), sentKind = "", rolling = null; // sentKind: whoever the mouse last sent away (not the next to come). rolling: acid's smiley, while it rolls along the play bar
const mouseAt = { clientX: 0, clientY: 0, pointerType: "mouse", here: false }; // where the mouse lies on the page (here: it is over the window), so that a visitor who comes to a mouse lying still leaves too. One thing, kept: nothing is made as the mouse moves
const onScreen = (n) => { const r = n.getBoundingClientRect(); return r.width > 0 && r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth; };
function danceTitle(on) { // the song's name comes apart into letters for the dance, and goes back together after
  const h = $(".now-info h1");
  if (!h) return;
  if (!on) {
    if (h.dataset.whole === undefined) return;
    h.textContent = h.dataset.whole;
    delete h.dataset.whole;
    h.removeAttribute("aria-label");
    return;
  }
  if (h.dataset.whole !== undefined) return;
  const text = h.textContent;
  h.dataset.whole = text;
  h.setAttribute("aria-label", text);
  h.replaceChildren(...text.split(/(\s+)/).filter(Boolean).map((part) => (/\s/.test(part) ? part : el("span", { class: "word" }, [...part].map((c) => el("span", { class: "letter" }, c))))));
}
function startDance(now) {
  const lasts = surprises.dance.secs * 1000;
  danceUntil = now + lasts;
  danceBeat = 0;
  danceTitle(true);
  clearTimeout(danceTimer);
  danceTimer = setTimeout(endDance, lasts + 300);
}
function endDance() { // and not again for a good while
  danceUntil = 0;
  danceAfter = performance.now() + waitFor("dance");
  danceTitle(false);
}
function dance(now, hit) {
  if (calm.matches) return;
  if (!danceUntil) {
    if (now < danceAfter || hit < 0.4) return;
    startDance(now);
  }
  if (now > danceUntil) return;
  danceMoved = now;
  const power = (0.7 + 0.5 * hit) * surprises.dance.strength, few = document.body.classList.contains("gentle"), together = danceBeat % 8 >= 4; // four beats as a wave, then four all at once
  for (const { who, up = 0, rock = 0, pump = 0, grow = "", wait = 0, most = 60 } of DANCERS) {
    let n = 0;
    for (const it of document.querySelectorAll(who)) {
      if (n >= (few ? Math.min(most, 12) : most)) break;
      if (!onScreen(it)) continue;
      const side = (n + danceBeat) % 2 ? 1 : -1, moves = {};
      if (up) moves.translate = ["0 0", `0 ${(-up * power).toFixed(1)}px`, "0 0"]; // these three leave the transforms that hovering and the sleeves use alone
      if (rock) moves.rotate = ["0deg", `${(side * rock * power).toFixed(1)}deg`, "0deg"];
      if (pump) moves.scale = ["1", (1 + pump * power).toFixed(3), "1"];
      if (grow) moves.scale = ["1 1", grow.replace("{}", (1 + Math.random() * 0.34 * power).toFixed(3)), "1 1"];
      it.animate(moves, { duration: 280, delay: together ? 0 : n * wait, easing: few ? "steps(4, end)" : "ease-out" });
      n++;
    }
  }
  danceBeat++;
}
function letsDance() {
  if (calm.matches) return;
  if (audio.paused) return toast("Put some music on first.");
  startDance(performance.now());
  startSound();
}
function letsBob() {
  if (calm.matches) return;
  if (audio.paused) return toast("Put some music on first.");
  bobUntil = performance.now() + surprises.bob.secs * 1000;
  startSound();
}
/* The logo and the name have tricks of their own: one at a time, every so often, and a different one each time. */
const LOGO_TRICKS = [
  () => $(".logo").animate({ rotate: ["0deg", "1080deg"] }, { duration: 1900, easing: "cubic-bezier(.12,.7,.25,1)" }), // a spin that slows down
  () => $(".logo").animate({ rotate: ["0deg", "-42deg", "24deg", "-34deg", "12deg", "0deg"] }, { duration: 950, easing: "ease-in-out" }), // a scratch
  () => document.querySelectorAll(".brand-letter").forEach((letter, i) => letter.animate({ translate: ["0 0", "0 -6px", "0 0"] }, { duration: 340, delay: i * 55, easing: "ease-out" })), // a wave through the name
  () => { // a glint running along it
    document.querySelectorAll(".brand-letter").forEach((letter, i) => letter.animate({ color: ["var(--ink)", "#fff", "var(--ink)"], textShadow: ["0 0 0 transparent", "0 0 9px var(--accent)", "0 0 0 transparent"] }, { duration: 320, delay: i * 45, easing: "ease-out" }));
    glintOn($(".logo"), 32, 22, 20);
  },
  () => { // one letter going, like an old neon sign
    const letters = document.querySelectorAll(".brand-letter");
    letters[Math.floor(Math.random() * letters.length)].animate({ opacity: [1, 0.2, 1, 0.12, 0.85, 0.25, 1] }, { duration: 1000, easing: "steps(6, end)" });
  },
  () => { // the letters shuffle and settle, like a station board
    const letters = [...document.querySelectorAll(".brand-letter")], word = letters.map((l) => l.textContent);
    let step = 0;
    const flip = setInterval(() => {
      step++;
      letters.forEach((l, i) => { l.textContent = i < step / 2 ? word[i] : String.fromCharCode(97 + Math.floor(Math.random() * 26)); });
      if (step >= word.length * 2) { clearInterval(flip); letters.forEach((l, i) => { l.textContent = word[i]; }); }
    }, 55);
  },
];
function logoTrick() {
  if (!calm.matches) LOGO_TRICKS[logoTurn++ % LOGO_TRICKS.length]();
}
function logoNow(now, hit) {
  if (calm.matches || danceUntil || now < logoAfter || hit < 0.3) return;
  logoAfter = now + waitFor("logo");
  logoTrick();
}
setInterval(() => { if (audio.paused && !document.hidden) logoNow(performance.now(), 1); }, 15000); // with nothing playing there's no kick to wait for
function bobbing(now, hit) { // every few minutes, for a few seconds, everything nods along with the kick. Not while the dance is on
  if (calm.matches || danceUntil) return;
  if (surprises.bob.often === "always") return bobToTheKick(hit);
  if (!bobUntil) {
    if (now < bobAfter || hit < 0.3) return;
    bobUntil = now + surprises.bob.secs * 1000;
  }
  if (now > bobUntil) {
    bobUntil = 0;
    bobAfter = now + waitFor("bob");
    return;
  }
  bobToTheKick(hit);
}
function bobToTheKick(strength) { // everything nods together, a little. The controls always, and as many covers as there's room for
  const few = document.body.classList.contains("gentle"), up = ((1.6 + 2.4 * strength) * surprises.bob.strength).toFixed(1), moves = { translate: ["0 0", `0 -${up}px`, "0 0"] }, time = { duration: Math.max(200, FEEL[vibe].ms), easing: few ? "steps(3, end)" : "ease-out" };
  document.querySelectorAll(".nav svg, .buttons .icon-btn, .play-btn, .vol .icon-btn, #np-cover").forEach((it) => { if (onScreen(it)) it.animate(moves, time); });
  let covers = few ? 6 : 30;
  for (const it of document.querySelectorAll("#view .cover:not(.now-stage .cover), .drawer .cover")) {
    if (!covers) break;
    if (onScreen(it)) { it.animate(moves, time); covers--; }
  }
}
function setKick(on) { // from the play bar, or a pack
  kickOn = on;
  store("curator-kick", on ? "on" : "off");
  paintKick();
  startSound();
}
function setFlash(on) {
  flashOn = on;
  store("curator-flash", on ? "on" : "off");
  paintKick();
  startSound();
}
function setSparkle(on) {
  sparkleOn = on;
  store("curator-sparkle", on ? "on" : "off");
  paintKick();
  startSound();
}
function findKick(now) { // how strong, 0 to 1, or -1 if this moment isn't a kick
  const level = kickLevel(), ago = now - kick.last, hit = level > kick.prev * 1.1 && level > kick.slow * 1.3 && level > 0.003 && (ago > 250 || (ago > 70 && level > kick.size * 1.5)); // 250 ms: the bass note between two kicks isn't one. Unless it's half as big again as what was taken for the last kick: then that was a small sound just ahead of the real one
  kick.slow = kick.slow ? kick.slow + (level - kick.slow) * 0.03 : level; // what's usual just now, so it works at any volume
  kick.prev = level;
  if (ago <= 70) kick.size = Math.max(kick.size, level); // how big the last one got
  if (!hit) return -1;
  kick.last = now;
  kick.size = level;
  return Math.min(1, level / kick.slow - 1.3);
}
function lowNow(now) { // how big the low end is just now as the song has it, not as loud as it's playing: the meter hears the volume too. 0 while that can't be told: two songs crossing, the volume moving, or next to none
  const heard = deckGains ? deckLevel(audio) * HEARD_AT : audio.volume * hearUp(); // how much of the song reaches the meter: even volume and a fade do, the slider doesn't
  if (heard !== kick.volume) { kick.volume = heard; kick.moved = now; }
  return !outgoing && heard > 0.02 && now - kick.moved > 300 ? kick.prev / heard : 0;
}
function findHat(now) { // the same idea at the very top of the sound. They come much quicker than kicks, so the gap allowed is short
  const level = hatLevel(), hit = level > hat.prev * 1.2 && level > hat.slow * 1.2 && level > 0.0012 && now - hat.last > 70;
  hat.slow = hat.slow ? hat.slow + (level - hat.slow) * 0.04 : level;
  hat.prev = level;
  if (!hit) return -1;
  hat.last = now;
  return Math.min(1, (level / hat.slow - 1.2) / 1.5);
}
function glintOn(host, left, top, size) { // a tiny star of light, reused
  const spark = host.querySelector(":scope > .spark") || host.appendChild(el("i", { class: "spark" }));
  spark.style.left = `${left}%`;
  spark.style.top = `${top}%`;
  spark.style.setProperty("--spark", `${size}px`);
  spark.animate({ opacity: [1, 0], transform: ["scale(1) rotate(0deg)", "scale(.2) rotate(45deg)"] }, { duration: 230, easing: "ease-out" });
}
function sparkle(now, strength) { // far too many of these for anything bigger: the dots in the clock tick, and the better ones catch the light on the record and the orb
  document.querySelectorAll("#cur .colon .on").forEach((dot) => dot.animate({ opacity: [0.2, 1] }, { duration: 110, easing: "ease-out" }));
  if (strength > 0.12 && now - hat.glint > 200) {
    hat.glint = now;
    document.querySelectorAll(".sleeve.now .disc").forEach((disc) => { const at = (Math.random() * 130 - 65) * (Math.PI / 180), out = 30 + Math.random() * 17; glintOn(disc, 50 + Math.cos(at) * out, 50 + Math.sin(at) * out, 13 + 16 * strength); });
  }
  if (strength > 0.4 && now - hat.orb > 620) {
    hat.orb = now;
    glintOn($("#play"), 27 + Math.random() * 14, 18 + Math.random() * 8, 14 + 7 * strength);
  }
}
const glowing = () => (kickOn || flashOn || sparkleOn || surprises.dance.often !== "off" || surprises.bob.often !== "off" || surprises.logo.often !== "off" || (surprises.visitors.often !== "off" && surprises.ontop) || danceUntil > performance.now() || bobUntil > performance.now()) && !calm.matches; // any of them needs to hear the music
/* The song's moment on the background: how euphoric (flow.lift) and how intense (flow.heat) this part of the song is, next to what is usual for it, and how open a 303's filter is
   (flow.acidKnob out of flow.acidOn, while a line plays), from the effects' ears. They are written onto the background box as --lift, --heat and --open, for hifi.css: a warm light from above
   in a euphoric part, deeper edges in an intense one (the hard mood's own vignette deepens instead), and the acid glow rising as the filter opens. At most four times a second (once in the
   gentle look), and only when one has moved by more than 0.02: the CSS eases them over a second and a half. With the music stopped, the look not following the music, or less motion asked for,
   they rest (0, 0 and 0.5). */
const songLook = (() => {
  const shown = { "--lift": 0, "--heat": 0, "--open": 0.5 };
  let box = null, last = -1e9;
  const put = (name, v, rest) => { if (Math.abs(v - shown[name]) > 0.02 || (v === rest && v !== shown[name])) { shown[name] = v; box.style.setProperty(name, v.toFixed(2)); } };
  return (flow, now) => {
    if (flow && now - last < (document.body.classList.contains("gentle") ? 1000 : 250)) return; // the rest is let through at once: it may be the last call before the music stops asking
    last = now;
    box = box || $(".ambient");
    if (!box) return;
    const on = !!flow && vibesOn && !calm.matches, acid = on ? flow.acidOn ?? 0 : 0; // (acidOn and acidKnob come with the 303 for every picture: until then the glow stays where it is)
    put("--lift", on ? flow.lift || 0 : 0, 0);
    put("--heat", on ? flow.heat || 0 : 0, 0);
    put("--open", acid > 0.5 ? Math.min(1, (flow.acidKnob ?? 0) / acid) : 0.5, 0.5);
  };
})();
const visiting = () => !!FX && FX.visiting(); // somebody on the app itself, who keeps moving even with the music stopped
function soundFrame(now) {
  kickFrame = 0;
  const hearing = !!kickLevel && !audio.paused, picture = fxShowing() && (hearing || onNowPage()), guests = visiting(); // on the other pages it only moves while there's music
  const going = !document.hidden && ((glowing() && hearing) || picture || guests); // whether this goes on to the next frame
  songLook(FX && hearing && going ? FX.flow() : null, now); // the song's moment on the background, at rest once the music stops or once nothing asks for the sound (it would not move again till then)
  if (!going) return;
  kickFrame = requestAnimationFrame(soundFrame);
  const hit = hearing ? findKick(now) : -1, tick = hearing ? findHat(now) : -1, low = hearing ? lowNow(now) : 0;
  if (FX && hearing && !(picture || guests)) FX.frame(now, kickWide, hit, tick, false, low, audio.currentTime); // no picture to draw, but it still follows how the song is going
  const flow = FX && hearing ? FX.flow() : null, lift = flow ? 0.6 + 0.8 * flow.intensity : 1; // softer in a calm part, harder in a drop
  if (hit >= 0 && glowing()) {
    if (kickOn) glow(Math.min(1.5, hit * lift));
    if (flashOn) flashBackground(Math.min(1.5, hit * lift));
  }
  if (flow && flow.dropHit && glowing()) dropMoment();
  if (tick >= 0 && sparkleOn && !calm.matches) sparkle(now, tick);
  if (hit >= 0) dance(now, hit);
  else if (danceUntil && now - danceMoved > 640) dance(now, 0.4); // a quiet passage: it keeps time by itself
  if (hit >= 0) bobbing(now, hit);
  if (hit >= 0) logoNow(now, hit);
  if (hit >= 0) visitNow(now, hit);
  if (picture || guests) FX.frame(now, hearing ? kickWide : null, hit, tick, picture, low, audio.currentTime); // where the song is, last: the effects keep the beat by the song's own time, so a pause or a seek does not throw it off
  if (picture && hearing) countUsed(now); // how long each style is shown with music (curator-fx-used)
  if ((guests || rolling) && mouseAt.here) shooAt(mouseAt, "still"); // a mouse lying still: whoever has come to it over the app leaves, as if it had just moved there (see "Things on top"); acid's smiley on the play bar too
}
async function startSound() {
  if (!glowing() && !fxShowing() && !visiting()) return;
  if (!audio.paused) await wireSound(); // only with the music playing: a picture can draw without it, and a browser won't start sound by itself
  if (!kickFrame && ((glowing() && kickLevel && !audio.paused) || fxShowing() || visiting())) kickFrame = requestAnimationFrame(soundFrame);
}
/* Visitors on the app itself, drawn by effects.js: this says who can come, given what's on the page, and where. */
function coverToBorrow() { // a cover that can be seen whole and isn't tiny, best of all with room above it for a saucer
  const seen = [...document.querySelectorAll("#np-cover, #view .cover, .drawer .cover")].map((c) => [c, c.getBoundingClientRect()]).filter(([c, r]) => r.width >= 56 && r.height >= 56 && r.top > 120 && r.bottom < innerHeight && r.left >= 0 && r.right <= innerWidth && !c.closest("dialog") && (c.id !== "np-cover" || current()));
  const roomy = seen.filter(([, r]) => r.top > 240), from = roomy.length ? roomy : seen;
  return from.length ? from[Math.floor(Math.random() * from.length)][0] : null;
}
function visitApp(kind) { // says whether somebody came
  if (!FX || !surprises.ontop || calm.matches || fxFull || document.hidden || S.setup || $("dialog[open]") || visiting() || rolling) return false; // (never with "Things on top" off, and only ever one at a time: not while a smiley is rolling either)
  const deck = $(".player").getBoundingClientRect(), page = view.getBoundingClientRect(), cover = coverToBorrow();
  const light = document.documentElement.dataset.theme === "light", season = followTime ? { winter: "snow", spring: "petals", autumn: "leaves", summer: hourNow() === "night" && !light ? "fireflies" : "" }[seasonNow()] : ""; // the season's falling things (fireflies only on a summer night, and only on a dark page, where they can be seen)
  const can = { borrow: !!cover, peek: deck.top > 260, abduct: deck.top > 320, dangle: page.width > 260, astronaut: true, jelly: true, smiley: vibe === "acid", eye: vibe === "psy" && deck.top > 260, neko: vibe === "nightcore" && deck.top > 260, popup: page.width > 320, crane: vibe === "nightcore",
    fall: !!season, shape: !light, sakura: vibe === "nightcore", kira: vibe === "nightcore" && deck.top > 260 }; // and the pictures' own front things: the season's falling things, a glass shape (lines of light, so only on a dark page), nightcore's petals on the wind and its sparkle star
  if (sentKind) can[sentKind] = false; // whoever the mouse sent away last is not the next to come
  const order = vibe === "nightcore" ? ["neko", "popup", "crane", "sakura", "borrow", "neko", "kira", "crane", "dangle", "popup", "fall", "astronaut"] : vibe === "euphoric" ? ["jelly", "borrow", "fall", "dangle", "jelly", "peek", "popup", "shape", "astronaut", "abduct"] : vibe === "acid" ? ["smiley", "borrow", "peek", "fall", "smiley", "dangle", "popup", "abduct", "shape", "astronaut"]
    : vibe === "psy" ? ["eye", "jelly", "borrow", "fall", "eye", "dangle", "popup", "shape", "astronaut", "abduct"] : ["borrow", "peek", "fall", "dangle", "popup", "abduct", "shape", "astronaut", "jelly"]; // a little window once in a while in every mood (nightcore's come more often), and the falling things and a glass shape once each time round
  let pick = kind && can[kind] ? kind : "";
  for (let i = 0; !pick && i < order.length; i++) { const k = order[(visitTurn + i) % order.length]; if (can[k]) { pick = k; visitTurn += i + 1; } }
  if (!pick) return false;
  if (pick === "smiley") { rollSmiley(true); sentKind = ""; return true; } // acid's own: it rolls along the play bar
  const over = { top: page.top, floor: deck.top, left: page.left, right: page.right, style: season, mouse: mouseAt.here ? [mouseAt.clientX, mouseAt.clientY] : null }, places = { fall: over, sakura: over, kira: over, shape: over, borrow: { element: cover }, peek: { floor: deck.top, left: page.left, right: page.right }, eye: { floor: deck.top, left: page.left, right: page.right }, neko: { floor: deck.top, left: page.left, right: page.right }, popup: over, abduct: { floor: deck.top, left: page.left, right: page.right }, dangle: { left: page.left, right: page.right } }, came = FX.visit(pick, places[pick]);
  if (came) { sentKind = ""; startSound(); }
  return came;
}
function visitNow(now, hit) { // on a kick, once it's time
  if (calm.matches || danceUntil || now < visitAfter || hit < 0.3) return;
  visitAfter = now + waitFor("visitors");
  visitApp();
}
function tryVisit() {
  if (calm.matches) return;
  if (!visitApp()) toast(!surprises.ontop ? "Things on top is off, so nobody comes over the app." : visiting() || rolling ? "Somebody's already here." : "Nobody can come just now.");
}
/* Things on top: whoever is over the app leaves when the mouse comes over them or near, or when a finger taps them. Their layer lets every click through to the page, so it is the page
   that says where the mouse is, and the effects know where they drew (FX.hover). A mouse lying still counts too: soundFrame() asks on every frame while somebody is there, so whoever comes
   to it, or drifts under it, goes (falling things drift past it). Whoever was sent away is not the next to come, and nobody comes again for a good while. */
function hurrySmiley() { // acid's smiley rolls off the end of the play bar in under half a second, however far it still had to go. Says whether it was there to hurry
  const face = rolling;
  if (!face || face.dataset.hurried) return false;
  face.dataset.hurried = "1";
  const all = face.getAnimations({ subtree: true }), left = Math.max(0, ...all.map((a) => a.effect.getComputedTiming().endTime - (a.currentTime || 0)));
  for (const a of all) a.updatePlaybackRate(Math.max(1, left / 450)); // its roll, its turning and its trick all end together, and it is taken away as always when its roll ends
  return true;
}
function shooAt(e, how) { // the mouse has moved ("move") or pressed ("down"), or lies where it was ("still"): if it is on a visitor or near one, the visitor goes. A finger only ever taps
  const finger = e.pointerType === "touch", near = finger ? 10 : 24;
  if (finger && how !== "down") return;
  if (!finger && how !== "still") { mouseAt.clientX = e.clientX; mouseAt.clientY = e.clientY; mouseAt.pointerType = e.pointerType; mouseAt.here = true; } // where it lies now
  let went = FX ? FX.hover(e.clientX, e.clientY, how, e.pointerType) : "";
  if (!went && rolling && !rolling.dataset.hurried) { const box = rolling.getBoundingClientRect(); if (e.clientX >= box.left - near && e.clientX <= box.right + near && e.clientY >= box.top - near && e.clientY <= box.bottom + near && hurrySmiley()) went = "smiley"; }
  if (!went) return;
  sentKind = went;
  visitAfter = Math.max(visitAfter, performance.now() + waitFor("visitors")); // a whole wait from now, never the short first one
}
function sendAway() { // "Things on top" was turned off, or somebody else is due: whoever is over the app leaves at once, in its own way
  if (FX) FX.shoo();
  hurrySmiley();
}
window.addEventListener("pointermove", (e) => shooAt(e, "move"), { passive: true });
window.addEventListener("pointerdown", (e) => shooAt(e, "down"), { passive: true });
document.addEventListener("mouseout", (e) => { if (!e.relatedTarget) mouseAt.here = false; }); // out of the window: it lies nowhere on the page
function paintKick() {
  for (const [id, on, title] of [["#kick", kickOn, kickOn ? "The buttons glow on each kick" : "Make the buttons glow on each kick"], ["#flash", flashOn, flashOn ? "The background flashes on each kick" : "Make the background flash on each kick"], ["#sparkle", sparkleOn, sparkleOn ? "Small lights tick on the hi-hats" : "Make small lights tick on the hi-hats"]]) {
    const b = $(id);
    b.hidden = calm.matches;
    b.classList.toggle("active", on);
    b.setAttribute("aria-pressed", String(on));
    b.title = title;
  }
}
/* Radio: from one song, others like it, at random with the closest ones the most likely. It tops itself up as it plays. */
const RADIO_BATCH = 25, RADIO_LOW = 5, RADIO_NEAR = 4;
const listsOf = (s) => [...(S.inSpotify.get(s.id) || []), ...(S.inOwn.get(s.id) || [])];
function likeness(seed, s, seedLists) { // playlists count as well as genre: they're how you group songs by feel
  const gap = seed.year && s.year ? Math.abs(+seed.year - +s.year) : 99;
  return (seed.genre && seed.genre === s.genre ? 4 : genresOf(seed).some((g) => genresOf(s).includes(g)) ? 2 : 0) + (seed.label && seed.label === s.label ? 3 : 0) + (artistsOf(seed).some((a) => artistsOf(s).includes(a)) ? 2 : 0)
    + (gap <= 1 ? 3 : gap <= 3 ? 2 : gap <= 6 ? 1 : 0) + 3 * Math.min(2, listsOf(s).filter((n) => seedLists.has(n)).length);
}
function radioPicks(seed, taken, count) {
  const seedLists = new Set(listsOf(seed)), scored = S.lib.filter((s) => !taken.has(s.id)).map((s) => ({ s, score: likeness(seed, s, seedLists) })), near = scored.filter((x) => x.score >= RADIO_NEAR);
  const pool = near.length >= count ? near : scored, out = []; // a song with little like it widens the net rather than stopping
  let last = seed;
  while (out.length < count && pool.length) {
    const others = pool.filter((x) => !artistsOf(x.s).some((a) => artistsOf(last).includes(a))), from = others.length ? others : pool; // not the same artist twice in a row
    let at = Math.random() * sum(from.map((x) => x.score ** 2 + 0.25));
    const hit = from.find((x) => (at -= x.score ** 2 + 0.25) <= 0) || from[from.length - 1];
    pool.splice(pool.indexOf(hit), 1);
    out.push(hit.s.id);
    last = hit.s;
  }
  return out;
}
function topUpRadio() {
  const seed = P.radio && S.byId.get(P.radio);
  if (!seed || P.queue.length - P.i - 1 >= RADIO_LOW) return;
  let picks = radioPicks(seed, new Set(P.queue), RADIO_BATCH);
  if (!picks.length) { // everything has been played: go round again
    P.queue = P.queue.slice(P.i);
    P.i = 0;
    P.original = null; // the order from before shuffle is no longer this queue's
    picks = radioPicks(seed, new Set(P.queue), RADIO_BATCH);
  }
  P.queue.push(...picks);
  if (P.original) P.original.push(...picks); // so turning shuffle off still finds them
}
function startRadio(s) {
  const picks = radioPicks(s, new Set([s.id]), RADIO_BATCH), label = `Radio: ${s.title || s.file}`;
  if (current() && current().id === s.id) { // it's on already: it carries on, and only what comes next changes
    S.listen = false;
    keepQueue({ name: label, ids: [s.id, ...picks] });
    Object.assign(P, { queue: [s.id, ...picks], i: 0, original: null, label, name: "", radio: s.id });
    showSong(s);
  } else playQueue([s.id, ...picks], 0, label, s.id);
  toast(`Radio started from ${s.title || s.file}.`);
}
const radioButton = (s, cls) => el("button", { class: `btn small${cls ? ` ${cls}` : ""}`, type: "button", title: "Keep playing songs like this one", onclick: () => startRadio(s) }, icon("radio", 14), "Start radio");
function markPlaying() {
  const id = current() ? current().id : null;
  document.querySelectorAll("[data-song]").forEach((n) => n.classList.toggle("playing", n.dataset.song === id));
}
let smoothnessChecked = false;
function checkSmoothness() { // moving a whole window's background is easy with a graphics card and hard without one: if it's slow here, update it less often
  if (smoothnessChecked) return;
  smoothnessChecked = true;
  setTimeout(() => {
    if (document.hidden) { smoothnessChecked = false; return; } // a hidden page proves nothing: look again next time
    let frames = 0, first = 0;
    const count = (t) => {
      first = first || t;
      frames++;
      if (t - first < 1500) return requestAnimationFrame(count);
      if (frames / ((t - first) / 1000) < 45) { document.body.classList.add("gentle"); gentleMotion(); paintBehind(); }
    };
    requestAnimationFrame(count);
  }, 2500); // after the colors have finished fading in
}
let gentleTimer = 0, gentleTick = 0, gentleTurn = 0, lastScroll = 0;
view.addEventListener("scroll", () => { lastScroll = performance.now(); }, { passive: true });
function gentleMotion() { // a running CSS animation makes the browser redraw the whole window every frame, so on a slow machine things get moved from here, a few times a second
  const body = document.body, on = body.classList.contains("gentle") && body.classList.contains("is-playing") && !document.hidden;
  if (!on) { clearInterval(gentleTimer); gentleTimer = 0; return; }
  if (gentleTimer) return;
  gentleTimer = setInterval(() => {
    if (performance.now() - lastScroll < 400) return; // scrolling comes first
    gentleTick++;
    if (vibe === "acid") $("#play").style.filter = `hue-rotate(${(Math.sin(gentleTick * 0.34) * 10).toFixed(1)}deg)`; // the wobble, a few times a second
    else if (vibe === "psy") $("#play").style.filter = `hue-rotate(${(gentleTick * 9) % 360}deg)`; // round all the colors, a step at a time
    const label = $(".sleeve.now .disc-label");
    if (label) label.style.transform = `rotate(${(gentleTick * 16) % 360}deg)`;
    if (gentleTick % 2) return; // the background only needs half as many
    gentleTurn = (gentleTurn + 1.3 * (DRIFT[vibe] || 1)) % 360;
    const grow = 1.31 + 0.11 * Math.sin((gentleTick * Math.PI) / 280);
    document.querySelectorAll(".ambient canvas.on").forEach((c) => { c.style.transform = `rotate(${gentleTurn.toFixed(1)}deg) scale(${grow.toFixed(3)})`; });
  }, 125);
}
document.addEventListener("visibilitychange", gentleMotion);
function paintPlay() {
  const paused = audio.paused;
  if (!paused) checkSmoothness();
  $("#play").replaceChildren(icon(paused ? "play" : "pause", 24));
  $("#play").setAttribute("aria-label", paused ? "Play" : "Pause");
  document.body.classList.toggle("is-playing", !paused);
  if (paused) $("#play").style.filter = "";
  gentleMotion();
  spinRecords();
  moveArm();
}
/* The record can be turned by hand. Only what you see turns: the music carries on. */
let handOn = null;
window.addEventListener("pointerdown", (e) => {
  const disc = e.button === 0 && e.target.closest && e.target.closest(".sleeve.now .disc"), label = disc && disc.querySelector(".disc-label");
  if (!label) return;
  const box = disc.getBoundingClientRect(), x = box.left + box.width / 2, y = box.top + box.height / 2;
  handOn = { disc, label, x, y, at: Math.atan2(e.clientY - y, e.clientX - x), angle: parseFloat(label.style.rotate) || 0, speed: 0, when: performance.now(), turns: label.getAnimations() };
  handOn.turns.forEach((t) => t.pause());
  disc.classList.add("held");
  disc.setPointerCapture(e.pointerId);
  e.preventDefault();
});
window.addEventListener("pointermove", (e) => {
  if (!handOn) return;
  const h = handOn, at = Math.atan2(e.clientY - h.y, e.clientX - h.x), now = performance.now();
  let step = at - h.at;
  if (step > Math.PI) step -= 2 * Math.PI; else if (step < -Math.PI) step += 2 * Math.PI;
  const degrees = (step * 180) / Math.PI;
  h.at = at;
  h.angle += degrees;
  h.speed = degrees / Math.max(1, now - h.when);
  h.when = now;
  h.label.style.rotate = `${h.angle.toFixed(1)}deg`;
});
function letGo() {
  if (!handOn) return;
  const { disc, label, turns } = handOn;
  let { angle, speed } = handOn, last = performance.now();
  handOn = null;
  disc.classList.remove("held");
  if (!audio.paused) turns.forEach((t) => t.play());
  if (calm.matches || document.body.classList.contains("gentle")) return;
  const coast = (now) => { // it keeps going for a moment after you let go
    speed *= Math.exp(-(now - last) / 350);
    angle += speed * (now - last);
    last = now;
    label.style.rotate = `${angle.toFixed(1)}deg`;
    if (Math.abs(speed) > 0.01 && label.isConnected) requestAnimationFrame(coast);
  };
  requestAnimationFrame(coast);
}
window.addEventListener("pointerup", letGo);
window.addEventListener("pointercancel", letGo);
let spinTimer = 0, spinSpeed = 0;
function spinRecords() { // a record takes a moment to get up to speed, and to come to a stop
  if (document.body.classList.contains("gentle") || calm.matches) return; // there it's moved from gentleMotion, or not at all
  const turns = [...document.querySelectorAll(".sleeve.now .disc-label")].flatMap((label) => label.getAnimations()), goal = audio.paused ? 0 : 1, from = spinTimer ? spinSpeed : 1 - goal; // part-way through a change it carries on from there
  clearInterval(spinTimer);
  spinTimer = 0;
  if (!turns.length) return;
  turns.forEach((t) => t.play()); // from here on this decides, not the stylesheet
  let step = 0;
  spinTimer = setInterval(() => {
    step++;
    spinSpeed = from + ((goal - from) * step) / SPIN_STEPS;
    turns.forEach((t) => t.updatePlaybackRate(Math.max(0.001, spinSpeed)));
    if (step < SPIN_STEPS) return;
    clearInterval(spinTimer);
    spinTimer = 0;
    if (!goal) turns.forEach((t) => t.pause());
  }, 40);
}
const SPIN_STEPS = 20; // of 40 ms each
/* The clock on the deck: digits drawn the way a hi-fi's display shows them, with the segments that are off still faintly there. */
const SEGMENTS = { 0: "abcdef", 1: "bc", 2: "abdeg", 3: "abcdg", 4: "bcfg", 5: "acdfg", 6: "acdefg", 7: "abc", 8: "abcdefg", 9: "abcdfg", "-": "g", " ": "" };
const SEGMENT_SHAPES = (() => {
  const w = 1.25, gap = 0.3, left = 2, right = 12, top = 2, mid = 12, bottom = 22;
  const across = (y) => `${left + gap},${y} ${left + gap + w},${y - w} ${right - gap - w},${y - w} ${right - gap},${y} ${right - gap - w},${y + w} ${left + gap + w},${y + w}`;
  const down = (x, from, to) => `${x},${from + gap} ${x + w},${from + gap + w} ${x + w},${to - gap - w} ${x},${to - gap} ${x - w},${to - gap - w} ${x - w},${from + gap + w}`;
  return { a: across(top), b: down(right, top, mid), c: down(right, mid, bottom), d: across(bottom), e: down(left, mid, bottom), f: down(left, top, mid), g: across(mid) };
})();
const digitCell = () => svg("svg", { class: "digit", viewBox: "0 0 17 24", "aria-hidden": "true" }, svg("g", { transform: "translate(3 0) skewX(-7)" }, Object.entries(SEGMENT_SHAPES).map(([seg, points]) => svg("polygon", { points, dataset: { seg } }))));
const colonCell = () => svg("svg", { class: "digit colon", viewBox: "0 0 6 24", "aria-hidden": "true" }, svg("circle", { class: "on", cx: 3.6, cy: 8, r: 1.4 }), svg("circle", { class: "on", cx: 2.6, cy: 16, r: 1.4 }));
const faceCell = () => { // the acid smiley as the display would draw it: a ring in six pieces, two eyes and a smile, each a segment of its own
  const ring = Array.from({ length: 6 }, (_, i) => { const at = (a) => `${(7 + Math.cos(a) * 5.6).toFixed(2)} ${(12 + Math.sin(a) * 9.4).toFixed(2)}`, from = ((i * 60 - 82) * Math.PI) / 180, to = ((i * 60 - 38) * Math.PI) / 180; return svg("path", { d: `M${at(from)} A5.6 9.4 0 0 1 ${at(to)}`, dataset: { seg: `r${i}` } }); });
  return svg("svg", { class: "digit face", viewBox: "0 0 17 24", "aria-hidden": "true" }, svg("g", { transform: "translate(3 0) skewX(-7)" }, ring,
    svg("ellipse", { cx: 5, cy: 9.3, rx: 0.95, ry: 1.9, dataset: { seg: "left" } }), svg("ellipse", { cx: 9, cy: 9.3, rx: 0.95, ry: 1.9, dataset: { seg: "right" } }), svg("path", { d: "M3.9 14.3 Q7 18.7 10.1 14.3", dataset: { seg: "smile" } })));
};
function smileOn(face) { // it lights up a segment at a time, like the display testing itself, and winks once before it goes
  if (!face) return;
  face.querySelectorAll("[data-seg]").forEach((part, i) => setTimeout(() => part.classList.add("on"), 140 + i * 50));
  const eye = face.querySelector('[data-seg="right"]');
  setTimeout(() => eye.classList.remove("on"), 1950);
  setTimeout(() => eye.classList.add("on"), 2150);
}
let clockJokeUntil = 0, clockJokeOn = "";
function showClock() {
  const s = current(), box = $("#cur");
  if (surprises.clock && s && Math.floor(audio.currentTime) === 183 && moodOf(s) === "acid" && clockJokeOn !== s.id) { // 3:03 into an acid track: the clock tips its hat to the 303, and a smiley comes on beside it
    clockJokeOn = s.id;
    clockJokeUntil = performance.now() + 2800;
    showTime(box, "☺ 303");
    box.classList.add("flicker");
    smileOn(box.querySelector(".face"));
  }
  if (performance.now() < clockJokeUntil) return;
  box.classList.remove("flicker");
  showTime(box, clock(audio.currentTime));
}
function counter(value, places = 3) { // a number on the same digits as the deck's clock, with the places it doesn't use still faintly there
  return el("span", { class: "counter", role: "img", "aria-label": fmt(value) }, [...String(Math.max(0, Math.round(value))).padStart(places)].map((c) => {
    const cell = digitCell();
    cell.querySelectorAll("polygon").forEach((p) => p.classList.toggle("on", SEGMENTS[c].includes(p.dataset.seg)));
    return cell;
  }));
}
function showTime(box, text) {
  if (box.dataset.shows === text) return;
  box.dataset.shows = text;
  const known = text !== "–", shown = [...(known ? text.padStart(5) : "--:--")], kind = (c) => (c === ":" ? "colon" : c === "☺" ? "face" : "digit"); // a blank place for the tens of minutes, like a real display
  box.setAttribute("aria-label", known ? text.replace("☺", "").trim() : "Not known yet");
  if (box.children.length !== shown.length || shown.some((c, i) => kind(c) !== (["colon", "face"].find((k) => box.children[i].classList.contains(k)) || "digit"))) box.replaceChildren(...shown.map((c) => ({ colon: colonCell, face: faceCell, digit: digitCell })[kind(c)]()));
  shown.forEach((c, i) => { if (kind(c) === "digit") box.children[i].querySelectorAll("polygon").forEach((p) => p.classList.toggle("on", SEGMENTS[c].includes(p.dataset.seg))); });
}
function fillRange(input) {
  const part =`${((input.value - input.min) / (input.max - input.min)) * 100}%`, box = input.closest(".wave-box");
  input.style.setProperty("--v", part);
  if (box) box.style.setProperty("--v", part); // the played part of the shape goes by this too
}
/* The shape of the song. A vector stretched to fit, so it needs no redrawing when the window changes, and the page's colors apply to it. */
const waveShape = (kind) => svg("svg", { class: `wave ${kind}`, preserveAspectRatio: "none", "aria-hidden": "true" }, svg("path", {}));
function showPlace(part) {
  if (FX) FX.place(part); // the effects are told too: a little window's loading bar follows the song
  document.querySelectorAll(".wave-box input").forEach((bar) => { bar.value = part * 1000; fillRange(bar); });
}
function wireSeek(bar) {
  bar.addEventListener("input", () => { dragging = true; showPlace(bar.value / 1000); if (audio.duration) showTime($("#cur"), clock((bar.value / 1000) * audio.duration)); });
  bar.addEventListener("change", () => { if (audio.duration) audio.currentTime = (bar.value / 1000) * audio.duration; dragging = false; });
}
function wavePath(wave, bars) { // as many bars as fit, mirrored around the middle
  let d = "";
  for (let x = 0; x < bars; x++) {
    const from = Math.floor((x * wave.length) / bars), to = Math.max(from + 1, Math.floor(((x + 1) * wave.length) / bars));
    const h = Math.max(4, sum(wave.slice(from, to)) / (to - from));
    d += `M${x} ${(100 - h) / 2}h.72v${h}h-.72z`;
  }
  return d;
}
function paintWave() {
  const s = current(), wave = s && s.wave;
  document.querySelectorAll(".wave-box").forEach((box) => {
    box.classList.toggle("has-wave", !!wave);
    if (!wave) return;
    const bars = +box.dataset.bars, d = wavePath(wave, bars);
    box.querySelectorAll("svg").forEach((shape) => { shape.setAttribute("viewBox", `0 0 ${bars} 100`); shape.firstChild.setAttribute("d", d); });
  });
  learnWave(s); // not known yet: a new song, or the library has just been read again
}
async function learnWave(s) { // measured the first time it's needed, then kept
  if (!s || s.wave !== undefined || s.askedWave) return;
  s.askedWave = true;
  const r = await fetch(`/api/waveform/${s.id}`, { cache: "no-store" }).then((x) => (x.ok ? x.json() : null)).catch(() => null);
  s.askedWave = false;
  if (!r) return;
  (S.byId.get(s.id) || s).wave = r.wave; // the library may have been read again while this was measured, and then these are new objects
  const now = current();
  if (now && now.id === s.id) paintWave();
}
const togglePlay = () => { if (!audio.src) return; if (audio.paused && audio.ended) audio.currentTime = soundFrom(current()); audio.paused ? audio.play().catch(() => {}) : audio.pause(); }; // a song that has ended plays again from where its sound starts
const onDeck = (type, fn) => decks.forEach((d) => d.addEventListener(type, (e) => { if (e.target === audio) fn(e); })); // only the deck you're listening to speaks for the player
onDeck("play", () => { wanted = !audio.paused; paintPlay(); if (outgoing) outgoing.play().catch(() => {}); startSound(); });
onDeck("pause", () => { wanted = !audio.paused; paintPlay(); saveSpot(); if (outgoing) outgoing.pause(); }); // read afresh, not taken as "paused": a pause left over from a file that failed can come in after the next one has started
window.addEventListener("pagehide", saveSpot);
const startOver = () => { // a crossfade under way is over: this song from its start, at full volume
  endFade();
  const s = current(), waiting = s && s.edges === undefined ? s.id : "";
  audio.currentTime = soundFrom(s);
  if (waiting) audio.addEventListener("seeked", () => { if (current() === s) quietFor = waiting; }, { once: true }); // not measured yet: when it is, it still moves on to its sound
  listenAgain();
};
const goBack = () => (audio.currentTime > soundFrom(current()) + 4 ? startOver() : step(-1)); // Previous, on the page or on the keyboard's media key: the start of this song first, then the one before
let failed = 0, playedId = ""; // songs in a row the browser couldn't play; the last song that played
onDeck("ended", () => { if (P.repeat === "one") { startOver(); audio.play().catch(() => {}); } else step(1); });
onDeck("error", () => {
  const s = current(), src = audio.getAttribute("src");
  if (s && src && src !== audioUrl(s)) carryOn(); // its file moved or changed while it played (a genre change, a better copy): it goes on from the same place, from the file as it is now
  else if (s && src && playedId === s.id && !again.has(s.id)) { // it was playing, so the browser can play it: something went wrong on the way (the app was started again, its file changed under it). Once, it's asked for afresh, from the same place
    again.set(s.id, Date.now());
    carryOn();
  } else if (src) { // one file the browser can't play doesn't end the music: on to the next, three in a row at most, and never while you're judging songs
    const on = wanted && P.label !== "To check" && ++failed <= 3 && upNext() >= 0;
    toast(`${s ? songName(s) || s.file : "This file"} can't be played in the browser.${on ? " On to the next." : ""}`);
    if (on) step(1);
    else audio.pause();
  }
});
onDeck("playing", () => { failed = 0; playedId = current() ? current().id : ""; queueHeard = true; });
onDeck("seeking", () => { quietFor = ""; }); // moved by hand before its sound was measured: it stays where it was put
onDeck("timeupdate", () => {
  countListening();
  watchFade();
  quietEnd();
  if (dragging || !audio.duration) return;
  showPlace(audio.currentTime / audio.duration);
  showClock();
  moveArm();
  if (performance.now() - lastSaved > 4000) saveSpot();
});
onDeck("loadedmetadata", () => {
  showTime($("#dur"), clock(audio.duration));
  if (resumeAt) audio.currentTime = resumeAt < audio.duration - 2 ? resumeAt : soundFrom(current()); // a spot at the very end starts it again, where its sound does
  resumeAt = 0;
});
$("#seek").before(waveShape("wave-rest"), waveShape("wave-done"));
wireSeek($("#seek"));
showTime($("#cur"), "0:00");
showTime($("#dur"), "0:00");
$("#play").addEventListener("click", togglePlay);
$("#prev").addEventListener("click", goBack);
$("#next").addEventListener("click", () => step(1));
$(".np").addEventListener("click", () => { if (current()) openDrawer(current().id); }); // the title inside is the keyboard's way in
$("#np-cover").addEventListener("click", (e) => { e.stopPropagation(); if (current()) (onNowPage() ? closeNow() : openNow()); });
$("#now-toggle").append(icon("expand", 17));
$("#full-toggle").append(icon("screen", 17));
$("#full-toggle").hidden = !FX || calm.matches;
$("#full-toggle").addEventListener("click", goFull);
$("#now-toggle").addEventListener("click", () => (onNowPage() ? closeNow() : openNow()));
$("#panel-toggle").append(icon("panel", 18));
$("#panel-toggle").addEventListener("click", () => setPanel(!panelShown()));
/* On a narrow screen (a phone) the deck has no room for its right side: its keys wait behind More, in a small sheet above the deck. */
const setMore = (on) => { document.body.classList.toggle("deck-more", on); $("#more-toggle").setAttribute("aria-expanded", String(on)); };
$("#more-toggle").append(icon("dots", 18));
$("#more-toggle").addEventListener("click", () => setMore(!document.body.classList.contains("deck-more")));
document.addEventListener("click", (e) => { if (document.body.classList.contains("deck-more") && !e.target.closest("#deck-more, #more-toggle")) setMore(false); }); // a tap anywhere else closes it
for (const key of ["#now-toggle", "#full-toggle", "#panel-toggle"]) $(key).addEventListener("click", () => setMore(false)); // (these change what the page shows)
roomy.addEventListener("change", () => { overlayOpen = false; showPanel(); });
function store(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch { return null; } return null; }
/* Even volume only ever turns songs down. Nearly every file already reaches full scale (57 of 65 measured on one real library), so raising a quiet one would distort it.
   So the level is set in the middle, not at the quietest song: louder songs come down to it, quieter ones stay as they are. */
const LEVEL_TARGET = -12, LEVEL_USUAL = -10.5; // LUFS. The second is what to assume about a song until it has been measured
let evenOn = store("curator-even") === "on", volGain = 1, gainFade = 0;
function deckLevel(deck) { // a deck's own level, without the slider: even volume and where a crossfade has got to. One with nothing to do is silent
  if (deck === audio) return Math.max(0, Math.min(1, volGain * fadeIn));
  if (deck === outgoing) return Math.max(0, Math.min(1, outGain * fadeOut));
  return 0;
}
function setVolume() {
  const slider = Math.max(0, Math.min(1, +$("#vol").value));
  if (deckGains) { // through the audio path: the players stay at full and the levels are on its gains, gliding, so a change never clicks
    const at = kickContext.currentTime;
    decks.forEach((d, i) => { d.volume = 1; deckGains[i].gain.setTargetAtTime(deckLevel(d), at, 0.012); });
    masterGain.gain.setTargetAtTime(slider, at, 0.012);
    if (kickHear) kickHear.gain.setTargetAtTime(HEARD_AT, at, 0.03); // the meters hear the mix before the slider
    return;
  }
  const level = (gain, fade) => Math.max(0, Math.min(1, slider * gain * fade));
  audio.volume = level(volGain, fadeIn);
  if (outgoing) outgoing.volume = level(outGain, fadeOut);
  if (kickHear) kickHear.gain.setTargetAtTime(hearUp(), kickContext.currentTime, 0.03);
}
function gainFor(s) {
  if (!evenOn) return 1;
  return Math.min(1, 10 ** ((LEVEL_TARGET - (s && typeof s.lufs === "number" ? s.lufs : LEVEL_USUAL)) / 20));
}
function fadeGain(to) { // a level can arrive once the song has started: slide there, don't jump
  clearInterval(gainFade);
  const from = volGain;
  let n = 0;
  gainFade = setInterval(() => { n++; volGain = from + ((to - from) * n) / 12; setVolume(); if (n >= 12) clearInterval(gainFade); }, 30);
}
async function learnLevel(s) { // measured the first time it's needed, then kept
  if (!evenOn || !s || typeof s.lufs === "number" || s.askedLevel) return;
  s.askedLevel = true;
  const r = await fetch(`/api/loudness/${s.id}`, { cache: "no-store" }).then((x) => (x.ok ? x.json() : null)).catch(() => null);
  if (!r) { s.askedLevel = false; return; }
  const song = S.byId.get(s.id) || s, now = current(); // the library may have been read again while this was measured, and then these are new objects
  if (typeof r.lufs === "number") song.lufs = r.lufs;
  if (now && now.id === s.id) fadeGain(gainFor(song));
}
function matchLevel(s) {
  clearInterval(gainFade);
  volGain = gainFor(s);
  setVolume();
  learnLevel(s);
  learnLevel(S.byId.get(P.queue[P.i + 1])); // ready before it's needed
}
function paintEven() {
  const b = $("#even");
  b.classList.toggle("active", evenOn);
  b.setAttribute("aria-pressed", String(evenOn));
  b.title = evenOn ? "Even volume is on: loud songs are turned down to match the rest" : "Even volume is off: every song plays at its own level";
}
function setEven(on) {
  evenOn = on;
  store("curator-even", on ? "on" : "off");
  paintEven();
  const s = current();
  fadeGain(gainFor(s));
  learnLevel(s);
  learnLevel(S.byId.get(P.queue[P.i + 1]));
}
$("#vol").value = store("curator-volume") || 0.8;
setVolume();
fillRange($("#vol"));
let volumeWas = +$("#vol").value;
$("#vol").addEventListener("input", (e) => {
  setVolume();
  fillRange(e.target);
  store("curator-volume", e.target.value);
  const now = +e.target.value;
  if (surprises.clock && now >= 1 && volumeWas < 1 && !calm.matches) { // all the way up
    clockJokeUntil = performance.now() + 1400;
    showTime($("#cur"), "11");
    $("#cur").classList.add("flicker");
    setTimeout(showClock, 1450);
  }
  volumeWas = now;
});
$("#even").append(icon("even", 17));
$("#even").addEventListener("click", () => setEven(!evenOn));
paintEven();
$("#fade").append(icon("fade", 17));
$("#fade").addEventListener("click", () => { fadeSecs = FADES[(FADES.indexOf(fadeSecs) + 1) % FADES.length]; store("curator-fade", String(fadeSecs)); paintFade(); });
paintFade();
$("#kick").append(icon("kick", 17));
$("#kick").addEventListener("click", () => setKick(!kickOn));
$("#flash").append(icon("flash", 17));
$("#flash").addEventListener("click", () => setFlash(!flashOn));
$("#sparkle").append(icon("sparkle", 17));
$("#np-heart").append(icon("heart", 17));
$("#np-heart").addEventListener("click", (e) => { e.stopPropagation(); const s = current(); if (s) toggleFavourite(s, e.currentTarget); });
$("#sparkle").addEventListener("click", () => setSparkle(!sparkleOn));
paintKick();
{ // the name, letter by letter, so it can do tricks
  const name = $(".brand > span");
  $(".brand").setAttribute("aria-label", name.textContent);
  name.replaceChildren(...[...name.textContent].map((c) => el("span", { class: "brand-letter", "aria-hidden": "true" }, c)));
}
$(".brand").prepend(logo());
$(".logo").addEventListener("click", (e) => { if (!calm.matches) e.currentTarget.animate({ rotate: ["0deg", "1440deg"] }, { duration: 2300, easing: "cubic-bezier(.12,.7,.25,1)" }); }); // given a push, it spins and slows down
/* Type the word "acid" anywhere that isn't a text box: a smiley rolls along the deck, hopping over the orb, and the app goes acid yellow until the song ends. */
let typedLately = "", typedAt = 0, spelling = null; // spelling: the key just pressed carries on one of the words, so it isn't a shortcut as well
const spells = (typed, words) => words.some((w) => { for (let n = 2; n <= w.length; n++) if (typed.endsWith(w.slice(0, n))) return true; return false; }); // the end of what was typed is a word, or the start of one past its first letter
function rollSmiley(visitor, waited) { // now and then it trips on the way: sticks its tongue out over the orb, runs through the rainbow, or stops and melts into a puddle. visitor: it came by itself, as one of the app's visitors (then it is quicker across)
  if (calm.matches || rolling || !surprises.ontop) return; // (one at a time; and with "Things on top" off nothing comes over the app, typed for or not: the word still turns the app acid yellow)
  if (!visitor && !waited && visiting()) { FX.shoo(); setTimeout(() => rollSmiley(false, true), 480); return; } // typed for while somebody is over the app: they make way first, and it rolls half a second later
  const trick = Math.random() < 0.6 ? ["tongue", "rainbow", "melt"][Math.floor(Math.random() * 3)] : "";
  const dot = (cx) => svg("ellipse", { cx, cy: 26, rx: 4.2, ry: 8, fill: "#16140a" });
  const tongue = trick === "tongue" ? svg("path", { class: "smiley-tongue", d: "M32.5 50v6a4.5 4.5 0 0 0 9 0v-7.5", fill: "#ff5c8d", stroke: "#16140a", "stroke-width": 2 }) : null; // under the smile line, so it comes out of the mouth
  const drips = trick === "melt" ? [[21, 7], [33, 10], [43, 6]].map(([x, long]) => svg("path", { class: "smiley-drip", d: `M${x} 56v${long}`, stroke: "#e8cb12", "stroke-width": 5, "stroke-linecap": "round" })) : [];
  const pic = svg("svg", { viewBox: "0 0 64 64", width: 38, height: 38 }, drips, svg("circle", { cx: 32, cy: 32, r: 30, fill: "#f7e11e", stroke: "#16140a", "stroke-width": 2.5 }), dot(22), dot(42), tongue, svg("path", { d: "M14 39a19 17 0 0 0 36 0", fill: "none", stroke: "#16140a", "stroke-width": 4, "stroke-linecap": "round" }));
  const face = el("div", { class: "smiley", "aria-hidden": "true" }, pic);
  $(".player").append(face);
  rolling = face;
  const gone = () => { face.remove(); if (rolling === face) rolling = null; };
  const across = $(".player").clientWidth, x = (part) => (-60 + (across + 120) * part).toFixed(0);
  const go = (part, up = 0) => ({ transform: `translate(${x(part)}px, ${up}px)` }), turn = (turns, sx = 1, sy = 1) => ({ transform: `translateY(19px) scale(${sx}, ${sy}) translateY(-19px) rotate(${turns * 360}deg)` }); // squashed from its bottom edge, so it melts onto the bar
  const run = (trick === "melt" ? 4600 : 3800) * (visitor ? 0.7 : 1), time = { duration: run, easing: "linear" };
  if (trick === "melt") { // it rolls a little past the orb, stops upright, sags, drips and spreads into a puddle
    face.animate([{ ...go(0), offset: 0 }, { ...go(0.43), offset: 0.34 }, { ...go(0.5, -26), offset: 0.4 }, { ...go(0.57), offset: 0.45 }, { ...go(0.7), offset: 0.56 }, { ...go(0.7), offset: 1, opacity: 1 }], time).finished.then(gone, gone);
    pic.animate([{ ...turn(0), offset: 0 }, { ...turn(1.6), offset: 0.34 }, { ...turn(1.9), offset: 0.4 }, { ...turn(2.2), offset: 0.45 }, { ...turn(3), offset: 0.56 }, { ...turn(3, 1.12, 0.78), offset: 0.7 }, { ...turn(3, 1.5, 0.4), offset: 0.85 }, { ...turn(3, 1.9, 0.12), offset: 1 }], time);
    drips.forEach((d, i) => d.animate([{ transform: "scaleY(0)", offset: 0 }, { transform: "scaleY(0)", offset: 0.58 + i * 0.03 }, { transform: "scaleY(1)", offset: 0.82 }, { transform: "scaleY(0.4)", offset: 1 }], time));
    face.animate([{ opacity: 1, offset: 0 }, { opacity: 1, offset: 0.86 }, { opacity: 0, offset: 1 }], time);
    return;
  }
  face.animate([go(0), go(0.43), go(0.5, -26), go(0.57), go(1)].map((k, i) => ({ ...k, offset: [0, 0.43, 0.5, 0.57, 1][i] })), time).finished.then(gone, gone);
  pic.animate([turn(0), turn(1.6), turn(1.9), turn(2.2), turn(4)].map((k, i) => ({ ...k, offset: [0, 0.43, 0.5, 0.57, 1][i] })), time);
  if (tongue) tongue.animate([{ transform: "scaleY(0)", offset: 0 }, { transform: "scaleY(0)", offset: 0.4 }, { transform: "scaleY(1)", offset: 0.47 }, { transform: "scaleY(1.2)", offset: 0.55 }, { transform: "scaleY(0)", offset: 0.66 }, { transform: "scaleY(0)", offset: 1 }], time); // blep, over the orb
  if (trick === "rainbow") pic.animate([{ filter: "hue-rotate(0deg) saturate(1.5)" }, { filter: "hue-rotate(360deg) saturate(1.5)" }], { duration: 950, iterations: Math.ceil(run / 950) });
}
window.addEventListener("keydown", (e) => {
  if (e.ctrlKey || e.altKey || e.metaKey || e.key.length !== 1 || /^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName)) return;
  if (performance.now() - typedAt > 2000) typedLately = ""; // a word is typed in one go
  typedAt = performance.now();
  typedLately = (typedLately + e.key.toLowerCase()).slice(-6);
  if (spells(typedLately, [...(FX ? FX.words : []), "dance", "bob", "acid"])) spelling = e; // (the keys' own listener, further down, hears it after this one)
  const word = FX && FX.words.find((w) => typedLately.endsWith(w));
  if (word) { // in the picture if there is one, or else on the app itself
    typedLately = "";
    if (fxShowing()) return FX.word(word);
    if (word === "aliens" || word === "moo") visitApp(word === "moo" ? "abduct" : "borrow") || visitApp();
    return;
  }
  if (typedLately.endsWith("dance")) { typedLately = ""; return letsDance(); }
  if (typedLately.endsWith("bob")) { typedLately = ""; return letsBob(); }
  if (!typedLately.endsWith("acid")) return;
  typedLately = "";
  acidFor = current() ? current().id : "next";
  paintAccent();
  setVibe(current());
  rollSmiley();
  if (FX && fxShowing()) FX.word("acid"); // and if a picture is showing, smileys float up through it
});
if (!calm.matches) { // switching on: about a second, once per visit
  document.body.classList.add("powering");
  setTimeout(() => document.body.classList.remove("powering"), 1100);
}
/* Dropdowns: the select stays on the page and keeps doing the work. This only draws its open list in the app's own glass, because the browser's can't be styled. On a phone the phone's own picker is better. */
let menu = null;
const mousePointer = matchMedia("(hover: hover)");
function closeMenu(backToSelect) {
  if (!menu) return;
  const { box, select } = menu;
  menu = null;
  box.remove();
  if (backToSelect) select.focus();
}
function openMenu(select) {
  closeMenu();
  const pick = (option) => {
    closeMenu(true);
    if (select.value === option.value) return;
    select.value = option.value;
    select.dispatchEvent(new Event("input", { bubbles: true }));
    select.dispatchEvent(new Event("change", { bubbles: true }));
  };
  const box = el("div", { class: "menu", role: "listbox", "aria-label": select.getAttribute("aria-label") || "Choose" }, [...select.options].map((o) => el("button", { class: "menu-item", type: "button", role: "option", "aria-selected": String(o.selected), onclick: () => pick(o) }, o.textContent)));
  (select.closest("dialog") || document.body).append(box);
  const at = select.getBoundingClientRect(), below = innerHeight - at.bottom - 12, tall = Math.min(box.scrollHeight + 2, 340), upwards = below < tall && at.top > below;
  box.style.minWidth = `${at.width}px`;
  box.style.maxHeight = `${Math.min(340, Math.max(upwards ? at.top - 12 : below, 120))}px`;
  box.style.left = `${Math.max(8, Math.min(at.left, innerWidth - box.offsetWidth - 8))}px`;
  box.style.top = `${upwards ? Math.max(8, at.top - Math.min(tall, at.top - 12) - 4) : at.bottom + 4}px`;
  menu = { box, select };
  const current = box.querySelector('[aria-selected="true"]') || box.firstChild;
  current.focus();
  current.scrollIntoView({ block: "nearest" });
}
function moreButton(items) { // the rest of a row of buttons, as [label, icon, what it does] (or null): one is just a button, two or more go under "More", so the row stays one row
  const rest = items.filter(Boolean);
  if (rest.length < 2) return rest.map(([label, ic, run]) => el("button", { class: "btn small", type: "button", onclick: run }, icon(ic, 14), label));
  const b = el("button", { class: "btn small more", type: "button", title: "More", "aria-label": "More", "aria-haspopup": "menu", onclick: () => actionMenu(b, rest) }, icon("dots", 15));
  return b;
}
function actionMenu(anchor, items) { // a button's own menu, drawn and worked like a dropdown's (above): arrows, Escape, a click elsewhere
  if (menu && menu.select === anchor) return closeMenu(true);
  closeMenu();
  const box = el("div", { class: "menu", role: "menu", "aria-label": anchor.getAttribute("aria-label") || "More" },
    items.map(([label, ic, run]) => el("button", { class: "menu-item", type: "button", role: "menuitem", onclick: () => { closeMenu(true); run(); } }, ic ? icon(ic, 14) : null, label)));
  document.body.append(box);
  const at = anchor.getBoundingClientRect(), upwards = innerHeight - at.bottom - 12 < box.offsetHeight && at.top > innerHeight - at.bottom;
  box.style.left = `${Math.max(8, Math.min(at.left, innerWidth - box.offsetWidth - 8))}px`;
  box.style.top = `${upwards ? Math.max(8, at.top - box.offsetHeight - 4) : at.bottom + 4}px`;
  menu = { box, select: anchor };
  box.firstChild.focus();
}
document.addEventListener("mousedown", (e) => {
  const select = e.target.closest?.("select");
  if (select && mousePointer.matches) {
    e.preventDefault(); // no browser list
    select.focus();
    if (menu && menu.select === select) closeMenu(); else openMenu(select);
  } else if (menu && !menu.box.contains(e.target) && !menu.select.contains(e.target)) closeMenu(); // (a press on the button that opened it is the button's: it closes it)
});
document.addEventListener("keydown", (e) => {
  if (menu) {
    const items = [...menu.box.children], at = items.indexOf(document.activeElement), go = { ArrowDown: at + 1, ArrowUp: at - 1, Home: 0, End: items.length - 1 }[e.key];
    if (e.key === "Escape") { e.preventDefault(); closeMenu(true); }
    else if (e.key === "Tab") closeMenu(true);
    else if (go !== undefined) { e.preventDefault(); items[Math.max(0, Math.min(items.length - 1, go))].focus(); }
    e.stopPropagation(); // the player's own keys wait until this is closed
  } else if (e.target.matches?.("select") && mousePointer.matches && (e.key === "Enter" || e.key === " " || e.key === "F4" || (e.altKey && e.key.startsWith("Arrow")))) {
    e.preventDefault();
    e.stopPropagation();
    openMenu(e.target);
  }
}, true);
for (const [target, type] of [[window, "resize"], [window, "blur"], [window, "hashchange"], [view, "scroll"]]) target.addEventListener(type, () => closeMenu(), { passive: true });
/* The glow from the Windows 7 taskbar: it follows the pointer over a cover, in that cover's own color. */
const coverColors = new Map();
let hotCover = null, hotMove = null, hotFrame = 0;
function coverColor(img) { // worked out once per picture, and only for the ones the pointer actually reaches
  if (!coverColors.has(img.src)) {
    const rgb = FX && img.complete ? FX.vivid(img) : null;
    coverColors.set(img.src, rgb ? rgb.map(Math.round).join(", ") : "255, 255, 255"); // grey and black labels get plain light
  }
  return coverColors.get(img.src);
}
function paintHot() {
  hotFrame = 0;
  const e = hotMove, cover = e && e.target.closest?.(".tile .cover");
  if (cover !== hotCover) {
    if (hotCover) hotCover.classList.remove("hot");
    hotCover = cover || null;
    if (cover) {
      const img = cover.querySelector("img");
      if (img) cover.style.setProperty("--hot", coverColor(img));
      cover.classList.add("hot");
    }
  }
  if (!cover) return;
  const box = cover.getBoundingClientRect(), x = e.clientX - box.left, y = e.clientY - box.top;
  cover.style.setProperty("--hx", `${x.toFixed(0)}px`);
  cover.style.setProperty("--hy", `${y.toFixed(0)}px`);
  cover.style.setProperty("--tilt-x", ((x / box.width - 0.5) * 4).toFixed(2));
  cover.style.setProperty("--tilt-y", ((0.5 - y / box.height) * 4).toFixed(2));
}
$(".player").addEventListener("pointermove", (e) => { // the shine on the orb leans towards the pointer
  if (e.pointerType === "touch" || calm.matches) return;
  const orb = $("#play"), box = orb.getBoundingClientRect(), lean = (gap, reach) => Math.max(-1, Math.min(1, gap / reach));
  orb.style.setProperty("--orb-x", (lean(e.clientX - box.left - box.width / 2, 320) * 9).toFixed(1));
  orb.style.setProperty("--orb-y", (lean(e.clientY - box.top - box.height / 2, 80) * 5).toFixed(1));
}, { passive: true });
$(".player").addEventListener("pointerleave", () => { $("#play").style.setProperty("--orb-x", "0"); $("#play").style.setProperty("--orb-y", "0"); }, { passive: true });
view.addEventListener("pointermove", (e) => {
  if (e.pointerType === "touch" || calm.matches) return;
  hotMove = e;
  if (!hotFrame) hotFrame = requestAnimationFrame(paintHot);
}, { passive: true });
view.addEventListener("pointerleave", () => { hotMove = null; if (!hotFrame) hotFrame = requestAnimationFrame(paintHot); }, { passive: true });
document.addEventListener("visibilitychange", startSound);
if ("mediaSession" in navigator) {
  navigator.mediaSession.setActionHandler("previoustrack", goBack);
  navigator.mediaSession.setActionHandler("nexttrack", () => step(1));
}

/* ---------- frame ---------- */
const PAGES = ["home", "songs", "artists", "albums", "labels", "check", "get", "add", "progress", "settings", "now", "history"];
const NAV = [["home", "Overview", "home", "#/"], ["songs", "Songs", "music", "#/songs"], ["artists", "Artists", "user", "#/artists"], ["albums", "Albums", "disc", "#/albums"], ["labels", "Labels", "tag", "#/labels"], ["check", "To check", "ears", "#/check"], ["get", "Get songs", "import", "#/get"], ["add", "Playlists", "listadd", "#/add"], ["progress", "Progress", "bars", "#/progress"]];
$("#rail-links").replaceChildren(...NAV.map(([k, label, ic, href]) => el("a", { class: "nav", href, dataset: { page: k } }, icon(ic, 18), label, ["check", "get", "add"].includes(k) ? el("span", { class: "count", id: `${k}-count` }) : null)));
$("#vol-icon").append(icon("vol", 16));
$("#prev").append(icon("prev", 20));
$("#next").append(icon("next", 20));
$("#shuffle").append(icon("shuffle", 15));
$("#repeat").append(icon("repeat", 15));
$("#shuffle").addEventListener("click", () => setShuffle(!P.shuffle));
$("#repeat").addEventListener("click", () => setRepeat({ off: "all", all: "one", one: "off" }[P.repeat]));
P.shuffle = store("curator-shuffle") === "1";
P.repeat = ["all", "one"].includes(store("curator-repeat")) ? store("curator-repeat") : "off";
paintModes();
paintPlay();
function paintTheme() {
  const dark = document.documentElement.dataset.theme !== "light";
  $("#theme").replaceChildren(icon(dark ? "sun" : "moon", 17));
}
if (store("curator-theme") === "light") document.documentElement.dataset.theme = "light";
paintTheme();
paintAccent();
$("#theme").addEventListener("click", () => {
  const dark = document.documentElement.dataset.theme !== "light";
  if (dark) document.documentElement.dataset.theme = "light"; else delete document.documentElement.dataset.theme;
  store("curator-theme", dark ? "light" : "dark");
  paintTheme();
  paintAccent();
  if (current()) ambient(current());
});
$("#settings-link").append(icon("sliders", 17));
$("#refresh").append(icon("refresh", 17));
$("#refresh").addEventListener("click", async () => { if (!(await safeLoad())) return; route(); if (!S.setup) toast("Library read again."); });

function moveNav() { // the highlight glides to the page you're on
  const box = $("#rail-links"), on = $(".nav.active");
  box.style.setProperty("--nav-on", on ? 1 : 0);
  if (on) [["x", on.offsetLeft], ["y", on.offsetTop], ["w", on.offsetWidth], ["h", on.offsetHeight]].forEach(([k, v]) => box.style.setProperty(`--nav-${k}`, `${v}px`));
}
window.addEventListener("resize", moveNav);
const scrolls = new Map(); // where each page in this tab's history was scrolled to: Back and Forward return there, a new page starts at the top
let entry = "";
function scrollBackTo(target) { // a long list brings its rows in as the page reaches them, so this goes on until it's there, or until you scroll yourself
  let stop = false;
  const quit = () => { stop = true; }, kinds = ["wheel", "touchstart", "pointerdown", "keydown"], until = performance.now() + 2000;
  kinds.forEach((k) => window.addEventListener(k, quit, { once: true, passive: true }));
  const go = () => {
    if (!stop) {
      view.scrollTop = target;
      while (view.scrollTop + 1 < target && S.more && S.more()) view.scrollTop = target; // the rows that far down are drawn now
    }
    if (!stop && Math.abs(view.scrollTop - target) > 1 && performance.now() < until) requestAnimationFrame(go);
    else kinds.forEach((k) => window.removeEventListener(k, quit));
  };
  go();
}
function route(back) {
  clearPage();
  if (S.setup) return pageSetup();
  if (!(history.state && history.state.at)) history.replaceState({ ...(history.state || {}), at: Math.random().toString(36).slice(2) }, ""); // this page's place in the history, for coming back to it
  entry = history.state.at;
  let [path, qs] = location.hash.replace(/^#\/?/, "").split("?");
  if (path === "add" && new URLSearchParams(qs || "").get("tab") === "bring") { // Bring to local was a tab of Playlists: it's on Get songs now
    qs = q2({ list: new URLSearchParams(qs).get("list") });
    path = "get";
    history.replaceState(history.state, "", `#/get${qs ? `?${qs}` : ""}`);
  }
  const asked = { playlists: "add", overview: "home" }[path] || path || "home", page = PAGES.includes(asked) ? asked : "home"; // (#/playlists is the Playlists page too)
  if (page !== asked) history.replaceState(history.state, "", "#/"); // an address the app doesn't know is Overview, and the menu says so
  const params = new URLSearchParams(page === asked ? qs || "" : "");
  $("#settings-link").classList.toggle("active", page === "settings");
  document.body.classList.toggle("now-view", page === "now");
  $("#now-toggle").classList.toggle("active", page === "now");
  $("#now-toggle").setAttribute("aria-pressed", String(page === "now"));
  document.querySelectorAll(".nav").forEach((n) => { const on = n.dataset.page === page; n.classList.toggle("active", on); on ? n.setAttribute("aria-current", "page") : n.removeAttribute("aria-current"); });
  moveNav();
  paintRailLists();
  const pages = { home: pageHome, history: pageHistory, songs: pageSongs, artists: pageArtists, albums: pageAlbums, labels: pageLabels, check: pageCheck, get: pageGet, add: pageAdd, progress: pageProgress, settings: pageSettings, now: pageNow };
  if (!extra("curator")) Object.assign(pages, { check: curatorOff, get: curatorOff, progress: curatorOff });
  (pages[page] || pageHome)(params);
  syncFx();
  view.scrollTop = 0;
  if (back === true && scrolls.get(entry)) scrollBackTo(scrolls.get(entry)); // Back or Forward: where you were on it
  markPlaying();
  const open = params.get("open") || openNext;
  openNext = "";
  if (open) openDrawer(open); else if (roomy.matches) showPanel(); else closeDrawer();
  if (wantFull && onNowPage()) { wantFull = false; fullFx(true); }
  if (wantSearch) { wantSearch = false; const box = $("#song-search"); if (box) box.focus(); }
}
window.addEventListener("hashchange", () => { if (entry) scrolls.set(entry, view.scrollTop); route(true); }); // (the page you leave is still showing here)
/* ---------- the keyboard: the player's keys, and ? for the list of them all ---------- */
let muteSoon = 0, wantSearch = false; // muteSoon: an M waits a moment, as it can be the start of a word. wantSearch: Songs' search box takes the keyboard once the page is drawn
function toggleMute() { // M: the sound off, and on again at the volume it had
  const vol = $("#vol"), was = +vol.value;
  if (was > 0) store("curator-unmuted", String(was));
  vol.value = was > 0 ? 0 : Math.min(1, +store("curator-unmuted") || 0.8);
  volumeWas = +vol.value; // (the slider wasn't moved: no surprise for all the way up)
  setVolume();
  fillRange(vol);
  store("curator-volume", vol.value);
  toast(+vol.value ? "Sound on." : "Muted. M turns the sound on again.");
}
function findSongs() { // / or Ctrl+K: the search box of the page you're on, or else the one on Songs
  const box = $("#song-search");
  if (box) { box.focus(); box.select(); return; }
  wantSearch = true;
  location.hash = "#/songs";
}
function playKeys(e) { // the player's letters: true when the key was one of them
  const k = e.key, s = current();
  if ((k === "N" || k === "P") && e.shiftKey) { if (s) step(k === "N" ? 1 : -1); return true; } // (with Shift, like Shift and an arrow: on Now Playing, N alone gives the picture another version)
  if (k === "l" || k === "L") {
    if (s) { const was = isFavourite(s); toggleFavourite(s, $("#np-heart")).then(() => { if (isFavourite(s) !== was) toast(was ? `Took ${songName(s) || s.file} out of Favourites.` : `Added ${songName(s) || s.file} to Favourites.`); }); }
    return true;
  }
  if (k === "m" || k === "M") { clearTimeout(muteSoon); muteSoon = setTimeout(() => { muteSoon = 0; toggleMute(); }, 350); return true; }
  if (k === "o" || k === "O") { $("#now-toggle").click(); return true; }
  if (k === "?") { showKeys(); return true; }
  return false;
}
function showKeys() { // every key there is, on one card
  const keys = (...combos) => el("dt", {}, combos.map((c, i) => [i ? " or " : null, el("kbd", {}, c)]));
  const group = (title, rows) => [el("h3", {}, title), el("dl", { class: "keys-list" }, rows.filter(Boolean).map(([k, what]) => [k, el("dd", {}, what)]))];
  modal("Keyboard shortcuts", () => [el("div", { class: "keys-sheet" },
    group("Playing", [[keys("Space"), "Play or pause"], [keys("←", "→"), "Back or on 10 seconds"], [keys("Shift+N", "Shift+→"), "The next song"], [keys("Shift+P", "Shift+←"), "The song before"],
      [keys("L"), "Add the song playing to Favourites, or take it out"], [keys("M"), "Mute, and the sound on again"]]),
    group("Getting around", [[keys("O"), "Now Playing, open or closed"], FX && !calm.matches ? [keys("F"), "Just the picture"] : null, [keys("/", "Ctrl+K"), "Search"], [keys("Esc"), "Close what's open"], [keys("?"), "This list"]]),
    group("Several songs at once, on Songs", [[keys("Ctrl+click"), "Select a song, or unselect it"], [keys("Shift+click"), "Select the songs from the last one you selected to this one"], [keys("Ctrl+A"), "Select every song listed"], [keys("Esc"), "Clear the selection"]]),
    FX && !calm.matches ? group("On Now Playing, with an effect on", [[keys("V"), "The next effect"], [keys("N"), "Another version of it"], canRecord() ? [keys("R"), "Record it, or stop"] : null, [keys("K"), "In full view: keep the controls on screen"]]) : null,
    extra("curator") ? group("Quick To check", [[keys("1–9"), "Answer"], [keys("N"), "Skip"], [keys("B"), "Back"], [keys("U"), "Undo"], [keys("R"), "Start the song again"]]) : null)]);
}
window.addEventListener("keydown", (e) => {
  if ($("dialog[open]")) return; // the box over the page has the keyboard
  if (e.key === "Escape" && document.body.classList.contains("deck-more")) { setMore(false); return e.preventDefault(); } // (only the sheet, not the page under it as well)
  const typing = /^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName), spelled = spelling === e;
  if (spelled && muteSoon) { clearTimeout(muteSoon); muteSoon = 0; } // that M was the start of a word
  if ((e.ctrlKey || e.metaKey) && !e.altKey && !e.shiftKey && e.key.toLowerCase() === "k") { findSongs(); return e.preventDefault(); } // a search, from anywhere (a text box too)
  if ((e.ctrlKey || e.metaKey) && !e.altKey && !e.shiftKey && e.key.toLowerCase() === "a" && !typing && chosenPaint && $(".table tr[data-song]")) { choose(S.list, true); return e.preventDefault(); } // on Songs, every song listed rather than the page's words
  if (!typing && quickKeys && quickKeys(e)) return e.preventDefault();
  if (e.key === "Escape" && fxFull) return fullFx(false);
  const letter = !typing && !e.ctrlKey && !e.altKey && !e.metaKey && !spelled; // a key that's a shortcut, not part of a word being typed
  if (letter && FX && e.key === "f") { goFull(); return e.preventDefault(); } // just the picture, from anywhere
  if (letter && FX && onNowPage() && e.key === "v") { // the next effect
    const all = ["", ...FX.names.flatMap(([k]) => fxStyles[k].map(([style]) => style))];
    setFx(all[(all.indexOf(fxName) + 1) % all.length]);
    return e.preventDefault();
  }
  if (letter && fxFull && e.key === "k" && !e.repeat) { setFullKeep(!fxKeep); toast(fxKeep ? "The controls stay on screen." : "The controls go when the mouse rests."); return e.preventDefault(); } // keep the controls, or let them go
  if (letter && FX && fxName && onNowPage() && e.key === "n") { FX.another(); return e.preventDefault(); } // another version of it
  if (letter && FX && fxName && onNowPage() && e.key === "r" && !e.repeat && canRecord()) { toggleRecord(); return e.preventDefault(); } // start or stop recording it
  if (letter && !e.repeat && playKeys(e)) return e.preventDefault();
  if (e.key === "Escape") { if (onNowPage()) closeNow(); else if (chosen.size) unchoose(); else if (!roomy.matches) closeDrawer(); }
  else if (e.code === "Space" && !typing && !(e.target.closest && e.target.closest("button, a, summary, [role=button]"))) { e.preventDefault(); togglePlay(); } // on a button, a link, a fold or a chart's column, Space presses that instead
  else if ((e.key === "ArrowLeft" || e.key === "ArrowRight") && !typing && !e.ctrlKey && !e.altKey && !e.metaKey && current()) { // ten seconds either way, or with Shift a song
    e.preventDefault();
    const way = e.key === "ArrowRight" ? 1 : -1;
    if (e.shiftKey) step(way);
    else if (audio.duration) audio.currentTime = Math.max(0, Math.min(audio.duration - 0.5, audio.currentTime + way * 10));
  }
  else if (e.key === "/" && !typing) { e.preventDefault(); findSongs(); }
});
async function safeLoad() {
  try { await load(); paintPanel(); followFile(); return true; } catch { view.replaceChildren(el("p", { class: "empty" }, "Couldn't read the library. Is the server still running?")); return false; }
}
safeLoad().then((ok) => {
  if (!ok) return;
  if (!S.setup) restoreSpot();
  route();
});
