import { posix } from "node:path";
import { fileURLToPath } from "node:url";
import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vite";

const backend = "http://127.0.0.1:8000";
const proxy = { "/api": { target: backend, changeOrigin: false } };
const vocalCoachPath = "/vocal-coach";
const yearlyScrapbookPath = "/yearly-scrapbook";

// 本地 Vite 也使用后端会话保护页面，同时保留模块热更新。
function checkPageSession(server) {
  server.middlewares.use(async (request, response, next) => {
    const url = new URL(request.url, "http://localhost");
    let normalizedPath;
    try {
      normalizedPath = posix.normalize(
        decodeURIComponent(url.pathname).replaceAll("\\", "/"),
      );
    } catch {
      response.writeHead(400).end();
      return;
    }
    const pathname = normalizedPath.toLowerCase();
    const isVocalCoach =
      normalizedPath === vocalCoachPath ||
      normalizedPath === `${vocalCoachPath}/`;
    const isYearlyScrapbook =
      normalizedPath === yearlyScrapbookPath ||
      normalizedPath === `${yearlyScrapbookPath}/`;
    // static 下的资源由后端鉴权分发，禁止 Vite 直接提供文件。
    const isStaticSource =
      pathname === "/static" ||
      pathname.startsWith("/static/") ||
      (pathname.startsWith("/@fs/") && pathname.includes("/static/"));
    if (isStaticSource) {
      response.writeHead(403, { "Content-Type": "text/plain; charset=utf-8" });
      response.end("请通过受保护接口访问该模块资源。");
      return;
    }
    const isWorkspace =
      isVocalCoach ||
      isYearlyScrapbook ||
      pathname === "/" ||
      pathname === "/dist/" ||
      /\/index(?:\.html)?$/.test(pathname);
    const isLogin = pathname === "/login" || pathname === "/login.html";
    if (
      (!isWorkspace && !isLogin) ||
      !["GET", "HEAD"].includes(request.method)
    ) {
      next();
      return;
    }

    const sessionResult = await fetch(`${backend}/api/users/me`, {
      headers: { Cookie: request.headers.cookie ?? "" },
      signal: AbortSignal.timeout(3_000),
    })
      .then(async (session) => {
        const user =
          session.status === 200
            ? await session.json().catch(() => null)
            : null;
        if (session.status !== 200) {
          await session.body?.cancel();
        }
        return { status: session.status, user };
      })
      .catch(() => ({ status: 503, user: null }));

    const sessionStatus = sessionResult.status;
    const canAccessScrapbook =
      Array.isArray(sessionResult.user?.modules) &&
      sessionResult.user.modules.includes("yearly-scrapbook");

    response.setHeader("Cache-Control", "no-store");
    if (isWorkspace && sessionStatus === 401) {
      let location = "/login";
      if (isVocalCoach) location = `/login?next=${vocalCoachPath}`;
      else if (isYearlyScrapbook)
        location = `/login?next=${yearlyScrapbookPath}`;
      response.writeHead(303, { Location: location }).end();
    } else if (
      isYearlyScrapbook &&
      sessionStatus === 200 &&
      !canAccessScrapbook
    ) {
      response.writeHead(403, { "Content-Type": "text/plain; charset=utf-8" });
      response.end("无权访问该模块");
    } else if (isLogin && sessionStatus === 200) {
      const destinations = url.searchParams.getAll("next");
      let location = "/";
      if (destinations.length === 1 && destinations[0] === vocalCoachPath) {
        location = vocalCoachPath;
      } else if (
        destinations.length === 1 &&
        destinations[0] === yearlyScrapbookPath &&
        canAccessScrapbook
      ) {
        location = yearlyScrapbookPath;
      }
      response.writeHead(303, { Location: location }).end();
    } else if (isWorkspace && sessionStatus !== 200) {
      response.writeHead(503, { "Content-Type": "text/plain; charset=utf-8" });
      response.end("登录服务暂不可用，请确认后端已启动后重试。");
    } else {
      if (isLogin || isVocalCoach || isYearlyScrapbook) {
        request.url = `${isLogin ? "/login.html" : "/index.html"}${url.search}`;
      }
      next();
    }
  });
}

export default defineConfig({
  appType: "mpa",
  plugins: [
    vue(),
    {
      name: "page-session",
      configureServer: checkPageSession,
      configurePreviewServer: checkPageSession,
    },
  ],
  server: { proxy },
  preview: { proxy },
  build: {
    rolldownOptions: {
      input: {
        workspace: fileURLToPath(new URL("./index.html", import.meta.url)),
        login: fileURLToPath(new URL("./login.html", import.meta.url)),
      },
    },
  },
});
