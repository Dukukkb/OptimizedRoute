from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import requests
import itertools
from math import radians, cos, sin, asin, sqrt
from datetime import datetime

# Импорт ML модуля
from traffic_predictor import traffic_predictor

# Загружаем обученную модель при запуске
print("🤖 Загрузка ML модели...")
try:
    traffic_predictor.load_model()
    if traffic_predictor.is_trained:
        print("✅ ML модель загружена успешно!")
    else:
        print("⚠️ ML модель не обучена, будет использоваться базовая логика")
except Exception as e:
    print(f"❌ Ошибка загрузки ML модели: {e}")
    print("💡 Запустите: python train_model.py")

app = FastAPI(title="Route Optimizer API")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Yandex Geocoder API configuration
YANDEX_GEOCODER_API_KEY = "73db7a2c-01f6-4977-9fad-b47694d9609b"
YANDEX_GEOCODER_URL = "https://geocode-maps.yandex.ru/1.x/"

class Meeting(BaseModel):
    id: str
    address: str
    title: str
    start_time: str  # Format: "HH:MM"
    end_time: str    # Format: "HH:MM"
    duration: int    # in minutes
    priority: str    # "high", "medium", "low"
    coordinates: Optional[tuple] = None

class ExcelLocation(BaseModel):
    object_number: str
    address: str
    latitude: float
    longitude: float
    work_start: str  # Format: "HH:MM"
    work_end: str    # Format: "HH:MM"
    lunch_start: str  # Format: "HH:MM"
    lunch_end: str   # Format: "HH:MM"
    client_level: str  # "VIP" or "Standart"

class OptimizeRequest(BaseModel):
    addresses: Optional[List[str]] = None
    addresses_with_time: Optional[List[dict]] = None
    meetings: Optional[List[Meeting]] = None
    locations: Optional[List[ExcelLocation]] = None  # Excel data with work hours and VIP status

class OptimizeResponse(BaseModel):
    optimized_addresses: List[str]
    total_distance: Optional[float] = None
    total_time: Optional[float] = None
    savings: Optional[dict] = None
    traffic_info: Optional[List[dict]] = None  # New field for traffic information
    meetings_schedule: Optional[List[dict]] = None  # New field for meeting schedule

def haversine_distance(coord1: tuple, coord2: tuple) -> float:
    """
    Calculate the great circle distance between two points 
    on the earth (specified in decimal degrees)
    Expects coordinates in (latitude, longitude) format
    Returns distance in meters, multiplied by 1.2 to account for real roads
    """
    lat1, lon1 = coord1
    lat2, lon2 = coord2
    
    # Convert decimal degrees to radians
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
    
    # Haversine formula
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a))
    
    # Radius of earth in meters
    r = 6371000
    
    # Multiply by 1.2 to account for real roads (turns, detours, etc.)
    return c * r * 1.2

def geocode_address(address: str) -> Optional[tuple]:
    """
    Geocode an address using Yandex Geocoder API
    Returns (latitude, longitude) tuple or None if geocoding fails
    """
    try:
        params = {
            "apikey": YANDEX_GEOCODER_API_KEY,
            "geocode": address,
            "format": "json",
            "results": 1
        }
        
        response = requests.get(YANDEX_GEOCODER_URL, params=params, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        geo_object = data["response"]["GeoObjectCollection"]["featureMember"]
        
        if not geo_object:
            return None
            
        pos = geo_object[0]["GeoObject"]["Point"]["pos"]
        lon, lat = map(float, pos.split())
        
        # Return (latitude, longitude) to match frontend format
        return (lat, lon)
    except Exception as e:
        print(f"Error geocoding address '{address}': {e}")
        return None

def calculate_route_distance(coordinates: List[tuple]) -> float:
    """
    Calculate total distance for a route given a list of coordinates
    """
    total_distance = 0
    for i in range(len(coordinates) - 1):
        total_distance += haversine_distance(coordinates[i], coordinates[i + 1])
    return total_distance

def get_traffic_aware_distance(coord1: tuple, coord2: tuple, current_time: datetime) -> float:
    """
    Расчет расстояния с учетом предсказания трафика
    """
    # Базовое расстояние
    base_distance = haversine_distance(coord1, coord2)
    
    # Предсказание трафика для начальной точки
    traffic_level = traffic_predictor.predict_traffic_level(coord1, current_time)
    
    # Корректировка с учетом трафика
    # traffic_level: 0 = свободно, 1 = пробки
    traffic_factor = 1.0 + traffic_level * 0.8  # +80% при пробках
    
    return base_distance * traffic_factor

def calculate_traffic_aware_route_distance(coordinates: List[tuple], current_time: datetime) -> float:
    """
    Расчет общего расстояния маршрута с учетом трафика
    """
    total_distance = 0
    for i in range(len(coordinates) - 1):
        distance = get_traffic_aware_distance(coordinates[i], coordinates[i + 1], current_time)
        total_distance += distance
    return total_distance

def optimize_route_greedy(addresses: List[str], coordinates: List[tuple]) -> tuple:
    """
    Optimize route using nearest neighbor (greedy) algorithm
    Returns (optimized_addresses, optimized_coordinates, total_distance)
    """
    if len(addresses) <= 2:
        distance = calculate_route_distance(coordinates) if len(coordinates) == 2 else 0
        return addresses, coordinates, distance
    
    # Start from the first address
    unvisited = list(range(1, len(addresses)))
    route = [0]
    current = 0
    
    while unvisited:
        # Find nearest unvisited address
        nearest = min(unvisited, key=lambda x: haversine_distance(coordinates[current], coordinates[x]))
        route.append(nearest)
        unvisited.remove(nearest)
        current = nearest
    
    optimized_addresses = [addresses[i] for i in route]
    optimized_coordinates = [coordinates[i] for i in route]
    total_distance = calculate_route_distance(optimized_coordinates)
    
    return optimized_addresses, optimized_coordinates, total_distance

def optimize_route_brute_force(addresses: List[str], coordinates: List[tuple]) -> tuple:
    """
    Optimize route using brute force (for small number of addresses)
    Returns (optimized_addresses, optimized_coordinates, total_distance)
    """
    if len(addresses) <= 2:
        distance = calculate_route_distance(coordinates) if len(coordinates) == 2 else 0
        return addresses, coordinates, distance
    
    # Keep first address fixed, permute the rest
    first_address = addresses[0]
    first_coord = coordinates[0]
    rest_addresses = addresses[1:]
    rest_coords = coordinates[1:]
    
    best_distance = float('inf')
    best_route = None
    
    # Try all permutations
    for perm in itertools.permutations(range(len(rest_addresses))):
        route_coords = [first_coord] + [rest_coords[i] for i in perm]
        distance = calculate_route_distance(route_coords)
        
        if distance < best_distance:
            best_distance = distance
            best_route = [first_address] + [rest_addresses[i] for i in perm]
    
    optimized_coordinates = [first_coord] + [rest_coords[i] for i in perm]
    
    return best_route, optimized_coordinates, best_distance

def optimize_route_greedy_with_traffic(addresses: List[str], coordinates: List[tuple], current_time: datetime) -> tuple:
    """
    Жадный алгоритм с учетом трафика
    """
    if len(addresses) <= 2:
        distance = calculate_traffic_aware_route_distance(coordinates, current_time) if len(coordinates) == 2 else 0
        return addresses, coordinates, distance
    
    # Начинаем с первого адреса
    unvisited = list(range(1, len(addresses)))
    route = [0]
    current = 0
    
    while unvisited:
        # Находим ближайший адрес с учетом трафика
        nearest = min(unvisited, key=lambda x: get_traffic_aware_distance(
            coordinates[current], coordinates[x], current_time
        ))
        route.append(nearest)
        unvisited.remove(nearest)
        current = nearest
    
    optimized_addresses = [addresses[i] for i in route]
    optimized_coordinates = [coordinates[i] for i in route]
    total_distance = calculate_traffic_aware_route_distance(optimized_coordinates, current_time)
    
    return optimized_addresses, optimized_coordinates, total_distance

def optimize_route_brute_force_with_traffic(addresses: List[str], coordinates: List[tuple], current_time: datetime) -> tuple:
    """
    Полный перебор с учетом трафика
    """
    if len(addresses) <= 2:
        distance = calculate_traffic_aware_route_distance(coordinates, current_time) if len(coordinates) == 2 else 0
        return addresses, coordinates, distance
    
    # Фиксируем первый адрес, перебираем остальные
    first_address = addresses[0]
    first_coord = coordinates[0]
    rest_addresses = addresses[1:]
    rest_coords = coordinates[1:]
    
    best_distance = float('inf')
    best_route = None
    
    # Перебираем все перестановки
    for perm in itertools.permutations(range(len(rest_addresses))):
        route_coords = [first_coord] + [rest_coords[i] for i in perm]
        distance = calculate_traffic_aware_route_distance(route_coords, current_time)
        
        if distance < best_distance:
            best_distance = distance
            best_route = [first_address] + [rest_addresses[i] for i in perm]
    
    optimized_coordinates = [first_coord] + [rest_coords[i] for i in perm]
    
    return best_route, optimized_coordinates, best_distance

def calculate_traffic_aware_time(coordinates: List[tuple], current_time: datetime) -> float:
    """
    Расчет времени в пути с учетом:
    - Random Forest ML модели для трафика
    - Городских факторов (светофоры, остановки, повороты)
    - Динамической скорости по типу поездки
    """
    total_time = 0
    num_segments = len(coordinates) - 1
    
    for i in range(num_segments):
        distance = haversine_distance(coordinates[i], coordinates[i + 1])
        
        # 1. ML модель предсказывает трафик
        traffic_level = traffic_predictor.predict_traffic_level(coordinates[i], current_time)
        
        # 2. Базовая скорость зависит от расстояния между точками
        if distance < 1000:  # До 1 км - узкие городские улицы
            base_speed = 16  # км/ч (медленнее из-за светофоров)
        elif distance < 3000:  # 1-3 км - районные дороги
            base_speed = 22  # км/ч
        elif distance < 10000:  # 3-10 км - основные дороги
            base_speed = 27  # км/ч
        else:  # >10 км - возможна магистраль
            base_speed = 35  # км/ч (быстрее)
        
        # 3. Применяем трафик от ML модели
        traffic_speed = base_speed * (1 - traffic_level * 0.6)
        
        # 4. Базовое время в пути
        segment_time = (distance / 1000) / traffic_speed * 3600  # секунды
        
        # 5. Добавляем время на светофоры (каждые 500м примерно 1 светофор)
        # В городе средняя остановка на светофоре = 20-30 секунд
        traffic_lights_time = (distance / 500) * 28  # секунды (увеличено)
        
        # 6. Добавляем время на поворот между сегментами (~10-15 сек)
        turn_time = 15 if i > 0 else 0  # секунды (увеличено)
        
        total_time += segment_time + traffic_lights_time + turn_time
    
    # 7. Добавляем время на каждую остановку (парковка + выход/вход в здание)
    # На каждую точку маршрута: ~1.5-2 минуты
    num_stops = len(coordinates)
    stops_time = num_stops * 85  # 85 секунд = ~1.4 минуты на точку (увеличено)
    
    total_time += stops_time
    
    return total_time

def get_traffic_info_for_route(coordinates: List[tuple], current_time: datetime) -> List[dict]:
    """
    Получение информации о трафике для маршрута
    """
    traffic_info = []
    for i, coord in enumerate(coordinates):
        traffic_level = traffic_predictor.predict_traffic_level(coord, current_time)
        predicted_speed = 24 * (1 - traffic_level * 0.6)  # км/ч
        
        traffic_info.append({
            "step": i + 1,
            "coordinates": coord,
            "traffic_level": round(traffic_level, 2),
            "predicted_speed": round(predicted_speed, 1),
            "traffic_status": "Пробки" if traffic_level > 0.7 else "Свободно" if traffic_level < 0.3 else "Нормально"
        })
    
    return traffic_info

def filter_available_meetings(meetings: List[Meeting], current_time: datetime) -> List[Meeting]:
    """
    Фильтрует встречи, которые еще можно посетить
    """
    available_meetings = []
    current_hour = current_time.hour
    current_minute = current_time.minute
    current_time_minutes = current_hour * 60 + current_minute
    
    for meeting in meetings:
        # Парсим время встречи
        start_hour, start_minute = map(int, meeting.start_time.split(':'))
        end_hour, end_minute = map(int, meeting.end_time.split(':'))
        
        start_time_minutes = start_hour * 60 + start_minute
        end_time_minutes = end_hour * 60 + end_minute
        
        # Проверяем, не закончилась ли встреча
        # Встреча доступна, если текущее время меньше времени окончания встречи
        if current_time_minutes < end_time_minutes:
            available_meetings.append(meeting)
            print(f"Backend - Available meeting: {meeting.title} at {meeting.start_time}-{meeting.end_time}")
        else:
            print(f"Backend - Skipped meeting (already ended): {meeting.title} at {meeting.start_time}-{meeting.end_time}")
    
    return available_meetings

def calculate_travel_time_between_points(coord1: tuple, coord2: tuple, current_time: datetime) -> float:
    """
    Расчет времени в пути между двумя точками с учетом трафика
    """
    distance = haversine_distance(coord1, coord2)
    traffic_level = traffic_predictor.predict_traffic_level(coord1, current_time)
    
    # Корректировка скорости с учетом трафика
    base_speed = 24  # км/ч
    traffic_speed = base_speed * (1 - traffic_level * 0.6)  # -60% при пробках
    
    # Время в минутах
    travel_time = (distance / 1000) / traffic_speed * 60
    return travel_time

def optimize_route_with_meetings(addresses: List[str], meetings: List[Meeting], current_time: datetime) -> tuple:
    """
    Оптимизация маршрута с учетом встреч и их временных ограничений
    """
    # Удаляем дубликаты в адресах
    seen_addresses = set()
    unique_addresses = []
    for addr in addresses:
        addr_key = addr.lower().strip()
        if addr_key not in seen_addresses:
            seen_addresses.add(addr_key)
            unique_addresses.append(addr)
    addresses = unique_addresses
    
    # Фильтруем доступные встречи
    available_meetings = filter_available_meetings(meetings, current_time)
    
    if not available_meetings:
        # Если нет доступных встреч, используем обычную оптимизацию
        if len(addresses) < 2:
            return [], [], 0, [], []
        
        coordinates = []
        for address in addresses:
            coord = geocode_address(address)
            if coord:
                coordinates.append(coord)
        
        if len(coordinates) < 2:
            return [], [], 0, [], []
        
        if len(coordinates) <= 8:
            optimized_addresses, optimized_coords, optimized_distance = optimize_route_brute_force_with_traffic(
                addresses, coordinates, current_time
            )
        else:
            optimized_addresses, optimized_coords, optimized_distance = optimize_route_greedy_with_traffic(
                addresses, coordinates, current_time
            )
        
        # Создаем route_with_coords для обычной оптимизации
        route_with_coords = []
        for i, addr in enumerate(optimized_addresses):
            if i < len(optimized_coords):
                route_with_coords.append({
                    "address": addr,
                    "coordinates": optimized_coords[i]
                })
            else:
                route_with_coords.append({
                    "address": addr,
                    "coordinates": None
                })
        
        return optimized_addresses, optimized_coords, optimized_distance, [], route_with_coords
    
    # Геокодируем все адреса и встречи
    all_locations = []
    location_types = []  # 'address' or 'meeting'
    location_data = []
    
    # Добавляем обычные адреса
    for address in addresses:
        coord = geocode_address(address)
        if coord:
            all_locations.append(coord)
            location_types.append('address')
            location_data.append({'address': address})
    
    # Добавляем встречи
    for meeting in available_meetings:
        if meeting.coordinates:
            coord = meeting.coordinates
            print(f"Backend - Using existing coordinates for meeting {meeting.title}: {coord}")
        else:
            coord = geocode_address(meeting.address)
            print(f"Backend - Geocoded meeting {meeting.title}: {coord}")
        
        if coord:
            all_locations.append(coord)
            location_types.append('meeting')
            location_data.append({
                'meeting_id': meeting.id,
                'address': meeting.address,
                'title': meeting.title,
                'start_time': meeting.start_time,
                'end_time': meeting.end_time,
                'duration': meeting.duration,
                'priority': meeting.priority
            })
        else:
            print(f"Backend - Failed to get coordinates for meeting {meeting.title}")
    
    if len(all_locations) < 2:
        return [], [], 0, [], []
    
    # Сортируем встречи по приоритету и времени
    meeting_indices = [i for i, t in enumerate(location_types) if t == 'meeting']
    meeting_data = [location_data[i] for i in meeting_indices]
    
    # Сортируем по приоритету (high=3, medium=2, low=1), затем по времени
    priority_order = {'high': 3, 'medium': 2, 'low': 1}
    meeting_data.sort(key=lambda x: (
        -priority_order.get(x['priority'], 0),  # Обратный порядок для убывания
        x['start_time']
    ))
    
    # Строим маршрут с учетом временных ограничений
    route = []
    route_coords = []
    meeting_schedule = []
    current_location = None
    current_time_minutes = current_time.hour * 60 + current_time.minute
    
    print(f"Backend - Current time: {current_time.hour:02d}:{current_time.minute:02d} ({current_time_minutes} minutes)")
    
    # Начинаем с ближайшей к текущему времени встречи
    for meeting_info in meeting_data:
        meeting_idx = next(i for i, data in enumerate(location_data) if data.get('meeting_id') == meeting_info['meeting_id'])
        meeting_coord = all_locations[meeting_idx]
        
        # Проверяем, успеваем ли мы на встречу
        start_hour, start_minute = map(int, meeting_info['start_time'].split(':'))
        start_time_minutes = start_hour * 60 + start_minute
        
        if current_location is None:
            # Первая встреча - прибываем к времени начала встречи
            arrival_time = start_time_minutes
            print(f"Backend - First meeting {meeting_info['title']}: arriving at {meeting_info['start_time']}")
        else:
            # Рассчитываем время в пути от предыдущей встречи
            travel_time = calculate_travel_time_between_points(current_location, meeting_coord, current_time)
            arrival_time = current_time_minutes + travel_time
            
            print(f"Backend - Travel time to {meeting_info['title']}: {travel_time:.1f} minutes")
            print(f"Backend - Current time: {current_time_minutes}, Arrival time: {arrival_time}, Meeting start: {start_time_minutes}")
            
            # Если не успеваем, прибываем к времени начала встречи
            if arrival_time > start_time_minutes:
                print(f"Backend - Warning: cannot reach meeting {meeting_info['title']} on time, arriving at {meeting_info['start_time']}")
                arrival_time = start_time_minutes
            else:
                print(f"Backend - Can reach meeting {meeting_info['title']} on time")
        
        # Добавляем встречу в маршрут
        route.append(meeting_info['address'])
        route_coords.append(meeting_coord)
        
        # Обновляем текущее местоположение
        current_location = meeting_coord
        
        # Время обновляется на время окончания встречи для следующей итерации
        end_hour, end_minute = map(int, meeting_info['end_time'].split(':'))
        end_time_minutes = end_hour * 60 + end_minute
        current_time_minutes = end_time_minutes
        
        print(f"Backend - After meeting {meeting_info['title']}: current time updated to {end_hour:02d}:{end_minute:02d}")
        
        # Добавляем в расписание
        arrival_hour = int(arrival_time // 60) % 24
        arrival_minute = int(arrival_time % 60)
        estimated_arrival = f"{arrival_hour:02d}:{arrival_minute:02d}"
        
        # Определяем статус: on_time если прибываем вовремя или раньше, late если опаздываем
        status = 'on_time' if arrival_time <= start_time_minutes else 'late'
        
        meeting_schedule.append({
            'meeting_id': meeting_info['meeting_id'],
            'address': meeting_info['address'],
            'start_time': meeting_info['start_time'],
            'end_time': meeting_info['end_time'],
            'estimated_arrival': estimated_arrival,
            'status': status
        })
    
    # Добавляем оставшиеся адреса (обычные адреса без временных ограничений)
    remaining_addresses = []
    remaining_coords = []
    for i, (coord, loc_type, data) in enumerate(zip(all_locations, location_types, location_data)):
        if loc_type == 'address' and data['address'] not in route:
            remaining_addresses.append(data['address'])
            remaining_coords.append(coord)
    
    print(f"Backend - remaining_addresses: {remaining_addresses}")
    print(f"Backend - route so far: {route}")
    
    if remaining_addresses:
        # Оптимизируем оставшиеся адреса
        if len(remaining_coords) <= 8:
            opt_addresses, opt_coords, opt_distance = optimize_route_brute_force_with_traffic(
                remaining_addresses, remaining_coords, current_time
            )
        else:
            opt_addresses, opt_coords, opt_distance = optimize_route_greedy_with_traffic(
                remaining_addresses, remaining_coords, current_time
            )
        
        route.extend(opt_addresses)
        route_coords.extend(opt_coords)
        
        # Добавляем обычные адреса в расписание как "в любое время"
        for addr in opt_addresses:
            meeting_schedule.append({
                'meeting_id': f"address_{len(meeting_schedule)}",
                'address': addr,
                'start_time': "В любое время",
                'end_time': "В любое время", 
                'estimated_arrival': "В любое время",
                'status': 'on_time'
            })
    
    # Рассчитываем общее расстояние
    total_distance = calculate_traffic_aware_route_distance(route_coords, current_time)
    
    # Создаем список адресов с координатами для фронтенда
    route_with_coords = []
    for i, addr in enumerate(route):
        if i < len(route_coords):
            route_with_coords.append({
                "address": addr,
                "coordinates": route_coords[i]
            })
            print(f"Backend - Route point {i+1}: {addr} -> {route_coords[i]}")
        else:
            route_with_coords.append({
                "address": addr,
                "coordinates": None
            })
            print(f"Backend - Route point {i+1}: {addr} -> NO COORDINATES")
    
    print(f"Backend - route: {route}")
    print(f"Backend - route_coords: {route_coords}")
    print(f"Backend - route_with_coords: {route_with_coords}")
    
    return route, route_coords, total_distance, meeting_schedule, route_with_coords

@app.get("/")
async def root():
    return {"message": "Route Optimizer API", "status": "running"}

@app.post("/optimize-with-traffic", response_model=OptimizeResponse)
async def optimize_route_with_traffic(request: OptimizeRequest):
    """
    Оптимизация маршрута с учетом предсказания трафика (ML)
    """
    if len(request.addresses) < 2:
        raise HTTPException(status_code=400, detail="At least 2 addresses are required")
    
    # Геокодирование
    print(f"Geocoding {len(request.addresses)} addresses...")
    coordinates = []
    valid_addresses = []
    
    for address in request.addresses:
        coord = geocode_address(address)
        if coord:
            coordinates.append(coord)
            valid_addresses.append(address)
        else:
            print(f"Warning: Could not geocode address: {address}")
    
    if len(valid_addresses) < 2:
        raise HTTPException(status_code=400, detail="Could not geocode enough addresses")
    
    # Текущее время для предсказания трафика
    current_time = datetime.now()
    
    # Если модель не обучена, обучаем её
    if not traffic_predictor.is_trained:
        print("🤖 Обучение ML модели для предсказания трафика...")
        training_data = traffic_predictor.generate_synthetic_training_data(coordinates)
        traffic_predictor.train_model(training_data)
    
    # Оптимизация с учетом трафика
    print("🚦 Оптимизация с учетом трафика...")
    if len(valid_addresses) <= 8:
        print("Using brute force optimization with traffic...")
        optimized_addresses, optimized_coords, optimized_distance = optimize_route_brute_force_with_traffic(
            valid_addresses, coordinates, current_time
        )
    else:
        print("Using greedy optimization with traffic...")
        optimized_addresses, optimized_coords, optimized_distance = optimize_route_greedy_with_traffic(
            valid_addresses, coordinates, current_time
        )
    
    # Расчет времени с учетом трафика
    total_time = calculate_traffic_aware_time(optimized_coords, current_time)
    
    # Информация о трафике
    traffic_info = get_traffic_info_for_route(optimized_coords, current_time)
    
    # Расчет экономии
    original_distance = calculate_route_distance(coordinates)
    distance_saved = original_distance - optimized_distance
    time_saved = (distance_saved / 1000) * (60 / 40) * 60  # в секундах
    
    print(f"Original distance: {original_distance:.2f}m")
    print(f"Traffic-aware distance: {optimized_distance:.2f}m")
    print(f"Distance saved: {distance_saved:.2f}m ({(distance_saved/original_distance)*100:.1f}%)")
    
    return OptimizeResponse(
        optimized_addresses=optimized_addresses,
        total_distance=optimized_distance,
        total_time=total_time,
        savings={
            "distance": distance_saved,
            "time": time_saved
        },
        traffic_info=traffic_info
    )

@app.post("/optimize", response_model=OptimizeResponse)
async def optimize_route(request: OptimizeRequest):
    """
    Optimize the order of addresses to minimize travel distance
    """
    if len(request.addresses) < 2:
        raise HTTPException(status_code=400, detail="At least 2 addresses are required")
    
    # Geocode all addresses
    print(f"Geocoding {len(request.addresses)} addresses...")
    coordinates = []
    valid_addresses = []
    
    for address in request.addresses:
        coord = geocode_address(address)
        if coord:
            coordinates.append(coord)
            valid_addresses.append(address)
        else:
            print(f"Warning: Could not geocode address: {address}")
    
    if len(valid_addresses) < 2:
        raise HTTPException(status_code=400, detail="Could not geocode enough addresses")
    
    # Calculate original route distance
    original_distance = calculate_route_distance(coordinates)
    
    # Optimize route
    # Use brute force for small routes (<=8 addresses), greedy for larger
    if len(valid_addresses) <= 8:
        print("Using brute force optimization...")
        optimized_addresses, optimized_coords, optimized_distance = optimize_route_brute_force(
            valid_addresses, coordinates
        )
    else:
        print("Using greedy optimization...")
        optimized_addresses, optimized_coords, optimized_distance = optimize_route_greedy(
            valid_addresses, coordinates
        )
    
    # Calculate savings
    distance_saved = original_distance - optimized_distance
    # Estimate time saved (assuming average speed of 30 km/h in city)
    time_saved = (distance_saved / 1000) * (60 / 30) * 60  # in seconds
    
    # Estimate total time (in seconds)
    total_time = (optimized_distance / 1000) * (60 / 30) * 60
    
    print(f"Original distance: {original_distance:.2f}m")
    print(f"Optimized distance: {optimized_distance:.2f}m")
    print(f"Distance saved: {distance_saved:.2f}m ({(distance_saved/original_distance)*100:.1f}%)")
    
    return OptimizeResponse(
        optimized_addresses=optimized_addresses,
        total_distance=optimized_distance,
        total_time=total_time,
        savings={
            "distance": distance_saved,
            "time": time_saved
        }
    )

@app.post("/compare-optimization")
async def compare_optimization(request: OptimizeRequest):
    """
    Сравнение обычной оптимизации и ML оптимизации
    """
    try:
        # Определяем адреса для обработки
        if request.addresses:
            addresses = request.addresses
        else:
            raise HTTPException(status_code=400, detail="Необходимо указать адреса")
        
        if len(addresses) < 2:
            raise HTTPException(status_code=400, detail="Необходимо минимум 2 адреса")
        
        # Геокодирование
        coordinates = []
        for address in addresses:
            try:
                coord = geocode_address(address)
                coordinates.append(coord)
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"Ошибка геокодирования адреса '{address}': {str(e)}")
        
        # Текущее время для предсказания трафика
        current_time = datetime.now()
        
        # 1. Обычная оптимизация (без ML)
        if len(coordinates) <= 8:
            optimized_addresses_normal, optimized_coords_normal, total_distance_normal = optimize_route_brute_force(addresses, coordinates)
        else:
            optimized_addresses_normal, optimized_coords_normal, total_distance_normal = optimize_route_greedy(addresses, coordinates)
        
        # Расчет времени для обычной оптимизации
        total_time_normal = (total_distance_normal / 1000) * (60 / 40) * 60  # в секундах
        
        # 2. ML оптимизация (с учетом трафика)
        if traffic_predictor.is_trained:
            try:
                if len(coordinates) <= 8:
                    optimized_addresses_ml, optimized_coords_ml, total_distance_ml = optimize_route_brute_force_with_traffic(addresses, coordinates, current_time)
                else:
                    optimized_addresses_ml, optimized_coords_ml, total_distance_ml = optimize_route_greedy_with_traffic(addresses, coordinates, current_time)
                
                # Расчет времени с учетом трафика
                total_time_ml = calculate_traffic_aware_time(optimized_coords_ml, current_time)
                
                # Получаем информацию о трафике для ML маршрута
                traffic_info_ml = get_traffic_info_for_route(optimized_coords_ml, current_time)
            except Exception as e:
                print(f"Ошибка ML оптимизации: {e}")
                # Если ML оптимизация не работает, используем обычную
                optimized_addresses_ml = optimized_addresses_normal
                optimized_coords_ml = optimized_coords_normal
                total_distance_ml = total_distance_normal
                total_time_ml = total_time_normal
                traffic_info_ml = []
        else:
            # Если ML модель не обучена, используем обычную оптимизацию
            optimized_addresses_ml = optimized_addresses_normal
            optimized_coords_ml = optimized_coords_normal
            total_distance_ml = total_distance_normal
            total_time_ml = total_time_normal
            traffic_info_ml = []
        
        # Адреса уже получены из функций оптимизации
        
        # Рассчитываем улучшения
        distance_improvement = total_distance_normal - total_distance_ml
        time_improvement = total_time_normal - total_time_ml
        
        return {
            "normal_optimization": {
                "route": optimized_addresses_normal,
                "total_distance": total_distance_normal,
                "total_time": total_time_normal,
                "description": "Обычная оптимизация (без учета трафика)"
            },
            "ml_optimization": {
                "route": optimized_addresses_ml,
                "total_distance": total_distance_ml,
                "total_time": total_time_ml,
                "traffic_info": traffic_info_ml,
                "description": "ML оптимизация (с учетом трафика)"
            },
            "improvements": {
                "distance_saved": distance_improvement,
                "time_saved": time_improvement,
                "distance_improvement_percent": (distance_improvement / total_distance_normal * 100) if total_distance_normal > 0 else 0,
                "time_improvement_percent": (time_improvement / total_time_normal * 100) if total_time_normal > 0 else 0
            },
            "ml_model_status": "trained" if traffic_predictor.is_trained else "not_trained"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка сравнения оптимизации: {str(e)}")

@app.post("/optimize-with-meetings", response_model=OptimizeResponse)
async def optimize_route_with_meetings_endpoint(request: OptimizeRequest):
    """
    Оптимизация маршрута с учетом встреч и их временных ограничений
    """
    current_time = datetime.now()
    
    # Подготавливаем данные
    addresses = request.addresses or []
    meetings = request.meetings or []
    
    if len(addresses) < 2 and len(meetings) == 0:
        raise HTTPException(status_code=400, detail="Необходимо минимум 2 адреса или встречи")
    
    try:
        # Оптимизируем маршрут с учетом встреч
        optimized_addresses, optimized_coords, total_distance, meeting_schedule, route_with_coords = optimize_route_with_meetings(
            addresses, meetings, current_time
        )
        
        if not optimized_addresses:
            raise HTTPException(status_code=400, detail="Не удалось построить маршрут")
        
        # Рассчитываем общее время
        total_time = calculate_traffic_aware_time(optimized_coords, current_time)
        
        # Информация о трафике
        traffic_info = get_traffic_info_for_route(optimized_coords, current_time)
        
        # Расчет экономии (если есть оригинальные адреса)
        original_distance = 0
        if len(addresses) >= 2:
            original_coords = []
            for address in addresses:
                coord = geocode_address(address)
                if coord:
                    original_coords.append(coord)
            
            if len(original_coords) >= 2:
                original_distance = calculate_route_distance(original_coords)
        
        distance_saved = original_distance - total_distance if original_distance > 0 else 0
        time_saved = (distance_saved / 1000) * (60 / 40) * 60 if distance_saved > 0 else 0
        
        print(f"Optimized route with meetings:")
        print(f"  - Addresses: {len(optimized_addresses)}")
        print(f"  - Meetings scheduled: {len(meeting_schedule)}")
        print(f"  - Total distance: {total_distance:.2f}m")
        print(f"  - Total time: {total_time:.2f}s")
        
        # Создаем расширенный ответ с координатами
        response_data = {
            "optimized_addresses": optimized_addresses,
            "optimized_route_with_coords": route_with_coords,
            "total_distance": total_distance,
            "total_time": total_time,
            "savings": {
                "distance": distance_saved,
                "time": time_saved
            },
            "traffic_info": traffic_info,
            "meetings_schedule": meeting_schedule
        }
        
        return response_data
        
    except Exception as e:
        print(f"Error in optimize_route_with_meetings: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка оптимизации маршрута: {str(e)}")


@app.get("/health")
async def health_check():
    """
    Health check endpoint for Docker and monitoring
    """
    return {
        "status": "healthy",
        "ml_model_loaded": traffic_predictor.is_trained,
        "service": "route-optimizer-backend"
    }

@app.post("/optimize-with-excel-data")
async def optimize_route_with_excel_data(request: OptimizeRequest):
    """
    Smart route optimization using Excel data with:
    - Work hours consideration
    - Lunch break avoidance
    - VIP client prioritization  
    - Traffic prediction
    """
    try:
        locations = request.locations
        if not locations or len(locations) < 2:
            raise HTTPException(status_code=400, detail="Требуется минимум 2 местоположения")
        
        # Удаляем дубликаты по адресу (оставляем первое вхождение)
        seen_addresses = set()
        unique_locations = []
        for loc in locations:
            address_key = loc.address.lower().strip()
            if address_key not in seen_addresses:
                seen_addresses.add(address_key)
                unique_locations.append(loc)
        
        locations = unique_locations
        
        print(f"\n📊 Smart optimization with Excel data:")
        print(f"  - Total locations: {len(locations)}")
        
        current_time = datetime.now()
        current_hour = current_time.hour
        current_minute = current_time.minute
        current_time_str = f"{current_hour:02d}:{current_minute:02d}"
        
        # Prepare locations with metadata
        locations_data = []
        
        for loc in locations:
            # Convert coordinates to (lat, lon) format
            coords = (loc.latitude, loc.longitude)
            
            # Predict traffic level for this location
            traffic_level = traffic_predictor.predict_traffic_level(coords, current_time)
            
            # Parse time data
            work_start_hour, work_start_min = map(int, loc.work_start.split(':'))
            work_end_hour, work_end_min = map(int, loc.work_end.split(':'))
            lunch_start_hour, lunch_start_min = map(int, loc.lunch_start.split(':'))
            lunch_end_hour, lunch_end_min = map(int, loc.lunch_end.split(':'))
            
            current_minutes = current_hour * 60 + current_minute
            work_start_minutes = work_start_hour * 60 + work_start_min
            work_end_minutes = work_end_hour * 60 + work_end_min
            lunch_start_minutes = lunch_start_hour * 60 + lunch_start_min
            lunch_end_minutes = lunch_end_hour * 60 + lunch_end_min
            
            # Check if currently in lunch break
            is_lunch_time = lunch_start_minutes <= current_minutes < lunch_end_minutes
            
            # Check if location is open
            is_open = work_start_minutes <= current_minutes < work_end_minutes
            
            # Time until closing (urgency)
            minutes_until_closing = work_end_minutes - current_minutes if is_open else 0
            
            locations_data.append({
                'location': loc,
                'coords': coords,
                'traffic_level': traffic_level,
                'is_open': is_open,
                'is_lunch_time': is_lunch_time,
                'minutes_until_closing': minutes_until_closing,
                'is_vip': loc.client_level.lower() == 'vip'
            })
        
        # Weighted TSP - calculate weight matrix
        n = len(locations_data)
        weight_matrix = [[0] * n for _ in range(n)]
        
        for i in range(n):
            for j in range(n):
                if i == j:
                    continue
                
                loc_i = locations_data[i]
                loc_j = locations_data[j]
                
                # Base: physical distance
                distance = haversine_distance(loc_i['coords'], loc_j['coords'])
                
                # Traffic multiplier (1.0 - 2.5x based on traffic level)
                traffic_multiplier = 1.0 + (loc_j['traffic_level'] - 1) * 0.375
                
                # Weight = distance * traffic
                weight = distance * traffic_multiplier
                
                # Penalties for destination (j)
                penalty = 0
                
                # Lunch penalty - избегаем обеда
                if loc_j['is_lunch_time']:
                    penalty += 3000  # 3km penalty
                
                # Closed location penalty - сильный штраф за закрытые
                if not loc_j['is_open']:
                    penalty += 5000  # 5km penalty
                
                # Urgency bonus - срочные места (скоро закроются) становятся "ближе"
                if loc_j['is_open'] and loc_j['minutes_until_closing'] > 0:
                    if loc_j['minutes_until_closing'] < 60:  # < 1 hour
                        penalty -= 2000  # Bonus: "приближаем" срочные точки
                    elif loc_j['minutes_until_closing'] < 120:  # < 2 hours
                        penalty -= 1000  # Меньший bonus
                
                # VIP bonus - небольшое преимущество при прочих равных
                if loc_j['is_vip']:
                    penalty -= 300  # Небольшой bonus (~300m)
                
                weight_matrix[i][j] = weight + penalty
        
        # Solve weighted TSP using greedy nearest neighbor
        visited = [False] * n
        route_indices = []
        current_idx = 0  # Start from first location
        route_indices.append(current_idx)
        visited[current_idx] = True
        
        for _ in range(n - 1):
            best_next = -1
            best_weight = float('inf')
            
            for next_idx in range(n):
                if not visited[next_idx]:
                    if weight_matrix[current_idx][next_idx] < best_weight:
                        best_weight = weight_matrix[current_idx][next_idx]
                        best_next = next_idx
            
            if best_next != -1:
                route_indices.append(best_next)
                visited[best_next] = True
                current_idx = best_next
        
        # Build optimized route based on TSP solution
        optimized_addresses = []
        route_with_coords = []
        
        for idx in route_indices:
            loc_data = locations_data[idx]
            loc = loc_data['location']
            optimized_addresses.append(loc.address)
            route_with_coords.append({
                'address': loc.address,
                'coordinates': loc_data['coords'],
                'client_level': loc.client_level,
                'work_hours': f"{loc.work_start}-{loc.work_end}",
                'lunch_break': f"{loc.lunch_start}-{loc.lunch_end}",
                'traffic_level': loc_data['traffic_level'],
                'is_open': loc_data['is_open'],
                'is_lunch_time': loc_data['is_lunch_time']
            })
        
        # Calculate total distance and time WITH Random Forest traffic prediction
        optimized_coords = [locations_data[idx]['coords'] for idx in route_indices]
        total_distance = calculate_route_distance(optimized_coords)
        
        # Use Random Forest to predict traffic and calculate realistic time
        total_time = calculate_traffic_aware_time(optimized_coords, current_time)
        print(f"🤖 Using Random Forest ML model for traffic-aware time calculation")
        
        # Calculate savings (compare with original order)
        original_coords = [(loc.latitude, loc.longitude) for loc in locations]
        original_distance = calculate_route_distance(original_coords)
        
        # Calculate original time WITH Random Forest too (for fair comparison)
        original_time = calculate_traffic_aware_time(original_coords, current_time)
        
        distance_saved = original_distance - total_distance if original_distance > 0 else 0
        time_saved = original_time - total_time if original_time > 0 else 0
        
        print(f"\n✅ Weighted TSP optimization completed:")
        print(f"  - Algorithm: Greedy Nearest Neighbor with weighted edges")
        print(f"  - Factors: Distance × Traffic + Penalties (lunch, closed) + Bonuses (urgency, VIP)")
        print(f"  - VIP priority: Small bonus (~300m) при прочих равных")
        print(f"  - Total distance: {total_distance:.2f}m ({total_distance/1000:.1f} km)")
        print(f"  - Total time: {total_time:.0f}s ({total_time/60:.1f} min) 🤖 ML-predicted")
        print(f"  - Distance saved: {distance_saved:.2f}m ({distance_saved/1000:.1f} km)")
        print(f"  - Time saved: {time_saved:.0f}s ({time_saved/60:.1f} min) 🤖 ML-predicted")
        
        return {
            "optimized_addresses": optimized_addresses,
            "optimized_route_with_coords": route_with_coords,
            "total_distance": total_distance,
            "total_time": total_time,
            "savings": {
                "distance": distance_saved,
                "time": time_saved
            },
            "optimization_method": "weighted_tsp_ml",
            "current_time": current_time_str
        }
        
    except Exception as e:
        print(f"Error in optimize_route_with_excel_data: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Ошибка умной оптимизации: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
