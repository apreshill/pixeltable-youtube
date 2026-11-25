# Rerun only the failures

This notebook runs 1,673 photos through one Pixeltable table. 59 photos fail to get a color, for three different reasons, and 32 more fail to get an embedding. The run keeps going past every failure, saves each error on its row, and then reruns only the photos that failed.

Developers raise this problem in the issue trackers of their batch tools: one failed item [fails the whole job](https://github.com/ray-project/ray/issues/59194), and running the job again [costs too much](https://github.com/Eventual-Inc/Daft/issues/5726). The notebook keeps a run going past failures, picks it back up after it stops, and reruns only the photos that failed.

## Overview

1. By default, an insert saves all of its rows or none, so one failed photo means none of the batch is saved.
2. `on_error='ignore'`, with photos inserted 200 at a time, keeps going past failures. If the run stops, the chunks that finished stay saved. `insert(..., if_exists='ignore')` skips rows whose primary key is already in the table, so running that insert again is safe.
3. `avg_color.errortype` and `avg_color.errormsg` show which photos failed and why. `pxt errors rerun_demo/photos --col avg_color` lists the failures from the command line, each with its message, and its `next:` line gives the command that reruns them.
4. `recompute_columns('avg_color', errors_only=True)` in Python, or `pxt recompute rerun_demo/photos avg_color --errors-only -f` from the command line, reruns only the failed rows, along with the columns built on them. The notebook shows both.
5. `embedding(idx='photo_embedding') == None` finds the photos the embedding index failed on, and `update({'image': photos.image}, where=missing, cascade=False)` embeds only those photos again. `recompute_columns` works on columns, not indexes, and `pxt errors` doesn't list embedding failures.

| Failure | Photos | Fix |
|---|---|---|
| Timeout, from the stand-in | 30 (about 1 in 50) | retry with `recompute_columns(..., errors_only=True)` |
| Grayscale photo | 28 | change the column in `schema_rgb.py`, then retry with `pxt recompute ... --errors-only` |
| Not an image | 1 | delete the row |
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

Run it from top to bottom. The chunked insert takes 15 to 25 seconds in all, because it downloads all 1,673 photos. To see a stopped run, interrupt that cell after a few chunks, then run the next cells. The resume cell calls `insert_in_chunks(rows)` again, and `if_exists='ignore'` skips the photos already in the table.

## Expected Output

The default insert of the first 200 photos stops on a grayscale photo, and `photos.count()` prints `0`:

```
In row 0 the expression average_color(image) encountered exception TypeError:
cannot unpack non-iterable numpy.float64 object
```

After you stop the chunked insert, `photos.count()` prints 200 for each chunk that finished, such as `1000`. The resume prints `Inserted 0 rows with 0 errors; skipped 200 existing rows` for each of those chunks, then inserts the rest.

After all 1,673 photos are in, the failures grouped by error type look like this:

```
  avg_color_errortype  photos
0        RequestError       1
1        TimeoutError      30
2           TypeError      28
3                 NaN    1614
```

The first `errors_only=True` retry reruns 59 rows, not 1,673. After it, the timeouts are gone and 1,644 photos have a color. `pxt errors rerun_demo/photos --col avg_color` then lists the 29 failures left and ends with this line:

```
next: pxt recompute rerun_demo/photos avg_color --errors-only -f  # reruns 29 failed cells of avg_color and the columns that depend on it
```

After `schema_rgb.py`, the notebook runs that command. It reruns 29 rows: the 28 grayscale photos and `bad_image.JPEG`, which fails again. Deleting `bad_image.JPEG` leaves 1,672 photos and 0 failures.

After that, 32 photos have no embedding. The `update` re-embeds them, and the count of photos missing an embedding drops to 0.

If you stop the chunked insert partway, the timeout count can come out a few lower. The stand-in remembers every photo it timed out, including photos in the chunk you stopped, and it times out each photo only once.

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

A row with that `name` is already in the table. The chunked insert and the rerun pass `if_exists='ignore'`, which skips those rows. A plain `photos.insert` without it raises this error. Run the notebook from the top, or pass `if_exists='ignore'`. The reset cell drops `rerun_demo`.

### A long traceback after stopping a cell

Stopping the chunked insert prints a `KeyboardInterrupt` traceback, and sometimes `Task exception was never retrieved` lines. Both come from the interrupt. Run `photos.count()` to see the rows that were saved.
