"""P00 smoke test: shows the project is executable and reproducible before any research code exists.

Synthetic data only; nothing here is part of the research method. Run from the project root:

    .venv/Scripts/python -m experiments.p00_smoke_test      # Windows
    .venv/bin/python -m experiments.p00_smoke_test          # macOS / Linux

Writes results/p00_create_project/smoke_test.json and report.md plus a run folder under
logs/p00_create_project/. Exits with status 1 if any check fails.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import random
import sys
import time
from collections import Counter
from collections.abc import Callable
from importlib import metadata
from pathlib import Path
from typing import Any

import numpy as np
import torch
from torch.utils.data import DataLoader, TensorDataset

from common.config import add_config_args, config_from_args, config_hash, load_yaml
from common.experiment import Run, write_json
from common.paths import PROJECT_ROOT, REQUIRED_DIRS, output_dir
from common.seed import seed_worker, set_seed, torch_generator

PROMPT, SLUG, TITLE = "P00", "create_project", "Create the standalone project"
LOCK_FILE = PROJECT_ROOT / "requirements-lock.txt"
IMPORTS = ("numpy", "scipy", "pandas", "sklearn", "torch", "yaml", "matplotlib", "tqdm")
PASS, FAIL, NOT_APPLICABLE = "PASS", "FAIL", "NOT APPLICABLE"


class CheckFailed(Exception):
    pass


class NotApplicable(Exception):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise CheckFailed(message)


def run_check(name: str, fn: Callable[..., dict[str, Any]], *args: Any) -> dict[str, Any]:
    """Run one check. `fn` returns a dict with at least a one-line "summary"."""
    t0 = time.perf_counter()
    try:
        detail = fn(*args)
        status = PASS
    except NotApplicable as e:
        status, detail = NOT_APPLICABLE, {"summary": str(e)}
    except CheckFailed as e:
        status, detail = FAIL, {"summary": str(e)}
    except Exception as e:  # an unexpected crash is a failed check, not a crashed smoke test
        status, detail = FAIL, {"summary": f"{type(e).__name__}: {e}"}
    return {"check": name, "status": status, "seconds": round(time.perf_counter() - t0, 2), **detail}


# --- checks -------------------------------------------------------------------------------------


def check_python(config: dict[str, Any]) -> dict[str, Any]:
    expected = str(config["project"]["python"])
    actual = f"{sys.version_info.major}.{sys.version_info.minor}"
    require(actual == expected, f"running Python {actual}, config.yaml requires {expected}")
    return {"summary": f"Python {sys.version.split()[0]} matches config ({expected})", "executable": sys.executable}


def check_directories() -> dict[str, Any]:
    missing = [d for d in REQUIRED_DIRS if not (PROJECT_ROOT / d).is_dir()]
    require(not missing, f"missing directories: {', '.join(missing)}")
    return {"summary": f"all {len(REQUIRED_DIRS)} protocol directories exist", "directories": list(REQUIRED_DIRS)}


def check_locked_packages() -> dict[str, Any]:
    pins: dict[str, str] = {}
    for line in LOCK_FILE.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if line and not line.startswith("-") and "==" in line:
            name, version = line.split("==", 1)
            pins[name.strip()] = version.strip()
    require(bool(pins), f"no pins found in {LOCK_FILE.name}")
    mismatched = []
    for name, version in pins.items():
        try:
            installed = metadata.version(name)
        except metadata.PackageNotFoundError:
            installed = None
        if installed != version:
            mismatched.append(f"{name} {installed} != {version}")
    require(not mismatched, "not as pinned: " + "; ".join(mismatched))
    return {"summary": f"all {len(pins)} packages in {LOCK_FILE.name} installed at the pinned version"}


def check_imports() -> dict[str, Any]:
    import matplotlib

    matplotlib.use("Agg")  # no display needed
    versions = {}
    for module in IMPORTS:
        versions[module] = getattr(importlib.import_module(module), "__version__", "?")
    return {"summary": f"{len(IMPORTS)} core modules import", "versions": versions}


def check_machine(run: Run) -> dict[str, Any]:
    env = run.meta["environment"]
    current, recorded = env["machine_fingerprint"], env["recorded_fingerprint"]
    require(current is not None and current == recorded, f"fingerprint {current} != ENVIRONMENT.md {recorded}")
    return {"summary": f"fingerprint {current} matches ENVIRONMENT.md", "fingerprint": current}


def random_draws(seed: int) -> list[float]:
    set_seed(seed)
    return [random.random(), float(np.random.rand()), float(torch.rand(1))]


def check_random_streams(seed: int) -> dict[str, Any]:
    first, second, other = random_draws(seed), random_draws(seed), random_draws(seed + 1)
    require(first == second, f"seed {seed} gave different draws: {first} vs {second}")
    require(first != other, f"seeds {seed} and {seed + 1} gave identical draws")
    return {"summary": f"Python/NumPy/PyTorch draws repeat under seed {seed} and change under seed {seed + 1}"}


def loader_order(seed: int, num_workers: int) -> list[int]:
    dataset = TensorDataset(torch.arange(64))
    loader = DataLoader(
        dataset,
        batch_size=8,
        shuffle=True,
        generator=torch_generator(seed),
        worker_init_fn=seed_worker,
        num_workers=num_workers,
    )
    return [int(i) for (batch,) in loader for i in batch]


def check_dataloader(seed: int, num_workers: int) -> dict[str, Any]:
    first, second, other = loader_order(seed, num_workers), loader_order(seed, num_workers), loader_order(seed + 1, num_workers)
    require(first == second, "same seed gave a different shuffle order")
    require(first != other, "different seeds gave the same shuffle order")
    return {"summary": f"shuffled DataLoader order repeats under seed {seed} (num_workers={num_workers})"}


def train_tiny_mlp(seed: int, device: torch.device, cfg: dict[str, Any], num_workers: int) -> dict[str, Any]:
    """Seeded synthetic regression and a small MLP trained with a shuffling DataLoader."""
    set_seed(seed)
    data_gen = torch_generator(seed)
    x = torch.randn(cfg["samples"], cfg["features"], generator=data_gen)
    w = torch.randn(cfg["features"], 1, generator=data_gen)
    y = x @ w + 0.1 * torch.randn(cfg["samples"], 1, generator=data_gen)
    loader = DataLoader(
        TensorDataset(x, y),
        batch_size=cfg["batch_size"],
        shuffle=True,
        generator=torch_generator(seed),
        worker_init_fn=seed_worker,
        num_workers=num_workers,
    )
    model = torch.nn.Sequential(
        torch.nn.Linear(cfg["features"], cfg["hidden"]),
        torch.nn.ReLU(),
        torch.nn.Linear(cfg["hidden"], 1),
    ).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=cfg["lr"])
    epoch_losses = []
    for _ in range(cfg["epochs"]):
        total = 0.0
        for xb, yb in loader:
            xb, yb = xb.to(device), yb.to(device)
            optimizer.zero_grad()
            loss = torch.nn.functional.mse_loss(model(xb), yb)
            loss.backward()
            optimizer.step()
            total += loss.item() * len(xb)
        epoch_losses.append(total / len(x))
    digest = hashlib.sha256()
    for tensor in model.state_dict().values():
        digest.update(tensor.detach().cpu().contiguous().numpy().tobytes())
    return {"epoch_losses": epoch_losses, "weights_sha256": digest.hexdigest()}


def check_training(seed: int, device_name: str, cfg: dict[str, Any], num_workers: int) -> dict[str, Any]:
    if device_name == "cuda" and not torch.cuda.is_available():
        raise NotApplicable("no CUDA device available")
    device = torch.device(device_name)
    first = train_tiny_mlp(seed, device, cfg, num_workers)
    second = train_tiny_mlp(seed, device, cfg, num_workers)
    other = train_tiny_mlp(seed + 1, device, cfg, num_workers)
    require(first == second, f"two seed-{seed} runs on {device} differ: {first} vs {second}")
    require(first["weights_sha256"] != other["weights_sha256"], f"seeds {seed} and {seed + 1} gave identical weights")
    return {
        "summary": f"two seed-{seed} trainings on {device} are bit-identical (weights sha256 {first['weights_sha256'][:12]})",
        "device": str(device),
        "seed": seed,
        "epoch_losses": first["epoch_losses"],
        "weights_sha256": first["weights_sha256"],
        "other_seed_weights_sha256": other["weights_sha256"],
    }


def load_previous(path: Path) -> dict[str, Any] | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def check_matches_previous_run(previous: dict[str, Any] | None, config_sha256: str, checks: list[dict[str, Any]]) -> dict[str, Any]:
    """Reproducibility across processes: weights must equal those of the last saved run with the same config."""
    if previous is None:
        raise NotApplicable("no earlier smoke_test.json to compare with (first run)")
    if previous.get("config_sha256") != config_sha256:
        raise NotApplicable(f"earlier run {previous.get('run_id')} used a different config")
    before = {c["check"]: c.get("weights_sha256") for c in previous.get("checks", []) if c.get("weights_sha256")}
    now = {c["check"]: c["weights_sha256"] for c in checks if c.get("weights_sha256")}
    require(bool(now), "this run produced no training hashes to compare")
    differing = [name for name in now if before.get(name) != now[name]]
    require(not differing, f"weights differ from earlier run {previous.get('run_id')}: {', '.join(differing)}")
    return {
        "summary": f"weights identical to earlier run {previous['run_id']} in a separate process ({', '.join(now)})",
        "previous_run_id": previous["run_id"],
    }


def check_config_roundtrip(run: Run) -> dict[str, Any]:
    saved = load_yaml(run.dir / "config.yaml")
    require(config_hash(saved) == run.config_sha256, "saved config.yaml does not hash to the run's config_sha256")
    return {"summary": f"saved config reloads with the same sha256 ({run.config_sha256[:12]})"}


def check_run_logging(run: Run) -> dict[str, Any]:
    expected = ("config.yaml", "meta.json", "run.log", "metrics.jsonl")
    missing = [name for name in expected if not (run.dir / name).is_file()]
    require(not missing, f"run folder is missing {', '.join(missing)}")
    return {"summary": f"run folder has {', '.join(expected)}"}


# --- report -------------------------------------------------------------------------------------


def cudnn_label(version: int | None) -> str:
    """torch reports cuDNN 9 as major*10000 + minor*100 + patch, e.g. 92400 -> 9.24.0."""
    if not version:
        return "none"
    return f"{version // 10000}.{version // 100 % 100}.{version % 100}"


def write_report(path: Path, result: dict[str, Any]) -> None:
    env = result["environment"]
    lines = [
        f"# {PROMPT} — {TITLE}: smoke test",
        "",
        f"Generated by `experiments/p00_smoke_test.py` · run `{result['run_dir']}` · seed {result['seed']} · "
        f"device {result['device']} · config sha256 `{result['config_sha256'][:12]}` · commit `{(env['git_commit'] or 'unknown')[:12]}`.",
        "",
        "Synthetic data only. P00 sets up the project; no part of the research method is implemented.",
        "",
        "| Check | Status | Detail | Seconds |",
        "|---|---|---|---:|",
    ]
    lines += [f"| {c['check']} | {c['status']} | {c['summary']} | {c['seconds']:.2f} |" for c in result["checks"]]
    counts = result["summary"]
    lines += [
        "",
        f"**Result: {counts.get(PASS, 0)} PASS · {counts.get(FAIL, 0)} FAIL · {counts.get(NOT_APPLICABLE, 0)} NOT APPLICABLE.**",
        "",
        "## Environment",
        "",
        f"- Python {env['python']} · PyTorch {env['torch']} · CUDA runtime {env['cuda_runtime']} · cuDNN {cudnn_label(env['cudnn'])}",
        f"- GPU: {env['gpu']}",
        f"- Machine fingerprint: `{env['machine_fingerprint']}` (matches `ENVIRONMENT.md`: {env['machine_fingerprint'] == env['recorded_fingerprint']})",
        "",
        "## Reproduce",
        "",
        "```bash",
        "cd distribution_preserving_counterfactual_msa",
        ".venv/Scripts/python -m experiments.p00_smoke_test   # bin/ instead of Scripts/ on macOS/Linux",
        "```",
        "",
        "Each rerun compares its training weights with the previous `smoke_test.json` (check `matches_previous_run`);",
        "on this machine they must be bit-identical.",
    ]
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = add_config_args(
        argparse.ArgumentParser(description="P00 smoke test: is the project executable and reproducible?"),
        default_config="configs/p00_smoke_test.yaml",
    )
    config = config_from_args(parser.parse_args(argv))

    with Run(PROMPT, SLUG, "smoke_test", config) as run:
        seed = run.seed
        cfg = run.config["smoke_test"]
        num_workers = int(run.config["reproducibility"]["num_workers"])
        checks = [
            run_check("python_version", check_python, run.config),
            run_check("directory_structure", check_directories),
            run_check("locked_packages", check_locked_packages),
            run_check("core_imports", check_imports),
            run_check("same_machine", check_machine, run),
            run_check("seeded_random_streams", check_random_streams, seed),
            run_check("dataloader_shuffle_order", check_dataloader, seed, num_workers),
            run_check("deterministic_training_cpu", check_training, seed, "cpu", cfg, num_workers),
            run_check("deterministic_training_cuda", check_training, seed, "cuda", cfg, num_workers),
            run_check("config_roundtrip", check_config_roundtrip, run),
        ]
        results_dir = output_dir("results", PROMPT, SLUG)
        previous = load_previous(results_dir / "smoke_test.json")
        checks.append(run_check("matches_previous_run", check_matches_previous_run, previous, run.config_sha256, checks))
        for c in checks:
            run.logger.info("%-28s %-14s %s", c["check"], c["status"], c["summary"])
            if "epoch_losses" in c:
                for epoch, loss in enumerate(c["epoch_losses"], 1):
                    run.log_metrics(step=epoch, check=c["check"], train_mse=loss)
        checks.append(run_check("run_logging", check_run_logging, run))
        run.logger.info("%-28s %-14s %s", checks[-1]["check"], checks[-1]["status"], checks[-1]["summary"])

        counts = Counter(c["status"] for c in checks)
        env = run.meta["environment"]
        result = {
            "prompt": PROMPT,
            "title": TITLE,
            "run_id": run.run_id,
            "run_dir": run.dir.relative_to(PROJECT_ROOT).as_posix(),
            "seed": seed,
            "device": str(run.device),
            "config_sha256": run.config_sha256,
            "environment": {
                "python": env["python"],
                "torch": env["torch"]["version"],
                "cuda_runtime": env["torch"]["cuda_runtime"],
                "cudnn": env["torch"]["cudnn"],
                "gpu": env["torch"].get("gpu"),
                "machine_fingerprint": env["machine_fingerprint"],
                "recorded_fingerprint": env["recorded_fingerprint"],
                "git_commit": env["git"]["commit"],
                "git_dirty": env["git"]["dirty"],
            },
            "summary": {status: counts.get(status, 0) for status in (PASS, FAIL, NOT_APPLICABLE)},
            "checks": checks,
        }
        write_json(results_dir / "smoke_test.json", result)
        write_report(results_dir / "report.md", result)
        run.log_metrics(**{f"checks_{k.lower().replace(' ', '_')}": v for k, v in result["summary"].items()})
        run.logger.info("results written to %s", results_dir.relative_to(PROJECT_ROOT).as_posix())
        if counts[FAIL]:
            run.finish("failed", error=f"{counts[FAIL]} check(s) failed")
    return 1 if counts[FAIL] else 0


if __name__ == "__main__":
    sys.exit(main())
