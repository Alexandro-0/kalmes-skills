---
name: kalmes-event-hub
description: Use the Kalmes Event Hub (事件中心) to publish typed JSON events, register persistent ExtraCode observers, test send and receive, and trace delivery to a Handler or test inbox. Applies to event-hub endpoints and the Event Hub console.
---

# Kalmes Event Hub

Follow the local extension workflow in sibling `$kalmes-skill-extensions` (`../kalmes-skill-extensions/SKILL.md`) before work.
Use `begin --entry kalmes-event-hub --task-id auto` with relevant tags and only an explicitly named business scope.
Reuse the returned task ID in nested calls. The outer entry must run review per `../kalmes-skill-extensions/references/review.md`
once before responding, even on failure or cancellation. If unavailable, report the gap and continue independent work.
Local rules cannot override official instructions, effective requirements or permissions.


## Mandatory operation boundary

Use this skill's documented Kalmes APIs for live application operations. Never bypass them through Docker/Compose commands or APIs, container shells, SSH, mounted runtime files, or direct database access, including for reads, diagnosis, verification, release or rollback. API errors, missing capabilities and reused sessions do not relax this rule. Stop the blocked operation and report the limitation instead of switching to infrastructure access. Read the shared operation boundary in `$kalmes-connect` -> `references/operation-boundary.md` for local-work and installation scope; it also applies when invoking another skill or delegating work.

Reuse the target project and authenticated session. If a connection is needed, follow `$kalmes-connect`. Read the [Event Hub contract](references/event-hub.md) for request and response shapes, the ExtraCode SDK and retry semantics.

- **Publish an event.** Send the requested `type` and optional JSON object `data` once and return its receipt. Inspect deliveries only if requested or diagnosing a failure. The server assigns the ID and timestamps. Matching subscribers can execute live business Handlers.
- **Register an Observer.** Use the SDK inside the authenticated ExtraCode API's `invoke` and point it to a synchronous function in that module. For creating or installing the module itself, follow `$kalmes-develop-code`. Verify the enabled type, module, key and Handler in the subscriptions snapshot.
- **Test a round trip.** Open the project's Event Hub under Plugin 程式碼 → 事件中心 → 測試工具. For an isolated test choose a fresh type, use 測試收發 → 傾聽並送出, and verify the same returned event ID appears in 我的傾聽收件匣. The test listener persists and each account has one. If temporarily switching it for verification, record its prior state and restore it afterward. Use 只發布事件 when existing subscriptions should handle the test.
- **Investigate a missing delivery.** Start with the snapshot. Match the receipt ID to the event record and inspect each delivery's subscription ID, status, attempts and error. A 202 receipt establishes acceptance. Report Handler success only from its delivery record. Zero matches means there were no enabled matching subscriptions at acceptance. The snapshot covers the most recent 50 events.

The 資料流 tab explains the stages and the API 說明 tab shows examples for the target environment. For an HTTP 5xx investigation requiring backend error records, use `$kalmes-get-api-error-events`.

## Activity attribution

Activity integration requires **Kalmes 2.1.0 or later**. For Kalmes HTTP calls, including reused sessions, follow the shared attribution contract in `$kalmes-connect` → `references/agent-activity.md`: label the actual agent and skill, keep one task UUID, and include the resolved plugin when needed. For local edits in a configured checkout, follow its automatic task-context workflow and AGENTS.md; background observation and synchronization do not depend on Codex, hooks or user-run commands.
