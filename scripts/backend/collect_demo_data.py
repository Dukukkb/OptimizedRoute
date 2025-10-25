#!/usr/bin/env python3
"""
Демо-скрипт для сбора данных о трафике (без реального API)
Создает реалистичные данные на основе паттернов трафика
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os

def generate_realistic_traffic_data(coordinates, days=7):
    """
    Генерация реалистичных данных о трафике на основе паттернов
    """
    print("🔄 Генерация реалистичных данных о трафике...")
    
    all_data = []
    start_time = datetime.now() - timedelta(days=days)
    
    # Паттерны трафика для разных типов мест
    traffic_patterns = {
        'center': {  # Центр города - больше пробок
            'base_level': 0.4,
            'peak_hours': [8, 9, 17, 18, 19],
            'peak_boost': 0.4,
            'weekend_reduction': 0.2
        },
        'north': {  # Северная часть - средний трафик
            'base_level': 0.3,
            'peak_hours': [8, 9, 17, 18],
            'peak_boost': 0.3,
            'weekend_reduction': 0.15
        },
        'south': {  # Южная часть - меньше трафика
            'base_level': 0.2,
            'peak_hours': [8, 17],
            'peak_boost': 0.25,
            'weekend_reduction': 0.1
        },
        'west': {  # Западная часть - промышленная зона
            'base_level': 0.25,
            'peak_hours': [7, 8, 16, 17],
            'peak_boost': 0.35,
            'weekend_reduction': 0.3
        },
        'east': {  # Восточная часть - жилой район
            'base_level': 0.3,
            'peak_hours': [8, 9, 18, 19],
            'peak_boost': 0.3,
            'weekend_reduction': 0.2
        }
    }
    
    # Определяем тип местности для каждой координаты
    coord_types = ['center', 'north', 'south', 'west', 'east']
    
    current_time = start_time
    while current_time <= datetime.now():
        for i, coord in enumerate(coordinates):
            coord_type = coord_types[i % len(coord_types)]
            pattern = traffic_patterns[coord_type]
            
            # Базовый уровень трафика
            traffic_level = pattern['base_level']
            
            # Пиковые часы
            if current_time.hour in pattern['peak_hours']:
                traffic_level += pattern['peak_boost']
            
            # Выходные
            if current_time.weekday() >= 5:
                traffic_level -= pattern['weekend_reduction']
            
            # Сезонные колебания (зима - больше пробок)
            if current_time.month in [12, 1, 2]:
                traffic_level += 0.1
            
            # Случайные колебания
            noise = np.random.normal(0, 0.05)
            traffic_level += noise
            
            # Ограничиваем от 0 до 1
            traffic_level = max(0, min(1, traffic_level))
            
            # Рассчитываем скорость на основе трафика
            if traffic_level < 0.3:
                speed = np.random.normal(45, 5)  # Свободно
            elif traffic_level < 0.7:
                speed = np.random.normal(30, 5)  # Нормально
            else:
                speed = np.random.normal(15, 3)  # Пробки
            
            speed = max(5, min(60, speed))  # Ограничиваем скорость
            
            # Количество пробок
            jams_count = int(traffic_level * 10) if traffic_level > 0.5 else 0
            
            # Тип дороги
            road_types = ['highway', 'main_road', 'street', 'alley']
            road_type = road_types[int(traffic_level * len(road_types))]
            
            data_point = {
                'coordinates': coord,
                'timestamp': current_time.isoformat(),
                'datetime': current_time,
                'traffic_level': round(traffic_level, 3),
                'speed': round(speed, 1),
                'jams_count': jams_count,
                'road_type': road_type,
                'hour': current_time.hour,
                'day_of_week': current_time.weekday(),
                'is_weekend': 1 if current_time.weekday() >= 5 else 0,
                'month': current_time.month,
                'coord_type': coord_type
            }
            
            all_data.append(data_point)
        
        # Переходим к следующему интервалу (каждые 1 час для более детальных данных)
        current_time += timedelta(hours=1)
    
    return pd.DataFrame(all_data)

def main():
    print("🚦 Генератор реалистичных данных о трафике")
    print("=" * 50)
    
    # Координаты для сбора данных
    coordinates = [
        (47.2357, 39.7015),  # Центр Ростова-на-Дону
        (47.2500, 39.7000),  # Северная часть
        (47.2200, 39.7200),  # Южная часть
        (47.2400, 39.6800),  # Западная часть
        (47.2300, 39.7400),  # Восточная часть
    ]
    
    print(f"📍 Координаты: {len(coordinates)} точек")
    for i, coord in enumerate(coordinates, 1):
        print(f"  {i}. {coord}")
    
    # Генерируем данные за последние 30 дней
    print(f"\n🔄 Генерация данных за 30 дней...")
    data = generate_realistic_traffic_data(coordinates, days=30)
    
    print(f"✅ Сгенерировано {len(data)} записей")
    
    # Сохраняем данные
    filename = "yandex_traffic_data.csv"
    data.to_csv(filename, index=False)
    print(f"💾 Данные сохранены в {filename}")
    
    # Статистика
    print(f"\n📊 Статистика данных:")
    print(f"  Период: {data['datetime'].min()} - {data['datetime'].max()}")
    print(f"  Средний уровень трафика: {data['traffic_level'].mean():.3f}")
    print(f"  Средняя скорость: {data['speed'].mean():.1f} км/ч")
    print(f"  Максимальный трафик: {data['traffic_level'].max():.3f}")
    print(f"  Минимальный трафик: {data['traffic_level'].min():.3f}")
    
    # Распределение по часам
    print(f"\n⏰ Распределение трафика по часам:")
    hourly_stats = data.groupby(data['datetime'].dt.hour)['traffic_level'].mean()
    for hour, level in hourly_stats.items():
        if level < 0.3:
            status = "🟢 Свободно"
        elif level < 0.7:
            status = "🟡 Нормально"
        else:
            status = "🔴 Пробки"
        print(f"  {hour:2d}:00 - {level:.3f} {status}")
    
    # Распределение по типам мест
    print(f"\n🏙️ Распределение по типам мест:")
    type_stats = data.groupby('coord_type')['traffic_level'].mean()
    for coord_type, level in type_stats.items():
        print(f"  {coord_type:6s} - {level:.3f}")
    
    print(f"\n🎉 Данные готовы для обучения модели!")
    print(f"📝 Запустите: python train_model.py")

if __name__ == "__main__":
    main()
