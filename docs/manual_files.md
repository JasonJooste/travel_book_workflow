# Your files: manual/

Everything you decide lives in `manual/`, tracked in git. The review app writes these as you work
(`docs/review_app.md`); you can also edit them by hand, with the app closed or reloaded after. Each
row of stays.csv, travel_modes.csv, known_places.csv and dismissed.csv has an `id`: leave it alone, and leave it empty on a row you add by hand (the app fills it
in on the next change to that file). Earlier versions are in `manual/.history/` (not in git).

| File | Columns | Used by |
|------|---------|---------|
| `stays.csv` | `id, first_night, leaving, town, plus_code, notes, checked, found`. Local dates, `YYYY-MM-DD`; `leaving` is the morning you left. `plus_code` a full plus code. `notes` are yours; `checked` the day you confirmed it; `found` what make stays found when it was added | make route (you're there every night), the Stays and Story views |
| `travel_modes.csv` | `id, start, end, mode, note`. **UTC**, `YYYY-MM-DD` (a whole day) or `YYYY-MM-DDTHH:MM`; an empty `end` is the start's day or minute. `mode` one of `modes` in settings.yaml | make route, make check |
| `known_places.csv` | `id, start_date, end_date, time, town, country, note, lat, lon`. Local dates; `time` local `HH:MM:SS`, or UTC with a `Z`. A town where a name is shared can name its region: `Strandfontein (Western Cape)`. With its own `lat, lon` the town isn't looked up | make places, route, locate |
| `place_picks.csv` | `town, country, geonameid, name, lat, lon`: which place a shared town name meant (a GeoNames id, or a point of your own) | make places |
| `dismissed.csv` | `id, check, start_utc, end_utc, lat, lon, note`: findings that are fine. One covers a finding of the same check within about 100 m over an overlapping span. `check` `found_stay` is a found stay that isn't one | make check, the Stays view |
| `ignored_photos.csv` | `file, note`: photos whose GPS is wrong, by path or name | make route |
| `events/KIND/STEM.json` | an entry's events as you reviewed them: `{file, kind, language, verified, note, saved, events: [{title, summary, date, place, people, tags, quote, date_guessed}]}` | make events (used as saved, never re-asked) |
| `tags.csv` | `tag, group, description`: every tag, `lower_case_names` (digits, `_` and `-` allowed). `group` one of `tags.groups` in settings.yaml: `story` (what events can carry: only these reach Claude, and they need a description), `blog` (a blog post, such as `18_nouakchott`), `photo`, `place`, `people` | make events (story tags only), the Diary, Tags and Photos views |
| `photo_labels.csv` | `file, rating, colours, tags`: a photo's darktable labels (`file` in `clean/photos`, `clean/sony_jpg`, or `clean/sony_raw` for a raw with no JPG), a row only for a photo with one. `rating` `-1` (rejected) to `5`, empty for none; `colours` `;`-separated, of `red, yellow, green, blue, purple`; `tags` `;`-separated, people included. A tag put on a photo must be in tags.csv | make sidecars, the Photos view |
| `sony_clock.csv` | `id, first, last, shift, local, note`: where the Sony's clock was wrong. `first` and `last` are file names (`DSC09000`), the shots between them by number; `shift` the seconds to add to its UTC (`SonyDateTime2`); `local` `shift` (add it to the local time too) or `zone` (local time from the corrected UTC and where the shot was) | make locate |
| `photo_stories/<photo>.md` | a photo's short story, at most `photos.story_words` words (500) | the Photos view |
| `glossary.txt` | names, one per line (`#` comments): spelled right in transcripts and events | make transcripts, make events |
| `pilot.txt` | recording file names (as in clean/diary/audio) to compare the speech-to-text providers on | make transcripts-pilot |

One file of yours lives outside `manual/`: `data/out/helpers/<helper>/.posted` (make helpers). It isn't there
until you've posted that helper online: then `touch` it, and the date it was created is the date
posted (or `touch -d 2026-12-01 .posted` for an earlier day: the earlier of its creation and
modification dates counts). It's in git; make helpers never makes, changes or deletes one, and moves
it along if the directory is renamed. index.csv beside them lists each one's date.

How known places and stays are used, in more detail:

- A GPS point within `locate.gps_hours` of an entry wins over any known place.
- Otherwise a timed known place within `locate.pass_hours`, then one covering the day. On a day two
  rows share, mornings take the first row and later the second.
- A known place of several days is reached at `route.stay_arrive` on the first and left at
  `route.stay_leave` on the last; with its own lat, lon it's there every night in between, as a stay is.
- A known place of your own replaces a photo or looked-up place within `route.replace_min` of it,
  which is how the app moves one.
