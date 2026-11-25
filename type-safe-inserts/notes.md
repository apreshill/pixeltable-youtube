# Notes: Pydantic Models and Media Files as Column Types

**Outline (locked with Alison, Nov 24):** `pxt-social-ops/content/voice/2026-11-pydantic-videos/video-1.md`. The three part headings are her three lines, as written.

**Promise:** a Pydantic model, an image column, and a video column are column types in one Pixeltable table, and the table checks every insert against all three. No LLM, no API key.

## The chain

The viewer fills in all four columns of `listings` (`name`, `photo`, `clip`, `notes`), with a URL or local path for each media file. There are no computed columns, no prompts, and no model calls. Each insert either stores every row or raises with the first error.

## Traces (all from `runs/type-safe-inserts.0.7.26.outputs.txt`)

| Script line | Output |
|---|---|
| The guitar's photo is plain text with a `.jpg` name, and Pixeltable refused it | In [8]: `Not a valid image: …/uploads/guitar-1.jpg`, count 1 |
| An insert is all or nothing | In [8]: count stays 1 after a three-row batch |
| `year_bought` as a string is refused | In [9]: `Error in column notes: expected int, got str` |
| It checks each field and its type, not validators or `Literal` values | `runs/verify_claims.log`, section 2 (earlier run, 0.7.25 and 0.7.26) |
| `backfill.py` never imports `SellerNotes` and gets the same check | In [10]–[11]: `missing required key: 'has_original_box'`, rows: 1 |
| The same batch with the real photo goes in | In [12]: `Inserted 3 rows with 0 errors` |

## Checks

- Spoken words: 424 across 19 beats, median 22 words per beat, longest 39 (model: median 20). Below the 500–900 budget; the video has two ideas and no LLM, so nothing was added.
- Seconds to the promise: the first sentence. First code on screen: about 40 seconds in (`!uv sync`).
- `measure_voice.py check`: one flag, `i_rate` 0 (the script says "we", never "I"). Not changed: flags are questions.
- Openings: no hypothetical, no name. Every opening line states something the video shows.

## Gaps and prompts

- `[video 2's title and link]` in the close: video 2 isn't made yet.
- Not in this video, on purpose: `on_error='ignore'` and fixing a row with `update` (not about Pydantic, and step 5 is Part 2 of the webinar). `update` doesn't validate a replacement media file on 0.7.25 or 0.7.26 (`runs/verify_claims.log`, section 5).

- Voice review (fresh agent, Nov 24): FAIL on 4 must-fix lines, all fixed (who checks: Pixeltable, not SellerNotes; active headings; the shape line). Review: session scratchpad, v1-review-voice.md.
