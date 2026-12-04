# Rerun only the failures

This notebook runs 1,673 photos through one Pixeltable table. 59 photos fail to get a color, for three different reasons, and 32 more fail to get an embedding. The run keeps going past every failure, saves each error on its row, and then reruns only the photos that failed.

## Overview

1. By default, an insert saves all of its rows or none, so one failed photo means none of the batch is saved.
2. `insert(rows, on_error='ignore')` keeps going past failures: every photo gets its row, and each failure is saved on its row. `insert(..., if_exists='ignore')` skips rows whose primary key is already in the table and computes nothing for them, so running that insert again is safe.
3. `avg_color.errortype` and `avg_color.errormsg` show which photos failed and why. `pxt errors rerun_demo/photos --col avg_color` lists the failures from the command line, each with its message, and its `next:` line gives the command that reruns them.
4. `recompute_columns('avg_color', errors_only=True)` in Python, or `pxt recompute rerun_demo/photos avg_color --errors-only -f` from the command line, reruns only the failed rows, along with the columns built on them. The notebook shows both. Rerunning the columns built on a column is called cascading, and it's the default: `--no-cascade` on the command line, or `cascade=False` in Python, turns it off. `pxt recompute ... -n` shows what a recompute would rerun, without running it.
5. `embedding(idx='photo_embedding') == None` finds the photos the embedding index failed on, and `update({'image': photos.image}, where=missing, cascade=False)` embeds only those photos again. An update cascades too, so without `cascade=False` it would also rerun `avg_color` and `color` on those photos. `recompute_columns` works on columns, not indexes, and `pxt errors` doesn't list embedding failures.

| Failure | Photos | Fix |
|---|---|---|
| Timeout, from the stand-in | 30 (about 1 in 50) | retry with `recompute_columns(..., errors_only=True)` |
| Not an image | 1 | delete the row |
| Grayscale photo | 28 | change the column in `schema_rgb.py`, then retry with `pxt recompute ... --errors-only` |
| Embedding timeout, from the stand-in | 32 (about 1 in 50) | `update` the column to its own value where the embedding is missing |

## Technical Architecture

1. **Pixeltable database (`rerun_demo`)**
   - `photos`: one row per photo. You insert `name` and `image`. Pixeltable computes `avg_color` and `color`, and embeds each photo into the `photo_embedding` index.

2. **Schema files**
   - `schema.py` declares `photos`.
   - `schema_rgb.py` is the same table with one change: each photo is converted to RGB before `average_color` runs.
   - `udfs.py` holds `average_color`, `color_name`, and `image_embedding`.

3. **Notebook (`rerun-failures.ipynb`)**
   - Resets `rerun_demo`, applies `schema.py`, inserts the photos, and fixes each kind of failure.

`average_color` stands in for a model call, and `image_embedding` stands in for an embedding model, so the notebook needs no API key. They are the demo-only part: each raises `TimeoutError` the first time it sees about 1 photo in 50, on different photos, the way a busy model API does. To use real models, replace the body of `average_color`, and pass a real embedding (for example `clip`) to the index in both schema files. The rest of the notebook stays the same.

The photos are 1,673 small ImageNet images (Imagenette, 160 pixels) from the Pixeltable repo. `photo_names.txt` lists their file names. The notebook reads them from:

`https://raw.githubusercontent.com/pixeltable/pixeltable/main/tests/data/imagenette2-160/`

28 of them are grayscale, and `bad_image.JPEG` is 29 bytes of text with a `.JPEG` name.

## Prerequisites

- **Python 3.11 or newer**
- **[uv](https://docs.astral.sh/uv/)**
- **Git**

No API keys are needed.

This folder is a Pixeltable project root. `rerun-failures/pyproject.toml` already contains a `[[tool.pixeltable.database]]` section, so you do not need to run `pxt init` after cloning.

## Setup Instructions

### 1. Clone the Repository

```bash
git clone https://github.com/apreshill/pixeltable-youtube.git
cd pixeltable-youtube
```

### 2. Install Dependencies

```bash
cd rerun-failures
uv sync
```

That creates `rerun-failures/.venv` and installs Pixeltable 0.7.26 or newer.

### 3. Register the Kernel

```bash
uv run python -m ipykernel install --user --name rerun-failures --display-name rerun-failures
```

### 4. Open the Notebook

Run Jupyter from this folder:

```bash
uv run jupyter lab
```

Open `rerun-failures.ipynb` and pick the `rerun-failures` kernel.

### 5. Run the Notebook

Run it from top to bottom. The insert of all 1,673 photos takes about 20 seconds, because it downloads every photo.

## Expected Output

The default insert of the first 200 photos stops on a grayscale photo, and `photos.count()` prints `0`:

```
In row 0 the expression average_color(image) encountered exception TypeError:
cannot unpack non-iterable numpy.float64 object
```

The insert with `on_error='ignore'` prints `Inserted 1673 rows with 152 errors across 4 columns`, and `photos.count()` prints `1673`. Running it again with `if_exists='ignore'` prints `Inserted 0 rows with 0 errors; skipped 1673 existing rows`.

The failures grouped by error type look like this:

```
  avg_color_errortype  photos
0        RequestError       1
1        TimeoutError      30
2           TypeError      28
3                 NaN    1614
```

The first `errors_only=True` retry reruns 59 rows, not 1,673. After it, the timeouts are gone and 1,644 photos have a color. Deleting `bad_image.JPEG` leaves 1,672 photos. `pxt errors rerun_demo/photos --col avg_color` then lists the 28 grayscale photos and ends with this line:

```
next: pxt recompute rerun_demo/photos avg_color --errors-only -f  # reruns 28 failed cells of avg_color and the columns that depend on it
```

After `schema_rgb.py`, the notebook first previews that command with `-n`, with and without `--no-cascade`:

```
would recompute avg_color on rerun_demo/photos over the rows with errors, plus the dependent columns in this table and all of its views
would recompute avg_color on rerun_demo/photos over the rows with errors
```

Then it runs the command, which prints `recomputed photos.color, photos.avg_color on rerun_demo/photos: 28 rows updated`. Neither `avg_color` nor `color` has an error left, and all 1,672 photos have a color.

After that, 32 photos have no embedding. The `update` with `cascade=False` re-embeds them, its `updated_cols` is `['photos.image']`, and the count of photos missing an embedding drops to 0.

## File Layout

```
rerun-failures/
  README.md
  rerun-failures.ipynb
  schema.py
  schema_rgb.py
  udfs.py
  photo_names.txt
  pyproject.toml
  uv.lock
```

The local Pixeltable catalog is under `~/.pixeltable`. It is not stored in this repo.

## Troubleshooting

### Schema commands cannot find the project

`cd` into `rerun-failures` and run the notebook from there.

### The notebook kernel cannot import Pixeltable

Run `uv sync` from this folder, register the kernel as above, then pick `rerun-failures`.

### The timeouts fail again on retry

The stand-ins remember which photos they timed out only while the notebook kernel is running. Run the first retry from the notebook, in the same kernel as the insert. `pxt recompute ... --errors-only` runs in a new process, so if you use it for the timeouts, each of those photos times out once more there. The notebook's command-line retry comes after the timeouts are fixed, so it doesn't hit this.

### Duplicate primary key on insert

A row with that `name` is already in the table, usually because the insert cell ran twice. Pass `if_exists='ignore'` to skip those rows, as the notebook's second insert does, or run the notebook from the top. The reset cell drops `rerun_demo`.
