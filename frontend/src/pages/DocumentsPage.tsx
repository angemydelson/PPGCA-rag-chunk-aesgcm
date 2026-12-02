import { useState } from "react";
import { Search, BookOpen, FileText, ScrollText, Loader2 } from "lucide-react";
import { apiService } from "../services/api";
import type { SearchResult } from "../types";
import toast from "react-hot-toast";
import clsx from "clsx";
import { getApiErrorMessage } from "../utils/apiError";
import ContextChunksSelect from "../components/ContextChunksSelect";
import { useChatStore } from "../stores/chatStore";

const DOC_EXAMPLES = [
  "Afastamento para colaboração técnica",
  "Manual de Chefias",
  "Regulamento da Graduação",
  "Manual do SIPAC",
  "Manual do SIGAA",
  "Calendário Acadêmico",
  "Resoluções CONSUNI",
  "Editais",
];

export default function DocumentsPage() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchResult[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [searched, setSearched] = useState(false);
  const [lastQuery, setLastQuery] = useState("");
  const contextChunks = useChatStore((s) => s.contextChunks);

  const runSearch = async (raw: string) => {
    const q = raw.trim();
    if (!q) return;

    setIsLoading(true);
    setSearched(true);
    setLastQuery(q);
    try {
      const response = await apiService.searchDocuments({
        query: q,
        top_k: contextChunks,
      });
      setResults(response.results || []);
      if (!(response.results || []).length) {
        toast("Nenhum trecho encontrado para essa busca");
      }
    } catch (error: unknown) {
      setResults([]);
      toast.error(getApiErrorMessage(error, "Erro ao buscar documentos"));
    } finally {
      setIsLoading(false);
    }
  };

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    await runSearch(query);
  };

  const handleExample = async (example: string) => {
    setQuery(example);
    await runSearch(example);
  };

  return (
    <div className="page-shell max-w-6xl">
      <div className="mb-6 sm:mb-8">
        <h1 className="page-title mb-2 flex items-center gap-3">
          <BookOpen className="text-uffs-green shrink-0" />
          Documentos Institucionais
        </h1>
        <p className="page-subtitle">
          Pesquise regulamentos, resoluções, editais, manuais e procedimentos da
          UFFS na base vetorial indexada.
        </p>
      </div>

      <form onSubmit={handleSearch} className="mb-6">
        <div className="flex flex-col sm:flex-row gap-3 mb-3">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Buscar em documentos institucionais da UFFS..."
            className="input-field flex-1 !py-3"
            disabled={isLoading}
          />
          <button
            type="submit"
            disabled={isLoading || !query.trim()}
            className="btn-primary !px-6 !py-3 shrink-0"
          >
            {isLoading ? (
              <Loader2 size={20} className="animate-spin" />
            ) : (
              <Search size={20} />
            )}
            {isLoading ? "Buscando..." : "Buscar"}
          </button>
        </div>
        <ContextChunksSelect
          id="docs-context-chunks"
          className="sm:max-w-xs"
          hint="Quantidade de trechos retornados na busca (5 a 15)."
        />
      </form>

      <div className="mb-8 flex flex-wrap gap-2">
        {DOC_EXAMPLES.map((example) => (
          <button
            key={example}
            type="button"
            onClick={() => handleExample(example)}
            disabled={isLoading}
            className={clsx(
              "chip !rounded-full hover:bg-[#00693e]/15 hover:text-[#00693e] dark:hover:text-uffs-green transition-colors",
              "disabled:opacity-50"
            )}
          >
            <ScrollText size={12} />
            {example}
          </button>
        ))}
      </div>

      {isLoading && (
        <div className="card-surface p-8 text-center text-text-secondary">
          <Loader2
            size={28}
            className="animate-spin mx-auto mb-3 text-uffs-green"
          />
          Buscando trechos relevantes…
        </div>
      )}

      {!isLoading && searched && results.length === 0 && (
        <div className="card-surface p-6 text-text-secondary text-sm">
          Nenhum resultado para &quot;{lastQuery}&quot;. Tente outros termos ou
          confira se os embeddings estão indexados no painel admin.
        </div>
      )}

      {!isLoading && results.length > 0 && (
        <div className="space-y-4">
          <h2 className="text-xl font-semibold text-text-primary">
            {results.length} resultado{results.length !== 1 ? "s" : ""} para
            &quot;{lastQuery}&quot;
          </h2>
          {results.map((result, idx) => (
            <div key={`${result.chunk_id || idx}`} className="card-surface p-5">
              <h3 className="font-semibold text-lg text-text-primary mb-2 flex items-start gap-2">
                <FileText
                  size={18}
                  className="text-uffs-green shrink-0 mt-1"
                />
                <span className="break-words">
                  {result.filename || "Documento"}
                </span>
              </h3>
              <p className="text-text-secondary mb-3 whitespace-pre-wrap leading-relaxed">
                {result.text}
              </p>
              <div className="flex flex-wrap gap-3 text-xs text-text-muted">
                {result.doc_id && <span>ID: {result.doc_id}</span>}
                {result.chunk_id && <span>Chunk: {result.chunk_id}</span>}
                {typeof result.similarity === "number" && (
                  <span>
                    Relevância: {(result.similarity * 100).toFixed(0)}%
                  </span>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
