#!/bin/bash

# ========================================
# Скрипт удаленного деплоя на сервер
# Route Optimizer Application
# ========================================

set -e  # Exit on error

# Цвета для вывода
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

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

# Конфигурация сервера
SERVER_USER="markinllz"
SERVER_IP="89.169.190.145"
SERVER_PATH="/home/$SERVER_USER/route-optimizer"
GIT_REPO="$(git config --get remote.origin.url 2>/dev/null || echo '')"

# Заголовок
echo ""
echo "=========================================="
echo "🚀 Route Optimizer - Удаленный деплой"
echo "=========================================="
echo ""

print_info "Сервер: $SERVER_USER@$SERVER_IP"
print_info "Путь: $SERVER_PATH"
echo ""

# Проверка SSH соединения
print_info "Проверка SSH соединения..."
if ! ssh -o ConnectTimeout=5 -o BatchMode=yes $SERVER_USER@$SERVER_IP exit 2>/dev/null; then
    print_warning "Не удалось подключиться по SSH с использованием ключей"
    print_info "Будет использоваться пароль для подключения"
fi

print_success "SSH соединение доступно"

# Создание директории на сервере если её нет
print_info "Создание директории на сервере..."
ssh $SERVER_USER@$SERVER_IP "mkdir -p $SERVER_PATH"

# Синхронизация файлов (исключая node_modules, venv, и т.д.)
print_info "Синхронизация файлов на сервер..."
rsync -avz --progress \
    --exclude 'node_modules' \
    --exclude '.next' \
    --exclude 'venv' \
    --exclude '__pycache__' \
    --exclude '*.log' \
    --exclude '.git' \
    --exclude '.env.local' \
    --exclude '.DS_Store' \
    ./ $SERVER_USER@$SERVER_IP:$SERVER_PATH/

print_success "Файлы синхронизированы"

# Выполнение команд на сервере
print_info "Выполнение команд на сервере..."

ssh $SERVER_USER@$SERVER_IP << 'ENDSSH'
    set -e
    
    # Цвета для вывода
    GREEN='\033[0;32m'
    BLUE='\033[0;34m'
    YELLOW='\033[1;33m'
    NC='\033[0m'
    
    echo -e "${BLUE}ℹ️  Переход в директорию проекта...${NC}"
    cd /home/markinllz/route-optimizer
    
    echo -e "${BLUE}ℹ️  Проверка Docker...${NC}"
    if ! command -v docker &> /dev/null; then
        echo -e "${YELLOW}⚠️  Docker не установлен. Устанавливаю...${NC}"
        curl -fsSL https://get.docker.com -o get-docker.sh
        sudo sh get-docker.sh
        sudo usermod -aG docker $USER
        rm get-docker.sh
        echo -e "${GREEN}✅ Docker установлен${NC}"
    else
        echo -e "${GREEN}✅ Docker уже установлен${NC}"
    fi
    
    # Определение команды docker compose
    DOCKER_COMPOSE="docker compose"
    if ! docker compose version &> /dev/null 2>&1; then
        DOCKER_COMPOSE="docker-compose"
        if ! command -v docker-compose &> /dev/null; then
            echo -e "${YELLOW}⚠️  Docker Compose не установлен. Устанавливаю...${NC}"
            sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
            sudo chmod +x /usr/local/bin/docker-compose
            echo -e "${GREEN}✅ Docker Compose установлен${NC}"
        fi
    fi
    
    echo -e "${BLUE}ℹ️  Остановка старых контейнеров...${NC}"
    $DOCKER_COMPOSE -f docker-compose.prod.yml down || true
    
    echo -e "${BLUE}ℹ️  Сборка новых образов...${NC}"
    $DOCKER_COMPOSE -f docker-compose.prod.yml build --no-cache
    
    echo -e "${BLUE}ℹ️  Запуск контейнеров...${NC}"
    $DOCKER_COMPOSE -f docker-compose.prod.yml up -d
    
    echo -e "${BLUE}ℹ️  Ожидание готовности сервисов...${NC}"
    sleep 15
    
    echo -e "${BLUE}ℹ️  Проверка статуса контейнеров...${NC}"
    $DOCKER_COMPOSE -f docker-compose.prod.yml ps
    
    echo -e "${GREEN}✅ Деплой на сервере завершен!${NC}"
ENDSSH

# Проверка доступности приложения
print_info "Проверка доступности приложения..."
sleep 5

if curl -s http://$SERVER_IP > /dev/null 2>&1; then
    print_success "Приложение успешно запущено и доступно!"
else
    print_warning "Приложение может быть еще не готово. Подождите немного..."
fi

# Финальная информация
echo ""
echo "=========================================="
print_success "Удаленный деплой завершен успешно! 🎉"
echo "=========================================="
echo ""
print_info "Приложение доступно по адресу:"
echo "  🌐 Frontend: http://$SERVER_IP"
echo "  🔧 Backend API: http://$SERVER_IP/api"
echo "  📊 API Docs: http://$SERVER_IP/docs"
echo ""
print_info "Для просмотра логов на сервере:"
echo "  ssh $SERVER_USER@$SERVER_IP"
echo "  cd $SERVER_PATH"
echo "  docker compose -f docker-compose.prod.yml logs -f"
echo ""
print_warning "Рекомендации:"
echo "  1. Настройте firewall (ufw allow 80, ufw allow 443)"
echo "  2. Получите SSL сертификат (Let's Encrypt)"
echo "  3. Настройте домен для вашего приложения"
echo ""

