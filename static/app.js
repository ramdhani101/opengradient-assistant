const messagesEl = document.getElementById("messages");
const chatForm = document.getElementById("chatForm");
const messageInput = document.getElementById("messageInput");
const sendBtn = document.getElementById("sendBtn");
const modelSelect = document.getElementById("modelSelect");
const settlementSelect = document.getElementById("settlementSelect");
const useMemory = document.getElementById("useMemory");
const statusPills = document.getElementById("statusPills");
const profileBox = document.getElementById("profileBox");
const refreshProfile = document.getElementById("refreshProfile");

let threadId = localStorage.getItem("og_thread_id") || null;

function appendMessage(role, text, meta = "") {
  const div = document.createElement("div");
  div.className = `msg ${role}`;
  div.textContent = text;
  if (meta) {
    const metaEl = document.createElement("div");
    metaEl.className = "msg-meta";
    metaEl.innerHTML = meta;
    div.appendChild(metaEl);
  }
  messagesEl.appendChild(div);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function setTyping(on) {
  const existing = document.getElementById("typingIndicator");
  if (on && !existing) {
    const el = document.createElement("div");
    el.id = "typingIndicator";
    el.className = "typing";
    el.textContent = "Inferensi TEE berjalan…";
    messagesEl.appendChild(el);
    messagesEl.scrollTop = messagesEl.scrollHeight;
  } else if (!on && existing) {
    existing.remove();
  }
}

async function loadConfig() {
  const res = await fetch("/api/config");
  const data = await res.json();

  modelSelect.innerHTML = "";
  for (const m of data.models) {
    const opt = document.createElement("option");
    opt.value = m.id;
    opt.textContent = m.label;
    modelSelect.appendChild(opt);
  }

  const pills = [];
  pills.push(
    data.demo_mode
      ? '<span class="pill warn">Mode Demo</span>'
      : '<span class="pill ok">Live</span>'
  );
  pills.push(
    data.llm_configured
      ? '<span class="pill ok">LLM ✓</span>'
      : '<span class="pill warn">LLM — set OG_PRIVATE_KEY</span>'
  );
  pills.push(
    data.memsync_configured
      ? '<span class="pill ok">MemSync ✓</span>'
      : '<span class="pill warn">MemSync — set MEMSYNC_API_KEY</span>'
  );
  statusPills.innerHTML = pills.join("");
}

async function loadProfile() {
  profileBox.textContent = "Memuat…";
  try {
    const res = await fetch("/api/profile");
    const data = await res.json();
    const bio = data.user_bio || "Belum ada profil.";
    const insights = (data.insights || []).slice(0, 3).join(" · ");
    profileBox.innerHTML = `<strong>${escapeHtml(bio)}</strong>${
      insights ? `<br><span style="opacity:0.8">${escapeHtml(insights)}</span>` : ""
    }${data.demo ? '<br><em>Demo lokal</em>' : ""}`;
  } catch {
    profileBox.textContent = "Gagal memuat profil.";
  }
}

function escapeHtml(s) {
  const d = document.createElement("div");
  d.textContent = s;
  return d.innerHTML;
}

chatForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const text = messageInput.value.trim();
  if (!text) return;

  appendMessage("user", text);
  messageInput.value = "";
  sendBtn.disabled = true;
  setTyping(true);

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message: text,
        thread_id: threadId,
        model: modelSelect.value,
        settlement_mode: settlementSelect.value,
        use_memory: useMemory.checked,
      }),
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || res.statusText);
    }

    const data = await res.json();
    threadId = data.thread_id;
    localStorage.setItem("og_thread_id", threadId);

    let meta = "";
    if (data.demo) meta += "Demo · ";
    meta += `Model: ${data.model} · Settlement: ${data.settlement_mode}`;
    if (data.payment_hash) {
      meta += `<br>Payment: <code>${data.payment_hash.slice(0, 18)}…</code>`;
    }
    if (data.explorer_url) {
      meta += `<br><a href="${data.explorer_url}" target="_blank" rel="noopener">Lihat di Explorer</a>`;
    }
    if (data.memories_used?.length) {
      meta += `<br><span class="memories-tag">${data.memories_used.length} memori MemSync dipakai</span>`;
    }

    appendMessage("assistant", data.reply, meta);
    loadProfile();
  } catch (err) {
    appendMessage("assistant", `Error: ${err.message}`);
  } finally {
    setTyping(false);
    sendBtn.disabled = false;
    messageInput.focus();
  }
});

refreshProfile.addEventListener("click", loadProfile);

loadConfig().then(loadProfile);

appendMessage(
  "assistant",
  "Selamat datang di OpenGradient Memory Assistant.\n\n" +
    "Aplikasi ini menggabungkan:\n" +
    "• LLM terverifikasi (TEE + x402, $OPG di Base)\n" +
    "• Memori jangka panjang MemSync\n\n" +
    "Tanpa API key, mode demo aktif. Ceritakan tentang diri Anda — memori akan tersimpan untuk percakapan berikutnya."
);
