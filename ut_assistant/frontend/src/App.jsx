import { useEffect, useRef, useState } from "react";
import useDarkMode from "./hooks/useDarkMode";
import { startConversation, askQuestion, getHistory } from "./api";
import MessageBubble from "./components/MessageBubble";
import logo from "./images/logo.png";

export default function App() {
  const [dark, setDark] = useDarkMode();
  const [conversationId, setConversationId] = useState(null);
  const [messages, setMessages] = useState([]); // {role, text, answer_json, citations}
  const [q, setQ] = useState("");
  const [loading, setLoading] = useState(false);
  const scrollRef = useRef(null);

  // scroll al final cuando haya mensajes nuevos
  useEffect(() => {
    scrollRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  // inicia/recupera conversación (con autocuración si el history falla)
  useEffect(() => {
    const init = async () => {
      const localId = localStorage.getItem("ut_conv_id");
      if (localId) {
        setConversationId(localId);
        try {
          const data = await getHistory(localId);
          setMessages(
            (data?.messages || []).map((m) => ({
              role: m.role,
              text: m.text,
              answer_json: m.answer_json,
              citations: m.citations,
            }))
          );
        } catch {
          // ID obsoleto o inexistente -> crea conversación nueva
          localStorage.removeItem("ut_conv_id");
          const data = await startConversation({ lang: "es", title: "Sesión de práctica" });
          setConversationId(data.id);
          localStorage.setItem("ut_conv_id", data.id);
          setMessages([]);
        }
      } else {
        const data = await startConversation({ lang: "es", title: "Sesión de práctica" });
        setConversationId(data.id);
        localStorage.setItem("ut_conv_id", data.id);
      }
    };
    (async () => {
      await init();
    })();
  }, []);

  async function send() {
    const text = q.trim();
    if (!text || !conversationId) return;
    setQ("");
    setMessages((prev) => [...prev, { role: "user", text }]);
    setLoading(true);
    try {
      const res = await askQuestion({
        conversation_id: conversationId,
        question: text,
        lang: "en",
      });
      const m = res.message;
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: m.text,
          answer_json: m.answer_json,
          citations: m.citations,
        },
      ]);
    } catch (err) {
      const msg = err?.message || "Hubo un error consultando el asistente. Intenta de nuevo.";
      setMessages((prev) => [...prev, { role: "assistant", text: msg }]);
      if (msg.toLowerCase().includes("conversation_id inválido")) {
        await resetConversation(true);
      }
    } finally {
      setLoading(false);
    }
  }

  // reset con opción de silencio para no imprimir error extra
  async function resetConversation(silent = false) {
    localStorage.removeItem("ut_conv_id");
    setConversationId(null);
    setMessages([]);
    try {
      const data = await startConversation({ lang: "es", title: "Nueva sesión" });
      setConversationId(data.id);
      localStorage.setItem("ut_conv_id", data.id);
      if (!silent) {
        setMessages((prev) => [
          ...prev,
          { role: "assistant", text: "Inicié una nueva conversación 👍" },
        ]);
      }
    } catch (e) {
      if (!silent) console.error(e);
    }
  }

  function onKeyDown(e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  }

  return (
    <div className="min-h-dvh flex flex-col bg-white text-slate-900 dark:bg-gray-900 dark:text-slate-200">
      {/* header */}
      <header className="relative bg-gradient-to-r from-brand-600 to-brand-500 text-white dark:from-brand-900 dark:to-brand-800">
        <div className="mx-auto max-w-4xl px-4 h-16 md:h-24 lg:h-28 flex items-center justify-between">
          <span className="font-semibold tracking-wide text-[13px] md:text-base whitespace-nowrap">
            Asistente UFT
          </span>
          <div className="flex gap-2">
            <button
              onClick={() => setDark(!dark)}
              className="rounded-full bg-white/20 hover:bg-white/30 px-3 py-1 text-xs md:text-sm"
              title="Toggle Dark Mode"
            >
              {dark ? "🌞 Claro" : "🌙 Oscuro"}
            </button>
            <button
              onClick={() => resetConversation(false)}
              className="rounded-full bg-white/10 hover:bg-white/20 px-3 py-1 text-xs md:text-sm"
              title="Nueva conversación"
            >
              Nueva
            </button>
          </div>
        </div>
        <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
          <img
            src={logo}
            alt="logo"
            className="h-[85%] md:h-[90%] w-auto object-contain drop-shadow-md select-none"
          />
        </div>
      </header>

      {/* chat area */}
      <main className="mx-auto w-full max-w-4xl flex-1 px-3 py-4">
        <div className="flex flex-col gap-3">
          {!messages.length && (
            <div className="mx-auto mt-10 max-w-xl text-center">
              <h2 className="text-xl font-semibold text-slate-800 dark:text-slate-100">
                ¿Empezamos?
              </h2>
              <p className="mt-2 text-slate-600 dark:text-slate-300">
                Ejemplo:{" "}
                <span className="font-medium">
                  ¿Qué pasa si doy más de tres pasos con el disco?
                </span>
              </p>
            </div>
          )}

          {messages.map((m, idx) => (
            <MessageBubble
              key={idx}
              role={m.role}
              text={m.text}
              answer_json={m.answer_json}
              citations={m.citations}
            />
          ))}

          {loading && (
            <div className="mr-auto">
              <div className="rounded-2xl bg-white dark:bg-gray-700 px-4 py-2 shadow text-sm text-slate-500 dark:text-slate-400">
                Pensando…
              </div>
            </div>
          )}

          <div ref={scrollRef} />
        </div>
      </main>

      {/* input */}
      <footer className="border-t bg-gray-100 dark:bg-gray-800">
        <div className="mx-auto max-w-4xl p-3">
          <div className="flex gap-2">
            <textarea
              rows={1}
              value={q}
              onChange={(e) => setQ(e.target.value)}
              onKeyDown={onKeyDown}
              placeholder="Escribe tu pregunta… (Enter para enviar, Shift+Enter para salto de línea)"
              className="min-h-[44px] flex-1 resize-none rounded-xl border bg-white dark:bg-gray-700 dark:border-gray-600 dark:text-slate-200 px-3 py-2 outline-none focus:ring-2 focus:ring-brand-300 dark:focus:ring-brand-400"
            />
            <button
              onClick={send}
              disabled={loading || !conversationId}
              className="rounded-xl bg-brand-600 dark:bg-brand-400 px-4 py-2 text-white shadow hover:bg-brand-700 dark:hover:bg-brand-300 disabled:opacity-60"
            >
              Enviar
            </button>
          </div>
          <div className="mt-2 text-xs text-slate-500 dark:text-slate-400">
            Conversación: {conversationId ?? "creando..."}
          </div>
        </div>
      </footer>
    </div>
  );
}
