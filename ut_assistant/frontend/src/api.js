const BASE = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api";

export async function startConversation({ lang = "es", title = "" } = {}) {
  const res = await fetch(`${BASE}/assistant/start/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ lang, title }),
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const j = await res.json();
      if (j?.detail) detail = j.detail;
    } catch {}
    throw new Error(detail);
  }
  return res.json();
}

export async function askQuestion({ conversation_id, question, lang = "es" }) {
  const res = await fetch(`${BASE}/assistant/ask/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ conversation_id, question, lang }),
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const j = await res.json();
      if (j?.detail) detail = j.detail; // ej: "conversation_id inválido."
    } catch {}
    const err = new Error(detail);
    err.status = res.status;
    throw err;
  }
  return res.json();
}

export async function getHistory(conversation_id) {
  const res = await fetch(`${BASE}/assistant/history/${conversation_id}/`);
  if (res.status === 404) {
    const err = new Error("Not Found");
    err.status = 404;
    throw err;
  }
  if (!res.ok) {
    const err = new Error(`HTTP ${res.status}`);
    err.status = res.status;
    throw err;
  }
  return res.json();
}
