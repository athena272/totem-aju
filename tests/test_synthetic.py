"""Testes do gerador do dataset sintetico de desenvolvimento."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from totem_aju.data.synthetic import (
    DEFAULT_SIGNERS,
    generate_dataset,
    write_signers_csv,
)
from totem_aju.ml.dataset import EXPECTED_SAMPLE_SHAPE, load_dataset
from totem_aju.ml.signers import load_signer_attributes
from totem_aju.vocabulary import all_signs


class TestGenerateDataset:
    def test_loads_with_the_real_loader(self, tmp_path: Path) -> None:
        total = generate_dataset(tmp_path, repetitions=1, seed=0)
        dataset = load_dataset(tmp_path)
        assert total == dataset.n_samples == len(all_signs()) * len(DEFAULT_SIGNERS)
        assert dataset.signers == frozenset(s.signer_id for s in DEFAULT_SIGNERS)
        assert dataset.samples[0].sequence.shape == EXPECTED_SAMPLE_SHAPE

    def test_is_reproducible(self, tmp_path: Path) -> None:
        generate_dataset(tmp_path / "a", repetitions=1, seed=7)
        generate_dataset(tmp_path / "b", repetitions=1, seed=7)
        first = load_dataset(tmp_path / "a").samples[0].sequence
        second = load_dataset(tmp_path / "b").samples[0].sequence
        assert np.array_equal(first, second)

    def test_refuses_to_mix_with_existing_manifest(self, tmp_path: Path) -> None:
        generate_dataset(tmp_path, repetitions=1)
        with pytest.raises(FileExistsError):
            generate_dataset(tmp_path, repetitions=1)

    def test_rejects_zero_repetitions(self, tmp_path: Path) -> None:
        with pytest.raises(ValueError, match="repetitions"):
            generate_dataset(tmp_path, repetitions=0)


def test_signers_csv_roundtrip(tmp_path: Path) -> None:
    path = write_signers_csv(tmp_path / "signers.csv")
    attributes = load_signer_attributes(path)
    assert attributes["diego"]["iluminacao"] == "fraca"
    assert set(attributes) == {s.signer_id for s in DEFAULT_SIGNERS}
