// The Days view: every day of the trip in one list, to scroll or search (by date, place, name, tag or any
// word an event says), and for the day picked, what the trip left from it: the route, the stay, the
// photos, the events and the diary entries, as the Story view shows a story's days. Only read.
import {
  Facts, MapView, Pill, Queue, colour, dot, fmtDay, fmtKm, go, html, photoUrl, plain, step, thumbUrl, useData,
  useEffect, useKeys, useLayer, useMemo, useState,
} from "../lib.js";
import { EntryPlayer } from "./diary.js";

const MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"];
// A date typed in: 2024-10-30, 30 Oct 2024, Thursday 30 October 2024, Oct 30, 2024, 30/10/2024 or 30.10.24;
// with no year, the first day of the trip with that month and day. Returns "YYYY-MM-DD" or "".
function parseDate(text, trip) {
  const t = text.toLowerCase().replace(/[,.]/g, " ").replace(/(\d)(st|nd|rd|th)\b/g, "$1").trim();
  let y, m, d, n;
  if ((n = t.match(/^(\d{4})[-\/ ](\d{1,2})[-\/ ](\d{1,2})$/))) [y, m, d] = [+n[1], +n[2], +n[3]];
  else if ((n = t.match(/^(\d{1,2})[-\/ ](\d{1,2})[-\/ ](\d{2}|\d{4})$/))) [d, m, y] = [+n[1], +n[2], +n[3]];
  else {
    const words = t.split(/[\s\/-]+/).filter(w => w && !/^(mon|tue|wed|thu|fri|sat|sun)[a-z]*$/.test(w));
    const mi = words.findIndex(w => w.length >= 3 && MONTHS.includes(w.slice(0, 3)));
    if (mi < 0) return "";
    m = MONTHS.indexOf(words[mi].slice(0, 3)) + 1;
    const nums = words.filter((_, i) => i !== mi);
    if (!nums.length || nums.length > 2 || nums.some(w => !/^\d+$/.test(w))) return "";
    d = +nums[0]; y = nums[1] ? +nums[1] : 0;
    if (nums[1] && nums[0].length === 4) [y, d] = [+nums[0], +nums[1]];
  }
  if (y && y < 100) y += 2000;
  if (m < 1 || m > 12 || d < 1 || d > 31) return "";
  const mmdd = `-${String(m).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
  if (y) return `${y}${mmdd}`;
  return trip.find(x => x.endsWith(mmdd)) || "";
}

function Day({ iso }) {
  const data = useData(`days/${iso}`, [iso]);
  const [map, setMap] = useState(null), [pick, setPick] = useState(null);
  const d = data.data;
  useEffect(() => setPick(null), [iso]);
  useLayer(map, g => {
    if (!d || !map) return;
    let run = [], cls = null;
    const flush = () => run.length > 1 && L.polyline(run, { color: colour(cls), weight: 3, dashArray: cls === "predicted" ? "6 5" : null }).addTo(g);
    for (const p of d.route.filter(p => p[5] === iso)) { if (p[3] !== cls) { flush(); run = run.length ? [run[run.length - 1]] : []; cls = p[3]; } run.push([p[0], p[1]]); }
    flush();
    d.stays.forEach(s => s.lat != null && dot(s.lat, s.lon, { colour: "#1f77b4", radius: 7 }).bindTooltip(`Stay: ${s.town}`).addTo(g));
    d.photos.forEach((p, i) => p.lat && dot(+p.lat, +p.lon, { colour: "#ff7f0e", radius: 4 })
      .bindTooltip(`${p.local_time} · ${p.town}`).on("click", () => setPick({ type: "photo", i })).addTo(g));
    d.entries.forEach(e => e.lat && dot(+e.lat, +e.lon, { colour: "#9467bd", radius: 5 })
      .bindTooltip(`${e.kind} ${e.local_time}`).on("click", () => setPick({ type: "entry", key: e.key })).addTo(g));
    const pts = [...d.route.filter(p => p[5] === iso).map(p => [p[0], p[1]]), ...d.photos.filter(p => p.lat).map(p => [+p.lat, +p.lon])];
    if (pts.length) map.fitBounds(L.latLngBounds(pts), { padding: [30, 30], maxZoom: 14 });
  }, [d, map]);
  const entry = useData(pick && pick.type === "entry" ? `story/entry/${pick.key}` : null, [pick && pick.key]);

  if (data.error) return html`<div class="empty">${data.error.message}</div>`;
  if (!d) return html`<div class="empty">Loading…</div>`;
  const day = d.days.find(x => x.date === iso), rd = d.ride.days.find(x => x.date === iso);
  const events = d.events.filter(e => e.day === iso);
  const entries = d.entries.filter(e => e.local_date === iso);
  const later = d.entries.filter(e => e.local_date !== iso);
  const hasMap = d.route.some(p => p[5] === iso) || d.photos.some(p => p.lat);

  let side = null;
  if (pick && pick.type === "photo") {
    const p = d.photos[pick.i];
    side = html`<div><img src=${p.view || photoUrl(p.show)} style="max-width:100%;border-radius:6px" />
      <${Facts} facts=${{ time: p.local_time, town: `${p.town} ${p.country}`, "placed by": p.position_source.replace(/_/g, " "), file: p.file, ignored: p.ignored }} /></div>`;
  }
  if (pick && pick.type === "entry" && entry.data) {
    const e = entry.data;
    side = html`<div><h2>${e.stem}</h2><p><a href=${`#/diary/${e.kind}/${e.stem}`}>Review it in Diary</a></p>
      ${(e.events || []).map(ev => html`<div class="event"><b>${ev.title}</b><div class="small muted">${ev.date} ${ev.place}</div><div class="small">${ev.summary}</div></div>`)}
      <${EntryPlayer} entry=${e} quotes=${(e.events || []).map(x => x.quote).filter(Boolean)} /></div>`;
  }
  return html`<div class="days-detail">
    <div class="days-main" style="padding:14px 20px;overflow:auto;height:100%">
      <h2>${fmtDay(iso)}</h2>
      <${Facts} facts=${{ from: day.first ? `${day.first.town} at ${day.first.time}` : "", to: day.last ? `${day.last.town} at ${day.last.time}` : "",
        ...Object.fromEntries(Object.entries(day.km).map(([k, v]) => [k, fmtKm(v)])),
        stayed: d.stays.filter((_, n) => day.stays.includes(n)).map(s => s.town).join(", "),
        ...(rd ? { ridden: fmtKm(rd.km), moving: `${Math.round(rd.moving_s / 60)} min`, climbed: rd.gain_m != null ? `${rd.gain_m} m` : "",
                   average: rd.avg_kmh ? `${rd.avg_kmh} km/h` : "" } : {}) }} />
      ${day.legs.map(n => { const l = d.legs[n]; return html`<div class="rowcard"><span class="swatch" style=${`background:${colour(l.class)}`}></span>
        <div class="grow">${l.mode || l.class} ${l.local_start.slice(11)} · ${l.from} → ${l.to} · ${l.routed_km} km${l.notes ? ` · ${l.notes}` : ""}</div></div>`; })}
      ${hasMap && html`<div style="position:relative;isolation:isolate;height:300px;margin:12px 0;border-radius:6px;overflow:hidden"><${MapView} onReady=${setMap} /></div>`}
      ${events.length > 0 && html`<h3>Events</h3>${events.map(e => html`<div class="event">
        <div class="row"><b class="grow">${e.title}</b>${e.date_guessed === "yes" ? html`<span class="muted small">(a guess)</span>` : ""}</div>
        <div class="small muted">${[e.place, e.people.join(", ")].filter(Boolean).join(" · ")}</div>
        <div>${e.summary}</div>${e.tags.map(t => html`<span class="chip">${t}</span>`)}
        <div class="small"><a onClick=${() => setPick({ type: "entry", key: e.entry })}>from ${e.entry}</a>${e.reviewed ? html` · <${Pill} status=${e.reviewed} />` : ""}</div></div>`)}`}
      ${entries.length > 0 && html`<h3>Diary entries made this day</h3><table class="grid"><tr><th>Time</th><th>Kind</th><th>Where</th><th class="num">Audio (min)</th><th class="num">Words</th><th class="num">Events</th></tr>
        ${entries.map(e => html`<tr class="click" onClick=${() => setPick({ type: "entry", key: e.key })}><td>${e.local_time}</td>
          <td>${e.kind}</td><td>${e.town}</td><td class="num">${e.duration_min || ""}</td><td class="num">${e.words}</td><td class="num">${e.events || ""}</td></tr>`)}</table>`}
      ${later.length > 0 && html`<h3>Entries that recall this day</h3><table class="grid">${later.map(e => html`<tr class="click"
        onClick=${() => setPick({ type: "entry", key: e.key })}><td>${fmtDay(e.local_date, { year: false })}</td><td>${e.kind}</td><td>${e.town}</td><td class="num">${e.events}</td></tr>`)}</table>`}
      ${d.photos.length > 0 && html`<h3>Photos (${d.photos.length})</h3><div class="photos" style="padding:0">${d.photos.map((p, i) => html`<figure onClick=${() => setPick({ type: "photo", i })}>
        <img loading="lazy" src=${thumbUrl(p.file)} /><figcaption>${p.local_time} · ${p.town}</figcaption></figure>`)}</div>`}
      ${!events.length && !entries.length && !d.photos.length && html`<div class="empty">Nothing recorded from this day.</div>`}
    </div>
    ${side && html`<div class="days-side" style="position:absolute;top:0;right:0;bottom:0;width:380px;overflow:auto;padding:14px;background:var(--panel);border-left:1px solid var(--line);z-index:600">
      <button style="float:right" onClick=${() => setPick(null)}>Close</button>${side}</div>`}</div>`;
}

export function DaysView({ rest }) {
  const all = useData("days");
  const [selected] = rest;
  const [search, setSearch] = useState(""), [only, setOnly] = useState("all");
  const list = useMemo(() => {
    const terms = plain(search).split(/\s+/).filter(Boolean);
    return (all.data || []).filter(x => (only === "all" || (only === "photos" ? x.photos : only === "words" ? x.events + x.entries : x.km)))
      .filter(x => { const t = plain(x.text); return terms.every(w => t.includes(w)); })
      .map(x => ({ ...x, key: x.date }));
  }, [all.data, search, only]);
  const select = key => go("days", key);
  useKeys({ j: () => { const n = step(list.map(s => s.key), selected, 1); if (n) select(n); },
            k: () => { const n = step(list.map(s => s.key), selected, -1); if (n) select(n); } });
  const [dateText, setDateText] = useState(""), [dateBad, setDateBad] = useState(false);
  const jump = e => {
    e.preventDefault();
    if (!all.data) return;
    const found = parseDate(dateText, all.data.map(x => x.date));
    if (!found) { setDateBad(true); return; }
    const hit = all.data.find(x => x.date >= found) || all.data[all.data.length - 1];  // the day itself, else the next one
    setDateBad(false); select(hit.date); setDateText("");
  };
  const tabs = [["all", "All"], ["photos", "Photos"], ["words", "Diary"], ["rode", "Rode"]];
  return html`<div class="view wide-main">
    <${Queue} items=${list} selected=${selected} onSelect=${select} search=${search} setSearch=${setSearch} rowHeight=${54}
      top=${html`<form class="triponly small" onSubmit=${jump}><span>Go to date:</span>
        <input type="text" placeholder="30 Oct 2024" title="2024-10-30, 30 Oct 2024, Oct 30 2024, 30/10/2024; without a year, the trip's day with that date" value=${dateText} size="14"
          style=${dateBad ? "outline:2px solid #d62728" : ""} onInput=${e => { setDateText(e.target.value); setDateBad(false); }} /></form>`}
      tabs=${tabs.map(([key, label]) => ({ key, label }))} tab=${only} setTab=${setOnly}
      row=${x => html`<div class="t"><b>${fmtDay(x.date, { year: true })}</b></div>
        <div class="s">${[x.towns.join(", ") || x.stay.join(", "), x.km ? fmtKm(x.km) : "", x.photos ? `${x.photos} photos` : "",
          x.events ? `${x.events} events` : "", x.entries ? `${x.entries} entries` : ""].filter(Boolean).join(" · ")}</div>`}
      foot=${all.data ? `${list.length} of ${all.data.length} days` : ""}
      empty=${all.loading ? "Loading…" : "No days match."} />
    <main class="main" style="position:relative">${selected ? html`<${Day} key=${selected} iso=${selected} />` : html`<div class="empty">Pick a day.</div>`}</main></div>`;
}
