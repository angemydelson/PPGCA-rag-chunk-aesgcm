import axios from "axios";
import { getApiErrorMessage } from "../utils/apiError";
import type {
  ChatRequest,
  ChatResponse,
  SearchRequest,
  SearchResponse,
  Session,
  HealthStatus,
  Stats,
  ChunksDashboardStats,
  PaginatedDocuments,
  PaginatedChunks,
  ChunkDocumentDetail,
  ChunkProcessResult,
  EmbeddingRebuildResult,
  EmbeddingsDashboardStats,
  PaginatedEmbeddingSync,
  EmbeddingSearchResult,
  EmbeddingIndexPendingResult,
  EmbeddingSyncStatus,
} from "../types";

// Usa o proxy do Vite quando em desenvolvimento
const API_BASE_URL = "/api";

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
});

// Interceptor para adicionar token JWT às requisições
api.interceptors.request.use((config) => {
  const authStorage = localStorage.getItem("auth-storage");
  if (authStorage) {
    try {
      const { state } = JSON.parse(authStorage);
      if (state?.user?.token) {
        config.headers.Authorization = `Bearer ${state.user.token}`;
      }
    } catch (e) {
      // Ignora erro de parse
    }
  }
  return config;
});

api.interceptors.response.use(
  (response) => {
    const data = response.data as { success?: boolean; error?: string } | undefined;
    if (data?.success === false && data.error) {
      return Promise.reject(
        Object.assign(new Error(data.error), { response })
      );
    }
    return response;
  },
  (error) => {
    const message = getApiErrorMessage(error, "");
    if (message) {
      error.message = message;
    }
    return Promise.reject(error);
  }
);

export const apiService = {
  // Auth
  async login(
    username: string,
    password: string
  ): Promise<{
    user_id: string;
    username: string;
    email: string;
    token: string;
    role: "user" | "admin";
  }> {
    const { data } = await api.post("/auth/login", { username, password });
    return data;
  },

  async register(
    username: string,
    email: string,
    password: string
  ): Promise<{
    user_id: string;
    username: string;
    email: string;
    token: string;
    role: "user" | "admin";
  }> {
    const { data } = await api.post("/auth/register", {
      username,
      email,
      password,
    });
    return data;
  },

  // Health Check
  async getHealth(): Promise<HealthStatus> {
    const { data } = await api.get("/health");
    return data;
  },

  // Stats (Admin only)
  async getStats(): Promise<Stats> {
    const { data } = await api.get("/admin/stats");
    return data;
  },

  // Chat
  async sendMessage(request: ChatRequest): Promise<ChatResponse> {
    const { data } = await api.post("/chat", request);
    return data;
  },

  // Sessions
  async createSession(title?: string): Promise<{ session_id: string }> {
    const { data } = await api.post("/sessions/create", { title });
    return data;
  },

  async getSessions(): Promise<{ sessions: Session[] }> {
    const { data } = await api.get("/sessions");
    return data;
  },

  async getSession(sessionId: string): Promise<Session> {
    const { data } = await api.get(`/sessions/${sessionId}`);
    return data;
  },

  async deleteSession(sessionId: string): Promise<void> {
    await api.delete(`/sessions/${sessionId}`);
  },

  // Search
  async searchDocuments(request: SearchRequest): Promise<SearchResponse> {
    const { data } = await api.post("/search", request);
    return data;
  },

  // Admin - User Management
  async getAllUsers(): Promise<{
    users: Array<{
      user_id: string;
      username: string;
      email: string;
      role: "user" | "admin";
      created_at: string;
      is_active: boolean;
    }>;
    total: number;
    timestamp: string;
  }> {
    const { data } = await api.get("/admin/users");
    return data;
  },

  async createUser(userData: {
    username: string;
    email: string;
    password: string;
    role: "user" | "admin";
  }): Promise<void> {
    await api.post("/admin/users", userData);
  },

  async deleteUser(userId: string): Promise<void> {
    await api.delete(`/admin/users/${userId}`);
  },

  async updateUserRole(userId: string, role: "user" | "admin"): Promise<void> {
    await api.patch(`/admin/users/${userId}/role`, { role });
  },

  // Admin - Chunk Management
  async getChunksStats(): Promise<ChunksDashboardStats> {
    const { data } = await api.get("/admin/chunks/stats");
    return data;
  },

  async listChunkDocuments(params?: {
    search?: string;
    type?: string;
    page?: number;
    limit?: number;
  }): Promise<PaginatedDocuments> {
    const { data } = await api.get("/admin/chunks/documents", { params });
    return data;
  },

  async getChunkDocument(docId: string): Promise<ChunkDocumentDetail> {
    const { data } = await api.get(`/admin/chunks/documents/${docId}`);
    return data;
  },

  async listDocumentChunks(
    docId: string,
    params?: { search?: string; page?: number; limit?: number }
  ): Promise<PaginatedChunks> {
    const { data } = await api.get(
      `/admin/chunks/documents/${docId}/chunks`,
      { params }
    );
    return data;
  },

  async getDocumentChunk(
    docId: string,
    chunkId: string
  ): Promise<Record<string, unknown>> {
    const { data } = await api.get(
      `/admin/chunks/documents/${docId}/chunks/${chunkId}`
    );
    return data;
  },

  async uploadChunkDocument(
    file: File,
    subfolder?: string
  ): Promise<{ path: string; filename: string }> {
    const formData = new FormData();
    formData.append("file", file);
    if (subfolder) formData.append("subfolder", subfolder);
    const { data } = await api.post("/admin/chunks/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return data;
  },

  async processChunkDocuments(path?: string): Promise<{
    message: string;
    result: ChunkProcessResult;
  }> {
    const { data } = await api.post(
      "/admin/chunks/process",
      path ? { path } : {}
    );
    return data;
  },

  async deleteChunkDocument(
    docId: string,
    options?: { deleteSource?: boolean }
  ): Promise<{
    deleted: boolean;
    chunks_removed?: number;
    embeddings_removed?: number;
    source_deleted?: boolean;
    filename?: string;
    message?: string;
  }> {
    const { data } = await api.delete(`/admin/chunks/documents/${docId}`, {
      params: {
        delete_source: options?.deleteSource === false ? "false" : "true",
      },
    });
    return data;
  },

  async deleteDocumentChunk(
    docId: string,
    chunkId: string
  ): Promise<{ deleted: boolean; embeddings_removed?: number }> {
    const { data } = await api.delete(
      `/admin/chunks/documents/${docId}/chunks/${chunkId}`
    );
    return data;
  },

  async reindexChunkDocument(docId: string): Promise<{
    indexed: number;
    doc_id: string;
  }> {
    const { data } = await api.post(
      `/admin/chunks/documents/${docId}/reindex`
    );
    return data;
  },

  async rebuildChunkEmbeddings(): Promise<{
    message: string;
    result: EmbeddingRebuildResult;
  }> {
    const { data } = await api.post("/admin/chunks/embeddings/rebuild");
    return data;
  },

  async validateChunkDocument(docId: string): Promise<{
    doc_id: string;
    valid_chunks: number;
    errors: string[];
  }> {
    const { data } = await api.get(
      `/admin/chunks/documents/${docId}/validate`
    );
    return data;
  },

  // Admin - Embeddings management
  async getEmbeddingsStats(): Promise<EmbeddingsDashboardStats> {
    const { data } = await api.get("/admin/embeddings/stats");
    return data;
  },

  async listEmbeddingSync(params?: {
    search?: string;
    status?: EmbeddingSyncStatus | "";
    page?: number;
    limit?: number;
  }): Promise<PaginatedEmbeddingSync> {
    const { data } = await api.get("/admin/embeddings/sync", { params });
    return data;
  },

  async indexPendingEmbeddings(): Promise<EmbeddingIndexPendingResult> {
    const { data } = await api.post("/admin/embeddings/index-pending");
    return data;
  },

  async rebuildEmbeddings(): Promise<{
    message: string;
    result: EmbeddingRebuildResult;
  }> {
    const { data } = await api.post("/admin/embeddings/rebuild");
    return data;
  },

  async reindexEmbeddingDocument(docId: string): Promise<{
    message?: string;
    indexed: number;
    doc_id: string;
  }> {
    const { data } = await api.post(
      `/admin/embeddings/documents/${docId}/reindex`
    );
    return data;
  },

  async testEmbeddingSearch(
    query: string,
    k = 5
  ): Promise<EmbeddingSearchResult> {
    const { data } = await api.post("/admin/embeddings/search", { query, k });
    return data;
  },
};

export default apiService;
