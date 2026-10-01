"""Reproducible run configuration.

Resolution order, later wins:

    config.yaml  ->  configs/<experiment>.yaml  ->  --seed / --set key=value overrides

Every run saves the fully resolved config next to its log, and its SHA-256 in meta.json
(see common/experiment.py), so each result can be traced to the exact settings that produced it.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

import yaml

from .paths import BASE_CONFIG, PROJECT_ROOT


def load_yaml(path: str | Path) -> dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError(f"{path}: top level must be a mapping, got {type(data).__name__}")
    return data


def deep_merge(base: Mapping[str, Any], override: Mapping[str, Any]) -> dict[str, Any]:
    """Recursively merge two mappings; values from `override` win. Neither input is modified."""
    merged = copy.deepcopy(dict(base))
    for key, value in override.items():
        if isinstance(value, Mapping) and isinstance(merged.get(key), Mapping):
            merged[key] = deep_merge(merged[key], value)
        else:
            merged[key] = copy.deepcopy(value)
    return merged


def apply_override(config: dict[str, Any], override: str) -> None:
    """Apply one `dotted.key=value` override in place.

    The value is parsed as YAML (3 -> int, true -> bool, [1, 2] -> list). The key must already
    exist, so a typo fails loudly instead of silently adding an unused setting.
    """
    if "=" not in override:
        raise ValueError(f"override must look like key.sub=value, got {override!r}")
    dotted, raw = override.split("=", 1)
    keys = dotted.strip().split(".")
    node: Any = config
    for i, key in enumerate(keys):
        if not isinstance(node, dict) or key not in node:
            raise KeyError(f"unknown config key {'.'.join(keys[: i + 1])!r} in override {override!r}")
        if i < len(keys) - 1:
            node = node[key]
    node[keys[-1]] = yaml.safe_load(raw)


def load_config(
    experiment_config: str | Path | None = None,
    overrides: Iterable[str] = (),
    base: str | Path = BASE_CONFIG,
) -> dict[str, Any]:
    """Resolve the run configuration. A relative `experiment_config` is relative to the project root."""
    config = load_yaml(base)
    if experiment_config is not None:
        path = Path(experiment_config)
        if not path.is_absolute():
            path = PROJECT_ROOT / path
        config = deep_merge(config, load_yaml(path))
    for override in overrides:
        apply_override(config, override)
    return config


def config_hash(config: Mapping[str, Any]) -> str:
    """SHA-256 of the config's canonical JSON form; key order does not change it."""
    canonical = json.dumps(config, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def save_config(config: Mapping[str, Any], path: str | Path) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        yaml.safe_dump(dict(config), f, sort_keys=False, allow_unicode=True)


def add_config_args(parser: argparse.ArgumentParser, default_config: str | None = None) -> argparse.ArgumentParser:
    """Add the standard --config / --seed / --set options to an experiment's argument parser."""
    parser.add_argument(
        "--config",
        default=default_config,
        help="experiment config merged over config.yaml, relative to the project root"
        + (f" (default: {default_config})" if default_config else ""),
    )
    parser.add_argument("--seed", type=int, help="shortcut for --set reproducibility.seed=N")
    parser.add_argument(
        "--set",
        dest="overrides",
        action="append",
        default=[],
        metavar="KEY=VALUE",
        help="override one config value, e.g. --set reproducibility.device=cpu (repeatable)",
    )
    return parser


def config_from_args(args: argparse.Namespace) -> dict[str, Any]:
    overrides = list(args.overrides)
    if args.seed is not None:
        overrides.append(f"reproducibility.seed={args.seed}")
    return load_config(args.config, overrides)
