#!/usr/bin/env python3
"""
ML модель для предсказания времени в пути
Использует LightGBM для точного предсказания времени поездки
"""

import pandas as pd
import numpy as np
import lightgbm as lgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import pickle
import os
from typing import Tuple, Dict, Any

class TravelTimePredictor:
    def __init__(self):
        """Инициализация модели предсказания времени в пути"""
        self.model = None
        self.is_trained = False
        self.feature_columns = [
            'distance', 'traffic_level', 'hour', 'day_of_week',
            'is_weekend', 'is_rush_hour', 'start_lat', 'start_lon',
            'end_lat', 'end_lon'
        ]
        
        # Параметры LightGBM
        self.lgb_params = {
            'objective': 'regression',
            'metric': 'mae',
            'boosting_type': 'gbdt',
            'num_leaves': 31,
            'learning_rate': 0.1,
            'feature_fraction': 0.9,
            'bagging_fraction': 0.8,
            'bagging_freq': 5,
            'verbose': -1,
            'random_state': 42
        }
    
    def load_training_data(self, csv_file: str) -> pd.DataFrame:
        """Загружаем данные для обучения"""
        print(f"📂 Загружаем данные из {csv_file}...")
        
        df = pd.read_csv(csv_file)
        
        # Преобразуем координаты из строк в кортежи
        df['start_coordinates'] = df['start_coordinates'].apply(eval)
        df['end_coordinates'] = df['end_coordinates'].apply(eval)
        
        # Извлекаем отдельные координаты
        df['start_lat'] = df['start_coordinates'].apply(lambda x: x[0])
        df['start_lon'] = df['start_coordinates'].apply(lambda x: x[1])
        df['end_lat'] = df['end_coordinates'].apply(lambda x: x[0])
        df['end_lon'] = df['end_coordinates'].apply(lambda x: x[1])
        
        # Преобразуем булевы значения в числовые
        df['is_weekend'] = df['is_weekend'].astype(int)
        df['is_rush_hour'] = df['is_rush_hour'].astype(int)
        
        print(f"✅ Загружено {len(df)} записей")
        print(f"📊 Статистика данных:")
        print(f"   Среднее время в пути: {df['actual_travel_time'].mean():.1f} минут")
        print(f"   Среднее расстояние: {df['distance'].mean():.1f} км")
        print(f"   Диапазон времени: {df['actual_travel_time'].min():.1f} - {df['actual_travel_time'].max():.1f} минут")
        
        return df
    
    def prepare_features(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series]:
        """Подготавливаем признаки и целевую переменную"""
        print("🔧 Подготавливаем признаки...")
        
        # Выбираем нужные колонки
        X = df[self.feature_columns].copy()
        y = df['actual_travel_time'].copy()
        
        # Проверяем на пропущенные значения
        if X.isnull().any().any():
            print("⚠️ Найдены пропущенные значения, заполняем...")
            X = X.fillna(X.mean())
        
        print(f"✅ Подготовлено {len(X)} образцов с {len(self.feature_columns)} признаками")
        return X, y
    
    def train_model(self, csv_file: str = 'synthetic_trip_data.csv') -> Dict[str, float]:
        """Обучаем модель на данных"""
        print("🚀 Начинаем обучение LightGBM модели...")
        
        # Загружаем данные
        df = self.load_training_data(csv_file)
        
        # Подготавливаем признаки
        X, y = self.prepare_features(df)
        
        # Разделяем на train/validation
        X_train, X_val, y_train, y_val = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        print(f"📊 Разделение данных:")
        print(f"   Обучающая выборка: {len(X_train)} записей")
        print(f"   Валидационная выборка: {len(X_val)} записей")
        
        # Создаем LightGBM датасеты
        train_data = lgb.Dataset(X_train, label=y_train)
        val_data = lgb.Dataset(X_val, label=y_val, reference=train_data)
        
        # Обучаем модель
        print("🎯 Обучаем модель...")
        self.model = lgb.train(
            self.lgb_params,
            train_data,
            valid_sets=[train_data, val_data],
            valid_names=['train', 'val'],
            num_boost_round=1000,
            callbacks=[lgb.early_stopping(50), lgb.log_evaluation(100)]
        )
        
        # Оценка качества
        train_pred = self.model.predict(X_train)
        val_pred = self.model.predict(X_val)
        
        train_mae = mean_absolute_error(y_train, train_pred)
        val_mae = mean_absolute_error(y_val, val_pred)
        train_rmse = np.sqrt(mean_squared_error(y_train, train_pred))
        val_rmse = np.sqrt(mean_squared_error(y_val, val_pred))
        train_r2 = r2_score(y_train, train_pred)
        val_r2 = r2_score(y_val, val_pred)
        
        print(f"\n📈 Результаты обучения:")
        print(f"   Train MAE: {train_mae:.2f} минут")
        print(f"   Val MAE: {val_mae:.2f} минут")
        print(f"   Train RMSE: {train_rmse:.2f} минут")
        print(f"   Val RMSE: {val_rmse:.2f} минут")
        print(f"   Train R²: {train_r2:.3f}")
        print(f"   Val R²: {val_r2:.3f}")
        
        # Показываем важность признаков
        feature_importance = self.model.feature_importance(importance_type='gain')
        feature_names = self.model.feature_name()
        
        print(f"\n🔍 Важность признаков:")
        importance_df = pd.DataFrame({
            'feature': feature_names,
            'importance': feature_importance
        }).sort_values('importance', ascending=False)
        
        for _, row in importance_df.head(10).iterrows():
            print(f"   {row['feature']}: {row['importance']:.0f}")
        
        self.is_trained = True
        
        return {
            'train_mae': train_mae,
            'val_mae': val_mae,
            'train_rmse': train_rmse,
            'val_rmse': val_rmse,
            'train_r2': train_r2,
            'val_r2': val_r2
        }
    
    def predict(self, distance: float, traffic_level: float, hour: int, 
                day_of_week: int, is_weekend: bool, start_coords: Tuple[float, float], 
                end_coords: Tuple[float, float]) -> float:
        """Предсказание времени в пути"""
        
        if not self.is_trained:
            print("⚠️ Модель не обучена, используем fallback предсказание")
            return self._fallback_prediction(distance, traffic_level)
        
        # Подготавливаем признаки
        features = {
            'distance': distance,
            'traffic_level': traffic_level,
            'hour': hour,
            'day_of_week': day_of_week,
            'is_weekend': 1 if is_weekend else 0,
            'is_rush_hour': 1 if self._is_rush_hour(hour) else 0,
            'start_lat': start_coords[0],
            'start_lon': start_coords[1],
            'end_lat': end_coords[0],
            'end_lon': end_coords[1]
        }
        
        # Создаем DataFrame для предсказания
        feature_df = pd.DataFrame([features])
        
        # Предсказание
        travel_time = self.model.predict(feature_df)[0]
        
        # Ограничиваем разумными пределами
        return max(1.0, min(120.0, travel_time))
    
    def _is_rush_hour(self, hour: int) -> bool:
        """Определяем загруженные часы"""
        return (7 <= hour <= 9) or (13 <= hour <= 14) or (17 <= hour <= 19)
    
    def _fallback_prediction(self, distance: float, traffic_level: float) -> float:
        """Простое предсказание если модель не обучена"""
        base_speed = 24  # км/ч
        traffic_speed = base_speed * (1 - traffic_level * 0.6)
        return (distance / traffic_speed) * 60
    
    def save_model(self, filepath: str = 'travel_time_model.pkl'):
        """Сохраняем обученную модель"""
        if not self.is_trained:
            print("❌ Модель не обучена, нечего сохранять")
            return
        
        model_data = {
            'model': self.model,
            'feature_columns': self.feature_columns,
            'is_trained': self.is_trained
        }
        
        with open(filepath, 'wb') as f:
            pickle.dump(model_data, f)
        
        print(f"💾 Модель сохранена в {filepath}")
    
    def load_model(self, filepath: str = 'travel_time_model.pkl'):
        """Загружаем обученную модель"""
        if not os.path.exists(filepath):
            print(f"❌ Файл модели {filepath} не найден")
            return False
        
        with open(filepath, 'rb') as f:
            model_data = pickle.load(f)
        
        self.model = model_data['model']
        self.feature_columns = model_data['feature_columns']
        self.is_trained = model_data['is_trained']
        
        print(f"✅ Модель загружена из {filepath}")
        return True

def main():
    """Основная функция для обучения модели"""
    print("🤖 Обучение модели предсказания времени в пути")
    print("=" * 60)
    
    # Создаем предсказатель
    predictor = TravelTimePredictor()
    
    # Обучаем модель
    results = predictor.train_model()
    
    # Сохраняем модель
    predictor.save_model()
    
    # Тестируем предсказания
    print(f"\n🧪 Тестируем предсказания:")
    
    # Примеры предсказаний
    test_cases = [
        {
            'name': 'Короткая поездка в пробке',
            'distance': 2.0,
            'traffic_level': 0.8,
            'hour': 8,
            'day_of_week': 1,
            'is_weekend': False,
            'start_coords': (47.23, 39.71),
            'end_coords': (47.24, 39.72)
        },
        {
            'name': 'Длинная поездка ночью',
            'distance': 15.0,
            'traffic_level': 0.2,
            'hour': 23,
            'day_of_week': 5,
            'is_weekend': True,
            'start_coords': (47.20, 39.65),
            'end_coords': (47.30, 39.75)
        },
        {
            'name': 'Средняя поездка в выходные',
            'distance': 8.0,
            'traffic_level': 0.4,
            'hour': 14,
            'day_of_week': 6,
            'is_weekend': True,
            'start_coords': (47.25, 39.70),
            'end_coords': (47.22, 39.68)
        }
    ]
    
    for test_case in test_cases:
        predicted_time = predictor.predict(
            test_case['distance'],
            test_case['traffic_level'],
            test_case['hour'],
            test_case['day_of_week'],
            test_case['is_weekend'],
            test_case['start_coords'],
            test_case['end_coords']
        )
        
        print(f"   {test_case['name']}: {predicted_time:.1f} минут")
    
    print(f"\n✅ Обучение завершено успешно!")
    print(f"📊 Качество модели: MAE = {results['val_mae']:.2f} минут")

if __name__ == "__main__":
    main()
