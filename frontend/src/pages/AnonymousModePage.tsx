import { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useChatStore } from "../stores/chatStore";
import { MessageCircle, Sparkles } from "lucide-react";
import ThemeToggle from "../components/ThemeToggle";
import UffsLogo from "../components/UffsLogo";

export default function AnonymousModePage() {
  const navigate = useNavigate();
  const { setAnonymousMode, clearMessages } = useChatStore();

  useEffect(() => {
    setAnonymousMode(true);
    clearMessages();

    const timer = setTimeout(() => {
      navigate("/chat");
    }, 2000);

    return () => clearTimeout(timer);
  }, [setAnonymousMode, clearMessages, navigate]);

  return (
    <div className="min-h-[100dvh] bg-gradient-to-br from-uffs-navy via-uffs-slate to-uffs-green flex items-center justify-center p-4 sm:p-6 relative pb-[max(1rem,env(safe-area-inset-bottom))] pt-[max(1rem,env(safe-area-inset-top))]">
      <div className="absolute top-3 right-3 sm:top-4 sm:right-4 z-10">
        <ThemeToggle showLabel />
      </div>
      <div className="auth-card w-full max-w-md p-6 sm:p-10 md:p-12 text-center animate-fade-in">
        <div className="mx-auto mb-5 sm:mb-6 rounded-2xl overflow-hidden border border-border bg-white p-3 max-w-[160px] sm:max-w-[220px]">
          <UffsLogo variant="light" size="lg" className="w-full h-auto" />
        </div>

        <h1 className="font-display text-2xl sm:text-3xl font-bold text-text-primary mb-3 sm:mb-4">
          Modo Anônimo Ativado
        </h1>

        <div className="flex items-center justify-center gap-2 text-uffs-green mb-5 sm:mb-6">
          <Sparkles className="w-5 h-5 animate-pulse" />
          <p className="text-base sm:text-lg font-medium">Chat livre sem sessões</p>
        </div>

        <div className="space-y-3 text-text-secondary dark:text-slate-300 font-medium">
          <p className="flex items-center gap-2 justify-center">
            <span className="w-2 h-2 bg-uffs-green rounded-full"></span>
            Suas conversas não serão salvas
          </p>
          <p className="flex items-center gap-2 justify-center">
            <span className="w-2 h-2 bg-uffs-green rounded-full"></span>
            Privacidade total garantida
          </p>
          <p className="flex items-center gap-2 justify-center">
            <MessageCircle className="w-4 h-4 text-uffs-green" />
            Acesso imediato ao IAgent UFFS
          </p>
        </div>

        <div className="mt-8">
          <div className="w-8 h-8 border-4 border-uffs-green border-t-transparent rounded-full animate-spin mx-auto" />
          <p className="text-sm text-text-muted mt-4">
            Redirecionando para o chat...
          </p>
        </div>
      </div>
    </div>
  );
}
