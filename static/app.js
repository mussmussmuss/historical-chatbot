/* 역사의 대화 — 프론트엔드 (API 키 없음). 대화 히스토리는 브라우저가 유지합니다. */

const selectView = document.getElementById("select-view");
const chatView = document.getElementById("chat-view");
const figureRail = document.getElementById("figure-rail");
const selectHint = document.getElementById("select-hint");
const transcript = document.getElementById("transcript");
const composer = document.getElementById("composer");
const messageInput = document.getElementById("message-input");
const sendBtn = document.getElementById("send-btn");
const backBtn = document.getElementById("back-btn");
const figureNameEl = document.getElementById("figure-name");
const figureMetaEl = document.getElementById("figure-meta");

let currentFigure = null;
/** @type {{role: string, content: string}[]} user/assistant turns only */
let history = [];
let busy = false;

function setBusy(state) {
  busy = state;
  sendBtn.disabled = state;
  messageInput.disabled = state;
}

function showChat() {
  selectView.classList.add("hidden");
  chatView.classList.remove("hidden");
  messageInput.focus();
}

function showSelect() {
  chatView.classList.add("hidden");
  selectView.classList.remove("hidden");
  transcript.innerHTML = "";
  messageInput.value = "";
}

function appendBubble(role, text, pending = false) {
  const wrap = document.createElement("article");
  wrap.className = `bubble ${role}${pending ? " pending" : ""}`;

  const who = document.createElement("p");
  who.className = "who";
  who.textContent = role === "user" ? "나" : currentFigure?.name || "상대";

  const body = document.createElement("p");
  body.className = "body";
  body.textContent = text;

  wrap.append(who, body);
  transcript.appendChild(wrap);
  transcript.scrollTop = transcript.scrollHeight;
  return wrap;
}

function renderFigures(figures) {
  figureRail.innerHTML = "";
  figures.forEach((fig, index) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "figure-option";
    btn.setAttribute("role", "option");
    btn.style.animationDelay = `${0.08 + index * 0.06}s`;
    btn.style.animation = `rise-in 0.7s cubic-bezier(0.22, 1, 0.36, 1) both`;
    btn.innerHTML = `
      <span class="name">${fig.name}</span>
      <span class="era">${fig.era}</span>
      <span class="en">${fig.name_en} · ${fig.subtitle}</span>
    `;
    btn.addEventListener("click", () => startSession(fig.id));
    figureRail.appendChild(btn);
  });
}

async function loadFigures() {
  try {
    const res = await fetch("/api/figures");
    if (!res.ok) throw new Error("목록을 불러오지 못했습니다.");
    const data = await res.json();
    renderFigures(data.figures);
  } catch (err) {
    selectHint.textContent = err.message || "서버에 연결할 수 없습니다.";
    selectHint.classList.add("error");
  }
}

async function startSession(figureId) {
  selectHint.textContent = "대화를 준비하는 중…";
  selectHint.classList.remove("error");
  try {
    const res = await fetch("/api/start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ figure_id: figureId }),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || "세션을 시작할 수 없습니다.");
    }
    const data = await res.json();
    currentFigure = data.figure;
    history = [];
    figureNameEl.textContent = currentFigure.name;
    figureMetaEl.textContent = `${currentFigure.name_en} · ${currentFigure.era}`;
    transcript.innerHTML = "";
    appendBubble(
      "assistant",
      `${currentFigure.name}님과의 대화가 열렸습니다. 궁금한 것을 물어보세요.`
    );
    showChat();
    selectHint.textContent = "인물을 고르면 대화가 시작됩니다.";
  } catch (err) {
    selectHint.textContent = err.message;
    selectHint.classList.add("error");
  }
}

function endSessionLocal() {
  currentFigure = null;
  history = [];
  showSelect();
}

composer.addEventListener("submit", async (e) => {
  e.preventDefault();
  if (busy || !currentFigure) return;

  const text = messageInput.value.trim();
  if (!text) return;

  messageInput.value = "";
  autoResize();
  appendBubble("user", text);
  const pending = appendBubble("assistant", "묵묵히 생각하고 있습니다…", true);
  setBusy(true);

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        figure_id: currentFigure.id,
        message: text,
        history,
      }),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(
        typeof data.detail === "string" ? data.detail : "응답을 받지 못했습니다."
      );
    }
    history.push({ role: "user", content: text });
    history.push({ role: "assistant", content: data.reply });
    pending.remove();
    appendBubble("assistant", data.reply);
  } catch (err) {
    pending.querySelector(".body").textContent =
      err.message || "잠시 후 다시 시도해 주세요.";
    pending.classList.remove("pending");
  } finally {
    setBusy(false);
    messageInput.focus();
  }
});

backBtn.addEventListener("click", () => {
  if (busy) return;
  endSessionLocal();
});

function autoResize() {
  messageInput.style.height = "auto";
  messageInput.style.height = `${Math.min(messageInput.scrollHeight, 128)}px`;
}

messageInput.addEventListener("input", autoResize);

messageInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    composer.requestSubmit();
  }
});

loadFigures();
