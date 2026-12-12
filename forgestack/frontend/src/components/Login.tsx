import { useState, type FormEvent } from "react";
import { ApiError, api } from "../api";
import { ForgeMark } from "./Icons";

export function Login({ onSuccess }: { onSuccess: () => void }) {
  const [key, setKey] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api.login(key);
      onSuccess();
    } catch (err) {
      setError(err instanceof ApiError && err.status === 401 ? "Invalid access key." : "Could not reach the server.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="grid min-h-screen place-items-center px-4">
      <form onSubmit={submit} className="w-full max-w-sm rounded-xl border border-line bg-surface p-6 shadow-2xl shadow-black/50">
        <div className="mb-6 flex items-center gap-2">
          <ForgeMark className="h-7 w-7 text-cyan-400" />
          <span className="text-lg font-semibold tracking-tight text-white">ForgeStack</span>
        </div>
        <label htmlFor="access-key" className="mb-1.5 block text-xs font-medium uppercase tracking-widest text-slate-500">
          Access key
        </label>
        <input
          id="access-key"
          type="password"
          autoComplete="current-password"
          autoFocus
          required
          value={key}
          onChange={(e) => setKey(e.target.value)}
          className="w-full rounded-md border border-line bg-canvas px-3 py-2 font-mono text-sm text-white placeholder:text-slate-600 focus:border-cyan-400/60"
        />
        {error && (
          <p role="alert" className="mt-2 text-sm text-rose-400">
            {error}
          </p>
        )}
        <button
          type="submit"
          disabled={busy || !key}
          className="mt-5 w-full rounded-md bg-cyan-400 px-3 py-2 text-sm font-semibold text-canvas transition-colors hover:bg-cyan-300 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {busy ? "Checking…" : "Enter"}
        </button>
      </form>
    </main>
  );
}
