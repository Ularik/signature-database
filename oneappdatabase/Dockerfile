FROM python:3.12.2-slim

# Настройка окружения: не писать .pyc, не буферизовать логи
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

EXPOSE 8000

# Объединяем системные зависимости и чистим кэш в одном слое
RUN apt-get update && apt-get install -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

# Создаем директории и пользователя (безопасность)
RUN mkdir -p /usr/www/logs /usr/www/app/static && \
    useradd -m -d /usr/www ular && \
    chown -R ular:ular /usr/www

WORKDIR /usr/www/app/

# Сначала ставим зависимости (используем кэш, пока requirements.txt не изменится)
COPY --chown=ular:ular requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Копируем приложение
COPY --chown=ular:ular . .

# Переключаемся на пользователя
USER ular

# Запуск через Daphne
CMD ["gunicorn", "--bind", "0.0.0.0:8000", \
    "--workers", "4", "--access-logfile", "-", "CTI.wsgi:application"]