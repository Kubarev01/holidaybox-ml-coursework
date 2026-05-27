import type {
  ForecastRequest,
  ForecastResponse,
  LoginRequest,
  TokenPair,
  TrainResponse,
  UserResponse,
} from "./types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "/api";
const ACCESS_TOKEN_KEY = "holidaybox_access_token";
const REFRESH_TOKEN_KEY = "holidaybox_refresh_token";

export function getAccessToken(): string | null {
  return localStorage.getItem(ACCESS_TOKEN_KEY);
}

function getRefreshToken(): string | null {
  return localStorage.getItem(REFRESH_TOKEN_KEY);
}

function saveTokens(tokens: TokenPair): TokenPair {
  localStorage.setItem(ACCESS_TOKEN_KEY, tokens.access_token);
  localStorage.setItem(REFRESH_TOKEN_KEY, tokens.refresh_token);
  return tokens;
}

export function clearTokens() {
  localStorage.removeItem(ACCESS_TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await rawRequest(path, init);

  if (response.status === 401 && getRefreshToken()) {
    try {
      await refreshSession();
      const retryResponse = await rawRequest(path, init);
      if (retryResponse.ok) {
        if (retryResponse.status === 204) {
          return undefined as T;
        }
        return retryResponse.json() as Promise<T>;
      }
    } catch {
      clearTokens();
    }
  }

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `HTTP ${response.status}`);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}

async function rawRequest(path: string, init?: RequestInit): Promise<Response> {
  const token = getAccessToken();
  return fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(init?.headers ?? {}),
    },
    ...init,
  });
}

export function fetchForecast(payload: ForecastRequest): Promise<ForecastResponse> {
  return request<ForecastResponse>("/forecast", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function trainModels(): Promise<TrainResponse> {
  return request<TrainResponse>("/train");
}

export function health(): Promise<{ status: string }> {
  return request<{ status: string }>("/health");
}

export async function login(payload: LoginRequest): Promise<TokenPair> {
  const tokens = await request<TokenPair>("/auth/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  return saveTokens(tokens);
}

export async function refreshSession(): Promise<TokenPair> {
  const refreshToken = getRefreshToken();
  if (!refreshToken) {
    throw new Error("No refresh token");
  }

  const response = await fetch(`${API_BASE}/auth/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: refreshToken }),
  });

  if (!response.ok) {
    clearTokens();
    throw new Error("Session expired");
  }

  return saveTokens((await response.json()) as TokenPair);
}

export function me(): Promise<UserResponse> {
  return request<UserResponse>("/auth/me");
}

export async function logout(): Promise<void> {
  const refreshToken = getRefreshToken();
  try {
    await request<void>("/auth/logout", {
      method: "POST",
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
  } finally {
    clearTokens();
  }
}
