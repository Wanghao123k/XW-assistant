import { posix } from "node:path";
import { fileURLToPath } from "node:url";
import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vite";

const backend = "http://127.0.0.1:8000";
const proxy = { "/api": { target: backend, changeOrigin: false } };

// 本地 Vite 也使用后端会话保护页面，同时保留模块热更新。
function checkPageSession(server) {
  server.middlewares.use(async (request, response, next) => {
    const url = new URL(request.url, "http://localhost");
    let pathname;
    try {
      pathname = posix
        .normalize(decodeURIComponent(url.pathname).replaceAll("\\", "/"))
        .toLowerCase();
    } catch {
      response.writeHead(400).end();
      return;
    }
    const isChat =
      pathname === "/" ||
      pathname === "/dist/" ||
      /\/index(?:\.html)?$/.test(pathname);
    const isLogin = pathname === "/login" || pathname === "/login.html";
    if ((!isChat && !isLogin) || !["GET", "HEAD"].includes(request.method)) {
      next();
      return;
    }

    const sessionStatus = await fetch(`${backend}/api/users/me`, {
      headers: { Cookie: request.headers.cookie ?? "" },
      signal: AbortSignal.timeout(3_000),
    })
      .then(async (session) => {
        await session.body?.cancel();
        return session.status;
      })
      .catch(() => 503);

    response.setHeader("Cache-Control", "no-store");
    if (
      (isChat && sessionStatus === 401) ||
      (isLogin && sessionStatus === 200)
    ) {
      response.writeHead(303, { Location: isChat ? "/login" : "/" }).end();
    } else if (isChat && sessionStatus !== 200) {
      response.writeHead(503, { "Content-Type": "text/plain; charset=utf-8" });
      response.end("登录服务暂不可用，请确认后端已启动后重试。");
    } else {
      if (isLogin) request.url = `/login.html${url.search}`;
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
        chat: fileURLToPath(new URL("./index.html", import.meta.url)),
        login: fileURLToPath(new URL("./login.html", import.meta.url)),
      },
    },
  },
});
