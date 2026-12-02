import { useCallback, useState } from "react";
import type { AdminJobState } from "../components/AdminJobProgress";

/**
 * Controla o painel de andamento das ações longas do admin.
 */
export function useAdminJob() {
  const [job, setJob] = useState<AdminJobState | null>(null);

  const clearJob = useCallback(() => setJob(null), []);

  const startJob = useCallback((title: string, detail?: string) => {
    setJob({
      phase: "running",
      title,
      detail,
      startedAt: Date.now(),
    });
  }, []);

  const succeedJob = useCallback((title: string, detail?: string) => {
    setJob((prev) => ({
      phase: "success",
      title,
      detail,
      startedAt: prev?.startedAt ?? Date.now(),
    }));
  }, []);

  const failJob = useCallback((title: string, detail?: string) => {
    setJob((prev) => ({
      phase: "error",
      title,
      detail,
      startedAt: prev?.startedAt ?? Date.now(),
    }));
  }, []);

  const isBusy = job?.phase === "running";

  return { job, isBusy, startJob, succeedJob, failJob, clearJob };
}
