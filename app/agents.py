"""LLM agents. All LLM requests use the shared provider router."""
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


class ProblemAnalysisAgent(BaseAgent):
    def run(self, problem: dict, language: str) -> ProblemExplanation:
        schema = ProblemExplanation.model_json_schema()
        prompt = f"""Return ONLY valid JSON matching this schema:
{json.dumps(schema)}

Teach this LeetCode problem in {language}. Include brute force and optimal approaches
when they are distinct; include a useful intermediate approach only if one exists.
For every approach provide intuition, algorithm steps, code, correctness explanation,
time complexity and auxiliary space complexity. Preserve official examples and
constraints. Add meaningful edge cases. Use null for expected outputs that are not
certain. Split narration into short voiceover segments. Do not claim code was executed.

Problem number: {problem.get('questionFrontendId')}
Title: {problem.get('title')}
Difficulty: {problem.get('difficulty')}
Statement HTML: {problem.get('content')}
Official example input: {problem.get('exampleTestcases')}
Topics: {[tag.get('name') for tag in problem.get('topicTags', [])]}
"""
        response = self.ask(
            "You are a rigorous data structures and algorithms instructor. Output JSON only.",
            prompt,
        )
        content = response.content if hasattr(response, "content") else str(response)
        if isinstance(content, list):
            content = "".join(
                item.get("text", "") if isinstance(item, dict) else str(item)
                for item in content
            )
        text = str(content).strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1].rsplit("```", 1)[0].strip()
        return ProblemExplanation.model_validate_json(text)


class SolutionReviewAgent:
    """Deterministic response-shape checks; not a proof of algorithm correctness."""
    @staticmethod
    def run(explanation: ProblemExplanation) -> ProblemExplanation:
        if not explanation.approaches:
            raise ValueError("The model returned no solution approaches.")
        if not explanation.recommended_approach.strip():
            raise ValueError("The model did not identify a recommended approach.")
        for approach in explanation.approaches:
            if not approach.code.strip():
                raise ValueError(f"{approach.name} has no code.")
            if not approach.time_complexity.strip() or not approach.space_complexity.strip():
                raise ValueError(f"{approach.name} is missing complexity analysis.")
        return explanation


class NarrationAgent:
    """Uses the analysis output to avoid spending another free-tier LLM request."""
    @staticmethod
    def run(explanation: ProblemExplanation) -> list[str]:
        if explanation.narration:
            return explanation.narration
        segments = [f"Today we are solving {explanation.title}.", explanation.statement]
        for approach in explanation.approaches:
            segments.append(f"Let's understand {approach.name}. {approach.intuition}")
            segments.append(
                f"Time complexity is {approach.time_complexity}; "
                f"auxiliary space complexity is {approach.space_complexity}."
            )
        return segments
