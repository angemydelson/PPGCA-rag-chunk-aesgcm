import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { Message } from "../types";
import { apiService } from "../services/api";
import { getApiErrorMessage } from "../utils/apiError";

interface ChatStore {
  currentSessionId: string | null;
  messages: Message[];
  isLoading: boolean;
  error: string | null;
  anonymousMode: boolean;
  /** Quantidade de chunks usados no retrieval do RAG */
  contextChunks: number;

  setCurrentSession: (sessionId: string | null) => void;
  addMessage: (message: Message) => void;
  setMessages: (messages: Message[]) => void;
  setLoading: (loading: boolean) => void;
  setError: (error: string | null) => void;
  clearMessages: () => void;
  setAnonymousMode: (anonymous: boolean) => void;
  setContextChunks: (n: number) => void;

  sendMessage: (content: string) => Promise<void>;
  regenerateLastResponse: () => Promise<void>;
  createNewSession: (title?: string) => Promise<void>;
  loadSession: (sessionId: string) => Promise<void>;
}

export const CONTEXT_CHUNK_OPTIONS = [5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15] as const;

export const useChatStore = create<ChatStore>()(
  persist(
    (set, get) => ({
      currentSessionId: null,
      messages: [],
      isLoading: false,
      error: null,
      anonymousMode: false,
      contextChunks: 5,

      setCurrentSession: (sessionId) => set({ currentSessionId: sessionId }),

      addMessage: (message) =>
        set((state) => ({
          messages: [...state.messages, message],
        })),

      setMessages: (messages) => set({ messages }),

      setLoading: (loading) => set({ isLoading: loading }),

      setError: (error) => set({ error }),

      clearMessages: () => set({ messages: [], currentSessionId: null }),

      setAnonymousMode: (anonymous) => {
        set({ anonymousMode: anonymous });
        if (anonymous) {
          set({ currentSessionId: null });
        }
      },

      setContextChunks: (n) => {
        const clamped = Math.max(5, Math.min(15, Math.round(n)));
        set({ contextChunks: clamped });
      },

      sendMessage: async (content: string) => {
        const { currentSessionId, anonymousMode, contextChunks } = get();

        const userMessage: Message = {
          role: "user",
          content,
          timestamp: new Date().toISOString(),
        };
        set((state) => ({ messages: [...state.messages, userMessage] }));

        set({ isLoading: true, error: null });

        try {
          const response = await apiService.sendMessage({
            message: content,
            session_id: currentSessionId || undefined,
            context_chunks: contextChunks,
            save_session: !anonymousMode,
          });

          const assistantMessage: Message = {
            role: "assistant",
            content: response.answer,
            timestamp: response.timestamp,
            sources: response.sources,
            processing_time_seconds: response.processing_time_seconds,
          };

          set((state) => ({
            messages: [...state.messages, assistantMessage],
            currentSessionId: anonymousMode ? null : response.session_id,
            isLoading: false,
          }));
        } catch (error: unknown) {
          const errorMessage = getApiErrorMessage(
            error,
            "Não foi possível processar sua mensagem. Tente novamente."
          );

          const errorAssistantMessage: Message = {
            role: "assistant",
            content: errorMessage,
            timestamp: new Date().toISOString(),
            isError: true,
          };

          set((state) => ({
            messages: [...state.messages, errorAssistantMessage],
            error: errorMessage,
            isLoading: false,
          }));
        }
      },

      regenerateLastResponse: async () => {
        const { messages, isLoading } = get();
        if (isLoading) return;

        let lastUserIndex = -1;
        for (let i = messages.length - 1; i >= 0; i--) {
          if (messages[i].role === "user") {
            lastUserIndex = i;
            break;
          }
        }

        if (lastUserIndex === -1) return;

        const lastUserContent = messages[lastUserIndex].content;
        set({
          messages: messages.slice(0, lastUserIndex),
        });

        await get().sendMessage(lastUserContent);
      },

      createNewSession: async (title?: string) => {
        set({ isLoading: true, error: null });

        try {
          const response = await apiService.createSession(title);

          set({
            currentSessionId: response.session_id,
            messages: [],
            isLoading: false,
            anonymousMode: false,
          });
        } catch (error: unknown) {
          set({
            error: getApiErrorMessage(error, "Erro ao criar sessão"),
            isLoading: false,
          });
        }
      },

      loadSession: async (sessionId: string) => {
        set({ isLoading: true, error: null });

        try {
          const session = await apiService.getSession(sessionId);

          set({
            currentSessionId: session.session_id,
            messages: session.messages,
            isLoading: false,
            anonymousMode: false,
          });
        } catch (error: unknown) {
          set({
            error: getApiErrorMessage(error, "Erro ao carregar sessão"),
            isLoading: false,
          });
        }
      },
    }),
    {
      name: "chat-storage",
      partialize: (state) => ({
        currentSessionId: state.currentSessionId,
        messages: state.messages,
        anonymousMode: state.anonymousMode,
        contextChunks: state.contextChunks,
      }),
    }
  )
);
