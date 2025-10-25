"""
Reinforcement Learning модель для оптимизации маршрутов
Использует графовую структуру и Q-Learning для обучения оптимальной стратегии
"""

import numpy as np
import pandas as pd
from typing import List, Tuple, Dict, Optional, Set
from datetime import datetime
import pickle
import os
from collections import defaultdict
import random
from dataclasses import dataclass
from math import radians, cos, sin, asin, sqrt


@dataclass
class GraphNode:
    """Узел графа города"""
    id: int
    latitude: float
    longitude: float
    timestamp: datetime
    traffic_level: float = 0.0  # Предсказано Random Forest
    day_of_week: int = 0
    distance_to_center: float = 0.0
    city_region: str = "unknown"  # center, north, south, west, east
    
    def __post_init__(self):
        """Вычисляем дополнительные поля после инициализации"""
        self.day_of_week = self.timestamp.weekday()
        self.distance_to_center = self.calculate_distance_to_center()
        self.city_region = self.determine_city_region()
    
    def calculate_distance_to_center(self) -> float:
        """Расстояние до центра Ростова-на-Дону"""
        center_coords = (47.2357, 39.7015)  # Центр Ростова
        return sqrt(
            (self.latitude - center_coords[0])**2 + 
            (self.longitude - center_coords[1])**2
        )
    
    def determine_city_region(self) -> str:
        """Определение части города"""
        if self.distance_to_center < 0.01:
            return 'center'
        elif self.longitude > 39.7015:
            return 'north'
        elif self.longitude < 39.7015:
            return 'south'
        elif self.latitude < 47.2357:
            return 'west'
        else:
            return 'east'


@dataclass
class GraphEdge:
    """Ребро графа города"""
    from_node_id: int
    to_node_id: int
    distance: float = 0.0  # Haversine расстояние в метрах
    traffic_level: float = 0.0  # Предсказано Random Forest
    travel_time: float = 0.0  # Время в пути в секундах
    speed_limit: int = 50  # Ограничение скорости км/ч
    
    def calculate_distance(self, from_node: GraphNode, to_node: GraphNode) -> float:
        """Расчет расстояния между узлами по формуле Haversine"""
        lat1, lon1 = from_node.latitude, from_node.longitude
        lat2, lon2 = to_node.latitude, to_node.longitude
        
        # Переводим в радианы
        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
        
        # Формула Haversine
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * asin(sqrt(a))
        
        return 6371000 * c  # Радиус Земли в метрах
    
    def calculate_travel_time(self) -> float:
        """Расчет времени в пути с учетом трафика"""
        base_speed = 40  # км/ч
        traffic_factor = 1 - (self.traffic_level * 0.6)  # -60% при пробках
        effective_speed = base_speed * traffic_factor
        
        # Время в секундах
        return (self.distance / 1000) / effective_speed * 3600


class CityGraph:
    """Граф города для RL оптимизации"""
    
    def __init__(self):
        self.nodes: Dict[int, GraphNode] = {}
        self.edges: Dict[str, GraphEdge] = {}
        self.adjacency: Dict[int, List[int]] = defaultdict(list)
        self.traffic_predictor = None
    
    def add_node(self, node: GraphNode):
        """Добавление узла в граф"""
        self.nodes[node.id] = node
        
        # Предсказываем трафик для узла
        if self.traffic_predictor:
            node.traffic_level = self.traffic_predictor.predict_traffic_level(
                (node.latitude, node.longitude),  # traffic_predictor expects (lat, lon)
                node.timestamp
            )
    
    def add_edge(self, edge: GraphEdge):
        """Добавление ребра в граф"""
        edge_id = f"{edge.from_node_id}_{edge.to_node_id}"
        self.edges[edge_id] = edge
        
        # Обновляем список смежности
        self.adjacency[edge.from_node_id].append(edge.to_node_id)
        
        # Предсказываем трафик для ребра
        if self.traffic_predictor:
            to_node = self.nodes[edge.to_node_id]
            edge.traffic_level = self.traffic_predictor.predict_traffic_level(
                (to_node.latitude, to_node.longitude),  # traffic_predictor expects (lat, lon)
                to_node.timestamp
            )
        
        # Вычисляем время в пути
        edge.travel_time = edge.calculate_travel_time()
    
    def get_edge(self, from_id: int, to_id: int) -> Optional[GraphEdge]:
        """Получение ребра между узлами"""
        edge_id = f"{from_id}_{to_id}"
        return self.edges.get(edge_id)
    
    def get_neighbors(self, node_id: int) -> List[int]:
        """Получение соседних узлов"""
        return self.adjacency.get(node_id, [])


@dataclass
class RLState:
    """Состояние RL агента"""
    current_node_id: int
    visited_nodes: List[int]
    remaining_nodes: List[int]
    timestamp: datetime
    route_history: List[int]
    
    def get_state_vector(self) -> List[float]:
        """Вектор состояния для RL агента"""
        # TODO: Реализовать создание вектора состояния
        pass
    
    def get_available_actions(self, graph: CityGraph) -> List[int]:
        """Доступные действия (соседние не посещенные узлы)"""
        available = []
        for node_id in graph.get_neighbors(self.current_node_id):
            if node_id not in self.visited_nodes:
                available.append(node_id)
        return available
    
    def is_terminal(self) -> bool:
        """Проверка завершения маршрута"""
        return len(self.remaining_nodes) == 0
    
    def transition(self, action: int, graph: CityGraph) -> 'RLState':
        """Переход к следующему состоянию"""
        new_visited = self.visited_nodes + [action]
        new_remaining = [n for n in self.remaining_nodes if n != action]
        new_history = self.route_history + [action]
        
        return RLState(
            current_node_id=action,
            visited_nodes=new_visited,
            remaining_nodes=new_remaining,
            timestamp=self.timestamp,  # TODO: Обновить время
            route_history=new_history
        )


class RewardWeights:
    """Веса для компонентов функции награды"""
    
    def __init__(self):
        self.completion = 100.0      # Завершение маршрута
        self.distance = -0.5         # За каждый км
        self.time = -0.3             # За каждую минуту
        self.traffic = -25.0         # За максимальный трафик
        self.efficiency = 20.0       # За хорошую скорость
        self.repetition = -50.0      # За повторное посещение
        self.time_of_day = 15.0      # За оптимальное время
        self.region = 20.0           # За подходящий район


class RewardCalculator:
    """Калькулятор наград для RL агента"""
    
    def __init__(self, weights: RewardWeights = None):
        self.weights = weights or RewardWeights()
    
    def calculate_reward(self, current_state: RLState, action: int, 
                        next_state: RLState, graph: CityGraph) -> float:
        """Основная функция награды"""
        reward = 0.0
        
        # 1. Награда за завершение маршрута
        completion_reward = self.calculate_completion_reward(next_state)
        reward += completion_reward
        
        # 2. Штраф за расстояние
        distance_penalty = self.calculate_distance_penalty(current_state, action, graph)
        reward += distance_penalty
        
        # 3. Штраф за время в пути
        time_penalty = self.calculate_time_penalty(current_state, action, graph)
        reward += time_penalty
        
        # 4. Штраф за трафик
        traffic_penalty = self.calculate_traffic_penalty(action, graph)
        reward += traffic_penalty
        
        # 5. Бонус за эффективность
        efficiency_bonus = self.calculate_efficiency_bonus(current_state, action, graph)
        reward += efficiency_bonus
        
        # 6. Штраф за повторения
        repetition_penalty = self.calculate_repetition_penalty(action, current_state.route_history)
        reward += repetition_penalty
        
        # 7. Бонус за время суток
        time_bonus = self.calculate_time_bonus(action, graph)
        reward += time_bonus
        
        # 8. Бонус за район города
        region_bonus = self.calculate_region_bonus(action, current_state, graph)
        reward += region_bonus
        
        return reward
    
    def calculate_completion_reward(self, next_state: RLState) -> float:
        """Награда за завершение маршрута"""
        if next_state.is_terminal():
            return self.weights.completion
        return 0.0
    
    def calculate_distance_penalty(self, current_state: RLState, action: int, graph: CityGraph) -> float:
        """Штраф за расстояние между точками"""
        edge = graph.get_edge(current_state.current_node_id, action)
        if not edge:
            return 0.0
        
        distance_km = edge.distance / 1000.0
        penalty = distance_km * self.weights.distance
        
        # Дополнительный штраф за очень длинные сегменты
        if distance_km > 10:
            penalty -= 20.0
        
        return penalty
    
    def calculate_time_penalty(self, current_state: RLState, action: int, graph: CityGraph) -> float:
        """Штраф за время в пути"""
        edge = graph.get_edge(current_state.current_node_id, action)
        if not edge:
            return 0.0
        
        time_minutes = edge.travel_time / 60.0
        penalty = time_minutes * self.weights.time
        
        # Дополнительный штраф за очень долгие поездки
        if time_minutes > 30:
            penalty -= 15.0
        
        return penalty
    
    def calculate_traffic_penalty(self, action: int, graph: CityGraph) -> float:
        """Штраф за трафик в точке назначения"""
        node = graph.nodes.get(action)
        if not node:
            return 0.0
        
        traffic_level = node.traffic_level
        penalty = traffic_level * self.weights.traffic
        
        # Категоричные штрафы
        if traffic_level > 0.8:
            penalty -= 15.0
        elif traffic_level > 0.6:
            penalty -= 8.0
        elif traffic_level < 0.3:
            penalty += 5.0
        
        return penalty
    
    def calculate_efficiency_bonus(self, current_state: RLState, action: int, graph: CityGraph) -> float:
        """Бонус за эффективность маршрута"""
        edge = graph.get_edge(current_state.current_node_id, action)
        if not edge or edge.distance <= 0 or edge.travel_time <= 0:
            return 0.0
        
        speed_kmh = (edge.distance / 1000) / (edge.travel_time / 3600)
        
        if speed_kmh > 40:
            return self.weights.efficiency
        elif speed_kmh > 30:
            return self.weights.efficiency * 0.5
        elif speed_kmh > 20:
            return self.weights.efficiency * 0.25
        elif speed_kmh < 10:
            return -10.0
        
        return 0.0
    
    def calculate_repetition_penalty(self, action: int, route_history: List[int]) -> float:
        """Штраф за повторное посещение"""
        if action in route_history:
            return self.weights.repetition
        else:
            return 2.0  # Небольшой бонус за новые места
    
    def calculate_time_bonus(self, action: int, graph: CityGraph) -> float:
        """Бонус за время суток"""
        node = graph.nodes.get(action)
        if not node:
            return 0.0
        
        hour = node.timestamp.hour
        day_of_week = node.day_of_week
        
        if hour in [8, 9, 17, 18, 19]:  # Пиковые часы
            return -15.0
        elif hour in [10, 11, 14, 15, 16]:  # Хорошее время
            return 10.0
        elif hour in [12, 13]:  # Обеденное время
            return 5.0
        elif day_of_week >= 5:  # Выходные
            return 8.0
        
        return 0.0
    
    def calculate_region_bonus(self, action: int, current_state: RLState, graph: CityGraph) -> float:
        """Бонус за район города"""
        node = graph.nodes.get(action)
        if not node:
            return 0.0
        
        action_region = node.city_region
        hour = node.timestamp.hour
        
        if hour in [8, 9, 17, 18, 19]:  # Пиковые часы
            if action_region == 'center':
                return -20.0
            elif action_region in ['north', 'south', 'west', 'east']:
                return 10.0
        elif hour in [10, 11, 14, 15, 16]:
            if action_region == 'center':
                return 5.0
        
        return 0.0


class RLAgent:
    """RL агент для оптимизации маршрутов"""
    
    def __init__(self, learning_rate: float = 0.1, discount_factor: float = 0.9, 
                 epsilon: float = 0.1, epsilon_decay: float = 0.995):
        self.learning_rate = learning_rate
        self.discount_factor = discount_factor
        self.epsilon = epsilon
        self.epsilon_decay = epsilon_decay
        self.min_epsilon = 0.01
        
        # Q-таблица для хранения Q-значений
        self.q_table = defaultdict(lambda: defaultdict(float))
        
        # Статистика обучения
        self.episode_rewards = []
        self.episode_lengths = []
        self.training_history = []
    
    def state_to_key(self, state: RLState) -> str:
        """Преобразование состояния в ключ для Q-таблицы"""
        # TODO: Реализовать создание ключа состояния
        pass
    
    def get_action(self, state: RLState, available_actions: List[int], graph: CityGraph) -> int:
        """Выбор действия с использованием epsilon-greedy стратегии"""
        if not available_actions:
            return None
        
        state_key = self.state_to_key(state)
        
        # Epsilon-greedy стратегия
        if random.random() < self.epsilon:
            return random.choice(available_actions)
        else:
            return self._get_best_action(state_key, available_actions)
    
    def _get_best_action(self, state_key: str, available_actions: List[int]) -> int:
        """Выбор лучшего действия на основе Q-значений"""
        best_action = None
        best_q_value = float('-inf')
        
        for action in available_actions:
            action_key = str(action)
            q_value = self.q_table[state_key][action_key]
            
            if q_value > best_q_value:
                best_q_value = q_value
                best_action = action
        
        return best_action if best_action else random.choice(available_actions)
    
    def update_q_value(self, state: RLState, action: int, reward: float, 
                      next_state: RLState, graph: CityGraph):
        """Обновление Q-значения с использованием Q-Learning"""
        state_key = self.state_to_key(state)
        action_key = str(action)
        
        # Текущее Q-значение
        current_q = self.q_table[state_key][action_key]
        
        # Максимальное Q-значение для следующего состояния
        if not next_state.is_terminal():
            next_state_key = self.state_to_key(next_state)
            available_actions = next_state.get_available_actions(graph)
            if available_actions:
                max_next_q = max([
                    self.q_table[next_state_key][str(a)]
                    for a in available_actions
                ])
            else:
                max_next_q = 0
        else:
            max_next_q = 0
        
        # Q-Learning формула
        new_q = current_q + self.learning_rate * (
            reward + self.discount_factor * max_next_q - current_q
        )
        
        self.q_table[state_key][action_key] = new_q
    
    def decay_epsilon(self):
        """Уменьшение epsilon для уменьшения exploration"""
        self.epsilon = max(self.min_epsilon, self.epsilon * self.epsilon_decay)


class GraphBuilder:
    """Построитель графа города"""
    
    def __init__(self, traffic_predictor=None):
        self.traffic_predictor = traffic_predictor
    
    def build_graph(self, addresses: List[Tuple[float, float]], 
                   start_time: datetime) -> CityGraph:
        """Создание графа города из списка адресов"""
        graph = CityGraph()
        graph.traffic_predictor = self.traffic_predictor
        
        # Создаем узлы
        for i, coord in enumerate(addresses):
            node = GraphNode(
                id=i,
                latitude=coord[0],
                longitude=coord[1],
                timestamp=start_time
            )
            graph.add_node(node)
        
        # Создаем рёбра между всеми узлами
        for i in range(len(addresses)):
            for j in range(len(addresses)):
                if i != j:
                    edge = GraphEdge(
                        from_node_id=i,
                        to_node_id=j,
                        distance=0.0,  # Будет вычислено
                        traffic_level=0.0,  # Будет предсказано
                        travel_time=0.0,  # Будет вычислено
                        speed_limit=50
                    )
                    
                    # Вычисляем расстояние
                    from_node = graph.nodes[i]
                    to_node = graph.nodes[j]
                    edge.distance = edge.calculate_distance(from_node, to_node)
                    
                    graph.add_edge(edge)
        
        return graph


class RouteOptimizationRL:
    """Основной класс для RL оптимизации маршрутов"""
    
    def __init__(self, traffic_predictor=None):
        self.traffic_predictor = traffic_predictor
        self.graph_builder = GraphBuilder(traffic_predictor)
        self.rl_agent = RLAgent()
        self.reward_calculator = RewardCalculator()
    
    def optimize_route(self, addresses: List[Tuple[float, float]], 
                      start_time: datetime) -> Dict:
        """Оптимизация маршрута с помощью RL"""
        if len(addresses) < 2:
            return {
                "route": [0],
                "total_distance": 0,
                "total_time": 0,
                "total_reward": 0,
                "optimization_type": "RL"
            }
        
        # Строим граф
        graph = self.graph_builder.build_graph(addresses, start_time)
        
        # Инициализируем RL состояние
        start_node_id = 0
        remaining_nodes = list(range(1, len(addresses)))
        state = RLState(
            current_node_id=start_node_id,
            visited_nodes=[start_node_id],
            remaining_nodes=remaining_nodes,
            timestamp=start_time,
            route_history=[start_node_id]
        )
        
        # Выполняем RL оптимизацию
        route, total_reward, total_distance, total_time = self._rl_optimization(state, graph)
        
        return {
            "route": route,
            "total_distance": total_distance,
            "total_time": total_time,
            "total_reward": total_reward,
            "optimization_type": "RL"
        }
    
    def _rl_optimization(self, initial_state: RLState, graph: CityGraph) -> Tuple[List[int], float, float, float]:
        """Основной цикл RL оптимизации"""
        state = initial_state
        route = [state.current_node_id]
        total_reward = 0.0
        total_distance = 0.0
        total_time = 0.0
        
        while not state.is_terminal():
            # Получаем доступные действия
            available_actions = state.get_available_actions(graph)
            
            if not available_actions:
                break
            
            # Выбираем действие
            action = self.rl_agent.get_action(state, available_actions, graph)
            
            if action is None:
                break
            
            # Выполняем действие
            next_state = state.transition(action, graph)
            
            # Вычисляем награду
            reward = self.reward_calculator.calculate_reward(state, action, next_state, graph)
            
            # Обновляем Q-значение
            self.rl_agent.update_q_value(state, action, reward, next_state, graph)
            
            # Обновляем статистику
            edge = graph.get_edge(state.current_node_id, action)
            if edge:
                total_distance += edge.distance
                total_time += edge.travel_time
            
            # Переходим к следующему состоянию
            state = next_state
            route.append(action)
            total_reward += reward
        
        return route, total_reward, total_distance, total_time
    
    def train(self, training_data: List[List[Tuple[float, float]]], episodes: int = 1000):
        """Обучение RL агента на множестве маршрутов"""
        print(f"🤖 Начинаем обучение RL агента на {episodes} эпизодах...")
        
        total_rewards = []
        total_distances = []
        total_times = []
        
        for episode in range(episodes):
            # Выбираем случайный маршрут для обучения
            route_addresses = random.choice(training_data)
            start_time = datetime.now()
            
            # Строим граф
            graph = self.graph_builder.build_graph(route_addresses, start_time)
            
            # Инициализируем состояние
            start_node_id = 0
            remaining_nodes = list(range(1, len(route_addresses)))
            state = RLState(
                current_node_id=start_node_id,
                visited_nodes=[start_node_id],
                remaining_nodes=remaining_nodes,
                timestamp=start_time,
                route_history=[start_node_id]
            )
            
            # Обучаемся на одном эпизоде
            route, reward, distance, time = self._rl_optimization(state, graph)
            
            total_rewards.append(reward)
            total_distances.append(distance)
            total_times.append(time)
            
            # Уменьшаем epsilon
            self.rl_agent.decay_epsilon()
            
            # Выводим прогресс каждые 100 эпизодов
            if (episode + 1) % 100 == 0:
                avg_reward = np.mean(total_rewards[-100:])
                avg_distance = np.mean(total_distances[-100:])
                avg_time = np.mean(total_times[-100:])
                
                print(f"Эпизод {episode + 1}: "
                      f"Средняя награда: {avg_reward:.2f}, "
                      f"Среднее расстояние: {avg_distance/1000:.2f} км, "
                      f"Среднее время: {avg_time/60:.2f} мин, "
                      f"Epsilon: {self.rl_agent.epsilon:.3f}")
        
        # Сохраняем статистику обучения
        training_stats = {
            "episodes": episodes,
            "final_epsilon": self.rl_agent.epsilon,
            "avg_reward": np.mean(total_rewards),
            "avg_distance": np.mean(total_distances),
            "avg_time": np.mean(total_times),
            "rewards_history": total_rewards,
            "distances_history": total_distances,
            "times_history": total_times
        }
        
        self.rl_agent.training_history.append(training_stats)
        
        print(f"✅ Обучение завершено! Средняя награда: {training_stats['avg_reward']:.2f}")
        
        return training_stats
    
    def save_model(self, filepath: str):
        """Сохранение обученной модели"""
        model_data = {
            'q_table': dict(self.rl_agent.q_table),
            'learning_rate': self.rl_agent.learning_rate,
            'discount_factor': self.rl_agent.discount_factor,
            'epsilon': self.rl_agent.epsilon,
            'training_history': self.rl_agent.training_history
        }
        
        with open(filepath, 'wb') as f:
            pickle.dump(model_data, f)
        
        print(f"✅ RL модель сохранена в {filepath}")
    
    def load_model(self, filepath: str):
        """Загрузка обученной модели"""
        if not os.path.exists(filepath):
            print(f"❌ Файл модели {filepath} не найден")
            return False
        
        with open(filepath, 'rb') as f:
            model_data = pickle.load(f)
        
        self.rl_agent.q_table = defaultdict(lambda: defaultdict(float), model_data['q_table'])
        self.rl_agent.learning_rate = model_data['learning_rate']
        self.rl_agent.discount_factor = model_data['discount_factor']
        self.rl_agent.epsilon = model_data['epsilon']
        self.rl_agent.training_history = model_data.get('training_history', [])
        
        print(f"✅ RL модель загружена из {filepath}")
        return True


# Глобальный экземпляр RL оптимизатора
rl_optimizer = RouteOptimizationRL()
