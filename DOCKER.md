# 🐳 Docker Guide - Route Optimizer

Полное руководство по использованию Docker для проекта оптимизации маршрутов.

## 📋 Содержание

- [Быстрый старт](#быстрый-старт)
- [Архитектура](#архитектура)
- [Команды](#команды)
- [Режимы работы](#режимы-работы)
- [Troubleshooting](#troubleshooting)
- [Best Practices](#best-practices)

---

## 🚀 Быстрый старт

### 1. Установка Docker

**Mac:**

```bash
brew install --cask docker
# Или скачайте Docker Desktop: https://www.docker.com/products/docker-desktop/
```

**Windows/Linux:**

- Скачайте [Docker Desktop](https://www.docker.com/products/docker-desktop/)

### 2. Проверка установки

```bash
docker --version
docker-compose --version
```

### 3. Запуск проекта

```bash
# Клонируйте репозиторий
git clone <repository-url>
cd our-opt

# Запустите всё приложение
docker-compose up
```

**Готово!** 🎉

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- Health Check: http://localhost:8000/health

---

## 🏗️ Архитектура

### Структура контейнеров

```
┌─────────────────────────────────────┐
│         Docker Compose              │
├─────────────────────────────────────┤
│                                     │
│  ┌──────────────┐  ┌─────────────┐  │
│  │   Frontend   │  │   Backend   │  │
│  │  (Next.js)   │  │  (FastAPI)  │  │
│  │              │  │             │  │
│  │  Port: 3000  │  │ Port: 8000  │  │
│  └──────────────┘  └─────────────┘  │
│         │                 │         │
│         └────network──────┘         │
│                                     │
└─────────────────────────────────────┘
```

### Файлы конфигурации

```
our-opt/
├── docker-compose.yml          # Production конфигурация
├── docker-compose.dev.yml      # Development конфигурация
├── Dockerfile                  # Frontend production build
├── Dockerfile.dev              # Frontend development build
├── .dockerignore               # Игнорируемые файлы
└── scripts/backend/
    ├── Dockerfile              # Backend build
    └── .dockerignore           # Игнорируемые файлы Backend
```

---

## 🛠️ Команды

### Основные команды

```bash
# Запустить всё приложение
docker-compose up

# Запустить в фоновом режиме (daemon)
docker-compose up -d

# Остановить контейнеры
docker-compose down

# Остановить и удалить volumes (БД, кэш)
docker-compose down -v

# Посмотреть логи
docker-compose logs

# Следить за логами в реальном времени
docker-compose logs -f

# Логи конкретного сервиса
docker-compose logs -f backend
docker-compose logs -f frontend
```

### Управление контейнерами

```bash
# Список запущенных контейнеров
docker-compose ps

# Перезапустить конкретный сервис
docker-compose restart backend
docker-compose restart frontend

# Остановить конкретный сервис
docker-compose stop backend

# Запустить остановленный сервис
docker-compose start backend
```

### Сборка образов

```bash
# Пересобрать образы
docker-compose build

# Пересобрать и запустить
docker-compose up --build

# Пересобрать конкретный сервис
docker-compose build backend

# Пересобрать без кэша (полная пересборка)
docker-compose build --no-cache
```

### Выполнение команд внутри контейнеров

```bash
# Зайти в контейнер backend
docker-compose exec backend bash

# Зайти в контейнер frontend
docker-compose exec frontend sh

# Выполнить команду в backend
docker-compose exec backend python -c "print('Hello from Docker!')"

# Установить новую зависимость в backend
docker-compose exec backend pip install new-package

# Запустить shell Python
docker-compose exec backend python
```

### Очистка

```bash
# Удалить все остановленные контейнеры
docker container prune

# Удалить неиспользуемые образы
docker image prune

# Удалить неиспользуемые volumes
docker volume prune

# Полная очистка системы Docker (осторожно!)
docker system prune -a --volumes
```

---

## 🎯 Режимы работы

### Production режим (docker-compose.yml)

**Для деплоя на сервер:**

```bash
docker-compose up -d
```

**Особенности:**

- ✅ Оптимизированные образы (multi-stage build)
- ✅ Минимальный размер контейнеров
- ✅ Автоматический перезапуск (restart: unless-stopped)
- ✅ Health checks
- ✅ Production сборка Next.js (standalone)

### Development режим (docker-compose.dev.yml)

**Для локальной разработки:**

```bash
docker-compose -f docker-compose.dev.yml up
```

**Особенности:**

- ✅ Hot reload (автоматическая перезагрузка при изменении кода)
- ✅ Volume mounting (код монтируется с хоста)
- ✅ Debug режим
- ✅ Логи в реальном времени
- ✅ Быстрая итерация

**Workflow разработки:**

1. Запустите контейнеры:

   ```bash
   docker-compose -f docker-compose.dev.yml up
   ```

2. Редактируйте код на своей машине

3. Изменения автоматически применяются в контейнере!

4. Остановите: `Ctrl+C`

---

## 🐛 Troubleshooting

### Проблема: Порт уже занят

**Ошибка:**

```
Error: bind: address already in use
```

**Решение:**

```bash
# Найти процесс на порту 8000
lsof -ti:8000 | xargs kill -9

# Найти процесс на порту 3000
lsof -ti:3000 | xargs kill -9

# Или остановите старые контейнеры
docker-compose down
```

### Проблема: Контейнер не запускается

**Проверьте логи:**

```bash
docker-compose logs backend
docker-compose logs frontend
```

**Пересоберите контейнеры:**

```bash
docker-compose down
docker-compose up --build
```

### Проблема: Изменения в коде не применяются

**Для production режима:**

```bash
# Нужно пересобрать образы
docker-compose down
docker-compose up --build
```

**Для dev режима:**

- Проверьте, что volumes правильно примонтированы
- Перезапустите: `docker-compose restart`

### Проблема: Ошибка "No space left on device"

**Очистите Docker:**

```bash
# Удалите неиспользуемые образы и контейнеры
docker system prune -a

# Удалите volumes (осторожно!)
docker volume prune
```

### Проблема: Backend не видит ML модель

**Проверьте volume:**

```bash
# Проверьте, что модель есть на хосте
ls -la scripts/backend/models/

# Зайдите в контейнер и проверьте
docker-compose exec backend ls -la /app/models/
```

### Проблема: Frontend не может подключиться к Backend

**В production режиме:**

- Frontend использует `http://backend:8000` (внутри Docker сети)
- С хоста используйте `http://localhost:8000`

**Проверьте сеть:**

```bash
docker network inspect our-opt_app-network
```

---

## 🎓 Best Practices

### 1. Используйте .dockerignore

Уменьшите размер контекста сборки:

```dockerignore
node_modules
.git
.next
*.log
```

### 2. Multi-stage builds

Для минимального размера образов (уже реализовано в Dockerfile):

```dockerfile
FROM node:20-alpine AS base
FROM base AS deps
FROM base AS builder
FROM base AS runner  # ← Финальный образ минимален
```

### 3. Health checks

Для мониторинга состояния сервисов:

```yaml
healthcheck:
  test: ['CMD', 'curl', '-f', 'http://localhost:8000/health']
  interval: 30s
  timeout: 10s
  retries: 3
```

### 4. Volumes для персистентности

Для сохранения данных между перезапусками:

```yaml
volumes:
  - ./scripts/backend/models:/app/models # ML модели
```

### 5. Environment variables

Для конфигурации без изменения кода:

```yaml
environment:
  - NODE_ENV=production
  - NEXT_PUBLIC_API_URL=http://backend:8000
```

### 6. Networks

Для изоляции сервисов:

```yaml
networks:
  app-network:
    driver: bridge
```

---

## 📊 Мониторинг

### Проверка ресурсов

```bash
# Статистика использования ресурсов
docker stats

# Использование конкретного контейнера
docker stats route-optimizer-backend
```

### Health checks

```bash
# Проверка здоровья backend
curl http://localhost:8000/health

# Результат:
# {
#   "status": "healthy",
#   "ml_model_loaded": true,
#   "service": "route-optimizer-backend"
# }
```

---

## 🚀 Деплой на сервер

### 1. Подготовка сервера

```bash
# Установите Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh

# Установите Docker Compose
sudo apt-get install docker-compose-plugin
```

### 2. Клонирование и запуск

```bash
# Клонируйте репозиторий
git clone <repository-url>
cd our-opt

# Запустите в production режиме
docker-compose up -d

# Проверьте логи
docker-compose logs -f
```

### 3. Обновление приложения

```bash
# Загрузите новые изменения
git pull

# Пересоберите и перезапустите
docker-compose up -d --build

# Или без даунтайма (rolling update)
docker-compose up -d --no-deps --build backend
docker-compose up -d --no-deps --build frontend
```

### 4. Мониторинг

```bash
# Проверьте статус
docker-compose ps

# Логи
docker-compose logs -f

# Health check
curl http://localhost:8000/health
```

---

## 📝 Полезные алиасы

Добавьте в `~/.zshrc` или `~/.bashrc`:

```bash
alias dcup='docker-compose up'
alias dcdn='docker-compose down'
alias dcps='docker-compose ps'
alias dclogs='docker-compose logs -f'
alias dcbuild='docker-compose build'
alias dcrestart='docker-compose restart'

# Development режим
alias dcdev='docker-compose -f docker-compose.dev.yml up'
```

---

## 🎉 Итоги

**С Docker вы получаете:**

- ✅ Быстрый старт: `docker-compose up`
- ✅ Изолированная среда
- ✅ Одинаковая работа везде
- ✅ Легкий деплой
- ✅ Простое масштабирование
- ✅ Автоматические health checks

**Основные команды:**

```bash
docker-compose up              # Запустить
docker-compose down            # Остановить
docker-compose logs -f         # Логи
docker-compose up --build      # Пересобрать
```

---

**Сделано с 🐳 для удобства разработки!**
