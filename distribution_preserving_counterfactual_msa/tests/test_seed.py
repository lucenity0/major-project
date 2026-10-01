import random

import numpy as np
import pytest
import torch

from common.seed import derive_seed, numpy_rng, set_seed, torch_generator


def draws():
    return random.random(), float(np.random.rand()), float(torch.rand(1))


def test_same_seed_repeats_every_stream():
    set_seed(5)
    first = draws()
    set_seed(5)
    assert draws() == first


def test_different_seeds_differ():
    set_seed(5)
    first = draws()
    set_seed(6)
    assert all(a != b for a, b in zip(first, draws()))


def test_set_seed_enables_deterministic_kernels():
    record = set_seed(0)
    assert torch.are_deterministic_algorithms_enabled()
    assert torch.backends.cudnn.deterministic and not torch.backends.cudnn.benchmark
    assert record["seed"] == 0 and record["cublas_workspace_config"]


@pytest.mark.parametrize("seed", [-1, 2**32])
def test_set_seed_rejects_out_of_range(seed):
    with pytest.raises(ValueError):
        set_seed(seed)


def test_derive_seed_is_stable_and_separates_streams():
    # Pinned values: these must never change, or every derived random stream in the study changes.
    assert derive_seed(0, "noise", "audio") == 3374675668
    assert derive_seed(0, "noise", "visual") == 2699924978
    assert derive_seed(0, "x") != derive_seed(1, "x")
    assert 0 <= derive_seed(123, "x") < 2**32


def test_explicit_generators_are_reproducible():
    assert numpy_rng(3).random() == numpy_rng(3).random()
    assert torch.equal(torch.rand(4, generator=torch_generator(3)), torch.rand(4, generator=torch_generator(3)))
