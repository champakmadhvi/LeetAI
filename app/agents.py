"""LLM agents with an expanded algorithm-teaching and animation contract."""
import json

from app.models import ProblemExplanation
from app.providers.router import get_llm_router


class BaseAgent:
    def __init__(self):
        self.model = get_llm_router().get_chat_model()

    def ask(self, system: str, prompt: str):
        try:
            from langchain_core.messages import HumanMessage, SystemMessage
        except ImportError as exc:
            raise RuntimeError(
                "LangChain dependencies are missing. Run: pip install -r requirements.txt"
            ) from exc
        return self.model.invoke([
            SystemMessage(content=system),
            HumanMessage(content=prompt),
        ])

    @staticmethod
    def parse_json(response):
        content = response.content if hasattr(response, "content") else str(response)
        if isinstance(content, list):
            content = "".join(
                item.get("text", "") if isinstance(item, dict) else str(item)
                for item in content
            )
        text = str(content).strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1].rsplit("```", 1)[0].strip()
        parsed = json.loads(text)
        if not isinstance(parsed, dict):
            raise ValueError("Model response must be a JSON object")
        return parsed


class ProblemAnalysisAgent(BaseAgent):
    def run(self, problem: dict, language: str) -> ProblemExplanation:
        schema = ProblemExplanation.model_json_schema()
        official = {
            "frontend_id": problem.get("questionFrontendId"),
            "title": problem.get("title"),
            "difficulty": problem.get("difficulty"),
            "statement_html": problem.get("content"),
            "example_testcases": problem.get("exampleTestcases"),
            "constraints_html": problem.get("constraints"),
            "topics": [
                item.get("name") for item in problem.get("topicTags", [])
                if isinstance(item, dict)
            ],
        }
        prompt = f"""Return one JSON object that validates against this schema exactly. No Markdown fences.
SCHEMA:
{json.dumps(schema, ensure_ascii=False)}

TEACHING / CORRECTNESS CONTRACT:
- Explain what is input, output, what must be returned, and every important constraint.
- Preserve official examples from the source. Never fabricate examples or quietly substitute canonical examples where fetched data is incomplete.
- State uncertain assumptions in notes; use null for unknown expected outputs.
- Present brute force, zero to three meaningful intermediate optimizations, and a final best approach, in that order. Do not pad the progression with fake approaches.
- Each approach must have complete compilable {language} code. Preserve the LeetCode method/class signature when available. Do not mix languages.
- Explain the invariant/correctness argument, numbered algorithm, code walkthrough, time and auxiliary-space Big-O, plus derivations and assumptions (especially expected vs worst-case hash lookups).
- Dry-run every official example and 2-4 meaningful edge cases for each approach. Show exact variable values, pointer positions, data structure contents before/after each operation, and why the step follows.
- Never claim that code or traces were executed/verified unless an execution tool ran them.
- Recommend an approach based on constraints and trade-offs.
- Narration must be coherent and natural at spoken pace; explain why a state changes, not just what code line runs.
- Produce 5-8 animation_beats in teaching order. Each beat must specify one concrete visual transformation or state update, matching the algorithm; include relevant data values, indices/pointers, and data structure changes where possible. Include complexity/result at the end.
- Each scene beat should be understandable visually without relying on voiceover alone. Use concise descriptions that map to Manim primitives.

OFFICIAL LEETCODE PAYLOAD (ground truth):
{json.dumps(official, ensure_ascii=False, indent=2)}
"""
        response = self.ask(
            "You are a rigorous data-structures lecturer, code reviewer and visual teaching designer. "
            "Do not fabricate source facts or certainty. Return JSON only.",
            prompt,
        )
        return ProblemExplanation.model_validate(self.parse_json(response))


class SolutionReviewAgent:
    """Deterministic schema/coverage checks, not a proof of algorithm correctness."""

    @staticmethod
    def run(explanation: ProblemExplanation) -> ProblemExplanation:
        if not explanation.approaches:
            raise ValueError("The model returned no solution approaches")
        if not explanation.recommended_approach.strip():
            raise ValueError("No recommended approach was identified")
        if len({item.name.casefold() for item in explanation.approaches}) != len(explanation.approaches):
            raise ValueError("Duplicate approach names were returned")
        if not explanation.statement.strip():
            raise ValueError("The model returned an empty problem statement")
        for approach in explanation.approaches:
            for field in (
                "name", "intuition", "code", "time_complexity",
                "space_complexity", "correctness",
            ):
                if not getattr(approach, field).strip():
                    raise ValueError(f"{approach.name or 'Approach'} is missing {field}")
        return explanation


class NarrationAgent:
    @staticmethod
    def run(explanation: ProblemExplanation) -> list[str]:
        if explanation.narration:
            return [segment.strip() for segment in explanation.narration if segment.strip()]
        beats = [
            beat.narration.strip()
            for beat in explanation.animation_beats
            if beat.narration.strip()
        ]
        if beats:
            return beats
        selected = next(
            (
                approach for approach in explanation.approaches
                if approach.name.casefold() == explanation.recommended_approach.casefold()
            ),
            explanation.approaches[-1],
        )
        return [
            f"Today we are solving {explanation.title}.",
            explanation.statement,
            selected.intuition,
            "Here is the algorithm: " + " ".join(selected.algorithm),
            f"The time complexity is {selected.time_complexity}, and auxiliary space is {selected.space_complexity}.",
        ]
