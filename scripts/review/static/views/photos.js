// The Photos view: every photo, large, labelled by keyboard. Colour labels (r, y, g, b, v), a rating
// (0 to 5), reject (x), tags (t) and people (p) from manual/tags.csv, and a short story (w). Labels go to
// manual/photo_labels.csv, stories to manual/photo_stories/; make sidecars turns the labels into
// darktable sidecars. It's built to never wait: the next photos are decoded ahead, and a key changes
// the page at once while the saves follow behind it, in order (v1 design View 106, D-106).
import {
  Queue, SETTINGS, api, fmtDay, fmtWhen, go, html, plain, toast, undo, useEffect, useEvent, useKeys, useLayoutEffect, useMemo, useRef, useState,
} from "../lib.js";

const SWATCH = { red: "#e53935", yellow: "#fbc02d", green: "#43a047", blue: "#1e88e5", purple: "#8e24aa" };
const AHEAD = 6, BEHIND = 2, PREFETCH = 40, ROW = 58;
const BLANK = { rating: 0, colours: [], tags: [] };
const words = t => (t.trim() ? t.trim().split(/\s+/).length : 0);
const hasLabel = l => !!(l && (l.rating || l.colours.length || l.tags.length));
const same = (a, b) => a.rating === b.rating && a.colours.join() === b.colours.join() && a.tags.join() === b.tags.join();
export const timings = window.photoTimings = [];  // key to photo rendered and shown, in ms (R-PERF-102)

// A photo's labels as photo_labels.csv holds them (store.py puts them in this order too)
const asRow = (file, l) => ({ file, rating: l.rating ? String(l.rating) : "", colours: l.colours.join(";"), tags: [...l.tags].sort().join(";") });

let NAMES = {};  // what each colour means to the author (settings photos.colour_names)
const named = c => NAMES[c] || c;

function Dots({ l }) {
  return html`<span class="labels">${l.rating === -1 ? html`<span class="rejected">✕</span>` : l.rating > 0 ? html`<span class="stars">${"★".repeat(l.rating)}</span>` : ""}
    ${l.colours.map(c => html`<span class="dot" title=${named(c)} style=${`background:${SWATCH[c]}`}></span>`)}</span>`;
}

// The middle: the photo, the ones either side already decoded beneath it, its thumbnail under all of
// them while its preview loads
function Stage({ list, index, center, children }) {
  const photo = list[index];
  const ref = useRef();
  const pool = list.slice(Math.max(0, center - BEHIND), center + AHEAD + 1);
  useEffect(() => {  // fetch the next ones into the browser's cache, at low priority
    for (const p of list.slice(center + AHEAD + 1, center + AHEAD + 1 + PREFETCH)) {
      if (prefetched.has(p.preview)) continue;
      prefetched.add(p.preview);
      fetch(p.preview, { priority: "low" }).catch(() => prefetched.delete(p.preview));
    }
  }, [center, list]);
  useEffect(() => {  // decode the ones read ahead now: Chrome doesn't decode an image it isn't drawing
    for (const img of ref.current ? ref.current.querySelectorAll("img:not(.on):not(.under)") : []) {
      if (!img.dataset.decoded) { img.dataset.decoded = "1"; img.decode().catch(() => { delete img.dataset.decoded; }); }
    }
  }, [center, list]);
  useLayoutEffect(() => {  // how long from the key to the photo rendered, and on screen (the next frame)
    if (!pressed.at || !photo) return;
    const at = pressed.at, rendered = Math.round(performance.now() - at); pressed.at = 0;
    const img = ref.current && ref.current.querySelector("img.on");
    const done = () => requestAnimationFrame(() => timings.push({ rendered, shown: Math.round(performance.now() - at) }));
    if (img && !img.complete) img.addEventListener("load", done, { once: true }); else done();
  }, [photo && photo.file]);
  if (!photo) return html`<main class="main stage"><div class="empty">No photos here.</div></main>`;
  const inPool = pool.some(p => p.file === photo.file);
  return html`<main class="main stage" ref=${ref}>
    <img class="under" src=${photo.thumb} alt="" />
    ${pool.map(p => html`<img key=${p.file} src=${p.preview} alt="" decoding="async"
      class=${p.file === photo.file ? "on" : ""} />`)}
    ${!inPool && html`<span class="loading small">skipping…</span>`}
    ${children}</main>`;
}
const prefetched = new Set();
const pressed = { at: 0 };

// How well what's typed matches a tag, lower is better, or null: its letters in order anywhere in the
// tag (b_f and bf both find bike_fix). A letter costs nothing where it follows the last one or starts
// a word of the tag (after _ or -), so initials and runs of letters match best; a typed _ or - just
// moves to the next word. Each letter goes to a word start if one is ahead, else where it first fits
export function fuzzy(typed, tag) {
  const starts = [...tag.matchAll(/(?:^|[_-])([^_-])/g)].map(m => m.index + m[0].length - 1);
  let at = 0, score = 0;
  for (const ch of typed) {
    if (tag[at] === ch) { at += 1; continue; }  // follows on
    if (ch === "_" || ch === "-") {  // the next word, wherever it is
      const sep = tag.slice(at).search(/[_-]/);
      if (sep < 0) return null;
      at += sep + 1; continue;
    }
    const word = starts.find(j => j >= at && tag[j] === ch);
    const i = word ?? tag.indexOf(ch, at);
    if (i < 0) return null;
    score += word != null ? 0 : 1 + (i - at) / 10;
    at = i + 1;
  }
  return tag === typed ? -1 : score + (tag.startsWith(typed[0] || "") ? 0 : 0.5);  // exact first
}

// Pick tags (t: every group, the writing ones first) or people (p: the people group); a name that
// isn't in the list is added to it, with its group, then put on the photo
function Picker({ mode, tags, groups, on, some, onToggle, onAdd, onClose }) {
  const [q, setQ] = useState(""), [hi, setHi] = useState(0), [adding, setAdding] = useState(null);
  const input = useRef(), list = useRef();
  useEffect(() => { input.current && input.current.focus(); }, [adding == null]);
  useKeys({ Escape: () => (adding ? setAdding(null) : onClose()) });
  const rank = g => { const i = ["story", "blog"].indexOf(g); return i < 0 ? 2 + groups.indexOf(g) : i; };
  const name = q.trim().toLowerCase().replace(/\s+/g, "_");
  const options = useMemo(() => tags.filter(t => mode !== "people" || t.group === "people")
    .map(t => ({ ...t, score: q ? fuzzy(plain(name), plain(t.tag)) : 0 })).filter(t => t.score != null)
    .sort((a, b) => a.score - b.score || (q ? a.tag.length - b.tag.length : 0) || rank(a.group) - rank(b.group)
      || a.tag.localeCompare(b.tag)), [q, tags, mode]);
  const canAdd = name && !tags.some(t => t.tag === name);
  const all = canAdd ? [...options, { add: name }] : options;
  const at = Math.min(hi, all.length - 1);
  useEffect(() => { const el = list.current && list.current.children[at]; el && el.scrollIntoView({ block: "nearest" }); }, [at]);
  const choose = o => {
    if (!o) return;
    if (o.add) {
      if (!/^[a-z0-9][a-z0-9_-]*$/.test(o.add)) return toast("A tag is lower-case letters, digits, _ and -", { error: true });
      return setAdding({ tag: o.add, group: mode === "people" ? "people" : "photo", description: "" });
    }
    onToggle(o.tag); setQ(""); setHi(0);
  };
  const keys = e => {
    if (e.key === "ArrowDown" || (e.key === "n" && e.ctrlKey)) { e.preventDefault(); setHi(Math.min(at + 1, all.length - 1)); }
    else if (e.key === "ArrowUp" || (e.key === "p" && e.ctrlKey)) { e.preventDefault(); setHi(Math.max(at - 1, 0)); }
    else if (e.key === "Enter" && !e.ctrlKey) { e.preventDefault(); choose(all[at]); }
  };
  if (adding) {
    const confirm = e => { if (e.key === "Enter") { e.preventDefault(); onAdd(adding).then(() => { setAdding(null); setQ(""); }, () => {}); } };
    return html`<div class="picker"><h3>New ${adding.group === "people" ? "person" : "tag"}: <b>${adding.tag}</b></h3>
      <label class="small muted">Group</label>
      <select onKeyDown=${confirm} onChange=${e => setAdding({ ...adding, group: e.target.value })}>
        ${groups.map(g => html`<option value=${g} selected=${g === adding.group}>${g}</option>`)}</select>
      <label class="small muted">Description ${adding.group === "story" ? "(needed: Claude tags events by it)" : "(optional)"}</label>
      <input ref=${input} value=${adding.description} onKeyDown=${confirm} placeholder="what it's for"
        onInput=${e => setAdding({ ...adding, description: e.target.value })} />
      <p class="small muted"><kbd>Enter</kbd> adds it and puts it on the photo · <kbd>Tab</kbd> group · <kbd>Esc</kbd> back</p></div>`;
  }
  return html`<div class="picker"><h3>${mode === "people" ? "People" : "Tags"}</h3>
    <input ref=${input} value=${q} placeholder=${mode === "people" ? "a name" : "a tag"}
      onInput=${e => { setQ(e.target.value); setHi(0); }} onKeyDown=${keys} />
    <ul ref=${list}>${all.map((o, i) => o.add
      ? html`<li class=${i === at ? "hi" : ""} onClick=${() => choose(o)}>Add <b>${o.add}</b>…</li>`
      : html`<li class=${i === at ? "hi" : ""} onClick=${() => choose(o)}>
          <span class="check">${on.has(o.tag) ? "✓" : some.has(o.tag) ? "–" : ""}</span>${o.tag}
          <span class="grow"></span><span class="small muted">${o.group}</span></li>`)}</ul>
    <p class="small muted"><kbd>↑</kbd><kbd>↓</kbd> choose · <kbd>Enter</kbd> on or off · <kbd>Esc</kbd> done</p></div>`;
}

// A photo's story: Ctrl+Enter or Esc saves and closes (D-109); over the limit it stays open
function StoryBox({ text, limit, onSave }) {
  const [t, setT] = useState(text || "");
  const ref = useRef();
  useEffect(() => { const el = ref.current; if (el) { el.focus(); el.selectionStart = el.selectionEnd = el.value.length; } }, []);
  const n = words(t);
  const save = () => (n > limit ? toast(`A story is ${limit} words at most: this is ${n}`, { error: true }) : onSave(t));
  useKeys({ Escape: save, Enter: save });
  return html`<div class="storybox"><textarea ref=${ref} value=${t} onInput=${e => setT(e.target.value)}
      placeholder="What happened here…"></textarea>
    <div class="row small"><span class=${n > limit ? "bad" : "muted"}>${n} / ${limit} words</span><span class="grow"></span>
      <span class="muted"><kbd>Ctrl+Enter</kbd> or <kbd>Esc</kbd> saves · emptied, it's removed</span></div></div>`;
}

const KEYS = [["j / k, → / ←", "next / previous"], ["Shift+j / k", "select more"], ...Object.keys(SWATCH).map(c => [c === "purple" ? "v" : c[0], () => named(c)]),
  ["0 … 5", "rating"], ["x", "reject"], ["t", "tags"], ["p", "people"], [".", "add the last tags again"],
  ["w", "write a story"], ["n", "next unlabelled"], ["a", "the trip only, or every photo"], ["u", "undo"], ["/", "search"]];

// Loads the photos and saves their labels behind the page: what's dirty goes in one change at a time,
// so each base is what the file holds
export function PhotosView({ rest }) {
  const [data, setData] = useState(null), [error, setError] = useState(null);
  const labels = useRef({}), confirmed = useRef({});
  const [stories, setStories] = useState({});
  const [tick, setTick] = useState(0);
  const [saving, setSaving] = useState(0);
  const dirty = useRef(new Set()), busy = useRef(null);
  // When labels started waiting to be saved, and what's wrong if they wait too long: the page then
  // says so in red, rather than looking saved (an hour of labels was once lost that way)
  const waitingSince = useRef(null), failure = useRef(null);
  const [problem, setProblem] = useState(null);
  const bump = () => setTick(t => t + 1);

  const load = async () => {
    try {
      const d = await api("photos");
      confirmed.current = {}; labels.current = {};
      for (const p of d.photos) { confirmed.current[p.file] = p.labels; labels.current[p.file] = p.labels; }
      setStories(Object.fromEntries(d.photos.filter(p => p.story).map(p => [p.file, p.story])));
      NAMES = d.colour_names || {};
      setData(d);
    } catch (e) { setError(e); }
  };
  const pump = () => {
    if (busy.current) return busy.current;
    busy.current = (async () => {
      // Yield first: a run with nothing to send would otherwise finish, and clear busy, before busy is
      // set to it, leaving it set for good, and no label saved again (lost an hour's labels once)
      await null;
      try { while (dirty.current.size) {
        const files = [...dirty.current]; dirty.current.clear();
        const want = Object.fromEntries(files.map(f => [f, labels.current[f]]));
        const changed = files.filter(f => !same(want[f], confirmed.current[f]));
        if (!changed.length) continue;
        const ops = changed.map(f => hasLabel(confirmed.current[f])
          ? { table: "photo_labels", op: "update", key: f, base: asRow(f, confirmed.current[f]), row: asRow(f, want[f]) }
          : { table: "photo_labels", op: "add", row: asRow(f, want[f]) });
        // One photo's saves have one reason, so Undo takes back that photo (D-105)
        const why = changed.length === 1 ? `Label ${changed[0].split("/").pop()}` : `Label ${changed.length} photos`;
        setSaving(s => s + 1);
        try {
          await api("change", { method: "POST", body: { why, ops } });
          for (const f of changed) confirmed.current[f] = want[f];
          failure.current = null;
        } catch (e) {
          if ([400, 404, 409].includes(e.status)) {  // refused: what the server holds stands
            toast(e.status === 409 ? `${e.message}: reloaded` : e.message, { error: true });
            for (const f of changed) if (labels.current[f] === want[f]) labels.current[f] = confirmed.current[f];
            bump();
            if (e.status === 409) { dirty.current.clear(); await load(); }
          } else {  // the server is down or failing: keep the labels, and try again
            failure.current = e.status ? `the server answered ${e.status}: ${e.message}` : "the server can't be reached";
            for (const f of changed) dirty.current.add(f);
            await new Promise(r => setTimeout(r, 2000));
          }
        } finally { setSaving(s => s - 1); }
      } } finally {
        busy.current = null;
        if (!dirty.current.size) { waitingSince.current = null; failure.current = null; }
        bump();  // and show it's all saved
      }
    })();
    return busy.current;
  };
  // Every second: labels waiting more than 4 s are a problem, said in red until they're saved
  useEffect(() => {
    const t = setInterval(() => {
      const since = waitingSince.current, pending = dirty.current.size || busy.current;
      if (!pending) waitingSince.current = null;
      const late = pending && since && Date.now() - since > 4000;
      setProblem(late ? { seconds: Math.round((Date.now() - since) / 1000), why: failure.current } : null);
    }, 1000);
    return () => clearInterval(t);
  }, []);
  // Leaving with labels not yet saved asks first
  useEffect(() => {
    const warn = e => { if (dirty.current.size || busy.current) { e.preventDefault(); e.returnValue = ""; } };
    addEventListener("beforeunload", warn);
    return () => removeEventListener("beforeunload", warn);
  }, []);
  const drain = async () => { while (busy.current || dirty.current.size) await (busy.current || pump()); };
  useEffect(() => { load(); }, []);
  // Saves of ours don't announce themselves; a change from elsewhere (Undo) or a rebuild reloads
  const reload = useMemo(() => () => drain().then(load), []);
  useEvent("changed", reload);
  useEvent("rebuilt", reload);

  if (error) return html`<div class="empty">Couldn't load the photos: ${error.message}</div>`;
  if (!data) return html`<div class="empty">Loading the photos…</div>`;
  const put = (files, fn) => {
    for (const f of files) { labels.current[f] = fn(labels.current[f], f); dirty.current.add(f); }
    waitingSince.current ||= Date.now();
    bump(); pump();
  };
  return html`<${Labeller} rest=${rest} data=${data} setData=${setData} labels=${labels.current} stories=${stories}
    setStories=${setStories} put=${put} drain=${drain} saving=${saving + dirty.current.size} version=${tick}
    problem=${problem} />`;
}

function Labeller({ rest, data, setData, labels, stories, setStories, put, drain, saving, version, problem }) {
  const [tab, setTab] = useState("all"), [search, setSearch] = useState("");
  const [anchor, setAnchor] = useState(null);
  const [overlay, setOverlay] = useState(null);  // "tags", "people" or "story"
  const [centerFile, setCenterFile] = useState(null);
  const [tripOnly, setTripOnly] = useState(true);  // the photos of the trip's days only (settings trip)
  // The colour filter, as darktable's: each colour neutral, must match (in) or must not (out), a click
  // stepping through them; all rules must hold (and) or any one (or)
  const [colourRule, setColourRule] = useState({}), [colourAll, setColourAll] = useState(true);
  const last = useRef([]), settle = useRef(null);  // last: the tags last added, for .

  // ---- the list: tabs, search, and the photo selected (in the URL by name)
  const photos = data.photos;
  const byName = useMemo(() => new Map(photos.map(p => [p.name, p])), [data]);
  const selectedFile = (rest[0] && byName.get(rest[0]) || {}).file;
  const is = {
    all: () => true, unlabelled: p => !hasLabel(labels[p.file]), rejected: p => labels[p.file].rating === -1,
    story: p => !!stories[p.file], ...Object.fromEntries(Object.keys(SWATCH).map(c => [c, p => labels[p.file].colours.includes(c)])),
  };
  const q = plain(search);
  const { start, end } = SETTINGS.trip;
  const day = p => (p.when ? p.when.local : p.taken).slice(0, 10);  // local, or the camera's for the unplaced
  const pool = useMemo(() => (tripOnly ? photos.filter(p => day(p) >= start && day(p) <= end) : photos), [data, tripOnly]);
  const inPool = useMemo(() => (tripOnly ? new Set(pool.map(p => p.file)) : null), [pool]);
  // The tabs' counts and contents go over every photo: worked out again only once labelling pauses,
  // never as you step or label (the photo you're on stays in the list meanwhile)
  const [settled, setSettled] = useState(version);
  useEffect(() => { const t = setTimeout(() => setSettled(version), 400); return () => clearTimeout(t); }, [version]);
  const rules = Object.entries(colourRule).filter(([, r]) => r);
  const colourOk = p => {
    const held = rules.map(([c, r]) => labels[p.file].colours.includes(c) === (r === "in"));
    return colourAll ? held.every(Boolean) : held.some(Boolean);
  };
  const matching = useMemo(() => (tab === "all" && !q && !rules.length ? null : new Set(pool.filter(p => is[tab](p)
    && (!rules.length || colourOk(p))
    && (!q || plain(`${p.name} ${p.town} ${labels[p.file].tags.join(" ")}`).includes(q))).map(p => p.file))),
  [pool, tab, q, settled, stories, colourAll, rules.map(r => r.join(":")).join()]);
  const counts = useMemo(() => Object.fromEntries(Object.keys(is).map(k => [k, pool.filter(is[k]).length])), [pool, settled, stories]);
  const shown = f => (matching ? matching.has(f) : !inPool || inPool.has(f));
  // The photo you're on stays in the list while you label it out of the tab (or it's outside the trip)
  const sticky = [selectedFile, anchor].filter(f => f && !shown(f));
  const list = useMemo(() => (sticky.length ? photos.filter(p => shown(p.file) || sticky.includes(p.file))
    : matching ? pool.filter(p => matching.has(p.file)) : pool), [pool, matching, sticky.join()]);
  const keys = useMemo(() => list.map(p => p.file), [list]);
  const items = useMemo(() => list.map(p => ({ key: p.file, p })), [list]);
  const index = Math.max(0, keys.indexOf(selectedFile));
  const photo = list[index];
  const a = anchor && keys.includes(anchor) ? keys.indexOf(anchor) : index;
  const selection = photo ? keys.slice(Math.min(a, index), Math.max(a, index) + 1) : [];
  const center = keys.includes(centerFile) ? keys.indexOf(centerFile) : index;
  useEffect(() => { if (photo && !pressed.repeat) setCenterFile(photo.file); }, [photo && photo.file]);
  useEffect(() => { if (photo && photo.name !== rest[0]) go("photos", photo.name); }, [photo && photo.file]);

  const select = (file, extend = false) => {
    if (!file) return;
    if (!extend) setAnchor(null); else if (!anchor) setAnchor(photo.file);
    go("photos", file.split("/").pop());
  };
  const move = (by, e, extend = false) => {
    pressed.at = performance.now(); pressed.repeat = !!(e && e.repeat);
    const next = keys[Math.max(0, Math.min(keys.length - 1, index + by))];
    select(next, extend);
    if (pressed.repeat) {  // a key held down: read ahead only once it's let go
      clearTimeout(settle.current);
      settle.current = setTimeout(() => { pressed.repeat = false; setCenterFile(next); }, 150);
    }
  };
  const label = fn => put(selection, fn);
  const toggleColour = c => {
    const allHave = selection.every(f => labels[f].colours.includes(c));
    label(l => ({ ...l, colours: data.colours.filter(x => (x === c ? !allHave : l.colours.includes(x))) }));
  };
  const toggleTag = tag => {
    const allHave = selection.every(f => labels[f].tags.includes(tag));
    if (!allHave) last.current = [...new Set([...last.current, tag])];
    label(l => ({ ...l, tags: allHave ? l.tags.filter(t => t !== tag) : [...new Set([...l.tags, tag])].sort() }));
  };
  const addTag = async t => {
    try {
      await api("change", { method: "POST", body: { why: `New tag ${t.tag}`, ops: [{ table: "tags", op: "add", row: t }] } });
    } catch (e) { toast(e.message, { error: true }); throw e; }
    data.tags.push(t);
    setData({ ...data });
    toggleTag(t.tag);
  };
  const saveStory = async text => {
    const file = photo.file, body = text.trim();
    try {
      await api("change", { method: "POST", body: { why: `Story for ${photo.name}`,
        ops: [{ text: ["photo_stories", photo.name], op: body ? "put" : "drop", body }] } });
      setStories(s => { const n = { ...s }; if (body) n[file] = body; else delete n[file]; return n; });
      setOverlay(null);
    } catch (e) { toast(e.message, { error: true }); }
  };
  const openPicker = mode => { last.current = []; setOverlay(mode); };

  useKeys(overlay || !photo ? {} : {
    j: e => move(1, e), k: e => move(-1, e), ArrowRight: e => move(1, e), ArrowLeft: e => move(-1, e),
    ArrowDown: e => move(1, e), ArrowUp: e => move(-1, e), J: e => move(1, e, true), K: e => move(-1, e, true),
    r: () => toggleColour("red"), y: () => toggleColour("yellow"), g: () => toggleColour("green"),
    b: () => toggleColour("blue"), v: () => toggleColour("purple"),
    ...Object.fromEntries([0, 1, 2, 3, 4, 5].map(n => [String(n), () => label(l => ({ ...l, rating: n }))])),
    x: () => { const all = selection.every(f => labels[f].rating === -1); label(l => ({ ...l, rating: all ? 0 : -1 })); },
    t: () => openPicker("tags"), p: () => openPicker("people"),
    w: () => (selection.length === 1 ? setOverlay("story") : toast("A story is for one photo: Esc, then w")),
    ".": () => { if (last.current.length) label(l => ({ ...l, tags: [...new Set([...l.tags, ...last.current])].sort() })); },
    n: () => { const next = list.slice(index + 1).find(p => !hasLabel(labels[p.file])); next ? select(next.file) : toast("No unlabelled photo after this one"); },
    u: () => drain().then(undo),
    a: () => setTripOnly(t => !t),
    Escape: () => { document.activeElement.blur(); setAnchor(null); },
  });

  const l = photo ? labels[photo.file] : BLANK;
  const on = new Set(selection.map(f => labels[f].tags).reduce((x, y) => x.filter(t => y.includes(t)), selection.length ? labels[selection[0]].tags : []));
  const some = new Set(selection.flatMap(f => labels[f].tags));
  const groupOf = Object.fromEntries(data.tags.map(t => [t.tag, t.group]));
  const people = l.tags.filter(t => groupOf[t] === "people"), others = l.tags.filter(t => groupOf[t] !== "people");
  const tabs = [{ key: "all", label: "All", count: pool.length }, { key: "unlabelled", label: "Unlabelled", count: counts.unlabelled },
    { key: "rejected", label: "Rejected", count: counts.rejected }, { key: "story", label: "✎ Written", count: counts.story },
    ...Object.keys(SWATCH).map(c => ({ key: c, label: html`<span class="dot" style=${`background:${SWATCH[c]}`}></span> ${named(c)}`, count: counts[c] }))];
  const row = it => html`<div class="photorow"><img src=${it.p.thumb} loading="lazy" alt="" />
    <div class="grow"><div class="t"><b>${it.p.name}</b>${it.p.camera === "sony"
      && html`<span class="cam">${it.p.raw ? "raw" : "Sony"}</span>`}<${Dots} l=${labels[it.p.file]} /></div>
      <div class="s">${it.p.when ? fmtWhen(it.p.when, { weekday: false }) : it.p.taken.replace("T", " ")}${it.p.town ? " · " + it.p.town : ""}
        ${stories[it.p.file] ? " · ✎" : ""}</div></div></div>`;
  return html`<div class="view photo-view">
    <${Queue} items=${items} selected=${photo && photo.file} onSelect=${f => select(f)}
      top=${html`<label class="triponly small"><input type="checkbox" checked=${tripOnly}
        onChange=${e => setTripOnly(e.target.checked)} /><span class="grow">${`The trip only: ${fmtDay(start, { weekday: false })} to ${fmtDay(end, { weekday: false })}`}</span><kbd>a</kbd></label>
        <div class="colourfilter small"><span class="grow">Colours:</span>${Object.keys(SWATCH).map(c => {
          const r = colourRule[c] || "";
          return html`<button class=${"cf " + (r || "neutral")} style=${`--c:${SWATCH[c]}`}
            title=${`${named(c)}: ${r === "in" ? "must have it" : r === "out" ? "must not have it" : "either"} (click to change)`}
            onClick=${() => setColourRule(x => ({ ...x, [c]: { "": "in", in: "out", out: "" }[r] }))}></button>`;
        })}<button class=${"cfop" + (rules.length > 1 ? "" : " idle")} onClick=${() => setColourAll(x => !x)}
          title=${colourAll ? "AND: every colour rule must hold (click for OR)" : "OR: any one colour rule is enough (click for AND)"}>${colourAll ? "∧" : "∨"}</button></div>`}
      tabs=${tabs} tab=${tab} setTab=${t => { setTab(t); setAnchor(null); }} search=${search} setSearch=${setSearch}
      row=${row} rowHeight=${ROW} marked=${new Set(selection.length > 1 ? selection : [])}
      foot=${html`${list.length ? index + 1 : 0} of ${list.length} · ${pool.length ? Math.round(100 * (pool.length - counts.unlabelled) / pool.length) : 0}% labelled${selection.length > 1 ? ` · ${selection.length} selected` : ""} · ${problem ? html`<b class="bad">NOT SAVED</b>` : saving ? "saving…" : "saved"}`} />
    <${Stage} list=${list} index=${index} center=${center}>
      ${problem && html`<div class="unsaved"><b>Not saved: labels have waited ${problem.seconds} s</b>
        ${problem.why ? ` (${problem.why}; trying again every 2 s)` : " (the save queue isn't moving)"}.
        Don't reload or close this tab: they're only here until they're saved.</div>`}
      ${photo && (hasLabel(l) || selection.length > 1) && html`<div class="badges"><${Dots} l=${l} />${selection.length > 1
        && html`<span class="pill">${selection.length} photos</span>`}</div>`}
      ${(overlay === "tags" || overlay === "people") && html`<${Picker} mode=${overlay} tags=${data.tags} groups=${data.groups}
        on=${on} some=${some} onToggle=${toggleTag} onAdd=${addTag} onClose=${() => setOverlay(null)} />`}
      ${overlay === "story" && html`<${StoryBox} key=${photo.file} text=${stories[photo.file]} limit=${data.story_words} onSave=${saveStory} />`}
    <//>
    <aside class="inspector">${photo && html`
      <h2>${photo.name}</h2>
      <dl class="facts">
        <dt>Taken</dt><dd>${photo.when ? fmtWhen(photo.when) : photo.taken ? `${photo.taken.replace("T", " ")} (camera time)` : "unknown"}</dd>
        <dt>Camera</dt><dd>${photo.camera === "phone" ? "phone" : photo.raw ? "Sony: raw only (its embedded preview)"
          : html`Sony <span class="muted">(labels go to its raw too, if it has one)</span>`}</dd>
        <dt>Place</dt><dd>${[photo.town, photo.country].filter(Boolean).join(", ") || html`<span class="muted">not placed</span>`}</dd>
        <dt>Rating</dt><dd>${l.rating === -1 ? html`<span class="bad">rejected</span>` : l.rating ? "★".repeat(l.rating) : html`<span class="muted">none</span>`}</dd>
        <dt>Colours</dt><dd>${l.colours.length ? l.colours.map(c => html`<span class="chip"><span class="dot" style=${`background:${SWATCH[c]}`}></span> ${named(c)}</span> `)
          : html`<span class="muted">none</span>`}</dd></dl>
      <h3>Tags</h3>${others.length ? html`<div class="row">${others.map(t => html`<span class="chip">${t}
        <span class="muted small">${groupOf[t] || "not in the list"}</span></span>`)}</div>` : html`<p class="muted small">None: <kbd>t</kbd></p>`}
      <h3>People</h3>${people.length ? html`<div class="row">${people.map(t => html`<span class="chip">${t}</span>`)}</div>`
        : html`<p class="muted small">None: <kbd>p</kbd></p>`}
      <h3>Story</h3>${stories[photo.file] ? html`<p class="story">${stories[photo.file]}</p>` : html`<p class="muted small">None: <kbd>w</kbd></p>`}
      <h3>Keys</h3><div class="keys small">${KEYS.map(([k, v]) => html`<kbd>${k}</kbd><span>${typeof v === "function" ? v() : v}</span>`)}</div>`}
    </aside></div>`;
}
