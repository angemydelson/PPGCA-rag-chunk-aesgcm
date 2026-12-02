import { Activity, User, Menu } from "lucide-react";
import { useState, useEffect } from "react";
import { apiService } from "../services/api";
import { useAuthStore } from "../stores/authStore";
import { useChatStore } from "../stores/chatStore";
import { useUiStore } from "../stores/uiStore";
import ThemeToggle from "./ThemeToggle";
import UffsLogo from "./UffsLogo";

export default function Header() {
  const [health, setHealth] = useState<"healthy" | "error" | "loading">(
    "loading"
  );
  const { user, isAuthenticated } = useAuthStore();
  const { anonymousMode } = useChatStore();
  const openMobileNav = useUiStore((s) => s.openMobileNav);

  useEffect(() => {
    checkHealth();
    const interval = setInterval(checkHealth, 30000);
    return () => clearInterval(interval);
  }, []);

  const checkHealth = async () => {
    try {
      const status = await apiService.getHealth();
      const isHealthy = (status.overall || status.status) === "healthy";
      setHealth(isHealthy ? "healthy" : "error");
    } catch (error) {
      console.error("Health check failed:", error);
      setHealth("error");
    }
  };

  return (
    <header className="surface-panel border-b px-3 sm:px-4 lg:px-6 py-3 sm:py-4 shrink-0 pt-[max(0.75rem,env(safe-area-inset-top))]">
      <div className="flex items-center justify-between gap-2 sm:gap-4">
        <div className="flex items-center gap-2 sm:gap-3 min-w-0 flex-1">
          <button
            type="button"
            onClick={openMobileNav}
            className="lg:hidden shrink-0 p-2.5 rounded-xl border border-border bg-[var(--surface-muted)] text-text-primary hover:bg-[var(--border)] touch-manipulation"
            aria-label="Abrir menu"
          >
            <Menu size={22} />
          </button>

          <div className="hidden xs:block sm:hidden shrink-0 w-9 overflow-hidden rounded-lg">
            <UffsLogo variant="mark-light" size="sm" className="!h-9 !w-9" />
          </div>

          <div className="min-w-0">
            <h2 className="text-sm sm:text-base lg:text-lg font-display font-semibold text-text-primary truncate">
              <span className="lg:hidden">IAgent UFFS</span>
              <span className="hidden lg:inline">
                Assistente Virtual Inteligente para interpretação de documentos
                institucionais
              </span>
            </h2>
            <p className="hidden sm:block lg:hidden text-[11px] text-text-muted truncate">
              Documentos e processos institucionais
            </p>
          </div>
        </div>

        <div className="flex items-center gap-1.5 sm:gap-3 shrink-0">
          <div
            className="hidden sm:flex items-center gap-1.5 text-sm px-2 py-1 rounded-lg"
            title={
              health === "healthy"
                ? "Sistema online"
                : health === "error"
                  ? "Sistema offline"
                  : "Verificando…"
            }
          >
            <Activity
              size={16}
              className={
                health === "healthy"
                  ? "text-uffs-green"
                  : health === "error"
                    ? "text-red-500"
                    : "text-text-caption"
              }
            />
            <span className="hidden md:inline text-sm font-medium text-text-secondary">
              {health === "healthy"
                ? "Online"
                : health === "error"
                  ? "Offline"
                  : "…"}
            </span>
          </div>

          <span
            className={`sm:hidden w-2.5 h-2.5 rounded-full shrink-0 ${
              health === "healthy"
                ? "bg-emerald-500"
                : health === "error"
                  ? "bg-red-500"
                  : "bg-slate-400"
            }`}
            aria-label="Status do sistema"
          />

          <ThemeToggle />

          <div
            className="flex items-center gap-1.5 sm:gap-2 px-2 sm:px-3 py-1.5 sm:py-2 rounded-lg border max-w-[9rem] sm:max-w-none"
            style={{
              background: "var(--surface-muted)",
              borderColor: "var(--border)",
            }}
          >
            <User size={18} className="text-text-secondary shrink-0" />
            <span className="text-xs sm:text-sm font-medium text-text-primary truncate">
              {isAuthenticated
                ? user?.username
                : anonymousMode
                  ? "Anônimo"
                  : "Visitante"}
            </span>
          </div>
        </div>
      </div>
    </header>
  );
}
