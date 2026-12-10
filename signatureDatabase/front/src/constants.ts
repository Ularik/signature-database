// Пустая строка — запросы идут на тот же origin, с которого открыт фронтенд:
// в проде их проксирует Nginx, в dev — прокси Vite (vite.config.ts).
// VITE_API_URL позволяет при сборке указать другой адрес API.
export const baseUrl: string = import.meta.env.VITE_API_URL ?? "";

// Размер страницы в таблицах (бэкенд по умолчанию тоже отдаёт 10)
export const PAGE_LIMIT = 10;
