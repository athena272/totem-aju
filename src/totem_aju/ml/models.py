"""Factories dos classificadores baseline (scikit-learn)."""

from __future__ import annotations

from dataclasses import dataclass

from sklearn.ensemble import RandomForestClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from totem_aju.config import (
    DEFAULT_KNN_NEIGHBORS,
    DEFAULT_RF_TREES,
    DEFAULT_TRAIN_SEED,
    MODEL_ALL,
    MODEL_KMEANS,
    MODEL_KNN,
    MODEL_RANDOM_FOREST,
)
from totem_aju.ml.kmeans import KMeansMajorityClassifier

#: Modelos expandidos por ``all`` (o baseline do Check-in 3).
BASELINE_MODELS: tuple[str, ...] = (MODEL_KNN, MODEL_RANDOM_FOREST)

#: Todos os modelos individuais aceitos por ``build_model``.
KNOWN_MODELS: tuple[str, ...] = (MODEL_KNN, MODEL_RANDOM_FOREST, MODEL_KMEANS)


@dataclass(frozen=True, slots=True)
class ModelParams:
    """Hiperparametros variados nos experimentos.

    Cada modelo le apenas o seu: ``n_neighbors`` (K do K-NN), ``n_estimators``
    (arvores do Random Forest) e ``n_clusters`` (K do K-Means; ``None`` usa um
    cluster por sinal do treino).
    """

    n_neighbors: int = DEFAULT_KNN_NEIGHBORS
    n_estimators: int = DEFAULT_RF_TREES
    n_clusters: int | None = None

    def __post_init__(self) -> None:
        if self.n_neighbors < 1:
            raise ValueError("O K do K-NN deve ser pelo menos 1.")
        if self.n_estimators < 1:
            raise ValueError("O Random Forest precisa de pelo menos 1 arvore.")
        if self.n_clusters is not None and self.n_clusters < 1:
            raise ValueError("O K-Means precisa de pelo menos 1 cluster.")

    def for_model(self, name: str) -> dict[str, int | None]:
        """Os hiperparametros que de fato afetam ``name``."""
        if name == MODEL_KNN:
            return {"n_neighbors": self.n_neighbors}
        if name == MODEL_RANDOM_FOREST:
            return {"n_estimators": self.n_estimators}
        if name == MODEL_KMEANS:
            return {"n_clusters": self.n_clusters}
        raise ValueError(_unknown_model_message(name))


def _unknown_model_message(name: str) -> str:
    return f"Modelo desconhecido: '{name}'. Use um de {KNOWN_MODELS}."


def build_model(
    name: str,
    *,
    seed: int = DEFAULT_TRAIN_SEED,
    params: ModelParams | None = None,
) -> Pipeline:
    """Constroi um ``Pipeline`` sklearn padronizado.

    Raises:
        ValueError: se ``name`` nao for ``knn``, ``random_forest`` nem ``kmeans``.
    """
    chosen = params or ModelParams()
    if name == MODEL_KNN:
        clf = KNeighborsClassifier(n_neighbors=chosen.n_neighbors, weights="distance")
    elif name == MODEL_RANDOM_FOREST:
        clf = RandomForestClassifier(
            n_estimators=chosen.n_estimators,
            random_state=seed,
            n_jobs=1,
            class_weight="balanced_subsample",
        )
    elif name == MODEL_KMEANS:
        clf = KMeansMajorityClassifier(n_clusters=chosen.n_clusters, random_state=seed)
    else:
        raise ValueError(_unknown_model_message(name))
    return Pipeline(steps=[("scaler", StandardScaler()), ("clf", clf)])


def resolve_model_names(choice: str) -> tuple[str, ...]:
    """Expande ``all`` na lista de modelos do baseline."""
    if choice == MODEL_ALL:
        return BASELINE_MODELS
    if choice in KNOWN_MODELS:
        return (choice,)
    raise ValueError(
        f"Modelo desconhecido: '{choice}'. Use um de {(*KNOWN_MODELS, MODEL_ALL)}."
    )
