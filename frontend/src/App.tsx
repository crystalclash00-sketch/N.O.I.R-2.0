import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import { Activity, ArrowUp, Brain, Check, ChevronDown, Command, LogOut, Menu, MessageSquare, Plus, Send, Settings2, ShieldCheck, Sparkles, Trash2, X } from "lucide-react";

type User = { id: number; email: string; is_active: boolean };
type Conversation = { id: number; title: string; created_at: string; updated_at: string };
type Message = { id: number; conversation_id: number; role: "user" | "assistant"; content: string; created_at: string };
type Memory = { id: number; category: string; content: string; created_at: string; updated_at: string };

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "");
const tokenKey = "noir.access-token";

async function request<T>(path: string, token: string | null, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body) headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, { ...init, headers });
  } catch {
    throw new Error("Cannot reach N.O.I.R. server. Check your connection.");
  }
  if (!response.ok) {
    let detail = "Request failed.";
    try { const body = await response.json(); detail = body.detail || detail; } catch { /* no response body */ }
    throw new Error(detail);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export default function App() {
  const [token, setToken] = useState<string | null>(() => sessionStorage.getItem(tokenKey));
  const [user, setUser] = useState<User | null>(null);
  const [authMode, setAuthMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [authBusy, setAuthBusy] = useState(false);
  const [authError, setAuthError] = useState("");
  const [activeTab, setActiveTab] = useState<"chat" | "memory">("chat");
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeConversation, setActiveConversation] = useState<number | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [memories, setMemories] = useState<Memory[]>([]);
  const [draft, setDraft] = useState("");
  const [memoryDraft, setMemoryDraft] = useState("");
  const [memoryCategory, setMemoryCategory] = useState("preference");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [showMemoryForm, setShowMemoryForm] = useState(false);
  const endRef = useRef<HTMLDivElement>(null);

  const signOut = useCallback(() => {
    if (token) void request("/api/user/logout", token, { method: "POST" }).catch(() => undefined);
    sessionStorage.removeItem(tokenKey);
    setToken(null); setUser(null); setConversations([]); setMessages([]); setMemories([]);
    setActiveConversation(null); setError("");
  }, [token]);

  const loadWorkspace = useCallback(async (auth: string) => {
    const [me, chats, notes] = await Promise.all([
      request<User>("/api/user/me", auth),
      request<Conversation[]>("/api/conversations", auth),
      request<Memory[]>("/api/memory", auth),
    ]);
    setUser(me); setConversations(chats); setMemories(notes);
    if (activeConversation && chats.some(c => c.id === activeConversation)) {
      const history = await request<Message[]>(`/api/conversations/${activeConversation}/messages`, auth);
      setMessages(history);
    } else if (chats.length) {
      setActiveConversation(chats[0].id);
      const history = await request<Message[]>(`/api/conversations/${chats[0].id}/messages`, auth);
      setMessages(history);
    } else {
      setActiveConversation(null); setMessages([]);
    }
  }, [activeConversation]);

  useEffect(() => {
    if (!token) { setLoading(false); return; }
    let alive = true;
    setLoading(true);
    Promise.all([
      request<User>("/api/user/me", token),
      request<Conversation[]>("/api/conversations", token),
      request<Memory[]>("/api/memory", token),
    ]).then(async ([me, chats, notes]) => {
      if (!alive) return;
      setUser(me); setConversations(chats); setMemories(notes);
      if (chats.length) {
        setActiveConversation(chats[0].id);
        const history = await request<Message[]>(`/api/conversations/${chats[0].id}/messages`, token);
        if (alive) setMessages(history);
      }
    }).catch(() => { if (alive) signOut(); }).finally(() => { if (alive) setLoading(false); });
    return () => { alive = false; };
  }, [token, signOut]);

  useEffect(() => { endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [messages, busy]);

  async function handleAuth(event: FormEvent) {
    event.preventDefault(); setAuthBusy(true); setAuthError("");
    try {
      if (authMode === "register") {
        await request("/api/user/register", null, { method: "POST", body: JSON.stringify({ email, password }) });
      }
      const result = await request<{ access_token: string }>("/api/user/login", null, {
        method: "POST", body: JSON.stringify({ email, password }),
      });
      sessionStorage.setItem(tokenKey, result.access_token);
      setToken(result.access_token); setPassword("");
    } catch (err) { setAuthError(err instanceof Error ? err.message : "Unable to sign in."); }
    finally { setAuthBusy(false); }
  }

  async function selectConversation(id: number) {
    if (!token) return;
    setActiveConversation(id); setSidebarOpen(false); setError("");
    try { setMessages(await request<Message[]>(`/api/conversations/${id}/messages`, token)); }
    catch (err) { setError(err instanceof Error ? err.message : "Could not load conversation."); }
  }

  async function newConversation() {
    if (!token) return;
    setActiveConversation(null); setMessages([]); setActiveTab("chat"); setSidebarOpen(false);
  }

  async function sendMessage(event: FormEvent) {
    event.preventDefault();
    const text = draft.trim();
    if (!text || !token || busy) return;
    setDraft(""); setError(""); setBusy(true);
    const optimistic: Message = { id: Date.now(), conversation_id: activeConversation || 0, role: "user", content: text, created_at: new Date().toISOString() };
    setMessages(previous => [...previous, optimistic]);
    try {
      const result = await request<{ conversation_id: number; reply: string }>("/api/chat", token, {
        method: "POST", body: JSON.stringify({ message: text, conversation_id: activeConversation }),
      });
      setActiveConversation(result.conversation_id);
      const [history, chats] = await Promise.all([
        request<Message[]>(`/api/conversations/${result.conversation_id}/messages`, token),
        request<Conversation[]>("/api/conversations", token),
      ]);
      setMessages(history); setConversations(chats);
    } catch (err) {
      setError(err instanceof Error ? err.message : "N.O.I.R. could not complete that request.");
    } finally { setBusy(false); }
  }

  async function saveMemory(event: FormEvent) {
    event.preventDefault();
    if (!token || !memoryDraft.trim()) return;
    setError("");
    try {
      const created = await request<Memory>("/api/memory", token, {
        method: "POST", body: JSON.stringify({ category: memoryCategory, content: memoryDraft.trim() }),
      });
      setMemories(current => [created, ...current]); setMemoryDraft(""); setShowMemoryForm(false);
    } catch (err) { setError(err instanceof Error ? err.message : "Could not save memory."); }
  }

  async function deleteMemory(id: number) {
    if (!token) return;
    try {
      await request(`/api/memory/${id}`, token, { method: "DELETE" });
      setMemories(current => current.filter(item => item.id !== id));
    } catch (err) { setError(err instanceof Error ? err.message : "Could not delete memory."); }
  }

  if (loading) return <div className="boot-screen"><div className="orb orb-large" /><span>INITIALIZING N.O.I.R.</span></div>;

  if (!token || !user) return (
    <main className="auth-screen">
      <div className="auth-brand"><div className="brand-orb"><span /></div><div><strong>N.O.I.R.</strong><small>PERSONAL INTELLIGENCE</small></div></div>
      <section className="auth-card">
        <div className="eyebrow"><span className="status-dot" /> SECURE ACCESS</div>
        <h1>{authMode === "login" ? "Welcome back." : "Create your space."}</h1>
        <p className="muted">A quieter, smarter way to manage your day.</p>
        <form onSubmit={handleAuth} className="auth-form">
          <label>Email address<input type="email" autoComplete="email" value={email} onChange={e => setEmail(e.target.value)} placeholder="you@example.com" required /></label>
          <label>Password<input type="password" autoComplete={authMode === "login" ? "current-password" : "new-password"} minLength={authMode === "register" ? 12 : 1} value={password} onChange={e => setPassword(e.target.value)} placeholder={authMode === "register" ? "At least 12 characters" : "Your password"} required /></label>
          {authError && <div className="error-banner">{authError}</div>}
          <button className="primary-button" disabled={authBusy}>{authBusy ? "Please wait…" : authMode === "login" ? "Sign in" : "Create account"} <ArrowUp size={16} /></button>
        </form>
        <button className="text-button" onClick={() => { setAuthMode(authMode === "login" ? "register" : "login"); setAuthError(""); }}>
          {authMode === "login" ? "New to N.O.I.R.? Create an account" : "Already have an account? Sign in"}
        </button>
        <div className="auth-foot"><ShieldCheck size={14} /> Your account and saved memories are private.</div>
      </section>
      <div className="auth-bottom">N.O.I.R. 2.0 <span>•</span> PRIVATE BY DESIGN</div>
    </main>
  );

  return (
    <div className="app-shell">
      <aside className={`sidebar ${sidebarOpen ? "sidebar-open" : ""}`}>
        <div className="sidebar-top">
          <div className="brand-lockup"><div className="brand-orb small-orb"><span /></div><div><strong>N.O.I.R.</strong><small>PERSONAL INTELLIGENCE</small></div></div>
          <button className="icon-button close-sidebar" aria-label="Close menu" onClick={() => setSidebarOpen(false)}><X size={18} /></button>
        </div>
        <button className="new-chat" onClick={newConversation}><Plus size={17} /> New conversation</button>
        <div className="nav-label">WORKSPACE</div>
        <button className={`nav-item ${activeTab === "chat" ? "selected" : ""}`} onClick={() => { setActiveTab("chat"); setSidebarOpen(false); }}><MessageSquare size={17} /> Conversations</button>
        <button className={`nav-item ${activeTab === "memory" ? "selected" : ""}`} onClick={() => { setActiveTab("memory"); setSidebarOpen(false); }}><Brain size={17} /> Personal memory <span className="nav-count">{memories.length}</span></button>
        <div className="nav-label history-label">RECENT</div>
        <div className="conversation-list">
          {conversations.map(item => <button key={item.id} className={`conversation-link ${activeConversation === item.id && activeTab === "chat" ? "active" : ""}`} onClick={() => { void selectConversation(item.id); setActiveTab("chat"); }}><MessageSquare size={14} /><span>{item.title}</span></button>)}
          {!conversations.length && <p className="empty-hint">Your conversations will appear here.</p>}
        </div>
        <div className="sidebar-footer">
          <div className="user-avatar">{user.email.slice(0, 1).toUpperCase()}</div>
          <div className="user-meta"><strong>{user.email.split("@")[0]}</strong><small>{user.email}</small></div>
          <button className="icon-button" aria-label="Sign out" onClick={signOut}><LogOut size={17} /></button>
        </div>
      </aside>

      {sidebarOpen && <button className="sidebar-scrim" aria-label="Close navigation" onClick={() => setSidebarOpen(false)} />}
      <main className="main-panel">
        <header className="topbar">
          <div className="topbar-left">
            <button className="icon-button mobile-menu" aria-label="Open menu" onClick={() => setSidebarOpen(true)}><Menu size={19} /></button>
            <div className="breadcrumb">N.O.I.R. <span>/</span> {activeTab === "chat" ? "Workspace" : "Personal memory"}</div>
          </div>
          <div className="topbar-right"><span className="connection"><i /> PRIVATE SESSION</span><button className="icon-button settings-button" aria-label="Account settings" title="Account settings"><Settings2 size={18} /></button></div>
        </header>

        {activeTab === "chat" ? (
          <section className="chat-layout">
            <div className="chat-heading">
              <div><div className="eyebrow"><Sparkles size={13} /> YOUR AI ASSISTANT</div><h1>{activeConversation ? conversations.find(c => c.id === activeConversation)?.title || "Conversation" : "What’s on your mind?"}</h1><p className="muted">Clear thinking. Useful answers. One conversation at a time.</p></div>
              <div className="mini-orb"><div className="orb-ring" /><div className="orb-core" /></div>
            </div>
            <div className="message-scroll">
              {!messages.length && <div className="welcome-state"><div className="orb orb-medium"><span /></div><h2>Ready when you are.</h2><p>Ask a question, work through an idea, or plan your next step.</p><div className="suggestion-row"><button onClick={() => setDraft("Help me organize my priorities for today.")}>Plan my day <ArrowUp size={13} /></button><button onClick={() => setDraft("Help me understand a difficult topic.")}>Learn something <ArrowUp size={13} /></button><button onClick={() => setDraft("Help me brainstorm a project idea.")}>Explore an idea <ArrowUp size={13} /></button></div></div>}
              {messages.map(message => <article key={message.id} className={`message-row ${message.role}`}><div className={message.role === "assistant" ? "message-avatar ai-avatar" : "message-avatar user-message-avatar"}>{message.role === "assistant" ? <Sparkles size={15} /> : user.email.slice(0, 1).toUpperCase()}</div><div className="message-body"><div className="message-author">{message.role === "assistant" ? "N.O.I.R." : "YOU"}</div><p>{message.content}</p></div></article>)}
              {busy && <article className="message-row assistant"><div className="message-avatar ai-avatar"><Sparkles size={15} /></div><div className="message-body"><div className="message-author">N.O.I.R.</div><div className="typing"><i /><i /><i /></div></div></article>}
              <div ref={endRef} />
            </div>
            {error && <div className="inline-error"><span>{error}</span><button onClick={() => setError("")}><X size={15} /></button></div>}
            <form className="composer" onSubmit={sendMessage}>
              <textarea value={draft} onChange={e => setDraft(e.target.value)} onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); void sendMessage(e as unknown as FormEvent); } }} placeholder="Message N.O.I.R. — English, বাংলা, or Banglish…" rows={1} />
              <div className="composer-bottom"><span><Command size={12} /> Enter to send · Shift + Enter for new line</span><button type="submit" className="send-button" disabled={!draft.trim() || busy} aria-label="Send message">{busy ? <Activity size={17} /> : <Send size={16} />}</button></div>
            </form>
            <p className="disclaimer">N.O.I.R. can make mistakes. Verify important information.</p>
          </section>
        ) : (
          <section className="memory-layout">
            <div className="memory-heading"><div className="eyebrow"><Brain size={13} /> PERSONAL CONTEXT</div><h1>Your memory.</h1><p className="muted">Notes you choose to save. Only your account can access them.</p><button className="primary-button memory-add" onClick={() => setShowMemoryForm(value => !value)}><Plus size={16} /> Add memory</button></div>
            {showMemoryForm && <form className="memory-form" onSubmit={saveMemory}><div className="memory-form-head"><strong>Save a memory</strong><button type="button" className="icon-button" onClick={() => setShowMemoryForm(false)}><X size={16} /></button></div><select value={memoryCategory} onChange={e => setMemoryCategory(e.target.value)}><option value="preference">Preference</option><option value="project">Project</option><option value="instruction">Instruction</option><option value="personal">Personal note</option></select><textarea value={memoryDraft} onChange={e => setMemoryDraft(e.target.value)} placeholder="What should N.O.I.R. remember?" maxLength={2000} required /><button className="primary-button" disabled={!memoryDraft.trim()}><Check size={15} /> Save memory</button></form>}
            {error && <div className="inline-error"><span>{error}</span><button onClick={() => setError("")}><X size={15} /></button></div>}
            <div className="memory-list">{memories.map(item => <article className="memory-card" key={item.id}><div className="memory-icon"><Brain size={17} /></div><div className="memory-content"><span className="memory-category">{item.category}</span><p>{item.content}</p><small>Saved {new Date(item.created_at).toLocaleDateString()}</small></div><button className="icon-button delete-memory" aria-label="Delete memory" onClick={() => void deleteMemory(item.id)}><Trash2 size={16} /></button></article>)}{!memories.length && <div className="memory-empty"><Brain size={24} /><h3>No saved memories yet</h3><p>Add details you want N.O.I.R. to use as context in future conversations.</p></div>}</div>
            <div className="privacy-note"><ShieldCheck size={17} /><span><strong>Your memory, your control.</strong> You can edit or delete saved notes at any time. Automatic memory extraction is not enabled yet.</span></div>
          </section>
        )}
        <nav className="mobile-nav"><button className={activeTab === "chat" ? "active" : ""} onClick={() => setActiveTab("chat")}><MessageSquare size={18} /><span>Chat</span></button><button className={activeTab === "memory" ? "active" : ""} onClick={() => setActiveTab("memory")}><Brain size={18} /><span>Memory</span></button><button onClick={signOut}><LogOut size={18} /><span>Sign out</span></button></nav>
      </main>
    </div>
  );
}
