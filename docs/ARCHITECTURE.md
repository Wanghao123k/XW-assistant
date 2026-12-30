# 小王助手项目结构

法律助手和声乐教练共用小王助手网站、账号、Redis 会话和一个部署。Vite 构建一套前端资源，由同一个 FastAPI 应用提供页面和 API。生产环境使用现有 Docker 应用镜像。 [部署说明](DEPLOYMENT.md)

| 入口 | 用途 |
| --- | --- |
| `/login` | 共用登录页。开启会话后默认进入法律助手。 |
| `/` | 法律助手。已有的 `/index.html` 链接也指向这里。 |
| `/vocal-coach` | 声乐教练。直接访问时会先检查会话，必要时引导用户登录后返回该模块。 |
| `/yearly-scrapbook` | 2026 年度手账。仅对指定授权账号开放导航与访问，其他账号完全隐藏并由后端拦截。 |
| `/api/auth/login`、`/api/auth/logout`、`/api/users/me` | 共用登录、退出和当前账号（含可见模块列表）接口。 |
| `/api/yearly-scrapbook/*` | 年度手账工作台页面及配套 PPTX、透明相框 PNG 模板受控访问接口。 |
| `/api/chat` | 法律助手对话接口。 |

## 前端

```text
frontend/
├── index.html                    # 共用工作台入口
├── login.html                    # 共用登录入口
├── static/                       # 按模块存放静态资源，由后端鉴权分发
│   └── yearly-scrapbook-2026/    # 年度手账工作台、模板、预览图和贴纸
└── src/
    ├── app/                      # Vue 工作台、模块切换和会话状态
    ├── auth/                     # 登录页、查询会话和退出
    ├── modules/
    │   ├── legal-assistant/      # 欢迎页、建议问题和法律对话
    │   ├── vocal-coach/          # 声乐教练页面
    │   └── yearly-scrapbook/     # 年度手账模块外壳与模板下载区
    └── shared/                   # 路径约定、模块可见性和共享设计变量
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
    ├── vocal_coach/              # 声乐教练包，录音与分析接口待实现
    └── yearly_scrapbook/         # 年度手账专属账号权限校验与静态模板分发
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
│   └── routing.py                # 意图识别节点和条件路由
├── response/
│   ├── clarification.py          # 追问缺失信息
│   ├── fallback.py               # 处理超出范围的请求
│   └── generate.py               # 结合本轮参考法条生成回复
└── rag/
    ├── config.py                 # 知识库配置和数据路径
    ├── data_preparation.py       # 读取 PDF、按法条分块
    ├── index_construction.py     # 向量索引构建、加载和相似度查询
    └── retrieval.py              # 在线检索节点，按进程复用模型和索引
```

对话图从 `messages` 开始识别意图。法律咨询和法条查询经过 `retrieve_documents → generate_reply`，闲聊直接生成回复。信息不足或意图不明时追问，超出范围时返回引导语。

### 本地法律知识库

把 PDF 放在 `data/legal_assistant/raw/`，文件名用法律名称，例如 `民法典.pdf`。在仓库根目录运行以下命令，首次运行会下载嵌入模型。

```powershell
uv run python -m backend.modules.legal_assistant.rag.index_construction
```

命令按条文分块，将 FAISS 索引和模型缓存分别保存到同级的 `vector_index/` 和 `models/`，两者都不提交到 Git。索引包含 pickle 数据，只使用自己构建的可信文件。修改 PDF 或嵌入模型后，重新运行建库命令并重启后端。

检索优先使用结合上文改写的问题，否则使用最后一条用户消息。指定条号时按法律名称和条号精确查找，例如“民法典第五百七十七条”和“民法典第577条”可查到同一条。未指定条号时使用 FAISS 语义检索。结果最多取 `DEFAULT_CONFIG.top_k` 条（默认 3 条），写入 `documents`，仅在当次生成时作为参考。

后端从本地缓存加载嵌入模型。缺少索引或模型缓存时，检索节点记录日志并返回空列表，提示模型说明资料不足。当前精简 Docker 镜像未包含 RAG 依赖、索引或模型缓存。
