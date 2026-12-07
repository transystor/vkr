"""Минимальные проверки загрузки и очистки данных."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from vkr.data import load_and_merge, remove_iqr_outliers


class DataTests(unittest.TestCase):
    def test_inner_join_shape(self):
        data = load_and_merge()
        self.assertEqual(data.shape, (1023, 13))
        self.assertEqual(data.isna().sum().sum(), 0)

    def test_outlier_cleaning(self):
        data = load_and_merge()
        result = remove_iqr_outliers(data)
        self.assertGreater(result.removed_rows, 0)
        self.assertLess(len(result.data), len(data))


if __name__ == "__main__":
    unittest.main()

