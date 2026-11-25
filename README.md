# Pixeltable YouTube

Code that goes with Pixeltable YouTube videos. Clone this repo to run a tutorial on your machine.

Pixeltable is the unified multimodal backend agents build with: the database, orchestration, and serving layers in one Python file. Media, model outputs, and app state live in one database and stay consistent as data changes.

**Pixeltable:** [GitHub](https://github.com/pixeltable/pixeltable) · [Docs](https://docs.pixeltable.com/) · [YouTube](https://www.youtube.com/@PixeltableHQ)

## Overview

This repo holds one folder per video. Open the folder that matches the video you are watching. Run its notebook from top to bottom.

You can:

- Clone the repo and install that folder's packages
- Run the notebook locally while you watch
- Inspect the same Pixeltable catalog with the Python SDK, the `pxt` CLI, or `pxt dashboard`

## Technical Architecture

Each video folder is a Pixeltable project.

1. **Schema files**
   - Declare tables, computed columns, and indexes
   - The notebook applies them with `pxt schema diff` and `pxt schema update`

2. **Notebook**
   - Follows the video
   - Inserts sample data and runs the searches you see on screen

3. **Pixeltable catalog**
   - Lives on your machine under `~/.pixeltable`
   - Photos, captions, indexes, and answers stay there after a cell runs

## Prerequisites

Before you begin, you need:

- **Python 3.11 or newer**
- **[uv](https://docs.astral.sh/uv/)**
- **Git**

Tutorials that call OpenAI need `OPENAI_API_KEY`. The folder README says which ones.

## Setup Instructions

### 1. Clone the Repository

```bash
git clone https://github.com/apreshill/pixeltable-youtube.git
cd pixeltable-youtube
```

### 2. Install Dependencies

Each video folder is its own uv project, with its own `uv.lock` and `.venv`. Go to the folder for the video you are watching and install it:

```bash
cd simpler-rag
uv sync
```

### 3. Open the Notebook

Run Jupyter from that video folder so `pxt schema` can find the schema files.

```bash
uv run jupyter lab
```

Each folder README has one command that registers the folder's `.venv` as a Jupyter kernel named after the folder. Open `rag-is-simpler.ipynb` in Jupyter, Cursor, or VS Code, pick that kernel, and run the first cell:

```python
!uv sync
```

### 4. Follow the Folder README

Each video has its own README with recipes, expected output, and troubleshooting.

- [`simpler-rag`](simpler-rag/README.md)
- [`simpler-mcp`](simpler-mcp/README.md)
- [`simpler-img-evals`](simpler-img-evals/README.md)
- [`branded-newsletter-visuals`](branded-newsletter-visuals/README.md)
- [`nemotron-transcribe`](nemotron-transcribe/README.md)
- [`rerun-failures`](rerun-failures/README.md)
- [`brand-studio`](brand-studio/README.md)
- [`off-label-doors`](off-label-doors/README.md)
- [`otel-tracing`](otel-tracing/README.md)
- [`media-to-llm`](media-to-llm/README.md)
- [`check-llm-output`](check-llm-output/README.md)
- [`keep-failed-answers`](keep-failed-answers/README.md)
- [`trace-answers-to-media`](trace-answers-to-media/README.md)
- [`type-safe-inserts`](type-safe-inserts/README.md)

## Expected Output

### When Installing Dependencies

```
Resolved 205 packages in 20ms
Audited 160 packages in 23ms
```

### When Applying the First Schema File

The notebook prints a plan before it changes the catalog. For Recipe 1 in `simpler-rag`, that plan looks like this:

```
+ rag_demo/photos          create

Plan: 1 create, 0 update, 0 unchanged, 0 extra  |  0 destructive
```

## Using a Tutorial

Watch the video and run the matching notebook. For `simpler-rag`, you insert sample photos and try six retrieval recipes on one catalog.

If a cell fails because there is no project root, you are not in the video folder. `cd` into that folder and run it again.

## Data Structure

```
pixeltable-youtube/
  simpler-rag/
    README.md
    rag-is-simpler.ipynb
    rag_udfs.py
    recipe1_fulltext.py
    recipe2_agentic.py
    recipe3a_captions.py
    recipe3b_hybrid.py
    recipe5a_tiers.py
    recipe5b_hot_search.py
    recipe6a_compare.py
    recipe6b_cutover.py
    bonus_multi.py
  simpler-mcp/
    README.md
    multimodal-mcps-are-simpler.ipynb
    recipe1_store.py
    recipe2_search.py
    recipe3_video.py
    recipe4_transcript.py
  simpler-img-evals/
    README.md
    demo.ipynb
    schema.py
    udfs.py
    scripts/
    use_cases/
  branded-newsletter-visuals/
    README.md
    branded-newsletter-visuals.ipynb
    schema.py
    udfs.py
    sample_issues.py
    fonts/
  nemotron-transcribe/
    README.md
    nemotron-transcribe.ipynb
    schema.py
    udfs.py
  rerun-failures/
    README.md
    rerun-failures.ipynb
    schema.py
    schema_rgb.py
    udfs.py
    photo_names.txt
  brand-studio/
    README.md
    brand-studio.ipynb
    schema.py
    udfs.py
    sample_data.py
    brand_kits/
    scripts/
  off-label-doors/
    README.md
    off-label-doors.ipynb
    schema.py
    udfs.py
  otel-tracing/
    README.md
    otel-tracing.ipynb
    schema.py
    schema_low.py
```

The local Pixeltable catalog is under `~/.pixeltable`. It is not stored in this repo.

## Troubleshooting

### Schema commands cannot find the project

`cd` into the video folder and run the notebook from there.

### The notebook kernel cannot import Pixeltable

Run `uv sync` from the video folder, register the kernel as the folder README shows, then pick it.

### Duplicate rows after rerunning insert cells

In `simpler-rag`, run the notebook from the top. The reset cell after `uv sync` starts it from empty tables.

## Project Details

### Resources

- [Pixeltable on GitHub](https://github.com/pixeltable/pixeltable)
- [Pixeltable docs](https://docs.pixeltable.com/)
- [Pixeltable on YouTube](https://www.youtube.com/@PixeltableHQ)
- [`simpler-rag` README](simpler-rag/README.md)
- [`simpler-mcp` README](simpler-mcp/README.md)
- [`simpler-img-evals` README](simpler-img-evals/README.md)
- [`branded-newsletter-visuals` README](branded-newsletter-visuals/README.md)
- [`nemotron-transcribe` README](nemotron-transcribe/README.md)
- [`rerun-failures` README](rerun-failures/README.md)
- [`off-label-doors` README](off-label-doors/README.md)
- [`otel-tracing` README](otel-tracing/README.md)
- [`media-to-llm` README](media-to-llm/README.md)
- [`check-llm-output` README](check-llm-output/README.md)
- [`keep-failed-answers` README](keep-failed-answers/README.md)
- [`trace-answers-to-media` README](trace-answers-to-media/README.md)
- [`type-safe-inserts` README](type-safe-inserts/README.md)
