import { useEffect, useMemo, useState } from "react";
import { AlertCircle, CheckCircle2 } from "lucide-react";
import { fetchForecast, getAccessToken, health, logout, me, trainModels } from "./api";
import { DetailPanel } from "./components/DetailPanel";
import { ForecastChart } from "./components/ForecastChart";
import { ForecastForm, type ForecastFormState } from "./components/ForecastForm";
import { ForecastTable } from "./components/ForecastTable";
import { LoginPage } from "./components/LoginPage";
import { Shell } from "./components/Shell";
import { SummaryCards } from "./components/SummaryCards";
import type { ForecastResponse, TrainResponse } from "./types";
import { addWeeks, nextFriday, parseDateInput, toDateInputValue } from "./utils";

const today = new Date();
const defaultStart = toDateInputValue(nextFriday(today));

export function App() {
  const [username, setUsername] = useState<string | null>(null);
  const [apiStatus, setApiStatus] = useState<"checking" | "ok" | "error">("checking");
  const [form, setForm] = useState<ForecastFormState>({
    storeIds: [1, 2, 3, 4, 5, 6],
    startDate: defaultStart,
    weekCount: 8,
    exceptDates: [],
    exceptRanges: [],
  });
  const [forecast, setForecast] = useState<ForecastResponse | null>(null);
  const [selectedStoreId, setSelectedStoreId] = useState<number | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isTraining, setIsTraining] = useState(false);
  const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);

  useEffect(() => {
    if (!getAccessToken()) {
      return;
    }

    me()
      .then((user) => setUsername(user.username))
      .catch(() => setUsername(null));
  }, []);

  useEffect(() => {
    health()
      .then(() => setApiStatus("ok"))
      .catch(() => setApiStatus("error"));
  }, []);

  useEffect(() => {
    if (forecast?.results.length) {
      setSelectedStoreId(forecast.results[0].store_id);
    }
  }, [forecast]);

  const periodText = useMemo(
    () => {
      const endDate = toDateInputValue(addWeeks(parseDateInput(form.startDate), form.weekCount - 1));
      return `${form.startDate} - ${endDate}`;
    },
    [form.startDate, form.weekCount],
  );

  const handleForecast = async (payload: Parameters<typeof fetchForecast>[0]) => {
    setIsLoading(true);
    setMessage(null);
    try {
      const response = await fetchForecast(payload);
      setForecast(response);
      setMessage({
        type: "success",
        text: `Недельный прогноз построен: ${response.meta.success_stores} магазинов, период ${periodText}.`,
      });
    } catch (error) {
      setMessage({
        type: "error",
        text: error instanceof Error ? error.message : "Не удалось построить прогноз.",
      });
    } finally {
      setIsLoading(false);
    }
  };

  const handleFormChange = (nextForm: ForecastFormState) => {
    setForm(nextForm);
    setForecast(null);
    setSelectedStoreId(null);
    setMessage(null);
  };

  const handleTrain = async () => {
    setIsTraining(true);
    setMessage(null);
    try {
      const response: TrainResponse = await trainModels();
      setMessage({
        type: "success",
        text: `Обучение завершено: ${response.trained_stores} моделей, SMAPE ${response.metrics_summary.smape_avg?.toFixed(2) ?? "н/д"}.`,
      });
    } catch (error) {
      setMessage({
        type: "error",
        text: error instanceof Error ? error.message : "Не удалось запустить обучение.",
      });
    } finally {
      setIsTraining(false);
    }
  };

  const handleLogout = async () => {
    await logout();
    setUsername(null);
    setForecast(null);
    setMessage(null);
  };

  if (!username) {
    return <LoginPage onLogin={setUsername} />;
  }

  return (
    <Shell
      apiStatus={apiStatus}
      onTrain={handleTrain}
      onLogout={handleLogout}
      isTraining={isTraining}
      username={username}
    >
      <div className="content-grid">
        <ForecastForm
          value={form}
          onChange={handleFormChange}
          onSubmit={handleForecast}
          isLoading={isLoading}
        />

        <div className="workspace">
          {message && (
            <div className={`message ${message.type}`}>
              {message.type === "success" ? <CheckCircle2 size={17} /> : <AlertCircle size={17} />}
              <span>{message.text}</span>
            </div>
          )}
          <SummaryCards response={forecast} />
          <ForecastChart response={forecast} />
          <div className="lower-grid">
            <ForecastTable response={forecast} />
            <DetailPanel
              response={forecast}
              selectedStoreId={selectedStoreId}
              onSelectStore={setSelectedStoreId}
            />
          </div>
        </div>
      </div>
    </Shell>
  );
}
