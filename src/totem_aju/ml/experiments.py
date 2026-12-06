"""Varredura de hiperparametros com leave-one-signer-out.

Roda K-NN (variando K), Random Forest (variando o numero de arvores) e K-Means
(variando o numero de clusters) sobre o mesmo dataset e a mesma divisao por
sinalizador, e grava um relatorio comparativo:

- tabela de accuracy e F1 macro por configuracao;
- desempenho por sinalizador (base da analise de vies) e, se houver
  ``signers.csv``, agrupado por atributo;
- pares de sinais mais confundidos em cada configuracao;
- matriz de confusao de cada configuracao (JSON e, com matplotlib, PNG).

Nao treina modelo final nem grava ``model.joblib``: o objetivo e comparar.
Para gerar o modelo de uma configuracao escolhida, use ``totem-train``.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from totem_aju.config import (
    DEFAULT_MODELS_ROOT,
    DEFAULT_TRAIN_SEED,
    FEATURE_MEAN,
    MODEL_KMEANS,
    MODEL_KNN,
    MODEL_RANDOM_FOREST,
)
from totem_aju.ml.dataset import LoadedDataset, load_dataset
from totem_aju.ml.models import ModelParams, build_model
from totem_aju.ml.signers import (
    SignerAttributes,
    attribute_names,
    group_by_attribute,
)
from totem_aju.ml.train import LosoEvaluation, evaluate_loso

ProgressCallback = Callable[[str], None]

#: Nome legivel de cada modelo e do hiperparametro variado.
MODEL_LABELS: dict[str, str] = {
    MODEL_KNN: "K-NN",
    MODEL_RANDOM_FOREST: "Random Forest",
    MODEL_KMEANS: "K-Means",
}
PARAM_LABELS: dict[str, str] = {
    MODEL_KNN: "K (vizinhos)",
    MODEL_RANDOM_FOREST: "arvores",
    MODEL_KMEANS: "clusters",
}
_SLUG_PREFIX: dict[str, str] = {
    MODEL_KNN: "k",
    MODEL_RANDOM_FOREST: "arvores",
    MODEL_KMEANS: "clusters",
}

#: Quantos pares confundidos listar por configuracao.
TOP_CONFUSIONS = 5


@dataclass(frozen=True, slots=True)
class ExperimentConfig:
    """Um modelo com um valor do hiperparametro variado."""

    model_name: str
    params: ModelParams

    @property
    def param_value(self) -> int | None:
        (value,) = self.params.for_model(self.model_name).values()
        return value

    @property
    def param_text(self) -> str:
        value = self.param_value
        return "auto" if value is None else str(value)

    @property
    def slug(self) -> str:
        """Nome de diretorio, ex.: ``knn_k5``, ``random_forest_arvores200``."""
        return f"{self.model_name}_{_SLUG_PREFIX[self.model_name]}{self.param_text}"

    @property
    def title(self) -> str:
        """Nome para humanos, ex.: ``K-NN, K (vizinhos) = 5``."""
        return (
            f"{MODEL_LABELS[self.model_name]}, "
            f"{PARAM_LABELS[self.model_name]} = {self.param_text}"
        )


def build_grid(
    *,
    knn_neighbors: Iterable[int] = (),
    rf_trees: Iterable[int] = (),
    kmeans_clusters: Iterable[int | None] = (),
) -> tuple[ExperimentConfig, ...]:
    """Monta a grade de configuracoes, na ordem K-NN, Random Forest, K-Means.

    Raises:
        ValueError: se algum valor for invalido (ex.: K menor que 1).
    """
    configs = [
        ExperimentConfig(MODEL_KNN, ModelParams(n_neighbors=k)) for k in knn_neighbors
    ]
    configs += [
        ExperimentConfig(MODEL_RANDOM_FOREST, ModelParams(n_estimators=n))
        for n in rf_trees
    ]
    configs += [
        ExperimentConfig(MODEL_KMEANS, ModelParams(n_clusters=c))
        for c in kmeans_clusters
    ]
    if not configs:
        raise ValueError("A grade de experimentos esta vazia.")
    return tuple(dict.fromkeys(configs))  # remove repetidos, mantendo a ordem


@dataclass(frozen=True, slots=True)
class ExperimentRun:
    """Resultado de uma configuracao."""

    config: ExperimentConfig
    evaluation: LosoEvaluation
    seconds: float

    @property
    def per_signer_accuracy(self) -> dict[str, float]:
        return {
            fold.held_out_signer: fold.scores.accuracy for fold in self.evaluation.folds
        }

    @property
    def worst_signer(self) -> tuple[str, float]:
        return min(self.per_signer_accuracy.items(), key=lambda item: item[1])


@dataclass(frozen=True, slots=True)
class SweepResult:
    """Resultado da varredura inteira."""

    dataset: LoadedDataset
    features: str
    seed: int
    runs: tuple[ExperimentRun, ...]
    output_dir: Path
    signer_attributes: SignerAttributes = field(default_factory=dict)
    figures: tuple[Path, ...] = ()


def top_confusions(
    confusion: list[list[int]],
    label_names: tuple[str, ...],
    n: int = TOP_CONFUSIONS,
) -> list[tuple[str, str, int]]:
    """Pares (verdadeiro, previsto, contagem) fora da diagonal, maiores primeiro."""
    pairs = [
        (label_names[i], label_names[j], count)
        for i, row in enumerate(confusion)
        for j, count in enumerate(row)
        if i != j and count > 0
    ]
    pairs.sort(key=lambda item: (-item[2], item[0], item[1]))
    return pairs[:n]


def best_run_per_model(runs: Iterable[ExperimentRun]) -> dict[str, ExperimentRun]:
    """Melhor configuracao de cada modelo: maior F1 macro, depois accuracy.

    Em empate, fica a de menor custo (a que aparece primeiro na grade, que vai
    do menor para o maior valor quando a grade e informada em ordem).
    """
    best: dict[str, ExperimentRun] = {}
    for run in runs:
        name = run.config.model_name
        key = (
            run.evaluation.aggregate["f1_macro_mean"],
            run.evaluation.aggregate["accuracy_mean"],
        )
        current = best.get(name)
        if current is None or key > (
            current.evaluation.aggregate["f1_macro_mean"],
            current.evaluation.aggregate["accuracy_mean"],
        ):
            best[name] = run
    return best


def _noop_progress(_message: str) -> None:
    return None


def _fmt(aggregate: dict[str, float], metric: str) -> str:
    return f"{aggregate[f'{metric}_mean']:.4f} ± {aggregate[f'{metric}_std']:.4f}"


def _run_payload(run: ExperimentRun) -> dict[str, Any]:
    return {
        "slug": run.config.slug,
        "model": run.config.model_name,
        "hyperparameters": run.config.params.for_model(run.config.model_name),
        "seconds": round(run.seconds, 3),
        "aggregate": run.evaluation.aggregate,
        "folds": [
            {
                "held_out_signer": fold.held_out_signer,
                "n_train": fold.n_train,
                "n_test": fold.n_test,
                **fold.scores.to_dict(),
            }
            for fold in run.evaluation.folds
        ],
        "top_confusions": [
            {"true": t, "predicted": p, "count": c}
            for t, p, c in top_confusions(
                run.evaluation.confusion, run.evaluation.label_names
            )
        ],
    }


def _write_json(result: SweepResult) -> None:
    payload = {
        "features": result.features,
        "seed": result.seed,
        "split": "leave_one_signer_out",
        "n_samples": result.dataset.n_samples,
        "n_signs": len(result.dataset.signs),
        "signers": sorted(result.dataset.signers),
        "runs": [_run_payload(run) for run in result.runs],
    }
    (result.output_dir / "summary.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    for run in result.runs:
        run_dir = result.output_dir / run.config.slug
        run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / "confusion_matrix.json").write_text(
            json.dumps(
                {
                    "labels": list(run.evaluation.label_names),
                    "matrix": run.evaluation.confusion,
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )


def _markdown_matrix(run: ExperimentRun) -> list[str]:
    names = run.evaluation.label_names
    lines = [
        "| | " + " | ".join(names) + " |",
        "| --- | " + " | ".join("---:" for _ in names) + " |",
    ]
    for name, row in zip(names, run.evaluation.confusion, strict=True):
        lines.append(f"| {name} | " + " | ".join(str(v) for v in row) + " |")
    return lines


def _write_report(result: SweepResult) -> None:
    signers = sorted(result.dataset.signers)
    best = best_run_per_model(result.runs)
    figure_names = {path.name for path in result.figures}

    lines = [
        f"# Comparacao de hiperparametros — features `{result.features}`",
        "",
        f"- Amostras: **{result.dataset.n_samples}**",
        f"- Sinais: **{len(result.dataset.signs)}**",
        f"- Sinalizadores: **{len(signers)}** ({', '.join(signers)})",
        f"- Split: leave-one-signer-out ({len(signers)} folds)",
        f"- Seed: `{result.seed}`",
        "",
        "Cada linha e a media ± desvio padrao entre os folds; em cada fold um",
        "sinalizador inteiro fica de fora do treino. O desvio alto indica que o",
        "modelo funciona bem para umas pessoas e mal para outras.",
        "",
        "## Comparacao",
        "",
        "| Modelo | Parametro | Accuracy | F1 macro | Pior sinalizador | Tempo (s) |",
        "| --- | ---: | ---: | ---: | --- | ---: |",
    ]
    for run in result.runs:
        agg = run.evaluation.aggregate
        worst, worst_acc = run.worst_signer
        marker = " **(melhor)**" if best.get(run.config.model_name) is run else ""
        lines.append(
            f"| {MODEL_LABELS[run.config.model_name]}{marker} "
            f"| {PARAM_LABELS[run.config.model_name]} = {run.config.param_text} "
            f"| {_fmt(agg, 'accuracy')} | {_fmt(agg, 'f1_macro')} "
            f"| {worst} ({worst_acc:.4f}) | {run.seconds:.1f} |"
        )
    if "comparacao.png" in figure_names:
        lines += ["", "![Accuracy por hiperparametro](comparacao.png)"]

    lines += [
        "",
        "## Desempenho por sinalizador (vies)",
        "",
        "Accuracy quando cada pessoa fica de fora do treino. A coluna "
        "*Diferenca* e a distancia entre o melhor e o pior sinalizador: quanto "
        "maior, mais o modelo depende de quem esta sinalizando.",
        "",
        "| Configuracao | " + " | ".join(signers) + " | Diferenca |",
        "| --- | " + " | ".join("---:" for _ in signers) + " | ---: |",
    ]
    for run in result.runs:
        per_signer = run.per_signer_accuracy
        values = [per_signer[s] for s in signers]
        cells = " | ".join(f"{v:.4f}" for v in values)
        lines.append(
            f"| {run.config.title} | {cells} | {max(values) - min(values):.4f} |"
        )
    if "vies_por_sinalizador.png" in figure_names:
        lines += ["", "![Accuracy por sinalizador](vies_por_sinalizador.png)"]

    names = attribute_names(result.signer_attributes)
    if names:
        lines += [
            "",
            "### Por atributo do sinalizador",
            "",
            "Media da accuracy dos sinalizadores de cada grupo, na melhor "
            "configuracao de cada modelo. Com poucos sinalizadores por grupo, "
            "isto e descritivo: aponta onde olhar, nao prova diferenca.",
        ]
        for attribute in names:
            lines += [
                "",
                f"**{attribute}**",
                "",
                "| Modelo | Grupo | Sinalizadores | Accuracy media |",
                "| --- | --- | --- | ---: |",
            ]
            for model_name, run in best.items():
                for group in group_by_attribute(
                    run.per_signer_accuracy, result.signer_attributes, attribute
                ):
                    lines.append(
                        f"| {MODEL_LABELS[model_name]} | {group.value} "
                        f"| {', '.join(group.signers)} "
                        f"| {group.accuracy_mean:.4f} |"
                    )

    lines += [
        "",
        "## Pares mais confundidos",
        "",
        "Formato `verdadeiro → previsto (vezes)`, somando todos os folds.",
        "",
        "| Configuracao | Confusoes |",
        "| --- | --- |",
    ]
    for run in result.runs:
        pairs = top_confusions(run.evaluation.confusion, run.evaluation.label_names)
        text = "; ".join(f"{t} → {p} ({c})" for t, p, c in pairs) or "nenhuma"
        lines.append(f"| {run.config.title} | {text} |")

    lines += ["", "## Matrizes de confusao", ""]
    if "matrizes_melhores.png" in figure_names:
        lines += [
            "Melhor configuracao de cada modelo, lado a lado. A cor e a fracao "
            "da linha (recall de cada sinal); o numero e a contagem.",
            "",
            "![Matrizes das melhores configuracoes](matrizes_melhores.png)",
            "",
        ]
    lines.append(
        "Todas as configuracoes tem `confusion_matrix.json` (e `.png`, se o "
        "matplotlib estiver instalado) na propria pasta:"
    )
    lines.append("")
    for run in result.runs:
        image = f"{run.config.slug}/confusion_matrix.png"
        has_png = (result.output_dir / image).exists()
        link = f"[png]({image}) · " if has_png else ""
        lines.append(
            f"- {run.config.title}: {link}"
            f"[json]({run.config.slug}/confusion_matrix.json)"
        )
    for model_name, run in best.items():
        lines += [
            "",
            f"### {MODEL_LABELS[model_name]} — melhor configuracao "
            f"({PARAM_LABELS[model_name]} = {run.config.param_text})",
            "",
            *_markdown_matrix(run),
        ]
    if MODEL_KMEANS in best:
        lines += [
            "",
            "## Nota sobre o K-Means",
            "",
            "O K-Means agrupa sem ver o rotulo. Para comparar, cada cluster",
            "recebe o sinal mais frequente entre as amostras de treino que cairam",
            "nele. O resultado mede o quanto os sinais ja se separam sozinhos no",
            "espaco das features; e uma referencia, nao um concorrente direto dos",
            "modelos supervisionados.",
        ]
    lines.append("")
    (result.output_dir / "summary.md").write_text("\n".join(lines), encoding="utf-8")


def _make_sweep_dir(output_root: Path, features: str) -> Path:
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    run_dir = output_root / "sweeps" / f"{stamp}_{features}"
    run_dir.mkdir(parents=True, exist_ok=True)
    return run_dir


def run_sweep(
    *,
    configs: Iterable[ExperimentConfig],
    data_root: Path | None = None,
    dataset: LoadedDataset | None = None,
    features: str = FEATURE_MEAN,
    seed: int = DEFAULT_TRAIN_SEED,
    output_dir: Path | None = None,
    signer_attributes: SignerAttributes | None = None,
    plots: bool = True,
    progress: ProgressCallback | None = None,
) -> SweepResult:
    """Avalia cada configuracao com LOSO e grava o relatorio comparativo.

    ``dataset`` pode ser injetado nos testes para evitar I/O real.

    Raises:
        InsufficientSignersError: se houver menos de dois sinalizadores.
        ValueError: se um hiperparametro nao couber no dataset (ex.: K do
            K-NN maior que as amostras de treino de um fold).
    """
    report = progress or _noop_progress
    report("Carregando dataset...")
    loaded = dataset if dataset is not None else load_dataset(data_root)
    report(
        f"Dataset: {loaded.n_samples} amostras, "
        f"{len(loaded.signs)} sinais, {len(loaded.signers)} sinalizadores."
    )

    config_list = tuple(configs)
    runs: list[ExperimentRun] = []
    for index, config in enumerate(config_list, start=1):
        report(f"[{index}/{len(config_list)}] {config.title}...")
        started = time.perf_counter()

        def factory(config: ExperimentConfig = config) -> Any:
            return build_model(config.model_name, seed=seed, params=config.params)

        evaluation = evaluate_loso(
            loaded.samples, model_factory=factory, features=features
        )
        elapsed = time.perf_counter() - started
        runs.append(
            ExperimentRun(config=config, evaluation=evaluation, seconds=elapsed)
        )
        report(
            f"    accuracy {_fmt(evaluation.aggregate, 'accuracy')}, "
            f"F1 macro {_fmt(evaluation.aggregate, 'f1_macro')} ({elapsed:.1f}s)"
        )

    output_root = Path(output_dir) if output_dir is not None else DEFAULT_MODELS_ROOT
    sweep_dir = _make_sweep_dir(output_root, features)
    result = SweepResult(
        dataset=loaded,
        features=features,
        seed=seed,
        runs=tuple(runs),
        output_dir=sweep_dir,
        signer_attributes=signer_attributes or {},
    )
    _write_json(result)

    if plots:
        from totem_aju.ml.plots import MatplotlibMissingError, write_sweep_figures

        try:
            report("Gerando figuras...")
            result = replace(result, figures=write_sweep_figures(result))
        except MatplotlibMissingError as exc:
            report(f"Aviso: {exc}")

    _write_report(result)
    report(f"Relatorio em {sweep_dir / 'summary.md'}")
    return result
