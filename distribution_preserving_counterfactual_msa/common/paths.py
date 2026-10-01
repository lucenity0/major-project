"""Project layout.

The directory list is fixed by protocol Prompt 0. Outputs of prompt NN go in
results/pNN_<slug>/, figures/pNN_<slug>/ and logs/pNN_<slug>/ (slug from prompts/manifest.json).
"""
from __future__ import annotations

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PROJECT_ROOT.parent
BASE_CONFIG = PROJECT_ROOT / "config.yaml"
ENVIRONMENT_FILE = PROJECT_ROOT / "ENVIRONMENT.md"

# Protocol Prompt 0, in the order the protocol lists them.
REQUIRED_DIRS = (
    "data/raw",
    "data/processed",
    "data/splits",
    "features/text",
    "features/audio",
    "features/visual",
    "models",
    "interventions",
    "corruption",
    "experiments",
    "analysis",
    "configs",
    "results",
    "figures",
    "logs",
)

OUTPUT_KINDS = ("results", "figures", "logs")


def prompt_tag(prompt: str, slug: str) -> str:
    """('P05', 'text_baseline') -> 'p05_text_baseline'."""
    key = prompt.strip().upper()
    if len(key) != 3 or key[0] != "P" or not key[1:].isdigit():
        raise ValueError(f"prompt must look like 'P05', got {prompt!r}")
    if not slug:
        raise ValueError("slug must not be empty")
    return f"{key.lower()}_{slug}"


def output_dir(kind: str, prompt: str, slug: str, *, root: Path | None = None, create: bool = True) -> Path:
    """The results/, figures/ or logs/ folder of one prompt, e.g. results/p05_text_baseline/.

    `root` replaces the project root (tests use a temporary directory).
    """
    if kind not in OUTPUT_KINDS:
        raise ValueError(f"kind must be one of {OUTPUT_KINDS}, got {kind!r}")
    path = (root or PROJECT_ROOT) / kind / prompt_tag(prompt, slug)
    if create:
        path.mkdir(parents=True, exist_ok=True)
    return path
