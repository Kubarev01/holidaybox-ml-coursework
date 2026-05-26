import type { ForecastResponse, ForecastResult } from "./types";

export const STORE_IDS = Array.from({ length: 45 }, (_, index) => index + 1);

export function formatUnits(value: number): string {
  return new Intl.NumberFormat("ru-RU").format(value);
}

export function formatCompact(value: number): string {
  return new Intl.NumberFormat("ru-RU", {
    notation: "compact",
    maximumFractionDigits: 1,
  }).format(value);
}

export function toDateInputValue(date: Date): string {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

export function parseDateInput(value: string): Date {
  const [year, month, day] = value.split("-").map(Number);
  return new Date(year, month - 1, day);
}

export function addDays(date: Date, days: number): Date {
  const next = new Date(date);
  next.setDate(next.getDate() + days);
  return next;
}

export function addWeeks(date: Date, weeks: number): Date {
  return addDays(date, weeks * 7);
}

export function nextFriday(date: Date): Date {
  const next = new Date(date);
  const day = next.getDay();
  const daysUntilFriday = (5 - day + 7) % 7;
  return addDays(next, daysUntilFriday);
}

export function weekOptions(startDate: string, count: number): string[] {
  const start = parseDateInput(startDate);
  const safeCount = Math.max(0, count);
  return Array.from({ length: safeCount }, (_, index) => toDateInputValue(addWeeks(start, index)));
}

export function totalForResult(result: ForecastResult): number {
  return result.forecast.reduce((sum, item) => sum + item.units, 0);
}

export function forecastWeek(item: { forecast_week?: string; forecast_date?: string }): string {
  return item.forecast_week ?? item.forecast_date ?? "";
}

export function uniqueForecastWeeks(response: ForecastResponse): string[] {
  const weeks = new Set<string>();
  response.results.forEach((result) => {
    result.forecast.forEach((item) => {
      const week = forecastWeek(item);
      if (week) weeks.add(week);
    });
  });

  return Array.from(weeks).sort((a, b) => a.localeCompare(b));
}

export function totalsByWeek(response: ForecastResponse) {
  const totals = new Map<string, number>();
  response.results.forEach((result) => {
    result.forecast.forEach((item) => {
      const week = forecastWeek(item);
      if (!week) return;
      totals.set(week, (totals.get(week) ?? 0) + item.units);
    });
  });

  return Array.from(totals.entries())
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([week, units]) => ({ week, units }));
}

export function topStores(response: ForecastResponse) {
  return [...response.results]
    .sort((a, b) => totalForResult(b) - totalForResult(a))
    .slice(0, 6);
}
