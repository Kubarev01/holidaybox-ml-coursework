import type { ForecastResponse } from "../types";
import { forecastWeek, formatUnits } from "../utils";

type DetailPanelProps = {
  response: ForecastResponse | null;
  selectedStoreId: number | null;
  onSelectStore: (storeId: number) => void;
};

export function DetailPanel({ response, selectedStoreId, onSelectStore }: DetailPanelProps) {
  const results = response?.results ?? [];
  const selected = results.find((result) => result.store_id === selectedStoreId) ?? results[0];

  return (
    <section className="panel detail-panel">
      <div className="section-heading">
        <div>
          <h2>Детализация по неделям</h2>
          <p>Прогноз на каждую неделю</p>
        </div>
        {results.length > 0 && (
          <select
            value={selected?.store_id ?? ""}
            onChange={(event) => onSelectStore(Number(event.target.value))}
          >
            {results.map((result) => (
              <option key={result.store_id} value={result.store_id}>
                Магазин {result.store_id}
              </option>
            ))}
          </select>
        )}
      </div>

      {!selected ? (
        <p className="muted">Магазин не выбран.</p>
      ) : (
        <div className="date-record-grid">
          {selected.forecast.map((item) => (
            <div className="date-record" key={`${selected.store_id}-${forecastWeek(item)}`}>
              <span>{forecastWeek(item)}</span>
              <strong>{formatUnits(item.units)}</strong>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
