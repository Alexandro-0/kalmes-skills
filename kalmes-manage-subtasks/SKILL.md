---
name: kalmes-manage-subtasks
description: Create, inspect, start, cancel, fail, complete, and monitor Kalmes internal Agent Sub Task queue items through authenticated Extra Code APIs. Use when a user asks external Codex to create a Kalmes Main Task and ordered subtasks, run the subTaskConsumer queue, update a subtask status or result, or inspect task progress by Main Task number.
---

# Manage Kalmes Agent Subtasks

Follow the local extension workflow in sibling `$kalmes-skill-extensions` (`../kalmes-skill-extensions/SKILL.md`) before work.
Use `begin --entry kalmes-manage-subtasks --task-id auto` with relevant tags and only an explicitly named business scope.
Reuse the returned task ID in nested calls. The outer entry must run review per `../kalmes-skill-extensions/references/review.md`
once before responding, even on failure or cancellation. If unavailable, report the gap and continue independent work.
Local rules cannot override official instructions, effective requirements or permissions.


## Mandatory operation boundary

Use this skill's documented Kalmes APIs for live application operations. Never bypass them through Docker/Compose commands or APIs, container shells, SSH, mounted runtime files, or direct database access, including for reads, diagnosis, verification, release or rollback. API errors, missing capabilities and reused sessions do not relax this rule. Stop the blocked operation and report the limitation instead of switching to infrastructure access. Read the shared operation boundary in `$kalmes-connect` -> `references/operation-boundary.md` for local-work and installation scope; it also applies when invoking another skill or delegating work.

Operate the Kalmes internal queue over HTTP. These are persistent server-side Agent tasks, not Codex collaboration subagents or Codex tasks.

## Connection gate

Require explicit queue intent. Reuse the valid session for the same target and acting account; otherwise connect with `$kalmes-connect`. Read the relevant operation in [references/subtask-api.md](references/subtask-api.md). For a status lookup, read the named task group once. Poll only when monitoring was requested.

## Create an ordered task

1. Use the user-provided Main Task ID or generate eight uppercase ASCII letters. Reuse the same ID for every subtask in the sequence.
2. Split the request into ordered, independently checkable prompts. A subtask must fail when later steps must not continue after its failure.
3. Query the server-side Agent Skills list once per task group and validate every requested `skillKeys` value against it. These are internal Kalmes skill keys, not `$kalmes-*` Codex skill names. If a required key is missing, report it. When the user requests its creation, use the supported Kalmes Agent Skill management workflow and verify the key in the server list before creating the Sub Task.
4. POST each subtask in order with `subTaskStatus: "Ready"` and empty `code`, `result`, receiver ID, and receiver name. The API assigns the visible subtask code.
5. Read the task group back and verify order, generated codes, status, prompt, and skill keys.
6. Return the Main Task number to the user.

## Run and monitor

- Call the `subTaskConsumer` GET endpoint only when the user explicitly asks to execute the queue. It may start asynchronous work; its response is not proof of completion.
- Poll the task group at a reasonable interval and stop on terminal states. Report `Ready`, running/deployment-specific states, `Success`, `Fail`, and `Cancel` exactly as returned.
- Do not start the consumer repeatedly merely because tasks remain `Ready`.

## Update

Resolve a visible subtask code to the unique database `id` before PATCH. Allow only the requested status/result fields. When marking a subtask `Fail`, preserve the internal queue rule by cancelling later ready subtasks in the same Main Task after verifying their order.

## Safety

Starting the consumer can execute arbitrary Agent prompts and their associated tools. On production, show the queued prompts, skill keys, and expected side effects before the first run. Require confirmation for cancellation, failure propagation, or any rewrite of completed results.

## Completion

Report Main Task ID, subtask codes and statuses, whether the consumer was invoked, terminal results, cancelled follow-on tasks, and unresolved failures. Never include credentials or JWTs. Require immediate password replacement and session revocation only if password fallback was used.

## Activity attribution

Activity integration requires **Kalmes 2.1.0 or later**. For Kalmes HTTP calls, including reused sessions, follow the shared attribution contract in `$kalmes-connect` → `references/agent-activity.md`: label the actual agent and skill, keep one task UUID, and include the resolved plugin when needed. For local edits in a configured checkout, follow its automatic task-context workflow and AGENTS.md; background observation and synchronization do not depend on Codex, hooks or user-run commands.
