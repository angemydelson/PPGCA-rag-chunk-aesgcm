import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { useAuthStore } from "../stores/authStore";
import { LogIn, Lock, User, AlertCircle } from "lucide-react";
import toast from "react-hot-toast";
import ThemeToggle from "../components/ThemeToggle";
import UffsLogo from "../components/UffsLogo";

export default function LoginPage() {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const navigate = useNavigate();
  const { login, isLoading, error } = useAuthStore();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    try {
      await login(username, password);
      toast.success("Login realizado com sucesso!");
      navigate("/");
    } catch (err) {
      toast.error("Erro ao fazer login");
    }
  };

  return (
    <div
      className="min-h-[100dvh] flex items-center justify-center p-4 sm:p-6 relative pb-[max(1rem,env(safe-area-inset-bottom))] pt-[max(1rem,env(safe-area-inset-top))]"
      style={{
        background:
          "linear-gradient(135deg, #004d2e 0%, #00693e 50%, #0f172a 100%)",
      }}
    >
      <div className="absolute top-3 right-3 sm:top-4 sm:right-4 z-10">
        <ThemeToggle showLabel />
      </div>
      <div className="auth-card w-full max-w-md p-5 sm:p-8 animate-fade-in">
        <div className="text-center mb-6 sm:mb-8">
          <div className="mx-auto mb-4 rounded-xl overflow-hidden border border-border inline-flex bg-white p-2 max-w-[180px] sm:max-w-[240px]">
            <UffsLogo variant="light" size="lg" className="w-full h-auto" />
          </div>
          <h1 className="font-display text-2xl sm:text-3xl font-bold text-text-primary">
            IAgent UFFS
          </h1>
          <p className="text-text-secondary mt-2 text-sm sm:text-base">
            Assistente Virtual Inteligente da Universidade Federal da Fronteira
            Sul
          </p>
        </div>

        {error && (
          <div className="mb-4 p-4 bg-red-50 border border-red-200 rounded-lg flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
            <p className="text-sm text-red-800">{error}</p>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-6">
          <div>
            <label
              htmlFor="username"
              className="block text-sm font-semibold text-text-primary mb-2"
            >
              Usuário
            </label>
            <div className="relative">
              <User className="absolute left-3 top-1/2 transform -translate-y-1/2 w-5 h-5 text-text-muted" />
              <input
                id="username"
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="input-field w-full pl-10 pr-4 py-3"
                placeholder="Seu usuário"
                required
              />
            </div>
          </div>

          <div>
            <label
              htmlFor="password"
              className="block text-sm font-semibold text-text-primary mb-2"
            >
              Senha
            </label>
            <div className="relative">
              <Lock className="absolute left-3 top-1/2 transform -translate-y-1/2 w-5 h-5 text-text-muted" />
              <input
                id="password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="input-field w-full pl-10 pr-4 py-3"
                placeholder="Sua senha"
                required
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={isLoading}
            className="w-full btn-primary py-3"
          >
            {isLoading ? (
              <>
                <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin" />
                Entrando...
              </>
            ) : (
              <>
                <LogIn className="w-5 h-5" />
                Entrar
              </>
            )}
          </button>
        </form>

        <div className="my-6 flex items-center gap-4">
          <div className="flex-1 h-px bg-slate-300" />
          <span className="text-sm font-medium text-text-muted">ou</span>
          <div className="flex-1 h-px bg-slate-300" />
        </div>

        <div className="space-y-3 text-center">
          <Link
            to="/register"
            className="block text-[#00693e] dark:text-uffs-green hover:underline font-semibold"
          >
            Criar uma conta
          </Link>
          <Link
            to="/anonymous"
            className="block text-text-secondary hover:text-uffs-navy text-sm font-medium"
          >
            Continuar sem login (modo anônimo)
          </Link>
        </div>
      </div>
    </div>
  );
}
