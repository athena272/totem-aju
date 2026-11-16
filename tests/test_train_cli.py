"""Testes do CLI totem-train."""

from __future__ import annotations

import json
from pathlib import Path

from tests.ml_helpers import write_dataset_on_disk
from totem_aju.cli.train import build_parser, main


class TestTrainCli:
    def test_help_exits_zero(self) -> None:
        parser = build_parser()
        assert parser.prog == "totem-train"

    def test_empty_dataset_returns_1(self, tmp_path: Path) -> None:
        code = main(
            [
                "--data-root",
                str(tmp_path),
                "--output-dir",
                str(tmp_path / "out"),
                "--model",
                "knn",
            ]
        )
        assert code == 1

    def test_negative_seed_returns_2(self, tmp_path: Path) -> None:
        code = main(
            [
                "--data-root",
                str(tmp_path),
                "--seed",
                "-1",
            ]
        )
        assert code == 2

    def test_happy_path_writes_artifacts(self, tmp_path: Path) -> None:
        data_root = write_dataset_on_disk(tmp_path / "data")
        output = tmp_path / "models"
        code = main(
            [
                "--data-root",
                str(data_root),
                "--output-dir",
                str(output),
                "--model",
                "random_forest",
                "--features",
                "mean",
                "--seed",
                "0",
            ]
        )
        assert code == 0
        runs = list(output.iterdir())
        assert len(runs) == 1
        assert (runs[0] / "metrics.json").exists()
        assert (runs[0] / "model.joblib").exists()

    def test_hyperparameters_are_recorded(self, tmp_path: Path) -> None:
        data_root = write_dataset_on_disk(tmp_path / "data")
        output = tmp_path / "models"
        code = main(
            [
                "--data-root",
                str(data_root),
                "--output-dir",
                str(output),
                "--model",
                "knn",
                "--knn-k",
                "1",
            ]
        )
        assert code == 0
        (run,) = output.iterdir()
        payload = json.loads((run / "metrics.json").read_text(encoding="utf-8"))
        assert payload["hyperparameters"] == {"n_neighbors": 1}
        assert "n_neighbors=1" in (run / "report.md").read_text(encoding="utf-8")

    def test_kmeans_runs(self, tmp_path: Path) -> None:
        data_root = write_dataset_on_disk(tmp_path / "data")
        code = main(
            [
                "--data-root",
                str(data_root),
                "--output-dir",
                str(tmp_path / "models"),
                "--model",
                "kmeans",
            ]
        )
        assert code == 0

    def test_invalid_hyperparameter_returns_2(self, tmp_path: Path) -> None:
        code = main(["--data-root", str(tmp_path), "--rf-trees", "0"])
        assert code == 2

    def test_knn_too_large_returns_1(self, tmp_path: Path) -> None:
        data_root = write_dataset_on_disk(tmp_path / "data")
        code = main(
            [
                "--data-root",
                str(data_root),
                "--output-dir",
                str(tmp_path / "models"),
                "--model",
                "knn",
                "--knn-k",
                "99",
            ]
        )
        assert code == 1
