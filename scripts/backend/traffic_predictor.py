"""
ML модуль для предсказания трафика
Работает параллельно с существующей логикой
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from datetime import datetime
import joblib
import os
from typing import List, Tuple, Optional

class TrafficPredictor:
    """
    ML модель для предсказания уровня трафика
    """
    def __init__(self):
        self.model = RandomForestRegressor(n_estimators=3000, random_state=42, warm_start=True)
        self.scaler = StandardScaler()
        self.is_trained = False
        self.model_path = "models/traffic_model.pkl"
        self.scaler_path = "models/traffic_scaler.pkl"
        
        # Пытаемся загрузить существующую модель
        self.load_model()
    
    def extract_features(self, coordinates: Tuple[float, float], datetime_obj: datetime) -> dict:
        """
        Извлечение признаков для ML модели (только те, что используются в обучении)
        """
        # Временные признаки
        hour = datetime_obj.hour
        day_of_week = datetime_obj.weekday()
        is_weekend = 1 if day_of_week >= 5 else 0
        month = datetime_obj.month
        
        # Определяем тип местности по координатам
        # coordinates: (latitude, longitude)
        center_coords = (47.2357, 39.7015)  # (lat, lon) для Ростова-на-Дону
        distance_to_center = np.sqrt(
            (coordinates[0] - center_coords[0])**2 + 
            (coordinates[1] - center_coords[1])**2
        )
        
        # Определяем тип местности
        # coordinates format: (latitude, longitude)
        if distance_to_center < 0.01:
            coord_type = 0  # center
        elif coordinates[0] > center_coords[0]:
            coord_type = 1  # north (latitude increases)
        elif coordinates[0] < center_coords[0]:
            coord_type = 2  # south (latitude decreases)
        elif coordinates[1] < center_coords[1]:
            coord_type = 3  # west (longitude decreases)
        else:
            coord_type = 4  # east (longitude increases)
        
        return {
            'hour': hour,
            'day_of_week': day_of_week,
            'is_weekend': is_weekend,
            'month': month,
            'coord_type_encoded': coord_type
        }
    
    def generate_synthetic_training_data(self, coordinates: List[Tuple[float, float]]) -> pd.DataFrame:
        """
        Генерация синтетических данных для обучения модели
        (В реальном проекте здесь был бы сбор данных от Яндекс.Карты)
        """
        data = []
        
        # Генерируем данные за последние 30 дней
        for day in range(30):
            current_date = datetime.now() - pd.Timedelta(days=day)
            
            for hour in range(24):
                for coord in coordinates:
                    # Симуляция паттернов трафика
                    base_traffic = 0.3
                    
                    # Пиковые часы (8-10, 17-19)
                    if hour in [8, 9, 17, 18]:
                        base_traffic += 0.4
                    
                    # Выходные менее загружены
                    if current_date.weekday() >= 5:
                        base_traffic -= 0.2
                    
                    # Случайные колебания
                    noise = np.random.normal(0, 0.1)
                    traffic_level = max(0, min(1, base_traffic + noise))
                    
                    features = self.extract_features(coord, current_date.replace(hour=hour))
                    features['traffic_level'] = traffic_level
                    data.append(features)
        
        return pd.DataFrame(data)
    
    def train_model(self, training_data: pd.DataFrame):
        """
        Обучение модели на реальных данных
        """
        # Подготовка признаков
        feature_columns = ['hour', 'day_of_week', 'is_weekend', 'month']
        
        # Добавляем coord_type как числовой признак
        if 'coord_type' in training_data.columns:
            coord_type_mapping = {'center': 0, 'north': 1, 'south': 2, 'west': 3, 'east': 4}
            training_data['coord_type_encoded'] = training_data['coord_type'].map(coord_type_mapping)
            feature_columns.append('coord_type_encoded')
        
        X = training_data[feature_columns]
        y = training_data['traffic_level']
        
        # Разделение на train/validation
        from sklearn.model_selection import train_test_split
        X_train, X_val, y_train, y_val = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=None
        )
        
        # Нормализация
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_val_scaled = self.scaler.transform(X_val)
        
        # Обучение Random Forest с промежуточными результатами
        from sklearn.ensemble import RandomForestRegressor
        from sklearn.metrics import mean_squared_error
        
        # Создаем модель с регуляризацией
        self.model = RandomForestRegressor(
            n_estimators=150,  # Начинаем с 150
            random_state=42,
            warm_start=True,
            n_jobs=1,
            # Регуляризация
            max_depth=8,  # Ограничиваем глубину
            min_samples_split=10,  # Минимум для разделения
            min_samples_leaf=5,  # Минимум в листе
            max_features='sqrt',  # Квадратный корень от количества признаков
            bootstrap=True,  # Bootstrap sampling
            oob_score=True  # Out-of-bag score
        )
        
        print(f"Деревья\tTrain Loss\tVal Loss\tOOB Score\tПримеры предсказаний")
        print("-" * 90)
        
        # Обучаем каждые 150 деревьев до 3000
        for n_trees in range(150, 3001, 150):
            self.model.n_estimators = n_trees
            self.model.fit(X_train_scaled, y_train)
            
            # Предсказания
            train_pred = self.model.predict(X_train_scaled)
            val_pred = self.model.predict(X_val_scaled)
            
            # Loss (MSE)
            train_loss = mean_squared_error(y_train, train_pred)
            val_loss = mean_squared_error(y_val, val_pred)
            
            # OOB Score (Out-of-bag score)
            oob_score = self.model.oob_score_ if hasattr(self.model, 'oob_score_') else 0.0
            
            # Примеры предсказаний (первые 3 из validation)
            examples = []
            for i in range(min(3, len(val_pred))):
                actual = y_val.iloc[i]
                predicted = val_pred[i]
                examples.append(f"{actual:.3f}→{predicted:.3f}")
            
            print(f"{n_trees}\t{train_loss:.4f}\t\t{val_loss:.4f}\t\t{oob_score:.4f}\t\t{', '.join(examples)}")
        
        self.is_trained = True
        
        # Сохранение модели
        self.save_model()
        
        return self.model.score(X_train_scaled, y_train), self.model.score(X_val_scaled, y_val)
    
    def predict_traffic_level(self, coordinates: Tuple[float, float], datetime_obj: datetime) -> float:
        """
        Предсказание уровня трафика (РЕГРЕССИЯ 0-1)
        где 0.0 = свободно, 0.5 = нормально, 1.0 = пробки
        """
        if not self.is_trained:
            # Если модель не обучена, возвращаем базовое предсказание
            return self._get_basic_traffic_prediction(datetime_obj)
        
        # Извлечение признаков
        features = self.extract_features(coordinates, datetime_obj)
        
        # Создаем DataFrame с правильными именами колонок
        import pandas as pd
        feature_df = pd.DataFrame([features])
        
        # Нормализация
        features_scaled = self.scaler.transform(feature_df)
        
        # Предсказание
        traffic_level = self.model.predict(features_scaled)[0]
        
        # Ограничение от 0 до 1
        return max(0, min(1, traffic_level))
    
    def _get_basic_traffic_prediction(self, datetime_obj: datetime) -> float:
        """
        Базовое предсказание трафика без ML
        """
        hour = datetime_obj.hour
        day_of_week = datetime_obj.weekday()
        
        # Простая эвристика
        base_traffic = 0.3
        
        # Пиковые часы
        if hour in [8, 9, 17, 18]:
            base_traffic += 0.4
        
        # Выходные
        if day_of_week >= 5:
            base_traffic -= 0.2
        
        return max(0, min(1, base_traffic))
    
    def save_model(self):
        """
        Сохранение обученной модели
        """
        os.makedirs("models", exist_ok=True)
        joblib.dump(self.model, self.model_path)
        joblib.dump(self.scaler, self.scaler_path)
    
    def load_model(self):
        """
        Загрузка существующей модели
        """
        try:
            if os.path.exists(self.model_path) and os.path.exists(self.scaler_path):
                self.model = joblib.load(self.model_path)
                self.scaler = joblib.load(self.scaler_path)
                self.is_trained = True
                print("✅ Загружена существующая ML модель")
        except Exception as e:
            print(f"⚠️ Не удалось загрузить модель: {e}")
            self.is_trained = False
    
    def force_retrain(self):
        """
        Принудительное переобучение модели
        """
        self.is_trained = False
        print("🔄 Принудительное переобучение модели...")

# Глобальный экземпляр для использования в API
traffic_predictor = TrafficPredictor()
