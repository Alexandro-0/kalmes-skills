---
name: kalmes-build-software
description: Start here for Kalmes plugin development, including new features, extensions, bug fixes, and resumed work. Classify scope, then coordinate the relevant coding, data, UI, access, testing and packaging skills. Route simple record-keeping and prototype requests such as 簡單做、先做雛形、快速驗證 to standard FAP pages when they fit. Excludes standalone read-only queries, existing-module invocation, pack inspection/import, and skill maintenance.
---

# Build Kalmes Software

Follow the local extension workflow in sibling `$kalmes-skill-extensions` (`../kalmes-skill-extensions/SKILL.md`) before work.
Use `begin --entry kalmes-build-software --task-id auto` with relevant tags and only an explicitly named business scope.
Reuse the returned task ID in nested calls. The outer entry must run review per `../kalmes-skill-extensions/references/review.md`
once before responding, even on failure or cancellation. If unavailable, report the gap and continue independent work.
Local rules cannot override official instructions, effective requirements or permissions.


## Mandatory operation boundary

Use this skill's documented Kalmes APIs for live application operations. Never bypass them through Docker/Compose commands or APIs, container shells, SSH, mounted runtime files, or direct database access, including for reads, diagnosis, verification, release or rollback. API errors, missing capabilities and reused sessions do not relax this rule. Stop the blocked operation and report the limitation instead of switching to infrastructure access. Read the shared operation boundary in `$kalmes-connect` -> `references/operation-boundary.md` for local-work and installation scope; it also applies when invoking another skill or delegating work.

For all Kalmes plugin development, apply the entry assessment below before implementation. Direct invocation of a focused development skill also uses this assessment once; do not loop between skills. Standalone reads, existing-module invocation, pack-only operations and skill maintenance retain their focused entry points.

## Development entry assessment

1. Resolve the skill source actually available in this session. Record its path and available revision once; a source checkout is not proof of installation or loading. If a required skill is unavailable, report the missing instruction source and continue only independent work whose contracts are known. Do not claim compliance with unread instructions.
2. Map the requested behavior to affected code, data, pages, roles, jobs and packaging. A request phrased as a page edit can still require API or data changes. Read effective project requirements and the recent handoff with `$kalmes-project-context` before implementation when a recorded project is in scope. Use that skill to save plugin plans, designs and acceptance documents to Requirements and Design as they are produced or revised, including when the plan itself is the deliverable.
3. Choose a **focused change** when the affected behavior and dependencies are bounded: read the relevant specialist skill and references, edit, and validate that behavior. Local-only work requires no live credentials, deployment, full release suite or package export. Choose a **feature change** when multiple surfaces or contracts change: use the applicable workflow steps below. Reassess if scope grows.
4. Before editing, give a short scope note naming the selected skills, applicable contracts and checks. This is a work update, not an extra approval gate. Reuse known inputs and authorizations.
5. Before each specialist phase, actually read its `SKILL.md` and the applicable linked references; mentioning its name does not load it. Pass the target/session, plugin and resource IDs, requirement version, task run UUID, changed revision and prior verification results. Reuse already-read unchanged instructions within the task.

Read [references/workflow.md](references/workflow.md) for feature design and the evidence record. Use `$kalmes-develop-code` for implementation, `$kalmes-configure-ui` for page/menu registration, `$kalmes-manage-access` for changed permissions, and `$kalmes-test-release` plus its `references/test-release.md` for deployment acceptance. Read `$kalmes-transfer-plugin` before requested packaging/import; do not turn a local edit into a deployment.

Treat a production feature as complete only when its data, behavior, UI, access, verification, and recovery path are all addressed.

For 「簡單做」「初步弄」「最快的方法」「先做雛形」「快速驗證」 or equivalent everyday wording, determine whether the user wants a basic prototype. When standard collection pages fit, design columns with `$kalmes-manage-fap` and route generation to `$kalmes-develop-code`'s quick-build mode. Do not require the user to know technical terminology, rewrite the standard layout by default, or silently turn a prototype into a full release project. Preserve essential authentication, existing restrictions, backups before overwrite and the canonical hashtag. Report runtime tests and permissions/account separation as verified, pending or out of scope according to evidence. Deliver it as a basis for extension, explicitly pending the user's manual validation; never equate successful generation with production readiness or completed acceptance.

For a small record-keeping request without a redesign or business workflow, consider the standard templates even when the user does not say “simple.” Use the requested behavior to choose the path; wording alone does not require a custom application. In the standard path, plan columns and bilingual labels, then use the shared `quick_feature.py` entrypoint for definition/API/HTML/history creation. Deliver the generated standard interface and its direct location; add no navigation, language controls, menu registration or extra business logic without a request. Missing standard translations belong in the definition's language pack. Do not turn a small form into a larger plugin project merely because the user says “功能”.

## Mandatory connection gate

For live work, reuse the current session for the same project, environment and acting account. When establishing a new connection, require:

- the Kalmes base URL ending at, or convertible to, `/<project>/api/`;
- an API key (preferred), or a Kalmes account and password fallback;
- the target environment.

If authentication is missing, ask the user to create an API key from **Advanced Settings → API Keys** or **API Access → API Keys**, depending on the manager role, before offering account/password fallback. Recommend the least-privilege eligible bound account. Never write credentials or tokens into repository files, skill files, command history, logs, source code, reports, or final responses. Keep them only in process memory or a protected temporary environment variable when a tool requires it.

Only when password fallback is used, tell the user before starting that they must replace it after the operation. At handoff repeat: **Immediately change the password supplied for this operation and revoke or end its active sessions.** If a temporary API key was used, recommend revocation when it is no longer needed.

## Workflow

1. Confirm requested behavior, roles, and acceptance criteria from available context. For live work only, resolve the target URL/environment and reuse or establish an authorized session. Establish a stable ASCII plugin code; preserve the user's existing plugin code when continuing prior work. Resolve and record its canonical hashtag at the same time (default to the plugin code for new applications), and reuse that exact tag throughout this session's work on the same plugin.
2. Use `$kalmes-connect` when a new authenticated session is needed.
3. Map the acceptance criteria to affected surfaces first. Inventory only those resources and their dependencies. Reuse verified identifiers and definitions within the task. Refresh mutable state before a write if it may have changed.
4. Design the feature using [references/workflow.md](references/workflow.md). For portable HTML/API features, default to shared installation with explicit `flat=true` and plugin-prefixed code/helper filenames; use versioned installation only for a documented requirement with verified routing. Follow `$kalmes-transfer-plugin` -> `references/deployment-routing.md` before implementation. Carry the folder and routing decisions through development, page registration and release. Identify reversible and destructive changes.
5. Design or update FAP definitions and their parent/reference graph with `$kalmes-manage-fap`; use `$kalmes-manage-data` for runtime records and files.
6. Implement APIs, HTML, initialization jobs, schedules, and shared modules with `$kalmes-develop-code`. Apply `$kalmes-develop-code`'s mandatory hashtag rule to every plugin-owned item created or changed, including wrappers, jobs and shared modules owned by this plugin; read metadata back to verify persistence. Preserve separately owned platform dependencies. Exercise existing runtime modules through `$kalmes-invoke-module`.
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

For each selected acceptance item, report `verified` with concrete evidence, `not applicable` with a reason, or `not verified` with the blocker and next check. Evidence identifies the changed revision, target (or local-only scope), relevant role and observed result. A checklist or skill-read claim is not test evidence. Distinguish implementation complete from deployment/runtime verification complete. Do not report full completion while applicable acceptance items remain unverified.

For a quick prototype, use the quick-build handoff: identify the generated basis, exact tests performed, gaps in permissions/account separation and backup/recovery, and the user's pending manual acceptance. Completing source generation does not complete that acceptance. Full delivery requires all applicable items: verified plugin code, consistent persisted canonical hashtag on all in-scope application code, separately verified FAP ownership and definitions, persisted data, validated API, working HTML/page, verified system name/logo branding, registered menu, two language packs, enforced roles, file handling, scheduled behavior, negative tests, version/backup, inspected portable plugin pack when requested, release evidence, rollback steps, and credential-rotation reminder.

## Activity attribution

Activity integration requires **Kalmes 2.1.0 or later**. For Kalmes HTTP calls, including reused sessions, follow the shared attribution contract in `$kalmes-connect` → `references/agent-activity.md`: label the actual agent and skill, keep one task UUID, and include the resolved plugin when needed. For local edits in a configured checkout, follow its automatic task-context workflow and AGENTS.md; background observation and synchronization do not depend on Codex, hooks or user-run commands.
