"""Разведочный анализ и подготовка иллюстраций для ВКР."""

from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from sklearn.preprocessing import StandardScaler

from .config import FIGURES_DIR, REPORTS_DIR
from .data import outlier_report, remove_iqr_outliers


def _shorten(text: str, width: int = 32) -> str:
    return text if len(text) <= width else text[: width - 1] + "…"


def _save_grid_histograms(data: pd.DataFrame, path: Path, title: str) -> None:
    columns = list(data.columns)
    ncols = 3
    nrows = math.ceil(len(columns) / ncols)
    fig, axes = plt.subplots(nrows, ncols, figsize=(18, 4.2 * nrows))
    axes = axes.ravel()
    for axis, column in zip(axes, columns):
        sns.histplot(data[column], kde=True, ax=axis, color="#2364aa")
        axis.set_title(_shorten(column), fontsize=10)
        axis.set_xlabel("")
    for axis in axes[len(columns) :]:
        axis.set_visible(False)
    fig.suptitle(title, fontsize=17, y=1.01)
    fig.tight_layout()
    fig.savefig(path, dpi=180, bbox_inches="tight")
    plt.close(fig)


def _save_boxplots(data: pd.DataFrame, path: Path, title: str) -> None:
    columns = list(data.columns)
    ncols = 3
    nrows = math.ceil(len(columns) / ncols)
    fig, axes = plt.subplots(nrows, ncols, figsize=(18, 3.5 * nrows))
    axes = axes.ravel()
    for axis, column in zip(axes, columns):
        sns.boxplot(x=data[column], ax=axis, color="#73bfb8")
        axis.set_title(_shorten(column), fontsize=10)
        axis.set_xlabel("")
    for axis in axes[len(columns) :]:
        axis.set_visible(False)
    fig.suptitle(title, fontsize=17, y=1.01)
    fig.tight_layout()
    fig.savefig(path, dpi=180, bbox_inches="tight")
    plt.close(fig)


def generate_eda(data: pd.DataFrame) -> dict[str, int]:
    """Сформировать таблицы и все обязательные графики разведочного анализа."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", font_scale=0.85)

    summary = data.describe().T
    summary["median"] = data.median()
    summary["missing"] = data.isna().sum()
    summary.to_csv(REPORTS_DIR / "descriptive_statistics.csv", encoding="utf-8-sig")
    data.isna().sum().rename("missing_count").to_csv(
        REPORTS_DIR / "missing_values.csv", encoding="utf-8-sig"
    )
    outlier_report(data).to_csv(REPORTS_DIR / "outliers_iqr.csv", encoding="utf-8-sig")

    cleaning = remove_iqr_outliers(data)
    cleaning.data.to_csv(REPORTS_DIR / "cleaned_dataset.csv", encoding="utf-8-sig")

    scaled = pd.DataFrame(
        StandardScaler().fit_transform(cleaning.data),
        columns=cleaning.data.columns,
        index=cleaning.data.index,
    )

    _save_grid_histograms(
        data,
        FIGURES_DIR / "01_distributions_before_cleaning.png",
        "Распределения признаков до очистки",
    )
    _save_boxplots(
        data,
        FIGURES_DIR / "02_boxplots_before_cleaning.png",
        "Диаграммы размаха до очистки",
    )
    _save_grid_histograms(
        scaled,
        FIGURES_DIR / "03_distributions_after_standardization.png",
        "Распределения признаков после очистки и стандартизации",
    )
    _save_boxplots(
        cleaning.data,
        FIGURES_DIR / "04_boxplots_after_cleaning.png",
        "Диаграммы размаха после очистки",
    )

    fig, axis = plt.subplots(figsize=(14, 11))
    sns.heatmap(data.corr(), cmap="coolwarm", center=0, annot=True, fmt=".2f", ax=axis)
    axis.set_title("Матрица линейных корреляций")
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "05_correlation_heatmap.png", dpi=200, bbox_inches="tight")
    plt.close(fig)

    pair_grid = sns.pairplot(
        cleaning.data,
        diag_kind="hist",
        height=1.15,
        plot_kws={"alpha": 0.35, "s": 9, "edgecolor": "none"},
        diag_kws={"bins": 20},
    )
    pair_grid.fig.suptitle("Попарные диаграммы рассеяния", y=1.002, fontsize=18)
    pair_grid.savefig(FIGURES_DIR / "06_pairwise_scatterplots.png", dpi=150)
    plt.close(pair_grid.fig)

    return {
        "rows_before": len(data),
        "rows_after": len(cleaning.data),
        "removed_rows": cleaning.removed_rows,
        "columns": len(data.columns),
    }

