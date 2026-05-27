import { FormEvent, useState } from "react";
import { LockKeyhole, LogIn } from "lucide-react";
import { login } from "../api";

type LoginPageProps = {
  onLogin: (username: string) => void;
};

export function LoginPage({ onLogin }: LoginPageProps) {
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("admin");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    setIsSubmitting(true);

    try {
      await login({ username, password });
      onLogin(username);
    } catch {
      setError("Неверный логин или пароль.");
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <main className="login-page">
      <form className="login-panel panel" onSubmit={handleSubmit}>
        <div className="login-icon">
          <LockKeyhole size={24} />
        </div>
        <div className="login-heading">
          <h1>Вход в панель</h1>
          <p>Доступ к прогнозам и переобучению моделей</p>
        </div>

        <label className="field">
          <span>Логин</span>
          <input
            autoComplete="username"
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            required
          />
        </label>

        <label className="field">
          <span>Пароль</span>
          <input
            autoComplete="current-password"
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
          />
        </label>

        {error && <div className="message error">{error}</div>}

        <button className="button primary login-submit" disabled={isSubmitting} type="submit">
          <LogIn size={16} />
          <span>{isSubmitting ? "Проверка" : "Войти"}</span>
        </button>
      </form>
    </main>
  );
}
