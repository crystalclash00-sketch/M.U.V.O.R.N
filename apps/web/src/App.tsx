import { FormEvent, useEffect, useRef, useState } from "react";
import { Activity, AudioLines, Bookmark, Cpu, LogOut, Link2, Mic, MicOff, Send, ShieldCheck, Wifi, Zap, Volume2, VolumeX } from "lucide-react";

type Message = { role: "user" | "assistant"; text: string };
type Conversation = { id: string; title: string; updated_at: string };
type SpeechRecognitionLike = {
  lang: string; interimResults: boolean; continuous: boolean;
  onresult: ((event: any) => void) | null; onerror: (() => void) | null;
  onend: (() => void) | null; start: () => void; stop: () => void;
};
type SpeechRecognitionCtor = new () => SpeechRecognitionLike;

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");
const WS_BASE = API_BASE ? API_BASE.replace(/^http/, "ws") : `${location.protocol === "https:" ? "wss" : "ws"}://${location.host}`;

export default function App() {
  const [token, setToken] = useState(sessionStorage.getItem("muvorn_session") || "");
  const [authenticated, setAuthenticated] = useState(false);
  const [authMode, setAuthMode] = useState<"login" | "bootstrap" | "pair">("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [setupKey, setSetupKey] = useState("");
  const [pairInput, setPairInput] = useState("");
  const [pairDisplay, setPairDisplay] = useState("");
  const [authError, setAuthError] = useState("");
  const [authBusy, setAuthBusy] = useState(false);
  const [messages, setMessages] = useState<Message[]>([
    { role: "assistant", text: "M.U.V.O.R.N interface initialized. Sign in to access your private assistant workspace." }
  ]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [listening, setListening] = useState(false);
  const [speechEnabled, setSpeechEnabled] = useState(false);
  const speechEnabledRef = useRef(false);
  const [service, setService] = useState("CHECKING");
  const [voiceSupported, setVoiceSupported] = useState(true);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [memories, setMemories] = useState<{id:string;content:string;category:string}[]>([]);
  const [conversationId, setConversationId] = useState("");
  const recognition = useRef<SpeechRecognitionLike | null>(null);
  const voiceSocket = useRef<WebSocket | null>(null);
  const voiceBuffer = useRef("");
  const feed = useRef<HTMLDivElement>(null);
  const listeningRef = useRef(false);
  const awaitingReply = useRef(false);
  const pendingSpeech = useRef(0);
  const turnFinished = useRef(false);

  useEffect(() => {
    let active = true;
    fetch(`${API_BASE}/v1/health`)
      .then((response) => response.ok ? response.json() : Promise.reject(new Error("API unavailable")))
      .then((data) => { if (active) setService(data.model_ready ? "MODEL ONLINE" : "API ONLINE · MODEL OFFLINE"); })
      .catch(() => { if (active) setService("API NOT CONNECTED"); });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (!token) { setAuthenticated(false); return; }
    fetch(`${API_BASE}/v1/auth/me`, { headers: { Authorization: `Bearer ${token}` } })
      .then((response) => {
        if (!response.ok) throw new Error("Session expired");
        return response.json();
      })
      .then(() => setAuthenticated(true))
      .catch(() => { sessionStorage.removeItem("muvorn_session"); setToken(""); setAuthenticated(false); });
  }, [token]);

  useEffect(() => {
    if (!authenticated || !token) return;
    fetch(`${API_BASE}/v1/conversations`, { headers: { Authorization: `Bearer ${token}` } })
      .then((response) => response.ok ? response.json() : [])
      .then((rows) => setConversations(rows));
    fetch(`${API_BASE}/v1/memories`, { headers: { Authorization: `Bearer ${token}` } })
      .then((response) => response.ok ? response.json() : [])
      .then((rows) => setMemories(rows));
  }, [authenticated, token]);

  useEffect(() => { speechEnabledRef.current = speechEnabled; }, [speechEnabled]);

  useEffect(() => {
    feed.current?.scrollTo({ top: feed.current.scrollHeight, behavior: "smooth" });
    const latest = messages[messages.length - 1];
    if (speechEnabled && latest?.role === "assistant" && "speechSynthesis" in window && !listening) {
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(latest.text);
      utterance.rate = 1; utterance.pitch = 0.96;
      window.speechSynthesis.speak(utterance);
    }
  }, [messages, speechEnabled, listening]);

  async function authenticate(event: FormEvent) {
    event.preventDefault(); setAuthError(""); setAuthBusy(true);
    try {
      const endpoint = authMode === "bootstrap" ? "/v1/auth/bootstrap" : authMode === "pair" ? "/v1/auth/devices/pair/claim" : "/v1/auth/login";
      const deviceName = navigator.userAgent.slice(0, 70);
      const payload = authMode === "bootstrap"
        ? { setup_key: setupKey, username, password, device_name: deviceName }
        : authMode === "pair" ? { code: pairInput, device_name: deviceName }
        : { username, password, device_name: deviceName };
      const response = await fetch(`${API_BASE}${endpoint}`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload)
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(typeof body.detail === "string" ? body.detail : body.detail?.message || "Authentication failed.");
      sessionStorage.setItem("muvorn_session", body.access_token);
      setToken(body.access_token); setAuthenticated(true); setPassword(""); setSetupKey(""); setPairInput(""); setPairDisplay("");
      setMessages([{ role: "assistant", text: "Secure session established. Your conversations are stored on your M.U.V.O.R.N server." }]);
    } catch (error) {
      setAuthError(error instanceof Error ? error.message : "Unable to authenticate.");
    } finally { setAuthBusy(false); }
  }

  async function createPairCode() {
    const response = await fetch(`${API_BASE}/v1/auth/devices/pair/start`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
      body: JSON.stringify({ device_name: "New device" })
    });
    const body = await response.json().catch(() => ({}));
    if (response.ok) setPairDisplay(body.pairing_code);
  }

  function logout() {
    if (token) void fetch(`${API_BASE}/v1/auth/logout`, { method: "POST", headers: { Authorization: `Bearer ${token}` } });
    stopVoice();
    sessionStorage.removeItem("muvorn_session"); setToken(""); setAuthenticated(false);
    setMessages([{ role: "assistant", text: "Session ended. Sign in to continue." }]);
  }

  async function sendMessage(text = input) {
    const clean = text.trim();
    if (!clean || busy || !token) return;
    setMessages((current) => [...current, { role: "user", text: clean }]);
    setInput(""); setBusy(true);
    try {
      const response = await fetch(`${API_BASE}/v1/chat`, {
        method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ message: clean, conversation_id: conversationId || null })
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(body.detail?.message || body.detail || "Assistant service unavailable.");
      setConversationId(body.conversation_id);
      setMessages((current) => [...current, { role: "assistant", text: body.reply || "No response returned." }]);
      refreshConversations();
    } catch (error) {
      setMessages((current) => [...current, { role: "assistant", text: `Request failed: ${error instanceof Error ? error.message : "Unknown error"}` }]);
    } finally { setBusy(false); }
  }

  async function saveMemory(content: string) {
    const response = await fetch(`${API_BASE}/v1/memories`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
      body: JSON.stringify({ content, category: "conversation-note" })
    });
    if (response.ok) {
      const row = await response.json();
      setMemories((current) => [{ id: row.id, content, category: "conversation-note" }, ...current]);
    }
  }

  function refreshConversations() {
    if (!token) return;
    fetch(`${API_BASE}/v1/conversations`, { headers: { Authorization: `Bearer ${token}` } })
      .then((response) => response.ok ? response.json() : [])
      .then(setConversations);
  }

  async function loadConversation(id: string) {
    setConversationId(id);
    const response = await fetch(`${API_BASE}/v1/conversations/${id}/messages`, { headers: { Authorization: `Bearer ${token}` } });
    if (!response.ok) return;
    const rows = await response.json();
    setMessages(rows.map((row: { role: "user" | "assistant"; content: string }) => ({ role: row.role, text: row.content })));
  }

  function stopVoice() {
    listeningRef.current = false; awaitingReply.current = false; turnFinished.current = false; pendingSpeech.current = 0; setListening(false);
    recognition.current?.stop(); recognition.current = null;
    voiceSocket.current?.close(); voiceSocket.current = null;
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  }

  function resumeVoiceInput() {
    if (listeningRef.current && !awaitingReply.current && recognition.current) {
      try { recognition.current.start(); } catch {}
    }
  }

  async function startVoice() {
    const browser = window as Window & { SpeechRecognition?: SpeechRecognitionCtor; webkitSpeechRecognition?: SpeechRecognitionCtor };
    const SpeechRecognition = browser.SpeechRecognition || browser.webkitSpeechRecognition;
    if (!SpeechRecognition) { setVoiceSupported(false); return; }

    const socket = new WebSocket(WS_BASE + "/v1/voice");
    voiceSocket.current = socket;

    function queueSpeech(text: string) {
      if (!speechEnabledRef.current || !text.trim() || !("speechSynthesis" in window)) return;
      const utterance = new SpeechSynthesisUtterance(text.trim());
      utterance.rate = 1;
      utterance.pitch = 0.96;
      pendingSpeech.current += 1;
      utterance.onend = () => {
        pendingSpeech.current = Math.max(0, pendingSpeech.current - 1);
        if (turnFinished.current && pendingSpeech.current === 0) {
          awaitingReply.current = false;
          resumeVoiceInput();
        }
      };
      window.speechSynthesis.speak(utterance);
    }

    function finishTurn() {
      turnFinished.current = true;
      if (pendingSpeech.current === 0) {
        awaitingReply.current = false;
        resumeVoiceInput();
      }
    }

    socket.onopen = () => socket.send(JSON.stringify({ type: "auth", token }));
    socket.onmessage = (event) => {
      const packet = JSON.parse(event.data);
      if (packet.type === "session.status" && packet.status === "authenticated") {
        listeningRef.current = true;
        setListening(true);
        const engine = new SpeechRecognition();
        engine.lang = navigator.language || "en-US";
        engine.interimResults = false;
        engine.continuous = true;
        engine.onresult = (resultEvent) => {
          const transcript = resultEvent.results?.[resultEvent.results.length - 1]?.[0]?.transcript?.trim();
          if (!transcript || voiceSocket.current?.readyState !== WebSocket.OPEN) return;
          awaitingReply.current = true;
          turnFinished.current = false;
          engine.stop();
          setMessages((current) => [...current, { role: "user", text: transcript }, { role: "assistant", text: "" }]);
          socket.send(JSON.stringify({ type: "user.transcript", text: transcript, conversation_id: conversationId || null }));
        };
        engine.onerror = () => {
          if (listeningRef.current) { setVoiceSupported(false); stopVoice(); }
        };
        engine.onend = () => {
          if (listeningRef.current && !awaitingReply.current && recognition.current) {
            try { recognition.current.start(); } catch {}
          }
        };
        recognition.current = engine;
        engine.start();
      } else if (packet.type === "assistant.start") {
        awaitingReply.current = true;
        turnFinished.current = false;
        setConversationId(packet.conversation_id);
        voiceBuffer.current = "";
      } else if (packet.type === "assistant.delta") {
        voiceBuffer.current += packet.text;
        setMessages((current) => {
          const next = [...current];
          const last = next[next.length - 1];
          if (last?.role === "assistant") next[next.length - 1] = { role: "assistant", text: last.text + packet.text };
          return next;
        });
        if (/[.!?。！？]\s*$/.test(voiceBuffer.current)) {
          queueSpeech(voiceBuffer.current);
          voiceBuffer.current = "";
        }
      } else if (packet.type === "assistant.done") {
        if (voiceBuffer.current.trim()) queueSpeech(voiceBuffer.current);
        voiceBuffer.current = "";
        setConversationId(packet.conversation_id);
        refreshConversations();
        finishTurn();
      } else if (packet.type === "error") {
        setMessages((current) => [...current, { role: "assistant", text: packet.message || "Voice session error." }]);
        voiceBuffer.current = "";
        finishTurn();
      }
    };
    socket.onerror = () => {
      setVoiceSupported(false);
      stopVoice();
    };
    socket.onclose = () => {
      listeningRef.current = false;
      setListening(false);
    };
  }

  function toggleVoice() {
    if (listening || voiceSocket.current) stopVoice();
    else void startVoice();
  }

  return (
    <main className="shell">
      <div className="grid-glow" />
      <header className="topbar">
        <a className="brand" href="/" aria-label="M.U.V.O.R.N home">
          <span className="brand-mark"><span /></span>
          <span><b>M.U.V.O.R.N</b><small>UNIFIED INTELLIGENCE SYSTEM</small></span>
        </a>
        <div className="top-status"><span className="pulse" /> {authenticated ? "AUTHENTICATED SESSION" : "SECURE SIGN-IN"} <i /> v0.3</div>
        {authenticated && <div className="header-actions"><button className="icon-button" title="Pair another device" onClick={() => void createPairCode()}><Link2 size={17} /></button><button className="icon-button" title="Sign out" onClick={logout}><LogOut size={18} /></button></div>}
      </header>

      {!authenticated ? (
        <section className="auth-wrap">
          <div className="auth-card">
            <div className="eyebrow"><span /> IDENTITY VERIFICATION</div>
            <h1>{authMode === "login" ? <>Welcome <em>back.</em></> : authMode === "bootstrap" ? <>Initialize <em>owner.</em></> : <>Pair a <em>device.</em></>}</h1>
            <p>Your M.U.V.O.R.N server. Your account. Your memory.</p>
            <form className="auth-form" onSubmit={authenticate}>
              {authMode === "bootstrap" && <input value={setupKey} onChange={(e) => setSetupKey(e.target.value)} type="password" placeholder="One-time server setup key" minLength={16} required />}
              {authMode === "pair" ? (
                <input value={pairInput} onChange={(e) => setPairInput(e.target.value.replace(/\\D/g, "").slice(0, 8))} inputMode="numeric" placeholder="8-digit pairing code" minLength={8} maxLength={8} required />
              ) : (
                <>
                  <input value={username} onChange={(e) => setUsername(e.target.value)} placeholder="Username" autoComplete="username" minLength={3} required />
                  <input value={password} onChange={(e) => setPassword(e.target.value)} type="password" placeholder="Password (12+ characters)" autoComplete={authMode === "login" ? "current-password" : "new-password"} minLength={authMode === "bootstrap" ? 12 : 1} required />
                </>
              )}
              {authError && <div className="auth-error">{authError}</div>}
              <button className="auth-submit" disabled={authBusy}>{authBusy ? "VERIFYING..." : authMode === "login" ? "SIGN IN" : authMode === "bootstrap" ? "CREATE OWNER ACCOUNT" : "PAIR THIS DEVICE"}</button>
            </form>
            {authMode !== "pair" && <button className="auth-switch" onClick={() => { setAuthMode(authMode === "login" ? "bootstrap" : "login"); setAuthError(""); }}>
              {authMode === "login" ? "First-time setup? Create owner account" : "Already configured? Sign in"}
            </button>}
            {authMode === "pair" && <button className="auth-switch" onClick={() => { setAuthMode("login"); setAuthError(""); }}>Return to sign in</button>}
            {authMode !== "pair" && <button className="auth-switch" onClick={() => { setAuthMode("pair"); setAuthError(""); }}>Pair this device using a code</button>}
            <small className="auth-note">{authMode === "pair" ? "Generate a temporary pairing code from an already signed-in device. Codes expire after five minutes." : "Owner creation works once only and requires a server-side setup key."}</small>
          </div>
        </section>
      ) : (
        <section className="workspace">
          <aside className="rail">
            <div className="rail-label">SYSTEM</div>
            <div className="rail-item active"><Zap size={17} /><span>Core</span></div>
            <div className="rail-item"><AudioLines size={17} /><span>Voice</span></div>
            <div className="rail-item"><Cpu size={17} /><span>Modules</span></div>
            <div className="rail-label history-label">MEMORY SYNC</div>
            <div className="history-list">
              {conversations.slice(0, 8).map((item) => <button key={item.id} className={conversationId === item.id ? "history-item selected" : "history-item"} onClick={() => void loadConversation(item.id)}>{item.title}</button>)}
            </div>
            <div className="rail-label history-label">SAVED MEMORY · {memories.length}</div>
            <div className="history-list memory-list">
              {memories.slice(0, 6).map((item) => <div className="memory-item" key={item.id}>{item.content}</div>)}
            </div>
            <div className="rail-bottom"><ShieldCheck size={17} /><span>Private account</span></div>
          </aside>
          <section className="main-panel">
            <div className="hero">
              <div className="eyebrow"><span /> PERSONAL INTELLIGENCE // INTERFACE 01</div>
              <h1>At your <em>command.</em></h1>
              <p>A unified interface for thought, voice, and action.</p>
            </div>
            <div className="core-stage" aria-label="Animated M.U.V.O.R.N intelligence core">
              <div className="core-readout left-readout"><small>NEURAL LINK</small><b>{listening ? "LISTENING" : "STANDBY"}</b><small>LIVE SESSION</small></div>
              <div className="core">
                <div className="orbit orbit-one" /><div className="orbit orbit-two" /><div className="orbit orbit-three" />
                <div className="core-inner"><div className="core-star">M</div><span className="core-caption">M.U.V.O.R.N</span></div>
                <div className="orbit-dot dot-a" /><div className="orbit-dot dot-b" /><div className="orbit-dot dot-c" />
              </div>
              <div className="core-readout right-readout"><small>VOICE ENGINE</small><b>{voiceSupported ? "BROWSER SPEECH" : "NOT SUPPORTED"}</b><small>MODEL — {service}</small></div>
            </div>
            <div className="metrics">
              <div><span><Wifi size={14} /> CONNECTION</span><b>{service}</b></div>
              <div><span><Cpu size={14} /> REASONING CORE</span><b>SELF-HOSTED MODEL</b></div>
              <div><span><AudioLines size={14} /> SPEECH INPUT</span><b>{voiceSupported ? "VOICE PERMISSION REQUIRED" : "NOT SUPPORTED HERE"}</b></div>
            </div>
            <section className="console">
              <div className="console-head"><div><span className="live-dot" /> COMMAND CHANNEL</div><small>AUTHENTICATED · PRIVATE HISTORY</small></div>
              <div className="messages" ref={feed}>
                {messages.map((message, index) => <article className={`message ${message.role}`} key={index}><span>{message.role === "assistant" ? "M.U.V.O.R.N" : "YOU"}</span><p>{message.text || " "}</p>{message.role === "user" && <button className="save-memory" title="Save this message to long-term memory" onClick={() => void saveMemory(message.text)}><Bookmark size={12} /> SAVE MEMORY</button>}</article>)}
                {busy && <div className="thinking"><span /><span /><span /> PROCESSING REQUEST</div>}
              </div>
              <form className="composer" onSubmit={(event) => { event.preventDefault(); void sendMessage(); }}>
                <button type="button" className={`mic-button ${listening ? "recording" : ""}`} onClick={toggleVoice} aria-label={listening ? "Stop voice input" : "Start voice input"}>{listening ? <MicOff size={19} /> : <Mic size={19} />}</button>
                <input value={input} onChange={(event) => setInput(event.target.value)} placeholder="Transmit a command..." aria-label="Message M.U.V.O.R.N" />
                <button type="button" className={`mic-button ${speechEnabled ? "recording" : ""}`} onClick={() => setSpeechEnabled((value) => !value)} aria-label={speechEnabled ? "Disable spoken replies" : "Enable spoken replies"}>{speechEnabled ? <Volume2 size={18} /> : <VolumeX size={18} />}</button>
                <button className="send-button" type="submit" disabled={busy || !input.trim()} aria-label="Send message"><Send size={18} /></button>
              </form>
              <div className="console-foot">LIVE VOICE USES BROWSER SPEECH RECOGNITION + SERVER TOKEN STREAMING <span>ENTER TO TRANSMIT</span></div>
            </section>
            <footer>M.U.V.O.R.N // INDEPENDENT INTELLIGENCE PLATFORM <span>BUILT FOR EVERY SCREEN</span></footer>
          </section>
        </section>
      )}
      {pairDisplay && authenticated && <div className="pair-toast"><button onClick={() => setPairDisplay("")} aria-label="Close pairing code">×</button><small>ONE-TIME DEVICE PAIRING CODE · 5 MINUTES</small><strong>{pairDisplay}</strong><span>Enter this code on the device you want to connect.</span></div>}
    </main>
  );
}
