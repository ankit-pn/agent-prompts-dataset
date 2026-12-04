---
name: extension-ui
description: TabRec UI design system and UX review. Use when building or restyling the popup, options, recordings, studio or setup pages, choosing colors or tokens, or reviewing UX and accessibility.
---

# TabRec UI

Design context (users, personality, anti-references) lives in `.impeccable.md`; tokens and component classes live in `src/presentation/styles/app.css`. Both are the single source of truth: read them, then build with what they define.

## Steps

1. **Place it.** UI code goes in `src/presentation/<page>/`; shared pieces in `src/presentation/components/`. Entry points only call `mount(App)`.
2. **Compose from primitives.** `Button`, `Switch`, `Segmented`, `Select`, `Field`, `Notice`, `Favicon` (`components/controls.tsx`), plus `QuickSettings` and `SessionPanel`. Add a primitive only when a pattern appears on two pages.
3. **Style with tokens.** Every color, space and radius is a `var(--…)` from `app.css`. A new token goes in both the light and the dark block.
4. **Write copy in both locales.** Add the key to `en` in `src/presentation/i18n/index.ts`; the `vi` record is typed to require it.
5. **Review** against the checklist below. With impeccable installed, run `/impeccable critique` on the page, then `/impeccable polish`.

Done when every checklist item holds for the page you touched.

## Checklist

- **One primary action** per screen, visually dominant (`btn--rec` to record/stop, `btn--ink` otherwise).
- **Red means recording.** `--rec` appears only on REC state, record and stop.
- **Popup fits 360 px** wide with no horizontal scroll; idle view needs no scrolling on a 600 px tall popup.
- **Keyboard:** every control reachable by Tab, visible `:focus-visible` ring, arrow keys move within `Segmented`.
- **Labels:** icon-only buttons carry `aria-label` and `title`; switches use `role="switch"` with `aria-checked`.
- **Contrast** ≥ 4.5:1 for text and ≥ 3:1 for control boundaries, in light and dark.
- **Live state** announced: status pill is `aria-live="polite"`, errors use `role="alert"`.
- **Errors are actionable:** each `Notice` names the fix and offers it as a link or button.
- **Motion** ≤ 150 ms, removed under `prefers-reduced-motion`.
- **Numbers** that change (timer, sizes, counts) use `.tabular`.

## Open-source references

Study these for patterns; copy ideas, not code (licenses differ).

| Repo | Learn |
|---|---|
| [pbakaus/impeccable](https://github.com/pbakaus/impeccable) | Design vocabulary, anti-patterns, critique/polish commands |
| [anthropics/skills](https://github.com/anthropics/skills) (`frontend-design`) | Committing to a distinct aesthetic direction |
| [vercel-labs/web-interface-guidelines](https://github.com/vercel-labs/web-interface-guidelines) | Interaction details: focus, forms, feedback timing |
| [radix-ui/primitives](https://github.com/radix-ui/primitives) | ARIA patterns for switch, radio group, select |
| [alyssaxuu/screenity](https://github.com/alyssaxuu/screenity) (GPL-3.0) | Recorder UX flows: countdown, recording controls, library |
| [wxt-dev/wxt](https://github.com/wxt-dev/wxt) `templates/react` | Entrypoint structure for extension pages |
