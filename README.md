啊吧啊吧，我是一个粉刷匠，粉刷本领强。

## 本地运行

使用 Python 3.12、uv 和 Node.js 24。在仓库根目录准备 `.env`，可参考 `.env.example`。登录需要填写 `DATABASE_URL` 和 `REDIS_URL`，并启动相应服务。本机用 HTTP 访问时设置 `SESSION_COOKIE_SECURE=false`。

```powershell
npm --prefix frontend ci
npm --prefix frontend run build
uv run alembic upgrade head
uv run python -m backend.users.create_user alice --display-name Alice
uv run python -m backend.main
```

建号命令会交互式提示输入密码。访问 `http://127.0.0.1:8000/login` 登录，成功后跳转到原聊天首页。只运行聊天时可以直接启动后端，从 `/` 打开聊天页。

生产环境配置见 [部署文档](docs/DEPLOYMENT.md)。
