import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Cpu,
  Database,
  Layers,
  Link2,
  RefreshCw,
  Search,
  Sparkles,
  Zap,
  X,
  CircleDashed,
  AlertTriangle,
  FileWarning,
  HardDrive,
} from "lucide-react";
import clsx from "clsx";
import toast from "react-hot-toast";
import { useAuthStore } from "../stores/authStore";
import { apiService } from "../services/api";
import AdminNav from "../components/AdminNav";
import AdminJobProgress from "../components/AdminJobProgress";
import { useAdminJob } from "../hooks/useAdminJob";
import type {
  EmbeddingSearchHit,
  EmbeddingSyncDocument,
  EmbeddingSyncStatus,
  EmbeddingsDashboardStats,
} from "../types";

function formatNumber(n: number) {
  return new Intl.NumberFormat("pt-BR").format(n);
}

function useDebouncedValue<T>(value: T, delayMs: number): T {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const timer = window.setTimeout(() => setDebounced(value), delayMs);
    return () => window.clearTimeout(timer);
  }, [value, delayMs]);
  return debounced;
}

const STATUS_META: Record<
  EmbeddingSyncStatus,
  { label: string; className: string; icon: typeof CheckCircle2 }
> = {
  synced: {
    label: "Sincronizado",
    className:
      "bg-emerald-500/15 text-emerald-800 dark:text-emerald-300 ring-1 ring-emerald-500/30",
    icon: CheckCircle2,
  },
  pending: {
    label: "Pendente",
    className:
      "bg-amber-500/15 text-amber-900 dark:text-amber-200 ring-1 ring-amber-500/30",
    icon: CircleDashed,
  },
  partial: {
    label: "Parcial",
    className:
      "bg-orange-500/15 text-orange-900 dark:text-orange-200 ring-1 ring-orange-500/30",
    icon: AlertTriangle,
  },
};

function StatusBadge({ status }: { status: EmbeddingSyncStatus }) {
  const meta = STATUS_META[status];
  const Icon = meta.icon;
  return (
    <span
      className={clsx(
        "inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md text-xs font-semibold",
        meta.className
      )}
    >
      <Icon size={13} />
      {meta.label}
    </span>
  );
}

function CoverageRing({ percent }: { percent: number }) {
  const size = 120;
  const stroke = 10;
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const clamped = Math.max(0, Math.min(100, percent));
  const offset = c - (clamped / 100) * c;
  const tone =
    clamped >= 99
      ? "#00693e"
      : clamped >= 70
        ? "#0ea5e9"
        : clamped >= 40
          ? "#d97706"
          : "#dc2626";

  return (
    <div className="relative inline-flex items-center justify-center">
      <svg width={size} height={size} className="-rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke="var(--border)"
          strokeWidth={stroke}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke={tone}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={c}
          strokeDashoffset={offset}
          className="transition-all duration-700 ease-out"
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-2xl font-bold text-text-primary tabular-nums">
          {clamped.toFixed(clamped % 1 ? 1 : 0)}%
        </span>
        <span className="text-[10px] uppercase tracking-wide text-text-muted font-semibold">
          cobertura
        </span>
      </div>
    </div>
  );
}

function PipelineStep({
  label,
  ready,
  detail,
}: {
  label: string;
  ready: boolean;
  detail: string;
}) {
  return (
    <div
      className={clsx(
        "flex-1 min-w-[140px] rounded-xl p-4 border transition-colors",
        ready
          ? "border-[#00693e]/40 bg-[#00693e]/08"
          : "border-border bg-surface-muted/60"
      )}
    >
      <div className="flex items-center gap-2 mb-2">
        {ready ? (
          <CheckCircle2 size={16} className="text-[#00693e]" />
        ) : (
          <CircleDashed size={16} className="text-text-muted" />
        )}
        <span className="text-sm font-bold text-text-primary">{label}</span>
      </div>
      <p className="text-xs text-text-secondary leading-relaxed">{detail}</p>
    </div>
  );
}

export default function AdminEmbeddingsPage() {
  const { user: currentUser } = useAuthStore();
  const { job, isBusy, startJob, succeedJob, failJob, clearJob } =
    useAdminJob();

  const [stats, setStats] = useState<EmbeddingsDashboardStats | null>(null);
  const [documents, setDocuments] = useState<EmbeddingSyncDocument[]>([]);
  const [total, setTotal] = useState(0);
  const [pages, setPages] = useState(1);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<EmbeddingSyncStatus | "">(
    ""
  );
  const debouncedSearch = useDebouncedValue(search.trim(), 300);
  const [loading, setLoading] = useState(true);
  const [reindexingId, setReindexingId] = useState<string | null>(null);

  const [searchQuery, setSearchQuery] = useState("");
  const [searching, setSearching] = useState(false);
  const [searchHits, setSearchHits] = useState<EmbeddingSearchHit[] | null>(
    null
  );

  const loadStats = useCallback(async () => {
    const data = await apiService.getEmbeddingsStats();
    setStats(data);
  }, []);

  const loadSync = useCallback(async () => {
    setLoading(true);
    try {
      const data = await apiService.listEmbeddingSync({
        search: debouncedSearch || undefined,
        status: statusFilter || undefined,
        page,
        limit: 12,
      });
      setDocuments(data.documents);
      setTotal(data.total);
      setPages(data.pages);
    } catch (error: unknown) {
      toast.error(
        error instanceof Error ? error.message : "Erro ao carregar sincronização"
      );
    } finally {
      setLoading(false);
    }
  }, [debouncedSearch, statusFilter, page]);

  useEffect(() => {
    if (currentUser?.role !== "admin") return;
    loadStats().catch(() => toast.error("Erro ao carregar métricas"));
    loadSync();
  }, [currentUser, loadStats, loadSync]);

  useEffect(() => {
    setPage(1);
  }, [debouncedSearch, statusFilter]);

  const refreshAll = async (silent = false) => {
    await Promise.all([loadStats(), loadSync()]);
    if (!silent) toast.success("Dados atualizados");
  };

  const handleRebuild = async () => {
    if (
      !confirm(
        "Reconstruir toda a coleção de embeddings? Isso pode levar vários minutos."
      )
    )
      return;
    startJob(
      "Reconstruindo embeddings…",
      "Apagando a coleção e reindexando todos os chunks. Pode levar vários minutos."
    );
    try {
      const { result } = await apiService.rebuildEmbeddings();
      const count = formatNumber(
        result.indexed ?? result.total_chunks ?? 0
      );
      await refreshAll(true);
      succeedJob("Rebuild concluído", `${count} vetores indexados no ChromaDB.`);
    } catch (error: unknown) {
      failJob(
        "Falha no rebuild",
        error instanceof Error ? error.message : "Erro inesperado"
      );
    }
  };

  const handleIndexPending = async () => {
    const pending =
      (stats?.status_breakdown.pending ?? 0) +
      (stats?.status_breakdown.partial ?? 0);
    if (!pending) {
      toast.success("Nada pendente para indexar");
      return;
    }
    if (
      !confirm(
        `Indexar ${pending} documento(s) pendente(s) ou parcial(is)?`
      )
    )
      return;
    startJob(
      "Indexando documentos pendentes…",
      `${pending} documento(s) serão vetorizados. Aguarde o término.`
    );
    try {
      const result = await apiService.indexPendingEmbeddings();
      await refreshAll(true);
      const errCount = result.errors?.length ?? 0;
      if (errCount) {
        succeedJob(
          "Indexação parcial",
          `${result.documents_indexed} doc(s), ${formatNumber(result.chunks_indexed)} chunks — ${errCount} falha(s).`
        );
      } else {
        succeedJob(
          "Indexação concluída",
          `${result.documents_indexed} doc(s) e ${formatNumber(result.chunks_indexed)} chunks indexados.`
        );
      }
    } catch (error: unknown) {
      failJob(
        "Falha ao indexar pendentes",
        error instanceof Error ? error.message : "Erro inesperado"
      );
    }
  };

  const handleReindex = async (docId: string, filename?: string) => {
    setReindexingId(docId);
    startJob(
      "Reindexando documento…",
      filename
        ? `Gerando embeddings de “${filename}”.`
        : "Gerando embeddings deste documento."
    );
    try {
      const result = await apiService.reindexEmbeddingDocument(docId);
      await refreshAll(true);
      succeedJob(
        "Documento reindexado",
        `${formatNumber(result.indexed)} embeddings gerados.`
      );
    } catch (error: unknown) {
      failJob(
        "Falha ao reindexar",
        error instanceof Error ? error.message : "Erro inesperado"
      );
    } finally {
      setReindexingId(null);
    }
  };

  const handleTestSearch = async () => {
    const q = searchQuery.trim();
    if (!q) {
      toast.error("Digite uma consulta");
      return;
    }
    setSearching(true);
    try {
      const data = await apiService.testEmbeddingSearch(q, 5);
      setSearchHits(data.results);
      if (!data.results.length) {
        toast("Nenhum resultado — coleção vazia ou query sem match");
      }
    } catch (error: unknown) {
      toast.error(
        error instanceof Error ? error.message : "Erro na busca semântica"
      );
    } finally {
      setSearching(false);
    }
  };

  const coverage = stats?.coverage_percent ?? 0;
  const syncGap = stats?.sync_gap ?? 0;
  const breakdown = stats?.status_breakdown;
  const pipeline = stats?.pipeline;
  const hasFilters = Boolean(debouncedSearch || statusFilter);

  if (currentUser?.role !== "admin") {
    return (
      <div className="p-8">
        <div className="alert-warning">
          <AlertCircle size={20} />
          <p>Acesso restrito a administradores.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="page-shell max-w-7xl">
      <div className="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-4 mb-6">
        <div className="min-w-0">
          <p className="text-xs font-bold uppercase tracking-widest text-[#00693e] mb-1">
            Pipeline RAG
          </p>
          <h1 className="page-title flex items-center gap-2 sm:gap-3">
            <Sparkles className="text-[#00693e] shrink-0" size={26} />
            <span className="leading-tight">Gerenciamento de Embeddings</span>
          </h1>
          <p className="mt-2 text-text-secondary max-w-2xl text-sm leading-relaxed">
            Vetorização dos chunks no ChromaDB — o elo entre o processamento de
            documentos e as respostas do chat. Monitore cobertura, sincronize
            pendências e teste a busca semântica.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => refreshAll()}
            disabled={loading || isBusy}
            className="btn-secondary !text-sm !px-3 sm:!px-4"
          >
            <RefreshCw size={18} className={loading ? "animate-spin" : ""} />
            <span className="hidden xs:inline">Atualizar</span>
          </button>
          <button
            onClick={handleIndexPending}
            disabled={isBusy}
            className="btn-navy !text-sm !px-3 sm:!px-4"
          >
            <Zap size={18} className={isBusy ? "animate-pulse" : ""} />
            <span className="sm:hidden">Pendentes</span>
            <span className="hidden sm:inline">Indexar pendentes</span>
          </button>
          <button
            onClick={handleRebuild}
            disabled={isBusy}
            className="btn-primary !text-sm !px-3 sm:!px-4"
          >
            <Database size={18} className={isBusy ? "animate-pulse" : ""} />
            <span className="sm:hidden">Rebuild</span>
            <span className="hidden sm:inline">Rebuild completo</span>
          </button>
        </div>
      </div>

      <AdminJobProgress job={job} onDismiss={clearJob} />

      <AdminNav />

      {/* Bridge to chunks */}
      <Link
        to="/admin/chunks"
        className="mb-6 flex items-center gap-3 rounded-xl p-4 border border-[#00693e]/25 bg-gradient-to-r from-[#00693e]/10 to-transparent hover:from-[#00693e]/16 transition-colors group"
      >
        <div className="rounded-lg p-2.5 bg-[#00693e]/15 text-[#00693e]">
          <Link2 size={20} />
        </div>
        <div className="flex-1 min-w-0">
          <p className="font-semibold text-text-primary text-sm">
            Interligado ao processamento de documentos
          </p>
          <p className="text-xs text-text-secondary mt-0.5">
            Chunks novos só entram no RAG depois de indexados aqui. Abra o
            painel de chunks para upload e processamento.
          </p>
        </div>
        <ArrowRight
          size={18}
          className="text-text-muted group-hover:text-[#00693e] transition-colors shrink-0"
        />
      </Link>

      {syncGap > 0 && (
        <div className="mb-6 alert-warning">
          <AlertTriangle className="shrink-0 mt-0.5" size={20} />
          <div>
            <p className="font-semibold">Gap de sincronização</p>
            <p className="text-sm mt-1 opacity-95">
              {formatNumber(syncGap)} chunk(s) processado(s) ainda sem
              embedding. Use &quot;Indexar pendentes&quot; ou faça um rebuild
              completo.
            </p>
          </div>
        </div>
      )}

      {/* Pipeline + coverage */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4 mb-6">
        <div className="xl:col-span-2 card-surface p-5">
          <h3 className="section-title mb-4 flex items-center gap-2">
            <Layers size={18} className="text-uffs-green" />
            Fluxo do pipeline
          </h3>
          <div className="flex flex-col sm:flex-row items-stretch gap-3 sm:gap-2">
            <PipelineStep
              label="1. Chunks"
              ready={Boolean(pipeline?.chunks_ready)}
              detail={`${formatNumber(stats?.documents?.total_chunks ?? 0)} trechos prontos no disco`}
            />
            <div className="hidden sm:flex items-center text-text-muted px-1">
              <ArrowRight size={18} />
            </div>
            <PipelineStep
              label="2. Embeddings"
              ready={Boolean(pipeline?.embeddings_ready)}
              detail={`${formatNumber(stats?.embeddings?.total_documents ?? 0)} vetores no ChromaDB`}
            />
            <div className="hidden sm:flex items-center text-text-muted px-1">
              <ArrowRight size={18} />
            </div>
            <PipelineStep
              label="3. RAG / Chat"
              ready={Boolean(pipeline?.rag_ready)}
              detail={
                pipeline?.rag_ready
                  ? "Busca semântica disponível"
                  : "Aguardando vetores indexados"
              }
            />
          </div>
        </div>

        <div className="card-surface p-5 flex flex-col items-center justify-center gap-3">
          <CoverageRing percent={coverage} />
          <p className="text-sm text-text-secondary text-center">
            Proporção embeddings ÷ chunks processados
          </p>
        </div>
      </div>

      {/* Metric cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        {[
          {
            label: "Vetores indexados",
            value: stats?.embeddings?.total_documents ?? 0,
            icon: Database,
            accent: "border-l-[#00693e]",
          },
          {
            label: "Docs sincronizados",
            value: breakdown?.synced ?? 0,
            icon: CheckCircle2,
            accent: "border-l-emerald-500",
          },
          {
            label: "Pendentes / parciais",
            value: (breakdown?.pending ?? 0) + (breakdown?.partial ?? 0),
            icon: CircleDashed,
            accent: "border-l-amber-500",
          },
          {
            label: "Órfãos no Chroma",
            value: breakdown?.orphans ?? 0,
            icon: FileWarning,
            accent: "border-l-rose-500",
          },
        ].map((card) => (
          <div
            key={card.label}
            className={clsx("card-surface p-5 border-l-4", card.accent)}
          >
            <card.icon size={20} className="text-text-muted mb-3" />
            <p className="metric-value text-2xl">
              {formatNumber(card.value as number)}
            </p>
            <p className="metric-label mt-1">{card.label}</p>
          </div>
        ))}
      </div>

      {/* Status breakdown + model info */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 mb-8">
        <div className="lg:col-span-2 card-surface p-5">
          <h3 className="section-title mb-4">Saúde por documento</h3>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            {(
              [
                {
                  key: "synced",
                  label: "Sincronizados",
                  color: "bg-emerald-500",
                  count: breakdown?.synced ?? 0,
                },
                {
                  key: "pending",
                  label: "Pendentes",
                  color: "bg-amber-500",
                  count: breakdown?.pending ?? 0,
                },
                {
                  key: "partial",
                  label: "Parciais",
                  color: "bg-orange-500",
                  count: breakdown?.partial ?? 0,
                },
                {
                  key: "orphans",
                  label: "Órfãos",
                  color: "bg-rose-500",
                  count: breakdown?.orphans ?? 0,
                },
              ] as const
            ).map((item) => {
              const totalDocs =
                (breakdown?.synced ?? 0) +
                (breakdown?.pending ?? 0) +
                (breakdown?.partial ?? 0) || 1;
              const pct =
                item.key === "orphans"
                  ? 0
                  : (item.count / totalDocs) * 100;
              return (
                <button
                  key={item.key}
                  type="button"
                  onClick={() => {
                    if (item.key === "orphans") return;
                    setStatusFilter(
                      statusFilter === item.key ? "" : item.key
                    );
                  }}
                  className={clsx(
                    "rounded-xl p-3 text-left border transition-all",
                    statusFilter === item.key
                      ? "border-[#00693e] ring-2 ring-[#00693e]/25"
                      : "border-border hover:border-border-strong",
                    item.key === "orphans" && "cursor-default"
                  )}
                >
                  <div className="flex items-center gap-2 mb-2">
                    <span
                      className={clsx("w-2.5 h-2.5 rounded-full", item.color)}
                    />
                    <span className="text-xs font-semibold text-text-secondary">
                      {item.label}
                    </span>
                  </div>
                  <p className="text-xl font-bold text-text-primary tabular-nums">
                    {formatNumber(item.count)}
                  </p>
                  {item.key !== "orphans" && (
                    <div className="mt-2 h-1.5 rounded-full bg-surface-muted overflow-hidden">
                      <div
                        className={clsx("h-full rounded-full", item.color)}
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  )}
                </button>
              );
            })}
          </div>
          {stats?.orphan_doc_ids?.length ? (
            <p className="mt-4 text-xs text-text-muted">
              Órfãos (sem chunks no disco):{" "}
              {stats.orphan_doc_ids.slice(0, 5).join(", ")}
              {stats.orphan_doc_ids.length > 5 ? "…" : ""}
            </p>
          ) : null}
        </div>

        <div className="card-surface p-5 space-y-4">
          <h3 className="section-title flex items-center gap-2">
            <Cpu size={18} className="text-uffs-green" />
            Modelo & store
          </h3>
          <dl className="space-y-3 text-sm">
            <div>
              <dt className="text-text-muted font-medium mb-0.5">Modelo</dt>
              <dd
                className="font-semibold text-text-primary text-xs break-all"
                title={stats?.model?.name}
              >
                {stats?.model?.name?.split("/").pop() || "—"}
              </dd>
            </div>
            <div>
              <dt className="text-text-muted font-medium mb-0.5">Coleção</dt>
              <dd className="font-semibold text-text-primary text-xs">
                {stats?.model?.collection || "—"}
              </dd>
            </div>
            <div className="flex items-start gap-2 pt-2 border-t border-border">
              <HardDrive size={14} className="text-text-muted mt-0.5" />
              <dd
                className="font-mono text-[11px] text-text-secondary break-all"
                title={stats?.model?.persist_directory}
              >
                {stats?.model?.persist_directory || "—"}
              </dd>
            </div>
            <div className="flex justify-between gap-3">
              <dt className="text-text-muted font-medium">Docs com vetor</dt>
              <dd className="font-bold text-text-primary">
                {formatNumber(stats?.indexed_documents ?? 0)}
              </dd>
            </div>
          </dl>
        </div>
      </div>

      {/* Semantic search playground */}
      <div className="card-surface p-5 mb-8">
        <h3 className="section-title mb-1 flex items-center gap-2">
          <Search size={18} className="text-uffs-green" />
          Teste de busca semântica
        </h3>
        <p className="text-xs text-text-secondary mb-4">
          Simula o retrieval do chat — útil para validar se a indexação está
          recuperando trechos relevantes.
        </p>
        <div className="flex flex-col sm:flex-row gap-2 mb-4">
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleTestSearch()}
            placeholder="Ex.: aposentadoria compulsória por idade"
            className="input-field flex-1"
          />
          <button
            onClick={handleTestSearch}
            disabled={searching || isBusy}
            className="btn-primary shrink-0"
          >
            <Sparkles size={16} className={searching ? "animate-pulse" : ""} />
            {searching ? "Buscando..." : "Buscar"}
          </button>
        </div>
        {searchHits && (
          <div className="space-y-3">
            {searchHits.length === 0 ? (
              <p className="metric-hint">Nenhum resultado.</p>
            ) : (
              searchHits.map((hit, i) => (
                <div
                  key={`${hit.chunk_id || i}`}
                  className="rounded-lg border border-border p-3 bg-surface-muted/40"
                >
                  <div className="flex flex-wrap items-center gap-2 mb-2 text-xs">
                    <span className="chip">#{i + 1}</span>
                    <span className="font-semibold text-text-primary truncate">
                      {hit.filename || "—"}
                    </span>
                    {hit.token_count != null && (
                      <span className="text-text-muted">
                        {hit.token_count} tokens
                      </span>
                    )}
                  </div>
                  <p className="text-sm text-text-secondary leading-relaxed line-clamp-4">
                    {hit.text}
                  </p>
                </div>
              ))
            )}
          </div>
        )}
      </div>

      {/* Sync table */}
      <div className="card-surface overflow-hidden">
        <div className="p-4 border-b border-border flex flex-col lg:flex-row lg:items-center gap-3">
          <h3 className="section-title flex-1">
            Sincronização por documento
          </h3>
          <div className="flex flex-wrap items-center gap-2">
            <div className="relative">
              <Search
                size={16}
                className="absolute left-3 top-1/2 -translate-y-1/2 text-text-muted"
              />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Buscar arquivo…"
                className="input-field pl-9 w-48 sm:w-56"
              />
            </div>
            <select
              value={statusFilter}
              onChange={(e) =>
                setStatusFilter(e.target.value as EmbeddingSyncStatus | "")
              }
              className="input-field w-auto"
            >
              <option value="">Todos os status</option>
              <option value="synced">Sincronizado</option>
              <option value="pending">Pendente</option>
              <option value="partial">Parcial</option>
            </select>
            {hasFilters && (
              <button
                type="button"
                onClick={() => {
                  setSearch("");
                  setStatusFilter("");
                }}
                className="btn-secondary !px-2.5"
                title="Limpar filtros"
              >
                <X size={16} />
              </button>
            )}
          </div>
        </div>

        <div className="px-4 py-2 text-xs text-text-muted border-b border-border">
          {formatNumber(total)} documento(s)
          {hasFilters ? " (filtrados)" : ""}
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs uppercase tracking-wide text-text-muted bg-surface-muted/50">
                <th className="px-4 py-3 font-semibold">Documento</th>
                <th className="px-4 py-3 font-semibold">Chunks</th>
                <th className="px-4 py-3 font-semibold">Embeddings</th>
                <th className="px-4 py-3 font-semibold">Gap</th>
                <th className="px-4 py-3 font-semibold">Status</th>
                <th className="px-4 py-3 font-semibold text-right">Ação</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td
                    colSpan={6}
                    className="px-4 py-12 text-center text-text-muted"
                  >
                    <RefreshCw
                      size={20}
                      className="animate-spin inline mr-2"
                    />
                    Carregando…
                  </td>
                </tr>
              ) : documents.length === 0 ? (
                <tr>
                  <td
                    colSpan={6}
                    className="px-4 py-12 text-center text-text-muted"
                  >
                    Nenhum documento encontrado.
                  </td>
                </tr>
              ) : (
                documents.map((doc) => (
                  <tr
                    key={doc.doc_id}
                    className="border-t border-border hover:bg-surface-muted/30 transition-colors"
                  >
                    <td className="px-4 py-3">
                      <p className="font-semibold text-text-primary truncate max-w-[240px]">
                        {doc.filename}
                      </p>
                      <p className="text-[11px] text-text-muted font-mono truncate max-w-[240px]">
                        {doc.doc_id}
                      </p>
                    </td>
                    <td className="px-4 py-3 tabular-nums font-medium">
                      {formatNumber(doc.num_chunks)}
                    </td>
                    <td className="px-4 py-3 tabular-nums font-medium">
                      {formatNumber(doc.embeddings_count)}
                    </td>
                    <td className="px-4 py-3 tabular-nums">
                      {doc.gap > 0 ? (
                        <span className="text-amber-700 dark:text-amber-300 font-semibold">
                          {formatNumber(doc.gap)}
                        </span>
                      ) : (
                        <span className="text-text-muted">0</span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={doc.sync_status} />
                    </td>
                    <td className="px-4 py-3 text-right">
                      <button
                        type="button"
                        onClick={() =>
                          handleReindex(doc.doc_id, doc.filename)
                        }
                        disabled={isBusy || reindexingId === doc.doc_id}
                        className="btn-secondary !py-1.5 !px-3 text-xs"
                      >
                        <RefreshCw
                          size={14}
                          className={
                            reindexingId === doc.doc_id ? "animate-spin" : ""
                          }
                        />
                        Reindexar
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {pages > 1 && (
          <div className="flex items-center justify-between px-4 py-3 border-t border-border">
            <span className="text-xs text-text-muted">
              Página {page} de {pages}
            </span>
            <div className="flex gap-2">
              <button
                type="button"
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="btn-secondary !p-2"
              >
                <ChevronLeft size={16} />
              </button>
              <button
                type="button"
                disabled={page >= pages}
                onClick={() => setPage((p) => Math.min(pages, p + 1))}
                className="btn-secondary !p-2"
              >
                <ChevronRight size={16} />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
