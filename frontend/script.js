// ============================================================
//  script.js  –  PhishGuard Frontend Logic
//
//  IMPROVEMENTS:
//  1. Input length validation (frontend-side, before sending)
//  2. Better, specific error messages per failure scenario
//  3. Result history section (last 10 checks, in-memory)
//  4. Character counter for the textarea
//  5. Ctrl+Enter / Enter shortcut still works
//
//  Flow: User Input → Java Backend (/check) → Show Result
//  NOTE: Java backend must be running on http://localhost:8080
// ============================================================

const BACKEND_URL = "http://127.0.0.1:8080/check";

// IMPROVEMENT: In-memory history (stores last 10 checks this session)
const checkHistory = [];
const MAX_HISTORY  = 10;
const CHAT_URL = "http://127.0.0.1:8080/chat";
const chatHistory = [];
const MAX_CHAT_MESSAGES = 12;


// ============================================================
//  MAIN: Called when user clicks "Check Now"
// ============================================================

async function checkInput() {

  const inputBox  = document.getElementById("urlInput");
  const userInput = inputBox.value.trim();

  // ── IMPROVEMENT: Frontend validation before sending ──────
  if (!userInput) {
    showError("⚠️ Please enter a URL or text first.");
    return;
  }

  // Minimum length check (too short to analyze meaningfully)
  if (userInput.length < 3) {
    showError("⚠️ Input is too short. Please enter at least 3 characters.");
    return;
  }

  // Maximum length check (matches backend @Size(max=2000))
  if (userInput.length > 2000) {
    showError("⚠️ Input is too long. Please keep it under 2000 characters.");
    return;
  }

  // ── Show loading, clear old result & error ────────────────
  setLoading(true);
  hideResult();
  hideError();

  try {
    const response = await fetch(BACKEND_URL, {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({ input: userInput })
    });

    // ── IMPROVEMENT: Specific HTTP error messages ─────────
    if (response.status === 400) {
      const errData = await response.json().catch(() => ({}));
      showError("⚠️ Invalid input: " + (errData.details || errData.error || "Please check your input."));
      return;
    }

    if (response.status === 500) {
      showError("❌ Server error. Make sure both the Java and Python backends are running.");
      return;
    }

    if (!response.ok) {
      showError(`❌ Unexpected server error (HTTP ${response.status}). Please try again.`);
      return;
    }

    const data = await response.json();

    // Display result and add to history
    displayResult(data, userInput);
    addToHistory(userInput, data);

  } catch (error) {
    // Network-level failure (server completely unreachable)
    console.error("Error contacting backend:", error);

    // IMPROVEMENT: Friendly, actionable error message
    showError(
      "❌ Cannot connect to the Java backend. " +
      "Make sure it is running on port 8080 and try again."
    );
  } finally {
    setLoading(false);
  }
}


// ============================================================
//  DISPLAY RESULT
// ============================================================

function displayResult(data, inputText) {
  const resultBox   = document.getElementById("resultBox");
  const resultIcon  = document.getElementById("resultIcon");
  const resultLabel = document.getElementById("resultLabel");
  const resultDesc  = document.getElementById("resultDesc");

  resultBox.classList.remove("safe", "phishing", "warning", "hidden");

  // ── Cannot Determine ──────────────────────────────────────
  if (data.prediction === -1) {
    // Could be an error or an ambiguous input (e.g. bare email address)
    const isError = data.error || data.label === "Error";
    resultBox.classList.add("warning");
    resultIcon.textContent  = isError ? "⚠️" : "ℹ️";
    resultLabel.textContent = isError ? "Error" : "Cannot Determine";
    resultDesc.textContent  = data.message || data.error || "Please try a different input.";
    return;
  }

  // ── Safe ─────────────────────────────────────────────────
  if (data.prediction === 0) {
    resultBox.classList.add("safe");
    resultIcon.textContent  = "✅";
    resultLabel.textContent = "Safe";
    resultDesc.textContent  = buildMetaString(data);
  }

  // ── Phishing ──────────────────────────────────────────────
  else if (data.prediction === 1) {
    resultBox.classList.add("phishing");
    resultIcon.textContent  = "⚠️";
    resultLabel.textContent = "Phishing Detected!";
    resultDesc.textContent  = buildMetaString(data);
  }
}

/** Builds the meta info string shown under the result label */
function buildMetaString(data) {
  const parts = [];
  if (data.confidence  !== undefined) parts.push(`Confidence: ${data.confidence}%`);
  if (data.model_name)                parts.push(`Model: ${data.model_name}`);
  if (data.accuracy    !== undefined) parts.push(`Accuracy: ${data.accuracy}%`);
  if (data.f1_score    !== undefined) parts.push(`F1: ${data.f1_score}%`);
  if (data.input_type)                parts.push(`Type: ${data.input_type}`);
  return parts.join(" · ");
}


// ============================================================
//  IMPROVEMENT: RESULT HISTORY
// ============================================================

function addToHistory(input, data) {
  // Add newest entry at the top
  checkHistory.unshift({ input, data, time: new Date().toLocaleTimeString() });

  // Keep only the last MAX_HISTORY entries
  if (checkHistory.length > MAX_HISTORY) checkHistory.pop();

  renderHistory();
}

function renderHistory() {
  const panel = document.getElementById("historyPanel");
  const list  = document.getElementById("historyList");

  if (checkHistory.length === 0) {
    panel.style.display = "none";
    return;
  }

  panel.style.display = "block";
  list.innerHTML = "";

  checkHistory.forEach(entry => {
    const { input, data, time } = entry;

    // Determine icon and class based on prediction
    let icon = "ℹ️", cls = "history-warn";
    if (data.prediction === 0) { icon = "✅"; cls = "history-safe"; }
    if (data.prediction === 1) { icon = "⚠️"; cls = "history-phish"; }

    // Truncate long inputs for display
    const displayInput = input.length > 70 ? input.slice(0, 70) + "…" : input;

    const item = document.createElement("div");
    item.className = `history-item ${cls}`;
    item.innerHTML = `
      <span class="hist-icon">${icon}</span>
      <span class="hist-text">${escapeHtml(displayInput)}</span>
      <span class="hist-time">${time}</span>
    `;
    list.appendChild(item);
  });
}

function clearHistory() {
  checkHistory.length = 0;
  document.getElementById("historyPanel").style.display = "none";
}

/** Simple HTML escaping to prevent XSS from user input in history */
function escapeHtml(str) {
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}


// ============================================================
//  LOADING STATE
// ============================================================

function setLoading(isLoading) {
  const btnText   = document.getElementById("btnText");
  const btnLoader = document.getElementById("btnLoader");
  const checkBtn  = document.getElementById("checkBtn");

  if (isLoading) {
    btnText.textContent = "Checking...";
    btnLoader.classList.remove("hidden");
    checkBtn.disabled = true;
  } else {
    btnText.textContent = "Check Now";
    btnLoader.classList.add("hidden");
    checkBtn.disabled = false;
  }
}


// ============================================================
//  HELPERS
// ============================================================

function hideResult() {
  const resultBox = document.getElementById("resultBox");
  resultBox.classList.add("hidden");
  resultBox.classList.remove("safe", "phishing", "warning");
}

function showError(message) {
  const errorMsg = document.getElementById("errorMsg");
  errorMsg.textContent = message;
  errorMsg.classList.remove("hidden");
}

function hideError() {
  document.getElementById("errorMsg").classList.add("hidden");
}


// ============================================================
//  EVENT LISTENERS
// ============================================================

document.addEventListener("DOMContentLoaded", () => {
  const inputBox   = document.getElementById("urlInput");
  const charCount  = document.getElementById("charCount");

  // IMPROVEMENT: Update character counter as user types
  inputBox.addEventListener("input", () => {
    const len = inputBox.value.length;
    charCount.textContent = len;
    // Warn visually when getting close to the limit
    charCount.style.color = len > 1800 ? "#ff4d6d" : "";
  });

  // Ctrl+Enter or Cmd+Enter to submit
  inputBox.addEventListener("keydown", (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
      checkInput();
    }
  });

  document.getElementById("chatForm").addEventListener("submit", sendChatMessage);
  document.getElementById("clearChatBtn").addEventListener("click", clearChat);
});

async function sendChatMessage(event) {
  event.preventDefault();
  const input = document.getElementById("chatInput");
  const sendButton = document.getElementById("chatSendBtn");
  const status = document.getElementById("chatStatus");
  const message = input.value.trim();

  if (!message) return;
  if (message.length > 2000) {
    status.textContent = "Please keep each message under 2,000 characters.";
    return;
  }

  appendChatMessage("user", message);
  chatHistory.push({ role: "user", content: message });
  input.value = "";
  sendButton.disabled = true;
  sendButton.textContent = "…";
  status.textContent = "The assistant is thinking…";

  // Show animated thinking bubble
  const thinkingId = "thinking-" + Date.now();
  const thinkingBubble = document.createElement("div");
  thinkingBubble.className = "chat-message assistant-message thinking-bubble";
  thinkingBubble.id = thinkingId;
  thinkingBubble.innerHTML = '<span class="dot"></span><span class="dot"></span><span class="dot"></span>';
  document.getElementById("chatMessages").appendChild(thinkingBubble);
  document.getElementById("chatMessages").scrollTop = document.getElementById("chatMessages").scrollHeight;

  // Client-side timeout: warn user after 15s if still waiting
  let warnTimer = setTimeout(() => {
    status.textContent = "Still waiting for the AI… (free models can be slow, please wait)";
  }, 15000);

  // AbortController for 35-second hard cutoff
  const controller = new AbortController();
  const hardTimeout = setTimeout(() => controller.abort(), 35000);

  try {
    const response = await fetch(CHAT_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message,
        history: chatHistory.slice(0, -1).slice(-MAX_CHAT_MESSAGES)
      }),
      signal: controller.signal
    });
    clearTimeout(warnTimer);
    clearTimeout(hardTimeout);

    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      const errMsg = data.error || `Chat request failed (HTTP ${response.status}).`;
      throw new Error(errMsg);
    }
    if (!data.reply || typeof data.reply !== "string") {
      throw new Error("The AI provider returned an empty response. Please try again.");
    }

    // Remove thinking bubble and show real reply
    document.getElementById(thinkingId)?.remove();
    appendChatMessage("assistant", data.reply);
    chatHistory.push({ role: "assistant", content: data.reply });
    while (chatHistory.length > MAX_CHAT_MESSAGES) chatHistory.shift();
    status.textContent = "Replies are generated by the configured OpenRouter model.";
  } catch (error) {
    clearTimeout(warnTimer);
    clearTimeout(hardTimeout);
    document.getElementById(thinkingId)?.remove();
    chatHistory.pop();
    const isAbort = error.name === "AbortError";
    const userMsg = isAbort
      ? "⏱️ The AI took too long to respond. Try again or check the backend configuration."
      : (error.message || "❌ Could not reach the AI assistant. Check the backend and OpenRouter configuration.");
    appendChatMessage("assistant", userMsg);
    status.textContent = isAbort
      ? "Request timed out. Your message was not added to conversation context."
      : "Chat request failed. Your message was not added to conversation context.";
  } finally {
    sendButton.disabled = false;
    sendButton.textContent = "Send";
    input.focus();
  }
}

function appendChatMessage(role, content) {
  const messages = document.getElementById("chatMessages");
  const bubble = document.createElement("div");
  bubble.className = `chat-message ${role === "user" ? "user-message" : "assistant-message"}`;
  bubble.textContent = content;
  messages.appendChild(bubble);
  messages.scrollTop = messages.scrollHeight;
}

function clearChat() {
  chatHistory.length = 0;
  const messages = document.getElementById("chatMessages");
  messages.replaceChildren();
  appendChatMessage("assistant", "Hi! I can explain phishing signs and help you understand a PhishGuard result. I can’t verify a link by opening it.");
  document.getElementById("chatStatus").textContent = "Conversation cleared.";
}
