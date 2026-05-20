# {{PROJECT_NAME}}

Vite + TypeScript + Vue 3 monorepo scaffold managed with pnpm workspaces.

## Workspace layout

- `packages/*`: shared packages that can be built and published independently.
- `apps/*`: deployable web applications that may consume workspace packages.
- `tests/*`: package-focused unit test projects.
- `playground`: a standalone Vite visual debugging workbench for components.

## Commands

```bash
pnpm install
pnpm lint
pnpm typecheck
pnpm test
pnpm build
pnpm --filter playground dev
```

## Initial packages

- `@{{PROJECT_SCOPE}}/ui`: minimal shared Vue component package.
- `@{{PROJECT_SCOPE}}/demo`: example app consuming `@{{PROJECT_SCOPE}}/ui`.
- `playground`: searchable component workbench consuming `@{{PROJECT_SCOPE}}/ui`.
