import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useChatStore } from "../stores/chatStore";
import { apiService } from "../services/api";
import { Session } from "../types";
import { MessageSquare, Trash2, Clock, Calendar } from "lucide-react";
import { format } from "date-fns";
import { ptBR } from "date-fns/locale";
import toast from "react-hot-toast";

export default function SessionsPage() {
  const [sessions, setSessions] = useState<Session[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const navigate = useNavigate();
  const { loadSession } = useChatStore();

  useEffect(() => {
    fetchSessions();
  }, []);

  const fetchSessions = async () => {
    try {
      setIsLoading(true);
      const response = await apiService.getSessions();
      setSessions(response.sessions);
    } catch (error: any) {
      toast.error("Erro ao carregar sessões");
    } finally {
      setIsLoading(false);
    }
  };

  const handleOpenSession = async (sessionId: string) => {
    try {
      await loadSession(sessionId);
      navigate("/chat");
    } catch (error) {
      toast.error("Erro ao abrir sessão");
    }
  };

  const handleDeleteSession = async (
    sessionId: string,
    e: React.MouseEvent
  ) => {
    e.stopPropagation();

    if (!confirm("Tem certeza que deseja excluir esta sessão?")) {
      return;
    }

    try {
      await apiService.deleteSession(sessionId);
      setSessions(sessions.filter((s) => s.session_id !== sessionId));
      toast.success("Sessão excluída com sucesso");
    } catch (error) {
      toast.error("Erro ao excluir sessão");
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-[40vh]">
        <div className="w-10 h-10 sm:w-12 sm:h-12 border-4 border-uffs-green border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <div className="page-shell max-w-4xl">
      <div className="mb-6 sm:mb-8">
        <h1 className="page-title mb-2">Histórico de Sessões</h1>
        <p className="page-subtitle">
          Suas conversas salvas com o IAgent UFFS
        </p>
      </div>

      {sessions.length === 0 ? (
        <div className="card-surface p-8 sm:p-12 text-center">
          <MessageSquare className="w-12 h-12 sm:w-16 sm:h-16 text-text-caption mx-auto mb-4" />
          <h2 className="text-lg sm:text-xl font-semibold text-uffs-navy mb-2">
            Nenhuma sessão encontrada
          </h2>
          <p className="text-text-secondary text-sm sm:text-base">
            Comece uma nova conversa para criar sua primeira sessão!
          </p>
        </div>
      ) : (
        <div className="grid gap-3 sm:gap-4">
          {sessions.map((session) => (
            <div
              key={session.session_id}
              onClick={() => handleOpenSession(session.session_id)}
              className="card-surface hover:shadow-md transition-shadow p-4 sm:p-6 cursor-pointer group touch-manipulation active:scale-[0.99]"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="flex-1 min-w-0">
                  <div className="flex items-start gap-3 mb-2 sm:mb-3">
                    <div className="w-9 h-9 sm:w-10 sm:h-10 bg-uffs-blue/10 rounded-lg flex items-center justify-center shrink-0">
                      <MessageSquare className="w-4 h-4 sm:w-5 sm:h-5 text-uffs-blue" />
                    </div>
                    <div className="min-w-0">
                      <h3 className="text-base sm:text-lg font-semibold text-uffs-navy group-hover:text-uffs-green transition-colors truncate">
                        {session.title || "Conversa sem título"}
                      </h3>
                      <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs sm:text-sm text-text-muted mt-1">
                        <span className="flex items-center gap-1">
                          <Calendar className="w-3.5 h-3.5 sm:w-4 sm:h-4" />
                          {format(new Date(session.created_at), "dd/MM/yyyy", {
                            locale: ptBR,
                          })}
                        </span>
                        <span className="flex items-center gap-1">
                          <Clock className="w-3.5 h-3.5 sm:w-4 sm:h-4" />
                          {format(new Date(session.updated_at), "HH:mm", {
                            locale: ptBR,
                          })}
                        </span>
                        <span className="flex items-center gap-1">
                          <MessageSquare className="w-3.5 h-3.5 sm:w-4 sm:h-4" />
                          {session.messages.length} msgs
                        </span>
                      </div>
                    </div>
                  </div>

                  {session.messages.length > 0 && (
                    <p className="text-sm text-text-secondary line-clamp-2 pl-0 sm:pl-13 mt-1">
                      {session.messages[session.messages.length - 1]?.content}
                    </p>
                  )}
                </div>

                <button
                  onClick={(e) => handleDeleteSession(session.session_id, e)}
                  className="opacity-100 sm:opacity-0 sm:group-hover:opacity-100 transition-opacity p-2.5 hover:bg-red-50 dark:hover:bg-red-950/40 rounded-lg text-red-600 touch-manipulation shrink-0"
                  title="Excluir sessão"
                  aria-label="Excluir sessão"
                >
                  <Trash2 className="w-5 h-5" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
