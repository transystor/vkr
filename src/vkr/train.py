"""Обучение, сравнение и сохранение регрессионных моделей."""

from __future__ import annotations

import json
import platform
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import RegressorMixin
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GridSearchCV, KFold, train_test_split
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR

from .config import (
    CV_FOLDS,
    ELASTIC_TARGET,
    FIGURES_DIR,
    MODELS_DIR,
    PROPERTY_TARGETS,
    RANDOM_STATE,
    RATIO_TARGET,
    REPORTS_DIR,
    STRENGTH_TARGET,
    TEST_SIZE,
)
from .data import remove_iqr_outliers


@dataclass(frozen=True)
class Candidate:
    name: str
    estimator: RegressorMixin
    parameters: dict[str, list[Any]]


def _pipeline(estimator: RegressorMixin) -> Pipeline:
    return Pipeline([("scaler", StandardScaler()), ("model", estimator)])


def _property_candidates() -> list[Candidate]:
    return [
        Candidate("Линейная регрессия", LinearRegression(), {}),
        Candidate("Гребневая регрессия", Ridge(), {"model__alpha": [0.01, 0.1, 1.0, 10.0, 100.0]}),
        Candidate(
            "Случайный лес",
            RandomForestRegressor(random_state=RANDOM_STATE, n_jobs=1),
            {
                "model__n_estimators": [200, 400],
                "model__max_depth": [None, 6, 12],
                "model__min_samples_leaf": [1, 2],
            },
        ),
        Candidate(
            "Градиентный бустинг",
            GradientBoostingRegressor(random_state=RANDOM_STATE),
            {
                "model__n_estimators": [100, 200],
                "model__learning_rate": [0.03, 0.1],
                "model__max_depth": [2, 3],
            },
        ),
        Candidate(
            "Метод опорных векторов",
            SVR(),
            {
                "model__C": [1.0, 10.0, 100.0],
                "model__gamma": ["scale", 0.01],
                "model__epsilon": [0.1, 0.2],
            },
        ),
    ]


def _metrics(y_true: pd.Series, y_pred: np.ndarray) -> dict[str, float]:
    return {
        "MAE": float(mean_absolute_error(y_true, y_pred)),
        "RMSE": float(np.sqrt(mean_squared_error(y_true, y_pred))),
        "R2": float(r2_score(y_true, y_pred)),
    }


def _feature_metadata(data: pd.DataFrame, features: list[str]) -> dict[str, dict[str, float]]:
    return {
        feature: {
            "min": float(data[feature].min()),
            "max": float(data[feature].max()),
            "median": float(data[feature].median()),
        }
        for feature in features
    }


def _prediction_plot(y_true: pd.Series, y_pred: np.ndarray, target: str, path: Path) -> None:
    lower = min(float(y_true.min()), float(np.min(y_pred)))
    upper = max(float(y_true.max()), float(np.max(y_pred)))
    fig, axis = plt.subplots(figsize=(7, 7))
    axis.scatter(y_true, y_pred, alpha=0.6, color="#2364aa", edgecolor="none")
    axis.plot([lower, upper], [lower, upper], "--", color="#d1495b", label="Идеальный прогноз")
    axis.set_xlabel("Фактическое значение")
    axis.set_ylabel("Прогноз")
    axis.set_title(target)
    axis.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=180, bbox_inches="tight")
    plt.close(fig)


def train_all(data: pd.DataFrame) -> pd.DataFrame:
    """Обучить классические модели и отдельную нейросеть согласно требованиям."""
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    cleaning = remove_iqr_outliers(data)
    clean = cleaning.data
    cv = KFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_STATE)
    property_features = [c for c in clean.columns if c not in PROPERTY_TARGETS]
    ratio_features = [c for c in clean.columns if c != RATIO_TARGET]

    rows: list[dict[str, Any]] = []
    best_params: dict[str, Any] = {}
    metadata: dict[str, Any] = {
        "random_state": RANDOM_STATE,
        "test_size": TEST_SIZE,
        "cv_folds": CV_FOLDS,
        "rows_before_cleaning": len(data),
        "rows_after_cleaning": len(clean),
        "rows_removed_as_outliers": cleaning.removed_rows,
        "versions": {
            "python": platform.python_version(),
            "scikit_learn": sklearn.__version__,
            "pandas": pd.__version__,
            "numpy": np.__version__,
        },
        "targets": {},
    }

    file_names = {
        ELASTIC_TARGET: "elastic_modulus.joblib",
        STRENGTH_TARGET: "tensile_strength.joblib",
    }

    for target in PROPERTY_TARGETS:
        x_train, x_test, y_train, y_test = train_test_split(
            clean[property_features],
            clean[target],
            test_size=TEST_SIZE,
            random_state=RANDOM_STATE,
        )
        searches: list[tuple[Candidate, GridSearchCV]] = []
        for candidate in _property_candidates():
            search = GridSearchCV(
                _pipeline(candidate.estimator),
                candidate.parameters,
                scoring="neg_root_mean_squared_error",
                cv=cv,
                n_jobs=-1,
                refit=True,
            )
            search.fit(x_train, y_train)
            train_metrics = _metrics(y_train, search.predict(x_train))
            test_metrics = _metrics(y_test, search.predict(x_test))
            rows.append(
                {
                    "target": target,
                    "model": candidate.name,
                    "cv_RMSE": -float(search.best_score_),
                    **{f"train_{k}": v for k, v in train_metrics.items()},
                    **{f"test_{k}": v for k, v in test_metrics.items()},
                }
            )
            searches.append((candidate, search))

        best_candidate, best_search = min(searches, key=lambda item: -item[1].best_score_)
        joblib.dump(best_search.best_estimator_, MODELS_DIR / file_names[target])
        best_params[target] = {
            "model": best_candidate.name,
            "parameters": best_search.best_params_,
            "cv_RMSE": -float(best_search.best_score_),
        }
        metadata["targets"][target] = {
            "model_file": file_names[target],
            "model_name": best_candidate.name,
            "features": property_features,
            "feature_stats": _feature_metadata(clean, property_features),
            "train_rows": len(x_train),
            "test_rows": len(x_test),
        }
        _prediction_plot(
            y_test,
            best_search.predict(x_test),
            target,
            FIGURES_DIR / f"07_prediction_{file_names[target].removesuffix('.joblib')}.png",
        )

    x_train, x_test, y_train, y_test = train_test_split(
        clean[ratio_features], clean[RATIO_TARGET], test_size=TEST_SIZE, random_state=RANDOM_STATE
    )
    neural = MLPRegressor(
        random_state=RANDOM_STATE,
        max_iter=2500,
        early_stopping=True,
        validation_fraction=0.15,
        n_iter_no_change=40,
    )
    neural_grid = {
        "model__hidden_layer_sizes": [(64, 32), (128, 64), (64, 64, 32)],
        "model__activation": ["relu", "tanh"],
        "model__alpha": [0.0001, 0.001],
        "model__learning_rate_init": [0.001],
    }
    neural_search = GridSearchCV(
        _pipeline(neural),
        neural_grid,
        scoring="neg_root_mean_squared_error",
        cv=cv,
        n_jobs=-1,
        refit=True,
    )
    neural_search.fit(x_train, y_train)
    train_metrics = _metrics(y_train, neural_search.predict(x_train))
    test_metrics = _metrics(y_test, neural_search.predict(x_test))
    rows.append(
        {
            "target": RATIO_TARGET,
            "model": "Многослойная нейронная сеть",
            "cv_RMSE": -float(neural_search.best_score_),
            **{f"train_{k}": v for k, v in train_metrics.items()},
            **{f"test_{k}": v for k, v in test_metrics.items()},
        }
    )
    joblib.dump(neural_search.best_estimator_, MODELS_DIR / "matrix_filler_ratio_mlp.joblib")
    best_params[RATIO_TARGET] = {
        "model": "Многослойная нейронная сеть",
        "parameters": neural_search.best_params_,
        "cv_RMSE": -float(neural_search.best_score_),
    }
    metadata["targets"][RATIO_TARGET] = {
        "model_file": "matrix_filler_ratio_mlp.joblib",
        "model_name": "Многослойная нейронная сеть",
        "features": ratio_features,
        "feature_stats": _feature_metadata(clean, ratio_features),
        "train_rows": len(x_train),
        "test_rows": len(x_test),
    }
    _prediction_plot(
        y_test,
        neural_search.predict(x_test),
        RATIO_TARGET,
        FIGURES_DIR / "09_prediction_matrix_filler_ratio.png",
    )

    results = pd.DataFrame(rows)
    results.to_csv(REPORTS_DIR / "model_metrics.csv", index=False, encoding="utf-8-sig")
    (REPORTS_DIR / "best_parameters.json").write_text(
        json.dumps(best_params, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (MODELS_DIR / "metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return results

