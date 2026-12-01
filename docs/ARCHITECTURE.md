# FlowGuard architecture

The active application is a Windows PyQt6 desktop companion. The schemas in `app/core` remain unchanged.

## Data path

```text
Foreground metadata (1 s polling, 1.5 s debounce)
    -> exact self-window exclusion + primary-monitor / identity checks
    -> primary-screen JPEG in memory
    -> one background classifier + one latest queued snapshot
    -> strict three-state response validation
    -> generation check + evidence anchor + atomic history append
    -> Qt signal -> state / timeline / optional cooldown notification
```

Demo uses synthetic metadata and explicitly labelled keyword rules. It never starts the monitor or captures a screen. Live mode requires configuration and explicit screenshot consent; it never silently falls back to demo predictions.

## Public contracts

The stable `ContextSnapshot`, `ClassificationResult`, `HistoryEvent` and `ResumeAnchor` fields live in `app/core/models.py`.

```python
ContextProvider.capture(task: str) -> ContextSnapshot
ActivityClassifier.classify(context: ContextSnapshot) -> ClassificationResult
ResumeAnchorGenerator.generate(task: str, history: list[HistoryEvent]) -> ResumeAnchor
LLMClient.analyze(image: bytes, prompt: str, context: dict | None = None) -> dict
```

`process_snapshot(..., generation=...)` optionally binds work to a controller generation. Start, pause, resume and stop invalidate older work. Classification runs outside the lifecycle lock; validation, anchor generation and history append run inside it. A paused or replaced generation cannot append a late result. Qt independently guards queued signals with a UI generation. Workers are daemons; network requests have bounded timeouts. Pause does not join a network thread.

## Responsibility map

| Module | Responsibility |
|---|---|
| `app/context` | Win32 foreground identity, debounce, retry rearming, self exclusion, primary-monitor checks |
| `app/capture` | In-memory JPEG only |
| `app/ai` | API request / redaction / response validation, history-derived recovery cues |
| `app/controller` | Session lifecycle, generation guards, orchestration |
| `app/storage` | Atomic local JSON, correction audit, export |
| `app/notifications.py` | Live high-confidence distraction only, 60 s cooldown |
| `app/ui` | Layout, settings consent, background dispatch, user feedback |
| `scripts/verify.py` | Repeatable regression, baseline, rendering and optional desktop smoke test |

## Persistence

Each session has `session.json`, `history.json`, `corrections.json`. Writes use a unique temporary file, fsync and atomic replacement under a store lock. This prevents a failed write from replacing valid history with a partial JSON file; it is not a multi-file database transaction. A failed initialization may leave an unselected incomplete folder for diagnosis.

Original model judgments remain in history. Effective history overlays the correction audit for rendering and anchor generation. Exports retain both versions, mode, provider/model, active session seconds and analysis counters. API keys and images are never serialized. Export cannot overwrite files under the session root.

Current records remain exportable after ending a session. Previous on-disk sessions are retained but are not automatically reopened after restarting the application. No retention deletion or cloud sync runs in the background.

## Failure semantics

Invalid model output / timeout / provider error is unavailable, not distraction. The UI shows the error and retries at most twice after 15 s, then permits manual retry or a new context. Failed capture rearms the context detector. Classification failures do not append events. Filesystem failures are surfaced and original records retained where atomic replacement permits.

Screenshot identity and primary-monitor checks run around capture. They narrow switching races but cannot provide an atomic OS-wide screenshot transaction. Same application/title content changes remain outside the trigger model. All displays have not been independently field-tested.
