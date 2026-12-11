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
| Claude | 2026-11-25 | Photo labelling (Views 104 to 108, D-104 to D-117) | 1.1 |
| Claude | 2026-12-02 | The helpers, ready to post (View 109, D-118) | 1.2 |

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
- Representation: manual/photo_labels.csv: `file` (clean/photos/<name>, the key), `rating` (-1 rejected, 0 to 5), `colours` (`;`-separated, of red, yellow, green, blue, purple, in that order), `tags` (`;`-separated, people included, sorted). A photo with no label has no row; a change that leaves none deletes it. store.py's TABLES gains `photo_labels`, its check that the rating, colours and tags exist; `tags` gains `group`, checked against settings `tags.groups` (story, blog, photo, place, people). events.py's read_tags() keeps the story group's rows only. A photo's story is manual/photo_stories/<photo name>.md (vision D-023): store.change() gains a text operation `{"text": ["photo_stories", name], "op": "put"|"drop", "body"}`, saved through save_manual like the rest, refused with 400 past `photos.story_words` words (counted as whitespace-separated runs, as make counts does) or for a name not under clean/photos; `why` "Story for <name>". darktable's colorlabels are 0 to 4 in the same order. A tag a change puts on a photo must be in tags.csv, but a photo keeps tags it already had (the imported ones, until merged: D-111); a tag still on photos can't be removed from the list; a story tag needs a description, the others needn't. Tag names are lower-case letters, digits, `_` and `-` (guinea-bissau).
- More Information: Implements R-FUNC-REV-102, 103, R-FUNC-DIARY-102. Vision D-019, D-021, D-023.

- ID: 105-sidecars
- Title: make sidecars and make previews
- Viewpoint: Algorithm, Resources
- Representation: scripts/sidecars.py: for each photo, the labels from photo_labels.csv against those read from clean/photos/<name>.xmp (common/xmp.py); where they differ, the source with just those elements edited as text (D-112), into a fresh processing/.tmp.sidecars renamed to processing/sidecars/ at the end, with copy.sh: one `cp` per sidecar to the photos' source directory in mounts.toml, under the raw name (one photo's name has spaces). scripts/previews.py: for each photo directly in clean/photos, a 1920 px JPEG (settings `photos.preview_px`, `preview_quality` 82) in processing/previews/ and the app's 400 px thumbnail in processing/thumbs/, from one decode, named by the hash of the path, mtime, size and pixels (common/previews.py, which server.py's thumb() now uses too); settings `photos.workers` processes (8); done ones skipped; truncated JPEGs (12) read as far as they go. Pillow, as vipsthumbnail isn't installed: all 5,579 took about 20 minutes, 2.3 GB of previews and 134 MB of thumbnails; previews is in KEEP. The xmp cleaner is gone, so the sidecars are linked like any other file; scripts/index/xmp.py records each one's rating, colours and tags.
- More Information: Implements R-FUNC-DATA-101, R-PERF-102. Vision D-020, D-022.

- ID: 106-photos-view
- Title: The Photos view
- Viewpoint: Interface, Interaction, Concurrency
- Representation: `GET /api/photos`: every photo, `{file, preview, thumb, when, place, labels, story}` (`story` the text, or null), `preview` and `thumb` the URLs `/api/preview?f=<file>&v=<16 hex of the name>` and `/api/thumb?f=…&v=…`, the preview served with `Cache-Control: max-age=31536000, immutable`; the list (everything but the labels and stories) is cached until located/photos.csv, index/photos.csv or clean/photos change, and read when the server starts (D-110). static/views/photos.js: the list is the filmstrip, lib.js's Queue with `rowHeight`, which draws only the rows in view; the middle a stack of `<img>`s, the photos 6 ahead and 2 behind loaded and decoded (`img.decode()`) and shown by switching which is visible; the 40 after those fetched at low priority into the browser's cache. A key held down skips the photos it passes. Labels are changed in the page's state at once and saved by a queue, one `change()` at a time, quiet (no toast), with `why` "Label <name>": store.py merges a photo's saves into one change, so u takes back that photo. A refused save puts the photo's labels back as the server has them, with a toast. The queue yields before its first pass: a pass with nothing to send once finished before `busy` was set to it, left `busy` set for good, and no label was saved again while the page went on showing them, so an hour of labels was lost on reload (2026-11-25). The list's foot counts what's waiting as well as what's being sent; labels waiting more than 4 s put a red banner over the photo and NOT SAVED in the foot, saying why if it's known; a save the server doesn't answer (down, or a 5xx) keeps the labels and is tried again every 2 s, only a refusal (400, 404, 409) puts them back; and leaving or reloading the page with labels unsaved asks first. The view doesn't reload on `changed` as useData does, but only on undo and rebuild (its own saves don't emit it). The tabs' counts and contents are worked out again 400 ms after labelling pauses (D-113), within the trip's days while The trip only is on (the default: the book is about the trip; state of the page, not in the URL, like the tab). A colour filter above the list (5 buttons, each neutral, must match or must not match, a click stepping through them; and a ∧/∨ button for all rules or any one) narrows the list, with the tabs and the search; state of the page, not saved. The pickers are one component, the tag list from `/api/photos`. `window.photoTimings` holds, per step, the ms from the key to the photo rendered (a layout effect) and on screen (the next frame), for R-PERF-102. The story box is a textarea over the lower part of the photo, focused on opening; its keys go through useKeys like the rest, so j/k type letters while it's open.
- More Information: Implements R-UI-103, R-FUNC-REV-102, 103, R-PERF-102. Vision D-022. D-105, D-106, D-109.

- ID: 107-label-import
- Title: The one-off import
- Viewpoint: Information
- Representation: A script kept outside the repo, as the migration was (View 101): it reads the sidecars' labels from processing/index/xmp.csv (make index) into manual/photo_labels.csv, and writes processing/tag_draft.csv (`tag, group, description, photos, note`): tags.csv's tags in story, noted where photos carry them too, then each sidecar tag with a guessed group: blog for names starting with a digit, place for the countries and regions named in it, people for a list of names and those the diary's events name, photo for the rest; a name that isn't lower-case is noted to rename. The author merges it into manual/tags.csv by hand.
- More Information: Implements R-FUNC-MIG-102. Vision D-021.

- ID: 108-sony
- Title: The Sony photos
- Viewpoint: Information, Composition
- Representation: Mounts raw/sony_jpg and raw/sony_raw (mounts.toml; the author moved the JPGs numbered over 9000 into Sony_jpg). No cleaner claims them: JPGs, raws and the raws' sidecars are linked into clean/. scripts/index/sony.py covers `sony_jpg/*.jpg` and `sony_raw/*.arw` with one exiftool call: `taken` (DateTimeOriginal, local), `utc` (SonyDateTime2). common/previews.py's photo_files() lists the shots: every JPG in clean/sony_jpg, and every raw in clean/sony_raw without a same-name JPG; a shot's files are itself and, for a JPG, the same-name raw (common/previews.shot_files). make previews makes a raw's preview from its embedded PreviewImage (exiftool -b), turned as its Orientation says. locate.py's sony_rows(): SonyDateTime2 as UTC, local date from the offsets, place from Places.find, as for a photo without GPS (D-115); `time_source` sony_utc. api/photos.py takes `when` from located/sony.csv for them and adds `camera` (phone or sony). make sidecars writes, for each file of a shot, processing/sidecars/<raw directory>/<name>.xmp from that file's own sidecar, and copy.sh copies each to its mount's source. The camera's clock errors are in manual/sony_clock.csv (scripts/common/sony_clock.py), applied by make locate, not by the index or a cleaner (rewriting the raws would be slow and gain nothing): DSC08529 to DSC08999 were fixed in the files by hand (+3,773 days, +14 h) and have a constant 13 minutes fast left; DSC09000 to DSC09511 still have the 2014 clock, so +3,773 days, +14 h and the same 13 minutes, local time from the place (+1 h in France, Spain and Morocco). The 13 minutes are a lower bound of 11.5 from DSC09510 (old clock) against DSC09512 (set against the phone, 2025-02-15), with the shots of both seen to be from one moment; taken as constant rather than drift, which can't be told apart. DSC09511 has no SonyDateTime2: it takes DSC09510's, the same camera time to the second.
- More Information: Implements R-FUNC-DATA-102, R-FUNC-LOC-103, R-FUNC-REV-104, R-FUNC-DATA-101. Vision D-024. D-115 to D-117.

- ID: 109-helpers
- Title: The helpers, ready to post
- Viewpoint: Information, Algorithm
- Representation: scripts/helpers.py (make helpers). The helper photos are photo_labels.csv's rows with yellow among their colours and a rating other than -1; their UTC from located/photos.csv and sony.csv (a photo neither has is reported and left out); their local time from the camera's clock (index/photos.csv and sony.csv `taken`). Sorted by UTC, each joins the last group if within settings `helpers.cluster_minutes` of its first photo, else starts one (D-118). A group's directory is data/out/helpers/<local date>_<HHMM>_<town> (the first photo's; the town with anything but letters, digits and - as _; its UTC with a Z where the local time is unknown; the first photo's stem added if two collide). It holds each photo copied under its own name (skipped where the same size and time are there), a Sony raw with no JPG as its preview from make previews (made if missing) named <stem>.jpg; story.md, the photos' manual/photo_stories/ texts in time order, separated by a blank line; it never makes a .posted (the author touches one in once posted). Anything else in it but .posted is removed. A group whose directory has no .posted takes the one of a directory that index.csv last listed with any of its photos. index.csv (`dir, local_date, local_time, town, country, photos, files, rating, tags, story_words, story_chars, story_paragraphs, posted`; files and tags ;-separated; words as make counts counts them) is written through a temporary file. A directory no longer made is removed unless it holds a .posted, then reported. index.csv's posted is the earlier of .posted's creation time (stat %W, through statx) and its modification time, as a local date: touching it in sets both, and touch -d can set an earlier day, as after a fresh checkout, which makes the file anew. The Makefile's book target writes data/out/book.pdf; make clean removes it, make purge every file in data/out/ but the .posted ones; .gitignore ignores data/out/ but them.
- More Information: Implements R-FUNC-BOOK-101, R-FUNC-BOOK-001. Vision D-025. D-118.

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
- Title: Letters for the colours, not darktable's F1 to F5
- Context: darktable's keys are F1 to F5, which the browser also uses (F1 help, F5 reload). Built first with them, the defaults prevented; the author then asked for letters.
- Options: F1 to F5, as in darktable; the colours' initials.
- Outcome: Initials: r, y, g, b, and v (violet) for purple, as p is people; reject moves from r (darktable's) to x. Nothing of the browser's is in the way, and the keys say what they do.
- More Information: Meets R-UI-103.

- ID: D-109
- Title: Esc saves the story rather than throwing it away
- Context: Esc cancels everywhere else (vision R-UI-002); a cancelled story would be minutes of writing lost to one key.
- Options: Esc discards; Esc asks; Esc saves, as Ctrl+Enter does.
- Outcome: Esc saves and closes: u takes it back if it shouldn't have been saved, so nothing is lost either way.
- More Information: Meets R-FUNC-REV-103, R-FUNC-REV-001.

- ID: D-110
- Title: The photo list is read when the server starts
- Context: Cold, the list takes 8 to 11 s with the machine idle (half a minute while make previews runs): a stat of every photo over the mount for the previews' names, and the time zones of photos far from an offset sample, each a search over every town.
- Options: Pay it on the first open of the view; cache it on disk; read it in the background when the server starts.
- Outcome: At start, in a thread, so the view opens at once unless it's opened in the first seconds. The time zone search is remembered by position to 0.1° (about 10 km), in the app only, so no output changes.
- More Information: Meets R-PERF-102.

- ID: D-111
- Title: A photo keeps tags that aren't in the list yet
- Context: The import brought 133 sidecar tags that tags.csv doesn't have until the author merges the draft; checking every tag of a photo would refuse any label on those photos, and checking every photo's tags would refuse adding a tag at all.
- Options: Add them all to tags.csv at import; check only what a change adds.
- Outcome: Only what a change adds: a tag put on a photo must be in the list, and a tag can't leave the list while photos carry it. The merge stays the author's, as asked; the inspector marks a photo's tags that aren't in the list.
- More Information: Meets R-FUNC-MIG-102, R-FUNC-REV-102.

- ID: D-112
- Title: Sidecars are edited as text, not written out again
- Context: Writing a sidecar back through ElementTree moved every namespace declaration to the root and put darktable's attributes on one line: valid, but every line changed. One sidecar names the XMP namespace xap: rather than xmp:.
- Options: Re-serialise; edit the four elements in the text.
- Outcome: Text edits, each namespace under the prefix the file declares (declared beside the others where it's missing and needed), and the result read back to check its labels. A sidecar written with its own labels is byte for byte the same, for all 5,582.
- More Information: Meets R-FUNC-DATA-101.

- ID: D-113
- Title: The tabs catch up when labelling pauses
- Context: Each label changed the tabs' counts and contents, worked out over all 5,579 photos: a label took 46 ms to show.
- Options: Count on every label; keep counts by hand; count again 400 ms after the last label.
- Outcome: After the pause, with a fast path for All with no search; the photo you're on stays in the list meanwhile. A label now shows in 11 ms.
- More Information: Meets R-PERF-102.

- ID: D-114
- Title: The colours are shown by what they mean
- Context: The author's colour labels each mean something (red not for the trip, yellow a helper, green beautiful, blue a story), which a dot doesn't say.
- Options: Show the colours; show the author's names for them, from the settings.
- Outcome: Names, from settings `photos.colour_names`, in the tabs, the inspector and the keys; the keys stay the colours' initials and the sidecars darktable's colours. The tab of photos with a written story is "✎ Written", apart from the blue label "story".
- More Information: Meets R-FUNC-REV-102, R-UI-003.

- ID: D-115
- Title: The Sony photos are placed after the phone's, from the same places
- Context: The Sony has no GPS: its photos can only be placed from the track, the known places and the route, as a phone photo without GPS is.
- Options: A step of their own; a fifth output of make locate.
- Outcome: A fifth output of make locate, using its Places and offsets; the Sony photos aren't added to the track, so the other four outputs don't change.
- More Information: Meets R-FUNC-LOC-103.

- ID: D-116
- Title: A raw with no JPG is shown from its embedded preview
- Context: 369 raws have no JPG. Developing a raw is darktable's job, and slow; each ARW carries a 1616 × 1080 JPEG preview.
- Options: Leave them out; develop them; show the embedded preview.
- Outcome: The embedded preview, enough to label by.
- More Information: Meets R-FUNC-REV-104.

- ID: D-117
- Title: The raws are linked into clean/, not left out
- Context: Only cleaners read raw/; make previews needs the raws without a JPG, and make sidecars the raws' sidecars.
- Options: A cleaner that drops the raws and copies the previews out; link them, as any file, and read them from clean/.
- Outcome: Linked: a symlink costs nothing, and the 100 GB stay where they are.
- More Information: Meets R-FUNC-DATA-102, D-116.

- ID: D-118
- Title: A helper's photos are those within 10 minutes of the group's first
- Context: A helper is usually photographed two or three times in a row; two helpers met the same day can be half an hour apart. The located times are to the minute.
- Options: Chain photos each within 10 minutes of the one before; within 10 minutes of the group's first; by tag (people).
- Outcome: Of the group's first, so a group never spans more than 10 minutes, however many shots; people tags are on few photos yet. The 10 minutes are a setting (helpers.cluster_minutes). On 2026-12-02 it made 155 groups of 196 photos, at most 4 in one.
- More Information: Meets R-FUNC-BOOK-101.

## 5. Appendixes

None.
