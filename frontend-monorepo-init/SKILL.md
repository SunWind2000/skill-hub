---
name: frontend-monorepo-init
description: 当需要从用户级模板初始化新的 Vite + TypeScript + Vue 3 前端 monorepo 仓库，刷新长期维护稳定依赖版本，并自动验证 lint/typecheck/test/build 时使用。
---

# Frontend Monorepo Init

## 概览

使用这个 skill 通过内置模板创建新的前端 monorepo。初始化时必须使用用户指定的新项目名，不能沿用模板仓库名。

## 必问信息

如果用户没有明确给出目标目录，默认在当前工作目录下创建同名目录。
只有在以下条件同时满足时，目标目录才设为当前目录：当前目录是空目录，且用户做出以下任一明确确认。

- 在请求或命令中显式写出 `--target .`
- 明确写出“就在当前目录初始化”
- 明确写出“不需要创建新的子目录”

## 初始化命令

优先使用脚本，不要手工复制模板：

```bash
python3 ~/.codex/skills/frontend-monorepo-init/scripts/init_frontend_monorepo.py --name <project-name> --target <target-dir>
```

脚本会执行：

1. 从 `assets/template` 复制模板。
2. 将 `{{PROJECT_NAME}}` 替换为项目名 slug，并将 `@{{PROJECT_SCOPE}}` 替换为 `@<project-name-slug>`。
3. 查询 npm registry，选择每个第三方依赖的最新稳定长期维护版本。
4. 更新所有 workspace `package.json` 中的外部依赖版本。
5. 运行 `pnpm install`、`pnpm lint`、`pnpm typecheck`、`pnpm test`、`pnpm build`。
6. 在目标目录没有 `.git` 时执行 `git init`。

### 脚本持续失败处理

如果脚本在修复环境问题后仍然失败，按以下步骤处理：

1. 收集详细错误日志：运行 `python3 ~/.codex/skills/frontend-monorepo-init/scripts/init_frontend_monorepo.py --debug --name <project-name> --target <target-dir>` 获取完整诊断信息。
2. 检查依赖环境：验证 Python 3.7+、pnpm、Node.js、git 的版本和可访问性。
3. 验证 npm registry 连接：测试 `npm config get registry` 和 `pnpm config get registry` 是否正常。
4. 如果完成以上检查后脚本仍失败，不要继续重复重试，直接提供手工初始化方案：
   - 手工复制模板：`cp -r ~/.codex/skills/frontend-monorepo-init/assets/template <target-dir>`
   - 手工更新项目名和 scope 占位符。
   - 手工更新 `package.json` 中的依赖版本。
   - 手工运行验证命令：`pnpm install && pnpm lint && pnpm typecheck && pnpm test && pnpm build`。
5. 向用户提供错误日志和诊断结论，便于后续优化脚本。

## 版本策略

初始化前必须刷新依赖版本。稳定长期维护版本按以下规则选择：

- 优先使用 npm `latest` dist-tag。
- 如果 `latest` 是 `alpha`、`beta`、`rc`、`canary`、`next` 等预发布版本，回退到最高的非预发布版本。
- 跳过 workspace、本地、file/link 依赖。
- `packageManager` 使用当前 npm registry 中稳定的 pnpm 版本。
- 不复用模板 lockfile；新仓库必须重新生成 lockfile。

## 验证要求

脚本默认必须执行完整验证。只有用户明确要求跳过验证时，才能传 `--skip-verify`。

完成后向用户报告：

- 目标目录。
- 项目名和 npm scope。
- 刷新的主要依赖版本。
- `pnpm lint`、`pnpm typecheck`、`pnpm test`、`pnpm build` 的结果。
