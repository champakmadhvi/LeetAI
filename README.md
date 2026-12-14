# LeetAI

LeetAI turns a LeetCode problem number into a structured, beginner-friendly algorithm lesson and an optional Manim explainer video. It includes a FastAPI backend, browser frontend, Gemini-first/Groq-second provider failover, structured analysis, and per-job output isolation.

## Architecture

The six-layer target architecture and all 27 agent contracts (task, input, output, and tools access) are documented in [`docs/architecture/agent-catalog.md`](docs/architecture/agent-catalog.md). The editable overview is in [`docs/architecture/README.md`](docs/architecture/README.md), with standalone Mermaid source at [`docs/architecture/architecture.mmd`](docs/architecture/architecture.mmd).

> The 27 entries define the target design. The current runtime implementation is smaller; the agent catalog maps the existing modules to target responsibilities and outlines an incremental implementation path.

## Quick start

Python 3.10+ is recommended.

```bash
git clone https://github.com/champakmadhvi/LeetAI.git
cd LeetAI
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env
```

Configure keys in `.env`:

```dotenv
GEMINI_API_KEYS=your_gemini_key
GROQ_API_KEYS=your_groq_key
GEMINI_MODEL=gemini-2.5-flash
GROQ_MODEL=openai/gpt-oss-120b
MANIM_RENDER_ENABLED=false
OUTPUT_DIR=runs
```

Start the app with `uvicorn app.main:app --reload`, then open http://127.0.0.1:8000.

## API

`POST /api/generate` accepts `{"problem_number":11,"language":"python","render_video":false}`. Poll `GET /api/jobs/{job_id}`. When rendering is enabled, retrieve the MP4 from `GET /api/jobs/{job_id}/video`.

## Run layout

Every generation has its own folder under `runs/`. No jobs share generated audio, media or final-video directories.

```text
runs/lc_0011_<job-id>/
├── request.json
├── metadata.json
├── problem/source.json
├── analysis/{explanation.json,explanation.md}
├── storyboard/beats.json
└── video/{generated_scene.py,leetcode_explanation.mp4,manim_media/}
```

`OUTPUT_DIR` accepts an absolute path or a path relative to the repository root. Its default is `runs/`.

## Manim

Install Manim and system dependencies using the official [installation guide](https://docs.manim.community/en/stable/installation.html). Set `MANIM_RENDER_ENABLED=true` to enable video rendering and choose `MANIM_QUALITY` (`l`, `m`, `h`, or `k`). A run's generated script, media intermediates, and final MP4 are stored together under that run's `video/` folder.

The current generic renderer compiles structured teaching beats into a consistent, readable sequence. It is not yet a full execution-trace compiler for every algorithm and data structure. The next extension is a library of typed array, tree, linked-list, graph, heap, and dynamic-programming visualizers that render actual state changes.

## Reliability boundaries

- Schema validation is not a formal proof. Generated code and dry runs are not claimed to be executed unless an execution validator actually runs them.
- LeetCode's public GraphQL API may change or rate-limit requests.
- Gemini/Groq quotas and model availability are external and can change. Key rotation is best-effort, not a way to bypass provider quotas.

## Tests

Run `pytest` for schema, per-run path isolation, animation-source compilation, and provider-router tests.


## Deploy on Vercel

The repository root exports the FastAPI instance from `main.py`, a recognized Python/FastAPI entrypoint. Set the Vercel project's **Root Directory** to the repository root (not `app/`). Vercel should detect FastAPI from `requirements.txt`; do not select a static-only output directory or frontend-only preset.

After deployment, verify:
- `https://YOUR_DEPLOYMENT/api/health` returns JSON from FastAPI.
- `https://YOUR_DEPLOYMENT/` serves the LeetAI frontend.
- `POST /api/generate` reaches the FastAPI route rather than returning a Vercel NOT_FOUND page.

Set `GEMINI_API_KEYS` and/or `GROQ_API_KEYS` in Vercel Project Settings → Environment Variables, then redeploy. Video rendering needs native system packages and should be validated separately. Vercel function filesystems are ephemeral; use persistent object storage if generated videos and run artifacts must survive across instances or redeployments.
