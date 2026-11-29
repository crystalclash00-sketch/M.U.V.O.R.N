import { useEffect, useRef, useState } from "react";
import { Activity, AudioLines, Cpu, Mic, MicOff, Send, ShieldCheck, Wifi, Zap, Volume2, VolumeX } from "lucide-react";

type Message = { role: "user" | "assistant"; text: string };
type SpeechRecognitionLike = {
  lang: string;
  interimResults: boolean;
  onresult: ((event: any) => void) | null;
  onerror: (() => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
};

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");

export default function App() {
  const [messages, setMessages] = useState<Message[]>([
    { role: "assistant", text: "M.U.V.O.R.N interface initialized. Configure a model provider on the server to enable AI reasoning." }
  ]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [listening, setListening] = useState(false);
  const [speechEnabled, setSpeechEnabled] = useState(false);
  const [service, setService] = useState("CHECKING");
  const [voiceSupported, setVoiceSupported] = useState(true);
  const recognition = useRef<SpeechRecognitionLike | null>(null);
  const feed = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let active = true;
    fetch(`${API_BASE}/v1/health`)
      .then((response) => response.ok ? response.json() : Promise.reject(new Error("API unavailable")))
      .then((data) => { if (active) setService(data.model_ready ? "ONLINE" : "API ONLINE · MODEL OFFLINE"); })
      .catch(() => { if (active) setService("API NOT CONNECTED"); });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    feed.current?.scrollTo({ top: feed.current.scrollHeight, behavior: "smooth" });
    const latest = messages[messages.length - 1];
    if (speechEnabled && latest?.role === "assistant" && "speechSynthesis" in window) {
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(latest.text);
      utterance.rate = 1;
      utterance.pitch = 0.96;
      window.speechSynthesis.speak(utterance);
    }
  }, [messages, speechEnabled]);

  async function sendMessage(text = input) {
    const clean = text.trim();
    if (!clean || busy) return;
    setMessages((current) => [...current, { role: "user", text: clean }]);
    setInput("");
    setBusy(true);
    try {
      const response = await fetch(`${API_BASE}/v1/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: clean })
      });
      const body = await response.json().catch(() => ({}));
      if (!response.ok) {
        const detail = body.detail?.message || body.detail || "The assistant service is not ready.";
        throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
      }
      setMessages((current) => [...current, { role: "assistant", text: body.reply || "The server returned no reply." }]);
    } catch (error) {
      setMessages((current) => [...current, {
        role: "assistant",
        text: `Connection status: ${error instanceof Error ? error.message : "Unknown error"}. The interface is running, but a configured AI model service is not available yet.`
      }]);
    } finally {
      setBusy(false);
    }
  }

  function toggleVoice() {
    const browser = window as Window & {
      SpeechRecognition?: new () => SpeechRecognitionLike;
      webkitSpeechRecognition?: new () => SpeechRecognitionLike;
    };
    if (listening) {
      recognition.current?.stop();
      setListening(false);
      return;
    }
    const SpeechRecognition = browser.SpeechRecognition || browser.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      setVoiceSupported(false);
      return;
    }
    const engine = new SpeechRecognition();
    engine.lang = navigator.language || "en-US";
    engine.interimResults = false;
    engine.onresult = (event) => {
      const transcript = event.results?.[0]?.[0]?.transcript;
      if (transcript) void sendMessage(transcript);
    };
    engine.onerror = () => setListening(false);
    engine.onend = () => setListening(false);
    recognition.current = engine;
    engine.start();
    setListening(true);
  }

  return (
    <main className="shell">
      <div className="grid-glow" />
      <header className="topbar">
        <a className="brand" href="/" aria-label="M.U.V.O.R.N home">
          <span className="brand-mark"><span /></span>
          <span><b>M.U.V.O.R.N</b><small>UNIFIED INTELLIGENCE SYSTEM</small></span>
        </a>
        <div className="top-status"><span className="pulse" /> SECURE INTERFACE <i /> v0.1 FOUNDATION</div>
        <button className="icon-button" title="System activity"><Activity size={18} /></button>
      </header>

      <section className="workspace">
        <aside className="rail">
          <div className="rail-label">SYSTEM</div>
          <div className="rail-item active"><Zap size={17} /><span>Core</span></div>
          <div className="rail-item"><AudioLines size={17} /><span>Voice</span></div>
          <div className="rail-item"><Cpu size={17} /><span>Modules</span></div>
          <div className="rail-bottom"><ShieldCheck size={17} /><span>Protected session</span></div>
        </aside>

        <section className="main-panel">
          <div className="hero">
            <div className="eyebrow"><span /> PERSONAL INTELLIGENCE // INTERFACE 01</div>
            <h1>At your <em>command.</em></h1>
            <p>A unified interface for thought, voice, and action.</p>
          </div>

          <div className="core-stage" aria-label="Animated M.U.V.O.R.N intelligence core">
            <div className="core-readout left-readout"><small>NEURAL LINK</small><b>STANDBY</b><small>LATENCY — -- MS</small></div>
            <div className="core">
              <div className="orbit orbit-one" /><div className="orbit orbit-two" /><div className="orbit orbit-three" />
              <div className="core-inner"><div className="core-star">M</div><span className="core-caption">M.U.V.O.R.N</span></div>
              <div className="orbit-dot dot-a" /><div className="orbit-dot dot-b" /><div className="orbit-dot dot-c" />
            </div>
            <div className="core-readout right-readout"><small>VOICE ENGINE</small><b>READY TO PAIR</b><small>MODEL — NOT CONFIGURED</small></div>
          </div>

          <div className="metrics">
            <div><span><Wifi size={14} /> CONNECTION</span><b>{service}</b></div>
            <div><span><Cpu size={14} /> REASONING CORE</span><b>AWAITING MODEL</b></div>
            <div><span><AudioLines size={14} /> SPEECH INPUT</span><b>{voiceSupported ? "BROWSER SUPPORT CHECK" : "NOT SUPPORTED HERE"}</b></div>
          </div>

          <section className="console">
            <div className="console-head"><div><span className="live-dot" /> COMMAND CHANNEL</div><small>ENCRYPTION LAYER · CLIENT SIDE</small></div>
            <div className="messages" ref={feed}>
              {messages.map((message, index) => (
                <article className={`message ${message.role}`} key={index}>
                  <span>{message.role === "assistant" ? "M.U.V.O.R.N" : "YOU"}</span>
                  <p>{message.text}</p>
                </article>
              ))}
              {busy && <div className="thinking"><span /><span /><span /> PROCESSING REQUEST</div>}
            </div>
            <form className="composer" onSubmit={(event) => { event.preventDefault(); void sendMessage(); }}>
              <button type="button" className={`mic-button ${listening ? "recording" : ""}`} onClick={toggleVoice} aria-label={listening ? "Stop voice input" : "Start voice input"}>
                {listening ? <MicOff size={19} /> : <Mic size={19} />}
              </button>
              <input value={input} onChange={(event) => setInput(event.target.value)} placeholder="Transmit a command..." aria-label="Message M.U.V.O.R.N" />
              <button type="button" className={`mic-button ${speechEnabled ? "recording" : ""}`} onClick={() => setSpeechEnabled((value) => !value)} aria-label={speechEnabled ? "Disable spoken replies" : "Enable spoken replies"} title={speechEnabled ? "Disable spoken replies" : "Enable spoken replies"}>{speechEnabled ? <Volume2 size={18} /> : <VolumeX size={18} />}</button>
              <button className="send-button" type="submit" disabled={busy || !input.trim()} aria-label="Send message"><Send size={18} /></button>
            </form>
            <div className="console-foot">{voiceSupported ? "VOICE INPUT DEPENDS ON BROWSER SUPPORT AND PERMISSIONS" : "VOICE INPUT UNAVAILABLE IN THIS BROWSER"} <span>ENTER TO TRANSMIT</span></div>
          </section>
          <footer> M.U.V.O.R.N // INDEPENDENT INTELLIGENCE PLATFORM <span>BUILT FOR EVERY SCREEN</span></footer>
        </section>
      </section>
    </main>
  );
}
