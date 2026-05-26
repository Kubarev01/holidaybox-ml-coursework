import { CalendarX, Info, Plus, Search, Trash2 } from "lucide-react";
import { useState } from "react";
import type { ForecastRequest, HorizonExceptRange } from "../types";
import { STORE_IDS, addWeeks, nextFriday, parseDateInput, toDateInputValue, weekOptions } from "../utils";

type ForecastFormState = {
  storeIds: number[];
  startDate: string;
  weekCount: number;
  exceptDates: string[];
  exceptRanges: HorizonExceptRange[];
};

type ForecastFormProps = {
  value: ForecastFormState;
  onChange: (value: ForecastFormState) => void;
  onSubmit: (request: ForecastRequest) => void;
  isLoading: boolean;
};

export function ForecastForm({ value, onChange, onSubmit, isLoading }: ForecastFormProps) {
  const [exceptDateDraft, setExceptDateDraft] = useState(value.startDate);
  const setValue = (patch: Partial<ForecastFormState>) => onChange({ ...value, ...patch });
  const weekCount = Math.max(1, value.weekCount);
  const endDate = toDateInputValue(addWeeks(parseDateInput(value.startDate), weekCount - 1));
  const forecastWeeks = weekOptions(value.startDate, weekCount);
  const startWeekChoices = weekOptions(toDateInputValue(nextFriday(new Date())), 52);
  const selectedExceptDate = forecastWeeks.includes(exceptDateDraft)
    ? exceptDateDraft
    : forecastWeeks[0] ?? value.startDate;

  const toggleStore = (storeId: number) => {
    const next = value.storeIds.includes(storeId)
      ? value.storeIds.filter((id) => id !== storeId)
      : [...value.storeIds, storeId].sort((a, b) => a - b);
    setValue({ storeIds: next });
  };

  const addExceptDate = () => {
    if (value.exceptDates.includes(selectedExceptDate)) return;
    setValue({ exceptDates: [...value.exceptDates, selectedExceptDate] });
  };

  const updateRange = (index: number, patch: Partial<HorizonExceptRange>) => {
    const ranges = value.exceptRanges.map((range, idx) => {
      if (idx !== index) return range;

      const nextRange = { ...range, ...patch };
      if (nextRange.end_date < nextRange.start_date) {
        nextRange.end_date = nextRange.start_date;
      }
      return nextRange;
    });
    setValue({ exceptRanges: ranges });
  };

  const validExceptDates = value.exceptDates.filter((date) => forecastWeeks.includes(date));
  const validExceptRanges = value.exceptRanges.filter(
    (range) => forecastWeeks.includes(range.start_date) && forecastWeeks.includes(range.end_date),
  );

  const payload: ForecastRequest = {
    model_version: "latest",
    store_ids: value.storeIds,
    horizon: {
      start_date: value.startDate,
      end_date: endDate,
      weeks: weekCount,
      ...(validExceptDates.length || validExceptRanges.length
        ? { except: { dates: validExceptDates, ranges: validExceptRanges } }
        : {}),
    },
  };

  const updateStartDate = (startDate: string) => {
    setExceptDateDraft(startDate);
    setValue({ startDate, exceptDates: [], exceptRanges: [] });
  };

  const updateWeekCount = (nextWeekCount: number) => {
    const safeWeekCount = Math.min(52, Math.max(1, nextWeekCount));
    const nextWeeks = weekOptions(value.startDate, safeWeekCount);
    setValue({
      weekCount: safeWeekCount,
      exceptDates: value.exceptDates.filter((date) => nextWeeks.includes(date)),
      exceptRanges: value.exceptRanges.filter(
        (range) => nextWeeks.includes(range.start_date) && nextWeeks.includes(range.end_date),
      ),
    });
  };

  return (
    <section className="panel controls-panel">
      <div className="section-heading">
        <div>
          <h2>Параметры прогноза</h2>
          <p>Выберите магазины, период и недели, которые нужно пропустить</p>
        </div>
        <button
          className="button primary"
          onClick={() => onSubmit(payload)}
          disabled={isLoading || value.storeIds.length === 0}
        >
          <Search size={17} />
          <span>{isLoading ? "Считаем" : "Построить"}</span>
        </button>
      </div>

      <div className="field-grid">
        <label className="field">
          <span>Первая неделя</span>
          <select
            title="Первая неделя прогноза."
            value={value.startDate}
            onChange={(event) => updateStartDate(event.target.value)}
          >
            {startWeekChoices.map((week) => (
              <option key={week} value={week}>
                {week}
              </option>
            ))}
          </select>
          <small>Стартовая неделя прогноза.</small>
        </label>
        <label className="field">
          <span>Количество недель</span>
          <input
            type="number"
            title="Сколько недель нужно спрогнозировать."
            min={1}
            max={52}
            value={weekCount}
            onChange={(event) => updateWeekCount(Number(event.target.value))}
          />
          <small>Последняя неделя: {endDate}.</small>
        </label>
      </div>

      <div className="hint-box">
        <Info size={16} />
        <span>
          Прогноз строится по выбранным магазинам. Одна точка на графике равна одной
          неделе продаж, поэтому горизонт 8 вернет 8 точек, а не 56 дневных значений.
        </span>
      </div>

      <div className="store-toolbar">
        <span title="Номер магазина берется из поля Store в датасете Walmart.">
          Магазины
        </span>
        <div>
          <button className="text-button" onClick={() => setValue({ storeIds: STORE_IDS.slice(0, 8) })}>
            1-8
          </button>
          <button className="text-button" onClick={() => setValue({ storeIds: STORE_IDS })}>
            Все
          </button>
          <button className="text-button" onClick={() => setValue({ storeIds: [] })}>
            Очистить
          </button>
        </div>
      </div>
      <p className="helper-text">Нажмите на номера магазинов, для которых нужен прогноз. Можно выбрать несколько сразу.</p>

      <div className="store-grid" aria-label="Выбор магазинов">
        {STORE_IDS.map((storeId) => (
          <button
            key={storeId}
            className={`store-chip ${value.storeIds.includes(storeId) ? "selected" : ""}`}
            onClick={() => toggleStore(storeId)}
          >
            {storeId}
          </button>
        ))}
      </div>

      <div className="exclusions">
        <div className="section-heading compact">
          <div>
            <h3>Исключить недели</h3>
            <p>Недельные точки с этими датами не попадут в результат</p>
          </div>
          <CalendarX size={18} />
        </div>

        <p className="helper-text">
          Исключение применяется только к неделям внутри выбранного горизонта.
        </p>

        <div className="inline-control">
          <select
            title="Недельная точка прогноза, которую нужно исключить из горизонта."
            value={selectedExceptDate}
            onChange={(event) => setExceptDateDraft(event.target.value)}
          >
            {forecastWeeks.map((week) => (
              <option key={week} value={week}>
                {week}
              </option>
            ))}
          </select>
          <button className="icon-button" onClick={addExceptDate} title="Добавить исключаемую неделю">
            <Plus size={17} />
          </button>
        </div>

        {value.exceptDates.length > 0 && (
          <div className="tag-list">
            {value.exceptDates.map((date) => (
              <button
                key={date}
                className="date-tag"
                onClick={() => setValue({ exceptDates: value.exceptDates.filter((item) => item !== date) })}
              >
                {date}
                <Trash2 size={13} />
              </button>
            ))}
          </div>
        )}

        <div className="section-heading compact range-heading">
          <h3>Исключить диапазоны недель</h3>
          <button
            className="icon-button"
            title="Добавить диапазон, недельные точки внутри которого нужно пропустить"
            onClick={() =>
              setValue({
                exceptRanges: [
                  ...value.exceptRanges,
                  { start_date: forecastWeeks[0] ?? value.startDate, end_date: forecastWeeks[0] ?? value.startDate },
                ],
              })
            }
          >
            <Plus size={17} />
          </button>
        </div>

        <div className="range-list">
          {value.exceptRanges.map((range, index) => (
            <div className="range-row" key={`${range.start_date}-${range.end_date}-${index}`}>
              <select
                title="Начало исключаемого периода"
                value={range.start_date}
                onChange={(event) => updateRange(index, { start_date: event.target.value })}
              >
                {forecastWeeks.map((week) => (
                  <option key={week} value={week}>
                    {week}
                  </option>
                ))}
              </select>
              <select
                title="Конец исключаемого периода"
                value={range.end_date}
                onChange={(event) => updateRange(index, { end_date: event.target.value })}
              >
                {forecastWeeks
                  .filter((week) => week >= range.start_date)
                  .map((week) => (
                    <option key={week} value={week}>
                      {week}
                    </option>
                  ))}
              </select>
              <button
                className="icon-button danger"
                title="Удалить диапазон"
                onClick={() =>
                  setValue({
                    exceptRanges: value.exceptRanges.filter((_, idx) => idx !== index),
                  })
                }
              >
                <Trash2 size={16} />
              </button>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

export type { ForecastFormState };
