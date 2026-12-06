"""Dataset sintetico de desenvolvimento, para testar treino e experimentos.

**Nao e Libras.** Os vetores imitam so o formato do que a coleta grava
(``(32, 225)`` por amostra, maos normalizadas, pose), para que a equipe possa
rodar ``totem-train`` e ``totem-sweep`` sem ter gravado nada. Numeros obtidos
aqui validam o *metodo* (LOSO, metricas, relatorios), nunca o reconhecimento.

O gerador inclui de proposito as dificuldades que aparecem em dados reais:

- **sinais parecidos**: pares do vocabulario compartilham a maior parte do
  prototipo (ex.: ``praia``/``orla``), para a matriz de confusao ter estrutura;
- **estilo de cada pessoa**: deslocamento, amplitude e velocidade proprios;
- **condicoes de gravacao**: ruido e quadros sem mao detectada variam por
  sinalizador, o que gera diferenca de desempenho entre pessoas (vies).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from totem_aju.config import MANIFEST_FILENAME, SAMPLES_DIRNAME, SEQUENCE_LENGTH
from totem_aju.data.manifest import SampleManifest, SampleRecord
from totem_aju.vision.schema import FRAME_VECTOR_SIZE
from totem_aju.vocabulary import all_signs

#: Pares de sinais que dividem a maior parte do prototipo.
SIMILAR_SIGNS: tuple[tuple[str, str], ...] = (
    ("praia", "orla"),
    ("onde", "como_chegar"),
    ("comer", "agua"),
    ("onibus", "taxi"),
    ("museu", "igreja"),
    ("sim", "obrigado"),
)

#: Fracao do prototipo herdada do sinal parecido.
SIMILARITY = 0.85

#: Maos ocupam os primeiros 126 valores (2 x 21 x 3); a pose, o resto.
_HANDS_SIZE = 2 * 21 * 3


@dataclass(frozen=True, slots=True)
class SyntheticSigner:
    """Estilo e condicao de gravacao de um sinalizador ficticio.

    Attributes:
        signer_id: identificador gravado no manifest.
        noise: desvio do ruido por quadro (iluminacao, camera).
        dropout: fracao de quadros sem mao detectada (enquadramento).
        attributes: atributos ficticios para o ``signers.csv`` de exemplo.
    """

    signer_id: str
    noise: float
    dropout: float
    attributes: dict[str, str]


#: Os quatro sinalizadores do dataset de desenvolvimento do Check-in 3.
#: ``diego`` grava em condicao pior, para a analise de vies ter o que mostrar.
DEFAULT_SIGNERS: tuple[SyntheticSigner, ...] = (
    SyntheticSigner(
        "alice", 0.35, 0.02, {"mao_dominante": "direita", "iluminacao": "boa"}
    ),
    SyntheticSigner(
        "bruno", 0.40, 0.05, {"mao_dominante": "direita", "iluminacao": "boa"}
    ),
    SyntheticSigner(
        "carla", 0.40, 0.05, {"mao_dominante": "esquerda", "iluminacao": "boa"}
    ),
    SyntheticSigner(
        "diego", 0.70, 0.20, {"mao_dominante": "direita", "iluminacao": "fraca"}
    ),
)


def _prototypes(
    signs: list[str], rng: np.random.Generator
) -> dict[str, tuple[NDArray[np.float64], NDArray[np.float64]]]:
    """Para cada sinal: configuracao de mao (vetor) e direcao do movimento."""
    shape = {s: rng.normal(0.0, 1.0, FRAME_VECTOR_SIZE) for s in signs}
    motion = {s: rng.normal(0.0, 1.0, FRAME_VECTOR_SIZE) for s in signs}
    for first, second in SIMILAR_SIGNS:
        if first in shape and second in shape:
            shape[second] = SIMILARITY * shape[first] + (1 - SIMILARITY) * shape[second]
            motion[second] = (
                SIMILARITY * motion[first] + (1 - SIMILARITY) * motion[second]
            )
    return {s: (shape[s], motion[s]) for s in signs}


def make_sample(
    shape: NDArray[np.float64],
    motion: NDArray[np.float64],
    *,
    signer_offset: NDArray[np.float64],
    amplitude: float,
    speed: float,
    noise: float,
    dropout: float,
    rng: np.random.Generator,
) -> NDArray[np.float32]:
    """Uma repeticao ``(SEQUENCE_LENGTH, FRAME_VECTOR_SIZE)``.

    O ruido tem duas partes: uma fixa na repeticao inteira (a mao um pouco
    mais aberta, mais alta...), que sobrevive a media temporal, e uma por
    quadro (tremor, ruido do detector).
    """
    t = np.linspace(0.0, 1.0, SEQUENCE_LENGTH)
    phase = np.sin(np.pi * np.clip(t * speed, 0.0, 1.0))  # repouso -> sinal -> repouso
    sequence = (
        shape[None, :]
        + amplitude * phase[:, None] * motion[None, :]
        + signer_offset[None, :]
        + rng.normal(0.0, noise, FRAME_VECTOR_SIZE)[None, :]
        + rng.normal(0.0, noise, (SEQUENCE_LENGTH, FRAME_VECTOR_SIZE))
    )
    missing = rng.random(SEQUENCE_LENGTH) < dropout
    sequence[missing, :_HANDS_SIZE] = 0.0  # mao nao detectada vira zero
    return sequence.astype(np.float32)


def generate_dataset(
    root: Path,
    *,
    signers: tuple[SyntheticSigner, ...] = DEFAULT_SIGNERS,
    repetitions: int = 8,
    seed: int = 42,
) -> int:
    """Grava o dataset em ``root`` (manifest + ``.npy``) e devolve o total.

    Raises:
        FileExistsError: se ``root`` ja tiver um manifest, para nunca misturar
            amostras sinteticas com outras.
        ValueError: se ``repetitions`` for menor que 1.
    """
    if repetitions < 1:
        raise ValueError("'repetitions' deve ser pelo menos 1.")
    manifest_path = root / MANIFEST_FILENAME
    if manifest_path.exists():
        raise FileExistsError(
            f"'{manifest_path}' ja existe. Use outro diretorio ou apague-o antes."
        )

    rng = np.random.default_rng(seed)
    signs = all_signs()
    prototypes = _prototypes(signs, rng)
    manifest = SampleManifest(manifest_path)
    total = 0
    for signer in signers:
        offset = rng.normal(0.0, 0.35, FRAME_VECTOR_SIZE)
        base_amplitude = rng.uniform(0.8, 1.2)
        base_speed = rng.uniform(0.9, 1.1)
        for sign in signs:
            sign_dir = root / SAMPLES_DIRNAME / sign
            sign_dir.mkdir(parents=True, exist_ok=True)
            shape, motion = prototypes[sign]
            for index in range(1, repetitions + 1):
                sample = make_sample(
                    shape,
                    motion,
                    signer_offset=offset,
                    amplitude=base_amplitude * rng.uniform(0.9, 1.1),
                    speed=base_speed * rng.uniform(0.9, 1.1),
                    noise=signer.noise,
                    dropout=signer.dropout,
                    rng=rng,
                )
                relative = (
                    f"{SAMPLES_DIRNAME}/{sign}/{signer.signer_id}_{index:04d}.npy"
                )
                np.save(root / relative, sample)
                detected = float((sample[:, :_HANDS_SIZE] != 0).any(axis=1).mean())
                manifest.append(
                    SampleRecord.create(
                        sign=sign,
                        signer_id=signer.signer_id,
                        relative_path=relative,
                        n_frames=SEQUENCE_LENGTH,
                        detection_ratio=detected,
                    )
                )
                total += 1
    return total


def write_signers_csv(
    path: Path, signers: tuple[SyntheticSigner, ...] = DEFAULT_SIGNERS
) -> Path:
    """Grava o ``signers.csv`` de exemplo com os atributos ficticios."""
    columns: dict[str, None] = {}
    for signer in signers:
        for name in signer.attributes:
            columns.setdefault(name, None)
    lines = [",".join(["signer_id", *columns])]
    for signer in signers:
        values = [signer.attributes.get(name, "") for name in columns]
        lines.append(",".join([signer.signer_id, *values]))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path
