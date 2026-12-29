<script setup lang="ts">
import { nextTick, reactive, ref } from "vue";
import { loginDestination } from "../shared/navigation";

type LoginField = "username" | "password";

const usernameInput = ref<HTMLInputElement | null>(null);
const passwordInput = ref<HTMLInputElement | null>(null);
const fieldErrors = reactive<Record<LoginField, string>>({
  username: "",
  password: "",
});
const formError = ref("");
const passwordVisible = ref(false);
const submitting = ref(false);
const sessionExpired = new URLSearchParams(window.location.search).has(
  "expired",
);

function clearFieldError(field: LoginField) {
  fieldErrors[field] = "";
  formError.value = "";
}

async function submitLogin() {
  if (submitting.value || !usernameInput.value || !passwordInput.value) return;

  const username = usernameInput.value.value.trim();
  const password = passwordInput.value.value;

  formError.value = "";
  fieldErrors.username = username ? "" : "请输入用户名。";
  fieldErrors.password = password ? "" : "请输入密码。";

  if (fieldErrors.username || fieldErrors.password) {
    const firstInvalidInput = fieldErrors.username
      ? usernameInput.value
      : passwordInput.value;
    await nextTick();
    firstInvalidInput.focus();
    return;
  }

  submitting.value = true;
  try {
    const response = await fetch("/api/auth/login", {
      method: "POST",
      credentials: "same-origin",
      redirect: "error",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
      },
      body: JSON.stringify({ username, password }),
      signal: AbortSignal.timeout(15_000),
    });

    if (response.status === 401) {
      formError.value = "用户名或密码错误，请检查后重试。";
    } else if (response.status === 422) {
      formError.value = "用户名最多 32 个字符，密码最多 128 个字符。";
    } else if (response.status === 429) {
      formError.value = "尝试次数过多，请稍后再试。";
    } else if (
      response.ok &&
      response.headers.get("content-type")?.includes("application/json")
    ) {
      const user = await response.json();
      window.location.replace(loginDestination(window.location.search, user));
    } else {
      formError.value = "登录服务暂不可用，请稍后重试。";
    }
  } catch (error) {
    formError.value =
      error instanceof DOMException && error.name === "TimeoutError"
        ? "登录请求超时，请重试。"
        : "登录请求失败，请检查网络后重试。";
  } finally {
    submitting.value = false;
  }
}
</script>

<template>
  <main class="login-page">
    <div class="login-layout">
      <section class="login-brand" aria-label="小王助手">
        <div class="login-brand__wordmark">
          <span class="login-brand__symbol" aria-hidden="true"></span>
          <span>小王助手</span>
        </div>

        <div class="login-brand__copy">
          <p class="login-brand__title">法律助手与声乐教练</p>
          <p class="login-brand__description">登录后即可在两个模块间切换。</p>
        </div>

        <div class="login-illustration" aria-hidden="true">
          <span class="illustration-sheet"></span>
          <span class="illustration-bubble"></span>
          <span class="illustration-sparkle"></span>
        </div>
      </section>

      <section class="login-card" aria-labelledby="login-title">
        <header class="login-card__header">
          <h1 id="login-title" class="login-card__title">登录</h1>
          <p class="login-card__description">使用管理员分配的账号登录。</p>
        </header>

        <p v-if="sessionExpired" class="login-session-notice" role="status">
          登录已过期，请重新登录。
        </p>

        <form
          class="login-form"
          action="/api/auth/login"
          method="post"
          novalidate
          :aria-busy="submitting"
          @submit.prevent="submitLogin"
        >
          <div class="login-field">
            <label class="login-label" for="username">用户名</label>
            <input
              id="username"
              ref="usernameInput"
              class="login-input"
              name="username"
              type="text"
              autocomplete="username"
              autocapitalize="none"
              spellcheck="false"
              placeholder="输入用户名"
              required
              :readonly="submitting"
              :aria-invalid="fieldErrors.username ? true : undefined"
              :aria-describedby="
                fieldErrors.username ? 'username-error' : undefined
              "
              @input="clearFieldError('username')"
            />
            <p
              v-if="fieldErrors.username"
              id="username-error"
              class="login-field__error"
            >
              {{ fieldErrors.username }}
            </p>
          </div>

          <div class="login-field">
            <label class="login-label" for="password">密码</label>
            <div class="login-password">
              <input
                id="password"
                ref="passwordInput"
                class="login-input"
                name="password"
                :type="passwordVisible ? 'text' : 'password'"
                autocomplete="current-password"
                autocapitalize="none"
                spellcheck="false"
                placeholder="输入密码"
                required
                :readonly="submitting"
                :aria-invalid="fieldErrors.password ? true : undefined"
                :aria-describedby="
                  fieldErrors.password ? 'password-error' : undefined
                "
                @input="clearFieldError('password')"
              />
              <button
                class="login-password-toggle"
                type="button"
                :aria-label="passwordVisible ? '隐藏密码' : '显示密码'"
                aria-controls="password"
                :data-visible="passwordVisible"
                @click="passwordVisible = !passwordVisible"
              >
                <span
                  class="login-password-toggle__icon"
                  aria-hidden="true"
                ></span>
              </button>
            </div>
            <p
              v-if="fieldErrors.password"
              id="password-error"
              class="login-field__error"
            >
              {{ fieldErrors.password }}
            </p>
          </div>

          <p v-if="formError" class="login-form__error" role="alert">
            {{ formError }}
          </p>

          <button
            class="primary-button login-submit"
            type="submit"
            :disabled="submitting"
          >
            <span aria-live="polite">{{
              submitting ? "正在登录…" : "登录"
            }}</span>
          </button>
        </form>
      </section>
    </div>
  </main>
</template>
