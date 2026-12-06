"""Testes dos atributos de sinalizadores usados na analise de vies."""

from __future__ import annotations

from pathlib import Path

import pytest

from totem_aju.errors import InvalidSignersFileError
from totem_aju.ml.signers import (
    NOT_INFORMED,
    attribute_names,
    group_by_attribute,
    load_signer_attributes,
)


class TestLoadSignerAttributes:
    def test_missing_file_means_no_attributes(self, tmp_path: Path) -> None:
        assert load_signer_attributes(tmp_path / "signers.csv") == {}

    def test_reads_and_strips(self, tmp_path: Path) -> None:
        path = tmp_path / "signers.csv"
        # BOM do Excel e espacos sao comuns quando a equipe edita a planilha.
        path.write_text(
            "﻿signer_id, mao_dominante\nana , esquerda\n,ignorado\n",
            encoding="utf-8",
        )
        assert load_signer_attributes(path) == {"ana": {"mao_dominante": "esquerda"}}

    def test_requires_signer_id_column(self, tmp_path: Path) -> None:
        path = tmp_path / "signers.csv"
        path.write_text("nome,mao\nana,esquerda\n", encoding="utf-8")
        with pytest.raises(InvalidSignersFileError, match="signer_id"):
            load_signer_attributes(path)


class TestGroupByAttribute:
    def test_groups_and_fills_missing(self) -> None:
        attributes = {
            "ana": {"luz": "boa"},
            "bia": {"luz": "boa"},
            "caio": {"luz": "fraca"},
        }
        accuracy = {"ana": 1.0, "bia": 0.8, "caio": 0.5, "davi": 0.7}
        groups = group_by_attribute(accuracy, attributes, "luz")
        by_value = {group.value: group for group in groups}
        assert by_value["boa"].signers == ("ana", "bia")
        assert by_value["boa"].accuracy_mean == pytest.approx(0.9)
        assert by_value["fraca"].accuracy_mean == pytest.approx(0.5)
        assert by_value[NOT_INFORMED].signers == ("davi",)

    def test_attribute_names_in_first_seen_order(self) -> None:
        attributes = {"a": {"x": "1", "y": "2"}, "b": {"z": "3"}}
        assert attribute_names(attributes) == ("x", "y", "z")
