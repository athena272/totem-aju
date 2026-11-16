"""Figuras da varredura de hiperparametros (PNG, para o relatorio).

O matplotlib e importado de forma preguicosa: a suite de testes e o CI de
qualidade rodam sem ele, e sem ele a varredura continua gerando os JSON e o
``summary.md``, so sem as imagens.

Paleta: cada modelo tem uma cor fixa (K-NN azul, Random Forest laranja,
K-Means aqua), em todas as figuras. As matrizes de confusao usam uma escala
de um so tom (azul claro -> escuro) para a fracao de cada linha.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np

from totem_aju.config import MODEL_KMEANS, MODEL_KNN, MODEL_RANDOM_FOREST
from totem_aju.errors import TotemAjuError

if TYPE_CHECKING:
    from totem_aju.ml.experiments import ExperimentRun, SweepResult

SURFACE = "#fcfcfb"
TEXT_PRIMARY = "#0b0b0b"
TEXT_SECONDARY = "#52514e"
GRID = "#e4e3df"

MODEL_COLORS: dict[str, str] = {
    MODEL_KNN: "#2a78d6",
    MODEL_RANDOM_FOREST: "#eb6834",
    MODEL_KMEANS: "#1baf7a",
}

#: Escala sequencial azul (passos 100 a 700 da paleta de referencia), com o
#: zero quase da cor do fundo para a diagonal se destacar.
SEQUENTIAL_BLUE = (
    "#f4f8fd",
    "#cde2fb",
    "#9ec5f4",
    "#6da7ec",
    "#3987e5",
    "#256abf",
    "#184f95",
    "#0d366b",
)


class MatplotlibMissingError(TotemAjuError):
    """O matplotlib nao esta instalado; as figuras sao puladas."""

    def __init__(self) -> None:
        super().__init__(
            "matplotlib nao esta instalado; as figuras PNG foram puladas. "
            "Instale com: pip install -r requirements.txt"
        )


def _pyplot() -> Any:
    try:
        import matplotlib
    except ImportError as exc:
        raise MatplotlibMissingError from exc
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(
        {
            "figure.facecolor": SURFACE,
            "axes.facecolor": SURFACE,
            "savefig.facecolor": SURFACE,
            "axes.edgecolor": GRID,
            "axes.labelcolor": TEXT_SECONDARY,
            "axes.titlecolor": TEXT_PRIMARY,
            "axes.titlesize": 11,
            "axes.labelsize": 9,
            "xtick.color": TEXT_SECONDARY,
            "ytick.color": TEXT_SECONDARY,
            "xtick.labelsize": 8,
            "ytick.labelsize": 8,
            "text.color": TEXT_PRIMARY,
            "font.size": 9,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "legend.frameon": False,
        }
    )
    return plt


def _confusion_axes(ax: Any, run: ExperimentRun, *, title: str, plt: Any) -> Any:
    from matplotlib.colors import LinearSegmentedColormap

    counts = np.asarray(run.evaluation.confusion, dtype=np.float64)
    totals = counts.sum(axis=1, keepdims=True)
    fractions = np.divide(counts, totals, out=np.zeros_like(counts), where=totals > 0)
    cmap = LinearSegmentedColormap.from_list("azul", SEQUENTIAL_BLUE)

    image = ax.imshow(fractions, cmap=cmap, vmin=0.0, vmax=1.0)
    names = run.evaluation.label_names
    ticks = np.arange(len(names))
    ax.set_xticks(ticks, labels=names, rotation=90)
    ax.set_yticks(ticks, labels=names)
    ax.set_xlabel("previsto")
    ax.set_ylabel("verdadeiro")
    ax.set_title(title, loc="left")
    for side in ("top", "right", "bottom", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(length=0)

    # So as celulas com contagem; zeros ficam limpos para o padrao aparecer.
    small = max(4.0, 7.0 - len(names) / 10)
    for i in range(counts.shape[0]):
        for j in range(counts.shape[1]):
            if counts[i, j] > 0:
                ink = "#ffffff" if fractions[i, j] >= 0.55 else TEXT_PRIMARY
                ax.text(
                    j,
                    i,
                    str(int(counts[i, j])),
                    ha="center",
                    va="center",
                    fontsize=small,
                    color=ink,
                )
    plt.colorbar(image, ax=ax, fraction=0.046, pad=0.02, label="fracao da linha")
    return ax


def _plot_confusion(run: ExperimentRun, path: Path, plt: Any) -> Path:
    size = max(6.0, 0.32 * len(run.evaluation.label_names) + 2.5)
    fig, ax = plt.subplots(figsize=(size, size))
    agg = run.evaluation.aggregate
    title = (
        f"{run.config.title}\n"
        f"accuracy {agg['accuracy_mean']:.3f} · F1 macro {agg['f1_macro_mean']:.3f}"
    )
    _confusion_axes(ax, run, title=title, plt=plt)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def _plot_best_matrices(best: list[ExperimentRun], path: Path, plt: Any) -> Path:
    n_labels = len(best[0].evaluation.label_names)
    size = max(5.0, 0.28 * n_labels + 2.5)
    fig, axes = plt.subplots(1, len(best), figsize=(size * len(best), size))
    for ax, run in zip(np.atleast_1d(axes), best, strict=True):
        agg = run.evaluation.aggregate
        title = (
            f"{run.config.title}\n"
            f"accuracy {agg['accuracy_mean']:.3f} · F1 {agg['f1_macro_mean']:.3f}"
        )
        _confusion_axes(ax, run, title=title, plt=plt)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def _plot_comparison(
    runs_by_model: dict[str, list[ExperimentRun]], path: Path, plt: Any
) -> Path:
    from totem_aju.ml.experiments import MODEL_LABELS, PARAM_LABELS

    models = list(runs_by_model)
    # Linha (nao barra) pode comecar acima de zero: aproxima o eixo da faixa
    # dos dados para as diferencas entre hiperparametros ficarem visiveis.
    lows = [
        r.evaluation.aggregate["accuracy_mean"] - r.evaluation.aggregate["accuracy_std"]
        for runs in runs_by_model.values()
        for r in runs
    ]
    y_min = max(0.0, np.floor((min(lows) - 0.05) * 10) / 10)
    fig, axes = plt.subplots(
        1, len(models), figsize=(4.2 * len(models), 3.6), sharey=True
    )
    for ax, model in zip(np.atleast_1d(axes), models, strict=True):
        runs = runs_by_model[model]
        color = MODEL_COLORS[model]
        positions = np.arange(len(runs))
        means = np.array([r.evaluation.aggregate["accuracy_mean"] for r in runs])
        stds = np.array([r.evaluation.aggregate["accuracy_std"] for r in runs])
        ax.fill_between(
            positions,
            np.clip(means - stds, 0, 1),
            np.clip(means + stds, 0, 1),
            color=color,
            alpha=0.15,
            linewidth=0,
        )
        ax.plot(positions, means, color=color, linewidth=2)
        ax.scatter(
            positions,
            means,
            s=36,
            color=color,
            edgecolors=SURFACE,
            linewidths=2,
            zorder=3,
        )
        best = int(np.argmax(means))
        ax.annotate(
            f"{means[best]:.3f}",
            (positions[best], means[best]),
            xytext=(0, 8),
            textcoords="offset points",
            ha="center",
            color=TEXT_PRIMARY,
            fontsize=8,
        )
        ax.set_xticks(positions, labels=[r.config.param_text for r in runs])
        ax.set_xlabel(PARAM_LABELS[model])
        ax.set_title(MODEL_LABELS[model], loc="left")
        ax.set_ylim(y_min, 1.02)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
    np.atleast_1d(axes)[0].set_ylabel("accuracy (media ± desvio entre sinalizadores)")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def _plot_per_signer(best: list[ExperimentRun], path: Path, plt: Any) -> Path:
    from totem_aju.ml.experiments import MODEL_LABELS

    signers = sorted(best[0].per_signer_accuracy)
    n_models = len(best)
    width = 0.8 / n_models
    fig, ax = plt.subplots(figsize=(max(5.0, 1.4 * len(signers) + 2), 3.6))
    positions = np.arange(len(signers))
    for index, run in enumerate(best):
        values = [run.per_signer_accuracy[s] for s in signers]
        offset = (index - (n_models - 1) / 2) * width
        ax.bar(
            positions + offset,
            values,
            width=width,
            color=MODEL_COLORS[run.config.model_name],
            edgecolor=SURFACE,  # 2px de respiro entre barras vizinhas
            linewidth=2,
            label=f"{MODEL_LABELS[run.config.model_name]} "
            f"({run.config.param_text})",
        )
    ax.set_xticks(positions, labels=signers)
    ax.set_xlabel("sinalizador deixado de fora do treino")
    ax.set_ylabel("accuracy")
    ax.set_ylim(0, 1.05)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_title(
        "Accuracy por sinalizador (melhor configuracao de cada modelo)", loc="left"
    )
    ax.legend(loc="upper left", bbox_to_anchor=(1.0, 1.0), fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def write_sweep_figures(result: SweepResult) -> tuple[Path, ...]:
    """Grava as figuras da varredura e devolve os caminhos.

    Raises:
        MatplotlibMissingError: se o matplotlib nao estiver instalado.
    """
    from totem_aju.ml.experiments import best_run_per_model

    plt = _pyplot()
    figures: list[Path] = []
    for run in result.runs:
        run_dir = result.output_dir / run.config.slug
        run_dir.mkdir(parents=True, exist_ok=True)
        _plot_confusion(run, run_dir / "confusion_matrix.png", plt)

    runs_by_model: dict[str, list[ExperimentRun]] = {}
    for run in result.runs:
        runs_by_model.setdefault(run.config.model_name, []).append(run)
    figures.append(
        _plot_comparison(runs_by_model, result.output_dir / "comparacao.png", plt)
    )

    best = list(best_run_per_model(result.runs).values())
    figures.append(
        _plot_best_matrices(best, result.output_dir / "matrizes_melhores.png", plt)
    )
    figures.append(
        _plot_per_signer(best, result.output_dir / "vies_por_sinalizador.png", plt)
    )
    return tuple(figures)
