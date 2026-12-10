export interface SearchQueryParamsItems {
  value: string;
  key: string;
}

// Параметры запроса списков: бэкенд фильтрует только по search
// (поле определяет сам по виду строки), плюс пагинация limit/offset
export interface ListQuery {
  search?: string;
  limit: number;
  offset: number;
}

export interface BlackListIpItem {
  id: number;
  ip_source: string;
  attack_date: string; // ISO 8601 — дата и время обнаружения
  country_source: string;
  created_date: string | null; // ISO 8601, null у старых записей
  updated_date: string | null;
}

export interface BlackListIpData {
  total: number;
  result: BlackListIpItem[];
  limit: number;
  offset: number;
}

export interface BlackListUrlItem {
  id: number;
  url_source: string;
  attack_date: string; // ISO 8601 — дата и время обнаружения
  created_date: string | null; // ISO 8601, null у старых записей
  updated_date: string | null;
}

export interface BlackListUrlData {
  total: number;
  result: BlackListUrlItem[];
  limit: number;
  offset: number;
}

export interface BlackListCompromiseItem {
  id: number;
  cve: string | null;
  signature: string | null;
  description: string;
  response_measures: string;
  created_date: string | null; // ISO 8601, null у старых записей
  updated_date: string | null;
}

export interface BlackListCompromiseData {
  total: number;
  result: BlackListCompromiseItem[];
  limit: number;
  offset: number;
}


export interface User {
  email: string;
  token: string;
}

export interface RegisterPost {
  email: string;
  password: string;
}

export interface LoginPost {
  email: string;
  password: string;
}

export interface AuthResponse {
  email: string;
  refresh: string;
  access: string
}

export interface GlobalError {
  error: string;
}

export interface LoginError {
  detail: string;
  code: string;
}

export interface ValidationError {
  errors: {
    [key: string]: {
      name: string;
      message: string;
    };
  };
  message: string;
  name: string;
  _message: string;
}
