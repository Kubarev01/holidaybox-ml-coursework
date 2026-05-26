import type { ForecastRequest, ForecastResponse, TrainResponse } from "./types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `HTTP ${response.status}`);
  }

  return response.json() as Promise<T>;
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
