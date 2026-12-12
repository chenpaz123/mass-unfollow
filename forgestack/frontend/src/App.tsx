import { useCallback, useEffect, useMemo, useState } from "react";
import { ApiError, api } from "./api";
import { Hud } from "./components/Hud";
import { Login } from "./components/Login";
import { NodeInspector } from "./components/NodeInspector";
import { SkillTree } from "./components/SkillTree";
import type { SkillNode, Stats, World } from "./types";

type View =
  | { kind: "loading" }
  | { kind: "login" }
  | { kind: "error"; message: string }
  | { kind: "ready"; worlds: World[]; stats: Stats; authRequired: boolean };

export default function App() {
  const [view, setView] = useState<View>({ kind: "loading" });
  const [selectedSlug, setSelectedSlug] = useState<string | null>(null);

  const load = useCallback(async () => {
    setView({ kind: "loading" });
    try {
      const auth = await api.authStatus();
      if (auth.auth_required && !auth.authenticated) {
        setView({ kind: "login" });
        return;
      }
      const [worlds, stats] = await Promise.all([api.worlds(), api.stats()]);
      setView({ kind: "ready", worlds, stats, authRequired: auth.auth_required });
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) setView({ kind: "login" });
      else setView({ kind: "error", message: err instanceof Error ? err.message : "Unknown error" });
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const logout = useCallback(async () => {
    await api.logout();
    setSelectedSlug(null);
    setView({ kind: "login" });
  }, []);

  const closeInspector = useCallback(() => setSelectedSlug(null), []);

  if (view.kind === "loading") {
    return (
      <main className="grid min-h-screen place-items-center">
        <p className="font-mono text-sm text-slate-500" role="status">
          Loading skill tree…
        </p>
      </main>
    );
  }
  if (view.kind === "login") return <Login onSuccess={() => void load()} />;
  if (view.kind === "error") {
    return (
      <main className="grid min-h-screen place-items-center px-4">
        <div className="max-w-md rounded-xl border border-line bg-surface p-6 text-center">
          <p className="text-sm font-medium text-rose-400">Could not load ForgeStack</p>
          <p className="mt-2 font-mono text-xs text-slate-400">{view.message}</p>
          <button
            type="button"
            onClick={() => void load()}
            className="mt-5 rounded-md border border-line px-3 py-1.5 text-sm text-slate-200 hover:bg-white/5"
          >
            Retry
          </button>
        </div>
      </main>
    );
  }

  return (
    <Ready
      view={view}
      selectedSlug={selectedSlug}
      onSelect={setSelectedSlug}
      onClose={closeInspector}
      onLogout={view.authRequired ? () => void logout() : null}
    />
  );
}

interface ReadyProps {
  view: Extract<View, { kind: "ready" }>;
  selectedSlug: string | null;
  onSelect: (slug: string) => void;
  onClose: () => void;
  onLogout: (() => void) | null;
}

function Ready({ view, selectedSlug, onSelect, onClose, onLogout }: ReadyProps) {
  const { nodeBySlug, worldOfSlug } = useMemo(() => {
    const nodes = new Map<string, SkillNode>();
    const worldIdx = new Map<string, number>();
    for (const w of view.worlds) {
      for (const n of w.nodes) {
        nodes.set(n.slug, n);
        worldIdx.set(n.slug, w.order_index);
      }
    }
    return { nodeBySlug: nodes, worldOfSlug: worldIdx };
  }, [view.worlds]);

  const selected = selectedSlug ? (nodeBySlug.get(selectedSlug) ?? null) : null;

  return (
    <>
      <Hud stats={view.stats} onLogout={onLogout} />
      <main className={`mx-auto max-w-[1600px] px-4 py-6 transition-[padding] sm:px-6 ${selected ? "lg:pr-[30rem]" : ""}`}>
        <SkillTree worlds={view.worlds} worldOfSlug={worldOfSlug} selectedSlug={selectedSlug} onSelect={onSelect} />
      </main>
      <NodeInspector
        node={selected}
        worldIndex={selected ? worldOfSlug.get(selected.slug) : undefined}
        nodeBySlug={nodeBySlug}
        worldOfSlug={worldOfSlug}
        onSelect={onSelect}
        onClose={onClose}
      />
    </>
  );
}
