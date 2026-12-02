import { Layers } from "lucide-react";
import clsx from "clsx";
import {
  CONTEXT_CHUNK_OPTIONS,
  useChatStore,
} from "../stores/chatStore";

interface ContextChunksSelectProps {
  className?: string;
  hint?: string;
  id?: string;
  /** Layout compacto (chat mobile) */
  compact?: boolean;
}

export default function ContextChunksSelect({
  className,
  hint = "Mais chunks = mais contexto (e respostas um pouco mais lentas).",
  id = "context-chunks",
  compact = false,
}: ContextChunksSelectProps) {
  const contextChunks = useChatStore((s) => s.contextChunks);
  const setContextChunks = useChatStore((s) => s.setContextChunks);
  const value = Math.min(15, Math.max(5, contextChunks));

  if (compact) {
    return (
      <div
        className={clsx(
          "flex flex-wrap items-center gap-2 rounded-xl border border-border bg-surface-muted/60 px-2.5 py-2",
          className
        )}
      >
        <label
          htmlFor={id}
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-text-primary shrink-0"
        >
          <Layers size={14} className="text-uffs-green" />
          Chunks
        </label>
        <select
          id={id}
          value={value}
          onChange={(e) => setContextChunks(Number(e.target.value))}
          className="input-field !py-1.5 !px-2 text-sm w-auto min-w-[5.5rem] flex-1 sm:flex-none"
          title="Quantidade de trechos (5–15)"
        >
          {CONTEXT_CHUNK_OPTIONS.map((n) => (
            <option key={n} value={n}>
              {n}
            </option>
          ))}
        </select>
        {hint && (
          <p className="w-full sm:w-auto text-[10px] sm:text-[11px] text-text-muted leading-snug sm:ml-1">
            {hint}
          </p>
        )}
      </div>
    );
  }

  return (
    <div
      className={clsx(
        "rounded-xl border border-border bg-surface-muted/60 p-3",
        className
      )}
    >
      <label
        htmlFor={id}
        className="flex items-center gap-2 text-xs font-semibold text-text-primary mb-2"
      >
        <Layers size={14} className="text-uffs-green" />
        Chunks no contexto
      </label>
      <select
        id={id}
        value={value}
        onChange={(e) => setContextChunks(Number(e.target.value))}
        className="input-field w-full !py-2 text-sm"
        title="Quantidade de trechos recuperados (mín. 5, máx. 15)"
      >
        {CONTEXT_CHUNK_OPTIONS.map((n) => (
          <option key={n} value={n}>
            {n} chunks
          </option>
        ))}
      </select>
      {hint && (
        <p className="mt-1.5 text-[11px] leading-snug text-text-muted">{hint}</p>
      )}
    </div>
  );
}
