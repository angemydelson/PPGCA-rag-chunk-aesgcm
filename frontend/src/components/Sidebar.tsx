import { Link, useLocation, useNavigate } from "react-router-dom";
import {
  Home,
  MessageSquare,
  History,
  FileText,
  BarChart3,
  Plus,
  LogOut,
  User,
  UserX,
  Settings,
  Database,
  Sparkles,
  ChevronDown,
  Info,
  X,
} from "lucide-react";
import { useChatStore } from "../stores/chatStore";
import { useAuthStore } from "../stores/authStore";
import { useUiStore } from "../stores/uiStore";
import clsx from "clsx";
import toast from "react-hot-toast";
import ThemeToggle from "./ThemeToggle";
import UffsLogo from "./UffsLogo";
import { useEffect, useState } from "react";

export default function Sidebar() {
  const location = useLocation();
  const navigate = useNavigate();
  const createNewSession = useChatStore((state) => state.createNewSession);
  const clearMessages = useChatStore((state) => state.clearMessages);
  const { anonymousMode, setAnonymousMode } = useChatStore();
  const { isAuthenticated, user, logout } = useAuthStore();
  const { mobileNavOpen, closeMobileNav } = useUiStore();
  const [aboutOpen, setAboutOpen] = useState(false);

  const navigation = [
    { name: "Início", href: "/", icon: Home },
    { name: "Chat", href: "/chat", icon: MessageSquare },
    {
      name: "Documentos",
      href: "/documents",
      icon: FileText,
      requiresAdmin: true,
    },
    {
      name: "Sessões",
      href: "/sessions",
      icon: History,
      requiresAuth: true,
    },
    {
      name: "Estatísticas",
      href: "/stats",
      icon: BarChart3,
      requiresAdmin: true,
    },
    {
      name: "Administração",
      href: "/admin",
      icon: Settings,
      requiresAdmin: true,
    },
    {
      name: "Chunks",
      href: "/admin/chunks",
      icon: Database,
      requiresAdmin: true,
    },
    {
      name: "Embeddings",
      href: "/admin/embeddings",
      icon: Sparkles,
      requiresAdmin: true,
    },
  ];

  useEffect(() => {
    closeMobileNav();
    setAboutOpen(false);
  }, [location.pathname, closeMobileNav]);

  useEffect(() => {
    if (!mobileNavOpen) return;
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = prev;
    };
  }, [mobileNavOpen]);

  const handleNewChat = async () => {
    clearMessages();
    if (!anonymousMode && isAuthenticated) {
      await createNewSession("Nova conversa");
    }
    closeMobileNav();
    if (location.pathname !== "/chat") {
      navigate("/chat");
    }
  };

  const handleLogout = () => {
    logout();
    setAnonymousMode(false);
    clearMessages();
    closeMobileNav();
    toast.success("Logout realizado com sucesso!");
    navigate("/login");
  };

  const navContent = (
    <>
      <div className="p-4 border-b border-white/15 shrink-0">
        <div className="flex items-start justify-between gap-2">
          <Link
            to="/"
            className="block min-w-0 flex-1"
            title="IAgent UFFS"
            onClick={closeMobileNav}
          >
            <UffsLogo
              variant="dark"
              size="md"
              className="w-full max-w-full h-auto"
            />
          </Link>
          <button
            type="button"
            onClick={closeMobileNav}
            className="lg:hidden shrink-0 p-2 rounded-lg text-white/90 hover:bg-white/15"
            aria-label="Fechar menu"
          >
            <X size={20} />
          </button>
        </div>
        <p className="text-xs text-white/85 mt-3 leading-snug font-medium">
          IAgent — Assistente Virtual Inteligente
        </p>
      </div>

      <div className="p-4 border-b border-white/15 shrink-0">
        {isAuthenticated ? (
          <div className="flex items-center gap-3 bg-white/10 rounded-lg p-3">
            <div className="w-10 h-10 bg-white/20 rounded-full flex items-center justify-center shrink-0">
              <User size={20} className="text-white" />
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium text-white truncate">
                {user?.username}
              </p>
              <p className="text-xs text-white/75">Modo: Autenticado</p>
            </div>
          </div>
        ) : anonymousMode ? (
          <div className="flex items-center gap-3 bg-white/10 rounded-lg p-3">
            <div className="w-10 h-10 bg-white/20 rounded-full flex items-center justify-center shrink-0">
              <UserX size={20} className="text-white" />
            </div>
            <div className="flex-1">
              <p className="text-sm font-medium text-white">Modo Anônimo</p>
              <p className="text-xs text-white/75">Sem sessões</p>
            </div>
          </div>
        ) : null}
      </div>

      <div className="p-4 shrink-0">
        <button
          onClick={handleNewChat}
          className="w-full bg-white hover:bg-white/90 font-semibold py-3 px-4 rounded-lg transition-colors flex items-center justify-center gap-2 active:scale-[0.98]"
          style={{ color: "#004d2e" }}
        >
          <Plus size={20} style={{ color: "#004d2e" }} />
          Nova Conversa
        </button>
      </div>

      <nav className="flex-1 px-3 sm:px-4 space-y-0.5 overflow-y-auto min-h-0 overscroll-contain">
        {navigation.map((item) => {
          const isActive = location.pathname === item.href;
          const isDisabled = item.requiresAuth && !isAuthenticated;

          if (item.requiresAdmin && user?.role !== "admin") {
            return null;
          }

          return (
            <Link
              key={item.name}
              to={item.href}
              onClick={(e) => {
                if (isDisabled) {
                  e.preventDefault();
                  toast.error("Esta funcionalidade requer autenticação");
                  return;
                }
                closeMobileNav();
              }}
              className={clsx(
                "flex items-center gap-3 px-3 sm:px-4 py-2.5 sm:py-3 rounded-lg transition-colors touch-manipulation",
                isDisabled && "opacity-50 cursor-not-allowed",
                isActive
                  ? "bg-white/20 text-white font-semibold"
                  : "text-white/80 hover:bg-white/10 hover:text-white active:bg-white/15"
              )}
            >
              <item.icon size={20} className="shrink-0" />
              <span className="truncate">{item.name}</span>
              {item.requiresAuth && !isAuthenticated && (
                <span className="ml-auto text-[10px] bg-amber-400 text-[#0f172a] px-2 py-0.5 rounded font-semibold shrink-0">
                  Login
                </span>
              )}
            </Link>
          );
        })}
      </nav>

      <div className="p-4 border-t border-white/15 space-y-3 shrink-0 relative z-20 pb-[max(1rem,env(safe-area-inset-bottom))]">
        <ThemeToggle
          showLabel
          variant="sidebar"
          className="w-full justify-center"
        />
        {isAuthenticated ? (
          <button
            onClick={handleLogout}
            className="w-full flex items-center gap-2 px-4 py-2.5 text-white/80 hover:bg-red-500/25 hover:text-white rounded-lg transition-colors touch-manipulation"
          >
            <LogOut size={18} />
            <span>Sair</span>
          </button>
        ) : anonymousMode ? (
          <button
            onClick={() => {
              setAnonymousMode(false);
              clearMessages();
              closeMobileNav();
              navigate("/login");
              toast.success("Saindo do modo anônimo");
            }}
            className="w-full flex items-center gap-2 px-4 py-2.5 text-white/80 hover:bg-white/10 hover:text-white rounded-lg transition-colors"
          >
            <User size={18} />
            <span>Fazer Login</span>
          </button>
        ) : null}

        <div className="text-xs space-y-2 relative">
          <p className="text-white/80">Sistema institucional UFFS</p>
          <p className="text-white/80">Versão 2.0.0</p>

          <div className="relative">
            {aboutOpen && (
              <div
                className="absolute bottom-full left-0 right-0 mb-2 rounded-lg border border-white/20 p-3 text-[11px] leading-relaxed space-y-2 shadow-lg z-30"
                style={{ backgroundColor: "#003825", color: "#ffffff" }}
              >
                <p style={{ color: "#ffffff" }}>
                  O <strong style={{ color: "#ffffff" }}>IAgent UFFS</strong> é
                  um assistente virtual com RAG para consulta de documentos,
                  regulamentos e procedimentos institucionais da Universidade
                  Federal da Fronteira Sul.
                </p>
                <p
                  className="pt-1 border-t border-white/20"
                  style={{ color: "#ffffff" }}
                >
                  Desenvolvedor:{" "}
                  <strong style={{ color: "#ffffff" }}>
                    Angemydelson Saint-Bert
                  </strong>
                </p>
              </div>
            )}

            <button
              type="button"
              onClick={() => setAboutOpen((v) => !v)}
              className="w-full flex items-center justify-between gap-2 px-3 py-2.5 rounded-lg text-white hover:bg-[#00693e]/50 transition-colors touch-manipulation"
              aria-expanded={aboutOpen}
            >
              <span className="inline-flex items-center gap-2 font-semibold text-white">
                <Info size={14} />
                Sobre
              </span>
              <ChevronDown
                size={16}
                className={clsx(
                  "text-white transition-transform",
                  aboutOpen && "rotate-180"
                )}
              />
            </button>
          </div>
        </div>
      </div>
    </>
  );

  return (
    <>
      {/* Backdrop mobile */}
      <div
        className={clsx(
          "fixed inset-0 z-40 bg-black/50 backdrop-blur-[2px] transition-opacity lg:hidden",
          mobileNavOpen
            ? "opacity-100 pointer-events-auto"
            : "opacity-0 pointer-events-none"
        )}
        onClick={closeMobileNav}
        aria-hidden={!mobileNavOpen}
      />

      <aside
        className={clsx(
          "brand-sidebar text-white flex flex-col min-h-0 border-r border-black/20",
          "fixed inset-y-0 left-0 z-50 w-[min(18rem,88vw)] shadow-2xl transition-transform duration-300 ease-out lg:shadow-none",
          "lg:static lg:z-auto lg:w-64 lg:translate-x-0 lg:shrink-0 lg:h-full",
          mobileNavOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        )}
        aria-label="Menu principal"
      >
        {navContent}
      </aside>
    </>
  );
}
