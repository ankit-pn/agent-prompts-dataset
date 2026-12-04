---
name: media-pipeline
description: TabRec capture and recording pipeline. Use when changing tab or display capture, RecorderEngine, AudioGraph, Compositor, MediaRecorder or OPFS storage, or adding a new capture source or output format.
---

# Media pipeline

```text
background (RecordingService) ──EngineCommand──► offscreen/main.ts ──► RecorderEngine
  composite: sources → FrameSource → Compositor(canvas, worker tick) ─┐
             tab audio + mic → AudioGraph bus ───────────────────────┴─► TrackRecorder → ChunkSink (OPFS, WebM Duration slot) → file
  separate:  per source: video track + (its audio + mic) → own TrackRecorder → file
RecorderEngine ──EngineEvent (started/sourceEnded/notice/error/stopped)──► background
```

`RecorderEngine` takes ready `MediaStream`s and is host-agnostic: the offscreen document feeds it tab streams, Studio feeds it display streams. Keep it that way, so acquiring a stream stays in the host and recording stays in the engine.

## Adding a capture source

1. Acquire the stream in `infrastructure/media/streams.ts`.
2. Add its `SourceKind` in `domain/session.ts` and decide whether it is monitored (only `tab` is, because tab capture mutes the tab).
3. Feed it to the engine from a host (offscreen command or Studio action) as `{ source, stream }`.
4. Its video track's `ended` event already maps to `sourceEnded`; confirm the host removes it from the session.

## Adding an output format

Extend `domain/settings.ts` (`CONTAINERS`) and the candidate list in `media/mime.ts`. `pickMimeType` must keep a fallback that `MediaRecorder.isTypeSupported` accepts on every target browser.

## Invariants

- Consume `tabCapture` stream ids immediately; the countdown runs after streams exist (`RecorderEngine.start(countdownMs)`).
- One `AudioContext` per session; mic gain is shared by every bus, so mute is one call.
- Chunks flush every 1 s to OPFS through a sequential write chain; a failed write surfaces at `finalize`, it never drops data silently.
- `RecorderEngine.stop()` is idempotent and emits exactly one `stopped`.
- Removing the last source stops the session (the service handles this; the engine never records an empty canvas).
- **Recording survives a minimized window.** Nothing in the pipeline may depend on page visibility: no rAF, no `<video>` playback where `MediaStreamTrackProcessor` exists (`frameSource.ts`), every tick redraws the latest frame. Recorded tabs are `autoDiscardable: false` (`chrome/tabGuard.ts`); `AudioGraph` resumes a suspended context.
- **WebM is seekable.** `WebmDurationFixer` reserves an 8-byte Duration in the first chunk and the sink overwrites it at `finalize(mime, durationMs)`. A new sink must call both; keep the whole header in the first chunk.

## Manual test matrix

Run in a Chromium build (`npm run dev`) for any change here; done when every row behaves as stated.

| Case | Expect |
|---|---|
| 1 tab + mic, 30 s | File plays with tab audio and voice |
| Add 2nd tab while recording, composite | One grid video, both tabs visible after the add |
| Same, separate | Two files, second starts at the add time |
| Close a recorded tab mid-session | Recording continues; source disappears |
| Pause 10 s, resume | Output skips the paused span; timer excludes it |
| Minimize the browser window 60 s mid-recording (Chrome and Cốc Cốc), composite and separate | Video has no freeze or gap, audio continues, length matches the timer |
| Open the WebM in Chrome and VLC | Shows the real duration and seeking works (`ffprobe -show_entries format=duration` is not N/A) |
| Kill the service worker (`chrome://serviceworker-internals`) | Popup still shows state; Stop works |
| Mic permission revoked | Notice shown; recording continues without mic |
| Studio in Firefox (`npm run dev:firefox`) | Screen + window sources record into one file |

## References

- [GoogleChrome/chrome-extensions-samples `sample.tabcapture-recorder`](https://github.com/GoogleChrome/chrome-extensions-samples/tree/main/functional-samples/sample.tabcapture-recorder) — canonical offscreen + tabCapture flow.
- [chrome.tabCapture reference](https://developer.chrome.com/docs/extensions/reference/api/tabCapture) — usage restrictions on stream ids.
- [muaz-khan/RecordRTC](https://github.com/muaz-khan/RecordRTC) — MediaRecorder edge cases across browsers.
- [yusitnikov/fix-webm-duration](https://github.com/yusitnikov/fix-webm-duration) — the classic whole-file fix; `webmDuration.ts` does the same with an in-place slot instead.
- [Matroska element spec](https://www.matroska.org/technical/elements.html) — EBML ids for Info, Duration, SeekHead.
- [MediaStreamTrackProcessor](https://developer.chrome.com/docs/capabilities/web-apis/mediastreamtrack-insertable-media-processing) — reading VideoFrames off a track.
