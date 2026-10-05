import json

import numpy as np
import pytest

from common import features as F
from models import frozen

pytestmark = pytest.mark.skipif(not frozen.FROZEN_JSON.is_file(), reason="baseline not frozen yet (run P09)")


def test_primary_model_is_seed_0_and_parameters_are_frozen():
    model = frozen.FrozenBaseline.load()
    assert model.seed == 0
    assert not any(p.requires_grad for p in model.net.parameters())


def test_raw_and_z_paths_agree():
    model = frozen.FrozenBaseline.load()
    raw, z = F.load_pooled("raw"), F.load_pooled("z")
    rows = slice(0, 50)
    a = model.predict_raw({m: raw[m][rows] for m in F.MODALITIES})
    b = model.predict_z({m: z[m][rows] for m in F.MODALITIES})
    assert np.abs(a - b).max() < 1e-5


def test_tampered_record_is_rejected(tmp_path, monkeypatch):
    record = json.loads(frozen.FROZEN_JSON.read_text(encoding="utf-8"))
    record["checkpoints"]["seed0"]["sha256"] = "0" * 64
    fake = tmp_path / "frozen_baseline.json"
    fake.write_text(json.dumps(record), encoding="utf-8")
    monkeypatch.setattr(frozen, "FROZEN_JSON", fake)
    with pytest.raises(frozen.FrozenArtifactError):
        frozen.FrozenBaseline.load()
