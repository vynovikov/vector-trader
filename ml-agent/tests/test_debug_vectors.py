"""
Простая диагностика векторизации для проверки исправления
"""

import os
import sys

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from marker.marker import Marker
from services.vectorizer.vectorizer import Vectorizer


def test_vectorization_fix():
    """Проверяем что векторизация теперь работает правильно."""

    # Читаем небольшую выборку данных
    input_file = "data/candles/BTCUSDT/raw/BTCUSDT_5m_klines.csv"
    df = pd.read_csv(input_file)
    df.columns = df.columns.str.lower()

    # Берем только 50 строк для быстрого теста
    sample_df = df.iloc[:50]

    print(f"📊 Размер данных: {sample_df.shape}")
    print(f"📊 Колонки: {list(sample_df.columns)}")
    print()

    # Создаем паттерны
    marker = Marker(a_len=8)
    segments = marker.mark(sample_df)

    print(f"🔍 Создано сегментов: {len(segments)}")

    if len(segments) == 0:
        print("❌ НЕТ СЕГМЕНТОВ!")
        return

    # Проверяем СЫРЫЕ векторы (без нормализации)
    vectorizer = Vectorizer(feature_columns=["open", "high", "low", "close"])

    print("\n=== 🧪 ТЕСТ СЫРЫХ ВЕКТОРОВ ===")
    raw_vectors = []
    for i, segment in enumerate(segments[:5]):
        # Обновляем характеристики паттерна перед векторизацией
        segment.update_pattern_characteristics()
        vector = vectorizer.vectorize_pattern(segment, normalize=False)
        raw_vectors.append(vector[0])
        print(f"Сегмент {i}: форма={vector.shape}, первые 3 значения={vector[0][:3]}")

    # Проверяем уникальность сырых векторов
    if len(raw_vectors) > 1:
        are_same = np.allclose(raw_vectors[0], raw_vectors[1], rtol=1e-6)
        print(f"🔬 Первые два сырых вектора одинаковые: {are_same}")

        # Показываем различия
        diff = np.abs(raw_vectors[0] - raw_vectors[1])
        max_diff = np.max(diff)
        print(f"🔬 Максимальная разница между векторами: {max_diff}")

    # Проверяем НОРМАЛИЗОВАННУЮ векторизацию (все вместе)
    print("\n=== 🧪 ТЕСТ НОРМАЛИЗАЦИИ ===")
    all_raw_vectors = np.array(raw_vectors)
    scaler = StandardScaler()
    normalized_vectors = scaler.fit_transform(all_raw_vectors)

    print(f"📐 Форма нормализованных векторов: {normalized_vectors.shape}")
    for i, vector in enumerate(normalized_vectors[:3]):
        print(f"Нормализованный {i}: первые 3 значения={vector[:3]}")

    # Проверяем уникальность нормализованных векторов
    if len(normalized_vectors) > 1:
        are_same_norm = np.allclose(
            normalized_vectors[0], normalized_vectors[1], rtol=1e-6
        )
        print(f"🔬 Первые два нормализованных вектора одинаковые: {are_same_norm}")

        # Показываем различия
        diff_norm = np.abs(normalized_vectors[0] - normalized_vectors[1])
        max_diff_norm = np.max(diff_norm)
        print(
            f"🔬 Максимальная разница между нормализованными векторами: {max_diff_norm}"
        )

    # Проверяем стандартные статистики нормализованных данных
    print(
        f"📊 Среднее нормализованных векторов: {np.mean(normalized_vectors, axis=0)[:3]}"
    )
    print(f"📊 Стандартное отклонение: {np.std(normalized_vectors, axis=0)[:3]}")

    if len(raw_vectors) > 1 and not are_same:
        print("✅ ИСПРАВЛЕНО: Сырые векторы различаются!")
    else:
        print("❌ ПРОБЛЕМА: Сырые векторы одинаковые!")

    if len(normalized_vectors) > 1 and not are_same_norm:
        print("✅ ИСПРАВЛЕНО: Нормализованные векторы различаются!")
    else:
        print("❌ ПРОБЛЕМА: Нормализованные векторы одинаковые!")


if __name__ == "__main__":
    test_vectorization_fix()
