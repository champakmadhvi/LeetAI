import os
import subprocess
import sys
from pathlib import Path

from app.animation.compiler import compile_problem_scene


def _find_rendered_video(media_dir: Path, scene_name: str) -> Path:
    candidates = list(media_dir.rglob(f"{scene_name}.mp4"))
    if not candidates:
        raise RuntimeError("Manim completed but no MP4 output was found.")
    return max(candidates, key=lambda path: path.stat().st_mtime)


def render_video(problem: dict, run_dir: str | Path, quality: str = "m", explanation=None) -> str:
    """Render one isolated request; import/check Manim only when video is requested."""
    try:
        import manim  # noqa: F401
    except ImportError as exc:
        raise RuntimeError(
            "Manim is not installed in this deployment. Install requirements-video.txt "
            "for local rendering, or run video rendering on a dedicated worker."
        ) from exc

    run_path = Path(run_dir).resolve()
    video_dir = run_path / "video"
    media_dir = video_dir / "manim_media"
    video_dir.mkdir(parents=True, exist_ok=True)
    script_path = video_dir / "generated_scene.py"
    scene_name = "LeetAIProblemScene"
    script_path.write_text(compile_problem_scene(problem, explanation), encoding="utf-8")

    command = [
        sys.executable, "-m", "manim", str(script_path), scene_name,
        f"-q{quality}", "--media_dir", str(media_dir), "--disable_caching",
    ]
    completed = subprocess.run(
        command, capture_output=True, text=True, timeout=900,
        env=os.environ.copy(), cwd=run_path,
    )
    if completed.returncode:
        details = (completed.stderr or completed.stdout)[-5000:]
        raise RuntimeError("Manim rendering failed:\n" + details)
    rendered = _find_rendered_video(media_dir, scene_name)
    target = video_dir / "leetcode_explanation.mp4"
    if rendered.resolve() != target.resolve():
        target.write_bytes(rendered.read_bytes())
    return str(target)
