import { AlertTriangle, Boxes, CalendarDays, Sigma } from "lucide-react";
import type { ForecastResponse } from "../types";
import { formatCompact, formatUnits, uniqueForecastWeeks } from "../utils";

type SummaryCardsProps = {
  response: ForecastResponse | null;
};

export function SummaryCards({ response }: SummaryCardsProps) {
  const totalUnits =
    response?.results.reduce(
      (sum, result) => sum + result.forecast.reduce((inner, item) => inner + item.units, 0),
      0,
    ) ?? 0;
  const forecastWeeks = response ? uniqueForecastWeeks(response).length : 0;

  return (
    <section className="summary-grid">
      <article className="metric-card">
        <Boxes size={19} />
        <span title="Количество магазинов, для которых API успешно вернул прогноз">Магазины</span>
        <strong>{response ? response.meta.success_stores : "0"}</strong>
      </article>
      <article className="metric-card">
        <CalendarDays size={19} />
        <span title="Количество недельных точек в прогнозе после применения исключений">Недели прогноза</span>
        <strong>{forecastWeeks}</strong>
      </article>
      <article className="metric-card">
        <Sigma size={19} />
        <span title="Суммарный прогноз по всем выбранным магазинам">Всего продаж</span>
        <strong title={formatUnits(totalUnits)}>{formatCompact(totalUnits)}</strong>
      </article>
      <article className="metric-card">
        <AlertTriangle size={19} />
        <span title="Количество магазинов, для которых модель не найдена или API вернул ошибку">Ошибки</span>
        <strong>{response ? response.meta.failed_stores : "0"}</strong>
      </article>
    </section>
  );
}
