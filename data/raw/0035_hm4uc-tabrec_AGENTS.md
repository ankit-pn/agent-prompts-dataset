# AGENTS.md — TabRec

Browser extension that records one or many tabs at once plus the microphone. WXT + React + TypeScript, Chromium-first, Firefox via Studio. Requirements and decisions: [docs/SRD.md](docs/SRD.md) — read it before adding a feature, and update its FR table when scope changes.

## Architecture rule

Dependencies point inward only:

```text
entrypoints/  → composition roots (WXT). Wire adapters, route messages. No business logic.
presentation/ → React UI. Talks to the background through infrastructure/messaging.
infrastructure/ → adapters: chrome.*, MediaRecorder, WebAudio, canvas, OPFS.
application/  → RecordingService (use cases) + ports.ts (interfaces).
domain/       → pure TS: session state machine, settings, layout, file naming.
shared/protocol.ts → the typed message contract between contexts.
```

- `domain/` and `application/` import no browser API and no `wxt/*`; that is what keeps them unit-testable in Node.
- New capability = new port in `application/ports.ts` + adapter in `infrastructure/` + wiring in an entrypoint. `RecordingService` stays browser-agnostic.
- Every cross-context message is a member of a union in `shared/protocol.ts`, carrying a `target`.

## Contexts and who owns what

| Context | Owns |
|---|---|
| `background.ts` (service worker) | Authoritative `SessionState`, persisted to `storage.session`; can die at any moment |
| `offscreen/` (Chromium) | All MediaStreams and `RecorderEngine` |
| `studio/` | Its own `RecorderEngine` + local session (display capture, every browser) |
| `popup/`, `options/`, `recordings/`, `setup/` | UI only |

## Gotchas no config will tell you

- `tabCapture.getMediaStreamId({targetTabId})` works only on tabs where the user invoked the extension (popup open, shortcut, context menu). Hence the "Add this tab" flow; a tab picker list cannot work.
- Stream ids are single-use and expire in seconds: consume them before any countdown.
- Hidden documents have no `requestAnimationFrame`; the compositor is clocked by `media/ticker.worker.ts`.
- A minimized window must keep recording: `<video>` can pause in hidden pages, so the compositor reads frames via `MediaStreamTrackProcessor` (`media/frameSource.ts`) and repeats the last one.
- MediaRecorder WebM has no Duration (unseekable); `media/webmDuration.ts` reserves a slot in the first chunk and fills it at finalize.
- Popup and offscreen cannot show permission prompts; mic permission is granted once in `setup.html`.
- Capturing a tab mutes it for the user; `AudioGraph.route(..., { monitor: true })` plays it back.
- Blob/worker code must load from the extension origin (CSP `'self'`); use Vite `new URL(..., import.meta.url)`, never `blob:` workers.

## Done means

`npm run check` is green (typecheck + vitest) and `npm run build` plus `npm run build:firefox` both succeed. Media changes also pass the manual matrix in the `media-pipeline` skill.

## Skills

- `.claude/skills/extension-ui/` — **UI work**: building or restyling any page, picking tokens/colors, UX or accessibility review.
- `.claude/skills/media-pipeline/` — **media work**: capture, `RecorderEngine`, audio mixing, compositing, MediaRecorder, OPFS, new sources or outputs.
- **impeccable** (`pbakaus/impeccable`, install with `npx impeccable skills install`) — design critique and polish; design context lives in `.impeccable.md`.
