"""Experiment logging. Every run gets its own folder:

    logs/pNN_<slug>/<name>_<UTC start>_seed<seed>/
        config.yaml     fully resolved configuration (its SHA-256 is in meta.json)
        meta.json       seed, device, environment, git commit, machine fingerprint, start/end, status
        run.log         everything the run logged
        metrics.jsonl   one JSON object per log_metrics() call

Use Run as a context manager, so a crash is recorded as status "failed":

    config = load_config("configs/p05_text_baseline.yaml")
    for seed in config["reproducibility"]["seeds"]:
        with Run("P05", "text_baseline", "train", config, seed=seed) as run:
            run.logger.info("training on %s", run.device)
            run.log_metrics(step=epoch, val_mae=0.42)

Creating a Run seeds every RNG (common.seed.set_seed) and refuses to start on a machine other
than the one recorded in ENVIRONMENT.md (reproducibility.require_same_machine).
"""
from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import environment
from .config import config_hash, deep_merge, save_config
from .paths import output_dir
from .seed import set_seed


class MachineMismatchError(RuntimeError):
    """The run was started on a different machine than the one recorded in ENVIRONMENT.md."""


def _iso(moment: datetime) -> str:
    return moment.isoformat(timespec="seconds").replace("+00:00", "Z")


def _json_default(value: Any) -> Any:
    if hasattr(value, "item"):  # NumPy / PyTorch scalars
        return value.item()
    if hasattr(value, "tolist"):
        return value.tolist()
    return str(value)


def write_json(path: Path, data: Any) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=2, ensure_ascii=False, default=_json_default)
        f.write("\n")


class Run:
    def __init__(
        self,
        prompt: str,
        slug: str,
        name: str,
        config: dict[str, Any],
        *,
        seed: int | None = None,
        root: Path | None = None,
    ) -> None:
        repro = config.get("reproducibility", {})

        fingerprint = environment.machine_fingerprint()
        recorded = environment.recorded_fingerprint()
        if repro.get("require_same_machine", True) and (recorded is None or fingerprint != recorded):
            raise MachineMismatchError(
                f"machine fingerprint {fingerprint} does not match {recorded} recorded in ENVIRONMENT.md; "
                "every prompt must run on the one machine recorded by P00"
            )

        self.seed = int(repro.get("seed", 0) if seed is None else seed)
        # The saved config always carries the seed this run actually used.
        self.config = deep_merge(config, {"reproducibility": {"seed": self.seed}})
        git = environment.git_state()  # before anything is written, so "dirty" describes the code
        seed_record = set_seed(self.seed, bool(repro.get("deterministic", True)))
        self.device = environment.resolve_device(str(repro.get("device", "auto")))

        self.started = datetime.now(timezone.utc)
        self._t0 = time.perf_counter()
        self.run_id = f"{name}_{self.started:%Y%m%dT%H%M%SZ}_seed{self.seed}"
        parent = output_dir("logs", prompt, slug, root=root)
        self.dir = parent / self.run_id
        suffix = 1
        while True:
            try:
                self.dir.mkdir()
                break
            except FileExistsError:
                suffix += 1
                self.dir = parent / f"{self.run_id}-{suffix}"
        self.run_id = self.dir.name

        save_config(self.config, self.dir / "config.yaml")
        self.config_sha256 = config_hash(self.config)
        self.meta: dict[str, Any] = {
            "run_id": self.run_id,
            "prompt": prompt.strip().upper(),
            "slug": slug,
            "name": name,
            "status": "running",
            "started": _iso(self.started),
            "finished": None,
            "duration_s": None,
            "seed": seed_record,
            "device": str(self.device),
            "config_sha256": self.config_sha256,
            "environment": environment.snapshot(fingerprint=fingerprint, recorded=recorded, git=git),
        }
        write_json(self.dir / "meta.json", self.meta)
        self.logger = self._make_logger(str(self.config.get("logging", {}).get("level", "INFO")))
        self.logger.info(
            "run %s started: seed %d, device %s, config sha256 %s, commit %s%s",
            self.run_id,
            self.seed,
            self.device,
            self.config_sha256[:12],
            (git["commit"] or "unknown")[:12],
            " (uncommitted changes)" if git["dirty"] else "",
        )

    def _make_logger(self, level: str) -> logging.Logger:
        logger = logging.getLogger(f"dpc.{self.run_id}")
        logger.setLevel(level.upper())
        logger.propagate = False
        formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s", "%Y-%m-%dT%H:%M:%SZ")
        formatter.converter = time.gmtime
        # newline="\n" keeps the log byte-identical on Windows and elsewhere.
        self._log_file = open(self.dir / "run.log", "a", encoding="utf-8", newline="\n")
        file_handler = logging.StreamHandler(self._log_file)
        console_handler = logging.StreamHandler()
        for handler in (file_handler, console_handler):
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        return logger

    def log_metrics(self, step: int | None = None, **metrics: Any) -> None:
        record = {"time": _iso(datetime.now(timezone.utc)), "step": step, **metrics}
        with open(self.dir / "metrics.jsonl", "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(record, ensure_ascii=False, default=_json_default) + "\n")

    def finish(self, status: str = "completed", error: str | None = None) -> None:
        if self.meta["status"] != "running":
            return
        self.meta.update(
            status=status,
            finished=_iso(datetime.now(timezone.utc)),
            duration_s=round(time.perf_counter() - self._t0, 3),
        )
        if error:
            self.meta["error"] = error
        write_json(self.dir / "meta.json", self.meta)
        self.logger.info("run %s %s after %.1f s", self.run_id, status, self.meta["duration_s"])
        for handler in list(self.logger.handlers):
            self.logger.removeHandler(handler)
        self._log_file.close()

    def __enter__(self) -> Run:
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        if exc_type is None:
            self.finish("completed")
        else:
            self.logger.error("run failed", exc_info=(exc_type, exc, tb))
            self.finish("failed", error=f"{exc_type.__name__}: {exc}")
        return False
