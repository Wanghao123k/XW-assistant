啊吧啊吧，我是一个粉刷匠，粉刷本领强。

## 本地运行

使用 Python 3.12、uv 和 Node.js 24。启动 PostgreSQL 和 Redis，在仓库根目录参照 `.env.example` 创建 `.env`，填写 `DATABASE_URL` 和 `REDIS_URL`。本机用 HTTP 访问时设置 `SESSION_COOKIE_SECURE=false`。

```powershell
npm --prefix frontend ci
npm --prefix frontend run build
uv run alembic upgrade head
uv run python -m backend.users.create_user alice --display-name Alice
uv run python -m backend.main
```

建号命令会交互式提示输入并确认密码。打开 `http://127.0.0.1:8000/`，浏览器会跳转到登录页。登录后即可使用聊天功能，也可在聊天页退出登录。已有账号可以跳过建号步骤。

使用 `npm --prefix frontend run dev` 或 `npm --prefix frontend run preview` 时，保持 FastAPI 在 `127.0.0.1:8000` 运行。建议在本地 `.env` 中留空 `APP_ORIGIN`。如需填写，使用浏览器实际打开的地址，包含协议、主机和端口。

生产环境配置见 [部署文档](docs/DEPLOYMENT.md)。
