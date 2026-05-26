import { Activity, Database, LineChart, RefreshCw } from "lucide-react";
import type { ReactNode } from "react";

type ShellProps = {
  apiStatus: "checking" | "ok" | "error";
  onTrain: () => void;
  isTraining: boolean;
  children: ReactNode;
};

export function Shell({ apiStatus, onTrain, isTraining, children }: ShellProps) {
  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark">
            <LineChart size={22} />
          </div>
          <div>
            <h1>Панель прогнозирования</h1>
            <span>Прогноз продаж Walmart по магазинам</span>
          </div>
        </div>

        <div className="topbar-actions">
          <div className={`status-pill status-${apiStatus}`}>
            <Database size={16} />
            <span>{apiStatus === "ok" ? "API работает" : apiStatus === "checking" ? "Проверка API" : "API недоступен"}</span>
          </div>
          <button
            className="button secondary"
            onClick={onTrain}
            disabled={isTraining}
            title="Переобучить модели на данных из базы. Обычно это нужно после обновления датасета."
          >
            {isTraining ? <Activity size={16} /> : <RefreshCw size={16} />}
            <span>{isTraining ? "Обучение" : "Переобучить"}</span>
          </button>
        </div>
      </header>
      <main>{children}</main>
    </div>
  );
}
