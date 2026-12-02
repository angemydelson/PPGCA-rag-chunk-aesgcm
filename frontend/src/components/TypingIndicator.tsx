export default function TypingIndicator() {
  return (
    <div className="flex gap-4 p-6 card-surface rounded-2xl">
      <div className="flex-shrink-0 w-10 h-10 rounded-full bg-uffs-green flex items-center justify-center">
        <span className="text-white text-lg">🤖</span>
      </div>

      <div className="flex-1">
        <div className="font-semibold text-uffs-navy mb-2">IAgent UFFS</div>
        <div className="typing-indicator flex gap-1">
          <span className="w-2 h-2 bg-slate-600 rounded-full"></span>
          <span className="w-2 h-2 bg-slate-600 rounded-full"></span>
          <span className="w-2 h-2 bg-slate-600 rounded-full"></span>
        </div>
      </div>
    </div>
  );
}
