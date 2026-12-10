import axios, { type InternalAxiosRequestConfig } from "axios";
import { baseUrl } from "./constants";
import type { RootState } from "./app/store";
import type { Store } from "@reduxjs/toolkit";

const LOGIN_URL = "/api/token/pair";
const REFRESH_URL = "/api/token/refresh";

const axiosApi = axios.create({
  baseURL: baseUrl,
});

// Вызывается один раз в main.tsx после создания стора
export const addInterceptors = (store: Store<RootState>) => {
  axiosApi.interceptors.request.use((config: InternalAxiosRequestConfig) => {
    const token = store.getState().users.user?.token;

    if (token) {
      config.headers = config.headers || {};
      config.headers.Authorization = `Bearer ${token}`;
    }

    return config;
  });
};

axiosApi.interceptors.response.use(
  (res) => res,
  async (error) => {
    const originalRequest = error.config;

    if (
      error.response?.status !== 401 ||
      !originalRequest ||
      originalRequest._retry ||
      originalRequest.url === LOGIN_URL
    ) {
      return Promise.reject(error);
    }

    originalRequest._retry = true;

    // Динамический импорт — чтобы не было циклической зависимости store ↔ axiosApi
    const { store } = await import("./app/store.ts");
    const { updateAccessToken, delUser } = await import(
      "./components/user/store/userSlice.ts"
    );

    const refresh = localStorage.getItem("refresh");

    try {
      if (!refresh) throw new Error("Refresh token is missing");

      // Голый axios (без интерсепторов), чтобы 401 от refresh не зациклился
      const response = await axios.post<{ access: string; refresh?: string }>(
        REFRESH_URL,
        { refresh },
        { baseURL: baseUrl },
      );
      const newAccess = response.data.access;
      // Бэкенд возвращает и новый refresh — сохраняем на случай ротации токенов
      if (response.data.refresh) {
        localStorage.setItem("refresh", response.data.refresh);
      }

      store.dispatch(updateAccessToken(newAccess));
      originalRequest.headers.Authorization = `Bearer ${newAccess}`;
      return axiosApi(originalRequest);
    } catch {
      // Refresh-токен отсутствует или истёк — разлогиниваем, пользователь войдёт заново
      store.dispatch(delUser());
      return Promise.reject(error);
    }
  },
);

export default axiosApi;
