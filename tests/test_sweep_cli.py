"""Testes do CLI totem-sweep."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.ml_helpers import write_dataset_on_disk
from totem_aju.cli.sweep import build_parser, main


def _run(data_root: Path, output: Path, *extra: str) -> int:
    return main(
        [
            "--data-root",
            str(data_root),
            "--output-dir",
            str(output),
            "--seed",
            "0",
            "--no-plots",
            *extra,
        ]
    )


class TestSweepCli:
    def test_prog_name(self) -> None:
        assert build_parser().prog == "totem-sweep"

    def test_parses_lists(self) -> None:
        args = build_parser().parse_args(
            ["--knn-k", "1, 3,5", "--models", "knn,kmeans"]
        )
        assert args.knn_k == (1, 3, 5)
        assert args.models == ("knn", "kmeans")

    @pytest.mark.parametrize(
        "argv", [["--knn-k", "1,a"], ["--knn-k", ","], ["--models", "svm"]]
    )
    def test_rejects_bad_lists(self, argv: list[str]) -> None:
        with pytest.raises(SystemExit):
            build_parser().parse_args(argv)

    def test_happy_path_with_signers_file(self, tmp_path: Path) -> None:
        data_root = write_dataset_on_disk(tmp_path / "data", reps=3)
        (data_root / "signers.csv").write_text(
            "signer_id,luz\nalice,boa\nbruno,fraca\n", encoding="utf-8"
        )
        output = tmp_path / "models"
        code = _run(
            data_root,
            output,
            "--models",
            "knn,random_forest",
            "--knn-k",
            "1,3",
            "--rf-trees",
            "5",
        )
        assert code == 0
        (sweep_dir,) = (output / "sweeps").iterdir()
        assert {p.name for p in sweep_dir.iterdir()} >= {
            "summary.md",
            "summary.json",
            "knn_k1",
            "knn_k3",
            "random_forest_arvores5",
        }
        assert "**luz**" in (sweep_dir / "summary.md").read_text(encoding="utf-8")

    def test_empty_dataset_returns_1(self, tmp_path: Path) -> None:
        assert _run(tmp_path, tmp_path / "out", "--models", "knn") == 1

    def test_invalid_hyperparameter_returns_2(self, tmp_path: Path) -> None:
        assert _run(tmp_path, tmp_path / "out", "--knn-k", "0") == 2

    def test_knn_too_large_returns_1(self, tmp_path: Path) -> None:
        data_root = write_dataset_on_disk(tmp_path / "data", reps=2)
        code = _run(data_root, tmp_path / "out", "--models", "knn", "--knn-k", "99")
        assert code == 1

    def test_bad_signers_file_returns_1(self, tmp_path: Path) -> None:
        data_root = write_dataset_on_disk(tmp_path / "data")
        (data_root / "signers.csv").write_text("nome\nalice\n", encoding="utf-8")
        assert _run(data_root, tmp_path / "out", "--models", "knn") == 1
