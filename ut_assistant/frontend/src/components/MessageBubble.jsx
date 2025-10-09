import SourceChips from "./SourceChips";

export default function MessageBubble({ role, text, answer_json, citations }) {
  const isUser = role === "user";
  const bubble = isUser 
    ? "bg-brand-600 text-white dark:bg-brand-800"
    : "bg-white dark:bg-gray-700";
  const align = isUser ? "ml-auto text-right" : "mr-auto";
  const shadow = isUser ? "shadow-md" : "shadow";
  const bodyText = text || answer_json?.answer || "";

  const fromCache = !isUser && answer_json?.from_cache; // "exact" | "semantic" | null

  return (
    <div className={`max-w-[92%] md:max-w-[70%] ${align}`}>
      <div className={`rounded-2xl p-3 ${bubble} ${shadow}`}>
        <div className="flex items-center gap-2 mb-1">
          {!isUser && fromCache && (
            <span className="inline-flex items-center rounded-full bg-emerald-100 text-emerald-700 text-[11px] px-2 py-0.5">
              {fromCache === "exact" ? "Caché exacta" : "Caché semántica"}
            </span>
          )}
          {!isUser && answer_json?.confidence && (
            <span className="inline-flex items-center rounded-full bg-slate-100 text-slate-700 text-[11px] px-2 py-0.5">
              Confianza: {answer_json.confidence}
            </span>
          )}
        </div>

        <p className="whitespace-pre-wrap leading-relaxed">{bodyText}</p>

        {!isUser && answer_json?.how_to && (
          <div className="mt-2 border-t pt-2 text-sm opacity-90">
            <div className="font-semibold mb-1">Cómo se aplica</div>
            <p className="whitespace-pre-wrap">{answer_json.how_to}</p>
          </div>
        )}

        {!isUser && <SourceChips citations={citations || answer_json?.citations} />}
      </div>
    </div>
  );
}