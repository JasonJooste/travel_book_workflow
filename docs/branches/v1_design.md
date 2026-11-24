# Software Design Description
## For Travel book — Phase v1: the refactor

Version 1.1  
Prepared by the author, with Claude  
Personal project  
2026-11-24

**Status: in progress**, as `v1_requirements.md` says.

## Table of Contents
<!-- TOC -->
* [1. Introduction](#1-introduction)
* [2. Design Overview](#2-design-overview)
* [3. Design Views](#3-design-views)
* [4. Decisions](#4-decisions)
* [5. Appendixes](#5-appendixes)
<!-- TOC -->

## Revision History

| Name | Date | Reason For Changes | Version |
|------|------|--------------------|---------|
| Claude | 2026-11-24 | First version | 1.0 |
| Claude | 2026-11-25 | Photo labelling (Views 104 to 107, D-104 to D-109) | 1.1 |

## 1. Introduction

### 1.1 Document Purpose

The detail of phase v1's design that the vision SDD leaves to the phase: the migration, the
review app's API and files, and the decisions taken while building it.

### 1.2 Subject Scope

Phase v1 (`v1_requirements.md`).

### 1.3 Definitions, Acronyms, and Abbreviations

As in the vision documents.

### 1.4 References

The vision SRS and SDD; `v1_requirements.md`.

### 1.5 Document Overview

§3 the views; §4 the decisions taken in this phase.

## 2. Design Overview

### 2.1 Stakeholder Concerns

As the vision §2.1; for this phase, above all that nothing the old project knew is lost.

### 2.2 Selected Viewpoints

Information (the migration's mapping, the photo labels and sidecars), Interface (the API's routes), Composition (the front end's files), Interaction and Resources (the Photos view's reading ahead).

## 3. Design Views

- ID: 101-migration
- Title: From the old project to the new
- Viewpoint: Information
- Representation: A one-off script (kept outside the repo) copied raw/stories (hidden replay and undo files included), story_plans, notes (without tag_index.csv), book.tex, .nvimrc and mounts.toml; processing/manual/* into manual/, each row of stays, travel_modes, known_places and route_ok given a random 8-hex id (vision D-006), route_ok.csv as dismissed.csv (an exact duplicate dropped), notes/tag_index.csv as tags.csv, known_places/picks.csv as place_picks.csv, diary/vocab/glossary.txt and diary/pilot.txt into manual/, manual/.history/<name>-<stamp> as .history/<name>/<stamp>. In stays.csv, the parts of notes matching the found summary's patterns (`Nn: ...`, `MM-DD at ...`, `Nn at <code>`, `from the town row in known_places`, `point: ...`) moved to the new found column. It hard-linked the OSM data, GeoNames and Whisper's models, and the compressed audio (as processing/audio), rewrote valhalla.json for the new paths, and copied the transcripts (asr/whisper; the old processing/transcripts as asr/local) and Claude's answers, renaming every file and `file`/`source` field with whitespace as clean/ names it.
- More Information: Implements R-FUNC-MIG-101. Vision D-006, D-007, D-011.

- ID: 102-api
- Title: The review app's routes
- Viewpoint: Interface
- Representation: `server.py`'s docstring lists them. Changes: `POST /api/change {"why": text, "ops": [{"table", "op": "add"|"update"|"delete", "id" or "key", "base", "row"}, {"entry": [kind, stem], "op": "put"|"drop", "record"}]}`; the reply `{"id", "results"}`; errors `{"error", "current"?}` with 400, 404 or 409. Undo: `POST /api/undo`. Rebuilds: `POST /api/rebuild {"target"}`, one of the targets in status.py; `GET /api/rebuild?since=N`. Each view's data is from its module in api/; the Route view's items come with `status`, `when` (`{start, end}`, each `{utc, local, offset}`), `t` (minutes since 1970), `facts`, `rows`, `fix`.
- More Information: Implements R-FUNC-REV-001 to 003, R-UI-101. Vision View 004.

- ID: 103-front-end
- Title: The page's files
- Viewpoint: Composition
- Representation: static/index.html loads Leaflet and app.js. app.js: the views along the top, the stale banner and Rebuild, toasts with Undo, dialogs, History. lib.js: `api`, `change` (with the 409 dialog), `undo`, `useData` (reloads on every change and rebuild), formatting (`fmtDay`, `fmtKm`, `fmtMinutes`, `fmtOffset`), `Queue`, `Facts` (labels and units for each fact), `MapView` (one set of tiles everywhere), `useLayer`, `useKeys` (the inner part wins a key), `PlaceSearch` (Photon), `Action`. views/*.js: one per view.
- More Information: Implements R-UI-001 to 004, R-UI-102. Vision D-010.

- ID: 104-photo-labels
- Title: The photo labels and the tags' groups
- Viewpoint: Information
- Representation: manual/photo_labels.csv: `file` (clean/photos/<name>, the key), `rating` (-1 rejected, 0 to 5), `colours` (`;`-separated, of red, yellow, green, blue, purple, in that order), `tags` (`;`-separated, people included, sorted). A photo with no label has no row; a change that leaves none deletes it. store.py's TABLES gains `photo_labels`, its check that the rating, colours and tags exist; `tags` gains `group`, checked against settings `tags.groups` (story, blog, photo, place, people). events.py's read_tags() keeps the story group's rows only. A photo's story is manual/photo_stories/<photo name>.md (vision D-023): store.change() gains a text operation `{"text": ["photo_stories", name], "op": "put"|"drop", "body"}`, saved through save_manual like the rest, refused with 400 past `photos.story_words` words (counted as whitespace-separated runs, as make counts does) or for a name not under clean/photos; `why` "Story for <name>". darktable's colorlabels are 0 to 4 in the same order.
- More Information: Implements R-FUNC-REV-102, 103, R-FUNC-DIARY-102. Vision D-019, D-021, D-023.

- ID: 105-sidecars
- Title: make sidecars and make previews
- Viewpoint: Algorithm, Resources
- Representation: scripts/sidecars.py: for each photo, the labels from photo_labels.csv against those parsed from clean/photos/<name>.xmp (ElementTree, the namespaces kept); where they differ, the source's XML with the four properties replaced, written to processing/sidecars/ under a temporary name. The copy command printed is `cp processing/sidecars/*.xmp <the photos' source in mounts.toml>/`. scripts/previews.py: for each photo in clean/photos, a 1920 px JPEG (settings `photos.preview_px`, quality 82) and the app's 400 px thumbnail, named by the hash of the path, mtime and size as server.py's thumb() names them, in processing/previews/; settings `photos.workers` processes (8); done ones skipped. vipsthumbnail is tried against Pillow first, and the faster one used. The xmp cleaner links the sidecars instead of dropping them; scripts/index/xmp.py claims them and records nothing.
- More Information: Implements R-FUNC-DATA-101, R-PERF-102. Vision D-020, D-022.

- ID: 106-photos-view
- Title: The Photos view
- Viewpoint: Interface, Interaction, Concurrency
- Representation: `GET /api/photos`: every photo, `{file, preview, thumb, when, place, labels, story}` (`story` the text, or null), `preview` and `thumb` the URLs `/api/preview/<hash>.jpg`, served with `Cache-Control: max-age=31536000, immutable`. static/views/photos.js: the list is the filmstrip, only its visible rows drawn; the middle a stack of `<img>`s, the photos 6 ahead and 2 behind loaded and decoded (`img.decode()`) and shown by switching which is visible; the 40 after those fetched at low priority into the browser's cache. A key held down skips the photos it passes. Labels are changed in the page's state at once and saved by a queue, one `change()` at a time, quiet (no toast), with `why` "Label <name>": store.py merges a photo's saves into one change, so u takes back that photo. A refused save puts the photo's labels back as the server has them, with a toast. The view doesn't reload on `changed` as useData does, but only on undo and rebuild. The pickers are one component, the tag list from `/api/rows/tags`. The story box is a textarea over the lower part of the photo, focused on opening; its keys go through useKeys like the rest, so j/k type letters while it's open.
- More Information: Implements R-UI-103, R-FUNC-REV-102, 103, R-PERF-102. Vision D-022. D-105, D-106, D-109.

- ID: 107-label-import
- Title: The one-off import
- Viewpoint: Information
- Representation: A script kept outside the repo, as the migration was (View 101): it parses clean/photos/*.xmp into manual/photo_labels.csv (dc:subject as tags), and writes processing/tag_draft.csv (`tag, group, description, count, in`, `in` naming stories, sidecars or both), guessing place for country and region names, blog for names starting with a number, people for the names the diary's events list, photo for the rest. The author merges it into manual/tags.csv by hand.
- More Information: Implements R-FUNC-MIG-102. Vision D-021.

## 4. Decisions

- ID: D-101
- Title: The phase documents' vision changes are made on v1
- Context: The vision documents were written after the code, and their first commit's check failed while a pipeline run was using the working tree.
- Options: Write them on main and merge main into v1; write them on v1 and let the merge into main bring them.
- Outcome: On v1, as CONTRIBUTING allows when the phase shows the vision: switching branches mid-run would have run main's files.

- ID: D-102
- Title: Statuses computed by the server, live
- Context: The old route page worked out on the page which items rows covered, repeating make route's rule in JavaScript.
- Options: Keep it in the page; compute it in the API from the rows now, with route.covers().
- Outcome: In the API: one implementation, and the page shows the same status make route would.
- More Information: Meets R-FUNC-REV-101 and the vision's R-FUNC-REV-005.

- ID: D-103
- Title: Findings remember the rows they were made with
- Context: After a row changes, a finding about it may be settled or not, and only make check can say.
- Outcome: checks.py writes findings_built_with.json (the travel mode rows and known places it saw); a finding a changed row overlaps is "wait for rebuild".
- More Information: Meets R-FUNC-REV-101 and the vision's R-FUNC-REV-003 and R-FUNC-REV-005.

- ID: D-104
- Title: Videos are left out of the Photos view
- Context: 65 of the photos are videos, and darktable doesn't open them.
- Outcome: Left out: their labels would have nowhere to go.
- More Information: Meets R-FUNC-REV-102.

- ID: D-105
- Title: A photo's saves undo together
- Context: store.py merges saves of the same files with the same reason within 90 s into one change, so one reason for the whole view would make u undo minutes of labelling.
- Options: One change per key; one per photo, by naming the photo in the reason.
- Outcome: Per photo: u takes back the photo just labelled, as a whole, which is what a slip needs.
- More Information: Meets R-FUNC-REV-001, R-UI-103.

- ID: D-106
- Title: The Photos view saves behind the page
- Context: Every other view waits for its change and then reloads its data; here that would mean refetching every photo after each key.
- Options: Wait and reload, like the others; change the page at once and save in order behind it.
- Outcome: Behind it, one save at a time so the bases stay right; a refusal puts the server's labels back.
- More Information: Meets R-PERF-102, R-FUNC-REV-002.

- ID: D-107
- Title: Picker groups for writing come first
- Context: The author's "trip" tags, such as 18_nouakchott, are the blog's posts; with the stories' tags they tie a photo to a piece of writing.
- Outcome: The story and blog groups are listed first in the tag picker; people have their own picker (p).
- More Information: Meets R-FUNC-REV-102. Vision D-021.

- ID: D-108
- Title: F1 to F5 for colours, as in darktable
- Context: The browser uses F1 (help) and F5 (reload).
- Options: Other keys; darktable's, with the browser's default prevented.
- Outcome: darktable's, so the author's habits carry over; the key handler prevents the defaults in this view.
- More Information: Meets R-UI-103.

- ID: D-109
- Title: Esc saves the story rather than throwing it away
- Context: Esc cancels everywhere else (vision R-UI-002); a cancelled story would be minutes of writing lost to one key.
- Options: Esc discards; Esc asks; Esc saves, as Ctrl+Enter does.
- Outcome: Esc saves and closes: u takes it back if it shouldn't have been saved, so nothing is lost either way.
- More Information: Meets R-FUNC-REV-103, R-FUNC-REV-001.

## 5. Appendixes

None.
