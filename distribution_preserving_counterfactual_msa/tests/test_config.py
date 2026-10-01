import pytest

from common.config import apply_override, config_hash, deep_merge, load_config, load_yaml, save_config


def test_deep_merge_overrides_nested_values_without_mutating_inputs():
    base = {"a": {"b": 1, "c": 2}, "d": 3}
    merged = deep_merge(base, {"a": {"b": 10}})
    assert merged == {"a": {"b": 10, "c": 2}, "d": 3}
    assert base == {"a": {"b": 1, "c": 2}, "d": 3}


def test_override_parses_values_as_yaml():
    config = {"r": {"seed": 0, "device": "auto", "flag": False, "seeds": []}}
    for override in ("r.seed=7", "r.device=cpu", "r.flag=true", "r.seeds=[1, 2]"):
        apply_override(config, override)
    assert config == {"r": {"seed": 7, "device": "cpu", "flag": True, "seeds": [1, 2]}}


@pytest.mark.parametrize("override", ["r.sed=1", "x.seed=1", "r.seed.deeper=1"])
def test_override_rejects_unknown_keys(override):
    with pytest.raises(KeyError):
        apply_override({"r": {"seed": 0}}, override)


def test_override_needs_an_equals_sign():
    with pytest.raises(ValueError):
        apply_override({"r": {"seed": 0}}, "r.seed")


def test_hash_ignores_key_order():
    assert config_hash({"a": 1, "b": {"c": 2, "d": 3}}) == config_hash({"b": {"d": 3, "c": 2}, "a": 1})
    assert config_hash({"a": 1}) != config_hash({"a": 2})


def test_base_config_encodes_the_statistics_plan():
    config = load_config()
    assert config["statistics"]["bootstrap_resamples"] >= 1000
    assert config["statistics"]["min_seeds"] >= 5
    assert len(set(config["reproducibility"]["seeds"])) >= config["statistics"]["min_seeds"]
    assert config["reproducibility"]["deterministic"] is True


def test_experiment_config_and_overrides_layer_over_base():
    config = load_config("configs/p00_smoke_test.yaml", ["reproducibility.seed=3", "smoke_test.epochs=2"])
    assert config["reproducibility"]["seed"] == 3
    assert config["smoke_test"]["epochs"] == 2
    assert config["project"]["name"] == "distribution_preserving_counterfactual_msa"


def test_saved_config_round_trips(tmp_path):
    config = load_config("configs/p00_smoke_test.yaml")
    save_config(config, tmp_path / "config.yaml")
    assert config_hash(load_yaml(tmp_path / "config.yaml")) == config_hash(config)
