#  [AGENTS.md](http://AGENTS.md)

## Commands

- `pnpm dev` — `next dev`
- `pnpm build` — `next build`
- `pnpm start` — `next start`
- `pnpm lint` — `eslint .`

### Do Not Run

- `pnpm start` without running `build` first
- `pnpm dev` if dev server is already running
- `pnpm build` — reserved for CI only
- `git push --force` on any branch
- Do not commit both `package-lock.json` and `pnpm-lock.yaml`

## Architecture

- Next.js 16 App Router, single-route app (`src/app/page.tsx` is `/`)
- `layout.tsx` = Server Component; `page.tsx` = `"use client"`
- Static in-memory pricing data array — no API, no fetching
- State: React hooks (`useState`/`useMemo`/`useEffect`) + localStorage with TTL helpers from `src/lib/utils.ts`

## Stack Overview

- Next.js 16 / React 19 / TypeScript 5 (strict)
- Tailwind CSS v4 — CSS-first config in `globals.css`, no `tailwind.config` file
- shadcn/ui (New York style) + Radix UI primitives
- Recharts (charts), lucide-react (icons), next-themes (theming)
- Geist + Geist Mono fonts via `next/font/google`

## Directory Structure

```
src/
├── app/
│   ├── globals.css        # Tailwind v4 entry, theme tokens, light/dark
│   ├── layout.tsx         # Root layout, fonts, ThemeProvider, metadata
│   └── page.tsx           # Home page (client component, chart + settings)
├── components/
│   ├── bar-chart-multiple.tsx   # Recharts bar chart with filtering
│   ├── chart-settings.tsx       # Settings panel (price range, modes, checkboxes)
│   ├── theme-provider.tsx       # next-themes wrapper
│   ├── theme-toggle.tsx         # Theme dropdown
│   └── ui/                      # shadcn primitives (button, card, chart, etc.)
└── lib/
    ├── utils.ts           # cn(), localStorage TTL helpers
    └── quartiles.ts       # Quartile math for price bands
```

## Key Patterns

- `cn()` for class merging (clsx + tailwind-merge)
- `cva` for component variants (buttons, toggles)
- `@/*` path alias → `./src/*`
- `"use client"` on any file using hooks or browser APIs
- `data-slot` attribute on shadcn components
- `ChartConfig` + `satisfies ChartConfig` for chart color definitions
- localStorage access wrapped in try/catch with TTL via `getWithTTL`/`setWithTTL`

## Important Rules

- Keep strict TypeScript — do not loosen `tsconfig.json`
- Use `@/` imports, not relative paths (exception: within `ui/` folder)
- New UI primitives → `src/components/ui/`
- Feature components → `src/components/`
- Theme tokens live in `globals.css` under `:root` / `.dark` (oklch values)
- Data is static in `page.tsx` — no external data fetching
- Preserve `accessibilityLayer` on charts and `aria-*` attributes on controls

## Additional Information

- Plan markdown files must be placed in the `.agents/plans/` directory
