---
name: zappi-motion-system
description: >-
  Use when writing or reviewing Zappi Anime.js 5 showcase scripts, motion specs,
  beat-grid briefs, or editable HTML films (easings, product spring, press
  scales, human tap pacing, focus zoom, and 60fps Playwright film workflow).
---
# Zappi Motion System (Anime.js 5 & Showcase Films)

Superminimal product motion for Zappi showcases: warm paper, ink, Geist, one job on screen.

Source of truth: `.agents/skills/motion-system/` in `edogbeatz/zappi-www` (`SKILL.md`, `easing.md`, `springs.md`, `film.md`).
Scope split: Landing-page product-sheet vignettes (contacts, Grokbot, swap, key wave) stay on GSAP in `.agents/skills/preview-motion/SKILL.md` and `components/home/preview-motion.ts`. Do not add a second spring to a vignette. Use this skill for shared curves, Anime.js 5 animations, and rendered showcase films.

## 1. Visual style

- Canvas: `--background` (`#fbfaf9`). Text and controls: `--foreground` (`#343433`). Cards: white. Muted wells: `--muted` (`#f2f0ed`).
- Semantic color: at most one, and only if the product already uses it: `--success` = completed yes; `--warning` = zap in the wordmark; code wells may use `--palette-void`. A film does not invent an accent.
- Typography: Geist (`font-weight: 500` on display headings and balances, tight tracking).
- Radii: start at `--radius` (`12px`), outer well `16px`. Nested corners share a center (`inner = outer − padding`).
- Icons: one stroke, same weight on every state.
- Interaction feel: hover and color use `ease-out-quart` and the duration scale; release uses the product spring; press-in is `70ms`, `in(2)`.
- Loop and reduced motion: the sheet returns to the pose it opened with; reduced motion keeps that opening frame.

**Banned:**
- Bouncy springs (`bounce` above the product value), elastic eases, back eases, and the unused `--ease-spring` bezier
- Particle bursts, glows, gradients on chrome
- Text blur, backdrop blur, camera blur, subframe blending (`tmix`)
- `will-change` on a layer the camera scales
- Dead time or a tour of unrelated components

## 2. Easings and durations (Anime.js 5 & CSS)

Tokens live in `app/globals.css`. Default for color, opacity, and small moves is `out-quart` (`--default-transition-timing-function`).

**Critical Anime.js 5 rule:** Anime.js 5 does not accept cubic-bezier strings — `ease: 'cubicBezier(...)'` plays as linear. Always import `cubicBezier` from `'animejs'`. Also do not substitute `outExpo` or `out(4)`; Anime.js 5 changed the Expo curve, so match the exact bezier:

| Token | Cubic bezier | Anime.js 5 | Use |
| --- | --- | --- | --- |
| `--ease-out-quart` | `0.25, 1, 0.5, 1` | `cubicBezier(0.25, 1, 0.5, 1)` | Default: hover, fade, color |
| `--ease-out-expo` | `0.16, 1, 0.3, 1` | `cubicBezier(0.16, 1, 0.3, 1)` | Fast arrival that settles |
| `--ease-emphasized` | `0.2, 0, 0, 1` | `cubicBezier(0.2, 0, 0, 1)` | Slow start, arrives with weight |
| `--ease-spring` | `0.5, 1.6, 0.4, 1` | **Do not use** | Unused bezier overshoot; use product spring |

**Press-in exception:** `70ms`, Anime.js `in(2)` (quad in, same family as GSAP `power2.in`). Full-width control scales to `0.97` (`BAR_PRESS_SCALE`). Small mark scales to `0.84` (`MARK_PRESS_SCALE`).

**Durations (milliseconds):** Anime.js 5 defaults to milliseconds (`duration: 0.42` is <1ms, not 0.42s). Set `engine.timeUnit = 's'` only for a whole film already written in seconds.

| Token | ms | Use |
| --- | --- | --- |
| `--duration-instant` | 75 | Press-in is 70ms, next to this step |
| `--duration-fast` | 150 | Hover and color (`transition-fast`) |
| `--duration-base` | 200 | Short fade |
| `--duration-slow` | 300 | Field focus (background and ring) |
| `--duration-slower` | 500 | Crossfade of two icons |

**CSS conflict guard:** `@utility transition-fast` (150ms, `--ease-out-quart`) includes `transform`. Any element scaled by Anime.js or GSAP must set `transition: none`. Keep `motion-reduce:transition-none` on controls.

## 3. Product spring

One shared product spring across Zappi:

```js
import { spring } from 'animejs'
const productSpring = spring({ mass: 1, stiffness: 460, damping: 30 })
```

- Matches `createSpringEase(460, 30)` in `components/home/preview-motion.ts`.
- Derived values: damping ratio `0.70`, bounce `0.301` (`1 − damping ratio`), perceived duration `293ms` (`2π / sqrt(stiffness)`), settling duration `720ms` (includes Anime.js 200ms rest window), overshoot `4.6%`.
- Never call `spring()` with no arguments (defaults to bounce `0.5`, too bouncy). Never use deprecated `createSpring()`.
- **Timing a release:** `settlingDuration` is read-only. Use `.stretch(ms)` to keep the curve shape and finish at a chosen beat (e.g. `productSpring.stretch(420)` for the 420ms vignette release). Do not also pass `duration` on that `animate()` call; the spring replaces it.
- **Where used:** releases, cursor release, row slides, thread reveals, swap. Press-in is not a spring; fades can stay on `out-quart`.
- **Multiple targets:** sum one spring per target change so the value is a pure function of time (seek-safe): `value(t) = start + sum((target_i − target_i−1) * step(t − change_i))`.
- **Drags:** while pointer is down, value follows pointer directly; on release, start a new spring from the release value.
- **Leading/trailing edges:** tab indicator and toggle knob edges use the same spring with staggered start times so the leading edge pulls ahead of the trailing edge.
- **Scrubbing / seek rule:** omit `onComplete` on springs inside a scrubbed film (it writes state). Seeking the parent timeline is the clock — never drive a rendered film with `requestAnimationFrame`.

## 4. Showcase film workflow (editable HTML → verified video)

### Step 1: Collect only missing inputs
Ask only for what is not already fixed:
1. **The product action** — one job, with a readable hold on the result.
2. **Format and duration** — if not the established pot loop default (`1440×1440`, `60fps`, `14s`, `120 BPM`, `7 bars`, `28 beats`).
3. **Sound** — silent, UI sounds only, or music (music must name the track and its license; `120 BPM` is the default grid).

Do not ask for a song catalog, a color palette, or a list of unrelated components.

### Step 2: Show the beat-grid state list first
Before writing any code, present the state list mapped to the beat grid and wait for approval as the brief.
- Every beat does something useful: a press, drag, settle, or readable hold. No fidgeting to fill a beat.
- Over-craft the opening 2–3s hook; keep the rest calm and readable.
- One shape when the action is a morph (same shape changing size and radius). Swapping text needs its own exit and enter (opacity + short move) so two labels never share the frame.
- **Human tap pacing:** add a `250–350ms` hover/hesitate pause before every press (`0.97` bar / `0.84` mark, `70ms` `in(2)`, spring release) so actions feel human rather than robotic.
- **Subtle camera focus-follow:** ease a gentle `1.06–1.10×` zoom toward the active control on tap (and back out) in log space with no `will-change`, so the film feels alive instead of like a flat slide deck.
- Exact loop seam: last frame matches the first frame in both cursor position **and velocity**.

### Reference pot loop grid (1440×1440, 60fps, 14s, 120 BPM, UI sounds, no music)
- `0–2s`: Agent pot button, click, limit slider, grab
- `2–4s`: `$20`, then `$30` at `2.0`, `$40` at `2.5`, release, request capsule
- `4–6s`: Example `$8` data API request, oversized Approve (~73% of square), press
- `6–8s`: Release, loader, green check complete at `8.0` (~43% of square; represents permission, not a settled payment — must not look like reversing a payment)
- `8–10s`: Approved. Agent can now send. Readable result
- `10–12s`: Check retracts to the pot. Closing line enters ("Money for humans and agents")
- `12–14s`: Closing, cursor returns, opening button, exact seam

### Step 3: Build & render
1. **One editable HTML file** using Anime.js 5 and a paused timeline. `seek(t)` sets every visible property deterministically. No CSS transitions, no timers, no internal clock.
2. **Parameterized timing constants:** define every beat duration and keyframe offset as named constants so re-cutting length (e.g. 14s ↔ 20s) reflows the whole timeline cleanly.
3. **Eases & springs:** imported `cubicBezier(...)` helpers and `productSpring` (use `.stretch(ms)` to fit a beat). No `onComplete` on scrubbed springs.
4. **Sound placement:** lock UI click sounds to beat transients (`start = visualTime − peakOffset`). When music is added, measure the downbeat, start on it, and tune UI click pitches to the track's key. Clicks-only (zero music) remains a valid minimal finish.
5. **Beat-frame QA first:** render one frame per beat with Playwright and inspect for off-grid timing, crowding, or phone-size readability before rendering the full video.
6. **Full render:** Playwright at 60fps, one sample per frame (`i / 60` for `i = 0 .. duration * 60 − 1`; do not append a duplicate first frame). No subframe blending and no `tmix`.
7. **Verify:** confirm duration, resolution, and 60fps with `ffprobe` and show stills.
