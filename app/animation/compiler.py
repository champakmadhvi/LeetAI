"""Compile structured teaching beats into a portable Manim scene."""
import json
import re
from typing import Any


def _clean_text(value: Any, fallback: str = "", limit: int = 260) -> str:
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    return text[:limit] if text else fallback


def _fallback_beats(explanation: dict | None) -> list[dict]:
    if explanation:
        approaches = explanation.get("approaches") or []
        recommended = next(
            (item for item in approaches
             if item.get("name", "").casefold()
             == str(explanation.get("recommended_approach", "")).casefold()),
            approaches[-1] if approaches else {},
        )
        return [
            {"focus": "Problem intuition", "visual": _clean_text(explanation.get("statement"), "Understand the task"),
             "narration": _clean_text(recommended.get("intuition"), "Start from the problem requirements")},
            {"focus": "Algorithm", "visual": "Follow the algorithm one state change at a time",
             "narration": _clean_text(" ".join(recommended.get("algorithm", [])), "Track the important state")},
            {"focus": "Complexity", "visual": _clean_text(recommended.get("time_complexity"), "Analyze the running time"),
             "narration": _clean_text(recommended.get("time_complexity_reasoning"), "Count the dominant operations")},
            {"focus": "Correctness", "visual": "Maintain the algorithm invariant",
             "narration": _clean_text(recommended.get("correctness"), "The invariant explains why the result is valid")},
        ]
    return [
        {"focus": "Understand", "visual": "Identify the input, output and constraints",
         "narration": "First, establish exactly what the problem asks us to compute."},
        {"focus": "Build the idea", "visual": "Track the changing algorithm state",
         "narration": "Next, make each decision visible and explain why it is valid."},
        {"focus": "Prove and analyze", "visual": "Connect the invariant to complexity",
         "narration": "Finally, justify correctness and analyze time and auxiliary space."},
    ]


def compile_problem_scene(problem: dict, explanation=None) -> str:
    title = _clean_text(problem.get("title"), "LeetCode walkthrough", 100)
    beats = []
    if explanation is not None:
        source = explanation.model_dump() if hasattr(explanation, "model_dump") else explanation
        beats = [
            {"focus": _clean_text(beat.get("focus"), "Algorithm walkthrough", 80),
             "visual": _clean_text(beat.get("visual"), "Show the next state", 240),
             "narration": _clean_text(beat.get("narration"), "Explain the next step", 360)}
            for beat in source.get("animation_beats", [])[:8]
        ]
    if not beats:
        beats = _fallback_beats(
            explanation.model_dump() if hasattr(explanation, "model_dump") else explanation
        )
    payload = json.dumps(beats, ensure_ascii=False)

    # repr() safely quotes dynamic strings into valid Python source.
    lines = [
        "from manim import *", "import json", "",
        f"BEATS = json.loads({payload!r})", "",
        "class LeetAIProblemScene(Scene):",
        "    def construct(self):",
        '        self.camera.background_color = "#0B1020"',
        f"        title = Text({title!r}, font_size=32, weight=BOLD, color=WHITE)",
        "        if title.width > 12.2: title.scale_to_fit_width(12.2)",
        "        title.to_edge(UP, buff=0.42)",
        '        subtitle = Text("From intuition to a correctness argument", font_size=18, color="#A8B4CC")',
        "        subtitle.next_to(title, DOWN, buff=0.12)",
        "        self.play(FadeIn(title, shift=DOWN * 0.12), FadeIn(subtitle), run_time=0.75)",
        "        for index, beat in enumerate(BEATS, start=1):",
        '            heading_text = "STEP " + str(index).zfill(2) + "  ·  " + (beat.get("focus") or "Algorithm walkthrough")',
        '            heading = Text(heading_text, font_size=22, color="#65A7FF", weight=BOLD)',
        "            heading.move_to(UP * 1.55)",
        '            panel = RoundedRectangle(width=11.7, height=2.15, corner_radius=0.16, stroke_color="#4ED6C2", stroke_width=1.8, fill_color="#131C31", fill_opacity=0.98)',
        "            panel.move_to(UP * 0.15)",
        '            visual = Text(beat.get("visual", "Explain the next step"), font_size=26, color=WHITE)',
        "            if visual.width > 10.8: visual.scale_to_fit_width(10.8)",
        "            visual.move_to(panel.get_center())",
        '            narration = Text(beat.get("narration", ""), font_size=20, color="#D5DEEF")',
        "            if narration.width > 11.2: narration.scale_to_fit_width(11.2)",
        "            narration.move_to(DOWN * 1.85)",
        '            marker = Text(str(index) + " / " + str(len(BEATS)), font_size=16, color="#FFC857").to_corner(DR, buff=0.5)',
        "            group = VGroup(heading, panel, visual, narration, marker)",
        "            self.play(FadeIn(group, shift=UP * 0.10), run_time=0.65)",
        '            self.wait(max(1.0, min(4.0, len(beat.get("narration", "").split()) / 3.1)))',
        "            self.play(FadeOut(group), run_time=0.4)",
        '        final = Text("Understand the invariant. Trust the algorithm.", font_size=27, color="#5CE0A0", weight=BOLD).move_to(ORIGIN)',
        "        self.play(FadeIn(final, scale=0.94), run_time=0.7)",
        "        self.wait(1.2)",
        "",
    ]
    return "\n".join(lines)
