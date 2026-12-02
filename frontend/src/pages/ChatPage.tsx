import { useEffect, useRef } from "react";
import { useLocation } from "react-router-dom";
import { useChatStore } from "../stores/chatStore";
import Message from "../components/Message";
import ChatInput from "../components/ChatInput";
import TypingIndicator from "../components/TypingIndicator";
import { AlertTriangle, MessageSquare } from "lucide-react";
import toast from "react-hot-toast";
import UffsLogo from "../components/UffsLogo";
import ContextChunksSelect from "../components/ContextChunksSelect";

const QUICK_EXAMPLES = [
  "Como solicitar aproveitamento de componentes curriculares?",
  "Qual é o prazo para trancamento de matrícula?",
  "Como funciona o processo de estágio?",
  "O que diz o Regulamento da Graduação?",
];

export default function ChatPage() {
  const location = useLocation();
  const messages = useChatStore((state) => state.messages);
  const isLoading = useChatStore((state) => state.isLoading);
  const error = useChatStore((state) => state.error);
  const sendMessage = useChatStore((state) => state.sendMessage);
  const regenerateLastResponse = useChatStore(
    (state) => state.regenerateLastResponse
  );
  const setError = useChatStore((state) => state.setError);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const suggestedHandled = useRef(false);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isLoading]);

  useEffect(() => {
    if (error) {
      toast.error(error, { duration: 8000 });
      setError(null);
    }
  }, [error, setError]);

  useEffect(() => {
    const suggested = (location.state as { suggestedQuestion?: string })
      ?.suggestedQuestion;
    if (suggested && messages.length === 0 && !suggestedHandled.current) {
      suggestedHandled.current = true;
      void sendMessage(suggested);
    }
  }, [location.state, messages.length, sendMessage]);

  const handleSendMessage = async (content: string) => {
    await sendMessage(content);
  };

  return (
    <div className="flex flex-col h-full min-h-0">
      <div className="flex-1 min-h-0 overflow-y-auto">
        {messages.length === 0 ? (
          <div className="flex items-center justify-center min-h-full p-4 sm:p-6">
            <div className="text-center max-w-2xl w-full animate-fade-in">
              <div className="mb-4 sm:mb-6 flex justify-center">
                <div className="rounded-2xl overflow-hidden border border-border bg-white p-2.5 sm:p-3 shadow-sm max-w-[180px] sm:max-w-[220px]">
                  <UffsLogo variant="light" size="lg" className="w-full h-auto" />
                </div>
              </div>
              <h2 className="font-display text-2xl sm:text-3xl font-bold text-text-primary mb-2 sm:mb-3">
                Chat IAgent UFFS
              </h2>
              <p className="page-subtitle mb-6 sm:mb-8 text-sm sm:text-base px-2">
                Assistente Virtual Inteligente para interpretação de documentos
                institucionais
              </p>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 sm:gap-3 text-left">
                {QUICK_EXAMPLES.map((example) => (
                  <button
                    key={example}
                    type="button"
                    onClick={() => handleSendMessage(example)}
                    className="p-3.5 sm:p-4 card-surface hover:border-uffs-green/50 hover:bg-uffs-green/5 dark:hover:bg-uffs-green/10 transition-colors text-left touch-manipulation active:scale-[0.99]"
                  >
                    <div className="flex items-start gap-2">
                      <MessageSquare
                        size={16}
                        className="mt-0.5 shrink-0 text-uffs-green"
                      />
                      <span className="text-sm font-medium text-text-primary dark:text-slate-200">
                        {example}
                      </span>
                    </div>
                  </button>
                ))}
              </div>
            </div>
          </div>
        ) : (
          <div className="max-w-4xl mx-auto p-3 sm:p-6 space-y-3 sm:space-y-6">
            {messages.map((message, idx) => (
              <Message
                key={`${message.timestamp}-${idx}`}
                message={message}
                isLastAssistant={
                  message.role === "assistant" &&
                  !message.isError &&
                  idx === messages.length - 1
                }
                onRegenerate={regenerateLastResponse}
              />
            ))}
            {isLoading && <TypingIndicator />}
            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      <div className="shrink-0 border-t border-border bg-[var(--surface)] pb-[env(safe-area-inset-bottom)]">
        {messages.some((m) => m.isError) && (
          <div className="max-w-4xl mx-auto px-3 sm:px-4 pt-3">
            <div className="flex items-start gap-3 rounded-lg border border-amber-200 dark:border-amber-700 bg-amber-50 dark:bg-amber-950/40 px-3 sm:px-4 py-3 text-amber-900 dark:text-amber-200">
              <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0" />
              <p className="text-sm">
                A última mensagem não foi processada. Veja o erro acima no chat
                ou configure a API Gemini no arquivo <code>.env</code>.
              </p>
            </div>
          </div>
        )}
        <div className="max-w-4xl mx-auto p-2.5 sm:p-3 space-y-2">
          <ContextChunksSelect
            id="chat-context-chunks"
            className="w-full sm:max-w-xs"
            hint="Trechos por pergunta (5 a 15)."
            compact
          />
          <ChatInput onSend={handleSendMessage} isLoading={isLoading} />
        </div>
      </div>
    </div>
  );
}
