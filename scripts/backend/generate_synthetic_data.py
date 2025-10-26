#!/usr/bin/env python3

import random
import numpy as np
import pandas as pd
import json
from datetime import datetime
import os

class SyntheticTripDataGenerator:
    def __init__(self):
        # Границы Ростова-на-Дону и окрестностей
        self.rostov_bounds = {
            'min_lat': 47.15,  # Южная граница
            'max_lat': 47.35,  # Северная граница
            'min_lon': 39.65,  # Западная граница
            'max_lon': 39.75   # Восточная граница
        }
        
        # Параметры для генерации
        self.base_speed = 40  # км/ч базовая скорость
        self.rush_hour_factor = 0.6  # Снижение скорости в пробках
        self.weekend_factor = 1.3  # Увеличение скорости в выходные
        self.night_factor = 1.2  # Увеличение скорости ночью
        
        # Загруженные часы
        self.rush_hours = {
            'morning': (7, 9),    # 7-9 утра
            'lunch': (13, 14),    # 13-14 обед
            'evening': (17, 19)   # 17-19 вечер
        }
    
    def generate_random_coordinates(self):
        """Генерируем случайные координаты в пределах Ростова-на-Дону"""
        lat = random.uniform(self.rostov_bounds['min_lat'], self.rostov_bounds['max_lat'])
        lon = random.uniform(self.rostov_bounds['min_lon'], self.rostov_bounds['max_lon'])
        return (lat, lon)
    
    def calculate_distance(self, start_coords, end_coords):
        """Рассчитываем расстояние между координатами в км"""
        lat_diff = abs(start_coords[0] - end_coords[0])
        lon_diff = abs(start_coords[1] - end_coords[1])
        
        # Упрощенная формула расстояния (111 км на градус)
        distance = np.sqrt(lat_diff**2 + lon_diff**2) * 111
        
        # Добавляем случайность для реалистичности
        distance *= random.uniform(0.8, 1.2)
        
        return max(0.5, distance)  # Минимум 0.5 км
    
    def is_rush_hour(self, hour):
        """Определяем загруженные часы"""
        for rush_type, (start_hour, end_hour) in self.rush_hours.items():
            if start_hour <= hour <= end_hour:
                return True, rush_type
        return False, 'normal'
    
    def calculate_travel_time(self, distance, hour, day_of_week, is_rush_hour, is_weekend):
        """Рассчитываем время в пути в минутах"""
        
        # Базовая скорость
        speed = self.base_speed
        
        # Корректировки скорости
        if is_rush_hour:
            speed *= self.rush_hour_factor  # Снижаем скорость в пробках
        
        if is_weekend:
            speed *= self.weekend_factor  # Выходные менее загружены
        
        # Ночные часы (22-6) - свободнее
        if 22 <= hour or hour <= 6:
            speed *= self.night_factor
        
        # Случайные колебания
        speed *= random.uniform(0.9, 1.1)
        
        # Время в минутах
        travel_time = (distance / speed) * 60
        
        return travel_time
    
    def calculate_traffic_level(self, hour, day_of_week, is_rush_hour, is_weekend):
        """Рассчитываем уровень трафика (0-1)"""
        
        base_traffic = 0.3
        
        # Загруженные часы
        if is_rush_hour:
            if 7 <= hour <= 9:      # Утренние пробки
                base_traffic = 0.8
            elif 13 <= hour <= 14:  # Обеденные пробки
                base_traffic = 0.6
            elif 17 <= hour <= 19:  # Вечерние пробки
                base_traffic = 0.9
        
        # Выходные менее загружены
        if is_weekend:
            base_traffic *= 0.7
        
        # Ночные часы
        if 22 <= hour or hour <= 6:
            base_traffic *= 0.3
        
        # Случайные колебания
        noise = random.uniform(-0.1, 0.1)
        traffic_level = max(0, min(1, base_traffic + noise))
        
        return traffic_level
    
    def generate_single_trip(self):
        """Генерируем одну поездку"""
        
        # 1. Случайные координаты
        start_coords = self.generate_random_coordinates()
        end_coords = self.generate_random_coordinates()
        
        # Избегаем одинаковых координат
        while start_coords == end_coords:
            end_coords = self.generate_random_coordinates()
        
        # 2. Случайное время
        hour = random.randint(0, 23)
        day_of_week = random.randint(0, 6)  # 0=понедельник, 6=воскресенье
        
        # 3. Определяем загруженность
        is_rush_hour, rush_type = self.is_rush_hour(hour)
        is_weekend = day_of_week >= 5
        
        # 4. Рассчитываем расстояние
        distance = self.calculate_distance(start_coords, end_coords)
        
        # 5. Рассчитываем время в пути
        travel_time = self.calculate_travel_time(
            distance, hour, day_of_week, is_rush_hour, is_weekend
        )
        
        # 6. Уровень трафика
        traffic_level = self.calculate_traffic_level(
            hour, day_of_week, is_rush_hour, is_weekend
        )
        
        return {
            'start_coordinates': start_coords,
            'end_coordinates': end_coords,
            'actual_travel_time': round(travel_time, 1),
            'distance': round(distance, 2),
            'hour': hour,
            'day_of_week': day_of_week,
            'is_weekend': is_weekend,
            'is_rush_hour': is_rush_hour,
            'rush_type': rush_type,
            'traffic_level': round(traffic_level, 2)
        }
    
    def generate_dataset(self, num_trips=5000):
        """Генерируем датасет"""
        print(f"Начинаем генерацию {num_trips} поездок...")
        
        trips = []
        
        for i in range(num_trips):
            trip = self.generate_single_trip()
            trips.append(trip)
            
            # Прогресс
            if (i + 1) % 500 == 0:
                print(f"✅ Сгенерировано {i + 1} поездок...")
        
        print(f"🎉 Генерация завершена! Создано {len(trips)} поездок.")
        return trips
    
    def save_to_files(self, trips, base_filename='synthetic_trip_data'):
        """Сохраняем данные в разные форматы"""
        
        # Создаем DataFrame
        df = pd.DataFrame(trips)
        
        # Сохраняем в CSV
        csv_filename = f"{base_filename}.csv"
        df.to_csv(csv_filename, index=False)
        print(f"📄 Сохранено в CSV: {csv_filename}")
        
        # Сохраняем в JSON
        json_filename = f"{base_filename}.json"
        with open(json_filename, 'w', encoding='utf-8') as f:
            json.dump(trips, f, ensure_ascii=False, indent=2)
        print(f"📄 Сохранено в JSON: {json_filename}")
        

        print(f"\n📊 Статистика датасета:")
        print(f"   Всего поездок: {len(trips)}")
        print(f"   Среднее время в пути: {df['actual_travel_time'].mean():.1f} минут")
        print(f"   Среднее расстояние: {df['distance'].mean():.1f} км")
        print(f"   Средний уровень трафика: {df['traffic_level'].mean():.2f}")
        print(f"   Поездок в загруженные часы: {df['is_rush_hour'].sum()}")
        print(f"   Поездок в выходные: {df['is_weekend'].sum()}")
        
        return df

def main():
    """Основная функция"""
    print("🏭 Генератор синтетических данных о поездках")
    print("=" * 50)
    
    # Создаем генератор
    generator = SyntheticTripDataGenerator()
    
    # Генерируем 5000 поездок
    trips = generator.generate_dataset(5000)
    
    # Сохраняем в файлы
    df = generator.save_to_files(trips)
    
    # Показываем примеры
    print(f"\n🔍 Примеры сгенерированных данных:")
    print(df.head(10).to_string(index=False))
    
    print(f"\n✅ Генерация завершена успешно!")
    print(f"📁 Файлы созданы в текущей директории")

if __name__ == "__main__":
    main()
