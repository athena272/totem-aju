"""CLI da varredura de hiperparametros (K-NN, Random Forest, K-Means).

Responsabilidade unica: conversar com o operador. A grade, o LOSO e o
relatorio vivem em :mod:`totem_aju.ml.experiments`.

Uso:
    totem-sweep
    totem-sweep --knn-k 1,3,5,9 --rf-trees 10,100,300 --kmeans-k 26,52
    totem-sweep --models knn,random_forest --features flatten
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from totem_aju.config import (
    DEFAULT_DATA_ROOT,
    DEFAULT_MODELS_ROOT,
    DEFAULT_SWEEP_KMEANS_CLUSTERS,
    DEFAULT_SWEEP_KNN_NEIGHBORS,
    DEFAULT_SWEEP_RF_TREES,
    DEFAULT_TRAIN_SEED,
    FEATURE_MEAN,
    FEATURE_MODES,
    MODEL_KMEANS,
    MODEL_KNN,
    MODEL_RANDOM_FOREST,
    SIGNERS_FILENAME,
)
from totem_aju.errors import TotemAjuError
from totem_aju.ml.experiments import build_grid, run_sweep
from totem_aju.ml.models import KNOWN_MODELS
from totem_aju.ml.signers import load_signer_attributes


def _int_list(text: str) -> tuple[int, ...]:
    """Converte ``"1,3,5"`` em ``(1, 3, 5)``."""
    try:
        values = tuple(int(part) for part in text.split(",") if part.strip())
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"lista invalida '{text}': use inteiros separados por virgula, ex. 1,3,5"
        ) from exc
    if not values:
        raise argparse.ArgumentTypeError("a lista nao pode ser vazia")
    return values


def _model_list(text: str) -> tuple[str, ...]:
    names = tuple(part.strip() for part in text.split(",") if part.strip())
    unknown = [name for name in names if name not in KNOWN_MODELS]
    if unknown or not names:
        raise argparse.ArgumentTypeError(
            f"modelos invalidos {unknown}; use uma lista de {KNOWN_MODELS}"
        )
    return names


def _csv(values: tuple[int, ...]) -> str:
    return ",".join(str(v) for v in values)


def build_parser() -> argparse.ArgumentParser:
    """Monta o parser de argumentos."""
    parser = argparse.ArgumentParser(
        prog="totem-sweep",
        description=(
            "Compara hiperparametros do K-NN (K), do Random Forest (arvores) e "
            "do K-Means (clusters) com leave-one-signer-out e gera um relatorio "
            "com tabela, matrizes de confusao e desempenho por sinalizador."
        ),
    )
    parser.add_argument(
        "--data-root",
        type=Path,
        default=DEFAULT_DATA_ROOT,
        help=f"Diretorio raiz do dataset (padrao: {DEFAULT_DATA_ROOT}).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_MODELS_ROOT,
        help=(
            "Raiz dos artefatos; o relatorio vai para <output-dir>/sweeps/ "
            f"(padrao: {DEFAULT_MODELS_ROOT})."
        ),
    )
    parser.add_argument(
        "--models",
        type=_model_list,
        default=KNOWN_MODELS,
        help=f"Modelos a comparar, separados por virgula (padrao: {_csv_names()}).",
    )
    parser.add_argument(
        "--knn-k",
        type=_int_list,
        default=DEFAULT_SWEEP_KNN_NEIGHBORS,
        help=f"Valores de K do K-NN (padrao: {_csv(DEFAULT_SWEEP_KNN_NEIGHBORS)}).",
    )
    parser.add_argument(
        "--rf-trees",
        type=_int_list,
        default=DEFAULT_SWEEP_RF_TREES,
        help=(
            "Numeros de arvores do Random Forest "
            f"(padrao: {_csv(DEFAULT_SWEEP_RF_TREES)})."
        ),
    )
    parser.add_argument(
        "--kmeans-k",
        type=_int_list,
        default=DEFAULT_SWEEP_KMEANS_CLUSTERS,
        help=(
            "Numeros de clusters do K-Means "
            f"(padrao: {_csv(DEFAULT_SWEEP_KMEANS_CLUSTERS)})."
        ),
    )
    parser.add_argument(
        "--features",
        choices=FEATURE_MODES,
        default=FEATURE_MEAN,
        help=f"Extracao de features (padrao: {FEATURE_MEAN}).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=DEFAULT_TRAIN_SEED,
        help=f"Semente para reproducibilidade (padrao: {DEFAULT_TRAIN_SEED}).",
    )
    parser.add_argument(
        "--signers-file",
        type=Path,
        default=None,
        help=(
            "CSV com atributos dos sinalizadores para a analise de vies "
            f"(padrao: <data-root>/{SIGNERS_FILENAME}, se existir)."
        ),
    )
    parser.add_argument(
        "--no-plots",
        action="store_true",
        help="Nao gera as figuras PNG (so JSON e summary.md).",
    )
    return parser


def _csv_names() -> str:
    return ",".join(KNOWN_MODELS)


def main(argv: list[str] | None = None) -> int:
    """Ponto de entrada. Devolve o codigo de saida do processo."""
    args = build_parser().parse_args(argv)

    if args.seed < 0:
        print("Erro: --seed deve ser nao negativo.", file=sys.stderr)
        return 2

    try:
        configs = build_grid(
            knn_neighbors=args.knn_k if MODEL_KNN in args.models else (),
            rf_trees=args.rf_trees if MODEL_RANDOM_FOREST in args.models else (),
            kmeans_clusters=args.kmeans_k if MODEL_KMEANS in args.models else (),
        )
    except ValueError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 2

    signers_file = args.signers_file or args.data_root / SIGNERS_FILENAME
    try:
        attributes = load_signer_attributes(signers_file)
        if attributes:
            print(f"Atributos de {len(attributes)} sinalizador(es) em {signers_file}.")
        result = run_sweep(
            configs=configs,
            data_root=args.data_root,
            features=args.features,
            seed=args.seed,
            output_dir=args.output_dir,
            signer_attributes=attributes,
            plots=not args.no_plots,
            progress=print,
        )
    except TotemAjuError as exc:
        print(f"\nErro: {exc}", file=sys.stderr)
        return 1
    except FileNotFoundError as exc:
        print(f"\nErro: arquivo nao encontrado: {exc}", file=sys.stderr)
        return 1
    except ValueError as exc:
        # Ex.: K do K-NN maior que as amostras de treino de um fold.
        print(f"\nErro: {exc}", file=sys.stderr)
        return 1

    print(f"\nPronto: {len(result.runs)} configuracoes em {result.output_dir}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
