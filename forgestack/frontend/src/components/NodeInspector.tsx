import { useEffect, useRef, type ReactNode, type RefObject } from "react";
import type { SkillNode } from "../types";
import { STATE_STYLES, displayState } from "../nodeState";
import { CloseIcon, ExternalIcon } from "./Icons";

interface Props {
  node: SkillNode | null;
  worldIndex: number | undefined;
  nodeBySlug: Map<string, SkillNode>;
  worldOfSlug: Map<string, number>;
  onSelect: (slug: string) => void;
  onClose: () => void;
}

export function NodeInspector({ node, worldIndex, nodeBySlug, worldOfSlug, onSelect, onClose }: Props) {
  const closeRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!node) return;
    closeRef.current?.focus();
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [node, onClose]);

  return (
    <aside
      aria-label="Node inspector"
      aria-hidden={!node}
      className={`fixed bottom-0 right-0 top-14 z-20 w-full max-w-md overflow-y-auto border-l border-line bg-surface shadow-2xl shadow-black/60 transition-transform duration-300 ease-out ${
        node ? "translate-x-0" : "translate-x-full"
      }`}
    >
      {node && <InspectorBody {...{ node, worldIndex, nodeBySlug, worldOfSlug, onSelect, onClose, closeRef }} />}
    </aside>
  );
}

function InspectorBody({
  node,
  worldIndex,
  nodeBySlug,
  worldOfSlug,
  onSelect,
  onClose,
  closeRef,
}: Props & { node: SkillNode; closeRef: RefObject<HTMLButtonElement> }) {
  const state = displayState(node);
  const style = STATE_STYLES[state];

  return (
    <div className="p-5 sm:p-6">
      <div className="flex items-start gap-3">
        <div className="min-w-0 flex-1">
          <p className="font-mono text-[11px] tracking-widest text-cyan-400/80">
            WORLD {String(worldIndex ?? 0).padStart(2, "0")} · NODE {node.order_index}
            {node.is_boss_fight && <span className="text-rose-400"> · BOSS</span>}
          </p>
          <h2 className="mt-1.5 text-lg font-semibold leading-snug text-white">{node.title}</h2>
        </div>
        <button
          ref={closeRef}
          type="button"
          onClick={onClose}
          aria-label="Close inspector"
          className="rounded-md p-1.5 text-slate-400 hover:bg-white/5 hover:text-white"
        >
          <CloseIcon className="h-4 w-4" />
        </button>
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-2">
        <span className={`rounded-full border px-2.5 py-0.5 text-xs font-medium ${style.badge}`}>{style.label}</span>
        <span className="rounded-full border border-line px-2.5 py-0.5 font-mono text-xs text-slate-300">
          {node.domain_tag}
        </span>
        {node.mastery_score > 0 && (
          <span className="font-mono text-xs text-slate-400">mastery {node.mastery_score}%</span>
        )}
      </div>
      <p className="mt-3 text-sm text-slate-400">{style.hint}</p>

      <Section title="Prerequisites">
        {node.prerequisites.length === 0 ? (
          <p className="text-sm text-slate-500">None. This is an entry node.</p>
        ) : (
          <ul className="space-y-1">
            {node.prerequisites.map((slug) => {
              const pre = nodeBySlug.get(slug);
              if (!pre) return null;
              const preStyle = STATE_STYLES[displayState(pre)];
              return (
                <li key={slug}>
                  <button
                    type="button"
                    onClick={() => onSelect(slug)}
                    className="flex w-full items-center gap-2.5 rounded-md px-2 py-1.5 text-left text-sm text-slate-200 hover:bg-white/5"
                  >
                    <span className={`h-2 w-2 shrink-0 rounded-full ${preStyle.dot}`} aria-hidden />
                    <span className="min-w-0 flex-1 truncate">{pre.title}</span>
                    <span className="font-mono text-[10px] text-slate-500">
                      W{worldOfSlug.get(slug)} · {preStyle.label}
                    </span>
                  </button>
                </li>
              );
            })}
          </ul>
        )}
      </Section>

      <Section title="Verification tracks">
        <Chips items={node.verification_tracks} mono />
      </Section>

      <Section title="Starter lexicon">
        <Chips items={node.starter_lexicon_terms} />
      </Section>

      <Section title="Official docs">
        <ul className="space-y-1">
          {node.official_docs.map((doc) => (
            <li key={doc.url}>
              <a
                href={doc.url}
                target="_blank"
                rel="noopener noreferrer"
                className="group flex items-center gap-2 rounded-md px-2 py-1.5 text-sm text-cyan-300 hover:bg-white/5"
              >
                <span className="min-w-0 flex-1 truncate">{doc.title}</span>
                <ExternalIcon className="h-3.5 w-3.5 shrink-0 text-slate-500 group-hover:text-cyan-300" />
              </a>
            </li>
          ))}
        </ul>
      </Section>
    </div>
  );
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="mt-6 border-t border-line pt-4">
      <h3 className="mb-2.5 text-[11px] font-medium uppercase tracking-widest text-slate-500">{title}</h3>
      {children}
    </section>
  );
}

function Chips({ items, mono = false }: { items: string[]; mono?: boolean }) {
  return (
    <ul className="flex flex-wrap gap-1.5">
      {items.map((item) => (
        <li
          key={item}
          className={`rounded-md border border-line bg-canvas px-2 py-1 text-xs text-slate-300 ${mono ? "font-mono" : ""}`}
        >
          {item}
        </li>
      ))}
    </ul>
  );
}
