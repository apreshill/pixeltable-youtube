# Trace a Video Insert with OpenTelemetry

This notebook sends Pixeltable's traces to Phoenix, an open-source tracing tool that runs on your laptop. One video insert becomes one trace: the download, each frame, and each OpenAI call on those frames, with its prompt and its token counts. The trace shows that each frame costs 14,182 input tokens. A one-line change to the schema cuts that to 2,848, and the recompute's trace shows it.

It follows the Pixeltable blog post [Tracing multimodal AI pipelines with OpenTelemetry](https://www.pixeltable.com/blog/tracing-multimodal-ai-pipelines-opentelemetry), which also covers Langfuse, MLflow, Opik, and SigNoz.

## Overview

1. `pxt_otel.init(endpoint='http://localhost:6006', span_level='trace', metrics=False)` turns tracing on and sends every Pixeltable operation to Phoenix. `OpenAIInstrumentor().instrument()` adds a span for each OpenAI call, with its prompt, its answer, and its token counts.
2. `schema.py` declares `videos` and a `frames` view with one row per frame, one frame every two seconds. Each frame's `response` column asks gpt-4o-mini to describe the frame.
3. Inserting one 18-second video is one `pixeltable.insert` trace: the download, 10 frames, and 10 OpenAI calls.
4. Reading the descriptions back is a `pixeltable.collect` trace with no OpenAI call, because the descriptions are stored in the table.
5. `schema_low.py` sends each frame to OpenAI with `detail: 'low'`. After `recompute_columns('response')`, the recompute's trace shows 2,848 input tokens per frame instead of 14,182.

## Technical Architecture

1. **Pixeltable database (`otel_demo`)**
   - `videos`: one row per video. You insert `video`.
   - `frames`: a view with one row per frame, from `frame_iterator` at `fps=0.5`. Pixeltable computes `response` (the OpenAI call) and `description` (its text) for every frame.

2. **Schema files**
   - `schema.py` sends each frame to gpt-4o-mini at the default detail.
   - `schema_low.py` is the same tables with one change: `{'url': frame, 'detail': 'low'}`.

3. **Notebook (`otel-tracing.ipynb`)**
   - Turns tracing on, resets `otel_demo`, applies `schema.py`, inserts the video, reads the descriptions, applies `schema_low.py`, and recomputes `response`.

4. **Phoenix**
   - Runs on `http://localhost:6006` and receives traces over OTLP/HTTP. `init()` adds `/v1/traces` to the endpoint for you.
   - Phoenix receives traces only, so the notebook passes `metrics=False`.

### What leaves your laptop

Tracing is off until `init()` gets an endpoint. Pixeltable's own spans record what ran and how long it took: the operation, the table, the column, the UDF, and the URL of each file it downloads, with any credentials stripped from the URL. The `ChatCompletion` spans from the OpenAI instrumentor carry the full prompt and answer, so they go to the endpoint too. Here that endpoint is Phoenix on your own laptop. With a hosted tool, your prompts leave your laptop.

The OpenAI instrumentor replaces base64 images longer than 32,000 characters with `__REDACTED__`, so the frames themselves don't appear in the trace. To leave prompts or answers out as well, set `OPENINFERENCE_HIDE_INPUTS=true` or `OPENINFERENCE_HIDE_OUTPUTS=true` before you start Jupyter.

The frames and descriptions stay in your Pixeltable database under `~/.pixeltable`, whether or not you send a trace anywhere.

## Prerequisites

- **Python 3.11 or newer**
- **[uv](https://docs.astral.sh/uv/)**
- **Git**
- **An OpenAI API key**

The notebook makes 20 calls to gpt-4o-mini. In our run, Phoenix priced the insert at about $0.02 and the recompute at under $0.01.

This folder is a Pixeltable project root. `otel-tracing/pyproject.toml` already contains a `[[tool.pixeltable.database]]` section, so you do not need to run `pxt init` after cloning.

## Setup Instructions

### 1. Clone the Repository

```bash
git clone https://github.com/apreshill/pixeltable-youtube.git
cd pixeltable-youtube
```

### 2. Install Dependencies

```bash
cd otel-tracing
uv sync
```

That installs Pixeltable 0.7.24 or newer with its `otel` extra (`opentelemetry-instrumentation-pixeltable`, the OpenTelemetry SDK, and the OTLP exporters), plus `openai` and `openinference-instrumentation-openai`.

### 3. Register the Kernel

```bash
uv run python -m ipykernel install --user --name otel-tracing --display-name otel-tracing
```

### 4. Start Phoenix

In a second terminal, from any folder:

```bash
uvx --from arize-phoenix phoenix serve
```

Phoenix is ready when it prints `Phoenix is up and running`. Open http://localhost:6006 in a browser. It needs no account and no API key.

### 5. Add Your OpenAI Key

Put it in `~/.pixeltable/config.toml`:

```toml
[openai]
api_key = 'sk-...'
```

Or set `OPENAI_API_KEY` in the environment you start Jupyter from.

### 6. Open the Notebook

Run Jupyter from this folder:

```bash
uv run jupyter lab
```

Open `otel-tracing.ipynb`, pick the `otel-tracing` kernel, and run it from top to bottom. The insert cell takes about five seconds. Spans reach Phoenix in batches, a few seconds after each cell finishes.

## Expected Output

### The insert

```
Inserted 11 rows with 0 errors in 5.08 s (2.17 rows/s)
```

That's the video and its 10 frames.

### In Phoenix

Open the `default` project. Each Pixeltable operation the notebook runs is its own trace: `pixeltable.drop_dir` for the reset, `pixeltable.get_table`, `pixeltable.insert`, two `pixeltable.collect` traces, and `pixeltable.recompute_columns`. The `pxt schema` commands run in their own process, without tracing, so they don't appear.

The `pixeltable.insert` trace, in outline:

```text
pixeltable.insert
├─ pixeltable.store.insert_rows
│  └─ pixeltable.media.fetch              the video download
└─ pixeltable.view_load                   the frames view
   └─ pixeltable.store.insert_rows
      ├─ pixeltable.iter.frame_iterator   one per decoded frame (span_level='trace')
      ├─ pixeltable.row                   one per frame
      └─ pixeltable.udf.chat_completions  one per frame
         └─ ChatCompletion                the prompt, the answer, and the tokens
```

The first `chat_completions` call runs alone. Pixeltable reads OpenAI's rate limits from its response, then sends the other nine at once.

Hover over the token count on a `ChatCompletion` span to see the input and output tokens. Each frame at the default detail used 14,182 input tokens. After `schema_low.py` and the recompute, each used 2,848. The output tokens vary from call to call, at about 30.

### The schema change

```
~ otel_demo/frames         update
    ~ the value expression of computed column 'response' will be updated; existing values will not be recomputed  safe
```

`recompute_columns('response')` then reruns all 10 frames and prints `10`.

## Send the Traces Somewhere Else

Only the endpoint and the headers change. Pass the base URL as `endpoint`; `init()` adds `/v1/traces`. This table is from the blog post, which checked each tool between 2026-10-21 and 2026-11-07. This notebook was tested with Phoenix only.

| Tool | Endpoint for `init()` | Auth header |
|---|---|---|
| Phoenix | `http://localhost:6006` | `Authorization=Bearer <PHOENIX_API_KEY>`, only if your server has auth on |
| Langfuse | `https://cloud.langfuse.com/api/public/otel` (EU) or `https://us.cloud.langfuse.com/api/public/otel` (US) | `Authorization=Basic <base64 of public_key:secret_key>`, plus `x-langfuse-ingestion-version=4` so traces show up right away |
| MLflow 3.6+ | `http://localhost:5000` | `x-mlflow-experiment-id=<experiment id>` |
| Opik | `https://www.comet.com/opik/api/v1/private/otel` (cloud) or `http://localhost:5173/api/v1/private/otel` (self-hosted) | `Authorization=<OPIK_API_KEY>` with no `Bearer`, plus `Comet-Workspace=<workspace>`; self-hosted needs none |
| SigNoz | `https://ingest.<region>.signoz.cloud:443` (cloud) or `http://localhost:4318` (self-hosted) | `signoz-ingestion-key=<key>`; self-hosted needs none |

Keep the header out of the notebook, because it holds your key. Set it in the environment before you start Jupyter, and `init()` reads it:

```bash
export OTEL_EXPORTER_OTLP_HEADERS='Authorization=Basic <token>,x-langfuse-ingestion-version=4'
```

SigNoz also takes metrics, so leave out `metrics=False` there. The blog post has the details for each tool, including the Langfuse SDK setup.

## Span Levels

`span_level` sets how much detail each trace gets:

| Level | Adds |
|---|---|
| `info` (default) | the operation span, plus its catalog, store, and SQL work |
| `debug` | a span per row, per UDF call, and per downloaded or saved file |
| `trace` | a span per iterator step, which here is one per decoded frame |

The notebook uses `trace` because the video is short. On a long video, use `debug`. Pixeltable opens at most 100 `pixeltable.row` spans for each evaluation step of an operation, but iterator spans have no cap.

## File Layout

```
otel-tracing/
  README.md
  otel-tracing.ipynb
  schema.py
  schema_low.py
  pyproject.toml
  uv.lock
```

The local Pixeltable catalog is under `~/.pixeltable`. It is not stored in this repo.

## Troubleshooting

### No traces show up in Phoenix

Start Phoenix before you run the notebook, and wait for `Phoenix is up and running`. Spans that the notebook sends while Phoenix is down are dropped. Restart the kernel and run the notebook from the top.

### `pixeltable OpenTelemetry instrumentation is already initialized`

`init()` runs once per process, so the tracing cell can't run twice. To change the endpoint or the span level, restart the kernel and run the notebook from the top.

### Port 6006 is already in use

Start Phoenix on another port, and use that port in `init()`:

```bash
PHOENIX_PORT=6007 uvx --from arize-phoenix phoenix serve
```

### The trace has no `ChatCompletion` spans

Run `OpenAIInstrumentor().instrument()` in the tracing cell. Without it, Pixeltable records each call's token counts only as a `pixeltable.udf.tokens` event on the `chat_completions` span, and Phoenix doesn't show that as a model call.

### The image in the prompt shows as `__REDACTED__`

That's the OpenAI instrumentor leaving out base64 images longer than 32,000 characters. Each frame is larger than that.

### Running this as a script instead of a notebook

Spans go out in batches on a timer. Flush them before the script exits:

```python
from opentelemetry import trace

trace.get_tracer_provider().force_flush()
```

### Schema commands cannot find the project

`cd` into `otel-tracing` and run the notebook from there.

### The notebook kernel cannot import Pixeltable

Run `uv sync` from this folder, register the kernel as above, then pick `otel-tracing`.
