# LeetAI

LeetAI turns a LeetCode problem number into a structured, beginner-friendly algorithm lesson and an optional Manim explainer video. It includes a FastAPI backend, browser frontend, Gemini-first/Groq-second provider failover, structured analysis, and per-job output isolation.

## Architecture

The six-layer target architecture and all 27 agent contracts (task, input, output, and tools access) are documented in [`docs/architecture/agent-catalog.md`](docs/architecture/agent-catalog.md). The editable overview is in [`docs/architecture/README.md`](docs/architecture/README.md), with standalone Mermaid source at [`docs/architecture/architecture.mmd`](docs/architecture/architecture.mmd).

Runtime status: this feature branch includes 27 role-specific agent instances, a six-layer LangGraph graph, Docker sandbox execution, Python trace capture, a Remotion renderer, measured-segment TTS, visual frame/vision QA with one bounded repair attempt, Critic/Evaluator checks, and a Celery/Redis/PostgreSQL async API. The release evaluator intentionally blocks output when required evidence is missing. See the limitations below; this is not a claim that every language, trace harness, or semantic check is production-complete.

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

For the full async stack, configure provider keys in .env and start Docker Compose with: docker compose up --build. The legacy API remains available at http://127.0.0.1:8000.

## API

- Legacy: POST /api/generate, then poll GET /api/jobs/{job_id}.
- Async: POST /api/v2/generate with {"problem_number":11,"language":"python"}; poll GET /api/v2/jobs/{job_id}. This path uses Celery, Redis and PostgreSQL and runs the 27-role pipeline. It renders Remotion output and returns artifact paths plus a release decision. Download a generated video from GET /api/v2/jobs/{job_id}/video.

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


## Implemented pipeline and current limitations

- 27 agents: independent role instances with tool allow-lists and validated Pydantic output envelopes. LangGraph executes six layers; Critic runs before Evaluator.
- Code execution: candidate code runs through Docker with no network, a read-only root filesystem, dropped capabilities, CPU/memory/PID/time limits. The Compose sandbox daemon is privileged and intended only for isolated development; production should move it to a dedicated hardened VM or remote sandbox service.
- Execution traces: Python line/local snapshots are captured inside the sandbox. Python LeetCode solutions need an invocation harness; other languages currently do not have trace adapters. Missing harness evidence blocks release.
- Renderers: existing Manim remains available through the legacy API; Remotion is the renderer used by the v2 worker.
- Voice: Edge TTS creates narration audio and measured segment-level subtitle timings. Word-level forced alignment is not implemented.
- Visual QA: OpenCV checks sampled frame decoding/blank frames and a vision-capable LLM reviews sampled frames. One shortened-text re-render is attempted on failure. If the configured model cannot accept images, QA fails closed.
- Release: schema, test, trace, visual, audio, video, Critic and Evaluator evidence are required. The v2 job may produce a preview artifact while release remains blocked.
- Persistence: PostgreSQL stores job state and artifact manifests; Redis/Celery handle background work. Object storage, authentication, user profiles and learner-progress persistence are not included in this increment.

The Docker-in-Docker sandbox service runs privileged. Do not expose its TCP endpoint outside the Compose network. For production, isolate it on a separate host/VM with strict network policy and short-lived worker credentials.
