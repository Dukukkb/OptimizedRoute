# 🗺️ Центр-Инвест - Оптимизация маршрутов

Современное веб-приложение для интеллектуальной оптимизации маршрутов предпринимателей. Экономьте время, планируя оптимальные маршруты для встреч, поездок и деловых визитов.

![Next.js](https://img.shields.io/badge/Next.js-16.0-black?style=flat&logo=next.js)
![React](https://img.shields.io/badge/React-19.2-blue?style=flat&logo=react)
![TypeScript](https://img.shields.io/badge/TypeScript-5-blue?style=flat&logo=typescript)
![Python](https://img.shields.io/badge/Python-3.8+-green?style=flat&logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104-teal?style=flat&logo=fastapi)

## ✨ Возможности

- 📍 **Управление адресами** - добавление и удаление точек маршрута
- 📤 **Импорт адресов** - загрузка адресов из CSV, TXT или JSON файлов
- 🗺️ **Интеграция с Яндекс.Картами** - визуализация маршрутов в реальном времени
- 🧮 **Умная оптимизация** - использование алгоритмов TSP для поиска оптимального маршрута
- 📊 **Статистика экономии** - расчет сэкономленного времени и расстояния
- 📥 **Экспорт маршрутов** - сохранение результатов в JSON формате
- 🎨 **Современный UI** - красивый и отзывчивый интерфейс на базе Radix UI
- 🌓 **Темная тема** - поддержка светлой и темной темы оформления

## 🚀 Быстрый старт

### 🐳 Способ 1: Docker Compose (Рекомендуется!)

**Преимущества:**

- ✅ Одна команда для запуска всего проекта
- ✅ Не нужно устанавливать Node.js, Python, зависимости
- ✅ Работает одинаково на всех ОС (Mac, Windows, Linux)
- ✅ Изолированная среда, не засоряет систему

**Предварительные требования:**

- **Docker** 20+ ([установить здесь](https://docs.docker.com/get-docker/))
- **Docker Compose** v2+ (обычно идёт с Docker Desktop)

**Запуск:**

```bash
# Клонируйте репозиторий
git clone <repository-url>
cd our-opt

# Запустите всё приложение одной командой
docker-compose up

# Или в фоновом режиме:
docker-compose up -d

# Остановка:
docker-compose down
```

**Готово!** 🎉

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000

**Режим разработки (с hot reload):**

```bash
# Запуск в режиме разработки
docker-compose -f docker-compose.dev.yml up

# При изменении кода - автоматический перезапуск!
```

---

### 📦 Способ 2: Локальная установка

**Предварительные требования:**

- **Node.js** 18+ и **pnpm** (рекомендуется)
- **Python** 3.8+
- **API ключ Яндекс.Карт** ([получить здесь](https://developer.tech.yandex.ru/))

### Установка

#### 1. Клонирование репозитория

```bash
git clone <repository-url>
cd our-opt
```

#### 2. Установка зависимостей Frontend

```bash
pnpm install
```

#### 3. Установка зависимостей Backend

```bash
cd scripts/backend
pip install -r requirements.txt
```

#### 4. Настройка API ключей

**Backend:**

- Откройте `scripts/backend/main.py`
- Замените `YOUR_API_KEY_HERE` на ваш API ключ Яндекс.Геокодера

**Frontend (Яндекс.Карты):**

- Откройте `components/yandex-map.tsx`
- Добавьте ваш API ключ для Яндекс.Карт

### Запуск приложения

#### 1. Запустите Backend сервер

```bash
cd scripts/backend
python main.py
```

Сервер запустится на `http://localhost:8000`

#### 2. Запустите Frontend (в новом терминале)

```bash
pnpm dev
```

Приложение будет доступно на `http://localhost:3000`

## 📁 Структура проекта

```
our-opt/
├── app/                      # Next.js App Router
│   ├── globals.css          # Глобальные стили
│   ├── layout.tsx           # Корневой layout
│   └── page.tsx             # Главная страница
├── components/              # React компоненты
│   ├── ui/                  # UI компоненты (Radix UI)
│   ├── address-form.tsx     # Форма добавления адресов
│   ├── address-list.tsx     # Список адресов
│   ├── optimized-route-display.tsx  # Отображение результатов
│   ├── route-optimizer.tsx  # Главный компонент оптимизатора
│   └── yandex-map.tsx       # Интеграция с Яндекс.Картами
├── hooks/                   # React hooks
├── lib/                     # Утилиты
├── scripts/backend/         # Python Backend
│   ├── main.py             # FastAPI сервер
│   ├── requirements.txt    # Python зависимости
│   └── README.md           # Документация Backend
└── public/                  # Статические файлы
```

## 🔧 Технологии

### Frontend

- **[Next.js 16](https://nextjs.org/)** - React фреймворк с App Router
- **[React 19](https://react.dev/)** - Библиотека для построения UI
- **[TypeScript](https://www.typescriptlang.org/)** - Типизация
- **[Tailwind CSS 4](https://tailwindcss.com/)** - Utility-first CSS фреймворк
- **[Radix UI](https://www.radix-ui.com/)** - Примитивы для доступных компонентов
- **[React Hook Form](https://react-hook-form.com/)** - Управление формами
- **[Zod](https://zod.dev/)** - Валидация схем
- **[Lucide React](https://lucide.dev/)** - Иконки
- **[next-themes](https://github.com/pacocoursey/next-themes)** - Управление темами

### Backend

- **[FastAPI](https://fastapi.tiangolo.com/)** - Современный Python веб-фреймворк
- **[Uvicorn](https://www.uvicorn.org/)** - ASGI сервер
- **[Pydantic](https://pydantic.dev/)** - Валидация данных
- **[Requests](https://requests.readthedocs.io/)** - HTTP клиент для работы с API
- **Яндекс.Геокодер API** - Геокодирование адресов

## 🧮 Алгоритмы оптимизации

Приложение использует два алгоритма решения задачи коммивояжёра (TSP):

### Brute Force (≤8 адресов)

- Перебор всех возможных перестановок
- Гарантирует нахождение оптимального решения
- Сложность: O(n!)
- Используется для небольших маршрутов

### Greedy/Nearest Neighbor (>8 адресов)

- Жадный алгоритм ближайшего соседа
- Быстрая аппроксимация
- Сложность: O(n²)
- Используется для больших маршрутов

## 📊 API Endpoints

### Backend API (http://localhost:8000)

#### `GET /`

Проверка работоспособности сервера

#### `POST /optimize`

Оптимизация маршрута

**Request:**

```json
{
	"addresses": [
		"Ростов-на-Дону, ул. Большая Садовая, 115",
		"Ростов-на-Дону, пр. Буденновский, 93",
		"Ростов-на-Дону, ул. Красноармейская, 170"
	]
}
```

**Response:**

```json
{
  "optimized_addresses": [...],
  "total_distance": 5420.5,
  "total_time": 489.0,
  "savings": {
    "distance": 1250.3,
    "time": 112.5
  }
}
```

## 🎯 Использование

1. **Добавьте адреса** - введите адреса точек вашего маршрута
2. **Нажмите "Оптимизировать маршрут"** - приложение рассчитает оптимальный порядок посещения
3. **Изучите результаты** - посмотрите на карту и статистику экономии
4. **Экспортируйте маршрут** - сохраните результат для дальнейшего использования

## 🛠️ Скрипты разработки

### С Docker:

```bash
# Запуск всего проекта (production)
docker-compose up

# Запуск в фоновом режиме
docker-compose up -d

# Запуск в режиме разработки (hot reload)
docker-compose -f docker-compose.dev.yml up

# Остановка контейнеров
docker-compose down

# Просмотр логов
docker-compose logs -f

# Перестроить контейнеры (после изменения Dockerfile)
docker-compose up --build

# Очистка всех контейнеров и volumes
docker-compose down -v
```

### Без Docker:

```bash
# Запуск dev сервера
pnpm dev

# Сборка для production
pnpm build

# Запуск production сервера
pnpm start

# Линтинг кода
pnpm lint
```

## 📝 Особенности реализации

- **Первый адрес** всегда остаётся начальной точкой маршрута
- **Расчёт расстояний** использует формулу гаверсинусов
- **Оценка времени** основана на средней скорости движения 40 км/ч
- **CORS** настроен для работы с любыми источниками (в production рекомендуется ограничить)
- **Геокодирование** выполняется автоматически при добавлении адресов

## 🔐 Безопасность

⚠️ **Важно**: Перед развёртыванием в production:

1. Храните API ключи в переменных окружения (`.env.local`)
2. Настройте CORS политики для конкретных доменов
3. Добавьте rate limiting для API endpoints
4. Используйте HTTPS для всех запросов

## 🚀 Deployment

### 🐳 Docker (Рекомендуется для Production)

**На любом сервере с Docker:**

```bash
# 1. Склонируйте репозиторий на сервер
git clone <repository-url>
cd our-opt

# 2. Запустите в production режиме
docker-compose up -d

# 3. Готово! Приложение работает
```

**Для обновления:**

```bash
git pull
docker-compose up -d --build
```

### Vercel (Frontend) + Railway (Backend)

**Vercel (Frontend):**

```bash
# Подключите ваш проект к Vercel
vercel

# Добавьте переменные окружения в настройках Vercel
```

**Railway/Render (Backend):**

1. Создайте новый сервис Python
2. Укажите `scripts/backend/main.py` как entry point
3. Добавьте переменную окружения с API ключом
4. Обновите URL backend в frontend

### Docker Hub (для команды)

```bash
# Публикация образов
docker-compose build
docker tag our-opt-backend:latest yourname/route-optimizer-backend:latest
docker tag our-opt-frontend:latest yourname/route-optimizer-frontend:latest
docker push yourname/route-optimizer-backend:latest
docker push yourname/route-optimizer-frontend:latest

# Использование в команде
docker-compose pull
docker-compose up -d
```

## 🤝 Вклад в проект

Мы приветствуем вклад в развитие проекта! Если у вас есть идеи по улучшению:

1. Форкните репозиторий
2. Создайте ветку для новой функции (`git checkout -b feature/AmazingFeature`)
3. Закоммитьте изменения (`git commit -m 'Add some AmazingFeature'`)
4. Отправьте изменения в ветку (`git push origin feature/AmazingFeature`)
5. Откройте Pull Request

## 📄 Лицензия

Этот проект создан для Центр-Инвест Банка.

## 👥 Авторы

Разработано для оптимизации времени предпринимателей и повышения эффективности деловых поездок.

## 📞 Поддержка

При возникновении проблем или вопросов:

1. Проверьте раздел [Issues](../../issues)
2. Убедитесь, что Backend сервер запущен на порту 8000
3. Проверьте правильность API ключей Яндекс.Карт
4. Проверьте консоль браузера на наличие ошибок

---

**Сделано с ❤️ для предпринимателей**
