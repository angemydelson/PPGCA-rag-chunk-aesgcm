export interface Message {
  role: "user" | "assistant";
  content: string;
  timestamp: string;
  sources?: Source[];
  isError?: boolean;
  processing_time_seconds?: number;
}

export interface Source {
  chunk_id: string;
  doc_id: string;
  filename: string;
  text: string;
  score?: number;
}

export interface Session {
  session_id: string;
  user_id?: string;
  title?: string;
  messages: Message[];
  created_at: string;
  updated_at: string;
  metadata?: Record<string, any>;
}

export interface ChatRequest {
  message: string;
  session_id?: string;
  context_chunks?: number;
  save_session?: boolean; // Novo: controla se salva sessão (modo anônimo vs autenticado)
}

export interface ChatResponse {
  message: string;
  answer: string;
  sources: Source[];
  session_id: string;
  processing_time_seconds: number;
  timestamp: string;
}

export interface SearchRequest {
  query: string;
  top_k?: number;
  filters?: Record<string, any>;
}

export interface SearchResult {
  chunk_id: string;
  doc_id: string;
  filename: string;
  text: string;
  metadata: Record<string, any>;
  similarity?: number;
}

export interface SearchResponse {
  query: string;
  results: SearchResult[];
  total_results: number;
  processing_time_seconds: number;
  timestamp: string;
}

export interface HealthStatus {
  overall: string;
  status?: string; // Backward compatibility
  timestamp: string;
  rag_service?: string;
  session_service?: string;
  rag_details?: {
    status: string;
    components: {
      embeddings?: {
        status: string;
        documents: number;
      };
      gemini?: {
        status: string;
        connected: boolean;
        model: string;
      };
      sessions?: {
        status: string;
        enabled: boolean;
      };
    };
  };
  session_details?: {
    status: string;
    connected: boolean;
    database: string;
    collection: string;
    total_sessions: number;
  };
}

export interface Stats {
  embeddings?: {
    total_documents: number;
    total_chunks: number;
    embedding_model: string;
    embedding_dimensions: number;
  };
  rag?: {
    status: string;
    model: string;
  };
  sessions?: {
    total_sessions: number;
    active_sessions_today: number;
  };
  timestamp: string;
}

export interface ChunkDocumentSummary {
  doc_id: string;
  filename: string;
  source_path: string;
  sha256?: string;
  type: string;
  num_chunks: number;
  chunks_file?: string;
  manifest_file?: string;
}

export interface ChunkDocumentDetail extends ChunkDocumentSummary {
  manifest?: Record<string, unknown>;
  chunks_preview?: Array<{
    chunk_id: string;
    chunk_index?: number;
    token_count?: number;
    text_preview?: string;
  }>;
}

export interface ChunkItem {
  chunk_id: string;
  chunk_index?: number;
  token_count?: number;
  text: string;
  metadata?: Record<string, unknown>;
}

export interface ChunkDocumentStats {
  documents_indexed: number;
  total_chunks: number;
  jsonl_files: number;
  input_files_pending: number;
  avg_tokens_per_chunk: number;
  total_characters: number;
  type_breakdown: Record<string, number>;
  last_processed_at?: string;
  chunking?: {
    max_tokens: number;
    overlap: number;
    min_chunk_chars: number;
  };
}

export interface ChunksDashboardStats {
  documents: ChunkDocumentStats;
  embeddings: {
    collection_name?: string;
    total_documents?: number;
    embedding_model?: string;
    persist_directory?: string;
  };
  sync_gap: number;
  coverage_percent?: number;
  pipeline?: {
    chunks_ready: boolean;
    embeddings_ready: boolean;
    rag_ready: boolean;
  };
}

export type EmbeddingSyncStatus = "synced" | "pending" | "partial";

export interface EmbeddingSyncDocument extends ChunkDocumentSummary {
  embeddings_count: number;
  sync_status: EmbeddingSyncStatus;
  gap: number;
}

export interface EmbeddingsDashboardStats extends ChunksDashboardStats {
  status_breakdown: {
    synced: number;
    pending: number;
    partial: number;
    orphans: number;
  };
  orphan_doc_ids: string[];
  indexed_documents: number;
  model: {
    name?: string;
    collection?: string;
    persist_directory?: string;
  };
}

export interface PaginatedEmbeddingSync {
  documents: EmbeddingSyncDocument[];
  total: number;
  page: number;
  limit: number;
  pages: number;
  timestamp?: string;
}

export interface EmbeddingSearchHit {
  chunk_id?: string;
  doc_id?: string;
  filename?: string;
  text?: string;
  token_count?: number;
}

export interface EmbeddingSearchResult {
  query: string;
  k: number;
  total_results: number;
  results: EmbeddingSearchHit[];
}

export interface EmbeddingIndexPendingResult {
  message?: string;
  documents_targeted: number;
  documents_indexed: number;
  chunks_indexed: number;
  errors: Array<{ doc_id?: string; error: string }>;
}

export interface PaginatedDocuments {
  documents: ChunkDocumentSummary[];
  total: number;
  page: number;
  limit: number;
  pages: number;
  timestamp?: string;
}

export interface PaginatedChunks {
  doc_id: string;
  chunks: ChunkItem[];
  total: number;
  page: number;
  limit: number;
  pages: number;
}

export interface ChunkProcessResult {
  generated_at?: string;
  stats?: {
    total_documents: number;
    total_chunks: number;
    failed_documents: number;
  };
  documents?: unknown[];
  errors?: unknown[];
}

export interface EmbeddingRebuildResult {
  total_chunks?: number;
  total_documents?: number;
  successfully_processed?: number;
  total_processed?: number;
  indexed?: number;
  failed_count?: number;
  processing_time_seconds?: number;
}
