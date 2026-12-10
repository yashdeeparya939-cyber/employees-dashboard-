# Frontend AGENTS

## Stack

- Next.js 15 (App Router) + TypeScript.
- Static export (`output: "export"`) built to `frontend/out`, served by FastAPI at `/`.
- Vitest + React Testing Library for unit/component tests.

## Structure

- `app/` - routes (`/`, `/setup`, `/people`, `/tasks`, `/availability`) and global styles.
- `components/` - shared UI (`Shell`, `Card`, `Badge`, `Avatar`, `Progress`, `Stat`).
- `lib/` - typed demo data and domain types (temporary until API integration).

## Conventions

- Keep components small and typed.
- Use design tokens in `app/globals.css`; no one-off color values.
- Server components by default; add `"use client"` only when needed.
- No secrets in frontend code. API calls will go through backend `/api/*`.
- Keep UI role-aware and tenant-aware once backend integration lands.

## Commands

- `npm run dev` - local dev server
- `npm run build` - static production build
- `npm run test` - unit/component tests
