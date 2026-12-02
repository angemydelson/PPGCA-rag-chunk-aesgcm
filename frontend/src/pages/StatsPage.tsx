import { useState, useEffect } from "react";
import { apiService } from "../services/api";
import type { Stats } from "../types";
import {
  TrendingUp,
  FileText,
  MessageSquare,
  Database,
  Layers,
  Users,
  Clock,
  Bot,
} from "lucide-react";

export default function StatsPage() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [usersCount, setUsersCount] = useState(0);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    loadStats();
  }, []);

  const loadStats = async () => {
    try {
      const data = await apiService.getStats();
      setStats(data);
      try {
        const usersResponse = await apiService.getAllUsers();
        setUsersCount(usersResponse.users?.length || 0);
      } catch {
        setUsersCount(0);
      }
    } catch (error) {
      console.error("Error loading stats:", error);
    } finally {
      setIsLoading(false);
    }
  };

  if (isLoading) {
    return (
      <div className="page-shell flex items-center justify-center min-h-[40vh]">
        <div className="text-text-secondary font-medium animate-pulse">
          Carregando estatísticas...
        </div>
      </div>
    );
  }

  return (
    <div className="page-shell max-w-6xl">
      <div className="mb-5 sm:mb-6">
        <h1 className="page-title mb-2">Dashboard Institucional</h1>
        <p className="page-subtitle">
          Métricas da IA, indexação e uso do IAgent UFFS
        </p>
      </div>

      <div className="grid grid-cols-1 xs:grid-cols-2 lg:grid-cols-3 gap-3 sm:gap-6 mb-6 sm:mb-8">
        <StatCard
          icon={<MessageSquare size={20} />}
          title="Consultas realizadas"
          value={stats?.sessions?.total_sessions || 0}
          subtitle="Sessões / conversas registradas"
          color="green"
        />
        <StatCard
          icon={<FileText size={20} />}
          title="Dados institucionais"
          value={stats?.embeddings?.total_documents || 0}
          subtitle="Base institucional indexada"
          color="navy"
        />
        <StatCard
          icon={<Layers size={20} />}
          title="Chunks"
          value={stats?.embeddings?.total_chunks || 0}
          subtitle="Fragmentos indexados"
          color="green"
        />
        <StatCard
          icon={<Database size={20} />}
          title="Embeddings"
          value={stats?.embeddings?.embedding_dimensions || 0}
          subtitle="Dimensões do modelo"
          color="navy"
        />
        <StatCard
          icon={<TrendingUp size={20} />}
          title="Atividade hoje"
          value={stats?.sessions?.active_sessions_today || 0}
          subtitle="Sessões ativas no dia"
          color="green"
        />
        <StatCard
          icon={<Users size={20} />}
          title="Usuários"
          value={usersCount}
          subtitle="Contas cadastradas no sistema"
          color="navy"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 sm:gap-6">
        <div className="card-surface p-4 sm:p-6">
          <h2 className="section-title mb-4 flex items-center gap-2">
            <Database size={20} className="text-uffs-green shrink-0" />
            Informações dos Embeddings
          </h2>
          <dl className="space-y-4">
            <div>
              <dt className="metric-hint mb-0.5">Modelo</dt>
              <dd className="text-base sm:text-lg font-semibold text-uffs-navy break-words">
                {stats?.embeddings?.embedding_model || "N/A"}
              </dd>
            </div>
            <div>
              <dt className="metric-hint mb-0.5">Dimensões</dt>
              <dd className="text-base sm:text-lg font-semibold text-uffs-navy">
                {stats?.embeddings?.embedding_dimensions || "N/A"}
              </dd>
            </div>
            <div>
              <dt className="metric-hint mb-0.5">Chunks indexados</dt>
              <dd className="text-base sm:text-lg font-semibold text-uffs-navy">
                {stats?.embeddings?.total_chunks?.toLocaleString() || "N/A"}
              </dd>
            </div>
          </dl>
        </div>

        <div className="card-surface p-4 sm:p-6">
          <h2 className="section-title mb-4 flex items-center gap-2">
            <Bot size={20} className="text-uffs-green shrink-0" />
            Status do Sistema
          </h2>
          <dl className="space-y-4">
            <div>
              <dt className="metric-hint mb-0.5">IA (RAG)</dt>
              <dd className="text-base sm:text-lg font-semibold text-uffs-navy">
                {stats?.rag?.status === "healthy" ? "✅ Online" : "❌ Offline"}
              </dd>
            </div>
            <div>
              <dt className="metric-hint mb-0.5">Modelo IA</dt>
              <dd className="text-base sm:text-lg font-semibold text-uffs-navy break-words">
                {stats?.rag?.model || "N/A"}
              </dd>
            </div>
            <div>
              <dt className="metric-hint mb-0.5 flex items-center gap-1">
                <Clock size={14} /> Tempo médio de resposta
              </dt>
              <dd className="text-base sm:text-lg font-semibold text-uffs-navy">
                Disponível por consulta no chat
              </dd>
            </div>
          </dl>
        </div>
      </div>
    </div>
  );
}

interface StatCardProps {
  icon: React.ReactNode;
  title: string;
  value: number;
  subtitle: string;
  color: "navy" | "green";
}

function StatCard({ icon, title, value, subtitle, color }: StatCardProps) {
  const colorClasses = {
    navy: "bg-uffs-navy",
    green: "bg-uffs-green",
  };

  return (
    <div className="card-surface p-4 sm:p-6 animate-fade-in">
      <div className="flex items-center justify-between mb-3 sm:mb-4">
        <div
          className={`p-2.5 sm:p-3 rounded-lg ${colorClasses[color]} text-white`}
        >
          {icon}
        </div>
      </div>
      <div>
        <div className="metric-value text-2xl sm:text-3xl mb-1">
          {value.toLocaleString()}
        </div>
        <div className="metric-label text-sm">{title}</div>
        <div className="metric-hint mt-1">{subtitle}</div>
      </div>
    </div>
  );
}
