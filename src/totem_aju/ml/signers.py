"""Atributos dos sinalizadores para a analise de vies.

O manifest so guarda o identificador de quem sinalizou. Atributos como mao
dominante ou experiencia em Libras ficam num CSV a parte (``data/signers.csv``),
preenchido pela equipe com consentimento de cada pessoa:

    signer_id,mao_dominante,experiencia_libras
    manoel,direita,aprendiz
    breno,esquerda,aprendiz

A unica coluna obrigatoria e ``signer_id``; as demais sao livres. O arquivo fica
em ``data/``, que e ignorada pelo git, porque descreve pessoas reais.
"""

from __future__ import annotations

import csv
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from totem_aju.errors import InvalidSignersFileError

SIGNER_ID_COLUMN = "signer_id"

#: Valor usado quando o sinalizador nao tem o atributo preenchido.
NOT_INFORMED = "nao informado"

SignerAttributes = dict[str, dict[str, str]]


@dataclass(frozen=True, slots=True)
class GroupScore:
    """Accuracy media dos sinalizadores que compartilham um atributo."""

    value: str
    signers: tuple[str, ...]
    accuracy_mean: float


def load_signer_attributes(path: Path) -> SignerAttributes:
    """Le o CSV de atributos. Devolve ``{}`` se o arquivo nao existir.

    Raises:
        InvalidSignersFileError: se faltar a coluna ``signer_id``.
    """
    if not path.exists():
        return {}
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        columns = [name.strip() for name in reader.fieldnames or []]
        if SIGNER_ID_COLUMN not in columns:
            raise InvalidSignersFileError(str(path), SIGNER_ID_COLUMN)
        attributes: SignerAttributes = {}
        for row in reader:
            cleaned = {
                (key or "").strip(): (value or "").strip() for key, value in row.items()
            }
            signer = cleaned.pop(SIGNER_ID_COLUMN, "")
            if signer:
                attributes[signer] = {k: v for k, v in cleaned.items() if k}
    return attributes


def attribute_names(attributes: SignerAttributes) -> tuple[str, ...]:
    """Colunas presentes em pelo menos um sinalizador, em ordem estavel."""
    names: dict[str, None] = {}
    for values in attributes.values():
        for name in values:
            names.setdefault(name, None)
    return tuple(names)


def group_by_attribute(
    per_signer_accuracy: Mapping[str, float],
    attributes: SignerAttributes,
    attribute: str,
) -> tuple[GroupScore, ...]:
    """Agrupa a accuracy por sinalizador segundo o valor de ``attribute``.

    Sinalizadores sem o atributo entram no grupo ``nao informado``. Os grupos
    saem ordenados pelo valor, para o relatorio ser reproduzivel.
    """
    groups: dict[str, list[str]] = {}
    for signer in sorted(per_signer_accuracy):
        value = attributes.get(signer, {}).get(attribute, "") or NOT_INFORMED
        groups.setdefault(value, []).append(signer)
    return tuple(
        GroupScore(
            value=value,
            signers=tuple(signers),
            accuracy_mean=sum(per_signer_accuracy[s] for s in signers) / len(signers),
        )
        for value, signers in sorted(groups.items())
    )
