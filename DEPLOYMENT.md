# 🚀 Инструкция по деплою Route Optimizer

Подробное руководство по развертыванию приложения на продакшн сервере.

## 📋 Содержание

1. [Предварительные требования](#предварительные-требования)
2. [Быстрый деплой (автоматический)](#быстрый-деплой-автоматический)
3. [Ручной деплой](#ручной-деплой)
4. [Настройка сервера](#настройка-сервера)
5. [SSL сертификат](#ssl-сертификат)
6. [Обслуживание](#обслуживание)
7. [Траблшутинг](#траблшутинг)

---

## 🔧 Предварительные требования

### На вашем компьютере:

- Git
- SSH доступ к серверу
- rsync (для синхронизации файлов)

### На сервере:

- Ubuntu 20.04+ / Debian 10+ / CentOS 8+
- Минимум 2GB RAM
- Минимум 20GB свободного места на диске
- Открытые порты: 80 (HTTP), 443 (HTTPS), 22 (SSH)
- Docker и Docker Compose (будут установлены автоматически)

---

## ⚡ Быстрый деплой (автоматический)

### Вариант 1: Автоматический деплой на сервер

Самый простой способ - использовать автоматический скрипт деплоя:

```bash
# 1. Убедитесь, что вы в корне проекта
cd /Users/dukuk/Desktop/our-opt

# 2. Запустите скрипт автоматического деплоя
./deploy-to-server.sh
```

**Что делает скрипт:**

- ✅ Проверяет SSH соединение с сервером
- ✅ Создает необходимые директории
- ✅ Синхронизирует файлы проекта
- ✅ Устанавливает Docker (если не установлен)
- ✅ Собирает и запускает Docker контейнеры
- ✅ Проверяет работоспособность приложения

**После завершения скрипта:**
Приложение будет доступно по адресу: **http://89.169.190.145**

---

## 🔨 Ручной деплой

Если вы хотите больше контроля или автоматический скрипт не работает:

### Шаг 1: Подключитесь к серверу

```bash
ssh markinllz@89.169.190.145
```

### Шаг 2: Установите необходимые пакеты

```bash
# Обновите систему
sudo apt update && sudo apt upgrade -y

# Установите Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
rm get-docker.sh

# Перелогиньтесь для применения прав Docker
exit
ssh markinllz@89.169.190.145

# Проверьте установку Docker
docker --version
docker compose version
```

### Шаг 3: Клонируйте или скопируйте проект

**Вариант A: Через Git (рекомендуется)**

```bash
cd ~
git clone <ваш-репозиторий> route-optimizer
cd route-optimizer
```

**Вариант B: Через rsync (с локального компьютера)**

На вашем локальном компьютере:

```bash
rsync -avz --progress \
    --exclude 'node_modules' \
    --exclude '.next' \
    --exclude 'venv' \
    --exclude '__pycache__' \
    --exclude '*.log' \
    --exclude '.git' \
    ./ markinllz@89.169.190.145:~/route-optimizer/
```

### Шаг 4: Запустите приложение

```bash
cd ~/route-optimizer

# Запустите контейнеры
docker compose -f docker-compose.prod.yml up -d --build

# Проверьте статус
docker compose -f docker-compose.prod.yml ps

# Посмотрите логи
docker compose -f docker-compose.prod.yml logs -f
```

### Шаг 5: Проверьте работу

Откройте в браузере: **http://89.169.190.145**

---

## 🛠️ Настройка сервера

### Настройка Firewall (UFW)

```bash
# Включите firewall
sudo ufw enable

# Разрешите SSH (важно!)
sudo ufw allow 22/tcp

# Разрешите HTTP и HTTPS
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp

# Проверьте статус
sudo ufw status
```

### Автозапуск Docker

Docker контейнеры настроены с `restart: always`, поэтому они автоматически запустятся после перезагрузки сервера.

Проверить:

```bash
sudo systemctl enable docker
sudo systemctl status docker
```

---

## 🔒 SSL сертификат (HTTPS)

Для безопасного соединения рекомендуется настроить SSL сертификат.

### Вариант 1: Let's Encrypt (бесплатный, рекомендуется)

```bash
# Установите Certbot
sudo apt install certbot

# Получите сертификат (замените на ваш домен)
sudo certbot certonly --standalone -d your-domain.com

# Сертификаты будут сохранены в:
# /etc/letsencrypt/live/your-domain.com/fullchain.pem
# /etc/letsencrypt/live/your-domain.com/privkey.pem
```

### Настройте nginx для HTTPS

1. Отредактируйте `nginx/nginx.conf` и раскомментируйте HTTPS блок
2. Обновите пути к сертификатам
3. Перезапустите контейнеры:

```bash
docker compose -f docker-compose.prod.yml restart nginx
```

### Автоматическое обновление сертификата

```bash
# Добавьте в crontab
sudo crontab -e

# Добавьте строку:
0 0 1 * * certbot renew --quiet && docker compose -f ~/route-optimizer/docker-compose.prod.yml restart nginx
```

---

## 🔄 Обслуживание

### Обновление приложения

**Через Git:**

```bash
ssh markinllz@89.169.190.145
cd ~/route-optimizer
git pull
docker compose -f docker-compose.prod.yml up -d --build
```

**Через автоматический скрипт (с локального компьютера):**

```bash
./deploy-to-server.sh
```

### Просмотр логов

```bash
# Все логи
docker compose -f docker-compose.prod.yml logs -f

# Только backend
docker compose -f docker-compose.prod.yml logs -f backend

# Только frontend
docker compose -f docker-compose.prod.yml logs -f frontend

# Только nginx
docker compose -f docker-compose.prod.yml logs -f nginx
```

### Перезапуск сервисов

```bash
# Перезапуск всех сервисов
docker compose -f docker-compose.prod.yml restart

# Перезапуск конкретного сервиса
docker compose -f docker-compose.prod.yml restart backend
docker compose -f docker-compose.prod.yml restart frontend
docker compose -f docker-compose.prod.yml restart nginx
```

### Остановка приложения

```bash
docker compose -f docker-compose.prod.yml down
```

### Полная очистка (удаление данных)

```bash
docker compose -f docker-compose.prod.yml down -v
docker system prune -a
```

---

## 🐛 Траблшутинг

### Приложение не открывается

1. **Проверьте статус контейнеров:**

```bash
docker compose -f docker-compose.prod.yml ps
```

2. **Проверьте логи:**

```bash
docker compose -f docker-compose.prod.yml logs -f
```

3. **Проверьте firewall:**

```bash
sudo ufw status
# Должны быть разрешены порты 80 и 443
```

4. **Проверьте, что Docker запущен:**

```bash
sudo systemctl status docker
```

### Backend не отвечает

1. **Проверьте логи backend:**

```bash
docker compose -f docker-compose.prod.yml logs backend
```

2. **Проверьте health check:**

```bash
docker inspect route-optimizer-backend | grep -A 10 Health
```

3. **Перезапустите backend:**

```bash
docker compose -f docker-compose.prod.yml restart backend
```

### Frontend показывает ошибки API

1. **Проверьте переменные окружения:**

```bash
docker compose -f docker-compose.prod.yml config
```

2. **Проверьте, что backend доступен:**

```bash
curl http://localhost/api/
```

3. **Проверьте nginx конфигурацию:**

```bash
docker compose -f docker-compose.prod.yml exec nginx nginx -t
```

### Недостаточно места на диске

```bash
# Очистите неиспользуемые Docker образы
docker system prune -a

# Проверьте использование диска
df -h

# Удалите старые логи
sudo journalctl --vacuum-time=7d
```

### Низкая производительность

```bash
# Проверьте использование ресурсов
docker stats

# Добавьте больше RAM серверу
# Оптимизируйте количество worker processes в nginx
```

---

## 📊 Мониторинг

### Проверка работоспособности

```bash
# Health check backend
curl http://localhost/health

# Проверка frontend
curl http://localhost

# Проверка API
curl http://localhost/api/
```

### Использование ресурсов

```bash
# Мониторинг в реальном времени
docker stats

# Использование диска
docker system df
```

### Логирование

Логи автоматически собираются Docker. Для централизованного логирования можно использовать:

- ELK Stack (Elasticsearch, Logstash, Kibana)
- Graylog
- Loki + Grafana

---

## 🌐 Настройка домена

Если у вас есть домен (например, route-optimizer.com):

1. **Настройте DNS записи:**

   - A запись: `route-optimizer.com` → `89.169.190.145`
   - A запись: `www.route-optimizer.com` → `89.169.190.145`

2. **Обновите nginx конфигурацию:**

   ```nginx
   server_name route-optimizer.com www.route-optimizer.com;
   ```

3. **Получите SSL сертификат:**

   ```bash
   sudo certbot certonly --standalone -d route-optimizer.com -d www.route-optimizer.com
   ```

4. **Перезапустите nginx:**
   ```bash
   docker compose -f docker-compose.prod.yml restart nginx
   ```

---

## 💡 Лучшие практики

1. **Регулярные бэкапы**

   - Настройте автоматические бэкапы ML моделей
   - Бэкапьте базу данных (если используется)

2. **Мониторинг**

   - Используйте Uptime monitoring (UptimeRobot, Pingdom)
   - Настройте алерты на email/Telegram

3. **Безопасность**

   - Регулярно обновляйте систему и Docker образы
   - Используйте сильные пароли
   - Ограничьте SSH доступ (только по ключам)
   - Настройте fail2ban

4. **Производительность**
   - Используйте CDN для статических файлов
   - Включите кеширование в nginx
   - Оптимизируйте размеры Docker образов

---

## 📞 Поддержка

При возникновении проблем:

1. Проверьте логи: `docker compose -f docker-compose.prod.yml logs -f`
2. Проверьте статус: `docker compose -f docker-compose.prod.yml ps`
3. Перезапустите: `docker compose -f docker-compose.prod.yml restart`

---

**Удачного деплоя! 🚀**
