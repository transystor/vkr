"""Загрузка, объединение и очистка исходных данных."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .config import BP_FILE, NUP_FILE


@dataclass(frozen=True)
class CleaningResult:
    data: pd.DataFrame
    bounds: pd.DataFrame
    row_outlier_mask: pd.Series

    @property
    def removed_rows(self) -> int:
        return int(self.row_outlier_mask.sum())


def load_and_merge(
    bp_path: Path | str = BP_FILE,
    nup_path: Path | str = NUP_FILE,
) -> pd.DataFrame:
    """Загрузить две таблицы и выполнить требуемое INNER-объединение по индексу."""
    bp = pd.read_excel(bp_path, index_col=0)
    nup = pd.read_excel(nup_path, index_col=0)

    if not bp.index.is_unique or not nup.index.is_unique:
        raise ValueError("Индексы исходных таблиц должны быть уникальными")

    merged = bp.join(nup, how="inner")
    merged.index.name = "index"
    merged = merged.apply(pd.to_numeric, errors="raise")

    if merged.empty:
        raise ValueError("После INNER-объединения не осталось строк")
    return merged


def iqr_bounds(data: pd.DataFrame, factor: float = 1.5) -> pd.DataFrame:
    """Рассчитать границы выбросов по межквартильному размаху."""
    q1 = data.quantile(0.25)
    q3 = data.quantile(0.75)
    iqr = q3 - q1
    return pd.DataFrame(
        {
            "q1": q1,
            "q3": q3,
            "iqr": iqr,
            "lower": q1 - factor * iqr,
            "upper": q3 + factor * iqr,
        }
    )


def outlier_report(data: pd.DataFrame, factor: float = 1.5) -> pd.DataFrame:
    """Вернуть число и долю выбросов отдельно для каждого признака."""
    bounds = iqr_bounds(data, factor)
    counts = {
        column: int(
            ((data[column] < bounds.loc[column, "lower"]) | (data[column] > bounds.loc[column, "upper"])).sum()
        )
        for column in data.columns
    }
    report = bounds.copy()
    report["outlier_count"] = pd.Series(counts)
    report["outlier_share"] = report["outlier_count"] / len(data)
    return report


def remove_iqr_outliers(data: pd.DataFrame, factor: float = 1.5) -> CleaningResult:
    """Исключить строки, содержащие выброс хотя бы в одной колонке."""
    bounds = iqr_bounds(data, factor)
    cell_outliers = data.lt(bounds["lower"], axis="columns") | data.gt(
        bounds["upper"], axis="columns"
    )
    row_outliers = cell_outliers.any(axis=1)
    return CleaningResult(
        data=data.loc[~row_outliers].copy(),
        bounds=bounds,
        row_outlier_mask=row_outliers,
    )

