import type { AuthStatus, Stats, World } from "./types";

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api/v1${path}`, {
    credentials: "same-origin",
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    let detail = `${res.status} ${res.statusText}`;
    try {
      const body: unknown = await res.json();
      if (body && typeof body === "object" && "detail" in body && typeof body.detail === "string") {
        detail = body.detail;
      }
    } catch {
      // non-JSON error body (e.g. proxy error page): keep the status line
    }
    throw new ApiError(res.status, detail);
  }
  return (await res.json()) as T;
}

export const api = {
  authStatus: () => request<AuthStatus>("/auth/status"),
  login: (accessKey: string) =>
    request<AuthStatus>("/auth/login", { method: "POST", body: JSON.stringify({ access_key: accessKey }) }),
  logout: () => request<AuthStatus>("/auth/logout", { method: "POST" }),
  worlds: () => request<World[]>("/worlds"),
  stats: () => request<Stats>("/stats"),
};
