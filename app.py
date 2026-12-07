"""Веб-интерфейс прогнозирования свойств композиционных материалов."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from vkr.config import ELASTIC_TARGET, RATIO_TARGET, STRENGTH_TARGET

st.set_page_config(page_title="Прогноз свойств композитов", page_icon="🧪", layout="wide")


@st.cache_resource
def load_assets():
    metadata = json.loads((ROOT / "models" / "metadata.json").read_text(encoding="utf-8"))
    models = {
        target: joblib.load(ROOT / "models" / details["model_file"])
        for target, details in metadata["targets"].items()
    }
    return metadata, models


def input_frame(target: str, metadata: dict, key_prefix: str) -> pd.DataFrame:
    details = metadata["targets"][target]
    values = {}
    columns = st.columns(2)
    for index, feature in enumerate(details["features"]):
        stats = details["feature_stats"][feature]
        with columns[index % 2]:
            values[feature] = st.number_input(
                feature,
                value=float(stats["median"]),
                format="%.6f",
                key=f"{key_prefix}_{index}",
                help=f"Диапазон обучающей выборки: {stats['min']:.4g} — {stats['max']:.4g}",
            )
    return pd.DataFrame([values], columns=details["features"])


def warn_extrapolation(frame: pd.DataFrame, target: str, metadata: dict) -> None:
    stats = metadata["targets"][target]["feature_stats"]
    outside = [
        column
        for column, value in frame.iloc[0].items()
        if value < stats[column]["min"] or value > stats[column]["max"]
    ]
    if outside:
        st.warning("Вне обучающего диапазона: " + ", ".join(outside))


st.title("Прогнозирование свойств композиционных материалов")
st.caption("Учебный прототип. Результаты модели не заменяют физические испытания материала.")

try:
    metadata, models = load_assets()
except FileNotFoundError:
    st.error("Модели не найдены. Выполните: `python scripts/run_pipeline.py`")
    st.stop()

property_tab, ratio_tab, info_tab = st.tabs(
    ["Механические свойства", "Матрица–наполнитель", "О моделях"]
)

with property_tab:
    st.subheader("Прогноз двух конечных свойств")
    with st.form("property_form"):
        frame = input_frame(ELASTIC_TARGET, metadata, "property")
        submitted = st.form_submit_button("Рассчитать", type="primary")
    if submitted:
        warn_extrapolation(frame, ELASTIC_TARGET, metadata)
        elastic = float(models[ELASTIC_TARGET].predict(frame)[0])
        strength = float(models[STRENGTH_TARGET].predict(frame)[0])
        left, right = st.columns(2)
        left.metric("Модуль упругости при растяжении", f"{elastic:.3f} ГПа")
        right.metric("Прочность при растяжении", f"{strength:.1f} МПа")

with ratio_tab:
    st.subheader("Рекомендация соотношения матрица–наполнитель")
    st.write("Укажите исходные и требуемые конечные характеристики материала.")
    with st.form("ratio_form"):
        frame = input_frame(RATIO_TARGET, metadata, "ratio")
        submitted = st.form_submit_button("Получить рекомендацию", type="primary")
    if submitted:
        warn_extrapolation(frame, RATIO_TARGET, metadata)
        ratio = float(models[RATIO_TARGET].predict(frame)[0])
        st.metric("Рекомендуемое соотношение", f"{ratio:.4f}")

with info_tab:
    st.subheader("Методика")
    st.write(
        f"Данные очищены от выбросов методом межквартильного размаха. "
        f"Обучение выполнено на {metadata['rows_after_cleaning']} наблюдениях: "
        "70 процентов для обучения и 30 процентов для тестирования. "
        f"Гиперпараметры подбирались десятикратной перекрёстной проверкой."
    )
    for target, details in metadata["targets"].items():
        st.markdown(f"**{target}:** {details['model_name']}")

