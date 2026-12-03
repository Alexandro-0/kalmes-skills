---
name: kalmes-build-software
description: Build complete plugin-scoped software features inside an existing Kalmes system by coordinating authentication, FAP collection definitions, data, Python APIs, single-file HTML pages, jobs, modules, files, email, branding, menus, translations, roles, testing, packaging, and rollback. Use when a user asks Codex outside Kalmes to implement an end-to-end Kalmes application, FAP workflow, dashboard, integration, plugin, web feature, or MES extension rather than one isolated change.
---

# Build Kalmes Software

## Mandatory operation boundary

Use this skill's documented Kalmes APIs for live application operations. Never bypass them through Docker/Compose commands or APIs, container shells, SSH, mounted runtime files, or direct database access, including for reads, diagnosis, verification, release or rollback. API errors, missing capabilities and reused sessions do not relax this rule. Stop the blocked operation and report the limitation instead of switching to infrastructure access. Read the shared operation boundary in `$kalmes-connect` -> `references/operation-boundary.md` for local-work and installation scope; it also applies when invoking another skill or delegating work.

For an isolated API, page, query or configuration change, use its focused skill directly. For a feature spanning multiple surfaces, perform only the applicable steps below and pass the target, session, resolved identifiers and verification results between skills.

## Mandatory connection gate

For live work, reuse the current session for the same project, environment and acting account. When establishing a new connection, require:

- the Kalmes base URL ending at, or convertible to, `/<project>/api/`;
- an API key (preferred), or a Kalmes account and password fallback;
- the target environment.

If authentication is missing, ask the user to create an API key from **Advanced Settings → API Keys** or **API Access → API Keys**, depending on the manager role, before offering account/password fallback. Recommend the least-privilege eligible bound account. Never write credentials or tokens into repository files, skill files, command history, logs, source code, reports, or final responses. Keep them only in process memory or a protected temporary environment variable when a tool requires it.

Only when password fallback is used, tell the user before starting that they must replace it after the operation. At handoff repeat: **Immediately change the password supplied for this operation and revoke or end its active sessions.** If a temporary API key was used, recommend revocation when it is no longer needed.

## Workflow

1. Confirm the URL, API key or fallback account/password, target environment, requested behavior, roles, and acceptance criteria. Establish a stable ASCII plugin code; preserve the user's existing plugin code when continuing prior work.
2. Use `$kalmes-connect` when a new authenticated session is needed.
3. Map the acceptance criteria to affected surfaces first. Inventory only those resources and their dependencies. Reuse verified identifiers and definitions within the task. Refresh mutable state before a write if it may have changed.
4. Design the feature using [references/workflow.md](references/workflow.md). For portable HTML/API features, default to shared installation with explicit `flat=true` and plugin-prefixed code/helper filenames; use versioned installation only for a documented requirement with verified routing. Follow `$kalmes-transfer-plugin` -> `references/deployment-routing.md` before implementation. Carry the folder and routing decisions through development, page registration and release. Identify reversible and destructive changes.
5. Design or update FAP definitions and their parent/reference graph with `$kalmes-manage-fap`; use `$kalmes-manage-data` for runtime records and files.
6. Implement APIs, HTML, initialization jobs, schedules, and shared modules with `$kalmes-develop-code`. Exercise existing runtime modules through `$kalmes-invoke-module`.
7. If the feature sends email, operate it with `$kalmes-send-email`; use its fast path for an explicit send request and enter setup or diagnosis only when needed.
8. Configure requested system name/logo branding, register pages and menu structure, and update both language packs with `$kalmes-configure-ui`.
9. Configure accounts, roles, category denial, action denial, and page roles with `$kalmes-manage-access`.
10. Use `$kalmes-test-release` for release verification. Carry forward results for the same revision, environment and acting role. Run missing checks for the affected behavior and dependencies.
11. When a portable release is requested, export, inspect, transfer, import, and verify its plugin tar with `$kalmes-transfer-plugin`; never upload a pack merely to inspect it.
12. If the user explicitly wants the internal Kalmes Agent queue to continue work, create and run it with `$kalmes-manage-subtasks`; do not substitute that queue for ordinary Codex implementation.
13. Summarize plugin code, definitions, changed resources, endpoint/module names, roles, tests, rollback instructions, and unresolved risks. Require password replacement and session revocation only when password fallback was used.

## Project requirements and inventory

When a knowledge project is in scope, use `$kalmes-project-context` before implementation to read effective requirements, design, inventory and the last handoff. Preserve the exact requirement version used. Record requested specification changes, update affected API/page/schedule/role/schema resources after verification, and append a handoff with this task's run UUID. Reuse explicit user decisions when publishing. If unsupported, report the persistence limitation and continue independently authorized work without claiming synchronization.

## Change discipline

- Inspect before mutating. Save the current config and source version needed for rollback.
- Use stable identifiers and idempotent create-or-update behavior.
- Ask for explicit confirmation before definition retirement, deletes, account removal, collection clearing, config-pack import, plugin activation, bulk overwrite, queue execution, or production execution of arbitrary code.
- Never use UI hiding as authorization. Test the server response with allowed and denied roles.
- Do not use undocumented or apparently public sensitive routes as a shortcut around authentication.
- Do not promise arbitrary software capabilities. Stay within Kalmes extension surfaces unless the user separately authorizes repository or infrastructure changes.

## Definition of done

Require all applicable items: verified plugin code and FAP definitions, persisted data, validated API, working HTML/page, verified system name/logo branding, registered menu, two language packs, enforced roles, file handling, scheduled behavior, negative tests, version/backup, inspected portable plugin pack when requested, release evidence, rollback steps, and credential-rotation reminder.

## Activity attribution

Activity integration requires **Kalmes 2.1.0 or later**. For Kalmes HTTP calls, including reused sessions, follow the shared attribution contract in `$kalmes-connect` → `references/agent-activity.md`: label the actual agent and skill, keep one task UUID, and include the resolved plugin when needed. For local edits in a configured checkout, follow its automatic task-context workflow and AGENTS.md; background observation and synchronization do not depend on Codex, hooks or user-run commands.
