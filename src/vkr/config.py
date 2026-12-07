"""Константы проекта."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "raw"
ARTIFACTS_DIR = PROJECT_ROOT / "artifacts"
FIGURES_DIR = ARTIFACTS_DIR / "figures"
REPORTS_DIR = ARTIFACTS_DIR / "reports"
MODELS_DIR = PROJECT_ROOT / "models"

BP_FILE = DATA_DIR / "X_bp.xlsx"
NUP_FILE = DATA_DIR / "X_nup.xlsx"

RATIO_TARGET = "Соотношение матрица-наполнитель"
ELASTIC_TARGET = "Модуль упругости при растяжении, ГПа"
STRENGTH_TARGET = "Прочность при растяжении, МПа"
PROPERTY_TARGETS = (ELASTIC_TARGET, STRENGTH_TARGET)

RANDOM_STATE = 42
TEST_SIZE = 0.30
CV_FOLDS = 10

