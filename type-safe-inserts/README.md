# Pydantic Models and Media Files as Column Types

This notebook makes a Pydantic model the type of a JSON column in Pixeltable, in the same table as an image column and a video column. Every insert into that table is checked against those column types: a value of the wrong type in the notes, or a media file that isn't what its name says, is refused when it comes in. The check is part of the table, so a second script that never imports the Pydantic model gets the same check.

Pydantic checks data in the code that calls your model, like a FastAPI route. A backfill script, another notebook, or an agent that writes straight to the database doesn't go through that code. Here the model is the column's type, so every insert is checked, whoever writes it.

It's part 1 of our Pydantic webinar (Nov 24, 2026), and nothing in it calls an LLM. The photos come from the marketplace app in that webinar, [apreshill/pixeltable-marketplace](https://github.com/apreshill/pixeltable-marketplace), and the webinar's own code for this part is `webinar/steps.py` there (steps 1 and 2, and the default insert from step 5).

## Overview

1. **The Pydantic model.** `SellerNotes` is a plain Pydantic model: `brand: str`, `year_bought: int`, `has_original_box: bool`.
2. **The column types.** In `listings`, `notes` is a `pxt.Json[SellerNotes]` column, `photo` is a `pxt.Image` column, and `clip` is a `pxt.Video` column. You fill in all four columns. There are no computed columns.
3. **A broken media file.** In a batch of three listings, the guitar's photo is a text file named `guitar-1.jpg`. An insert is all or nothing, so the batch is refused with `Not a valid image: …/uploads/guitar-1.jpg`, and none of the three rows is stored.
4. **A wrong type.** The desk lamp's row with `year_bought` as `'last year'` is refused: `Error in column notes: expected int, got str`.
5. **A second script.** `backfill.py` opens the table with `pxt.get_table` and never imports `SellerNotes` or `schema.py`. Its row leaves out `has_original_box` and is refused: `Error in column notes: missing required key: 'has_original_box'`.
6. **Both together.** The same batch, with the guitar's real photo, is stored: four rows, each with a valid photo, a valid clip, and notes that fit `SellerNotes`.

### What the check covers

`pxt.Json[SellerNotes]` checks that each field of the model is there, with the right type. It doesn't run your Pydantic validators, it doesn't check `Literal` values, and it doesn't fill in defaults: a field with a default can be left out, and the stored JSON doesn't get the default. If you rely on those, call `SellerNotes.model_validate()` before you insert. (`runs/verify_claims.log`, section 2.)

The check is stricter than Pydantic's default mode. `'2021'` for an `int` field and an extra key are both refused, where `SellerNotes.model_validate()` accepts both. (`runs/verify_claims.log`, section 1.)

With a plain `pxt.Json` column and no model, the row with `'last year'` is stored as is. (`runs/verify_claims.log`, section 4.)

A `pxt.Video` column validates the media file the same way: a text file named `.mp4` is refused with `Not a valid video`. (`runs/verify_claims.log`, section 3.)

## Technical Architecture

1. **Pixeltable database (`inserts_demo`)**
   - `listings`: one row per listing. You insert `name`, `photo`, `clip`, and `notes`.

2. **Schema file (`schema.py`)**
   - Declares `SellerNotes` and the `listings` table.

3. **Second writer (`backfill.py`)**
   - Opens `inserts_demo.listings` with `pxt.get_table` and inserts one row whose notes leave out `has_original_box`. It never imports `SellerNotes` or `schema.py`.

4. **Notebook (`type-safe-inserts.ipynb`)**
   - Resets `inserts_demo`, applies `schema.py`, inserts good and bad rows, runs `backfill.py`, and inserts the batch again with the guitar's real photo.

The photos are from the marketplace's samples, read from:

`https://raw.githubusercontent.com/apreshill/pixeltable-marketplace/main/samples/`

Every clip is the same 18-second street video from the Pixeltable repo:

`https://raw.githubusercontent.com/pixeltable/pixeltable/main/tests/data/videos/bangkok_half_res.mp4`

## Prerequisites

- **Python 3.11 or newer**
- **[uv](https://docs.astral.sh/uv/)**
- **Git**

No API key. Nothing in this notebook calls a model.

This folder is a Pixeltable project root. `type-safe-inserts/pyproject.toml` already contains a `[[tool.pixeltable.database]]` section, so you do not need to run `pxt init` after cloning.

## Setup Instructions

### 1. Clone the Repository

```bash
git clone https://github.com/apreshill/pixeltable-youtube.git
cd pixeltable-youtube
```

### 2. Install Dependencies

```bash
cd type-safe-inserts
uv sync
```

That creates `type-safe-inserts/.venv` and installs Pixeltable 0.7.25 or newer, and Pydantic.

### 3. Register the Kernel

```bash
uv run python -m ipykernel install --user --name type-safe-inserts --display-name type-safe-inserts
```

### 4. Open the Notebook

Run Jupyter from this folder:

```bash
uv run jupyter lab
```

Open `type-safe-inserts.ipynb` and pick the `type-safe-inserts` kernel.

### 5. Run the Notebook

Run it from top to bottom. It takes a few seconds, most of it downloading the photos and the clip. The notebook writes the broken media file to `uploads/guitar-1.jpg` in this folder.

## Expected Output

The batch with the text file as the guitar's photo:

```
Not a valid image: …/uploads/guitar-1.jpg
1
```

The desk lamp's row with `year_bought` as a string:

```
Error in column notes: expected int, got str
1
```

`!python backfill.py`:

```
Error in column notes: missing required key: 'has_original_box'
rows: 1
```

The batch with the guitar's real photo:

```
Inserted 3 rows with 0 errors in 0.28 s (10.61 rows/s)
3 rows inserted.
```

The full output of our run is in `runs/type-safe-inserts.0.7.26.outputs.txt`, and the executed notebook is `runs/type-safe-inserts.executed.ipynb`.

## File Layout

```
type-safe-inserts/
  README.md
  type-safe-inserts.ipynb
  schema.py
  backfill.py
  notes.md
  runs/
  pyproject.toml
  uv.lock
```

`notes.md` and `runs/` are the production notes and the logs of the runs behind the video. The local Pixeltable catalog is under `~/.pixeltable`. It is not stored in this repo.

## Troubleshooting

### Schema commands cannot find the project

`cd` into `type-safe-inserts` and run the notebook from there.

### `!python backfill.py` can't import Pixeltable

`!python` has to be this folder's `.venv`. Start Jupyter with `uv run jupyter lab` from this folder, which puts `.venv/bin` first on the `PATH`.

### `This Pixeltable database was created with a newer Pixeltable version`

Your `~/.pixeltable` catalog was opened by a newer Pixeltable release. Run `uv lock --upgrade-package pixeltable` and `uv sync` in this folder.

### Seven rows instead of four

The last insert ran twice. Run the notebook from the top. The reset cell drops `inserts_demo`.
