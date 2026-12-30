# 阿里云 ECS 自动部署

将代码推送到 GitHub 的 `master` 分支后，GitHub Actions 通过 SSH 上传对应提交的构建源码。ECS 使用仓库的 Dockerfile 构建包含 Vite 页面和 FastAPI 后端的镜像，检查登录页和未登录访问限制，再替换应用容器。

业务环境变量在 GitHub 的 `production` 环境配置。工作流通过 SSH 传递临时配置文件，创建容器时注入环境变量，部署结束后删除临时文件。数据库连接串和模型密钥应保存在部署环境中。服务器无需预先创建 `.env`。

## 1. 准备服务器

本方案适用于 **Linux x86_64 / amd64 ECS**。使用 ARM ECS 前，需确认基础镜像和应用依赖支持该架构。

安装并启动 Docker Engine，在服务器执行 `docker version` 确认客户端和服务端均正常。按操作系统选择对应发行版。ECS 构建时需要访问 Docker Hub、npm 和 PyPI，或构建环境中配置的相应镜像源。Git 和 Compose 无需安装在 ECS 上，Node.js、npm 和 Python 由 Docker 构建阶段提供。 [Docker 官方安装说明](https://docs.docker.com/engine/install/)

以下示例使用 `deploy` 用户。已有合适的 SSH 用户也可以直接使用，并相应替换用户名。先以 root 执行：

```bash
useradd -m -s /bin/bash deploy
usermod -aG docker deploy
install -d -m 700 -o deploy -g deploy /home/deploy/.ssh
install -d -m 700 -o deploy -g deploy /opt/legal-assistant
```

如果 `deploy` 已存在，跳过 `useradd`。加入 docker 组后需重新登录。docker 组可控制整台主机，仅授予用于部署的可信账号。

在阿里云安全组和服务器防火墙允许：

- SSH 端口（默认 TCP 22）：GitHub 托管运行器必须能连接该端口。其出口地址会变动，只允许你自己电脑的 IP 无法完成自动部署；若要求固定来源 IP，可改用固定出口的运行器。
- TCP 8000：用于访问当前聊天页面，可以限制为自己的公网 IP。
- 配置 HTTPS 时，允许公网访问 TCP 80 和 443，供证书验证、HTTP 跳转和 HTTPS 访问使用。

应用发布使用 `legal-assistant` 及其临时备份容器。HTTPS 使用独立的 `legal-assistant-https` 代理容器。仓库原有的 `docker-compose.yml` 属于 Milvus，不参与本次应用部署。

## 2. 配置业务环境变量

打开仓库 `Settings → Environments → production`，在 **Environment variables** 中添加：

| 名称 | 内容 |
|---|---|
| `LLM_API_KEY` | 真实模型 API 密钥，必填 |
| `LLM_BASE_URL` | 接口地址，例如 `https://api.deepseek.com/v1`；留空使用应用默认值 |
| `LLM_MODEL` | 账号可用的模型名称，留空使用 `backend/core/config.py` 的默认值 |
| `REDIS_URL` | 必填。ECS 上的 Redis Unix socket 地址，填 `unix:///run/xw-redis/redis.sock?db=0` |
| `APP_ORIGIN` | 浏览器访问的站点源，例如 `https://assistant.example.com`。经代理部署且其请求协议或主机与浏览器不同的情况下填写 |
| `SESSION_KEY_PREFIX` | 生产会话键前缀，可填 `xw-assistant:prod:session:` |
| `SESSION_TTL_SECONDS` | 会话有效期（秒），可填 `86400` |
| `SESSION_COOKIE_SECURE` | 登录页面通过 HTTPS 提供时填 `true` |

每项只填值，不加 `LLM_API_KEY=`、`export`、引号或行尾注释。三个模型配置均通过 `vars` 上下文读取，同名 Secret 不参与取值。工作流显式绑定 `production`，并在构建前检查必填配置。Variables 中的值对有相应权限的用户可见。

宿主机 Redis 在 `/var/lib/redis/xw-session/redis.sock` 提供 Unix socket，权限为 `660`。部署脚本以只读方式挂载该目录，为应用容器添加 socket 所属的组，并在部署期间检查容器能否收到 `PONG`。本机路径形式的 `REDIS_URL` 可放在 `production` 的 **Environment variables** 中。

临时文件在构建机和服务器均限制为仅部署用户可读写，通过 `docker run --env-file` 注入后删除。容器重启会保留已注入的环境变量。脚本固定容器内部 `HOST=0.0.0.0`、`PORT=8000`，无需额外设置。Docker 管理员能够读取容器环境变量。

如需完全手动部署，脚本仍支持读取服务器 `/opt/legal-assistant/.env`。自动部署使用独立临时文件，不覆盖该手动配置文件。

聊天页和聊天接口都需要有效的登录会话。部署前需准备 Redis 和第 4 节的 PostgreSQL 连接串。

## 3. 配置 SSH 部署密钥

在自己的电脑上生成一对专用于这个项目的密钥：

```bash
ssh-keygen -t ed25519 -C "legal-assistant-actions" -f legal-assistant-actions
```

提示输入口令时直接回车，生成供自动部署使用的无口令密钥。公钥文件为 `legal-assistant-actions.pub`，私钥为 `legal-assistant-actions`。在项目目录之外生成，勿提交私钥。

把公钥文件中的**一整行**追加到服务器 `/home/deploy/.ssh/authorized_keys`，然后以 root 执行：

```bash
chown deploy:deploy /home/deploy/.ssh/authorized_keys
chmod 600 /home/deploy/.ssh/authorized_keys
```

验证该密钥能登录，且部署用户拥有 Docker 权限：

```bash
ssh -i legal-assistant-actions -p 22 deploy@你的服务器公网IP "docker info >/dev/null && test -w /opt/legal-assistant"
```

### 获取服务器主机公钥

服务器的主机公钥用于确认连接的是你的 ECS，与上面的用户部署密钥不同。

在可信的 ECS 控制台终端执行：

```bash
cat /etc/ssh/ssh_host_ed25519_key.pub
```

将返回的 `ssh-ed25519 AAAA...` 拼成一行，准备填入 `SSH_KNOWN_HOSTS`：

```text
你的服务器公网IP ssh-ed25519 AAAA...实际主机公钥...
```

如果 SSH 使用非 22 端口，例如 2222，格式为：

```text
[你的服务器公网IP]:2222 ssh-ed25519 AAAA...实际主机公钥...
```

IP 或域名必须与 `SSH_HOST` 完全一致。工作流启用严格主机校验，主机重装或更换主机密钥后，需要重新核对并更新该值。

## 4. 配置 GitHub Secrets

打开仓库 `Settings → Environments → production`，在同一个环境的 Secrets 中添加 SSH 配置。也可使用 [Repository secrets](https://github.com/Wanghao123k/legal-assistant/settings/secrets/actions)：

| Secret 名称 | 内容 |
|---|---|
| `SSH_HOST` | ECS 公网 IPv4 地址或域名，不带 `http://` |
| `SSH_PORT` | SSH 端口，通常为 `22`，不填时默认 22 |
| `SSH_USER` | 部署用户名，不填时默认 `deploy` |
| `SSH_PRIVATE_KEY` | `legal-assistant-actions` 私钥的完整内容，包括 BEGIN/END 两行 |
| `SSH_KNOWN_HOSTS` | 上一步准备的主机公钥记录 |
| `DATABASE_URL` | 必填。生产 PostgreSQL 连接串，格式为 `postgresql+psycopg://用户:密码@数据库主机:5432/数据库名`。数据库需能从容器访问，账号需有执行迁移的权限 |

部署脚本会先通过新镜像执行 `alembic upgrade head`，迁移成功后再替换应用容器。数据库连接串应配置在 Secret 中，模型配置继续使用第 2 节的 Environment variables。

## 5. 首次发布

把新增的工作流、脚本和文档提交到 `master` 并推送：

```bash
git add .github/workflows/deploy.yml scripts/deploy.sh .gitattributes docs/DEPLOYMENT.md
git commit -m "Add automatic deployment to Aliyun"
git push origin master
```

打开仓库 [Actions 页面](https://github.com/Wanghao123k/legal-assistant/actions) 查看 `Deploy to Aliyun`。

首次运行会上传构建源码，在 ECS 上创建 `legal-assistant`。之后每次推送到 `master`（包括合并 PR）都会重新构建和发布。也可在工作流页面使用 `Run workflow`，选择 `master` 手动重试。

GitHub Actions 将对应提交的 Dockerfile 和应用构建文件打成源码包，并在日志中记录包大小。ECS 收到源码后直接构建应用镜像，后续发布可复用已有的 Docker 构建缓存。首次构建或基础镜像、依赖变更时，下载耗时取决于 ECS 到相应软件源的网络，构建也会占用 ECS 的 CPU、内存和磁盘。

两个模块由同一个应用容器和站点提供，共用 `/login` 和账号会话。首次部署成功后，在 ECS 上运行以下命令创建账号。从首页登录后，发送一条消息检查法律助手，再通过顶部导航切换到声乐教练，确认同一会话可访问 `/vocal-coach`。通过 HTTPS 提供站点时，设置 `SESSION_COOKIE_SECURE=true`。 [项目目录与路由](ARCHITECTURE.md)

```bash
docker exec -it legal-assistant python -m backend.users.create_user alice --display-name Alice
```

```bash
docker ps --filter name=legal-assistant
docker logs --tail 100 legal-assistant
docker inspect --format '{{.State.Health.Status}}' legal-assistant
```

Docker 通过 `/healthz` 确认应用进程能够响应。模型调用和站点的公网访问可在登录后发送消息时一并验证。

### 启用公网 IP 的 HTTPS

应用已运行并开放 TCP 80 和 443 后，手动运行 `Deploy to Aliyun`，选择 `master` 并把公网 IPv4 地址填入 `https_ip`。工作流通过 SSH 上传 Caddy 镜像，启动代理并从公网校验证书。Caddy 使用 Let’s Encrypt 签发 IP 证书，证书存入 Docker 卷并由 Caddy 自动续期。代理转发到 ECS 上的 `127.0.0.1:8000`。

HTTPS 验证通过后，把 `APP_ORIGIN` 设为 `https://<公网 IPv4>`，保留 `SESSION_COOKIE_SECURE=true`，再次手动运行工作流并留空 `https_ip` 以更新应用容器。然后打开 `https://<公网 IPv4>/login` 登录。若无需公网直连应用，可通过安全组限制 TCP 8000 的入站访问。

## 6. 以后修改环境变量

在 GitHub 的 `production` 环境中更新相应 Variable 或 Secret，然后在 Actions 的 `Deploy to Aliyun` 页面选择 `Run workflow → master`。工作流会使用新配置重新创建容器，无需修改代码。单独 `docker restart` 会保留容器创建时的旧值。

## 7. 失败与回退

源码上传、镜像构建、冒烟检查、配置预检查或数据库迁移失败时，旧容器继续运行。替换容器时有短暂中断。新容器未通过启动检查时，脚本会删除新容器并尝试恢复旧容器。第一次部署没有旧容器可恢复。恢复应用容器后，数据库会保留已成功应用的迁移版本。

成功发布后需要回退代码，可在 GitHub 撤销对应代码提交并推送到 `master`，触发重新部署；仍使用 `production` 当前的模型配置。需要回退配置时，先恢复对应 Variable，再运行工作流。手动按旧镜像部署则需另外准备服务器 `.env`，自动部署不会留下临时配置文件供后续读取。

旧镜像会保留在服务器。随发布次数增加，定期使用 `docker system df` 查看空间，确认无需回退后再按具体标签删除不用的应用镜像。

如果主机掉电或部署进程被强制结束，可能留下 `legal-assistant-previous`。脚本会停止后续部署，防止覆盖备份。在确认没有部署正在运行后，检查两个容器，再决定保留哪个：

```bash
docker ps -a --filter name=legal-assistant
docker logs --tail 100 legal-assistant
```

恢复备份的示例（会删除当前同名应用容器）：

```bash
docker rm -f legal-assistant
docker rename legal-assistant-previous legal-assistant
docker start legal-assistant
```

若当前容器已验证正常，则只删除已停止的 `legal-assistant-previous`。发布成功后会自动清理上传目录。任务中断或清理失败时，上传文件可能留在 `/opt/legal-assistant/incoming/`。确认任务已结束后，可删除对应目录里的 `source.tar.gz`、`deploy.sh` 和临时 `runtime.env`，旧版任务遗留的镜像包名为 `image.tar.gz`。

参考：[GitHub Actions 触发条件](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows)、[GitHub Secrets](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets)、[Docker run](https://docs.docker.com/reference/cli/docker/container/run/)。
