import numpy as np
import pytest

from common import features as F

pytestmark = pytest.mark.skipif(
    not F.SPEC_JSON.is_file() or not all(F.array_path(m, k).is_file() for m in F.MODALITIES for k in F.KINDS),
    reason="features not built; run python -m experiments.p03_feature_pipeline",
)


def test_shapes_follow_the_spec():
    spec = F.load_spec()
    assert spec["dims"] == {"text": 768, "audio": 33, "visual": 706}
    assert spec["dropped_visual_dims"] == [288, 289, 290]
    z = F.load_pooled("z")
    assert {m: a.shape for m, a in z.items()} == {"text": (2281, 768), "audio": (2281, 33), "visual": (2281, 706)}


def test_manifest_is_sorted_and_matches_rows():
    manifest = F.load_manifest()
    assert list(manifest["id"]) == sorted(manifest["id"])
    assert manifest["split"].value_counts().to_dict() == {"train": 1368, "test": 457, "valid": 456}


def test_normalization_is_train_only():
    manifest = F.load_manifest()
    train = F.usable(manifest, "train")
    assert train.sum() == 1367  # video_0049$_$0008 excluded (issue #3)
    for m, z in F.load_pooled("z").items():
        assert np.abs(z[train].astype(np.float64).mean(axis=0)).max() < 1e-4, m


def test_usable_rows_apply_the_exclusions():
    manifest = F.load_manifest()
    assert [int(F.usable(manifest, s).sum()) for s in ("train", "valid", "test")] == [1367, 455, 457]


def test_tampered_array_is_rejected(tmp_path, monkeypatch):
    path = F.array_path("audio", "raw")
    copy = tmp_path / path.name
    arr = np.load(path)
    arr[0, 0] += 1
    np.save(copy, arr)
    monkeypatch.setattr(F, "array_path", lambda m, k: copy if (m, k) == ("audio", "raw") else path.parent.parent / m / f"ch_sims_{m}_{k}.npy")
    with pytest.raises(F.ChecksumError):
        F.load_pooled("raw")
