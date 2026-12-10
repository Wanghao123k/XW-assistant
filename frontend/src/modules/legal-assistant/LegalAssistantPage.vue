<script setup lang="ts">
import { nextTick, ref, useTemplateRef } from "vue";

type Message = { role: "user" | "assistant"; content: string };

const emit = defineEmits<{ sessionExpired: [] }>();
const form = useTemplateRef<HTMLFormElement>("form");
const input = useTemplateRef<HTMLTextAreaElement>("input");
const messageLog = useTemplateRef<HTMLElement>("messageLog");
const messages = ref<Message[]>([]);
const draft = ref("");
const busy = ref(false);
const error = ref("");

const suggestions = [
  { icon: "chat", question: "请介绍一下你自己" },
  { icon: "file", question: "签订劳动合同前需要关注什么？" },
];

function scrollToLatest() {
  if (messageLog.value)
    messageLog.value.scrollTop = messageLog.value.scrollHeight;
}

async function sendMessage(submittedDraft: string) {
  const content = submittedDraft.trim();
  if (busy.value || !content) return;

  error.value = "";
  busy.value = true;
  draft.value = "";

  // 仅发送最近的完整问答对和本次问题。
  const question: Message = { role: "user", content };
  const context = [...messages.value.slice(-38), question];
  messages.value.push(question, { role: "assistant", content: "正在思考…" });
  void nextTick(scrollToLatest);

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ messages: context }),
      signal: AbortSignal.timeout(90_000),
    });
    if (response.status === 401) {
      messages.value.splice(-2);
      draft.value = submittedDraft;
      emit("sessionExpired");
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
    messages.value.splice(-1, 1, { role: "assistant", content: data.reply });
    void nextTick(scrollToLatest);
  } catch (exception) {
    messages.value.splice(-2);
    draft.value = submittedDraft;
    if (
      exception instanceof DOMException &&
      exception.name === "TimeoutError"
    ) {
      error.value = "等待回复超时，请重试。";
    } else if (exception instanceof TypeError) {
      error.value = "连接失败，请检查网络后重试。";
    } else {
      error.value =
        exception instanceof Error ? exception.message : "发送失败，请重试。";
    }
  } finally {
    busy.value = false;
    await nextTick();
    input.value?.focus();
  }
}

function handleInputKeydown(event: KeyboardEvent) {
  // 部分浏览器在输入法确认候选词时仅报告 229。
  if (
    event.key === "Enter" &&
    !event.shiftKey &&
    !event.isComposing &&
    event.keyCode !== 229
  ) {
    event.preventDefault();
    form.value?.requestSubmit();
  }
}

function clearConversation() {
  messages.value = [];
  draft.value = "";
  error.value = "";
  input.value?.focus();
}
</script>

<template>
  <div class="legal-assistant">
    <main aria-label="法律对话">
      <section
        id="welcome"
        v-if="!messages.length"
        class="welcome"
        aria-label="开始对话"
      >
        <div class="welcome-hero">
          <div class="welcome-copy">
            <h2>你好，我是小王</h2>
            <p>说说你遇到的法律问题，我可以帮你梳理情况和下一步。</p>
            <button
              id="start-chat"
              class="primary-button"
              type="button"
              @click="input?.focus()"
            >
              开始提问
            </button>
          </div>
          <div class="welcome-art" aria-hidden="true">
            <div class="art-orbit"></div>
            <div class="art-scale">
              <span class="art-beam"></span>
              <span class="art-pan"></span>
              <span class="art-pan"></span>
            </div>
            <div class="art-sparkle"></div>
            <div class="art-bubble"></div>
          </div>
        </div>
        <section class="suggestions" aria-labelledby="suggestions-title">
          <h2 id="suggestions-title">试试这些问题</h2>
          <div class="suggestion-list">
            <button
              v-for="{ icon, question } in suggestions"
              :key="question"
              class="secondary-button"
              type="button"
              @click="sendMessage(question)"
            >
              <span
                class="suggestion-icon"
                :class="`suggestion-icon--${icon}`"
                aria-hidden="true"
              ></span>
              {{ question }}
            </button>
          </div>
        </section>
      </section>
      <div
        id="messages"
        ref="messageLog"
        class="messages"
        role="log"
        aria-label="聊天记录"
        aria-live="polite"
        aria-relevant="additions text"
        :aria-busy="busy"
        :tabindex="messages.length ? 0 : undefined"
      >
        <div
          v-for="(message, index) in messages"
          :key="index"
          class="message"
          :class="[
            message.role,
            { pending: busy && index === messages.length - 1 },
          ]"
        >
          <div class="avatar" aria-hidden="true">
            {{ message.role === "user" ? "你" : "王" }}
          </div>
          <div class="message-body">
            <p class="message-author">
              {{ message.role === "user" ? "你" : "小王" }}
            </p>
            <div class="bubble">{{ message.content }}</div>
          </div>
        </div>
      </div>
      <form
        id="chat-form"
        ref="form"
        class="composer"
        @submit.prevent="sendMessage(draft)"
      >
        <div class="composer-header">
          <label for="input">你的问题</label>
          <button
            id="clear"
            class="secondary-button"
            type="button"
            :disabled="busy"
            @click="clearConversation"
          >
            清空对话
          </button>
        </div>
        <textarea
          id="input"
          ref="input"
          v-model="draft"
          rows="3"
          maxlength="10000"
          placeholder="输入你想聊的内容……"
          aria-describedby="status"
          :disabled="busy"
          required
          @keydown="handleInputKeydown"
        ></textarea>
        <p id="error" class="chat-error" role="alert">{{ error }}</p>
        <div class="composer-toolbar">
          <span id="status" class="chat-status" role="status">
            {{
              busy ? "小王正在思考，请稍候…" : "Enter 发送 · Shift + Enter 换行"
            }}
          </span>
          <button
            id="send"
            class="primary-button"
            type="submit"
            :disabled="busy"
          >
            {{ busy ? "回复中…" : "发送消息" }}
          </button>
        </div>
      </form>
    </main>
    <footer class="chat-notice">
      对话仅保留在当前页面，刷新后清除。法律相关回复请结合实际情况核实。
    </footer>
  </div>
</template>

<style scoped src="./legal-assistant.css"></style>
