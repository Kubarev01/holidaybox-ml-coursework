import { AlertCircle } from "lucide-react";
import type { ForecastResponse } from "../types";
import { forecastWeek, formatUnits, totalForResult } from "../utils";

type ForecastTableProps = {
  response: ForecastResponse | null;
};

export function ForecastTable({ response }: ForecastTableProps) {
  if (!response) {
    return (
      <section className="panel table-panel empty-state">
        <h2>Прогноз по магазинам</h2>
        <p>После запуска прогноза здесь появится таблица по каждому магазину.</p>
      </section>
    );
  }

  const rows = response.results
    .map((result) => ({
      storeId: result.store_id,
      total: totalForResult(result),
      average: result.forecast.length ? totalForResult(result) / result.forecast.length : 0,
      peak: result.forecast.reduce((max, item) => Math.max(max, item.units), 0),
      firstWeek: result.forecast[0] ? forecastWeek(result.forecast[0]) : "-",
      lastWeek: result.forecast.at(-1) ? forecastWeek(result.forecast.at(-1)!) : "-",
    }))
    .sort((a, b) => b.total - a.total);

  return (
    <section className="panel table-panel">
      <div className="section-heading">
        <div>
          <h2>Прогноз по магазинам</h2>
          <p>Магазины отсортированы по суммарному прогнозу за период</p>
        </div>
      </div>

      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th title="Номер магазина из датасета Walmart">Магазин</th>
              <th>Недели</th>
              <th title="Сумма прогнозов за выбранный период">Итого</th>
              <th title="Среднее значение прогноза на одну неделю">Среднее/неделя</th>
              <th title="Максимальный прогноз на одну неделю">Пик</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.storeId}>
                <td>Магазин {row.storeId}</td>
                <td>
                  {row.firstWeek} - {row.lastWeek}
                </td>
                <td>{formatUnits(row.total)}</td>
                <td>{formatUnits(Math.round(row.average))}</td>
                <td>{formatUnits(row.peak)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {response.errors.length > 0 && (
        <div className="error-list">
          {response.errors.map((error) => (
            <div className="error-item" key={`${error.store_id}-${error.code}`}>
              <AlertCircle size={16} />
              <span>
                Магазин {error.store_id}: {error.message}
              </span>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
