# === Этап 1: Сборка React приложения ===
FROM node:20-alpine AS build
WORKDIR /app

COPY package*.json ./
RUN npm install

COPY . .
RUN npm run build

# === Этап 2: Лёгкий образ только со сборкой ===
# Раздачей занимается отдельный контейнер nginx (см. ../../docker-compose.yml).
# При запуске контейнер копирует свежую сборку в общий том /dist и завершается.
FROM alpine:3.20

COPY --from=build /app/dist /app/dist

CMD ["sh", "-c", "rm -rf /dist/* && cp -r /app/dist/. /dist/"]
