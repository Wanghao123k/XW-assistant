export {};

type Message = { role: "user" | "assistant"; content: string };

const app = document.querySelector<HTMLElement>(".app")!;
const sessionStatus = document.querySelector<HTMLElement>("#session-status")!;
const sessionError = document.querySelector<HTMLElement>("#session-error")!;
const sessionRetry =
  document.querySelector<HTMLButtonElement>("#session-retry")!;
const accountName = document.querySelector<HTMLElement>("#account-name")!;
const accountError = document.querySelector<HTMLElement>("#account-error")!;
const logout = document.querySelector<HTMLButtonElement>("#logout-button")!;
const form = document.querySelector<HTMLFormElement>("#chat-form")!;
const input = document.querySelector<HTMLTextAreaElement>("#input")!;
const messages = document.querySelector<HTMLElement>("#messages")!;
const welcome = document.querySelector<HTMLElement>("#welcome")!;
const send = document.querySelector<HTMLButtonElement>("#send")!;
const clear = document.querySelector<HTMLButtonElement>("#clear")!;
const error = document.querySelector<HTMLElement>("#error")!;
const status = document.querySelector<HTMLElement>("#status")!;

const keyboardHint = status.textContent;
let history: Message[] = [];
let busy = false;
let username: string | undefined;

function goToLogin(expired = false) {
  app.hidden = true;
  window.location.replace(expired ? "/login?expired=1" : "/login");
}

async function loadSession() {
  app.hidden = true;
  sessionStatus.hidden = false;
  sessionError.textContent = "正在确认登录状态…";
  sessionRetry.hidden = true;

  try {
    const response = await fetch("/api/users/me", {
      cache: "no-store",
      signal: AbortSignal.timeout(10_000),
    });
    if (response.status === 401) {
      goToLogin(true);
      return;
    }
    if (!response.ok) throw new Error();

    const user = await response.json();
    if (
      typeof user.username !== "string" ||
      typeof user.display_name !== "string"
    ) {
      throw new Error();
    }
    if (username !== undefined && username !== user.username) {
      window.location.reload();
      return;
    }
    username = user.username;
    accountName.textContent = user.display_name;
    sessionStatus.hidden = true;
    app.hidden = false;
  } catch {
    sessionError.textContent = "无法确认登录状态，请重试。";
    sessionRetry.hidden = false;
  }
}

function addMessage(role: Message["role"], content: string) {
  const row = document.createElement("div");
  row.className = `message ${role}`;

  const avatar = document.createElement("div");
  avatar.className = "avatar";
  avatar.textContent = role === "user" ? "你" : "王";
  avatar.setAttribute("aria-hidden", "true");

  const body = document.createElement("div");
  body.className = "message-body";
  const author = document.createElement("p");
  author.className = "message-author";
  author.textContent = role === "user" ? "你" : "小王";
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = content;

  body.append(author, bubble);
  row.append(avatar, body);
  messages.append(row);
  messages.tabIndex = 0;
  messages.scrollTop = messages.scrollHeight;
  return { row, bubble };
}

function setBusy(value: boolean) {
  busy = value;
  send.disabled = clear.disabled = input.disabled = value;
  messages.setAttribute("aria-busy", String(value));
  send.textContent = value ? "回复中…" : "发送消息";
  status.textContent = value ? "小王正在思考，请稍候…" : keyboardHint;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const draft = input.value;
  const content = draft.trim();
  if (busy || !content) return;

  error.textContent = "";
  welcome.hidden = true;
  setBusy(true);
  const userMessage = addMessage("user", content);
  const pendingMessage = addMessage("assistant", "正在思考…");
  pendingMessage.row.classList.add("pending");
  input.value = "";

  // 仅发送最近的完整问答对和本次问题。
  const nextHistory: Message[] = [
    ...history.slice(-38),
    { role: "user", content },
  ];
  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ messages: nextHistory }),
      signal: AbortSignal.timeout(90_000),
    });
    if (response.status === 401) {
      goToLogin(true);
      return;
    }
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(
        typeof data?.detail === "string"
          ? data.detail
          : `请求失败（${response.status}），请重试。`,
      );
    }
    if (typeof data?.reply !== "string" || !data.reply.trim()) {
      throw new Error("未收到有效回复，请重试。");
    }
    pendingMessage.bubble.textContent = data.reply;
    pendingMessage.row.classList.remove("pending");
    history = [...nextHistory, { role: "assistant", content: data.reply }];
    messages.scrollTop = messages.scrollHeight;
  } catch (exception) {
    userMessage.row.remove();
    pendingMessage.row.remove();
    input.value = draft;
    welcome.hidden = history.length > 0;
    if (!history.length) messages.removeAttribute("tabindex");
    if (
      exception instanceof DOMException &&
      exception.name === "TimeoutError"
    ) {
      error.textContent = "等待回复超时，请重试。";
    } else if (exception instanceof TypeError) {
      error.textContent = "连接失败，请检查网络后重试。";
    } else {
      error.textContent =
        exception instanceof Error ? exception.message : "发送失败，请重试。";
    }
  } finally {
    setBusy(false);
    if (!app.hidden) input.focus();
  }
});

input.addEventListener("keydown", (event) => {
  // 部分浏览器在输入法确认候选词时仅报告 229。
  if (
    event.key === "Enter" &&
    !event.shiftKey &&
    !event.isComposing &&
    event.keyCode !== 229
  ) {
    event.preventDefault();
    form.requestSubmit();
  }
});

clear.addEventListener("click", () => {
  history = [];
  messages.querySelectorAll(".message").forEach((row) => row.remove());
  messages.removeAttribute("tabindex");
  welcome.hidden = false;
  error.textContent = input.value = "";
  messages.scrollTop = 0;
  input.focus();
});

document
  .querySelector("#start-chat")
  ?.addEventListener("click", () => input.focus());

document
  .querySelectorAll<HTMLButtonElement>(".suggestions button")
  .forEach((button) => {
    button.addEventListener("click", () => {
      if (busy) return;
      input.value = button.dataset.prompt ?? button.textContent.trim();
      form.requestSubmit();
    });
  });

logout.addEventListener("click", async () => {
  accountError.textContent = "";
  logout.disabled = true;
  logout.textContent = "正在退出…";
  try {
    const response = await fetch("/api/auth/logout", {
      method: "POST",
      signal: AbortSignal.timeout(10_000),
    });
    if (!response.ok && response.status !== 401) throw new Error();
    goToLogin();
  } catch {
    accountError.textContent = "退出失败，请重试。";
    logout.disabled = false;
    logout.textContent = "退出登录";
    logout.focus();
  }
});

sessionRetry.addEventListener("click", () => void loadSession());
window.addEventListener("pagehide", (event) => {
  if (event.persisted) app.hidden = true;
});
window.addEventListener("pageshow", (event) => {
  if (event.persisted) void loadSession();
});

void loadSession();
