import { Link, useLocation } from "react-router-dom";
import { Shield, Database, Sparkles } from "lucide-react";
import clsx from "clsx";

const tabs = [
  { name: "Usuários", short: "Users", href: "/admin", icon: Shield },
  {
    name: "Chunks",
    short: "Chunks",
    href: "/admin/chunks",
    icon: Database,
  },
  {
    name: "Embeddings",
    short: "Embed",
    href: "/admin/embeddings",
    icon: Sparkles,
  },
];

export default function AdminNav() {
  const location = useLocation();

  return (
    <div
      className="flex gap-1 sm:gap-2 mb-6 sm:mb-8 p-1 rounded-xl overflow-x-auto overscroll-x-contain scrollbar-thin"
      style={{
        background: "var(--surface-muted)",
        border: "1px solid var(--border)",
      }}
    >
      {tabs.map((tab) => {
        const isActive = location.pathname === tab.href;
        return (
          <Link
            key={tab.href}
            to={tab.href}
            className={clsx(
              "flex items-center gap-1.5 sm:gap-2 px-3 sm:px-4 py-2 sm:py-2.5 rounded-lg text-xs sm:text-sm font-semibold transition-all whitespace-nowrap shrink-0 touch-manipulation",
              isActive
                ? "bg-white dark:bg-[#1c2b44] text-text-primary shadow-sm ring-1 ring-[#00693e]/40"
                : "text-text-secondary hover:text-text-primary hover:bg-white/50 dark:hover:bg-white/5"
            )}
          >
            <tab.icon
              size={16}
              className={isActive ? "text-[#00693e] dark:text-uffs-green" : ""}
            />
            <span className="sm:hidden">{tab.short}</span>
            <span className="hidden sm:inline">{tab.name}</span>
          </Link>
        );
      })}
    </div>
  );
}
