# 仓库协作说明

涉及前端页面、组件、视觉样式、响应式布局或交互反馈的改动，先阅读并遵循 [前端设计规范](docs/FRONTEND_DESIGN.md)。在改动范围内复用规范中的设计变量和组件规则，提交前按规范检查。新增通用设计规则或调整现有规则时，同步更新该文档。

## 提交前格式校验

新检出后在仓库根目录运行 `uvx --from pre-commit==4.5.1 pre-commit install`。钩子按 [提交前检查配置](.pre-commit-config.yaml) 校验暂存内容。前端检查需要 Node.js 和 npm，首次运行会下载对应的格式工具。

若检查失败，按输出修复对应文件后重新暂存。Python 文件可用 `uvx ruff@0.15.6 format <文件>`，前端文件可用 `npm exec --yes --package=prettier@3.8.3 -- prettier --write --end-of-line auto <文件>` 整理格式。用 `uvx --from pre-commit==4.5.1 pre-commit run` 可主动检查当前暂存内容。
