#!/bin/bash

# ========================================
# Скрипт деплоя для Route Optimizer
# ========================================

set -e  # Exit on error

# Цвета для вывода
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Функции для красивого вывода
print_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

# Заголовок
echo ""
echo "=========================================="
echo "🚀 Route Optimizer - Деплой скрипт"
echo "=========================================="
echo ""

# Проверка зависимостей
print_info "Проверка зависимостей..."

if ! command -v docker &> /dev/null; then
    print_error "Docker не установлен. Установите Docker: https://docs.docker.com/get-docker/"
    exit 1
fi

if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    print_error "Docker Compose не установлен. Установите Docker Compose"
    exit 1
fi

print_success "Все зависимости установлены"

# Определение команды docker compose
DOCKER_COMPOSE="docker compose"
if ! docker compose version &> /dev/null; then
    DOCKER_COMPOSE="docker-compose"
fi

# Проверка наличия .env файла
if [ ! -f .env.production ]; then
    print_warning "Файл .env.production не найден. Создайте его на основе .env.production"
    exit 1
fi

print_success "Конфигурация найдена"

# Остановка старых контейнеров
print_info "Остановка старых контейнеров..."
$DOCKER_COMPOSE -f docker-compose.prod.yml down

# Удаление старых образов (опционально)
read -p "Удалить старые Docker образы? (y/n): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    print_info "Удаление старых образов..."
    docker image prune -f
    print_success "Старые образы удалены"
fi

# Сборка новых образов
print_info "Сборка Docker образов..."
$DOCKER_COMPOSE -f docker-compose.prod.yml build --no-cache

print_success "Образы собраны"

# Запуск контейнеров
print_info "Запуск контейнеров..."
$DOCKER_COMPOSE -f docker-compose.prod.yml up -d

print_success "Контейнеры запущены"

# Ожидание готовности сервисов
print_info "Ожидание готовности сервисов..."
sleep 10

# Проверка статуса контейнеров
print_info "Проверка статуса контейнеров..."
$DOCKER_COMPOSE -f docker-compose.prod.yml ps

# Проверка здоровья backend
print_info "Проверка здоровья backend..."
for i in {1..30}; do
    if curl -s http://localhost/health > /dev/null 2>&1; then
        print_success "Backend работает!"
        break
    fi
    if [ $i -eq 30 ]; then
        print_error "Backend не отвечает после 30 секунд"
        $DOCKER_COMPOSE -f docker-compose.prod.yml logs backend
        exit 1
    fi
    sleep 1
done

# Проверка frontend
print_info "Проверка frontend..."
for i in {1..30}; do
    if curl -s http://localhost > /dev/null 2>&1; then
        print_success "Frontend работает!"
        break
    fi
    if [ $i -eq 30 ]; then
        print_error "Frontend не отвечает после 30 секунд"
        $DOCKER_COMPOSE -f docker-compose.prod.yml logs frontend
        exit 1
    fi
    sleep 1
done

# Финальная информация
echo ""
echo "=========================================="
print_success "Деплой завершен успешно! 🎉"
echo "=========================================="
echo ""
print_info "Приложение доступно по адресу:"
echo "  🌐 Frontend: http://localhost"
echo "  🔧 Backend API: http://localhost/api"
echo "  📊 API Docs: http://localhost/docs"
echo ""
print_info "Полезные команды:"
echo "  Просмотр логов: $DOCKER_COMPOSE -f docker-compose.prod.yml logs -f"
echo "  Остановка: $DOCKER_COMPOSE -f docker-compose.prod.yml down"
echo "  Перезапуск: $DOCKER_COMPOSE -f docker-compose.prod.yml restart"
echo "  Статус: $DOCKER_COMPOSE -f docker-compose.prod.yml ps"
echo ""
print_warning "Не забудьте настроить firewall и открыть порты 80 и 443!"
echo ""

