/* ── State ──────────────────────────────────────────────────────────────── */
const API_BASE = "";
let currentSession = null;
let authToken = null;
let isLoading = false;
let lastChunks = [];
let sessions = JSON.parse(localStorage.getItem("ral_sessions") || "[]");

/* ── Init ───────────────────────────────────────────────────────────────── */
window.addEventListener("DOMContentLoaded", () => {
  authToken = localStorage.getItem("ral_token");
  const savedUser = localStorage.getItem("ral_user");
  if (authToken && savedUser) {
    closeAuth(savedUser);
  }
  renderSessions();
  // Start a fresh session
  newChat();
});

/* ── Auth ───────────────────────────────────────────────────────────────── */
function switchTab(tab) {
  document.getElementById("tabLogin").classList.toggle("active", tab === "login");
  document.getElementById("tabRegister").classList.toggle("active", tab === "register");
  document.getElementById("loginForm").style.display = tab === "login" ? "block" : "none";
  document.getElementById("registerForm").style.display = tab === "register" ? "block" : "none";
  setAuthMsg("", "");
}

function setAuthMsg(msg, type) {
  const el = document.getElementById("authMsg");
  el.textContent = msg;
  el.className = "auth-msg " + type;
}

async function doLogin() {
  const username = document.getElementById("loginUser").value.trim();
  const password = document.getElementById("loginPass").value;
  if (!username || !password) { setAuthMsg("Fill in all fields.", "error"); return; }
  try {
    const r = await fetch(`${API_BASE}/api/auth/login`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
    const data = await r.json();
    if (!r.ok) { setAuthMsg(data.detail?.error || "Login failed.", "error"); return; }
    authToken = data.access_token;
    localStorage.setItem("ral_token", authToken);
    localStorage.setItem("ral_user", username);
    closeAuth(username);
  } catch { setAuthMsg("Connection error.", "error"); }
}

async function doRegister() {
  const username = document.getElementById("regUser").value.trim();
  const email = document.getElementById("regEmail").value.trim();
  const password = document.getElementById("regPass").value;
  if (!username || !email || !password) { setAuthMsg("Fill in all fields.", "error"); return; }
  try {
    const r = await fetch(`${API_BASE}/api/auth/register`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, email, password }),
    });
    const data = await r.json();
    if (!r.ok) { setAuthMsg(data.detail || "Registration failed.", "error"); return; }
    setAuthMsg("Account created! Signing in…", "success");
    setTimeout(() => { document.getElementById("loginUser").value = username; switchTab("login"); }, 800);
  } catch { setAuthMsg("Connection error.", "error"); }
}

function continueAsGuest() {
  localStorage.removeItem("ral_token");
  localStorage.removeItem("ral_user");
  authToken = null;
  closeAuth("Guest");
}

function closeAuth(username) {
  document.getElementById("authModal").style.display = "none";
  document.getElementById("userBadge").textContent = username;
  document.getElementById("logoutBtn").style.display = username !== "Guest" ? "block" : "none";
}

function logout() {
  localStorage.removeItem("ral_token");
  localStorage.removeItem("ral_user");
  authToken = null;
  document.getElementById("authModal").style.display = "flex";
  document.getElementById("userBadge").textContent = "Guest";
  document.getElementById("logoutBtn").style.display = "none";
  setAuthMsg("", "");
}

/* ── Sessions ───────────────────────────────────────────────────────────── */
function generateSessionId() {
  return "sess_" + Math.random().toString(36).substr(2, 9) + "_" + Date.now().toString(36);
}

function newChat() {
  currentSession = generateSessionId();
  if (!sessions.includes(currentSession)) {
    sessions.unshift(currentSession);
    if (sessions.length > 20) sessions = sessions.slice(0, 20);
    localStorage.setItem("ral_sessions", JSON.stringify(sessions));
  }
  document.getElementById("headerSessionId").textContent = currentSession;
  renderSessions();
  clearMessages();
  showWelcome();
}

function switchSession(sid) {
  currentSession = sid;
  document.getElementById("headerSessionId").textContent = sid;
  renderSessions();
  clearMessages();
  // Load history from server
  loadSessionHistory(sid);
}

async function loadSessionHistory(sid) {
  try {
    const r = await fetch(`${API_BASE}/api/session/${sid}/history`);
    const data = await r.json();
    if (data.history && data.history.length > 0) {
      clearMessages();
      data.history.forEach(pair => {
        appendMessage("user", pair.user, pair.timestamp, []);
        appendMessage("assistant", pair.assistant, pair.timestamp, []);
      });
    } else {
      showWelcome();
    }
  } catch { showWelcome(); }
}

function renderSessions() {
  const list = document.getElementById("sessionsList");
  list.innerHTML = sessions.map(s => `
    <div class="session-item ${s === currentSession ? 'active' : ''}" onclick="switchSession('${s}')">
      <span>${s.replace("sess_", "").substr(0, 12)}…</span>
      <span style="font-size:10px;color:var(--text-muted)">⬤</span>
    </div>
  `).join("");
}

/* ── UI helpers ─────────────────────────────────────────────────────────── */
function clearMessages() {
  document.getElementById("messages").innerHTML = "";
}

function showWelcome() {
  document.getElementById("messages").innerHTML = `
    <div class="welcome">
      <div class="welcome-icon">
        <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <path d="M12 2L2 7l10 5 10-5-10-5z"/>
          <path d="M2 17l10 5 10-5"/>
          <path d="M2 12l10 5 10-5"/>
        </svg>
      </div>
      <h2>TrueAI Lab Assistant</h2>
      <p>Ask me anything about account management, billing, API keys, privacy, models, integrations, or troubleshooting.</p>
      <div class="suggestions">
        <button class="suggestion" onclick="sendSuggestion(this)">How do I reset my password?</button>
        <button class="suggestion" onclick="sendSuggestion(this)">What's included in the Pro plan?</button>
        <button class="suggestion" onclick="sendSuggestion(this)">How do I generate an API key?</button>
        <button class="suggestion" onclick="sendSuggestion(this)">How does RAG configuration work?</button>
      </div>
    </div>`;
}

function setStatus(state, text) {
  const dot = document.getElementById("statusDot");
  dot.className = "status-dot " + state;
  document.getElementById("statusText").textContent = text;
}

function autoResize(el) {
  el.style.height = "auto";
  el.style.height = Math.min(el.scrollHeight, 160) + "px";
}

function toggleSidebar() {
  const sidebar = document.getElementById("sidebar");
  const main = document.querySelector(".main");
  sidebar.classList.toggle("hidden");
  main.classList.toggle("expanded");
}

function sendSuggestion(btn) {
  document.getElementById("msgInput").value = btn.textContent;
  sendMessage();
}

/* ── Source Drawer ──────────────────────────────────────────────────────── */
function openDrawer(chunks) {
  lastChunks = chunks;
  const body = document.getElementById("drawerBody");
  body.innerHTML = chunks.map(c => `
    <div class="source-chunk">
      <div class="chunk-title">${escHtml(c.title)}</div>
      <div class="chunk-score">Similarity: ${(c.score * 100).toFixed(1)}% · ID: ${escHtml(c.chunk_id)}</div>
      <div class="score-bar"><div class="score-fill" style="width:${Math.round(c.score*100)}%"></div></div>
      <div class="chunk-preview">${escHtml(c.preview)}</div>
    </div>
  `).join("");
  document.getElementById("sourceDrawer").classList.add("open");
  document.getElementById("drawerOverlay").classList.add("open");
}

function closeDrawer() {
  document.getElementById("sourceDrawer").classList.remove("open");
  document.getElementById("drawerOverlay").classList.remove("open");
}

/* ── Message rendering ──────────────────────────────────────────────────── */
function appendMessage(role, content, timestamp, chunks) {
  const msgs = document.getElementById("messages");
  // Remove welcome if present
  const welcome = msgs.querySelector(".welcome");
  if (welcome) welcome.remove();

  const time = timestamp ? new Date(timestamp).toLocaleTimeString([], {hour:'2-digit', minute:'2-digit'}) : "";
  const isFallback = content.startsWith("I could not find") || content.startsWith("[DEMO MODE");
  const avatarLabel = role === "user" ? "U" : "AI";

  const metaHtml = role === "assistant" ? `
    <div class="msg-meta">
      <span class="msg-time">${time}</span>
      ${chunks && chunks.length > 0 ? `<button class="source-btn" onclick='openDrawer(${JSON.stringify(chunks)})'>📎 ${chunks.length} source${chunks.length>1?"s":""}</button>` : ""}
    </div>
  ` : `<div class="msg-meta"><span class="msg-time">${time}</span></div>`;

  const div = document.createElement("div");
  div.className = `msg ${role}`;
  div.innerHTML = `
    <div class="avatar">${avatarLabel}</div>
    <div>
      <div class="bubble ${isFallback ? 'fallback-msg' : ''}">${renderMarkdown(content)}</div>
      ${metaHtml}
    </div>
  `;
  msgs.appendChild(div);
  msgs.scrollTop = msgs.scrollHeight;
}

function showTyping() {
  const msgs = document.getElementById("messages");
  const div = document.createElement("div");
  div.className = "msg assistant";
  div.id = "typingMsg";
  div.innerHTML = `
    <div class="avatar">AI</div>
    <div class="bubble">
      <div class="typing-indicator">
        <span></span><span></span><span></span>
      </div>
    </div>`;
  msgs.appendChild(div);
  msgs.scrollTop = msgs.scrollHeight;
}

function hideTyping() {
  const el = document.getElementById("typingMsg");
  if (el) el.remove();
}

/* ── Simple Markdown renderer ───────────────────────────────────────────── */
function renderMarkdown(text) {
  return text
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/```([\s\S]*?)```/g, "<pre><code>$1</code></pre>")
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/\*(.+?)\*/g, "<em>$1</em>")
    .replace(/^#{1,3} (.+)$/gm, "<strong>$1</strong>")
    .replace(/^[-•] (.+)$/gm, "<li>$1</li>")
    .replace(/(<li>[\s\S]+<\/li>)/g, "<ul>$1</ul>")
    .replace(/\n\n/g, "</p><p>")
    .replace(/\n/g, "<br/>")
    .replace(/^(.+)$/, "<p>$1</p>");
}

function escHtml(str) {
  return String(str).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
}

/* ── Send message ───────────────────────────────────────────────────────── */
function handleKey(e) {
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendMessage(); }
}

async function sendMessage() {
  if (isLoading) return;
  const input = document.getElementById("msgInput");
  const message = input.value.trim();
  if (!message) return;

  input.value = "";
  input.style.height = "auto";
  isLoading = true;
  document.getElementById("sendBtn").disabled = true;
  setStatus("loading", "Thinking…");

  appendMessage("user", message, new Date().toISOString(), []);
  showTyping();

  try {
    const headers = { "Content-Type": "application/json" };
    if (authToken) headers["Authorization"] = `Bearer ${authToken}`;

    const r = await fetch(`${API_BASE}/api/chat`, {
      method: "POST",
      headers,
      body: JSON.stringify({ sessionId: currentSession, message }),
    });
    const data = await r.json();

    hideTyping();

    if (!r.ok) {
      const errMsg = data.detail || data.error || "Request failed.";
      appendMessage("assistant", `⚠️ Error: ${errMsg}`, new Date().toISOString(), []);
      setStatus("error", "Error");
    } else {
      appendMessage("assistant", data.reply, data.timestamp, data.chunks || []);
      setStatus("", "Ready");
      // Update meta
      document.getElementById("tokenInfo").textContent =
        data.tokensUsed ? `Tokens: ${data.tokensUsed}` : "RAG-grounded responses only";
      document.getElementById("chunkInfo").textContent =
        data.retrievedChunks ? `${data.retrievedChunks} chunk${data.retrievedChunks>1?"s":""} retrieved` : "";
    }
  } catch (err) {
    hideTyping();
    appendMessage("assistant", "⚠️ Network error. Is the server running?", new Date().toISOString(), []);
    setStatus("error", "Error");
  } finally {
    isLoading = false;
    document.getElementById("sendBtn").disabled = false;
  }
}
