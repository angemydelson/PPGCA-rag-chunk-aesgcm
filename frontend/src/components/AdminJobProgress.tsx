import { useEffect, useState } from "react";
import { CheckCircle2, Loader2, XCircle } from "lucide-react";
import clsx from "clsx";

export type AdminJobPhase = "running" | "success" | "error";

export interface AdminJobState {
  phase: AdminJobPhase;
  title: string;
  detail?: string;
  startedAt: number;
}

function formatElapsed(ms: number) {
  const totalSec = Math.floor(ms / 1000);
  const m = Math.floor(totalSec / 60);
  const s = totalSec % 60;
  if (m <= 0) return `${s}s`;
  return `${m}m ${String(s).padStart(2, "0")}s`;
}

/**
 * Painel fixo de andamento para ações longas do admin
 * (processar docs, rebuild embeddings, etc.).
 */
export default function AdminJobProgress({
  job,
  onDismiss,
}: {
  job: AdminJobState | null;
  onDismiss?: () => void;
}) {
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    if (!job || job.phase !== "running") return;
    const id = window.setInterval(() => setNow(Date.now()), 250);
    return () => window.clearInterval(id);
  }, [job]);

  useEffect(() => {
    if (!job || job.phase === "running") return;
    const id = window.setTimeout(() => onDismiss?.(), 4200);
    return () => window.clearTimeout(id);
  }, [job, onDismiss]);

  if (!job) return null;

  const elapsed = Math.max(0, now - job.startedAt);
  const isRunning = job.phase === "running";

  return (
    <>
      {isRunning && (
        <div
          className="fixed inset-0 z-[80] bg-black/25 dark:bg-black/45 backdrop-blur-[1px]"
          aria-hidden
        />
      )}

      <div
        role="status"
        aria-live="polite"
        className={clsx(
          "fixed z-[90] left-1/2 -translate-x-1/2 bottom-[max(1.5rem,env(safe-area-inset-bottom))] w-[min(92vw,440px)]",
          "rounded-2xl shadow-2xl border overflow-hidden",
          "animate-[fadeInUp_0.25s_ease-out]",
          job.phase === "error"
            ? "border-rose-500/40 bg-white dark:bg-[#1a2332]"
            : job.phase === "success"
              ? "border-emerald-500/40 bg-white dark:bg-[#1a2332]"
              : "border-[#00693e]/35 bg-white dark:bg-[#1a2332]"
        )}
      >
        <div className="p-4 flex items-start gap-3">
          <div
            className={clsx(
              "mt-0.5 rounded-full p-2 shrink-0",
              job.phase === "error"
                ? "bg-rose-500/15 text-rose-600 dark:text-rose-300"
                : job.phase === "success"
                  ? "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300"
                  : "bg-[#00693e]/15 text-[#00693e] dark:text-uffs-green"
            )}
          >
            {job.phase === "error" ? (
              <XCircle size={22} />
            ) : job.phase === "success" ? (
              <CheckCircle2 size={22} />
            ) : (
              <Loader2 size={22} className="animate-spin" />
            )}
          </div>

          <div className="min-w-0 flex-1">
            <div className="flex items-center justify-between gap-3">
              <p className="font-bold text-text-primary text-sm leading-snug">
                {job.title}
              </p>
              {isRunning && (
                <span className="tabular-nums text-xs font-semibold text-text-muted shrink-0">
                  {formatElapsed(elapsed)}
                </span>
              )}
            </div>
            {job.detail && (
              <p className="mt-1 text-xs text-text-secondary leading-relaxed">
                {job.detail}
              </p>
            )}
            {isRunning && (
              <p className="mt-2 text-[11px] text-text-muted">
                Não feche esta página — o processo continua no servidor.
              </p>
            )}
          </div>
        </div>

        {isRunning ? (
          <div className="h-1.5 bg-surface-muted overflow-hidden">
            <div className="h-full w-1/3 rounded-full bg-[#00693e] admin-job-bar" />
          </div>
        ) : (
          <div
            className={clsx(
              "h-1",
              job.phase === "success" ? "bg-emerald-500" : "bg-rose-500"
            )}
          />
        )}
      </div>

      <style>{`
        @keyframes fadeInUp {
          from { opacity: 0; transform: translate(-50%, 12px); }
          to { opacity: 1; transform: translate(-50%, 0); }
        }
        @keyframes adminJobSlide {
          0% { transform: translateX(-120%); }
          100% { transform: translateX(320%); }
        }
        .admin-job-bar {
          animation: adminJobSlide 1.4s ease-in-out infinite;
        }
      `}</style>
    </>
  );
}
