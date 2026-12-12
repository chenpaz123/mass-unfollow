import type { NodeStatus, SkillNode } from "./types";

export type DisplayState = NodeStatus | "BOSS_FIGHT";

/** An unlocked, not-yet-cleared Boss Fight gets its own crimson/gold crest state. */
export function displayState(node: SkillNode): DisplayState {
  return node.is_boss_fight && node.status === "AVAILABLE" ? "BOSS_FIGHT" : node.status;
}

interface StateStyle {
  label: string;
  hint: string;
  orb: string; // node orb: border, fill, text, glow
  dot: string; // small legend / prerequisite dot
  badge: string; // pill badge
}

// Full literal class strings so Tailwind's JIT can see them.
export const STATE_STYLES: Record<DisplayState, StateStyle> = {
  LOCKED: {
    label: "Locked",
    hint: "Complete every prerequisite to unlock this node.",
    orb: "border-slate-700 bg-slate-900 text-slate-600",
    dot: "bg-slate-600",
    badge: "border-slate-700 text-slate-400",
  },
  AVAILABLE: {
    label: "Available",
    hint: "Unlocked and ready to start.",
    orb: "border-cyan-400 bg-cyan-400/10 text-cyan-300 shadow-[0_0_14px_rgba(34,211,238,0.45)]",
    dot: "bg-cyan-400",
    badge: "border-cyan-400/60 text-cyan-300",
  },
  BRIEF_READ: {
    label: "Brief read",
    hint: "Combat Brief complete. Pass the Lock-In exercises to master it.",
    orb: "border-indigo-400 bg-indigo-400/10 text-indigo-300 shadow-[0_0_14px_rgba(129,140,248,0.4)]",
    dot: "bg-indigo-400",
    badge: "border-indigo-400/60 text-indigo-300",
  },
  MASTERED: {
    label: "Mastered",
    hint: "All Lock-In exercises passed.",
    orb: "border-emerald-400 bg-emerald-400/15 text-emerald-300 shadow-[0_0_14px_rgba(52,211,153,0.4)]",
    dot: "bg-emerald-400",
    badge: "border-emerald-400/60 text-emerald-300",
  },
  RUSTY: {
    label: "Rusty",
    hint: "Not reviewed recently. A quick review restores it.",
    orb: "border-amber-400 bg-amber-400/10 text-amber-300 shadow-[0_0_14px_rgba(251,191,36,0.45)] animate-pulse",
    dot: "bg-amber-400 animate-pulse",
    badge: "border-amber-400/60 text-amber-300",
  },
  BOSS_FIGHT: {
    label: "Boss fight",
    hint: "Boss Fight unlocked. Clearing it completes the world.",
    orb: "border-rose-500 bg-rose-500/15 text-amber-300 shadow-[0_0_18px_rgba(244,63,94,0.55)]",
    dot: "bg-rose-500",
    badge: "border-rose-500/70 text-amber-300",
  },
};

export const LEGEND_ORDER: DisplayState[] = ["LOCKED", "AVAILABLE", "BRIEF_READ", "MASTERED", "RUSTY", "BOSS_FIGHT"];

export function isCleared(node: SkillNode): boolean {
  return node.status === "MASTERED" || node.status === "RUSTY";
}

/** "World 1: Backend Core & Data Integrity" -> "Backend Core & Data Integrity" */
export function worldName(title: string): string {
  return title.replace(/^World \d+:\s*/, "");
}
