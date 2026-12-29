<script setup lang="ts">
import { onMounted, ref, useTemplateRef } from "vue";

const emit = defineEmits<{ sessionExpired: [] }>();

const workbenchUrl = "/api/yearly-scrapbook/workbench";
const zipDownloadUrl = "/api/yearly-scrapbook/downloads/transparent-pngs.zip";
const pptxDownloadUrl = `/api/yearly-scrapbook/files/${encodeURIComponent("2026年度可爱手账模板_可拆改分层版.pptx")}?download=1`;
const overviewImageUrl = `/api/yearly-scrapbook/files/${encodeURIComponent("12个月手账模板总览预览.png")}`;
const overviewDownloadUrl = `${overviewImageUrl}?download=1`;

const monthTemplates = Array.from({ length: 12 }, (_, index) => {
  const monthNumber = String(index + 1).padStart(2, "0");
  const filename = `${monthNumber}月_透明手账模板.png`;
  return {
    monthNumber,
    label: `${monthNumber} 月透明相框`,
    filename,
    href: `/api/yearly-scrapbook/files/${encodeURIComponent("透明相框PNG模板")}/${encodeURIComponent(filename)}?download=1`,
  };
});

const iframeRef = useTemplateRef<HTMLIFrameElement>("workbenchFrame");
const workbenchState = ref<"loading" | "ready" | "error">("loading");
const workbenchMounted = ref(false);
const frameKey = ref(0);
const errorMessage = ref("");
const wideStage = ref(false);
const showOverview = ref(false);

async function verifyAndLoadWorkbench() {
  workbenchState.value = "loading";
  errorMessage.value = "";
  try {
    const response = await fetch(workbenchUrl, {
      method: "HEAD",
      cache: "no-store",
      signal: AbortSignal.timeout(10_000),
    });
    if (response.status === 401) {
      emit("sessionExpired");
      return;
    }
    if (response.status === 403) {
      workbenchMounted.value = false;
      workbenchState.value = "error";
      errorMessage.value = "当前账号无权访问年度手账模块。";
      return;
    }
    if (!response.ok) {
      throw new Error(`工作台请求失败（${response.status}）`);
    }
    if (workbenchMounted.value) {
      frameKey.value += 1;
    } else {
      workbenchMounted.value = true;
    }
  } catch {
    workbenchState.value = "error";
    errorMessage.value = "无法加载手账工作台，请检查网络后重试。";
  }
}

function handleFrameLoad() {
  try {
    const doc = iframeRef.value?.contentDocument;
    if (doc?.getElementById("scrapbookCanvas")) {
      workbenchState.value = "ready";
      return;
    }
  } catch {
    // 同源校验异常时转入错误提示。
  }
  if (workbenchState.value === "loading") {
    workbenchState.value = "error";
    errorMessage.value = "工作台页面未能正常初始化，请重新加载。";
  }
}

function openFullscreenWorkbench() {
  window.open(workbenchUrl, "_blank", "noopener");
}

onMounted(() => {
  void verifyAndLoadWorkbench();
});
</script>

<template>
  <main class="yearly-scrapbook" aria-label="2026 年度手账">
    <section class="scrapbook-hero" aria-labelledby="scrapbook-intro-title">
      <div class="scrapbook-hero__copy">
        <h2 id="scrapbook-intro-title">2026 年度可爱手账拼贴工坊</h2>
        <p>
          支持 1 至 12
          月照片批量套图、五套母版切换、马卡龙配色、手绘贴纸与便签自定义，可直接导出高清
          JPG、无损 PNG 与透明镂空模板。
        </p>
      </div>
      <div class="scrapbook-hero__actions">
        <button
          class="primary-button"
          type="button"
          @click="openFullscreenWorkbench"
        >
          新窗口全屏制作
        </button>
        <button
          class="secondary-button scrapbook-wide-toggle"
          type="button"
          :aria-pressed="wideStage"
          @click="wideStage = !wideStage"
        >
          {{ wideStage ? "恢复标准宽度" : "展开宽屏工作台" }}
        </button>
        <a
          class="secondary-button scrapbook-link-button"
          href="#scrapbook-downloads"
        >
          下载分层与相框模板
        </a>
      </div>
    </section>

    <p class="scrapbook-notice" role="note">
      提示：你在工作台调整的配色、文字、贴纸与版式会自动保存在当前浏览器本地，导出的图片直接保存到本地设备。
    </p>

    <section
      class="scrapbook-stage"
      :class="{ 'scrapbook-stage--wide': wideStage }"
      aria-labelledby="scrapbook-workbench-title"
    >
      <div class="scrapbook-stage__header">
        <h2 id="scrapbook-workbench-title">在线 DIY 套图工作台</h2>
        <button
          class="secondary-button"
          type="button"
          :disabled="workbenchState === 'loading'"
          @click="verifyAndLoadWorkbench"
        >
          {{ workbenchState === "loading" ? "正在加载…" : "重新加载工作台" }}
        </button>
      </div>

      <div
        v-if="workbenchState === 'loading'"
        class="scrapbook-status"
        role="status"
      >
        正在加载 2026 年度手账工作台，请稍候…
      </div>

      <div
        v-if="workbenchState === 'error'"
        class="scrapbook-error"
        role="alert"
      >
        <p>{{ errorMessage }}</p>
        <button
          class="secondary-button"
          type="button"
          @click="verifyAndLoadWorkbench"
        >
          重试加载
        </button>
      </div>

      <div
        v-if="workbenchMounted"
        v-show="workbenchState !== 'error'"
        class="scrapbook-frame-wrap"
      >
        <iframe
          :key="frameKey"
          ref="workbenchFrame"
          class="scrapbook-frame"
          :src="workbenchUrl"
          title="2026 年度可爱手账 DIY 工作台"
          @load="handleFrameLoad"
        ></iframe>
      </div>
    </section>

    <section
      id="scrapbook-downloads"
      class="scrapbook-downloads"
      aria-labelledby="scrapbook-downloads-title"
    >
      <div class="scrapbook-downloads__header">
        <div>
          <h2 id="scrapbook-downloads-title">配套分层模板与透明相框下载</h2>
          <p class="scrapbook-downloads__desc">
            包含可拆改分层 PPTX 源文件、12 个月总览预览图以及 1 至 12
            月独立透明相框 PNG 模板。
          </p>
        </div>
      </div>

      <div class="scrapbook-bundle-actions">
        <a
          class="secondary-button scrapbook-link-button"
          :href="pptxDownloadUrl"
          download="2026年度可爱手账模板_可拆改分层版.pptx"
        >
          下载可拆改分层 PPTX 模板
        </a>
        <a
          class="secondary-button scrapbook-link-button"
          :href="zipDownloadUrl"
          download="2026年度手账_12个月透明相框PNG模板.zip"
        >
          打包下载 12 个月透明相框 (.zip)
        </a>
        <a
          class="secondary-button scrapbook-link-button"
          :href="overviewDownloadUrl"
          download="12个月手账模板总览预览.png"
        >
          下载 12 个月总览预览图
        </a>
        <button
          class="secondary-button"
          type="button"
          :aria-expanded="showOverview"
          aria-controls="scrapbook-overview-panel"
          @click="showOverview = !showOverview"
        >
          {{ showOverview ? "收起总览预览" : "查看 12 个月总览预览" }}
        </button>
      </div>

      <figure
        v-if="showOverview"
        id="scrapbook-overview-panel"
        class="scrapbook-overview"
      >
        <img
          :src="overviewImageUrl"
          alt="2026 年度 12 个月手账模板总览预览"
          loading="lazy"
        />
        <figcaption>12 个月手账默认配色与版式总览预览</figcaption>
      </figure>

      <div class="scrapbook-month-section">
        <h3 class="scrapbook-month-title">按月单独下载透明相框 PNG</h3>
        <div class="scrapbook-month-grid">
          <a
            v-for="item in monthTemplates"
            :key="item.monthNumber"
            class="secondary-button scrapbook-link-button scrapbook-month-link"
            :href="item.href"
            :download="item.filename"
          >
            {{ item.label }}
          </a>
        </div>
      </div>
    </section>
  </main>
</template>

<style scoped src="./yearly-scrapbook.css"></style>
