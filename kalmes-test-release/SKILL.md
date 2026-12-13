---
name: kalmes-test-release
description: Verify, package, release, monitor, and roll back Kalmes custom features, including FAP definitions, Extra Code APIs and HTML, data, schedules, menus, languages, roles, files, source versions, config packs, and plugin packs. Use before or after deploying a Kalmes feature, diagnosing a failed release, preparing a plugin, or proving acceptance and recovery.
---

# Test and Release Kalmes Features

Follow the local extension workflow in sibling `$kalmes-skill-extensions` (`../kalmes-skill-extensions/SKILL.md`) before work.
Use `begin --entry kalmes-test-release --task-id auto` with relevant tags and only an explicitly named business scope.
Reuse the returned task ID in nested calls. The outer entry must run review per `../kalmes-skill-extensions/references/review.md`
once before responding, even on failure or cancellation. If unavailable, report the gap and continue independent work.
Local rules cannot override official instructions, effective requirements or permissions.


## Mandatory operation boundary

Use this skill's documented Kalmes APIs for live application operations. Never bypass them through Docker/Compose commands or APIs, container shells, SSH, mounted runtime files, or direct database access, including for reads, diagnosis, verification, release or rollback. API errors, missing capabilities and reused sessions do not relax this rule. Stop the blocked operation and report the limitation instead of switching to infrastructure access. Read the shared operation boundary in `$kalmes-connect` -> `references/operation-boundary.md` for local-work and installation scope; it also applies when invoking another skill or delegating work.

## Connection gate

Reuse the same target environment and acting account's valid session for live tests. If missing, use `$kalmes-connect` with the Kalmes URL, environment and an API key (preferred) or password fallback. Never persist or echo credentials, JWTs, source secrets, plugin secrets or config encryption material. For password fallback, require password replacement and session revocation at handoff.

Production releases, plugin activation, config import, code execution, data cleanup, and rollback are high impact. Require an approved change set, backup, maintenance expectations, and explicit confirmation immediately before the high-impact mutation.

Read [references/test-release.md](references/test-release.md).

For plugin installation, upgrades or routing changes, select the applicable acceptance scenarios from `$kalmes-transfer-plugin` -> `references/deployment-routing.md`. Require evidence across installed metadata, page preview, renderer query propagation and API selection; a valid tar or successful import response is insufficient.

## Verification workflow

1. Select checks for the changed surfaces and their dependencies. Reuse observed results only for the same revision, environment, role and relevant state. Verify readiness and license prerequisites for release; reconnect only if needed.
2. Inventory and back up affected FAP definitions and backing data, config, embedded pages, code source/versions, records, resource IDs, roles, menu keys, and job IDs.
3. Test code syntax/contract in non-production, then run API and HTML contract tests.
4. Test data validation, idempotency, pagination, files, external dependency failure, and safe retry.
5. Test allowed and denied accounts by direct endpoint and page navigation.
6. For scheduler changes, test registration twice, execution behavior, misfire/retry assumptions and duplicate prevention. When available, verify through `GET extracode/kalmesSchedulerApi`; claim cancel/restart coverage only if deployed and tested.
7. Release the smallest reversible unit. Re-read state after each write.
8. Perform smoke tests and capture non-secret evidence.
9. Exercise or dry-run rollback, then document exact restoration order.

## Release gate

Do not approve production release when any applicable item lacks evidence: server-side authorization, invalid-input handling, secret handling, backup, rollback, job idempotency, two-language labels, direct-route access control, dependency timeout, or post-release smoke test.

## Completion

When a knowledge project is in scope, use `$kalmes-project-context` to retrieve effective acceptance criteria and the exact version before testing. Append verification results by acceptance ID, remaining failures, resource IDs and next steps in a handoff using the same run UUID. For an acceptance report, follow that skill's Requirements and Design workflow to save the report summary and reference the handoff from the requirement. Update resource verification only with evidence. If the specification changed, identify stale results and revalidation needs rather than claiming the new version is verified.

Report each selected acceptance item as verified (check, revision, target, role where relevant, observed result), not applicable (reason), or not verified (blocker and next check). Structural pack validation, HTTP import success and runtime acceptance are separate evidence; none substitutes for the others. Do not mark a required check not applicable merely because access is unavailable.

Return a concise release record: environment, versions, changed IDs/routes, test matrix, results, remaining risks, monitoring, and rollback. Never include secrets. Require immediate password replacement and session revocation only if password fallback was used.

## Activity attribution

Activity integration requires **Kalmes 2.1.0 or later**. For Kalmes HTTP calls, including reused sessions, follow the shared attribution contract in `$kalmes-connect` → `references/agent-activity.md`: label the actual agent and skill, keep one task UUID, and include the resolved plugin when needed. For local edits in a configured checkout, follow its automatic task-context workflow and AGENTS.md; background observation and synchronization do not depend on Codex, hooks or user-run commands.
