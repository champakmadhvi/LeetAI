# LeetAI

LeetAI turns a LeetCode problem number into a structured explanation and an optional Manim walkthrough. This MVP includes a FastAPI backend, small browser frontend, shared Gemini-first/Groq-second key rotation, a problem-analysis agent, and a starter two-pointer renderer.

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

Add multiple keys in order to `.env`:

```dotenv
GEMINI_API_KEYS=gemini_key_1,gemini_key_2,gemini_key_3
GROQ_API_KEYS=groq_key_1,groq_key_2
GEMINI_MODEL=gemini-3.8-flash
GROQ_MODEL=openai/gpt-oss-120b
```

Alternatively set `GEMINI_API_KEY_1`, `GEMINI_API_KEY_2`, `GROQ_API_KEY_1`, etc. A comma-separated variable takes precedence for its provider. Never commit `.env`.

Start the app:

```bash
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000.

## Provider failover

Every LLM-backed agent uses the same `LLMRouter`. Requests try Gemini keys in configured order; after Gemini keys are unavailable due to rate limits, quota, invalid credentials, or temporary provider errors, the router tries Groq keys in order. Quota and rate-limit errors cool down a key for `KEY_COOLDOWN_SECONDS`. Invalid request/model errors are surfaced rather than retried with unrelated credentials. Keys are never shown in API responses or frontend code.

Rotation is best-effort, not a way to bypass provider quotas. State is held in process memory, so multi-worker deployments should use Redis or another shared store. Free-tier quotas and model availability can change independently of LeetAI.

## API

- `GET /api/health` — provider key counts and status, never secrets.
- `POST /api/generate` — JSON body: `{"problem_number":11,"language":"python","render_video":false}`.
- `GET /api/jobs/{job_id}` — poll a generation job.
- `GET /api/jobs/{job_id}/video` — download an MP4 after rendering.

## Manim

Install Manim and system dependencies using the [official installation guide](https://docs.manim.community/en/stable/installation.html). Set `MANIM_RENDER_ENABLED=true` to enable rendering. The starter renderer supports LeetCode 11 (Container With Most Water) only. The current scene demonstrates deterministic two-pointer movement; it is not yet driven by a general execution-trace compiler.

## Tests

```bash
pytest
```

Provider tests use fake models; no live API keys are required.

## MVP limitations

- LeetCode's public GraphQL endpoint may change or rate-limit requests.
- The LLM response is schema-validated, not formally proven. Execute generated code and compare brute-force/optimized solutions before publishing.
- Manim rendering currently supports one algorithm pattern. Add typed reusable visualizers for arrays, trees, graphs, DP, etc.
- Narration text is generated, but TTS/word-level audio synchronization is not implemented in this MVP.
