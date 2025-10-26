#!/usr/bin/env python3
"""
Интегрированная система оптимизации маршрутов с ML предсказаниями
Объединяет существующую логику с новой ML моделью времени в пути
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from travel_time_predictor import TravelTimePredictor
from traffic_predictor import TrafficPredictor
import math
from datetime import datetime, timedelta
from typing import List, Dict, Any, Tuple, Optional

class MLRouteOptimizer:
    def __init__(self):
        """Инициализация ML системы оптимизации маршрутов"""
        self.travel_time_predictor = TravelTimePredictor()
        self.traffic_predictor = TrafficPredictor()
        
        # Загружаем обученные модели
        self._load_models()
    
    def _load_models(self):
        """Загружаем обученные модели"""
        print("🔄 Загружаем ML модели...")
        
        # Загружаем модель времени в пути
        if not self.travel_time_predictor.load_model():
            print("⚠️ Модель времени в пути не найдена, будет использоваться fallback")
        
        # Загружаем модель трафика
        if not self.traffic_predictor.load_model():
            print("⚠️ Модель трафика не найдена, будет использоваться fallback")
        
        print("✅ ML модели загружены")
    
    def haversine_distance(self, coord1: Tuple[float, float], coord2: Tuple[float, float]) -> float:
        """Рассчитываем расстояние между координатами в км с учетом реальных дорог (×1.2)"""
        if coord1 is None or coord2 is None:
            return 0.0
        
        lat1, lon1 = coord1
        lat2, lon2 = coord2
        
        # Радиус Земли в км
        R = 6371.0
        
        # Преобразуем в радианы
        lat1_rad = math.radians(lat1)
        lon1_rad = math.radians(lon1)
        lat2_rad = math.radians(lat2)
        lon2_rad = math.radians(lon2)
        
        # Разности координат
        dlat = lat2_rad - lat1_rad
        dlon = lon2_rad - lon1_rad
        
        # Формула Haversine
        a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))
        
        # Умножаем на 1.2 для учета реальных дорог (повороты, объезды)
        return R * c * 1.2
    
    def calculate_travel_time_ml(self, coord1: Tuple[float, float], coord2: Tuple[float, float], 
                                current_time: datetime) -> float:
        """Рассчитываем время в пути с использованием ML"""
        
        # Рассчитываем расстояние
        distance = self.haversine_distance(coord1, coord2)
        
        if distance == 0:
            return 0.0
        
        # Получаем уровень трафика
        traffic_level = self.traffic_predictor.predict_traffic_level(coord2, current_time)
        
        # Предсказываем время в пути с помощью ML
        travel_time = self.travel_time_predictor.predict(
            distance=distance,
            traffic_level=traffic_level,
            hour=current_time.hour,
            day_of_week=current_time.weekday(),
            is_weekend=current_time.weekday() >= 5,
            start_coords=coord1,
            end_coords=coord2
        )
        
        return travel_time
    
    def optimize_route_simple_ml(self, addresses: List[str], start_time: Optional[datetime] = None) -> Dict[str, Any]:
        """Простая оптимизация маршрута с ML предсказаниями"""
        
        if not start_time:
            start_time = datetime.now()
        
        print(f"🚀 Начинаем ML оптимизацию маршрута для {len(addresses)} адресов")
        print(f"⏰ Время начала: {start_time.strftime('%H:%M')}")
        
        # Простой жадный алгоритм с ML предсказаниями
        route = []
        route_coords = []
        current_location = None
        current_time = start_time
        total_travel_time = 0
        
        remaining_addresses = addresses.copy()
        
        while remaining_addresses:
            best_address = None
            best_time = float('inf')
            best_coords = None
            
            for addr in remaining_addresses:
                # Получаем координаты (в реальной системе здесь был бы geocoding)
                coords = self._mock_geocode(addr)
                
                # Рассчитываем время в пути с ML
                travel_time = self.calculate_travel_time_ml(current_location, coords, current_time)
                
                if travel_time < best_time:
                    best_time = travel_time
                    best_address = addr
                    best_coords = coords
            
            # Добавляем лучшую точку в маршрут
            route.append(best_address)
            route_coords.append(best_coords)
            remaining_addresses.remove(best_address)
            
            # Обновляем текущее местоположение и время
            current_location = best_coords
            current_time += timedelta(minutes=best_time)
            total_travel_time += best_time
            
            print(f"📍 Добавлена точка: {best_address}")
            print(f"   Время в пути: {best_time:.1f} минут")
            print(f"   Общее время: {total_travel_time:.1f} минут")
        
        # Создаем результат
        result = {
            "route": route,
            "route_coords": route_coords,
            "total_travel_time": total_travel_time,
            "estimated_completion": current_time,
            "optimization_method": "ML_Greedy"
        }
        
        print(f"\n✅ ML оптимизация завершена!")
        print(f"📊 Общее время маршрута: {total_travel_time:.1f} минут")
        print(f"🏁 Ожидаемое завершение: {current_time.strftime('%H:%M')}")
        
        return result
    
    def optimize_route_with_meetings_ml(self, addresses: List[str], meetings: List[Dict[str, Any]], 
                                      start_time: Optional[datetime] = None) -> Dict[str, Any]:
        """Оптимизация маршрута с встречами и ML предсказаниями"""
        
        if not start_time:
            start_time = datetime.now()
        
        print(f"🚀 Начинаем ML оптимизацию маршрута с встречами")
        print(f"📍 Адресов: {len(addresses)}")
        print(f"🤝 Встреч: {len(meetings)}")
        print(f"⏰ Время начала: {start_time.strftime('%H:%M')}")
        
        # Сортируем встречи по приоритету и времени
        sorted_meetings = sorted(meetings, key=lambda m: (m.get('priority', 0), m['start_time']))
        
        route = []
        route_coords = []
        current_location = None
        current_time = start_time
        total_travel_time = 0
        successful_meetings = 0
        
        for meeting in sorted_meetings:
            meeting_coords = self._mock_geocode(meeting['address'])
            
            # Предсказываем время в пути с ML
            travel_time = self.calculate_travel_time_ml(current_location, meeting_coords, current_time)
            
            # Рассчитываем время прибытия
            arrival_time = current_time + timedelta(minutes=travel_time)
            
            # Парсим время встречи
            meeting_start = self._parse_time(meeting['start_time'])
            meeting_end = self._parse_time(meeting['end_time'])
            
            print(f"\n🤝 Обрабатываем встречу: {meeting['title']}")
            print(f"   Время встречи: {meeting['start_time']} - {meeting['end_time']}")
            print(f"   Предсказанное время в пути: {travel_time:.1f} минут")
            print(f"   Время прибытия: {arrival_time.strftime('%H:%M')}")
            
            # Проверяем, успеваем ли на встречу
            if arrival_time <= meeting_start:
                # Успеваем - добавляем в маршрут
                route.append(meeting['address'])
                route_coords.append(meeting_coords)
                
                current_location = meeting_coords
                current_time = meeting_end  # Время после встречи
                total_travel_time += travel_time
                successful_meetings += 1
                
                print(f"   ✅ Успеваем на встречу!")
            else:
                print(f"   ❌ Не успеваем на встречу (опоздание на {(arrival_time - meeting_start).total_seconds()/60:.1f} минут)")
        
        # Добавляем оставшиеся адреса
        remaining_addresses = [addr for addr in addresses if addr not in route]
        
        if remaining_addresses:
            print(f"\n📍 Добавляем оставшиеся адреса: {len(remaining_addresses)}")
            
            for addr in remaining_addresses:
                coords = self._mock_geocode(addr)
                travel_time = self.calculate_travel_time_ml(current_location, coords, current_time)
                
                route.append(addr)
                route_coords.append(coords)
                
                current_location = coords
                current_time += timedelta(minutes=travel_time)
                total_travel_time += travel_time
                
                print(f"   📍 {addr}: {travel_time:.1f} минут")
        
        # Создаем результат
        result = {
            "route": route,
            "route_coords": route_coords,
            "total_travel_time": total_travel_time,
            "estimated_completion": current_time,
            "successful_meetings": successful_meetings,
            "total_meetings": len(meetings),
            "optimization_method": "ML_Meetings"
        }
        
        print(f"\n✅ ML оптимизация с встречами завершена!")
        print(f"📊 Общее время маршрута: {total_travel_time:.1f} минут")
        print(f"🤝 Успешных встреч: {successful_meetings}/{len(meetings)}")
        print(f"🏁 Ожидаемое завершение: {current_time.strftime('%H:%M')}")
        
        return result
    
    def _mock_geocode(self, address: str) -> Tuple[float, float]:
        """Моковая функция геокодирования для демонстрации"""
        # В реальной системе здесь был бы вызов Yandex Maps API
        # Для демонстрации возвращаем случайные координаты в Ростове-на-Дону
        
        import random
        
        # Границы Ростова-на-Дону
        lat = random.uniform(47.15, 47.35)
        lon = random.uniform(39.65, 39.75)
        
        return (lat, lon)
    
    def _parse_time(self, time_str: str) -> datetime:
        """Парсим время из строки"""
        hour, minute = map(int, time_str.split(':'))
        return datetime.now().replace(hour=hour, minute=minute, second=0, microsecond=0)

def main():
    """Демонстрация работы ML системы оптимизации"""
    print("🤖 Демонстрация ML системы оптимизации маршрутов")
    print("=" * 60)
    
    # Создаем оптимизатор
    optimizer = MLRouteOptimizer()
    
    # Тестовые данные
    addresses = [
        "ул. Большая Садовая, 1",
        "пр. Буденновский, 50",
        "ул. Красноармейская, 100",
        "пр. Ворошиловский, 25"
    ]
    
    meetings = [
        {
            "title": "Встреча с клиентом",
            "address": "ул. Большая Садовая, 1",
            "start_time": "14:00",
            "end_time": "15:00",
            "priority": 1
        },
        {
            "title": "Презентация проекта",
            "address": "пр. Буденновский, 50",
            "start_time": "16:00",
            "end_time": "17:00",
            "priority": 2
        }
    ]
    
    # Тестируем простую оптимизацию
    print("\n🚀 Тест 1: Простая оптимизация")
    result1 = optimizer.optimize_route_simple_ml(addresses)
    
    # Тестируем оптимизацию с встречами
    print("\n🚀 Тест 2: Оптимизация с встречами")
    result2 = optimizer.optimize_route_with_meetings_ml(addresses, meetings)
    
    print(f"\n📊 Сравнение результатов:")
    print(f"   Простая оптимизация: {result1['total_travel_time']:.1f} минут")
    print(f"   С встречами: {result2['total_travel_time']:.1f} минут")
    print(f"   Успешных встреч: {result2['successful_meetings']}/{result2['total_meetings']}")

if __name__ == "__main__":
    main()
