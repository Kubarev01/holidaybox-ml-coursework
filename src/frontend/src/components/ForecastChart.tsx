import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ForecastResponse } from "../types";
import {
  formatCompact,
  formatUnits,
  topStores,
  totalsByWeek,
  totalForResult,
} from "../utils";

type ForecastChartProps = {
  response: ForecastResponse | null;
};

export function ForecastChart({ response }: ForecastChartProps) {
  if (!response) {
    return (
      <section className="panel chart-panel empty-state">
        <h2>График прогноза</h2>
        <p>Слева выберите магазины и период, затем нажмите «Построить».</p>
      </section>
    );
  }

  const weekTotals = totalsByWeek(response);
  const storeTotals = topStores(response).map((result) => ({
    store: `Магазин ${result.store_id}`,
    units: totalForResult(result),
  }));

  return (
    <section className="panel chart-panel">
      <div className="section-heading">
        <div>
          <h2>Суммарный прогноз</h2>
          <p>Недельный прогноз по всем выбранным магазинам</p>
        </div>
        <span className="model-badge" title="Версия модели, которую вернул API прогноза">
          Модель {response.model_version}
        </span>
      </div>

      <div className="chart-wrap">
        <ResponsiveContainer width="100%" height={320}>
          <AreaChart data={weekTotals} margin={{ top: 12, right: 20, left: 8, bottom: 4 }}>
            <defs>
              <linearGradient id="demandFill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#2563eb" stopOpacity={0.28} />
                <stop offset="95%" stopColor="#2563eb" stopOpacity={0.02} />
              </linearGradient>
            </defs>
            <CartesianGrid stroke="#e5e7eb" vertical={false} />
            <XAxis dataKey="week" tick={{ fontSize: 12 }} tickMargin={10} />
            <YAxis tickFormatter={formatCompact} tick={{ fontSize: 12 }} width={58} />
            <Tooltip
              formatter={(value) => [formatUnits(Number(value)), "Прогноз"]}
              labelFormatter={(value) => `Неделя ${value}`}
            />
            <Area
              type="monotone"
              dataKey="units"
              stroke="#2563eb"
              strokeWidth={2}
              fill="url(#demandFill)"
              activeDot={{ r: 5 }}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      <div className="bar-section">
        <h3 title="Показывает магазины с самым большим суммарным прогнозом за выбранный период">
          Лидеры по объему продаж
        </h3>
        <div className="chart-wrap compact-chart">
          <ResponsiveContainer width="100%" height={180}>
            <BarChart data={storeTotals} margin={{ top: 8, right: 20, left: 8, bottom: 0 }}>
              <CartesianGrid stroke="#e5e7eb" vertical={false} />
              <XAxis dataKey="store" tick={{ fontSize: 12 }} />
              <YAxis tickFormatter={formatCompact} tick={{ fontSize: 12 }} width={58} />
              <Tooltip formatter={(value) => [formatUnits(Number(value)), "Прогноз"]} />
              <Bar dataKey="units" fill="#0f766e" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </section>
  );
}
