import { Link } from "react-router-dom";
import {
  MessageSquare,
  FileText,
  Search,
  Bot,
  ArrowRight,
} from "lucide-react";
import { useAuthStore } from "../stores/authStore";
import UffsLogo from "../components/UffsLogo";

const EXAMPLE_QUESTIONS = [
  "Como solicitar aproveitamento de componentes curriculares?",
  "Qual é o prazo para trancamento de matrícula?",
  "Como funciona o processo de estágio?",
  "O que diz o Regulamento da Graduação?",
  "Como solicitar Bolsa Permanência?",
  "Como abrir um processo no SIPAC?",
  "Onde encontro o calendário acadêmico?",
  "Como funciona o aproveitamento de disciplinas?",
  "Quais documentos preciso para solicitar colação de grau?",
];

const FEATURE_CARDS = [
  {
    icon: MessageSquare,
    title: "Faça perguntas",
    description:
      "Consulte regras de negócio, processos e procedimentos em linguagem natural.",
    adminOnly: false,
  },
  {
    icon: FileText,
    title: "Consulte documentos",
    description:
      "Acesse regulamentos, resoluções, editais, manuais e normativas da UFFS.",
    adminOnly: true,
  },
  {
    icon: Search,
    title: "Pesquisa semântica",
    description:
      "Encontre trechos relevantes por significado, não apenas por palavras-chave.",
    adminOnly: true,
  },
  {
    icon: Bot,
    title: "IA baseada em documentos oficiais",
    description: "Respostas fundamentadas em dados institucionais.",
    adminOnly: false,
  },
];

export default function HomePage() {
  const { user } = useAuthStore();
  const isAdmin = user?.role === "admin";

  const visibleCards = FEATURE_CARDS.filter(
    (card) => !card.adminOnly || isAdmin
  );

  return (
    <div className="min-h-full">
      {/* Hero */}
      <section className="relative overflow-hidden text-white" style={{ background: "linear-gradient(135deg, #004d2e 0%, #00693e 55%, #0f172a 100%)" }}>
        <div
          className="absolute inset-0 opacity-25"
          style={{
            backgroundImage:
              "radial-gradient(circle at 20% 20%, #3dd68c 0%, transparent 35%), radial-gradient(circle at 80% 60%, #00693e 0%, transparent 30%)",
          }}
        />
        <div className="relative max-w-5xl mx-auto px-4 sm:px-6 py-10 sm:py-16 md:py-20 animate-fade-in">
          <div className="flex flex-col sm:flex-row sm:items-center gap-3 sm:gap-4 mb-6 sm:mb-8">
            <div className="rounded-xl overflow-hidden border border-white/20 shadow-lg bg-[#00693e] inline-flex p-2 max-w-[200px] sm:max-w-[280px]">
              <UffsLogo variant="dark" size="lg" className="w-full h-auto" />
            </div>
            <div>
              <p className="text-white text-xs sm:text-sm font-semibold tracking-wide uppercase">
                Universidade Federal da Fronteira Sul
              </p>
              <p className="text-white/85 text-sm">
                IAgent — Assistente Virtual Inteligente
              </p>
            </div>
          </div>

          <h1 className="font-display text-3xl sm:text-4xl md:text-5xl font-bold tracking-tight mb-3 sm:mb-4 text-white">
            Bem-vindo ao IAgent UFFS
          </h1>
          <p className="text-base sm:text-lg md:text-xl text-white/90 max-w-3xl leading-relaxed mb-6 sm:mb-8">
            Assistente Virtual Inteligente para consulta de regras de negócio,
            processos, procedimentos e documentos institucionais da Universidade
            Federal da Fronteira Sul.
          </p>

          <Link
            to="/chat"
            className="inline-flex items-center gap-2 bg-white text-[#004d2e] hover:bg-white/90 font-semibold px-5 sm:px-6 py-3 rounded-xl transition-colors animate-slide-up touch-manipulation active:scale-[0.98]"
          >
            Iniciar conversa
            <ArrowRight size={18} />
          </Link>
        </div>
      </section>

      {/* Feature cards */}
      <section className="max-w-5xl mx-auto px-4 sm:px-6 -mt-6 sm:-mt-8 relative z-10 mb-10 sm:mb-12">
        <div
          className={`grid grid-cols-1 sm:grid-cols-2 gap-3 sm:gap-4 ${
            visibleCards.length >= 4 ? "lg:grid-cols-4" : "lg:grid-cols-2"
          }`}
        >
          {visibleCards.map((card, index) => (
            <div
              key={card.title}
              className="card-surface p-5 rounded-2xl animate-slide-up"
              style={{ animationDelay: `${index * 80}ms` }}
            >
              <div className="w-10 h-10 rounded-xl bg-uffs-navy/5 text-uffs-green flex items-center justify-center mb-3">
                <card.icon size={22} />
              </div>
              <h3 className="font-display font-semibold text-uffs-navy mb-1">
                {card.title}
              </h3>
              <p className="text-sm text-text-secondary leading-relaxed">
                {card.description}
              </p>
            </div>
          ))}
        </div>
      </section>

      {/* Example questions */}
      <section className="max-w-5xl mx-auto px-4 sm:px-6 pb-12 sm:pb-16">
        <div className="mb-5 sm:mb-6">
          <h2 className="font-display text-xl sm:text-2xl font-bold text-uffs-navy mb-2">
            Exemplos de perguntas
          </h2>
          <p className="text-text-secondary text-sm sm:text-base">
            Clique em uma pergunta para abrir o chat e começar.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5 sm:gap-3">
          {EXAMPLE_QUESTIONS.map((question) => (
            <Link
              key={question}
              to="/chat"
              state={{ suggestedQuestion: question }}
              className="group flex items-start gap-3 card-surface hover:border-uffs-green/50 hover:bg-uffs-green/5 dark:hover:bg-uffs-green/10 rounded-xl px-3 sm:px-4 py-3 transition-colors touch-manipulation"
            >
              <MessageSquare
                size={18}
                className="mt-0.5 shrink-0 text-uffs-green group-hover:text-uffs-green-light"
              />
              <span className="text-sm font-medium text-text-primary dark:text-slate-200 group-hover:text-uffs-navy dark:group-hover:text-white">
                {question}
              </span>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
