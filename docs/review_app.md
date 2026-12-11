# The review app

`make review` starts it and opens http://localhost:8000 (`review.port` in settings.yaml). It only
listens on this machine. Ctrl+C in its terminal stops it; running `make review` again while it's
up just opens the page.

Every view has the same three parts: the **list** of things to look at on the left (with tabs to
filter it and a search box), the **map** (or the entry, or the story) in the middle, and the
**inspector** on the right, which shows what's selected: its facts as fields, the rows of yours it's
about, and what you can do about it. The highlighted action is the usual one, and Enter does it.

| Key | |
|-----|---|
| `j` / `k` | next / previous in the list |
| `Enter` | the highlighted action (`Ctrl+Enter` while typing in a field) |
| `u` | undo the last change |
| `/` | search the list |
| `Esc` | cancel a selection, or leave a field |
| `?` | the keys and views |

**Saving.** Every change saves at once to `manual/` (a toast says what, with Undo). **History**
lists your recent changes; **Undo** puts back the files the last one touched. Every earlier version
is also kept in `manual/.history/`, and `manual/` is in git. If a row changed since the page loaded
it (in your editor, or another tab), the change is refused and the page reloads it, rather than
overwriting it.

**Rebuilding.** When what a view shows was built before your latest changes (the route after you
label a stretch, say), a yellow banner says so, with **Rebuild**: it runs the make target, shows its
output, and reloads the view when it's done.

Times are local, with the UTC offset; hover over one for UTC.

## Stays

Your stays (`manual/stays.csv`, which `make route` uses) beside the ones `make stays` found from
rides and photos. **To check** holds the stays that differ from the one found over the same
nights (other dates, or more than `stays.radius_km` away) and found stays that aren't in yours.

The inspector compares yours and the found one field by field, the differences in amber; lets you
edit the town, dates, plus code and notes (saved as you leave each field); and lists each night as
found: what placed it (a ride, a photo, any fix, or nothing), and how far that is from your pin.
On the map: the track of those days (arriving purple, during blue, leaving pink), the photos, each
night's candidate places (the one chosen bigger), the found place's ring, and your pin. Drag the
pin, click a night's dot, or search for a place, to move the stay.

**Confirm** (Enter) marks a stay checked. A found stay not in yours: **Add to your stays**, or
**Not a stay**. **Use the found dates** / **place** copy them over.

## Route

How each stretch was travelled, and what looks wrong. The list holds:

- **findings** of `make check`: rivers crossed with no bridge (a boat?), suggested modes (a Komoot hike,
  a bus), legs too fast for their mode, out-and-back spikes to a photo, long days, detours, rows that
  label nothing or overlap, short runs of a vehicle, known places not on the route;
- every **gap leg** (a stretch with no recording, routed or drawn straight) and run of **hops**
  (short steps between photos and known places).

Status: **to do**; **labelled** (a travel mode row now covers it); **fine** (you dismissed it);
**wait for rebuild** (a row it's about changed since `make check`).

The inspector shows the facts (distance, time, speed against the mode's limit, from and to), the
rows it's about (delete one, or keep one of two), the other rows on that stretch, and the fix it
suggests: **label** the span with a mode (number keys pick it; the span is editable), **move** a
point onto the route, **remove** known places, or **Looks fine**, which dismisses it into
`manual/dismissed.csv`.

On the map, click the route twice to select any stretch and label it. Zoomed in, the photos, known
places and stays the route goes through show as dots: click one to see it, and drag its handle to
move it (saved as a known place of yours at its time). **Rows** lists every travel mode row, to
find and edit.

## Places

- **To settle**: a known place whose town matched several places, or none. The options are on the
  map beside where you were before and after; pick one (number keys), click the map, or search.
  Saved to `manual/place_picks.csv`; rebuild to use it.
- **Gaps** and **Filled**: days with no ride, photo with GPS or stay, with their photos and diary
  entries (or those of ±1 or ±2 days around them), and where you were last and next seen as grey
  dots on the map. Click the map where you were (Enter saves it), or name the town, to add a known
  place; its From and To dates (yyyy-mm-dd, ‹ › to step a day) start as the days still open. Once
  every day has a known place the gap moves to Filled, where it lists what you said, on the map too.
- **Known places**: every row of `manual/known_places.csv`, to edit or delete.

## Diary

Each entry's events, as Claude gave them (`make events`). The recording plays in the middle with
its transcript following along (click a piece to jump there); the events' quotes are highlighted.
On the right, edit the events: title, summary, date (and whether it's a guess), place, people,
tags (Claude's suggested tags show dashed: click one to add it to the tag list and the event), and
the quote (**Find** shows it in the text). Add, reorder and delete events; note anything about the
entry. Everything saves as you go to `manual/events/`; `make events` then uses your version and never
sends the entry to Claude again. **Mark verified** (Ctrl+Enter) when it's right; **Back to Claude's
events** drops your version.

## Tags

The tag list (`manual/tags.csv`) with each tag's group and how many events and photos carry it:
edit a description in place, move a tag to another group, add or delete a tag (not one still on
events you reviewed, or on photos). Only the story group's tags reach Claude in `make events`. On the
right: the tags Claude suggests, **Ask Claude which tags overlap**, and the tags most often found
together.

## Story

A story beside everything from its days (its Start time and Stop time in `story_plans/*.csv`,
widened by "days either side"): the story itself (read-only; it follows your edits within seconds,
notes highlighted), the route on a map, a table day by day with the ride's profile and stats, the
photos, the events, the diary entries, and **Suggestions**: ask Claude to compare the story with
the sources for inconsistencies, details to add and answers to your notes. Click a photo, an entry or
a day to see it on the right.

## Photos

Every photo, the phone's (`clean/photos`, not the videos) and the Sony camera's, in time order, to
label for darktable. A Sony shot is one item: its JPG, or for a raw with no JPG the preview embedded
in the raw; its labels go to both its JPG's and its raw's sidecar. **Colours** (a row of five circles
under it) filters the list as darktable's does: click a colour to step it from either (an outline)
to must have it (filled) to must not have it (crossed out) and back; the ∧ beside them says every
rule must hold (and), and ∨ (click it) that any one is enough (or). It combines with the tabs and the
search. The list is a
filmstrip with each photo's rating and colours; tabs show the unlabelled, the rejected, those with a
written story (✎) and each colour, by its name. **The trip only** (on at first; `a` switches it) keeps the photos of the
trip's days, `trip.start` to `trip.end` in settings.yaml, by their local date (the camera's, for
those make locate didn't place); the tabs count within it. The photo fills the middle; on the right, when and where it was taken, its
labels, tags, people and story.

| Key | |
|-----|---|
| `j` / `k`, `→` / `←` | next / previous (hold it to skim: the photos show once you let go) |
| `Shift+j` / `Shift+k` | select the next / previous too: a label then goes to every photo selected (`Esc` drops the selection) |
| `r` `y` `g` `b` `v` | red, yellow, green, blue, purple (violet) on or off: shown by what they mean to you, `photos.colour_names` in settings.yaml (red not for the trip, yellow helper, green beautiful, blue story, purple selfie-project) |
| `0` … `5` | rating |
| `x` | reject, or take it back |
| `t` | tags: type to narrow the list, by letters in order anywhere in the tag (`bf` or `b_f` finds `bike_fix`; initials and whole runs rank first, then story and blog tags), `↑` `↓`, `Enter` puts one on or takes it off; a name not in the list offers to add it, with its group; `Esc` when done |
| `p` | people: the same, the people group only; a new name joins it |
| `.` | put the tags or people you last added on this photo too |
| `w` | the photo's story: `Ctrl+Enter` or `Esc` saves it and closes, an emptied box removes it, more than 500 words isn't saved |
| `n` | the next photo with no label |
| `a` | the trip only, or every photo |
| `u` | undo: a photo's labels undo together |

Labels save as you press, behind the page (the list's foot says **saving…** until they're in
`manual/photo_labels.csv`; if they wait more than a few seconds, a red **Not saved** banner says so:
don't reload or close the tab then, as the labels are only in the page until they're saved; with the
server stopped, they're saved once it's back), and stories to `manual/photo_stories/`. Nothing goes near your photos
until you run `make sidecars` (below). The previews come from `make previews` (about 20 minutes,
once); a photo without one is made as you reach it, slowly.

### Into darktable

`make sidecars` writes, into `processing/sidecars/`, the darktable sidecar of each photo whose labels
you changed: its own sidecar with your rating, colours and tags in place of its own, the rest (your
edits) as darktable wrote it. It prints what changed, and `processing/sidecars/copy.sh`, which copies
them beside the photos. Close darktable, read `copy.sh`, and run it (`sh processing/sidecars/copy.sh`);
then make sure darktable reads them: with "look for updated XMP files on startup" on (preferences >
storage) it asks at its next start, or select the photos and use "history stack > load sidecar
file". After `make clean-data`, `make sidecars` finds nothing left to do.
