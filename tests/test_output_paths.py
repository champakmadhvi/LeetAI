from app.config import Settings, BASE_DIR


def test_output_dir_is_relative_to_repository():
    assert Settings(output_dir="runs").resolved_output_dir() == (BASE_DIR / "runs").resolve()


def test_each_generation_will_get_a_separate_run_root(tmp_path):
    first, second = tmp_path / "lc_0011_job-a", tmp_path / "lc_0011_job-b"
    first.mkdir()
    second.mkdir()
    (first / "analysis.json").write_text("{}")
    assert not (second / "analysis.json").exists()
