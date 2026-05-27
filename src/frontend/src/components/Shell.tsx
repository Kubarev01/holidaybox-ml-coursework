import { Activity, Database, LineChart, LogOut, RefreshCw } from "lucide-react";
import type { ReactNode } from "react";

type ShellProps = {
  apiStatus: "checking" | "ok" | "error";
  onTrain: () => void;
  onLogout: () => void;
  isTraining: boolean;
  username: string;
  children: ReactNode;
};

export function Shell({ apiStatus, onTrain, onLogout, isTraining, username, children }: ShellProps) {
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
          <div className="status-pill">
            <span>{username}</span>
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
          <button className="icon-button" onClick={onLogout} title="Выйти" type="button">
            <LogOut size={16} />
          </button>
        </div>
      </header>
      <main>{children}</main>
    </div>
  );
}
