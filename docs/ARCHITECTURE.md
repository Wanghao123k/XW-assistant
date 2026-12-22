# 小王助手项目结构

法律助手和声乐教练共用小王助手网站、账号、Redis 会话和一个部署。Vite 构建一套前端资源，由同一个 FastAPI 应用提供页面和 API。生产环境使用现有 Docker 应用镜像。 [部署说明](DEPLOYMENT.md)

| 入口 | 用途 |
| --- | --- |
| `/login` | 共用登录页。开启会话后默认进入法律助手。 |
| `/` | 法律助手。已有的 `/index.html` 链接也指向这里。 |
| `/vocal-coach` | 声乐教练。直接访问时会先检查会话，必要时引导用户登录后返回该模块。 |
| `/api/auth/login`、`/api/auth/logout`、`/api/users/me` | 共用登录、退出和当前账号接口。 |
| `/api/chat` | 法律助手对话接口。 |

## 前端

```text
frontend/
├── index.html                    # 共用工作台入口
├── login.html                    # 共用登录入口
└── src/
    ├── app/                      # Vue 工作台、模块切换和会话状态
    ├── auth/                     # 登录页、查询会话和退出
    ├── modules/
    │   ├── legal-assistant/      # 欢迎页、建议问题和法律对话
    │   └── vocal-coach/          # 声乐教练页面
    └── shared/                   # 路径约定和共享设计变量
```

工作台负责模块导航和账号状态。模块自己的页面、样式、交互和 API 调用放入各自的目录。工作台内切换模块会保留当前页面的法律对话，刷新后清除。 [前端设计规范](FRONTEND_DESIGN.md)

## 后端

```text
backend/
├── main.py                       # FastAPI 入口，注册路由和应用生命周期
├── core/                         # 环境配置、数据库与模型客户端
├── users/                        # 账号、会话、鉴权和建号命令
├── web/                          # 前端静态资源、页面路由和账号摘要
└── modules/
    ├── legal_assistant/          # 对话 API、服务、对话图、意图识别与检索
    └── vocal_coach/              # 声乐教练包，录音与分析接口待实现
```

后端业务路由复用 `users/` 中的会话鉴权。法律助手的对话流程和检索代码位于自己的模块中。声乐教练页面已接入工作台导航，分析服务后续可在对应的模块中实现。

本地启动仍使用 `uv run python -m backend.main`。前端开发使用 `npm --prefix frontend run dev`，页面鉴权和 API 请求使用同一个本地 FastAPI 服务。

### 法律助手

```text
backend/modules/legal_assistant/
├── router.py                     # /api/chat 接口
├── schemas.py                    # 接口请求和响应
├── service.py                    # 调用对话图，取出回复
├── graph.py                      # 注册节点、连线和编译
├── state.py                      # LegalAssistantState 和 IntentResult
├── intent/
│   ├── prompt_intent.py          # 意图识别提示词和模型调用
│   └── routing.py                # 意图识别节点和待实现的条件路由
├── response/
│   └── generate.py               # 生成对话回复
└── rag/
    ├── config.py                 # 知识库配置和数据路径
    ├── data_preparation.py       # 读取 PDF、按法条分块
    ├── index_construction.py     # 向量索引构建、加载和相似度查询
    └── retrieval.py              # 预留在线检索节点
```

当前对话图只执行 `START → generate_reply → END`。意图识别和知识库检索尚未接入。图状态初始只需要 `messages`，其余字段均为可选。

知识库配置以仓库根目录为基准解析相对路径。原始 PDF 放在 `data/legal_assistant/raw/`。同级的 `vector_index/` 和 `models/` 分别用于存放本地索引和模型缓存，按需生成，不提交到 Git。
