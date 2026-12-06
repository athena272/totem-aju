"""Testes da varredura de hiperparametros (totem_aju.ml.experiments)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.ml_helpers import make_separable_dataset
from totem_aju.config import MODEL_KMEANS, MODEL_KNN, MODEL_RANDOM_FOREST
from totem_aju.ml.experiments import (
    ExperimentConfig,
    best_run_per_model,
    build_grid,
    run_sweep,
    top_confusions,
)
from totem_aju.ml.models import ModelParams


class TestBuildGrid:
    def test_order_and_slugs(self) -> None:
        grid = build_grid(knn_neighbors=(1, 3), rf_trees=(10,), kmeans_clusters=(4,))
        assert [c.slug for c in grid] == [
            "knn_k1",
            "knn_k3",
            "random_forest_arvores10",
            "kmeans_clusters4",
        ]
        assert grid[0].title == "K-NN, K (vizinhos) = 1"

    def test_auto_clusters(self) -> None:
        (config,) = build_grid(kmeans_clusters=(None,))
        assert config.slug == "kmeans_clustersauto"

    def test_removes_duplicates(self) -> None:
        assert len(build_grid(knn_neighbors=(3, 3, 5))) == 2

    def test_empty_grid_is_an_error(self) -> None:
        with pytest.raises(ValueError, match="vazia"):
            build_grid()

    def test_invalid_value_is_an_error(self) -> None:
        with pytest.raises(ValueError, match="K-NN"):
            build_grid(knn_neighbors=(0,))


class TestTopConfusions:
    def test_ignores_diagonal_and_sorts(self) -> None:
        confusion = [[5, 2, 0], [0, 4, 3], [1, 0, 6]]
        assert top_confusions(confusion, ("a", "b", "c"), n=2) == [
            ("b", "c", 3),
            ("a", "b", 2),
        ]

    def test_perfect_matrix_has_no_confusions(self) -> None:
        assert top_confusions([[3, 0], [0, 3]], ("a", "b")) == []


class TestRunSweep:
    def test_writes_reports_and_ranks(self, tmp_path: Path) -> None:
        dataset = make_separable_dataset()
        configs = build_grid(knn_neighbors=(1, 3), rf_trees=(5,), kmeans_clusters=(3,))
        messages: list[str] = []
        result = run_sweep(
            configs=configs,
            dataset=dataset,
            seed=0,
            output_dir=tmp_path,
            signer_attributes={"alice": {"luz": "boa"}, "bruno": {"luz": "fraca"}},
            plots=False,
            progress=messages.append,
        )

        assert len(result.runs) == 4
        assert result.output_dir.parent == tmp_path / "sweeps"
        for run in result.runs:
            # 3 sinalizadores -> 3 folds, e o dataset e separavel.
            assert set(run.per_signer_accuracy) == {"alice", "bruno", "carla"}
            assert run.evaluation.aggregate["accuracy_mean"] > 0.8
            assert (
                result.output_dir / run.config.slug / "confusion_matrix.json"
            ).exists()

        payload = json.loads((result.output_dir / "summary.json").read_text("utf-8"))
        assert [r["slug"] for r in payload["runs"]] == [c.slug for c in configs]
        assert payload["runs"][0]["hyperparameters"] == {"n_neighbors": 1}

        report = (result.output_dir / "summary.md").read_text(encoding="utf-8")
        assert "## Comparacao" in report
        assert "## Desempenho por sinalizador (vies)" in report
        assert "**luz**" in report
        assert "nao informado" in report  # carla nao esta no CSV
        assert "Nota sobre o K-Means" in report
        assert result.figures == ()
        assert any("[4/4]" in message for message in messages)

        best = best_run_per_model(result.runs)
        assert set(best) == {MODEL_KNN, MODEL_RANDOM_FOREST, MODEL_KMEANS}

    def test_knn_larger_than_training_set_fails_clearly(self, tmp_path: Path) -> None:
        configs = (ExperimentConfig(MODEL_KNN, ModelParams(n_neighbors=500)),)
        with pytest.raises(ValueError):
            run_sweep(
                configs=configs,
                dataset=make_separable_dataset(),
                output_dir=tmp_path,
                plots=False,
            )


class TestFigures:
    def test_pngs_are_written_when_matplotlib_exists(self, tmp_path: Path) -> None:
        pytest.importorskip("matplotlib")
        result = run_sweep(
            configs=build_grid(knn_neighbors=(1,), rf_trees=(5,)),
            dataset=make_separable_dataset(),
            seed=0,
            output_dir=tmp_path,
        )
        names = {path.name for path in result.figures}
        assert names == {
            "comparacao.png",
            "matrizes_melhores.png",
            "vies_por_sinalizador.png",
        }
        assert (result.output_dir / "knn_k1" / "confusion_matrix.png").exists()
        report = (result.output_dir / "summary.md").read_text(encoding="utf-8")
        assert "![Accuracy por hiperparametro](comparacao.png)" in report
