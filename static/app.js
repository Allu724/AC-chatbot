const form = document.querySelector("#chat-form");
const input = document.querySelector("#message");
const sendButton = document.querySelector("#send");
const messages = document.querySelector("#messages");
const welcome = document.querySelector("#welcome");

function appendMessage(role, text, sources = []) {
  const isUser = role === "user";
  const article = document.createElement("article");
  article.className = `flex gap-3 ${isUser ? "justify-end" : "justify-start"}`;

  if (!isUser) {
    const avatar = document.createElement("div");
    avatar.className = "grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-indigo-600 text-xs font-bold text-white";
    avatar.textContent = "BS";
    article.append(avatar);
  }

  const content = document.createElement("div");
  content.className = `max-w-[85%] sm:max-w-[78%] ${isUser ? "rounded-2xl rounded-br-md bg-indigo-600 px-4 py-3 text-white shadow-sm" : "rounded-2xl rounded-bl-md border border-slate-200 bg-white px-4 py-3.5 text-slate-700 shadow-sm"}`;
  const copy = document.createElement("p");
  copy.className = "message-copy text-sm leading-6";
  copy.textContent = text;
  content.append(copy);

  if (sources.length) {
    const sourceList = document.createElement("p");
    sourceList.className = "mt-3 border-t border-slate-100 pt-2 text-xs leading-5 text-slate-500";
    const uniqueSources = [...new Map(sources.map((source) => [
      `${source.source}:${source.page}`,
      `${source.source}, page ${source.page}`,
    ])).values()];
    sourceList.textContent = `Retrieved from: ${uniqueSources.join(" · ")}`;
    content.append(sourceList);
  }

  article.append(content);
  if (isUser) {
    const avatar = document.createElement("div");
    avatar.className = "grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-slate-200 text-xs font-bold text-slate-600";
    avatar.textContent = "You";
    article.append(avatar);
  }
  messages.append(article);
  article.scrollIntoView({ behavior: "smooth", block: "end" });
}

function showTyping() {
  const indicator = document.createElement("div");
  indicator.id = "typing-indicator";
  indicator.className = "flex items-center gap-3";
  const avatar = document.createElement("div");
  avatar.className = "grid h-9 w-9 place-items-center rounded-xl bg-indigo-600 text-xs font-bold text-white";
  avatar.textContent = "BS";
  const dots = document.createElement("div");
  dots.className = "flex gap-1 rounded-2xl rounded-bl-md border border-slate-200 bg-white px-4 py-4";
  for (let i = 0; i < 3; i += 1) {
    const dot = document.createElement("span");
    dot.className = "dot h-1.5 w-1.5 rounded-full bg-indigo-500";
    dots.append(dot);
  }
  indicator.append(avatar, dots);
  messages.append(indicator);
  indicator.scrollIntoView({ behavior: "smooth", block: "end" });
}

async function sendMessage(text) {
  const message = text.trim();
  if (!message || sendButton.disabled) return;

  welcome.classList.add("hidden");
  appendMessage("user", message);
  input.value = "";
  input.style.height = "auto";
  sendButton.disabled = true;
  showTyping();

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
    });
    const result = await response.json();
    document.querySelector("#typing-indicator")?.remove();
    if (!response.ok) throw new Error(result.error || "The request failed.");
    appendMessage("assistant", result.answer, result.sources || []);
  } catch (error) {
    document.querySelector("#typing-indicator")?.remove();
    appendMessage("assistant", `Sorry, I couldn't answer that right now. ${error.message}`);
  } finally {
    sendButton.disabled = false;
    input.focus();
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  sendMessage(input.value);
});

input.addEventListener("input", () => {
  input.style.height = "auto";
  input.style.height = `${Math.min(input.scrollHeight, 144)}px`;
});

input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});

document.querySelectorAll(".suggestion").forEach((button) => {
  button.addEventListener("click", () => sendMessage(button.dataset.prompt || ""));
});
