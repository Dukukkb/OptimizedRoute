#!/usr/bin/env python3
"""
Скрипт для обучения ML модели предсказания трафика
"""
import os
import sys
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from traffic_predictor import TrafficPredictor
from yandex_traffic_collector import YandexTrafficCollector

def main():
    # Создаем директорию для моделей
    os.makedirs("models", exist_ok=True)
    
    # Инициализируем предсказатель
    predictor = TrafficPredictor()
    predictor.force_retrain()
    
    # Загружаем данные
    real_data_file = "yandex_traffic_data.csv"
    if not os.path.exists(real_data_file):
        print("❌ Данные не найдены! Запустите: python collect_demo_data.py")
        return
    
    collector = YandexTrafficCollector("dummy_key")
    training_data = collector.load_data(real_data_file)
    training_data['datetime'] = pd.to_datetime(training_data['datetime'])
    
    # Обучаем модель
    train_score, val_score = predictor.train_model(training_data)

if __name__ == "__main__":
    main()