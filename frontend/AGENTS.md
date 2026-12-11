# Frontend AGENTS

## Stack

- Next.js 15 (App Router) + TypeScript.
- Static export (`output: "export"`) built to `frontend/out`, served by FastAPI at `/`.
- Vitest + React Testing Library for unit/component tests.

## Structure

- `app/` - routes (`/`, `/setup`, `/people`, `/tasks`, `/availability`) and global styles.
- `components/` - shared UI (`Shell`, `ChatSidebar`, `Card`, `Badge`, `Avatar`, `Progress`, `Stat`).
- `lib/` - typed API client and domain types (`lib/api.ts`).
- `e2e/` - Playwright end-to-end journeys (own backend on port 8010).

## Conventions

- Keep components small and typed.
- Use design tokens in `app/globals.css`; no one-off color values.
- Server components by default; add `"use client"` only when needed.
- No secrets in frontend code. API calls go through backend `/api/*`.
- Keep UI role-aware and tenant-aware; render only what the server also permits.

## Commands

- `npm run dev` - local dev server
- `npm run build` - static production build
- `npm run test` - unit/component tests
- `npx tsc --noEmit` - typecheck
- `npm run test:e2e` - Playwright E2E (starts its own backend; run `npx playwright install chromium` once)
