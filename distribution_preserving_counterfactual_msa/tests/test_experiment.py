import json

import numpy as np
import pytest

from common import environment
from common.config import config_hash, load_config, load_yaml
from common.experiment import MachineMismatchError, Run


@pytest.fixture
def config():
    return load_config()


def read_meta(run):
    return json.loads((run.dir / "meta.json").read_text(encoding="utf-8"))


def test_run_writes_config_meta_log_and_metrics(tmp_path, config):
    with Run("P00", "create_project", "unit", config, root=tmp_path) as run:
        run.logger.info("hello from the test")
        run.log_metrics(step=1, loss=np.float32(0.5))
    assert run.dir.parent == tmp_path / "logs" / "p00_create_project"
    meta = read_meta(run)
    assert meta["status"] == "completed" and meta["duration_s"] is not None
    assert meta["config_sha256"] == config_hash(load_yaml(run.dir / "config.yaml"))
    assert meta["environment"]["machine_fingerprint"] == meta["environment"]["recorded_fingerprint"]
    assert "hello from the test" in (run.dir / "run.log").read_text(encoding="utf-8")
    record = json.loads((run.dir / "metrics.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert record["step"] == 1 and record["loss"] == 0.5


def test_failed_run_is_recorded(tmp_path, config):
    with pytest.raises(ValueError):
        with Run("P00", "create_project", "unit", config, root=tmp_path) as run:
            raise ValueError("boom")
    meta = read_meta(run)
    assert meta["status"] == "failed" and "boom" in meta["error"]
    assert "boom" in (run.dir / "run.log").read_text(encoding="utf-8")


def test_explicit_seed_is_used_and_saved(tmp_path, config):
    with Run("P00", "create_project", "unit", config, seed=3, root=tmp_path) as run:
        pass
    assert run.dir.name.startswith("unit_") and run.dir.name.split("-")[0].endswith("_seed3")
    assert load_yaml(run.dir / "config.yaml")["reproducibility"]["seed"] == 3
    assert read_meta(run)["seed"]["seed"] == 3


def test_runs_started_in_the_same_second_get_separate_folders(tmp_path, config):
    with Run("P00", "create_project", "unit", config, root=tmp_path) as first:
        pass
    with Run("P00", "create_project", "unit", config, root=tmp_path) as second:
        pass
    assert first.dir != second.dir


def test_run_refuses_a_different_machine(tmp_path, config, monkeypatch):
    monkeypatch.setattr(environment, "machine_fingerprint", lambda: "0" * 16)
    with pytest.raises(MachineMismatchError):
        Run("P00", "create_project", "unit", config, root=tmp_path)
    assert not (tmp_path / "logs").exists()
