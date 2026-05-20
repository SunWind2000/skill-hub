---
name: frontend-monorepo-init
description: 当需要从用户级模板初始化新的 Vite + TypeScript + Vue 3 前端 monorepo 仓库，刷新长期维护稳定依赖版本，并自动验证 lint/typecheck/test/build 时使用。
---

# Frontend Monorepo Init

## 概览

使用这个 skill 从内置模板创建新的前端 monorepo。模板来自当前维护的基础仓库快照，但初始化时必须抹去模板仓库名，并使用用户指定的新项目名。

## 必问信息

如果用户没有明确给出项目名，先询问项目名。不要默认使用模板仓库名。

如果用户没有明确给出目标目录，默认在当前工作目录下创建同名目录；如果当前目录本身是空目录并且用户明确要求“就在当前目录初始化”，才把目标设为当前目录。

## 初始化命令

优先使用脚本，不要手工复制模板：

```bash
python3 ~/.codex/skills/frontend-monorepo-init/scripts/init_frontend_monorepo.py --name <project-name> --target <target-dir>
```

脚本会执行：

- 从 `assets/template` 复制模板。
- 将 `{{PROJECT_NAME}}` 替换为项目名 slug。
- 将 `@{{PROJECT_SCOPE}}` 替换为 `@<project-name-slug>`。
- 查询 npm registry，选择每个第三方依赖的最新稳定长期维护版本。
- 更新所有 workspace `package.json` 中的外部依赖版本。
- 运行 `pnpm install`、`pnpm lint`、`pnpm typecheck`、`pnpm test`、`pnpm build`。
- 在目标目录没有 `.git` 时执行 `git init`。

## 版本策略

初始化前必须刷新依赖版本。稳定长期维护版本按以下规则选择：

- 优先使用 npm `latest` dist-tag。
- 如果 `latest` 是 `alpha`、`beta`、`rc`、`canary`、`next` 等预发布版本，回退到最高的非预发布版本。
- 跳过 workspace、本地、file/link 依赖。
- `packageManager` 使用当前 npm registry 中稳定的 pnpm 版本。
- 不复用模板 lockfile；新仓库必须重新生成 lockfile。

## 验证要求

脚本默认必须跑完整验证。只有用户明确要求跳过时，才能传 `--skip-verify`。

完成后向用户报告：

- 目标目录。
- 项目名和 npm scope。
- 刷新的主要依赖版本。
- `pnpm lint`、`pnpm typecheck`、`pnpm test`、`pnpm build` 的结果。
