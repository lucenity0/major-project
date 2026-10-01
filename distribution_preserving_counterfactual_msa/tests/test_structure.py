import subprocess

import pytest

from common.environment import git_state, machine_fingerprint, recorded_fingerprint
from common.paths import PROJECT_ROOT, REQUIRED_DIRS, output_dir, prompt_tag


def test_protocol_directories_exist():
    assert [d for d in REQUIRED_DIRS if not (PROJECT_ROOT / d).is_dir()] == []


def test_environment_file_records_this_machine():
    assert recorded_fingerprint() is not None
    assert recorded_fingerprint() == machine_fingerprint()


def test_prompt_tag_and_output_dir(tmp_path):
    assert prompt_tag("p05", "text_baseline") == "p05_text_baseline"
    assert output_dir("results", "P05", "text_baseline", root=tmp_path) == tmp_path / "results" / "p05_text_baseline"
    for bad in ("5", "P5", "P005", "Q05"):
        with pytest.raises(ValueError):
            prompt_tag(bad, "x")
    with pytest.raises(ValueError):
        output_dir("checkpoints", "P05", "x", root=tmp_path)


def test_run_outputs_do_not_count_as_uncommitted_code():
    before = git_state()
    probes = [PROJECT_ROOT / kind / "p99_pytest_probe" / "out.txt" for kind in ("logs", "results", "figures")]
    try:
        for probe in probes:
            probe.parent.mkdir(parents=True, exist_ok=True)
            probe.write_text("probe\n", encoding="utf-8")
        after = git_state()
    finally:
        for probe in probes:
            probe.unlink(missing_ok=True)
            probe.parent.rmdir()
    assert after["commit"] == before["commit"]
    assert after["changed_files"] == before["changed_files"]
    assert not any("p99_pytest_probe" in line for line in after["changed_files"])


def git_ignored(path: str) -> bool:
    return subprocess.run(["git", "check-ignore", "-q", "--no-index", path], cwd=PROJECT_ROOT).returncode == 0


@pytest.mark.parametrize(
    "path",
    [
        "data/raw/CH-SIMS/Processed/unaligned_39.pkl",
        "data/raw/CH-SIMS/Raw/video_0001/0001.mp4",
        "data/processed/train.npz",
        "features/text/train.npy",
        "features/audio/train.pkl",
        "features/visual/train.parquet",
        "logs/p05_text_baseline/run/model.pt",
        ".venv/Scripts/python.exe",
    ],
)
def test_data_features_and_binaries_are_never_committed(path):
    assert git_ignored(path)


@pytest.mark.parametrize(
    "path",
    [
        "data/raw/.gitkeep",
        "data/splits/train_ids.csv",
        "features/text/manifest.json",
        "results/p00_create_project/smoke_test.json",
        "logs/p00_create_project/run/meta.json",
    ],
)
def test_placeholders_manifests_results_and_logs_are_tracked(path):
    assert not git_ignored(path)
