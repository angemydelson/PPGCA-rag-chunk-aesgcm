import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Database,
  Eye,
  FileText,
  Layers,
  RefreshCw,
  Search,
  Trash2,
  Upload,
  Zap,
  X,
  BarChart3,
  HardDrive,
  Clock,
  ShieldAlert,
  FileX,
  Scissors,
  Sparkles,
} from "lucide-react";
import clsx from "clsx";
import toast from "react-hot-toast";
import { useAuthStore } from "../stores/authStore";
import { apiService } from "../services/api";
import AdminNav from "../components/AdminNav";
import AdminJobProgress from "../components/AdminJobProgress";
import { useAdminJob } from "../hooks/useAdminJob";
import type {
  ChunkDocumentDetail,
  ChunkDocumentSummary,
  ChunkItem,
  ChunksDashboardStats,
} from "../types";

const DOC_TYPE_LABELS: Record<string, string> = {
  pdf: "PDF",
  docx: "Word",
  pptx: "PowerPoint",
  txt: "Texto",
  md: "Markdown",
  csv: "CSV",
  log: "Log",
};

const ALL_DOC_TYPES = Object.keys(DOC_TYPE_LABELS);

const SUPPORTED_EXT = [".pdf", ".docx", ".pptx", ".txt", ".md", ".csv", ".log"];

function formatNumber(n: number) {
  return new Intl.NumberFormat("pt-BR").format(n);
}

function formatDate(iso?: string) {
  if (!iso) return "—";
  return new Date(iso).toLocaleString("pt-BR");
}

function TypeBadge({ type }: { type: string }) {
  return <span className="chip">{DOC_TYPE_LABELS[type] || type}</span>;
}

/** Debounce simples para busca */
function useDebouncedValue<T>(value: T, delayMs: number): T {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const timer = window.setTimeout(() => setDebounced(value), delayMs);
    return () => window.clearTimeout(timer);
  }, [value, delayMs]);
  return debounced;
}

export default function AdminChunksPage() {
  const { user: currentUser } = useAuthStore();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const { job, isBusy, startJob, succeedJob, failJob, clearJob } =
    useAdminJob();

  const [stats, setStats] = useState<ChunksDashboardStats | null>(null);
  const [documents, setDocuments] = useState<ChunkDocumentSummary[]>([]);
  const [totalDocs, setTotalDocs] = useState(0);
  const [pages, setPages] = useState(1);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [typeFilter, setTypeFilter] = useState("");
  const debouncedSearch = useDebouncedValue(search.trim(), 300);
  const [loading, setLoading] = useState(true);
  const [dragOver, setDragOver] = useState(false);

  const [selectedDoc, setSelectedDoc] = useState<ChunkDocumentDetail | null>(
    null
  );
  const [docChunks, setDocChunks] = useState<ChunkItem[]>([]);
  const [chunksPage, setChunksPage] = useState(1);
  const [chunksTotal, setChunksTotal] = useState(0);
  const [chunksPages, setChunksPages] = useState(1);
  const [chunkSearch, setChunkSearch] = useState("");
  const [loadingDoc, setLoadingDoc] = useState(false);

  const [viewChunk, setViewChunk] = useState<ChunkItem | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<{
    mode: "document" | "chunk";
    doc: ChunkDocumentSummary | ChunkDocumentDetail;
    chunk?: ChunkItem;
  } | null>(null);
  const [deleting, setDeleting] = useState(false);

  const loadStats = useCallback(async () => {
    const data = await apiService.getChunksStats();
    setStats(data);
  }, []);

  const loadDocuments = useCallback(async () => {
    setLoading(true);
    try {
      const data = await apiService.listChunkDocuments({
        search: debouncedSearch || undefined,
        type: typeFilter || undefined,
        page,
        limit: 15,
      });
      setDocuments(data.documents);
      setTotalDocs(data.total);
      setPages(data.pages);
    } catch (error: unknown) {
      toast.error(
        error instanceof Error ? error.message : "Erro ao carregar documentos"
      );
    } finally {
      setLoading(false);
    }
  }, [debouncedSearch, typeFilter, page]);

  useEffect(() => {
    if (currentUser?.role !== "admin") return;
    loadStats().catch(() => toast.error("Erro ao carregar métricas"));
    loadDocuments();
  }, [currentUser, loadDocuments, loadStats]);

  useEffect(() => {
    setPage(1);
  }, [debouncedSearch, typeFilter]);

  const typeOptions = useMemo(() => {
    const breakdown = stats?.documents?.type_breakdown || {};
    const fromStats = Object.keys(breakdown);
    const merged = new Set([...ALL_DOC_TYPES, ...fromStats]);
    return Array.from(merged).sort();
  }, [stats]);

  const hasActiveFilters = Boolean(debouncedSearch || typeFilter);

  const clearFilters = () => {
    setSearch("");
    setTypeFilter("");
    setPage(1);
  };

  const refreshAll = async (silent = false) => {
    await Promise.all([loadStats(), loadDocuments()]);
    if (!silent) toast.success("Dados atualizados");
  };

  const handleUploadFiles = async (files: FileList | File[]) => {
    const list = Array.from(files);
    if (!list.length) return;

    startJob(
      "Enviando arquivos…",
      `${list.length} arquivo(s) para a pasta de entrada.`
    );
    let ok = 0;
    for (const file of list) {
      const ext = "." + file.name.split(".").pop()?.toLowerCase();
      if (!SUPPORTED_EXT.includes(ext)) {
        toast.error(`Formato não suportado: ${file.name}`);
        continue;
      }
      try {
        await apiService.uploadChunkDocument(file);
        ok++;
      } catch (error: unknown) {
        toast.error(
          `${file.name}: ${error instanceof Error ? error.message : "falha no upload"}`
        );
      }
    }
    if (ok) {
      await refreshAll(true);
      succeedJob(
        "Upload concluído",
        `${ok} arquivo(s) enviado(s). Processe os documentos em seguida.`
      );
    } else {
      failJob("Upload sem sucesso", "Nenhum arquivo foi aceito.");
    }
  };

  const handleProcessAll = async () => {
    if (
      !confirm(
        "Processar todos os arquivos da pasta de entrada? Documentos existentes serão sobrescritos."
      )
    )
      return;
    startJob(
      "Processando documentos…",
      "Extraindo texto e gerando chunks. Isso pode levar alguns minutos."
    );
    try {
      const result = await apiService.processChunkDocuments();
      await refreshAll(true);
      succeedJob(
        "Processamento concluído",
        `${result.result?.stats?.total_documents ?? "?"} documento(s) processado(s). Indexe os embeddings no painel correspondente.`
      );
    } catch (error: unknown) {
      failJob(
        "Erro no processamento",
        error instanceof Error ? error.message : "Erro inesperado"
      );
    }
  };

  const handleRebuildEmbeddings = async () => {
    if (
      !confirm(
        "Reconstruir todos os embeddings? Pode levar vários minutos dependendo do volume."
      )
    )
      return;
    startJob(
      "Reconstruindo embeddings…",
      "Reindexando toda a coleção no ChromaDB. Aguarde o término."
    );
    try {
      const result = await apiService.rebuildChunkEmbeddings();
      const indexed =
        result.result.successfully_processed ??
        result.result.total_processed ??
        result.result.indexed;
      await loadStats();
      succeedJob(
        "Embeddings reconstruídos",
        indexed != null
          ? `${formatNumber(Number(indexed))} itens processados.`
          : "Coleção atualizada com sucesso."
      );
    } catch (error: unknown) {
      failJob(
        "Erro ao reconstruir embeddings",
        error instanceof Error ? error.message : "Erro inesperado"
      );
    }
  };

  const openDocument = async (docId: string) => {
    setLoadingDoc(true);
    setSelectedDoc(null);
    setDocChunks([]);
    setChunksPage(1);
    setChunkSearch("");
    try {
      const doc = await apiService.getChunkDocument(docId);
      setSelectedDoc(doc);
      await loadDocChunks(docId, 1, "");
    } catch (error: unknown) {
      toast.error(
        error instanceof Error ? error.message : "Erro ao abrir documento"
      );
    } finally {
      setLoadingDoc(false);
    }
  };

  const loadDocChunks = async (
    docId: string,
    p: number,
    q: string
  ) => {
    const data = await apiService.listDocumentChunks(docId, {
      page: p,
      limit: 10,
      search: q,
    });
    setDocChunks(data.chunks);
    setChunksTotal(data.total);
    setChunksPages(data.pages);
    setChunksPage(data.page);
  };

  const handleDeleteDocument = (doc: ChunkDocumentSummary | ChunkDocumentDetail) => {
    setDeleteTarget({ mode: "document", doc });
  };

  const handleDeleteChunk = (
    doc: ChunkDocumentSummary | ChunkDocumentDetail,
    chunk: ChunkItem
  ) => {
    setDeleteTarget({ mode: "chunk", doc, chunk });
  };

  const confirmDeleteFile = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    startJob(
      "Removendo arquivo…",
      `Excluindo “${deleteTarget.doc.filename}”, chunks e embeddings.`
    );
    try {
      const result = await apiService.deleteChunkDocument(
        deleteTarget.doc.doc_id,
        { deleteSource: true }
      );
      const chunks = result.chunks_removed ?? deleteTarget.doc.num_chunks;
      if (selectedDoc?.doc_id === deleteTarget.doc.doc_id) {
        setSelectedDoc(null);
      }
      setDeleteTarget(null);
      await refreshAll(true);
      succeedJob(
        "Arquivo removido",
        `${chunks} chunk(s) e embeddings excluídos.`
      );
    } catch (error: unknown) {
      failJob(
        "Erro ao remover arquivo",
        error instanceof Error ? error.message : "Erro inesperado"
      );
    } finally {
      setDeleting(false);
    }
  };

  const confirmDeleteChunkOnly = async () => {
    if (!deleteTarget?.chunk) return;
    setDeleting(true);
    startJob("Removendo chunk…", "Excluindo o trecho e o embedding associado.");
    try {
      await apiService.deleteDocumentChunk(
        deleteTarget.doc.doc_id,
        deleteTarget.chunk.chunk_id
      );
      const docId = deleteTarget.doc.doc_id;
      setDeleteTarget(null);
      if (selectedDoc?.doc_id === docId) {
        await openDocument(docId);
      }
      await refreshAll(true);
      succeedJob("Chunk removido", "Trecho e embedding excluídos.");
    } catch (error: unknown) {
      failJob(
        "Erro ao remover chunk",
        error instanceof Error ? error.message : "Erro inesperado"
      );
    } finally {
      setDeleting(false);
    }
  };

  const handleReindexDocument = async (docId: string, filename?: string) => {
    startJob(
      "Reindexando documento…",
      filename
        ? `Gerando embeddings de “${filename}”.`
        : "Gerando embeddings deste documento."
    );
    try {
      const result = await apiService.reindexChunkDocument(docId);
      await loadStats();
      succeedJob(
        "Documento reindexado",
        `${formatNumber(result.indexed ?? 0)} embeddings indexados.`
      );
    } catch (error: unknown) {
      failJob(
        "Erro ao reindexar",
        error instanceof Error ? error.message : "Erro inesperado"
      );
    }
  };

  const handleValidateDocument = async (docId: string) => {
    try {
      const result = await apiService.validateChunkDocument(docId);
      if (result.errors?.length) {
        toast.error(`${result.errors.length} erro(s) de validação`);
      } else {
        toast.success(`${result.valid_chunks} chunks válidos`);
      }
    } catch (error: unknown) {
      toast.error(
        error instanceof Error ? error.message : "Erro na validação"
      );
    }
  };

  if (currentUser?.role !== "admin") {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center">
          <AlertCircle size={64} className="mx-auto text-red-500 mb-4" />
          <h2 className="metric-value text-2xl mb-2">
            Acesso Negado
          </h2>
          <p className="text-text-secondary">
            Apenas administradores podem gerenciar chunks.
          </p>
        </div>
      </div>
    );
  }

  const docStats = stats?.documents;
  const embedStats = stats?.embeddings;
  const syncGap = stats?.sync_gap ?? 0;

  return (
    <div className="page-shell max-w-7xl">
      {/* Header */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 mb-6">
        <div className="min-w-0">
          <h1 className="page-title flex items-center gap-2 sm:gap-3">
            <Database className="text-uffs-green shrink-0" size={28} />
            <span className="leading-tight">Gerenciamento de Chunks</span>
          </h1>
          <p className="page-subtitle mt-2 max-w-2xl">
            Pipeline completo: upload de documentos institucionais, chunking,
            validação e sincronização com a base vetorial do RAG.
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
            onClick={handleProcessAll}
            disabled={isBusy}
            className="btn-navy !text-sm !px-3 sm:!px-4"
          >
            <Layers size={18} className={isBusy ? "animate-pulse" : ""} />
            <span className="sm:hidden">Processar</span>
            <span className="hidden sm:inline">Processar documentos</span>
          </button>
          <button
            onClick={handleRebuildEmbeddings}
            disabled={isBusy}
            className="btn-primary !text-sm !px-3 sm:!px-4"
          >
            <Zap size={18} className={isBusy ? "animate-pulse" : ""} />
            <span className="sm:hidden">Embeddings</span>
            <span className="hidden sm:inline">Reconstruir embeddings</span>
          </button>
        </div>
      </div>

      <AdminJobProgress job={job} onDismiss={clearJob} />

      <AdminNav />

      <Link
        to="/admin/embeddings"
        className="mb-6 flex items-center gap-3 rounded-xl p-4 border border-[#00693e]/25 bg-gradient-to-r from-[#00693e]/10 to-transparent hover:from-[#00693e]/16 transition-colors group"
      >
        <div className="rounded-lg p-2.5 bg-[#00693e]/15 text-[#00693e]">
          <Sparkles size={20} />
        </div>
        <div className="flex-1 min-w-0">
          <p className="font-semibold text-text-primary text-sm">
            Próximo passo: indexar embeddings
          </p>
          <p className="text-xs text-text-secondary mt-0.5">
            Depois de processar chunks, sincronize a vetorização no painel de
            embeddings para o chat usar o conteúdo novo.
          </p>
        </div>
        <ArrowRight
          size={18}
          className="text-text-muted group-hover:text-[#00693e] transition-colors shrink-0"
        />
      </Link>

      {/* Sync alert */}
      {syncGap > 0 && (
        <div className="mb-6 alert-warning">
          <ShieldAlert className="shrink-0 mt-0.5" size={20} />
          <div>
            <p className="font-semibold">Dessincronização detectada</p>
            <p className="text-sm mt-1 opacity-95">
              Existem {formatNumber(syncGap)} chunks processados ainda não
              refletidos nos embeddings. Execute &quot;Reconstruir embeddings&quot;
              ou reindexe documentos individualmente.
            </p>
          </div>
        </div>
      )}

      {/* Metrics */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        {[
          {
            label: "Documentos indexados",
            value: docStats?.documents_indexed ?? 0,
            icon: FileText,
            accent: "border-l-[#00693e]",
          },
          {
            label: "Total de chunks",
            value: docStats?.total_chunks ?? 0,
            icon: Layers,
            accent: "border-l-[#0ea5e9]",
          },
          {
            label: "Embeddings (ChromaDB)",
            value: embedStats?.total_documents ?? 0,
            icon: Database,
            accent: "border-l-[#a855f7]",
          },
          {
            label: "Média tokens/chunk",
            value: docStats?.avg_tokens_per_chunk ?? 0,
            icon: BarChart3,
            accent: "border-l-[#d97706]",
          },
        ].map((card) => (
          <div
            key={card.label}
            className={clsx("card-surface p-5 border-l-4", card.accent)}
          >
            <div className="flex items-center justify-between mb-3">
              <card.icon size={20} className="text-text-muted" />
            </div>
            <p className="metric-value text-2xl">
              {typeof card.value === "number" && card.value % 1 !== 0
                ? card.value.toFixed(1)
                : formatNumber(card.value as number)}
            </p>
            <p className="metric-label mt-1">{card.label}</p>
          </div>
        ))}
      </div>

      {/* Secondary metrics + type breakdown */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 mb-8">
        <div className="lg:col-span-2 card-surface p-5">
          <h3 className="section-title mb-4 flex items-center gap-2">
            <BarChart3 size={18} className="text-uffs-green" />
            Distribuição por tipo
          </h3>
          {docStats?.type_breakdown &&
          Object.keys(docStats.type_breakdown).length ? (
            <div className="space-y-3">
              {Object.entries(docStats.type_breakdown)
                .sort((a, b) => b[1] - a[1])
                .map(([type, count]) => {
                  const max = Math.max(
                    ...Object.values(docStats.type_breakdown)
                  );
                  const pct = max ? (count / max) * 100 : 0;
                  return (
                    <div key={type}>
                      <div className="flex justify-between text-sm mb-1.5">
                        <TypeBadge type={type} />
                        <span className="font-semibold text-text-secondary">
                          {count} docs
                        </span>
                      </div>
                      <div className="h-2.5 rounded-full overflow-hidden bg-surface-muted">
                        <div
                          className="h-full rounded-full transition-all bg-[#00693e]"
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
            </div>
          ) : (
            <p className="metric-hint">Nenhum documento processado.</p>
          )}
        </div>

        <div className="card-surface p-5 space-y-4">
          <h3 className="section-title flex items-center gap-2">
            <HardDrive size={18} className="text-uffs-green" />
            Detalhes do pipeline
          </h3>
          <dl className="space-y-3 text-sm">
            <div className="flex justify-between gap-3">
              <dt className="text-text-muted font-medium">Arquivos pendentes</dt>
              <dd className="font-bold text-text-primary">
                {docStats?.input_files_pending ?? 0}
              </dd>
            </div>
            <div className="flex justify-between gap-3">
              <dt className="text-text-muted font-medium">Caracteres totais</dt>
              <dd className="font-bold text-text-primary">
                {formatNumber(docStats?.total_characters ?? 0)}
              </dd>
            </div>
            <div className="flex justify-between gap-3">
              <dt className="text-text-muted font-medium">Max tokens/chunk</dt>
              <dd className="font-bold text-text-primary">
                {docStats?.chunking?.max_tokens ?? 400}
              </dd>
            </div>
            <div className="flex justify-between gap-3">
              <dt className="text-text-muted font-medium">Overlap</dt>
              <dd className="font-bold text-text-primary">
                {docStats?.chunking?.overlap ?? 80}
              </dd>
            </div>
            <div className="flex justify-between items-center gap-3 pt-2 border-t border-border">
              <dt className="text-text-muted font-medium flex items-center gap-1">
                <Clock size={14} /> Último processamento
              </dt>
              <dd className="font-semibold text-xs text-text-secondary text-right">
                {formatDate(docStats?.last_processed_at)}
              </dd>
            </div>
            {embedStats?.embedding_model && (
              <div className="flex justify-between gap-3">
                <dt className="text-text-muted font-medium">Modelo embedding</dt>
                <dd
                  className="font-semibold text-xs text-text-primary truncate max-w-[140px]"
                  title={embedStats.embedding_model}
                >
                  {embedStats.embedding_model.split("/").pop()}
                </dd>
              </div>
            )}
          </dl>
        </div>
      </div>

      {/* Upload zone */}
      <div
        className={clsx(
          "mb-8 rounded-xl border-2 border-dashed p-8 text-center transition-colors",
          isBusy ? "cursor-not-allowed opacity-70" : "cursor-pointer",
          dragOver
            ? "border-[#00693e] bg-[#00693e]/10"
            : "border-border-strong hover:border-[#00693e]/60 card-surface"
        )}
        onDragOver={(e) => {
          e.preventDefault();
          if (!isBusy) setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOver(false);
          if (!isBusy) handleUploadFiles(e.dataTransfer.files);
        }}
        onClick={() => {
          if (!isBusy) fileInputRef.current?.click();
        }}
      >
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept={SUPPORTED_EXT.join(",")}
          className="hidden"
          onChange={(e) => {
            if (e.target.files) handleUploadFiles(e.target.files);
            e.target.value = "";
          }}
        />
        <Upload
          size={40}
          className={clsx(
            "mx-auto mb-3",
            isBusy ? "text-uffs-green animate-bounce" : "text-text-muted"
          )}
        />
        <p className="font-semibold text-text-primary text-lg">
          {isBusy && job?.title.toLowerCase().includes("enviando")
            ? "Enviando arquivos..."
            : "Arraste documentos ou clique para enviar"}
        </p>
        <p className="metric-hint mt-2">
          PDF, DOCX, PPTX, TXT, MD, CSV, LOG — após o upload, clique em
          &quot;Processar documentos&quot;
        </p>
      </div>

      {/* Search & filters */}
      <div className="card-surface p-4 mb-4">
        <div className="flex flex-col lg:flex-row gap-3">
          <div className="relative flex-1 min-w-0">
            <Search
              size={18}
              className="absolute left-3 top-1/2 -translate-y-1/2 text-text-muted pointer-events-none"
            />
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Buscar por nome do arquivo, caminho ou ID..."
              className="input-field w-full pl-10 pr-10 py-2.5"
              aria-label="Buscar documentos"
            />
            {search && (
              <button
                type="button"
                onClick={() => setSearch("")}
                className="absolute right-2 top-1/2 -translate-y-1/2 p-1 rounded hover:bg-surface-muted text-text-muted"
                title="Limpar busca"
              >
                <X size={16} />
              </button>
            )}
          </div>

          <select
            value={typeFilter}
            onChange={(e) => setTypeFilter(e.target.value)}
            className="input-field w-full lg:w-52 px-4 py-2.5 shrink-0"
            aria-label="Filtrar por tipo"
          >
            <option value="">Todos os tipos</option>
            {typeOptions.map((t) => (
              <option key={t} value={t}>
                {DOC_TYPE_LABELS[t] || t.toUpperCase()}
                {stats?.documents?.type_breakdown?.[t]
                  ? ` (${stats.documents.type_breakdown[t]})`
                  : ""}
              </option>
            ))}
          </select>

          {hasActiveFilters && (
            <button
              type="button"
              onClick={clearFilters}
              className="btn-secondary shrink-0 whitespace-nowrap"
            >
              Limpar filtros
            </button>
          )}
        </div>

        <div className="mt-3 flex flex-wrap items-center gap-2 text-sm text-text-muted">
          {loading ? (
            <span className="inline-flex items-center gap-2">
              <RefreshCw size={14} className="animate-spin" />
              Filtrando...
            </span>
          ) : (
            <span>
              {hasActiveFilters
                ? `${formatNumber(totalDocs)} resultado${totalDocs === 1 ? "" : "s"}`
                : `${formatNumber(totalDocs)} documento${totalDocs === 1 ? "" : "s"} no total`}
              {debouncedSearch ? (
                <>
                  {" "}
                  para &quot;
                  <strong className="text-text-primary">{debouncedSearch}</strong>
                  &quot;
                </>
              ) : null}
              {typeFilter ? (
                <>
                  {" "}
                  · tipo{" "}
                  <strong className="text-text-primary">
                    {DOC_TYPE_LABELS[typeFilter] || typeFilter}
                  </strong>
                </>
              ) : null}
            </span>
          )}
        </div>
      </div>

      {/* Documents table */}
      <div className="card-surface overflow-hidden">
        {loading ? (
          <div className="py-16 text-center">
            <RefreshCw
              size={40}
              className="mx-auto text-uffs-green animate-spin mb-3"
            />
            <p className="text-text-muted">Carregando documentos...</p>
          </div>
        ) : documents.length === 0 ? (
          <div className="py-16 text-center">
            <FileText size={48} className="mx-auto text-text-caption mb-3" />
            <p className="text-text-muted">Nenhum documento encontrado</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-surface-muted">
                <tr>
                  <th className="px-4 py-3 text-left table-head">
                    Documento
                  </th>
                  <th className="px-4 py-3 text-left table-head">
                    Tipo
                  </th>
                  <th className="px-4 py-3 text-left table-head">
                    Chunks
                  </th>
                  <th className="px-4 py-3 text-left table-head hidden lg:table-cell">
                    Origem
                  </th>
                  <th className="px-4 py-3 text-right table-head">
                    Ações
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y" style={{ borderColor: "var(--border)" }}>
                {documents.map((doc) => (
                  <tr
                    key={doc.doc_id}
                    className="hover:bg-surface-muted/80 transition-colors"
                  >
                    <td className="px-4 py-3">
                      <p className="font-semibold text-sm text-text-primary truncate max-w-xs lg:max-w-md" title={doc.filename}>
                        {doc.filename}
                      </p>
                      <p className="text-meta font-mono truncate max-w-xs">
                        {doc.doc_id}
                      </p>
                    </td>
                    <td className="px-4 py-3">
                      <TypeBadge type={doc.type} />
                    </td>
                    <td className="px-4 py-3 text-sm font-bold text-text-primary">
                      {doc.num_chunks}
                    </td>
                    <td className="px-4 py-3 text-meta hidden lg:table-cell max-w-xs truncate" title={doc.source_path}>
                      {doc.source_path}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center justify-end gap-1">
                        <button
                          onClick={() => openDocument(doc.doc_id)}
                          className="p-2 rounded-lg hover:bg-uffs-green/10 text-uffs-green"
                          title="Ver chunks"
                        >
                          <Eye size={16} />
                        </button>
                        <button
                          onClick={() =>
                            handleReindexDocument(doc.doc_id, doc.filename)
                          }
                          disabled={isBusy}
                          className="p-2 rounded-lg hover:bg-blue-50 text-blue-600 disabled:opacity-40"
                          title="Reindexar embeddings"
                        >
                          <Zap size={16} />
                        </button>
                        <button
                          onClick={() => handleValidateDocument(doc.doc_id)}
                          className="p-2 rounded-lg hover:bg-emerald-50 text-emerald-600"
                          title="Validar schema"
                        >
                          <CheckCircle2 size={16} />
                        </button>
                        <button
                          onClick={() => handleDeleteDocument(doc)}
                          className="p-2 rounded-lg hover:bg-red-50 dark:hover:bg-red-950/40 text-red-600"
                          title="Apagar arquivo (todos os chunks)"
                        >
                          <Trash2 size={16} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination */}
        {pages > 1 && (
          <div className="flex items-center justify-between px-4 py-3 border-t border-slate-300">
            <p className="metric-hint">
              {formatNumber(totalDocs)} documentos · página {page} de {pages}
            </p>
            <div className="flex gap-2">
              <button
                disabled={page <= 1}
                onClick={() => setPage((p) => p - 1)}
                className="p-2 rounded-lg border disabled:opacity-40 hover:bg-slate-100"
              >
                <ChevronLeft size={18} />
              </button>
              <button
                disabled={page >= pages}
                onClick={() => setPage((p) => p + 1)}
                className="p-2 rounded-lg border disabled:opacity-40 hover:bg-slate-100"
              >
                <ChevronRight size={18} />
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Document detail panel */}
      {selectedDoc && (
        <div className="fixed inset-0 z-50 flex items-end sm:items-center justify-center p-0 sm:p-4 bg-black/50">
          <div className="card-surface rounded-t-2xl sm:rounded-2xl shadow-2xl w-full max-w-4xl max-h-[min(92dvh,90vh)] flex flex-col">
            <div className="flex items-start justify-between gap-2 p-4 sm:p-5 border-b border-slate-300">
              <div className="min-w-0 pr-2">
                <h2 className="text-base sm:text-lg font-bold text-text-primary truncate">
                  {selectedDoc.filename}
                </h2>
                <p className="text-meta font-mono mt-1 truncate">
                  {selectedDoc.doc_id}
                </p>
                <div className="flex flex-wrap gap-2 mt-2">
                  <TypeBadge type={selectedDoc.type} />
                  <span className="chip">
                    {selectedDoc.num_chunks} chunks
                  </span>
                </div>
              </div>
              <div className="flex items-start gap-1.5 sm:gap-2 shrink-0">
                <button
                  onClick={() =>
                    selectedDoc && handleDeleteDocument(selectedDoc)
                  }
                  className="inline-flex items-center gap-1.5 text-xs font-semibold px-2.5 sm:px-3 py-2 rounded-lg bg-red-50 dark:bg-red-950/40 text-red-700 dark:text-red-300 hover:bg-red-100 border border-red-200 dark:border-red-800 touch-manipulation"
                  title="Apagar arquivo completo"
                >
                  <FileX size={14} />
                  <span className="hidden xs:inline">Apagar</span>
                </button>
                <button
                  onClick={() => setSelectedDoc(null)}
                  className="p-2 rounded-lg hover:bg-surface-muted touch-manipulation"
                  aria-label="Fechar"
                >
                  <X size={20} />
                </button>
              </div>
            </div>

            <div className="p-4 border-b border-slate-300">
              <div className="relative">
                <Search
                  size={16}
                  className="absolute left-3 top-1/2 -translate-y-1/2 text-text-muted"
                />
                <input
                  type="text"
                  value={chunkSearch}
                  onChange={(e) => setChunkSearch(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && selectedDoc) {
                      loadDocChunks(selectedDoc.doc_id, 1, chunkSearch);
                    }
                  }}
                  placeholder="Buscar no texto dos chunks..."
                  className="input-field w-full pl-9 pr-4 py-2 text-sm"
                />
              </div>
            </div>

            <div className="flex-1 overflow-y-auto p-4 space-y-3">
              {loadingDoc ? (
                <div className="py-12 text-center">
                  <RefreshCw className="mx-auto animate-spin text-uffs-green" />
                </div>
              ) : docChunks.length === 0 ? (
                <p className="text-center text-text-muted py-8">
                  Nenhum chunk encontrado
                </p>
              ) : (
                docChunks.map((chunk) => (
                  <div
                    key={chunk.chunk_id}
                    className="rounded-xl border border-slate-300 border-slate-400 p-4 hover:border-uffs-green/40 transition-colors"
                  >
                    <div className="flex items-center justify-between mb-2">
                      <div className="flex items-center gap-2">
                        <span className="chip font-mono">
                          #{chunk.chunk_index ?? "?"}
                        </span>
                        <span className="text-meta">
                          {chunk.token_count ?? "?"} tokens
                        </span>
                      </div>
                      <div className="flex gap-1">
                        <button
                          onClick={() => setViewChunk(chunk)}
                          className="text-xs px-2 py-1 rounded bg-uffs-green/10 text-uffs-green hover:bg-uffs-green/20"
                        >
                          Ver completo
                        </button>
                        <button
                          onClick={() =>
                            selectedDoc &&
                            handleDeleteChunk(selectedDoc, chunk)
                          }
                          className="p-1 rounded hover:bg-red-50 dark:hover:bg-red-950/40 text-red-500"
                          title="Apagar chunk ou arquivo"
                        >
                          <Trash2 size={14} />
                        </button>
                      </div>
                    </div>
                    <p className="text-sm text-text-secondary line-clamp-4 whitespace-pre-wrap">
                      {chunk.text}
                    </p>
                  </div>
                ))
              )}
            </div>

            {chunksPages > 1 && (
              <div className="flex items-center justify-between p-4 border-t border-slate-300">
                <span className="metric-hint">
                  {chunksTotal} chunks
                </span>
                <div className="flex gap-2">
                  <button
                    disabled={chunksPage <= 1}
                    onClick={() =>
                      selectedDoc &&
                      loadDocChunks(
                        selectedDoc.doc_id,
                        chunksPage - 1,
                        chunkSearch
                      )
                    }
                    className="p-2 rounded border disabled:opacity-40"
                  >
                    <ChevronLeft size={16} />
                  </button>
                  <span className="text-sm self-center">
                    {chunksPage}/{chunksPages}
                  </span>
                  <button
                    disabled={chunksPage >= chunksPages}
                    onClick={() =>
                      selectedDoc &&
                      loadDocChunks(
                        selectedDoc.doc_id,
                        chunksPage + 1,
                        chunkSearch
                      )
                    }
                    className="p-2 rounded border disabled:opacity-40"
                  >
                    <ChevronRight size={16} />
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Full chunk viewer */}
      {viewChunk && (
        <div className="fixed inset-0 z-[60] flex items-end sm:items-center justify-center p-0 sm:p-4 bg-black/60">
          <div className="card-surface rounded-t-2xl sm:rounded-2xl shadow-2xl w-full max-w-3xl max-h-[min(92dvh,85vh)] flex flex-col">
            <div className="flex items-center justify-between gap-2 p-4 border-b border-border">
              <div className="min-w-0">
                <h3 className="font-semibold text-text-primary truncate">
                  Chunk {viewChunk.chunk_id}
                </h3>
                <p className="text-meta">
                  Índice {viewChunk.chunk_index} · {viewChunk.token_count} tokens
                </p>
              </div>
              <button
                onClick={() => setViewChunk(null)}
                className="p-2 rounded-lg hover:bg-surface-muted touch-manipulation shrink-0"
                aria-label="Fechar"
              >
                <X size={20} />
              </button>
            </div>
            <div className="flex-1 overflow-y-auto p-4 sm:p-5 pb-[max(1.25rem,env(safe-area-inset-bottom))]">
              <pre className="text-sm whitespace-pre-wrap font-sans text-text-primary leading-relaxed">
                {viewChunk.text}
              </pre>
              {viewChunk.metadata && (
                <details className="mt-6">
                  <summary className="text-sm font-medium text-text-muted cursor-pointer">
                    Metadados
                  </summary>
                  <pre className="mt-2 text-xs bg-surface-muted text-text-secondary p-3 rounded-lg overflow-x-auto border border-border">
                    {JSON.stringify(viewChunk.metadata, null, 2)}
                  </pre>
                </details>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Modal de exclusão: chunk vs arquivo completo */}
      {deleteTarget && (
        <div className="fixed inset-0 z-[70] flex items-center justify-center p-4 bg-black/60">
          <div className="card-surface rounded-2xl shadow-2xl w-full max-w-lg p-6">
            <div className="flex items-start justify-between gap-3 mb-4">
              <div>
                <h3 className="text-lg font-bold text-text-primary">
                  {deleteTarget.mode === "chunk"
                    ? "Como deseja apagar?"
                    : "Apagar arquivo"}
                </h3>
                <p className="text-sm text-text-secondary mt-1">
                  <span className="font-semibold">{deleteTarget.doc.filename}</span>
                  {deleteTarget.mode === "chunk" && deleteTarget.chunk && (
                    <>
                      {" "}
                      · chunk #{deleteTarget.chunk.chunk_index ?? "?"}
                    </>
                  )}
                </p>
              </div>
              <button
                onClick={() => !deleting && setDeleteTarget(null)}
                className="p-2 rounded-lg hover:bg-surface-muted"
                disabled={deleting}
              >
                <X size={18} />
              </button>
            </div>

            <div className="space-y-3">
              {deleteTarget.mode === "chunk" && (
                <button
                  type="button"
                  disabled={deleting}
                  onClick={confirmDeleteChunkOnly}
                  className="w-full text-left p-4 rounded-xl border border-border hover:border-[#00693e]/50 hover:bg-surface-muted transition-colors disabled:opacity-50"
                >
                  <div className="flex items-start gap-3">
                    <Scissors className="text-text-muted mt-0.5 shrink-0" size={20} />
                    <div>
                      <p className="font-semibold text-text-primary">
                        Apagar só este chunk
                      </p>
                      <p className="text-sm text-text-muted mt-1">
                        Remove apenas este fragmento. O arquivo continua com os
                        demais chunks.
                      </p>
                    </div>
                  </div>
                </button>
              )}

              <button
                type="button"
                disabled={deleting}
                onClick={confirmDeleteFile}
                className="w-full text-left p-4 rounded-xl border border-red-300 dark:border-red-800 bg-red-50/80 dark:bg-red-950/30 hover:bg-red-100 dark:hover:bg-red-950/50 transition-colors disabled:opacity-50"
              >
                <div className="flex items-start gap-3">
                  <FileX className="text-red-600 dark:text-red-400 mt-0.5 shrink-0" size={20} />
                  <div>
                    <p className="font-semibold text-red-800 dark:text-red-200">
                      Apagar arquivo completo
                    </p>
                    <p className="text-sm text-red-700/90 dark:text-red-300 mt-1">
                      Remove todos os{" "}
                      <strong>{deleteTarget.doc.num_chunks}</strong> chunks
                      deste arquivo, os embeddings no ChromaDB e o arquivo
                      original de entrada.
                    </p>
                  </div>
                </div>
              </button>
            </div>

            <div className="mt-5 flex justify-end">
              <button
                type="button"
                disabled={deleting}
                onClick={() => setDeleteTarget(null)}
                className="btn-secondary"
              >
                Cancelar
              </button>
            </div>

            {deleting && (
              <p className="mt-3 text-sm text-text-muted flex items-center gap-2">
                <RefreshCw size={14} className="animate-spin" />
                Removendo...
              </p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
