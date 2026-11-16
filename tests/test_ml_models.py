"""Testes das factories de modelos e do K-Means como classificador."""

from __future__ import annotations

import numpy as np
import pytest

from totem_aju.config import MODEL_ALL, MODEL_KMEANS, MODEL_KNN, MODEL_RANDOM_FOREST
from totem_aju.ml.kmeans import KMeansMajorityClassifier
from totem_aju.ml.models import (
    BASELINE_MODELS,
    ModelParams,
    build_model,
    resolve_model_names,
)


def _blobs() -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(0)
    centers = np.array([[0.0, 0.0], [10.0, 0.0], [0.0, 10.0]])
    x = np.concatenate([c + rng.normal(0, 0.5, (20, 2)) for c in centers])
    y = np.repeat([4, 7, 9], 20)  # rotulos nao contiguos, como no vocabulario
    return x, y


class TestModelParams:
    def test_defaults_match_baseline(self) -> None:
        params = ModelParams()
        assert params.for_model(MODEL_KNN) == {"n_neighbors": 5}
        assert params.for_model(MODEL_RANDOM_FOREST) == {"n_estimators": 200}
        assert params.for_model(MODEL_KMEANS) == {"n_clusters": None}

    @pytest.mark.parametrize(
        ("field", "message"),
        [
            ("n_neighbors", "K-NN"),
            ("n_estimators", "arvore"),
            ("n_clusters", "K-Means"),
        ],
    )
    def test_rejects_values_below_one(self, field: str, message: str) -> None:
        with pytest.raises(ValueError, match=message):
            ModelParams(**{field: 0})


class TestBuildModel:
    def test_hyperparameters_reach_the_estimator(self) -> None:
        params = ModelParams(n_neighbors=3, n_estimators=7, n_clusters=4)
        assert build_model(MODEL_KNN, params=params)["clf"].n_neighbors == 3
        assert build_model(MODEL_RANDOM_FOREST, params=params)["clf"].n_estimators == 7
        assert build_model(MODEL_KMEANS, params=params)["clf"].n_clusters == 4

    def test_unknown_model(self) -> None:
        with pytest.raises(ValueError, match="desconhecido"):
            build_model("svm")

    def test_all_keeps_the_checkin_baseline(self) -> None:
        assert resolve_model_names(MODEL_ALL) == BASELINE_MODELS
        assert resolve_model_names(MODEL_KMEANS) == (MODEL_KMEANS,)


class TestKMeansMajorityClassifier:
    def test_recovers_well_separated_classes(self) -> None:
        x, y = _blobs()
        clf = KMeansMajorityClassifier(random_state=0).fit(x, y)
        assert set(clf.cluster_labels_) == {4, 7, 9}
        assert (clf.predict(x) == y).mean() == 1.0

    def test_more_clusters_than_classes(self) -> None:
        x, y = _blobs()
        clf = KMeansMajorityClassifier(n_clusters=9, random_state=0).fit(x, y)
        assert len(clf.cluster_labels_) == 9
        assert set(clf.predict(x)) <= {4, 7, 9}

    def test_clusters_capped_by_sample_count(self) -> None:
        x, y = _blobs()
        clf = KMeansMajorityClassifier(n_clusters=500, random_state=0).fit(x[:5], y[:5])
        assert clf.kmeans_.n_clusters == 5

    def test_works_inside_the_pipeline(self) -> None:
        x, y = _blobs()
        model = build_model(MODEL_KMEANS, seed=0).fit(x, y)
        assert (model.predict(x) == y).mean() == 1.0
