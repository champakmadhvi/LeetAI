import os
import subprocess
import sys
from pathlib import Path


def render_video(problem: dict, output_dir: str, quality: str = "m") -> str:
    if "container with most water" not in str(problem.get("title", "")).lower():
        raise NotImplementedError(
            "The starter Manim renderer currently supports LeetCode 11 (Container With Most Water)."
        )
    output = Path(output_dir).resolve()
    output.mkdir(parents=True, exist_ok=True)
    scene_file = Path(__file__).with_name("scenes.py")
    command = [
        sys.executable, "-m", "manim", str(scene_file),
        "ContainerWithMostWaterScene", f"-q{quality}",
        "--media_dir", str(output / "manim_media"),
    ]
    completed = subprocess.run(
        command, capture_output=True, text=True, timeout=600, env=os.environ.copy()
    )
    if completed.returncode:
        raise RuntimeError(
            "Manim rendering failed: "
            + (completed.stderr[-1500:] or completed.stdout[-1500:])
        )
    videos = list((output / "manim_media").rglob("ContainerWithMostWaterScene.mp4"))
    if not videos:
        raise RuntimeError("Manim completed but no MP4 output was found.")
    target = output / "leetcode_explanation.mp4"
    target.write_bytes(videos[-1].read_bytes())
    return str(target)
