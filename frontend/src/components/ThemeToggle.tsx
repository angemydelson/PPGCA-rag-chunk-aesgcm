import { Moon, Sun } from "lucide-react";
import clsx from "clsx";
import { useThemeStore } from "../stores/themeStore";

interface ThemeToggleProps {
  className?: string;
  showLabel?: boolean;
  variant?: "default" | "sidebar";
}

export default function ThemeToggle({
  className,
  showLabel = false,
  variant = "default",
}: ThemeToggleProps) {
  const { theme, toggleTheme } = useThemeStore();
  const isDark = theme === "dark";

  const variantClasses =
    variant === "sidebar"
      ? "border-white/25 bg-white/10 text-white hover:bg-white/20"
      : "border-[var(--border)] bg-[var(--surface-muted)] text-text-primary hover:bg-[var(--border)]";

  return (
    <button
      type="button"
      onClick={toggleTheme}
      aria-label={isDark ? "Ativar modo claro" : "Ativar modo escuro"}
      title={isDark ? "Modo claro" : "Modo escuro"}
      className={clsx(
        "inline-flex items-center gap-2 rounded-lg border transition-colors touch-manipulation",
        variantClasses,
        showLabel ? "px-3 py-2 text-sm font-medium" : "p-2",
        className
      )}
    >
      {isDark ? (
        <Sun size={18} className="text-amber-300" />
      ) : (
        <Moon size={18} className={variant === "sidebar" ? "text-white" : "text-[#004d2e]"} />
      )}
      {showLabel && (
        <span className={variant === "sidebar" ? undefined : "hidden xs:inline"}>
          {isDark ? "Modo claro" : "Modo escuro"}
        </span>
      )}
    </button>
  );
}
