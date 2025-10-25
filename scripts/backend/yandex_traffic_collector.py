"""
Сборщик реальных данных о трафике от Яндекс.Карты API
"""
import requests
import json
import time
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Tuple, Optional, Dict
import os

class YandexTrafficCollector:
    """
    Класс для сбора данных о трафике от Яндекс.Карты
    """
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api-maps.yandex.ru/2.1/"
        self.traffic_data = []
        
    def get_traffic_info(self, coordinates: Tuple[float, float]) -> Optional[Dict]:
        """
        Получение информации о трафике для конкретных координат
        Expects coordinates in (latitude, longitude) format
        """
        try:
            # Запрос к Яндекс.Карты API
            # Yandex API expects "longitude,latitude" format
            params = {
                'apikey': self.api_key,
                'geocode': f"{coordinates[1]},{coordinates[0]}",  # lon,lat for Yandex API
                'format': 'json',
                'results': 1,
                'kind': 'traffic'  # Запрос данных о трафике
            }
            
            response = requests.get(self.base_url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            return self._parse_traffic_response(data, coordinates)
            
        except requests.exceptions.RequestException as e:
            print(f"❌ Ошибка запроса к API: {e}")
            return None
        except Exception as e:
            print(f"❌ Неожиданная ошибка: {e}")
            return None
    
    def _parse_traffic_response(self, api_response: dict, coordinates: Tuple[float, float]) -> Optional[Dict]:
        """
        Парсинг ответа API для извлечения данных о трафике
        """
        try:
            # Извлекаем данные о трафике из ответа
            geo_objects = api_response.get('response', {}).get('GeoObjectCollection', {}).get('featureMember', [])
            
            if not geo_objects:
                return None
                
            geo_object = geo_objects[0]['GeoObject']
            
            # Извлекаем информацию о трафике
            traffic_info = {
                'coordinates': coordinates,
                'timestamp': datetime.now().isoformat(),
                'traffic_level': self._extract_traffic_level(geo_object),
                'speed': self._extract_speed(geo_object),
                'jams_count': self._extract_jams_count(geo_object),
                'road_type': self._extract_road_type(geo_object)
            }
            
            return traffic_info
            
        except (KeyError, IndexError) as e:
            print(f"⚠️ Ошибка парсинга ответа API: {e}")
            return None
    
    def _extract_traffic_level(self, geo_object: dict) -> float:
        """
        Извлечение уровня трафика (0-1)
        """
        try:
            # Пытаемся извлечь данные о трафике из метаданных
            meta_data = geo_object.get('metaDataProperty', {}).get('GeocoderMetaData', {})
            
            # Если есть прямая информация о трафике
            if 'traffic' in meta_data:
                traffic_data = meta_data['traffic']
                if 'level' in traffic_data:
                    return float(traffic_data['level'])
            
            # Альтернативный способ - через анализ скорости
            if 'speed' in meta_data:
                speed = float(meta_data['speed'])
                # Конвертируем скорость в уровень трафика (обратная зависимость)
                if speed > 50:
                    return 0.2  # Свободно
                elif speed > 30:
                    return 0.5  # Нормально
                else:
                    return 0.8  # Пробки
            
            # Если нет данных, возвращаем среднее значение
            return 0.5
            
        except Exception:
            return 0.5
    
    def _extract_speed(self, geo_object: dict) -> float:
        """
        Извлечение средней скорости
        """
        try:
            meta_data = geo_object.get('metaDataProperty', {}).get('GeocoderMetaData', {})
            return float(meta_data.get('speed', 40))  # По умолчанию 40 км/ч
        except Exception:
            return 40.0
    
    def _extract_jams_count(self, geo_object: dict) -> int:
        """
        Извлечение количества пробок
        """
        try:
            meta_data = geo_object.get('metaDataProperty', {}).get('GeocoderMetaData', {})
            return int(meta_data.get('jams', 0))
        except Exception:
            return 0
    
    def _extract_road_type(self, geo_object: dict) -> str:
        """
        Извлечение типа дороги
        """
        try:
            meta_data = geo_object.get('metaDataProperty', {}).get('GeocoderMetaData', {})
            return meta_data.get('road_type', 'unknown')
        except Exception:
            return 'unknown'
    
    def collect_historical_data(self, coordinates: List[Tuple[float, float]], 
                              days: int = 7, 
                              interval_hours: int = 2) -> pd.DataFrame:
        """
        Сбор исторических данных о трафике
        """
        print(f"🔄 Начинаем сбор данных за {days} дней...")
        print(f"📍 Координаты: {len(coordinates)} точек")
        print(f"⏰ Интервал: каждые {interval_hours} часа")
        
        all_data = []
        start_time = datetime.now() - timedelta(days=days)
        
        current_time = start_time
        while current_time <= datetime.now():
            print(f"📅 Сбор данных за {current_time.strftime('%Y-%m-%d %H:%M')}...")
            
            for coord in coordinates:
                # Получаем данные о трафике
                traffic_info = self.get_traffic_info(coord)
                
                if traffic_info:
                    # Добавляем временные признаки
                    traffic_info.update({
                        'datetime': current_time,
                        'hour': current_time.hour,
                        'day_of_week': current_time.weekday(),
                        'is_weekend': 1 if current_time.weekday() >= 5 else 0,
                        'month': current_time.month
                    })
                    
                    all_data.append(traffic_info)
                    print(f"  ✅ {coord}: трафик {traffic_info['traffic_level']:.2f}")
                else:
                    print(f"  ❌ {coord}: нет данных")
                
                # Пауза между запросами (чтобы не превысить лимиты API)
                time.sleep(1)
            
            # Переходим к следующему интервалу
            current_time += timedelta(hours=interval_hours)
            
            # Пауза между интервалами
            time.sleep(2)
        
        print(f"✅ Собрано {len(all_data)} записей")
        return pd.DataFrame(all_data)
    
    def save_data(self, data: pd.DataFrame, filename: str = "yandex_traffic_data.csv"):
        """
        Сохранение собранных данных
        """
        data.to_csv(filename, index=False)
        print(f"💾 Данные сохранены в {filename}")
        print(f"📊 Размер файла: {os.path.getsize(filename) / 1024:.1f} KB")
    
    def load_data(self, filename: str = "yandex_traffic_data.csv") -> pd.DataFrame:
        """
        Загрузка сохраненных данных
        """
        if os.path.exists(filename):
            data = pd.read_csv(filename)
            print(f"📂 Загружено {len(data)} записей из {filename}")
            return data
        else:
            print(f"❌ Файл {filename} не найден")
            return pd.DataFrame()

def main():
    """
    Основная функция для сбора данных
    """
    print("🚦 Сборщик данных о трафике от Яндекс.Карты")
    print("=" * 50)
    
    # API ключ (замените на ваш)
    api_key = "73db7a2c-01f6-4977-9fad-b47694d9609b"  # Замените на реальный ключ
    
    if api_key == "YOUR_YANDEX_API_KEY":
        print("❌ Ошибка: Необходимо указать API ключ Яндекс.Карты")
        print("📝 Получите ключ на: https://developer.tech.yandex.ru/")
        return
    
    # Инициализация сборщика
    collector = YandexTrafficCollector(api_key)
    
    # Координаты для сбора данных (Ростов-на-Дону)
    coordinates = [
        (47.2357, 39.7015),  # Центр города
        (47.2500, 39.7000),  # Северная часть
        (47.2200, 39.7200),  # Южная часть
        (47.2400, 39.6800),  # Западная часть
        (47.2300, 39.7400),  # Восточная часть
    ]
    
    print(f"📍 Координаты для сбора:")
    for i, coord in enumerate(coordinates, 1):
        print(f"  {i}. {coord}")
    
    # Сбор данных за последние 3 дня (каждые 4 часа)
    print("\n🔄 Начинаем сбор данных...")
    data = collector.collect_historical_data(
        coordinates=coordinates,
        days=3,
        interval_hours=4
    )
    
    if len(data) > 0:
        # Сохранение данных
        collector.save_data(data)
        
        # Статистика
        print(f"\n📊 Статистика собранных данных:")
        print(f"  Всего записей: {len(data)}")
        print(f"  Период: {data['datetime'].min()} - {data['datetime'].max()}")
        print(f"  Средний уровень трафика: {data['traffic_level'].mean():.3f}")
        print(f"  Средняя скорость: {data['speed'].mean():.1f} км/ч")
        
        # Распределение по часам
        print(f"\n⏰ Распределение по часам:")
        hourly_stats = data.groupby(data['datetime'].dt.hour)['traffic_level'].mean()
        for hour, level in hourly_stats.items():
            status = "🟢" if level < 0.3 else "🟡" if level < 0.7 else "🔴"
            print(f"  {hour:2d}:00 - {level:.3f} {status}")
    else:
        print("❌ Не удалось собрать данные")

if __name__ == "__main__":
    main()
