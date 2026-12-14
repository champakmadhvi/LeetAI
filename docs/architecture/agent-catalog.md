# LeetAI — 27-Agent Architecture Catalog

> **Status and accuracy:** On this feature branch, 27 role-specific agent instances are registered in `app/orchestration/agents.py` and executed through `app/orchestration/graph.py`. The async worker also connects the existing analysis/review/narration flow to execution, trace, rendering, audio, visual QA and release evaluation. Some role tool integrations remain bounded or incomplete: Python trace requires a generated invocation harness; visual QA depends on a vision-capable configured model; subtitles are segment-aligned, not word-aligned; non-Python execution traces are not implemented. The release evaluator fails closed when evidence is absent. See the root README for operational and security limitations.

## System flow

```mermaid
flowchart TD
  U[User: LeetCode problem number] --> UI[Web UI]
  UI --> API[FastAPI API]
  API --> ORCH[Workflow Orchestrator]
  ORCH --> L1[Layer 1: Understand learner and request]
  L1 --> L2[Layer 2: Solve and know]
  L2 --> L3[Layer 3: Teach like a human]
  L3 --> L4[Layer 4: Visualization and animation]
  L4 --> L5[Layer 5: Conversation and interactivity]
  L5 --> L6[Layer 6: Quality control]
  L6 --> OUT[Approved lesson and video]
  L6 -. revision .-> L2
  L6 -. script revision .-> L3
  L6 -. visual repair .-> L4
```

## Contract conventions

Every agent receives a validated, immutable input model and returns a validated output model. The orchestrator owns shared workflow state, retries, timeouts, tracing, and routing. Agents should receive least-privilege tool access; no agent should execute arbitrary untrusted code outside an isolated sandbox.

- **Task**: one clearly bounded responsibility.
- **Input**: the minimum context required, ideally typed Pydantic models.
- **Output**: a structured result, not free-form prose where downstream code needs fields.
- **Tools access**: permitted providers, APIs, libraries, and services. Access is logical permission, not proof that the integration is currently wired.

---

## Layer 1 — Understand the learner and request

### 01. Router Agent
- **Task:** Classify the user's request, select the workflow, and decide which specialist responsibilities are required.
- **Input:** User ID, problem number, request type, language, learner preferences, optional session context.
- **Output:** Workflow name, normalized request, target language, ordered/conditional agent list, priority.
- **Tools access:** LLM Gateway for ambiguous intent; LangGraph workflow state; Pydantic validation; workflow registry. No direct database writes.

### 02. Learner Model Agent
- **Task:** Estimate learner level, known concepts, knowledge gaps, and preferred explanation depth from available learning history.
- **Input:** User profile, prior assessments, lesson history, requested difficulty/depth.
- **Output:** Learner level, known/weak concepts, teaching style, recommended depth, confidence and evidence.
- **Tools access:** LLM Gateway; learner-profile repository; PostgreSQL read access; progress-history API. Persist updates through a controlled repository interface.

### 03. Curriculum Planner Agent
- **Task:** Sequence the lesson from prerequisites and intuition through approaches, dry run, complexity, code walkthrough, and recap.
- **Input:** Parsed problem, learner model, learning objectives, available lesson modules.
- **Output:** Ordered lesson plan, prerequisites, learning goals, section dependencies, estimated duration.
- **Tools access:** LLM Gateway; curriculum templates; DSA concept taxonomy; Pydantic contracts.

---

## Layer 2 — Solve and know

### 04. Knowledge Retrieval Agent
- **Task:** Retrieve the authoritative LeetCode statement, examples, constraints, difficulty, tags, and available hints.
- **Input:** Problem number or slug, locale/language where relevant.
- **Output:** Normalized source payload with title, ID, statement, examples, constraints, tags, difficulty, retrieval metadata.
- **Tools access:** LeetCode GraphQL/API; HTTPX; HTML parser; cache. Treat fetched content as untrusted source data.

### 05. Problem Parser Agent
- **Task:** Convert raw problem content into a normalized, machine-readable problem contract.
- **Input:** Raw statement HTML, examples, constraints, metadata.
- **Output:** Clean statement, input/output schema, normalized examples, constraints, edge-case candidates, ambiguity notes.
- **Tools access:** BeautifulSoup or HTML parser; regex for deterministic extraction; LLM for semantic normalization; Pydantic validation.

### 06. Pattern Recognizer Agent
- **Task:** Identify primary and secondary DSA patterns and compare viable algorithmic techniques.
- **Input:** Parsed problem, constraints, examples, concept taxonomy.
- **Output:** Primary pattern, secondary patterns, candidate approaches, evidence/rationale, recommended approach candidates.
- **Tools access:** LLM Gateway; DSA pattern knowledge base; embeddings/vector search; taxonomy lookup.

### 07. Solution Architect Agent
- **Task:** Design brute-force and optimized solutions, explain their trade-offs, and produce implementation-ready algorithms and pseudocode.
- **Input:** Parsed problem, pattern analysis, target programming language, learner constraints.
- **Output:** Ordered approaches, algorithm steps, pseudocode, code drafts, correctness rationale, recommendation.
- **Tools access:** LLM Gateway; DSA knowledge base; language templates; Python AST/static inspection. Code generated here is a draft until verified.

### 08. Code Executor and Verifier Agent
- **Task:** Execute candidate code against official examples and generated edge cases; report observed failures and runtime diagnostics.
- **Input:** Source code, language, test cases, expected outputs, execution limits.
- **Output:** Execution status, per-test results, failed cases, runtime errors, verified artifact reference, execution metadata.
- **Tools access:** Isolated sandbox/container; language runtime; subprocess; pytest or equivalent; test-case generator. No host filesystem or unrestricted network access.

### 09. Complexity and Proof Agent
- **Task:** Analyze time and auxiliary-space complexity and formulate a correctness argument, including invariants where applicable.
- **Input:** Algorithm description, code, constraints, execution observations.
- **Output:** Time/space bounds, derivation, assumptions, correctness argument, loop invariant, confidence/limitations.
- **Tools access:** LLM Gateway; AST/static analysis; complexity utilities; symbolic reasoning utilities. Static estimates must not be presented as formal proof.

---

## Layer 3 — Teach like a human

### 10. Pedagogy Agent
- **Task:** Choose the teaching strategy, pacing, analogies, and concept ordering appropriate to the learner.
- **Input:** Lesson plan, learner model, verified solution, complexity analysis.
- **Output:** Teaching strategy, explanation sequence, analogies, difficulty adjustments, duration estimate.
- **Tools access:** LLM Gateway; teaching-strategy templates; curriculum metadata.

### 11. Explainer / Script Writer Agent
- **Task:** Produce a coherent spoken script with section transitions and references to the corresponding visual scenes.
- **Input:** Lesson plan, pedagogy strategy, verified solution, dry-run trace, complexity analysis.
- **Output:** Timed narration segments, scene references, section metadata, total estimated duration.
- **Tools access:** LLM Gateway; Pydantic schemas; script templates; pronunciation glossary.

### 12. Hint Agent
- **Task:** Generate progressive hints that guide reasoning without prematurely revealing the full solution.
- **Input:** Problem, pattern analysis, learner model, optimal approach.
- **Output:** Ordered hint levels, each with a clue, intended insight, and spoiler level.
- **Tools access:** LLM Gateway; DSA knowledge base; learner profile read access.

### 13. Misconception and Debug Agent
- **Task:** Anticipate common misconceptions, explain why incorrect approaches fail, and produce useful counterexamples.
- **Input:** Problem, candidate/verified solutions, common-mistake catalog, learner errors.
- **Output:** Misconceptions, incorrect assumptions, counterexamples, debugging scenarios, corrective explanations.
- **Tools access:** LLM Gateway; isolated Python executor; test-case generator; DSA knowledge base.

### 14. Practice Generator Agent
- **Task:** Generate related exercises, problem variations, and additional test cases that reinforce the lesson's concepts.
- **Input:** Current problem, patterns, learner model, lesson content.
- **Output:** Practice questions, difficulty, topic, learning objective, recommended sequence, custom exercises.
- **Tools access:** LLM Gateway; LeetCode API; curated DSA problem database; test-case generator.

### 15. Assessment Agent
- **Task:** Assess learner understanding and identify concepts that need revision.
- **Input:** Lesson content, quiz/practice answers, learner profile, assessment rubric.
- **Output:** Questions, score, concept mastery, weak areas, recommended revision.
- **Tools access:** LLM Gateway; assessment templates; PostgreSQL through progress repository; assessment rules.

---

## Layer 4 — Visualization and animation

### 16. Visual Planner Agent
- **Task:** Translate the script and algorithm into a visual plan and decide what each scene must show.
- **Input:** Script, algorithm, dry-run trace, pedagogy strategy, renderer capabilities.
- **Output:** Scene plan, visual element inventory, animation sequence, scene dependencies, renderer preference.
- **Tools access:** LLM Gateway; Manim component registry; Remotion component registry; visual templates.

### 17. Trace Generator Agent
- **Task:** Produce exact step-by-step algorithm state transitions for selected input data.
- **Input:** Verified code/algorithm, test input, instrumentation configuration.
- **Output:** Initial state, ordered trace steps, variable/pointer/data-structure snapshots, final state, trace metadata.
- **Tools access:** Isolated Python executor; AST/instrumentation utilities; Pydantic trace schema. Never fabricate an executed trace.

### 18. Scene Compiler Agent
- **Task:** Compile visual plans, trace states, and narration references into renderer-independent scene specifications.
- **Input:** Visual plan, execution trace, narration segments, design-system tokens.
- **Output:** Typed scene graph containing objects, events, positions, durations, transitions, and narration references.
- **Tools access:** Pydantic; scene-schema registry; animation templates; deterministic compiler utilities.

### 19. Animation Code Generator Agent
- **Task:** Generate renderer-specific animation source from the renderer-independent scene specification.
- **Input:** Scene specification, renderer choice, design system, rendering constraints.
- **Output:** Manim Python or Remotion TypeScript/TSX files, entrypoint, dependencies, render configuration.
- **Tools access:** LLM Gateway; Manim/Remotion component libraries; Python/TypeScript code generators; static validation.

### 20. Render and Repair Agent
- **Task:** Execute animation rendering, diagnose failures, apply bounded repairs, and retry within configured limits.
- **Input:** Generated source files, renderer, render configuration, retry budget.
- **Output:** Render status, scene video artifacts, logs, repair history, retry count.
- **Tools access:** Manim CLI; Remotion CLI; Docker render worker; FFmpeg; isolated filesystem. Enforce CPU, memory, time, and output-size limits.

### 21. Visual QA Agent
- **Task:** Inspect rendered frames for layout defects and verify visual state against the scene specification and trace.
- **Input:** Rendered videos, scene specification, execution trace, visual QA criteria.
- **Output:** QA report, issue list/severity, text visibility, alignment, state accuracy, continuity, repair flag.
- **Tools access:** OpenCV; FFmpeg/frame extractor; image comparison utilities; vision-capable model.

### 22. Voice and Sync Agent
- **Task:** Synthesize narration and align speech, scene timing, pauses, and subtitles.
- **Input:** Narration script, rendered scenes, voice preferences, timing constraints.
- **Output:** Audio artifacts, subtitle files, scene/audio timeline, synchronization status.
- **Tools access:** TTS provider API; FFmpeg; audio processing libraries; subtitle/timestamp utilities.

### 23. Composer Agent
- **Task:** Assemble rendered scenes, narration, subtitles, and optional background audio into the final lesson package.
- **Input:** Scene videos, audio files, subtitles, timeline, video configuration.
- **Output:** Final video, metadata, subtitle asset, asset manifest, storage references.
- **Tools access:** FFmpeg; optional MoviePy; object-storage SDK; video metadata extractor; filesystem.

---

## Layer 5 — Conversation and interactivity

### 24. Dialogue Agent
- **Task:** Answer follow-up questions in the context of the current problem and lesson, and propose relevant next learning actions.
- **Input:** Learner question, lesson content, current playback/lesson state, conversation history.
- **Output:** Grounded answer, references to lesson sections/scenes, suggested next action.
- **Tools access:** LLM Gateway; lesson-context retrieval; conversation history repository; PostgreSQL read access.

### 25. Interactive Visualizer Agent
- **Task:** Interpret user controls and translate them into playback or visualization-state changes.
- **Input:** User interaction event, trace, current scene state, playback position.
- **Output:** Updated visualization state, playback/control event, state-transition metadata.
- **Tools access:** Frontend event API; scene player; trace data; WebSocket/SSE transport where configured. Keep deterministic playback controls outside the LLM path where possible.

---

## Layer 6 — Quality control

### 26. Critic Agent
- **Task:** Critique algorithmic accuracy, completeness, pedagogy, narration, and visual quality before release.
- **Input:** Solution artifacts, script, complexity analysis, test results, visual QA report, video metadata.
- **Output:** Critique, severity, evidence, confidence, and actionable repair requests.
- **Tools access:** LLM Gateway; evaluation rubrics; verifier outputs; visual QA reports. It should not directly edit source artifacts.

### 27. Evaluator Agent
- **Task:** Apply release gates, decide pass/fail, and route failed checks back to the responsible stage.
- **Input:** Critic report, execution results, schema validation, visual/audio QA, artifact manifest.
- **Output:** Release decision, quality score, failed gates, revision target, retry/stop decision.
- **Tools access:** Deterministic validation rules; LLM Gateway only for qualitative rubric aggregation; workflow telemetry; LangGraph routing.

---

## Shared tooling and model services

| Service | Responsibility | Primary consumers |
|---|---|---|
| LLM Gateway (Gemini / GPT / Groq) | Provider selection, failover, model invocation | Agents requiring language/reasoning |
| LangChain / LangGraph | Agent invocation, orchestration, typed state, retries | Router and workflow runtime |
| Pydantic | Input/output contracts and validation | All agent boundaries |
| LeetCode GraphQL/API | Problem statements, examples, constraints, tags | 04, 14 |
| Python / AST / complexity utilities | Parsing, instrumentation, static analysis | 05, 07, 09, 17 |
| Sandboxed executor / pytest | Safe code execution and test validation | 08, 13, 17 |
| Manim | Python-based animation rendering | 19, 20 |
| Remotion | React/TypeScript-based video rendering | 19, 20 |
| TTS provider | Speech synthesis | 22 |
| FFmpeg | Audio/video muxing, captions, transcoding | 20, 22, 23 |

## Infrastructure and deployment

| Component | Responsibility |
|---|---|
| React + TypeScript frontend (Vercel) | Request form, lesson player, interactive controls |
| FastAPI backend (Docker) | HTTP API, job lifecycle, authentication boundary |
| Celery workers | Long-running render and media jobs |
| Redis | Queue, cache, transient workflow/job state |
| PostgreSQL | Users, jobs, learner progress, assessments |
| S3 / Cloudflare R2 | Durable video, audio, and generated artifact storage |
| Logs, metrics, traces | Diagnostics, latency, cost, quality, and job observability |

## Cross-cutting implementation rules

1. **Typed contracts:** Every agent boundary has explicit Pydantic input/output models and schema-version metadata.
2. **Orchestrator-owned state:** Agents return results; only the workflow runtime updates shared state and determines the next step.
3. **Least privilege:** Tool access is explicitly allow-listed per agent.
4. **Safe execution:** Generated code and rendering run in isolated workers with resource limits and no unrestricted secrets/network access.
5. **Evidence-aware outputs:** Distinguish retrieved facts, model-generated reasoning, static analysis, and actually executed/verified results.
6. **Bounded retries:** Every repair/retry path has a maximum attempt count, timeout, and terminal failure state.
7. **Observability:** Record job/agent IDs, timings, token usage, provider, retries, artifacts, and error categories while redacting secrets.
8. **Idempotent jobs:** Use job IDs and artifact manifests to prevent duplicate writes and cross-job file collisions.

## Mapping to the current repository

| Current implementation | Current responsibility | Related target agent(s) |
|---|---|---|
| `app/agents.py:ProblemAnalysisAgent` | Generates structured problem/solution explanation and animation beats | 05, 06, 07, 10, 11, 16 (partially combined in one LLM call) |
| `app/agents.py:SolutionReviewAgent` | Deterministic schema and content checks | 08/26/27 (does not execute code or formally prove correctness) |
| `app/agents.py:NarrationAgent` | Derives narration from generated explanation | 11 |
| `app/services/leetcode.py` | Retrieves LeetCode problem data | 04 |
| `app/providers/router.py` | Gemini-first/Groq-second model routing and key cooldown | Shared LLM Gateway |
| `app/animation/compiler.py` | Compiles teaching beats into Manim source | 18/19 (current renderer-specific compiler) |
| `app/animation/renderer.py` | Runs Manim and collects the MP4 | 20/23 (single-scene current path) |
| `app/main.py` and `app/jobs.py` | FastAPI endpoints and in-process job lifecycle | API/orchestration/worker foundation |

## Suggested implementation sequence

1. Extract typed request, learner, problem, solution, trace, scene, QA, and artifact contracts.
2. Separate the currently combined analysis responsibilities into independently testable services before introducing more LLM calls.
3. Add a deterministic instrumented trace engine and sandboxed solution execution.
4. Introduce a workflow orchestrator with bounded retries and durable job state.
5. Add renderer-neutral scene contracts, then Manim and Remotion adapters.
6. Add visual/audio QA and release gates.
7. Add learner profiles, assessment persistence, and interactive playback.
8. Expand to dedicated specialist agents only where separate prompts, permissions, observability, or retry behavior provide measurable value.
