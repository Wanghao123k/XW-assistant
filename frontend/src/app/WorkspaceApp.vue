<script setup lang="ts">
import {
  computed,
  nextTick,
  onMounted,
  onUnmounted,
  ref,
  shallowRef,
  watch,
} from "vue";
import {
  endSession,
  fetchCurrentUser,
  type CurrentUser,
} from "../auth/session";
import LegalAssistantPage from "../modules/legal-assistant/LegalAssistantPage.vue";
import VocalCoachPage from "../modules/vocal-coach/VocalCoachPage.vue";
import YearlyScrapbookPage from "../modules/yearly-scrapbook/YearlyScrapbookPage.vue";
import {
  canUseModule,
  legalAssistant,
  moduleForPath,
  visibleModulesForUser,
  yearlyScrapbook,
  type WorkspaceModule,
} from "../shared/navigation";

const activeModule = shallowRef(moduleForPath(window.location.pathname));
const user = shallowRef<CurrentUser | null>(null);
const availableModules = computed(() => visibleModulesForUser(user.value));
const confirmed = ref(false);
const sessionFailed = ref(false);
const signingOut = ref(false);
const logoutError = ref("");
const logoutButton = ref<HTMLButtonElement | null>(null);
const moduleHeading = ref<HTMLHeadingElement | null>(null);

watch(
  activeModule,
  (module) => (document.title = `${module.title} · 小王助手`),
  { immediate: true },
);

function goToLogin(expired = false) {
  confirmed.value = false;
  const query = new URLSearchParams();
  if (expired) {
    query.set("expired", "1");
    if (activeModule.value !== legalAssistant) {
      query.set("next", activeModule.value.path);
    }
  }
  window.location.replace(query.size ? `/login?${query}` : "/login");
}

function syncModule() {
  const nextModule = moduleForPath(window.location.pathname, user.value);
  if (
    user.value &&
    nextModule === legalAssistant &&
    window.location.pathname !== legalAssistant.path &&
    window.location.pathname !== "/index.html"
  ) {
    window.history.replaceState(null, "", legalAssistant.path);
  }
  activeModule.value = nextModule;
}

async function checkSession() {
  confirmed.value = false;
  sessionFailed.value = false;
  try {
    const currentUser = await fetchCurrentUser();
    if (!currentUser) {
      goToLogin(true);
      return;
    }
    if (user.value && user.value.username !== currentUser.username) {
      window.location.reload();
      return;
    }
    user.value = currentUser;
    syncModule();
    confirmed.value = true;
  } catch {
    sessionFailed.value = true;
  }
}

async function logout() {
  signingOut.value = true;
  logoutError.value = "";
  try {
    await endSession();
    goToLogin();
  } catch {
    logoutError.value = "退出失败，请重试。";
    signingOut.value = false;
    await nextTick();
    logoutButton.value?.focus();
  }
}

async function openModule(event: MouseEvent, module: WorkspaceModule) {
  if (
    event.button !== 0 ||
    event.metaKey ||
    event.ctrlKey ||
    event.shiftKey ||
    event.altKey
  ) {
    return;
  }
  event.preventDefault();
  if (module === activeModule.value || !canUseModule(user.value, module)) {
    return;
  }

  window.history.pushState(null, "", module.path);
  syncModule();
  await nextTick();
  window.scrollTo(0, 0);
  moduleHeading.value?.focus({ preventScroll: true });
}

function hideWorkspace(event: PageTransitionEvent) {
  if (event.persisted) confirmed.value = false;
}

function restoreWorkspace(event: PageTransitionEvent) {
  if (event.persisted) void checkSession();
}

onMounted(() => {
  window.addEventListener("popstate", syncModule);
  window.addEventListener("pagehide", hideWorkspace);
  window.addEventListener("pageshow", restoreWorkspace);
  void checkSession();
});

onUnmounted(() => {
  window.removeEventListener("popstate", syncModule);
  window.removeEventListener("pagehide", hideWorkspace);
  window.removeEventListener("pageshow", restoreWorkspace);
});
</script>

<template>
  <main v-if="!confirmed" class="session-status" aria-label="登录状态">
    <p role="status">
      {{ sessionFailed ? "无法确认登录状态，请重试。" : "正在确认登录状态…" }}
    </p>
    <button
      v-if="sessionFailed"
      class="secondary-button"
      type="button"
      @click="checkSession"
    >
      重试
    </button>
  </main>

  <div v-if="user" v-show="confirmed" class="workspace">
    <header class="workspace-topbar">
      <div class="workspace-wordmark">
        <span aria-hidden="true">王</span>
        小王助手
      </div>
      <nav class="workspace-nav" aria-label="功能模块">
        <a
          v-for="module in availableModules"
          :key="module.path"
          :href="module.path"
          :aria-current="module === activeModule ? 'page' : undefined"
          @click="openModule($event, module)"
        >
          {{ module.label }}
        </a>
      </nav>
      <div class="workspace-account">
        <span class="workspace-account-name">{{ user.display_name }}</span>
        <button
          ref="logoutButton"
          class="secondary-button"
          type="button"
          :disabled="signingOut"
          @click="logout"
        >
          {{ signingOut ? "正在退出…" : "退出登录" }}
        </button>
      </div>
    </header>
    <p v-if="logoutError" class="workspace-error" role="alert">
      {{ logoutError }}
    </p>
    <h1 ref="moduleHeading" class="workspace-heading" tabindex="-1">
      {{ activeModule.title }}
    </h1>
    <KeepAlive>
      <LegalAssistantPage
        v-if="activeModule === legalAssistant"
        @session-expired="goToLogin(true)"
      />
      <YearlyScrapbookPage
        v-else-if="
          activeModule === yearlyScrapbook &&
          canUseModule(user, yearlyScrapbook)
        "
        @session-expired="goToLogin(true)"
      />
      <VocalCoachPage v-else />
    </KeepAlive>
  </div>
</template>
