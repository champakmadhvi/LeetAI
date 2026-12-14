# LeetAI — Target 27-Agent Architecture

This is the editable source for the six-layer target architecture. The detailed responsibility contracts for each of the 27 agents (task, input, output, tools access), shared services, infrastructure, and current-code mapping are maintained in [docs/architecture/agent-catalog.md](agent-catalog.md).

> Implementation status (feature branch): all 27 role instances are registered and executed by a six-layer LangGraph workflow. Supporting modules now exist for Docker-isolated execution, Python trace capture, Remotion, Edge TTS, frame/vision QA, bounded visual repair, Critic/Evaluator gates, and Celery/Redis/PostgreSQL jobs. The catalog remains the source of each role's full task/input/output/tool contract. Some capabilities are intentionally fail-closed or limited by language/provider (see the root README).

```mermaid
flowchart TD
  USER(["👤 User: LeetCode problem number"]) --> UI["🌐 React + TypeScript UI"]
  UI --> API["⚡ FastAPI API"]
  API --> ORCH["🧭 Workflow orchestrator · LangGraph"]

  subgraph L1["LAYER 1 · UNDERSTAND LEARNER & REQUEST"]
    A1["01 Router"]
    A2["02 Learner Model"]
    A3["03 Curriculum Planner"]
    A1 --> A2 --> A3
  end
  subgraph L2["LAYER 2 · SOLVE & KNOW"]
    A4["04 Knowledge Retrieval"]
    A5["05 Problem Parser"]
    A6["06 Pattern Recognizer"]
    A7["07 Solution Architect"]
    A8["08 Code Executor & Verifier"]
    A9["09 Complexity & Proof"]
    A4 --> A5 --> A6 --> A7 --> A8 --> A9
  end
  subgraph L3["LAYER 3 · TEACH LIKE A HUMAN"]
    A10["10 Pedagogy"]
    A11["11 Explainer / Script Writer"]
    A12["12 Hint Agent"]
    A13["13 Misconception & Debug"]
    A14["14 Practice Generator"]
    A15["15 Assessment"]
    A10 --> A11 --> A12 --> A13 --> A14 --> A15
  end
  subgraph L4["LAYER 4 · VISUALIZATION & ANIMATION"]
    A16["16 Visual Planner"]
    A17["17 Trace Generator"]
    A18["18 Scene Compiler"]
    A19["19 Animation Code Generator"]
    A20["20 Render & Repair"]
    A21["21 Visual QA"]
    A22["22 Voice & Sync"]
    A23["23 Composer"]
    A16 --> A17 --> A18 --> A19 --> A20 --> A21 --> A22 --> A23
  end
  subgraph L5["LAYER 5 · CONVERSATION & INTERACTIVITY"]
    A24["24 Dialogue Agent"]
    A25["25 Interactive Visualizer"]
    A24 <--> A25
  end
  subgraph L6["LAYER 6 · QUALITY CONTROL"]
    A26["26 Critic Agent"]
    A27["27 Evaluator"]
    A26 --> A27
  end

  ORCH --> A1
  A3 --> A4
  A9 --> A10
  A15 --> A16
  A23 --> A24
  A25 --> A26
  A27 --> OUT(["🎬 Approved interactive lesson"])
  A27 -. "solution defect" .-> A7
  A27 -. "script defect" .-> A11
  A27 -. "visual defect" .-> A20

  subgraph TOOLS["SHARED TOOLING & MODEL SERVICES"]
    T1["🤖 LLM Gateway · Gemini / GPT / Groq"]
    T2["🧩 LangChain / LangGraph"]
    T3["📐 Pydantic contracts"]
    T4["🔎 LeetCode API / GraphQL"]
    T5["🐍 Python · AST · complexity"]
    T6["🧪 Sandboxed execution · pytest"]
    T7["🎨 Manim Renderer"]
    T8["⚛️ Remotion Renderer"]
    T9["🗣️ TTS Provider"]
    T10["🎞️ FFmpeg"]
  end
  A1 -.-> T1
  A1 -.-> T2
  A1 -.-> T3
  A4 -.-> T4
  A5 -.-> T5
  A8 -.-> T6
  A19 -.-> T7
  A19 -.-> T8
  A22 -.-> T9
  A23 -.-> T10

  subgraph INFRA["INFRASTRUCTURE & DEPLOYMENT"]
    I1["🖥️ React Web App · Vercel"]
    I2["🚀 FastAPI · Docker"]
    I3["📬 Celery render workers"]
    I4[("⚡ Redis · queue / cache / state")]
    I5[("🐘 PostgreSQL · users / jobs / progress")]
    I6[("🪣 S3 / Cloudflare R2 · assets")]
    I7["📊 Logs · metrics · traces"]
    I1 --> I2 --> I3
    I2 <--> I5
    I3 <--> I4
    I3 --> I6
    I2 --> I7
  end
  UI -. "served by" .-> I1
  API -. "deployed on" .-> I2
  ORCH -. "async jobs" .-> I3
```

## Legend

- Solid arrows: main lesson flow.
- Dashed arrows: shared tool or infrastructure access, or quality-control feedback.
- Each numbered agent is specified in full in the agent catalog.
- The shared tools and infrastructure shown are target architecture choices; not all are wired into the current application.
