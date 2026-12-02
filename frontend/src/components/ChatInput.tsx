import { useState, FormEvent } from "react";
import { Send, Loader } from "lucide-react";

interface ChatInputProps {
  onSend: (message: string) => void;
  isLoading: boolean;
}

export default function ChatInput({ onSend, isLoading }: ChatInputProps) {
  const [input, setInput] = useState("");

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (input.trim() && !isLoading) {
      onSend(input.trim());
      setInput("");
    }
  };

  return (
    <form onSubmit={handleSubmit} className="w-full">
      <div className="flex gap-2 sm:gap-3">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              handleSubmit(e);
            }
          }}
          placeholder="Pergunte sobre documentos e processos da UFFS…"
          className="flex-1 resize-none input-field px-3 sm:px-4 py-2.5 sm:py-3 text-sm sm:text-base min-h-[2.75rem]"
          rows={2}
          disabled={isLoading}
        />

        <button
          type="submit"
          disabled={!input.trim() || isLoading}
          className="px-3 sm:px-6 bg-uffs-navy hover:bg-uffs-slate text-white rounded-xl transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2 shrink-0 touch-manipulation min-w-[3rem]"
          aria-label="Enviar"
        >
          {isLoading ? (
            <Loader className="animate-spin" size={20} />
          ) : (
            <>
              <Send size={20} />
              <span className="hidden sm:inline">Enviar</span>
            </>
          )}
        </button>
      </div>

      <div className="mt-1.5 sm:mt-2 text-[10px] sm:text-xs text-text-muted">
        <kbd className="px-1 py-0.5 bg-slate-200 dark:bg-slate-700 text-text-secondary dark:text-slate-300 rounded border border-slate-300 dark:border-slate-600">
          Enter
        </kbd>{" "}
        envia ·{" "}
        <kbd className="px-1 py-0.5 bg-slate-200 dark:bg-slate-700 text-text-secondary dark:text-slate-300 rounded border border-slate-300 dark:border-slate-600">
          Shift+Enter
        </kbd>{" "}
        nova linha
      </div>
    </form>
  );
}
