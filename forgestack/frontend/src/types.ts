// Mirrors backend/app/schemas/api.py
export type NodeStatus = "LOCKED" | "AVAILABLE" | "BRIEF_READ" | "MASTERED" | "RUSTY";

export interface DocLink {
  title: string;
  url: string;
}

export interface SkillNode {
  id: number;
  slug: string;
  title: string;
  order_index: number;
  is_boss_fight: boolean;
  domain_tag: string;
  status: NodeStatus;
  mastery_score: number;
  prerequisites: string[];
  verification_tracks: string[];
  root_cause_tags: string[];
  official_docs: DocLink[];
  starter_lexicon_terms: string[];
}

export interface World {
  id: number;
  slug: string;
  title: string;
  order_index: number;
  description: string;
  nodes: SkillNode[];
}

export interface Stats {
  total_xp: number;
  level: number;
  level_floor_xp: number;
  next_level_xp: number;
  progress: number;
  current_streak: number;
  longest_streak: number;
  streak_freezes: number;
  max_streak_freezes: number;
  last_active_local_date: string | null;
  local_date: string;
  timezone: string;
  today_spend_usd: number;
  daily_budget_usd: number;
}

export interface AuthStatus {
  auth_required: boolean;
  authenticated: boolean;
}
