# Software Requirements Specification
## For Travel book — Phase v1: the refactor

Version 1.1  
Prepared by the author, with Claude  
Personal project  
2026-11-24

**Status: in progress.** Done: the pipeline (clean, index, track, places, stays, route, check, locate,
transcription, events, progress, counts, downloads, osm), the settings, the review app's server and
all six views, the vision documents. Remaining: `make book` and the downloads run for real (they
need the TeX packages, the Komoot secrets and disk space); a proper `make venv` (the current .venv
borrows the old project's packages, for want of disk). Photo labelling (v1-photos: R-UI-103,
R-FUNC-REV-102, 103, R-FUNC-DATA-101, R-FUNC-MIG-102, R-FUNC-DIARY-102, R-PERF-102): built and
tested and committed (1a14fde); the Sony camera's photos (R-FUNC-DATA-102, R-FUNC-LOC-103,
R-FUNC-REV-104): built and tested; remaining, the author's: merging processing/tag_draft.csv into manual/tags.csv, and the
first copy of the sidecars into darktable. The helpers (v1-helpers: R-FUNC-BOOK-101) and the book in
data/out/: built and tested.

## Table of Contents
<!-- TOC -->
* [1. Introduction](#1-introduction)
* [2. Product Overview](#2-product-overview)
* [3. Requirements](#3-requirements)
* [4. Verification](#4-verification)
* [5. Appendixes](#5-appendixes)
<!-- TOC -->

## Revision History

| Name | Date | Reason For Changes | Version |
|------|------|--------------------|---------|
| Claude | 2026-11-24 | First version, with the phase's results | 1.0 |
| Claude | 2026-11-25 | Photo labelling: the Photos view, its stories, the sidecars, the import, the tag groups | 1.1 |
| Claude | 2026-12-02 | The helpers, ready to post (R-FUNC-BOOK-101); the book in data/out/ | 1.2 |

## 1. Introduction

### 1.1 Document Purpose

What phase v1 delivers: the vision's v1 requirements (vision SRS §2.6), with the detail the vision
leaves out, and how each was verified. It doesn't repeat the vision: it cites it by ID.

### 1.2 Product Scope

Phase v1 refactors `../travel_book` into the my-cookiecutter layout (vision SDD D-001): every v1
requirement, keeping the old outputs (R-MAINT-003). R-FUNC-BOOK-004 is left to a later phase.

### 1.3 Definitions, Acronyms, and Abbreviations

As in the vision SRS §1.3. **Old**: `../travel_book` at its last commit, with its processing/ as it was.

### 1.4 References

The vision SRS and SDD; `v1_design.md`; `../travel_book`.

### 1.5 Document Overview

§3 adds detail to the vision's v1 requirements; §4 records how each was checked and what it showed.

## 2. Product Overview

### 2.1 Product Perspective

As the vision §2.1. Phase v1 migrates the old project's inputs, answers and slow or paid outputs
into the new layout once (v1 design, View 101); the old project stays untouched.

### 2.2 Product Functions

The vision's §2.2, all of it; R-FUNC-BOOK-004 (photos and maps in the book) waits for a later phase.

### 2.3 Product Constraints

The vision's C-1 to C-5. Also, for this phase: the migration never writes to the old project.

### 2.4 User Characteristics

As the vision §2.4.

### 2.5 Assumptions and Dependencies

The old project's processing/ outputs are the reference for R-MAINT-003.

### 2.6 Apportioning of Requirements

Every requirement below is in v1.

## 3. Requirements

### 3.1 External Interfaces

- ID: R-UI-101
- Title: The views and their order (details R-UI-001)
- Statement: The views shall be Stays, Route, Places, Diary, Tags, Story, Photos, in that order along the top; the URL shall be `#/<view>/<item>`.
- Verification Method: Demonstration

- ID: R-UI-102
- Title: Number keys pick (details R-UI-002)
- Statement: Where an item offers a choice of modes or places, the number keys 1 to 9 shall pick one.
- Verification Method: Demonstration

- ID: R-UI-103
- Title: The Photos view's keys (details R-UI-002, R-FUNC-REV-011)
- Statement: In the Photos view: j/k and the arrow keys step through the photos; r, y, g, b and v toggle the red, yellow, green, blue and purple labels (D-108), shown by the names settings `photos.colour_names` gives them; 0 to 5 set the rating; x toggles reject; t opens the tag picker, p the people picker; . adds again the tags or people last added; Shift+j/k extend the selection, whose photos a label then goes to together; n goes to the next photo with no label; a switches between the trip's photos and every photo; w opens the photo's story; u, /, Esc and ? as in every view. The number keys are ratings here, not R-UI-102's picks.
- Acceptance Criteria: Each photo can be labelled, tagged and rejected without the mouse.
- Verification Method: Demonstration

### 3.2 Functional

- ID: R-FUNC-MIG-101
- Title: Migration (details R-FUNC-DATA-003, R-COST-001)
- Statement: The one-off migration shall bring the stories (with their replay logs), story plans, notes, book.tex, mounts.toml, every manual file (each row of stays, travel_modes, known_places and dismissed given an id, as vision D-006 says), the tag list, the glossary and pilot list, the place picks, the reviewed entries, the transcripts, Claude's answers, the OSM data, GeoNames and the compressed audio into the new layout, renaming files whose names had whitespace as clean/ does, and moving the auto-generated text in the stays' notes into their found column.
- Acceptance Criteria: Nothing paid for is redone: the transcription and events dry runs report what the old ones did.
- Verification Method: Test

- ID: R-FUNC-LOC-101
- Title: Identical location outputs (details R-MAINT-003, R-FUNC-LOC-001 to 004, 006)
- Statement: The track, the places, the found stays, the route (route.csv, legs.csv, stats.csv, unlabelled.csv) and the located files shall equal the old ones, apart from line endings (vision D-018), the clean/ file names (vision D-011), route.csv's new ref column (vision D-006) and legs.csv's notes split into mode_note and flags (vision D-017).
- Verification Method: Test

- ID: R-FUNC-LOC-102
- Title: The same findings (details R-FUNC-LOC-005)
- Statement: make check shall find what the old check_route, find_crossings and suggest_modes found, with the old dismissals carried over.
- Verification Method: Test

- ID: R-FUNC-DIARY-101
- Title: The same events (details R-FUNC-DIARY-002, D-014)
- Statement: events.csv shall equal the old index/events.csv apart from file names, and the prompt's hash shall be the old one.
- Verification Method: Test

- ID: R-FUNC-REV-102
- Title: Labelling a photo (details R-FUNC-REV-011)
- Statement: The Photos view shall list every photo under clean/photos (videos left out, D-104) in time order, at first only those of the trip's days (settings `trip`, by local date, or the camera's for a photo make locate didn't place; a switch shows every photo), with tabs all, unlabelled, rejected, story and one per colour, counted within it, and a colour filter, a button per colour stepping through neutral, must match and must not match as in darktable, with a button for every rule holding (and) or any one (or), and show the selected one large with its labels, local time and place (from processing/located/) as fields. The pickers filter the tag list as you type, by its letters in order anywhere in a tag (bf and b_f find bike_fix), initials and runs of letters first, the people group alone for p, the writing groups (story, blog) first for t; Enter toggles the highlighted tag on the photo. A name not in the list offers to add it, with its group (people for p, photo by default for t) and an optional description, then puts it on the photo.
- Acceptance Criteria: Every label is in manual/photo_labels.csv at once, through store.change(); u takes back the last photo's labels.
- Verification Method: Demonstration

- ID: R-FUNC-REV-103
- Title: A photo's story (details R-FUNC-REV-011)
- Statement: w shall open a text box over the photo, the photo still in view, holding its story if it has one, with a live word count against the limit (settings `photos.story_words`, 500). Ctrl+Enter and Esc both save and close (D-109); an emptied box removes the story. Text over the limit isn't saved: the count turns red, the box stays open and says so. The inspector shows the story, the filmstrip marks the photos with one, and a tab lists them.
- Acceptance Criteria: The story is in manual/photo_stories/<photo name>.md at once, through store.change(); u takes it back; a story of 501 words is refused by the server as well as the page.
- Verification Method: Demonstration

- ID: R-FUNC-REV-101
- Title: Statuses (details R-FUNC-REV-004 to 006)
- Statement: Route items shall show as to do, labelled, fine or wait for rebuild (the vision's todo, labelled, dismissed, pending); stays differs, matches, confirmed, yours only, not in yours or not a stay; places to settle or answered.
- Verification Method: Demonstration

- ID: R-FUNC-DATA-101
- Title: The sidecars (details R-FUNC-DATA-005)
- Statement: make sidecars shall write processing/sidecars/<raw directory>/<file name>.xmp for each photo, and for a Sony shot each of its files (JPG and raw), whose rating, colour labels or tags differ from its sidecar in clean/, starting from that sidecar (or darktable's empty one where there is none) and changing only xmp:Rating, darktable:colorlabels, dc:subject and lr:hierarchicalSubject (keeping the darktable| tags in it). Rejected is rating -1. It shall remove sidecars there from an earlier run that are no longer needed, list what it wrote, and print the command to copy them beside the photos.
- Acceptance Criteria: Run twice, the second run writes nothing new; run after the copy, it writes nothing; each written sidecar differs from its source only in those four properties.
- Verification Method: Test

- ID: R-FUNC-DATA-102
- Title: The Sony photos (details R-FUNC-DATA-001, 002, vision D-024)
- Statement: The Sony's JPGs (~/Pictures/Sony_jpg, 4,374) and raws with their sidecars (~/Pictures/Sony, 4,252) shall be mounted at raw/sony_jpg and raw/sony_raw and linked into clean/ like the rest; make index shall record each JPG's and raw's SonyDateTime2 (UTC) and DateTimeOriginal (local).
- Verification Method: Test

- ID: R-FUNC-LOC-103
- Title: The Sony photos placed (details R-FUNC-LOC-006, vision D-024)
- Statement: make locate shall write processing/located/sony.csv: each Sony shot on the trip's days (its JPG, or its raw where there's no JPG) with its UTC time from SonyDateTime2, local date and place, as photos.csv has them; photos.csv, audio.csv, written.csv and blog.csv shall be as before. Where manual/sony_clock.csv says the camera's clock was wrong for a run of shots (by file number), it shall correct their UTC by the row's shift, and their local time by it or from the corrected UTC and place; the index keeps what the camera wrote.
- Verification Method: Test

- ID: R-FUNC-REV-104
- Title: The Sony photos in the Photos view (details R-FUNC-REV-102)
- Statement: The Photos view shall list the Sony shots among the phone's photos in time order, one per shot, shown from its JPG or, where it has none, from the preview embedded in its raw; there is no switch for the source. A shot's labels go to both its files' sidecars.
- Verification Method: Demonstration

- ID: R-FUNC-MIG-102
- Title: Importing the photo labels and tags (details R-FUNC-DIARY-003, R-FUNC-REV-011)
- Statement: A one-off import shall read every sidecar in clean/photos into manual/photo_labels.csv, and write a draft of the grouped tag list: manual/tags.csv's tags in the story group, each sidecar tag with its count and a guessed group, the names in both lists marked, for the author to merge by hand into manual/tags.csv.
- Acceptance Criteria: The labels match the sidecars' (722 with colour labels, 250 rejected, 423 rated, 208 tagged on 2026-11-25); make sidecars right after the import writes nothing.
- Verification Method: Test

- ID: R-FUNC-DIARY-102
- Title: The events don't see the new groups (details R-FUNC-DIARY-003, R-FUNC-DIARY-101)
- Statement: With the grouped tags.csv, make events' prompt and its hash shall be as before, and events.csv unchanged.
- Verification Method: Test

- ID: R-FUNC-BOOK-101
- Title: The helpers, ready to post (details R-FUNC-BOOK-005, vision D-025)
- Statement: make helpers shall group the helper photos (yellow in manual/photo_labels.csv, not rejected) that make locate placed, a photo joining a group when it was taken within helpers.cluster_minutes (10) of the group's first, and write each group to data/out/helpers/<local date>_<HHMM>_<town>/: its photos, a Sony raw with no JPG as its preview; story.md, the photos' stories in time order, where any has one; never a .posted: the author touches it in once the group is posted, and make helpers shall never make, change or delete one. data/out/helpers/index.csv shall list each group's directory, local date and time, town, country, photo count and files, best rating, tags, the story's words, characters and paragraphs, and the date posted: the earlier of .posted's creation and modification dates (so touch -d can set an earlier one), empty where there's none. A directory no longer made shall be removed unless it holds a .posted; a renamed group shall take the .posted of the directory that held its photos.
- Acceptance Criteria: Run twice, the second copies nothing; a .posted survives a renamed directory, with its date, and make clean.
- Verification Method: Test

### 3.3 Quality of Service

- ID: R-PERF-101
- Title: Warm requests (details R-PERF-001)
- Statement: The heaviest request, the Route view's items, shall answer within a second once warm.
- Verification Method: Test

- ID: R-PERF-102
- Title: Photo stepping (details R-PERF-002)
- Statement: Stepping to a photo the page has read ahead shall show it within 50 ms of the key; a label shall show in the next frame after its key; the Photos view shall open within 2 s with every photo's labels.
- Verification Method: Test

### 3.4 Compliance

None.

### 3.5 Design and Implementation

As the vision §3.5.

### 3.6 AI/ML

As the vision §3.6: no prompt changes in v1 (D-014).

## 4. Verification

| Requirement ID | Method | How | Status | Evidence |
|----------------|--------|-----|--------|----------|
| R-FUNC-MIG-101 | test | the migration script's report; transcribe and events dry runs | Passed | 116 stays, 823 travel mode rows, 150 known places, 34 dismissals (a duplicate dropped), 10 reviewed entries, 527 Whisper transcripts, 92 answers; events dry run 1681 entries, 10 reviewed, 30 done, 52 stale, as the old |
| R-FUNC-LOC-101 | test | diff against the old processing/ | Passed | track identical (bar CRLF); places 150 rows, 0 differences; stays 71, 0 differences; route 100,558 points, 0 differences; legs 580, 0; stats and unlabelled identical; located photos 5291, audio 1329, written 206, blog 188, 0 differences each |
| R-FUNC-LOC-102 | test | counts against the old outputs | Passed | 0 open checks (the old checks.csv was empty), 58 crossings, 12 suggestions; 28 findings dismissed (the 34 dismissals also cover findings that no longer occur) |
| R-FUNC-DIARY-101 | test | events.py --limit 0, diff | Passed | 364 events, 0 differences; hash 467aedd6b63b |
| R-INT-001 (vision) | test | load the settings; add a key settings.py lacks | Passed | a bad key or type stops every script at start |
| R-FUNC-DATA-001, 002 (vision) | test | make clean-data and make index on the mounted raw data | Passed | 328 cleaned, 7385 linked; 7713 files indexed, 9 not covered by an indexer |
| R-REL-002 (vision) | test | a second run of transcribe, events and osm | Passed | 0 to do in each |
| R-FUNC-BOOK-003 (vision) | test | progress.py --period all against words_written.py | Passed | the same figures |
| R-FUNC-REV-001, 002 (vision) | test | /api/change, /api/undo | Passed | add, update with a stale base (409), invalid mode (400), delete, undo twice: the file back byte for byte; a diary entry saved and undone |
| R-FUNC-REV-003 (vision) | demonstration | Rebuild ran make places from the app | Passed | |
| R-UI-101, 102, R-FUNC-REV-101, R-FUNC-REV-004 to 009 (vision) | demonstration | each view in a browser | Passed | screenshots of each view |
| R-UI-003, 004 (vision) | inspection | each view's inspector | Passed | facts as labelled fields; local times with the offset, UTC on hover |
| R-FUNC-DATA-004 (vision) | demonstration | make fetch-komoot, fetch-meta | WIP | needs the Komoot secrets |
| R-PERF-101 | test | timed requests | Passed | route items 0.35 s warm (18 s cold, looking up time zones) |
| R-FUNC-BOOK-001 (vision) | test | make book | WIP | needs the TeX packages and disk space |
| R-UI-103, R-FUNC-REV-102, 103 | demonstration | label, tag, reject, add a tag and a person, and write, edit and empty a story in the Photos view, keyboard only; a 501-word story through /api/change | Passed | headless Chrome driven by key events (with F1 to F5 for the colours, as then: D-108; r, b, g, x run again after the change): F1, F4, 3, r, t + Enter, p + a new person (added to tags.csv as people), Shift+j twice + F3 + . on three photos, w + Esc; each in photo_labels.csv or photo_stories/ at once; Undo put both files back byte for byte. 501 words, a path outside clean/photos, a rating of 7, a stale base and a tag not in the list refused. |
| R-FUNC-DATA-101 | test | make sidecars twice; diff a written sidecar against its source | Passed | after the import: 0 to copy; one photo relabelled: 1 sidecar, differing from its source in the rating, the colour labels, the tags and the two namespaces they need; every one of the 5,582 sidecars rewritten with its own labels is byte for byte the same. Run after a copy: not yet (the copy is the author's) |
| R-FUNC-MIG-102 | test | the import's counts; make sidecars after it | Passed | 1,008 photos labelled: 722 with colour labels, 250 rejected, 423 rated, 208 tagged; make sidecars after it: 0 to copy. processing/tag_draft.csv: 180 tags (55 story, 12 blog, 11 place, 10 people, 92 photo), BoB flagged |
| R-FUNC-DIARY-102 | test | events.py --limit 0: hash and events.csv | Passed | hash 467aedd6b63b before and after the groups; events.csv identical but for one recording's lat, lon, from a known place added meanwhile (5e90320d) |
| R-FUNC-LOC-101 with sidecars in clean/ (vision D-020) | test | make clean-data, index, locate: diff against before | Passed | locate's four outputs identical with the sidecars dropped and linked, on the same route and places (make route itself fails here: valhalla.json still names the old project directory) |
| R-FUNC-REV-102: the trip only | demonstration | the switch and a in a browser | Passed | 5,224 of 5,579 photos in the trip's days; a shows all and back; a 2021 photo opened by its URL stays shown until you step off it |
| R-FUNC-REV-104 (source switch removed), R-FUNC-REV-102 (colour filter) | demonstration | the Photos view in headless Chrome, clicking the filter | Passed | no camera buttons or s key; each click stepped a colour neutral, must match (yellow: 20 of 9,964 in the trip, the photo you're on kept in the list), must not match (9,944); with green must match as well, AND gave 285 (green), OR the same 9,944 as yellow alone; back to neutral gave all 9,964 again |
| R-FUNC-DATA-102, R-FUNC-LOC-103, R-FUNC-REV-104 | test, demonstration | make clean-data, index, locate, previews, sidecars; the view in a browser | Passed | 8,626 Sony files indexed (4,374 JPGs, 4,252 raws; 2 without SonyDateTime2); located/sony.csv 4,739 shots (57 unplaced), photos, audio, written and blog identical; 10,322 photos in the view (369 raw-only, from their 1920 × 1080 embedded preview, turned as the raw says); s shows both (9,964 in the trip's days), the phone's (5,224) or the Sony's (4,740); a Sony shot's labels reach its JPG's new sidecar and its raw's (darktable's history and its green kept) |
| R-PERF-102 | test | performance.now() from key to the photo shown, held j included | Passed | headless Chrome on this machine, key to the next frame: stepping 10 ms median, 28 ms max at a labelling pace (held: 14 ms median, 61 ms max); a label 11 ms median, 20 ms max; the view open in 1.0 to 1.4 s once the server has read the list (D-110) |
| R-FUNC-BOOK-101, R-FUNC-BOOK-001 in data/out/ | test | make helpers twice; a .posted touched in (touch -d 2026-11-30), its directory renamed and index.csv edited to match, run again; make book | Passed | 196 helper photos in 155 directories (124 of one photo, 24 of 2, 5 of 3, 2 of 4), 14 with a story (1 to 150 words); one photo left out, PANO_20240907_192857.jpg, which has no EXIF time; the second run copied nothing; the .posted moved to the renamed directory, dated 2026-11-30 in index.csv; an orphan directory with a .posted kept and reported, one without removed; make book wrote data/out/book.pdf |

## 5. Appendixes

None.
