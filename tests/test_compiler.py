import ast

from app.animation.compiler import compile_problem_scene


def test_compiler_uses_safe_scene_class_and_problem_title():
    source = compile_problem_scene({"title": "Container With Most Water"})
    assert "class LeetAIProblemScene(Scene)" in source
    assert "Container With Most Water" in source
    assert "F:\\" not in source
    ast.parse(source)


def test_compiler_embeds_structured_beats():
    source = compile_problem_scene({"title": "Demo"})
    assert "BEATS = json.loads" in source
    assert "Algorithm walkthrough" in source
    ast.parse(source)
