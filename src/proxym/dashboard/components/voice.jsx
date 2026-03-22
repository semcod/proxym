// components/voice.jsx — Voice chat panel using Web Speech API.
// STT: SpeechRecognition (Chrome/Edge native) with MediaRecorder fallback.
// TTS: SpeechSynthesis (native) for reading LLM responses aloud.
// Depends on: React (global), Card (ui.jsx), _api()/_headers() (api.js)

// ── Speech support detection ───────────────────────────────────

const _SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
const _hasSpeechAPI = !!_SpeechRecognition;
const _hasSynthesis = !!window.speechSynthesis;

// ── VoiceChat component ────────────────────────────────────────

function VoiceChat() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [listening, setListening] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [loading, setLoading] = useState(false);
  const [ttsEnabled, setTtsEnabled] = useState(true);
  const [model, setModel] = useState("cheap");
  const [lang, setLang] = useState("pl-PL");
  const [error, setError] = useState(null);

  const recognitionRef = React.useRef(null);
  const messagesEndRef = React.useRef(null);

  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  // ── STT: Start/stop listening ──────────────────────────────

  const startListening = useCallback(() => {
    if (!_hasSpeechAPI) {
      setError("SpeechRecognition niedostępne w tej przeglądarce. Użyj Chrome lub Edge.");
      return;
    }
    setError(null);

    const recognition = new _SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = true;
    recognition.lang = lang;

    recognition.onstart = () => setListening(true);

    recognition.onresult = (event) => {
      const transcript = Array.from(event.results)
        .map(r => r[0].transcript)
        .join("");
      setInput(transcript);

      // If final result, auto-send
      if (event.results[event.results.length - 1].isFinal) {
        setTimeout(() => {
          if (transcript.trim()) sendMessage(transcript.trim());
        }, 300);
      }
    };

    recognition.onerror = (event) => {
      if (event.error !== "aborted") {
        setError(`STT: ${event.error}`);
      }
      setListening(false);
    };

    recognition.onend = () => setListening(false);

    recognitionRef.current = recognition;
    recognition.start();
  }, [lang]);

  const stopListening = useCallback(() => {
    recognitionRef.current?.stop();
    setListening(false);
  }, []);

  // ── TTS: Speak response ────────────────────────────────────

  const speak = useCallback((text) => {
    if (!_hasSynthesis || !ttsEnabled) return;

    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = lang;
    utterance.rate = 1.0;
    utterance.onstart = () => setSpeaking(true);
    utterance.onend = () => setSpeaking(false);
    utterance.onerror = () => setSpeaking(false);
    window.speechSynthesis.speak(utterance);
  }, [lang, ttsEnabled]);

  const stopSpeaking = useCallback(() => {
    window.speechSynthesis.cancel();
    setSpeaking(false);
  }, []);

  // ── Send message to LLM ───────────────────────────────────

  const sendMessage = useCallback(async (text) => {
    if (!text?.trim()) return;

    const userMsg = { role: "user", content: text.trim(), ts: Date.now() };
    setMessages(prev => [...prev, userMsg]);
    setInput("");
    setLoading(true);
    setError(null);

    try {
      const chatMessages = [
        { role: "system", content: "Jesteś pomocnym asystentem AI. Odpowiadaj zwięźle po polsku." },
        ...messages.slice(-10).map(m => ({ role: m.role, content: m.content })),
        { role: "user", content: text.trim() },
      ];

      const r = await fetch(`${_api()}/v1/chat/completions`, {
        method: "POST",
        headers: _headers(),
        body: JSON.stringify({
          model,
          messages: chatMessages,
          max_tokens: 1024,
          temperature: 0.7,
        }),
      });

      if (!r.ok) {
        const err = await r.text();
        throw new Error(`HTTP ${r.status}: ${err.slice(0, 100)}`);
      }

      const data = await r.json();
      const content = data.choices?.[0]?.message?.content || "(brak odpowiedzi)";
      const assistantMsg = {
        role: "assistant",
        content,
        ts: Date.now(),
        model: data.model || model,
      };

      setMessages(prev => [...prev, assistantMsg]);

      // TTS: read response aloud
      if (ttsEnabled) speak(content);

    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, [messages, model, ttsEnabled, speak]);

  // ── Keyboard shortcut: Space to toggle mic ─────────────────

  useEffect(() => {
    const handler = (e) => {
      // Only if not typing in input
      if (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA") return;
      if (e.code === "Space" && !e.repeat) {
        e.preventDefault();
        listening ? stopListening() : startListening();
      }
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [listening, startListening, stopListening]);

  // ── Clear chat ─────────────────────────────────────────────

  const clearChat = useCallback(() => {
    setMessages([]);
    setError(null);
    stopSpeaking();
  }, [stopSpeaking]);

  // ── Render ─────────────────────────────────────────────────

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-gray-900">Głos AI</h2>
          <p className="text-xs text-gray-500">
            Web Speech API • {_hasSpeechAPI ? "STT ✓" : "STT ✗"} • {_hasSynthesis ? "TTS ✓" : "TTS ✗"}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select value={model} onChange={e => setModel(e.target.value)}
            className="text-xs border border-gray-300 rounded px-2 py-1 bg-white">
            <option value="cheap">cheap (Haiku)</option>
            <option value="balanced">balanced (Sonnet)</option>
            <option value="free">free (Gemini)</option>
            <option value="local">local (Ollama)</option>
            <option value="premium">premium (Opus)</option>
          </select>
          <select value={lang} onChange={e => setLang(e.target.value)}
            className="text-xs border border-gray-300 rounded px-2 py-1 bg-white">
            <option value="pl-PL">Polski</option>
            <option value="en-US">English</option>
            <option value="de-DE">Deutsch</option>
          </select>
          <button onClick={() => setTtsEnabled(!ttsEnabled)}
            className={`text-xs px-2 py-1 rounded border ${ttsEnabled ? "bg-blue-50 border-blue-300 text-blue-700" : "bg-gray-50 border-gray-300 text-gray-500"}`}>
            {ttsEnabled ? "🔊 TTS" : "🔇 TTS"}
          </button>
          <button onClick={clearChat}
            className="text-xs px-2 py-1 rounded border border-gray-300 text-gray-500 hover:bg-gray-100">
            Wyczyść
          </button>
        </div>
      </div>

      {/* Error banner */}
      {error && (
        <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Chat messages */}
      <div className="bg-white border border-gray-200 rounded-xl shadow-sm" style={{ height: "400px" }}>
        <div className="h-full overflow-y-auto p-4 space-y-3">
          {messages.length === 0 && (
            <div className="flex flex-col items-center justify-center h-full text-gray-400 text-sm">
              <p className="text-2xl mb-2">🎙️</p>
              <p>Naciśnij mikrofon lub <kbd className="px-1.5 py-0.5 bg-gray-100 rounded text-xs font-mono">Spację</kbd> aby mówić</p>
              <p className="text-xs mt-1">lub wpisz tekst poniżej</p>
            </div>
          )}
          {messages.map((m, i) => (
            <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
              <div className={`max-w-[80%] rounded-xl px-4 py-2.5 text-sm leading-relaxed ${
                m.role === "user"
                  ? "bg-blue-600 text-white"
                  : "bg-gray-100 text-gray-900"
              }`}>
                <p className="whitespace-pre-wrap">{m.content}</p>
                {m.model && (
                  <p className="text-[10px] mt-1 opacity-60">{m.model}</p>
                )}
              </div>
            </div>
          ))}
          {loading && (
            <div className="flex justify-start">
              <div className="bg-gray-100 rounded-xl px-4 py-2.5 text-sm text-gray-500">
                <span className="animate-pulse">Myślę...</span>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* Input bar */}
      <div className="flex items-center gap-2">
        {/* Mic button */}
        <button
          onClick={listening ? stopListening : startListening}
          disabled={!_hasSpeechAPI}
          className={`flex-shrink-0 w-12 h-12 rounded-full flex items-center justify-center text-lg transition-all ${
            listening
              ? "bg-red-500 text-white animate-pulse shadow-lg shadow-red-200"
              : _hasSpeechAPI
                ? "bg-blue-600 text-white hover:bg-blue-700 shadow-md"
                : "bg-gray-200 text-gray-400 cursor-not-allowed"
          }`}
          title={listening ? "Zatrzymaj nagrywanie" : "Naciśnij aby mówić (lub Spacja)"}
        >
          {listening ? "⏹" : "🎙️"}
        </button>

        {/* Text input */}
        <input
          type="text"
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => {
            if (e.key === "Enter" && !e.shiftKey && input.trim()) {
              e.preventDefault();
              sendMessage(input);
            }
          }}
          placeholder={listening ? "Słucham..." : "Wpisz wiadomość lub naciśnij mikrofon..."}
          className={`flex-grow px-4 py-3 border rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 ${
            listening ? "border-red-300 bg-red-50" : "border-gray-300"
          }`}
          disabled={loading}
        />

        {/* Send button */}
        <button
          onClick={() => input.trim() && sendMessage(input)}
          disabled={loading || !input.trim()}
          className="flex-shrink-0 px-4 py-3 bg-blue-600 text-white rounded-xl text-sm font-medium hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {loading ? "..." : "Wyślij"}
        </button>

        {/* Stop TTS button */}
        {speaking && (
          <button onClick={stopSpeaking}
            className="flex-shrink-0 w-10 h-10 rounded-full bg-amber-500 text-white flex items-center justify-center animate-pulse"
            title="Zatrzymaj czytanie">
            🔇
          </button>
        )}
      </div>

      {/* Status bar */}
      <div className="flex items-center justify-between text-xs text-gray-400">
        <span>
          {listening && "🔴 Nagrywanie..."}
          {speaking && "🔊 Czytanie odpowiedzi..."}
          {loading && "⏳ Przetwarzanie..."}
          {!listening && !speaking && !loading && `${messages.length} wiadomości`}
        </span>
        <span>Model: {model} • Język: {lang}</span>
      </div>
    </div>
  );
}
