export default function SourceChips({ citations = [] }) {
  if (!citations.length) return null;
  return (
    <div className="mt-2 flex flex-wrap gap-2 text-xs">
      {citations.map((c, i) => {
        const prefix = c.doc_type ? `${c.doc_type} · ` : "";
        const label = `Regla ${c.rule_number || "?"}${c.heading ? ` — ${c.heading}` : ""}`;
        return (
          <span
            key={i}
            className="inline-flex items-center rounded-full border border-emerald-200 bg-emerald-50 px-2 py-1 text-emerald-700"
            title={c.excerpt}
          >
            {prefix}{label}
          </span>
        );
      })}
    </div>
  );
}
