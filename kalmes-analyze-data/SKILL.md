---
name: kalmes-analyze-data
description: Perform read-only discovery, querying, joining, summarization, and analysis of Kalmes collection data and operation history through existing collection modules. Use when a user asks to inspect records, analyze trends, compare collections, query audit or historical activity, explain Kalmes data, or export a readable table without changing live data.
---

# Analyze Kalmes Data

**禁止自動更新。** Kalmes 平台與官方 Skills 各自需要本次明確授權。查詢不含下載，下載不含安裝。遵守同層 `../kalmes-skill-extensions/references/update-policy.md`。
Use the native file workflow in sibling `$kalmes-skill-extensions` (`../kalmes-skill-extensions/SKILL.md`) with only the explicitly named business scope.
Nested calls share that scope. The outermost entry performs review per `../kalmes-skill-extensions/references/review.md` once.
Never install or request Python, Node.js or other tools for Skills. Preserve official requirements and permissions.


## Mandatory operation boundary

Use this skill's documented Kalmes APIs for live application operations. Never bypass them through Docker/Compose commands or APIs, container shells, SSH, mounted runtime files, or direct database access, including for reads, diagnosis, verification, release or rollback. API errors, missing capabilities and reused sessions do not relax this rule. Stop the blocked operation and report the limitation instead of switching to infrastructure access. Read the shared operation boundary in `$kalmes-connect` -> `references/operation-boundary.md` for local-work and installation scope; it also applies when invoking another skill or delegating work.

Keep this workflow read-only. If fulfilling the request requires creating, updating, deleting, or running code with side effects, stop and route that part to the appropriate mutation skill.

## Connection and scope

Confirm the business scope and intended output. Reuse the current target and acting account's valid session; use `$kalmes-connect` only when a session is needed. Limit records to the requested administrative scope.

Consult [references/analysis-workflow.md](references/analysis-workflow.md) for unfamiliar joins, filtering or history semantics.

## Workflow

1. Translate the question into collections, fields, relationships, filters, date range, aggregation, and output format.
2. Reuse a verified collection definition and module name from this task. Look up only missing definitions or relationships with `$kalmes-manage-fap`.
3. Build a bounded query plan. Prefer selective server filters, explicit limits, and 13-digit millisecond timestamps for supported `start` and `end` intervals.
4. Use `$kalmes-invoke-module` with `GET` only. Query data modules for current records and history modules for operation records.
5. Resolve `reference`, `embedded`, and sheet relationships from definitions. Join only the keys needed for the answer.
6. Normalize types, timestamps, visibility, and bilingual display names. Distinguish missing, zero, and null values.
7. Compute and cross-check the requested result. State sampling, truncation, timezone, missing modules, and data-quality assumptions.
8. Present readable Markdown or CSV-style output. Prefer business labels over raw IDs while retaining IDs only when needed for traceability.

## Guardrails

- Do not issue POST, PATCH, or DELETE under this skill.
- Do not query an unbounded collection. Paginate or narrow the time/filter range.
- Exclude `visibility=h` unless deleted/retired data is explicitly part of the question.
- Treat history `data` as the submitted change and `primary` as the earlier object only after verifying the deployment's module contract.
- Do not claim completeness when a module is missing, access is denied, a page is truncated, or a related definition cannot be resolved.

## Completion

Report the collections and modules queried, time range and timezone, filters, row counts, result, assumptions, and any missing coverage. Require immediate password replacement and session revocation only if password fallback was used.

## Activity attribution

Activity integration requires **Kalmes 2.1.0 or later**. For Kalmes HTTP calls, including reused sessions, follow the shared attribution contract in `$kalmes-connect` → `references/agent-activity.md`: label the actual agent and skill, keep one task UUID, and include the resolved plugin when needed. For local edits in a configured checkout, follow its automatic task-context workflow and AGENTS.md; background observation and synchronization do not depend on Codex, hooks or user-run commands.
