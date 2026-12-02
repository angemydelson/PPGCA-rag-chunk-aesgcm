import type { Message as MessageType } from "../types";
import ReactMarkdown from "react-markdown";
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import { vscDarkPlus } from "react-syntax-highlighter/dist/esm/styles/prism";
import { formatDistanceToNow } from "date-fns";
import { ptBR } from "date-fns/locale";
import {
  User,
  FileText,
  AlertCircle,
  Copy,
  RefreshCw,
  Clock,
  Check,
} from "lucide-react";
import { useState } from "react";
import toast from "react-hot-toast";
import UffsLogo from "./UffsLogo";

interface MessageProps {
  message: MessageType;
  isLastAssistant?: boolean;
  onRegenerate?: () => void;
}

export default function Message({
  message,
  isLastAssistant = false,
  onRegenerate,
}: MessageProps) {
  const isUser = message.role === "user";
  const isError = message.isError === true;
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      toast.success("Resposta copiada");
      setTimeout(() => setCopied(false), 2000);
    } catch {
      toast.error("Não foi possível copiar");
    }
  };

  return (
    <div
      className={`flex gap-2.5 sm:gap-4 p-3 sm:p-6 rounded-xl sm:rounded-2xl ${
        isError
          ? "bg-red-50 dark:bg-red-950/30 border border-red-200 dark:border-red-800"
          : isUser
            ? "bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-600"
            : "card-surface"
      }`}
    >
      <div
        className={`flex-shrink-0 w-8 h-8 sm:w-10 sm:h-10 rounded-full flex items-center justify-center overflow-hidden ${
          isError
            ? "bg-red-500"
            : isUser
              ? "bg-uffs-navy"
              : "bg-[#00693e] ring-1 ring-[#00693e]/40"
        }`}
      >
        {isError ? (
          <AlertCircle size={18} className="text-white" />
        ) : isUser ? (
          <User size={18} className="text-white" />
        ) : (
          <UffsLogo
            variant="mark-dark"
            size="sm"
            className="!h-8 !w-8 sm:!h-10 sm:!w-10"
          />
        )}
      </div>

      <div className="flex-1 space-y-2 min-w-0">
        <div className="flex items-center gap-2 flex-wrap">
          <span className="font-semibold text-sm sm:text-base text-uffs-navy dark:text-slate-100">
            {isError ? "Erro" : isUser ? "Você" : "IAgent UFFS"}
          </span>
          <span className="text-meta">
            {formatDistanceToNow(new Date(message.timestamp), {
              addSuffix: true,
              locale: ptBR,
            })}
          </span>
          {!isUser &&
            !isError &&
            message.processing_time_seconds != null && (
              <span className="inline-flex items-center gap-1 text-meta chip !normal-case !tracking-normal">
                <Clock size={12} />
                <span className="hidden xs:inline">Tempo:</span>{" "}
                {message.processing_time_seconds.toFixed(2)}s
              </span>
            )}
        </div>

        {!isUser && !isError && (
          <p className="text-xs font-semibold uppercase tracking-wide text-uffs-green">
            Resposta
          </p>
        )}

        <div
          className={`prose max-w-none text-sm sm:text-base ${
            isError ? "text-red-900 dark:text-red-200" : "markdown-content text-text-primary dark:text-slate-200"
          }`}
        >
          {isError ? (
            <p className="m-0 whitespace-pre-wrap">{message.content}</p>
          ) : (
            <ReactMarkdown
              components={{
                code({ node, className, children, ...props }: any) {
                  const match = /language-(\w+)/.exec(className || "");
                  const inline = (props as any)?.inline;
                  return !inline && match ? (
                    <SyntaxHighlighter
                      style={vscDarkPlus as any}
                      language={match[1]}
                      PreTag="div"
                      {...props}
                    >
                      {String(children).replace(/\n$/, "")}
                    </SyntaxHighlighter>
                  ) : (
                    <code className={className} {...props}>
                      {children}
                    </code>
                  );
                },
              }}
            >
              {message.content}
            </ReactMarkdown>
          )}
        </div>

        {message.sources && message.sources.length > 0 && (
          <div className="mt-4 pt-4 border-t border-slate-200 dark:border-slate-600">
            <div className="flex items-center gap-2 text-sm text-text-secondary mb-2">
              <FileText size={16} className="text-uffs-green" />
              <span className="font-medium">Documentos utilizados</span>
            </div>
            <div className="space-y-2">
              {message.sources.slice(0, 5).map((source, idx) => (
                <div
                  key={idx}
                  className="text-sm bg-uffs-light dark:bg-slate-900 p-3 rounded-lg border-l-4 border-uffs-green"
                >
                  <div className="font-medium text-uffs-navy dark:text-slate-100 mb-1">
                    Fonte: {source.filename}
                  </div>
                  <p className="text-text-secondary line-clamp-2">{source.text}</p>
                  {source.score != null && (
                    <div className="text-meta mt-1">
                      Relevância: {(source.score * 100).toFixed(0)}%
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {!isUser && !isError && (
          <div className="flex flex-wrap items-center gap-2 pt-2">
            <button
              type="button"
              onClick={handleCopy}
              className="inline-flex items-center gap-1.5 text-xs font-semibold text-text-secondary dark:text-slate-300 hover:text-uffs-navy dark:hover:text-white bg-slate-200 dark:bg-slate-700 hover:bg-slate-300 dark:hover:bg-slate-600 px-3 py-2 sm:py-1.5 rounded-lg transition-colors touch-manipulation"
            >
              {copied ? <Check size={14} /> : <Copy size={14} />}
              {copied ? "Copiado" : "Copiar"}
            </button>
            {isLastAssistant && onRegenerate && (
              <button
                type="button"
                onClick={onRegenerate}
                className="inline-flex items-center gap-1.5 text-xs font-semibold text-text-secondary dark:text-slate-300 hover:text-uffs-navy dark:hover:text-white bg-slate-200 dark:bg-slate-700 hover:bg-slate-300 dark:hover:bg-slate-600 px-3 py-2 sm:py-1.5 rounded-lg transition-colors touch-manipulation"
              >
                <RefreshCw size={14} />
                Regenerar
              </button>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
