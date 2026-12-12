import type { SkillNode, World } from "../types";
import { LEGEND_ORDER, STATE_STYLES, displayState, isCleared, worldName } from "../nodeState";
import { CheckIcon, CrestIcon, LockIcon } from "./Icons";

interface Props {
  worlds: World[];
  worldOfSlug: Map<string, number>;
  selectedSlug: string | null;
  onSelect: (slug: string) => void;
}

const pad = (n: number) => String(n).padStart(2, "0");

export function SkillTree({ worlds, worldOfSlug, selectedSlug, onSelect }: Props) {
  const all = worlds.flatMap((w) => w.nodes);
  const available = all.filter((n) => n.status === "AVAILABLE" || n.status === "BRIEF_READ").length;
  const cleared = all.filter(isCleared).length;

  return (
    <section aria-labelledby="skill-tree-heading">
      <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 id="skill-tree-heading" className="text-xl font-semibold tracking-tight text-white">
            Skill Tree
          </h1>
          <p className="mt-1 font-mono text-xs text-slate-500">
            {worlds.length} worlds · {all.length} nodes · {available} open · {cleared} cleared
          </p>
        </div>
        <ul className="flex flex-wrap gap-x-4 gap-y-1.5" aria-label="Node state legend">
          {LEGEND_ORDER.map((s) => (
            <li key={s} className="flex items-center gap-1.5 text-xs text-slate-400">
              <span className={`h-2 w-2 rounded-full ${STATE_STYLES[s].dot}`} aria-hidden />
              {STATE_STYLES[s].label}
            </li>
          ))}
        </ul>
      </div>

      <div className="grid gap-4 md:grid-cols-2 2xl:grid-cols-3">
        {worlds.map((w) => (
          <WorldPanel key={w.id} world={w} worldOfSlug={worldOfSlug} selectedSlug={selectedSlug} onSelect={onSelect} />
        ))}
      </div>
    </section>
  );
}

function WorldPanel({ world, worldOfSlug, selectedSlug, onSelect }: { world: World } & Omit<Props, "worlds">) {
  const cleared = world.nodes.filter(isCleared).length;
  const locked = world.nodes.every((n) => n.status === "LOCKED");

  return (
    <article
      className={`rounded-xl border border-line bg-surface p-4 sm:p-5 ${locked ? "opacity-80" : ""}`}
      aria-labelledby={`world-${world.id}`}
    >
      <header className="mb-4">
        <div className="flex items-center justify-between">
          <span className="font-mono text-[11px] font-medium tracking-widest text-cyan-400/80">
            WORLD {pad(world.order_index)}
          </span>
          <span className="font-mono text-[11px] text-slate-500">
            {cleared}/{world.nodes.length} cleared
          </span>
        </div>
        <h2 id={`world-${world.id}`} className="mt-1 text-[15px] font-semibold leading-snug text-white">
          {worldName(world.title)}
        </h2>
        <p className="mt-1 text-xs leading-relaxed text-slate-400">{world.description}</p>
        <div className="mt-3 h-1 overflow-hidden rounded-full bg-line" aria-hidden>
          <div
            className="h-full rounded-full bg-emerald-400 transition-[width] duration-700"
            style={{ width: `${(cleared / world.nodes.length) * 100}%` }}
          />
        </div>
      </header>

      <ol>
        {world.nodes.map((node, i) => (
          <NodeRow
            key={node.id}
            node={node}
            isLast={i === world.nodes.length - 1}
            worldIndex={world.order_index}
            worldOfSlug={worldOfSlug}
            selected={node.slug === selectedSlug}
            onSelect={onSelect}
          />
        ))}
      </ol>
    </article>
  );
}

interface RowProps {
  node: SkillNode;
  isLast: boolean;
  worldIndex: number;
  worldOfSlug: Map<string, number>;
  selected: boolean;
  onSelect: (slug: string) => void;
}

function NodeRow({ node, isLast, worldIndex, worldOfSlug, selected, onSelect }: RowProps) {
  const state = displayState(node);
  const style = STATE_STYLES[state];
  const externalWorlds = [
    ...new Set(node.prerequisites.map((p) => worldOfSlug.get(p)).filter((w): w is number => w !== undefined && w !== worldIndex)),
  ];
  const muted = node.status === "LOCKED";

  return (
    <li className="relative">
      {!isLast && (
        <span
          aria-hidden
          className={`absolute left-[19px] top-10 h-[calc(100%-1.5rem)] w-px ${isCleared(node) ? "bg-emerald-400/60" : "bg-line"}`}
        />
      )}
      <button
        type="button"
        onClick={() => onSelect(node.slug)}
        aria-pressed={selected}
        aria-label={`${node.title}: ${style.label}`}
        className={`group flex w-full items-center gap-3 rounded-lg p-1 text-left transition-colors hover:bg-white/[0.04] ${
          selected ? "bg-white/[0.06] ring-1 ring-white/10" : ""
        } ${isLast ? "" : "mb-2"}`}
      >
        <span
          className={`relative grid shrink-0 place-items-center border-2 transition-shadow ${style.orb} ${
            node.is_boss_fight ? "h-10 w-10 rounded-lg" : "h-8 w-8 rounded-full mx-1"
          }`}
        >
          {node.is_boss_fight ? (
            <CrestIcon className={`h-5 w-5 ${muted ? "" : "text-amber-300"}`} />
          ) : isCleared(node) ? (
            <CheckIcon className="h-4 w-4" />
          ) : muted ? (
            <LockIcon className="h-3.5 w-3.5" />
          ) : (
            <span className="font-mono text-[11px] font-semibold">{node.order_index}</span>
          )}
        </span>
        <span className="min-w-0 flex-1">
          <span
            className={`block truncate text-sm ${muted ? "text-slate-400" : "text-slate-100"} ${
              node.is_boss_fight ? "font-semibold" : ""
            }`}
          >
            {node.title.replace(/^(Final )?Boss( Fight)?:\s*/, "")}
          </span>
          <span className="mt-0.5 flex items-center gap-2 font-mono text-[10px] uppercase tracking-wider text-slate-500">
            {node.is_boss_fight && <span className="text-rose-400/90">Boss</span>}
            <span>{node.domain_tag}</span>
            {externalWorlds.map((w) => (
              <span key={w} className="rounded border border-line px-1 normal-case tracking-normal" title="Cross-world prerequisite">
                needs W{w}
              </span>
            ))}
          </span>
        </span>
      </button>
    </li>
  );
}
