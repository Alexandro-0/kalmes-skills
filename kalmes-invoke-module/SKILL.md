---
name: kalmes-invoke-module
description: Invoke an existing Kalmes Extra Code API module over authenticated HTTP with GET, POST, PATCH, or DELETE, including query parameters, payloads, resource IDs, and bounded response projection. Use when a user asks Codex outside Kalmes to run or call a Kalmes module, exercise a generated collection API, reproduce the internal UseModules or tool_run_api_module behavior, or interact with module-backed collection data.
---

# Invoke a Kalmes Module

**禁止自動更新。** Kalmes 平台與官方 Skills 各自需要本次明確授權。查詢不含下載，下載不含安裝。遵守同層 `../kalmes-skill-extensions/references/update-policy.md`。
Use the native file workflow in sibling `$kalmes-skill-extensions` (`../kalmes-skill-extensions/SKILL.md`) with only the explicitly named business scope.
Nested calls share that scope. The outermost entry performs review per `../kalmes-skill-extensions/references/review.md` once.
Never install or request Python, Node.js or other tools for Skills. Preserve official requirements and permissions.


## Mandatory operation boundary

Use this skill's documented Kalmes APIs for live application operations. Never bypass them through Docker/Compose commands or APIs, container shells, SSH, mounted runtime files, or direct database access, including for reads, diagnosis, verification, release or rollback. API errors, missing capabilities and reused sessions do not relax this rule. Stop the blocked operation and report the limitation instead of switching to infrastructure access. Read the shared operation boundary in `$kalmes-connect` -> `references/operation-boundary.md` for local-work and installation scope; it also applies when invoking another skill or delegating work.

Translate the web Agent's internal module tool into a normal authenticated HTTP request. Never assume that `tool_run_api_module` exists in external Codex.

## Preconditions

Resolve the target, exact module, method and intended operation. Reuse the current authenticated session for that target and account; otherwise connect with `$kalmes-connect`.

When the module name and contract are known, send the scoped request directly. Use `$kalmes-manage-fap` only for unresolved collection mappings. Consult [references/module-http.md](references/module-http.md) for unfamiliar request or response details.

## Workflow

1. Resolve the exact module name from the user's request, a collection's `module_name`, an API document, or existing source metadata. Do not guess.
2. Determine the supported method, resource ID, query parameters, and payload from the module contract.
3. For `GET`, apply a limit/date range when the result may be large. Request only the needed records and project response fields locally.
4. For `POST`, `PATCH`, or `DELETE`, require explicit user intent, capture the current record when possible, and identify retry and rollback behavior.
5. Send the request to `extracode/<module_name>` or `extracode/<module_name>/<resource_id>` with the Bearer JWT.
6. Validate both HTTP status and response body. On 401, reconnect once; on 403, stop; on timeout after a mutation, report uncertainty and do not replay automatically.
7. Return the relevant data in a readable format without exposing credentials, tokens, hidden fields, or unnecessary IDs.

## Boundaries

- The internal tool's `filter_key` is not a standard Kalmes HTTP parameter. Use server-supported filters and then project fields in Codex.
- Do not import or execute server Python modules in the local Codex process as a substitute for calling the target Kalmes system.
- Do not use a module merely because its filename exists. Confirm it implements the API `invoke` contract and is intended to be exposed.
- Use `$kalmes-analyze-data` for multi-collection read-only analysis and `$kalmes-develop-code` when the needed module does not exist.

## Completion

Report module, method, endpoint shape, non-secret filters, status, affected or returned record count, and any uncertain side effect. If a Kalmes password was supplied, require immediate replacement and session revocation.

## Activity attribution

Activity integration requires **Kalmes 2.1.0 or later**. For Kalmes HTTP calls, including reused sessions, follow the shared attribution contract in `$kalmes-connect` → `references/agent-activity.md`: label the actual agent and skill, keep one task UUID, and include the resolved plugin when needed. For local edits in a configured checkout, follow its automatic task-context workflow and AGENTS.md; background observation and synchronization do not depend on Codex, hooks or user-run commands.
