#!/usr/bin/env python3
"""Запуск полного исследовательского и модельного конвейера."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from vkr.data import load_and_merge
from vkr.eda import generate_eda
from vkr.train import train_all


def main() -> None:
    parser = argparse.ArgumentParser(description="Исследование и обучение моделей ВКР")
    parser.add_argument("--skip-eda", action="store_true", help="Не перестраивать графики EDA")
    parser.add_argument("--skip-training", action="store_true", help="Не переобучать модели")
    args = parser.parse_args()

    data = load_and_merge()
    print(f"INNER-объединение: {data.shape[0]} строк, {data.shape[1]} колонок")
    if not args.skip_eda:
        print("Формирование разведочного анализа...")
        print(generate_eda(data))
    if not args.skip_training:
        print("Обучение моделей с GridSearchCV (cv=10)...")
        results = train_all(data)
        print(results.to_string(index=False))


if __name__ == "__main__":
    main()

