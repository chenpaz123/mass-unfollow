import { useEffect, useState } from "react";
import type { Stats } from "../types";
import { FlameIcon, ForgeMark, LogoutIcon, SearchIcon, ShieldIcon } from "./Icons";

interface Props {
  stats: Stats;
  onLogout: (() => void) | null;
}

const usd = (n: number) => `$${n.toFixed(2)}`;

export function Hud({ stats, onLogout }: Props) {
  // Start at 0 and grow so the bar animates on first paint, not only on later XP changes.
  const [xpWidth, setXpWidth] = useState(0);
  useEffect(() => {
    const id = requestAnimationFrame(() => setXpWidth(Math.round(stats.progress * 100)));
    return () => cancelAnimationFrame(id);
  }, [stats.progress]);

  const budgetRatio = stats.daily_budget_usd > 0 ? stats.today_spend_usd / stats.daily_budget_usd : 0;
  const budgetTone = budgetRatio >= 1 ? "text-rose-400" : budgetRatio >= 0.8 ? "text-amber-300" : "text-slate-200";

  return (
    <header className="sticky top-0 z-30 border-b border-line bg-canvas/90 backdrop-blur">
      <div className="mx-auto flex h-14 max-w-[1600px] items-center gap-4 px-4 sm:gap-6 sm:px-6">
        <div className="flex items-center gap-2">
          <ForgeMark className="h-6 w-6 text-cyan-400" />
          <span className="text-[15px] font-semibold tracking-tight text-white">ForgeStack</span>
        </div>

        <div className="flex items-center gap-3" title={`${stats.total_xp} XP total`}>
          <span className="rounded-md border border-cyan-400/50 bg-cyan-400/10 px-2 py-0.5 font-mono text-xs font-semibold text-cyan-300">
            LVL {stats.level}
          </span>
          <div className="hidden w-40 sm:block md:w-56">
            <div
              className="h-1.5 overflow-hidden rounded-full bg-line"
              role="progressbar"
              aria-label="Progress to next level"
              aria-valuemin={stats.level_floor_xp}
              aria-valuemax={stats.next_level_xp}
              aria-valuenow={stats.total_xp}
            >
              <div
                className="h-full rounded-full bg-gradient-to-r from-cyan-400 to-emerald-400 transition-[width] duration-700 ease-out"
                style={{ width: `${xpWidth}%` }}
              />
            </div>
          </div>
          <span className="hidden font-mono text-xs text-slate-400 md:inline">
            {stats.total_xp} / {stats.next_level_xp} XP
          </span>
        </div>

        <div className="ml-auto flex items-center gap-4 sm:gap-5">
          <div
            className="flex items-center gap-1.5"
            title={`Daily streak · best ${stats.longest_streak}`}
            aria-label={`Daily streak: ${stats.current_streak} days`}
          >
            <FlameIcon className={`h-4 w-4 ${stats.current_streak > 0 ? "text-orange-400" : "text-slate-600"}`} />
            <span className="font-mono text-sm text-slate-200">{stats.current_streak}</span>
          </div>

          <div
            className="flex items-center gap-0.5"
            title="Streak freezes (1 per 1,000 XP, max 2)"
            aria-label={`Streak freezes: ${stats.streak_freezes} of ${stats.max_streak_freezes}`}
          >
            {Array.from({ length: stats.max_streak_freezes }, (_, i) => (
              <ShieldIcon
                key={i}
                filled={i < stats.streak_freezes}
                className={`h-4 w-4 ${i < stats.streak_freezes ? "text-sky-300" : "text-slate-600"}`}
              />
            ))}
          </div>

          <div className="hidden items-baseline gap-1.5 sm:flex" title={`LLM spend today (${stats.timezone})`}>
            <span className="text-[10px] font-medium uppercase tracking-wider text-slate-500">Budget</span>
            <span className={`font-mono text-sm ${budgetTone}`}>
              {usd(stats.today_spend_usd)} <span className="text-slate-500">/ {usd(stats.daily_budget_usd)}</span>
            </span>
          </div>

          <button
            type="button"
            disabled
            title="Hybrid search unlocks in Phase 5"
            className="hidden cursor-not-allowed items-center gap-2 rounded-md border border-line px-2.5 py-1 text-xs text-slate-500 lg:flex"
          >
            <SearchIcon className="h-3.5 w-3.5" />
            Search
            <span className="rounded border border-line px-1 font-mono text-[10px]">⌘K</span>
            <span className="text-[10px] uppercase tracking-wider text-slate-600">Phase 5</span>
          </button>

          {onLogout && (
            <button
              type="button"
              onClick={onLogout}
              aria-label="Sign out"
              title="Sign out"
              className="rounded-md p-1.5 text-slate-400 hover:bg-white/5 hover:text-white"
            >
              <LogoutIcon className="h-4 w-4" />
            </button>
          )}
        </div>
      </div>
    </header>
  );
}
