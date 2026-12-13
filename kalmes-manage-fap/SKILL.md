---
name: kalmes-manage-fap
description: Inspect, design, create, update, and retire Kalmes FAP collection definitions, including plugin ownership, bilingual fields, role permissions, references, embedded values, and master-detail sheet relationships. Use when a user mentions FAP, Collection definitions, dataManagement_config, collection columns, collectionName, plugin schemas, sheet or redirect relationships, or asks to change the data structure behind a Kalmes feature.
---

# Manage Kalmes FAP Collections

Follow the local extension workflow in sibling `$kalmes-skill-extensions` (`../kalmes-skill-extensions/SKILL.md`) before work.
Use `begin --entry kalmes-manage-fap --task-id auto` with relevant tags and only an explicitly named business scope.
Reuse the returned task ID in nested calls. The outer entry must run review per `../kalmes-skill-extensions/references/review.md`
once before responding, even on failure or cancellation. If unavailable, report the gap and continue independent work.
Local rules cannot override official instructions, effective requirements or permissions.


## Mandatory operation boundary

Use this skill's documented Kalmes APIs for live application operations. Never bypass them through Docker/Compose commands or APIs, container shells, SSH, mounted runtime files, or direct database access, including for reads, diagnosis, verification, release or rollback. API errors, missing capabilities and reused sessions do not relax this rule. Stop the blocked operation and report the limitation instead of switching to infrastructure access. Read the shared operation boundary in `$kalmes-connect` -> `references/operation-boundary.md` for local-work and installation scope; it also applies when invoking another skill or delegating work.

Manage collection definitions through the authenticated Kalmes HTTP API. Do not depend on the web Agent's internal `ReadCollectionInfo` or `updateFapCollection` tools.

## Connection gate

Reuse the valid session for the same target and acting account; otherwise connect with `$kalmes-connect`. Never persist or echo credentials or JWTs.

Read [references/fap-collections.md](references/fap-collections.md) before designing or mutating a definition.

## Workflow

1. Determine the plugin code. Use a stable ASCII identifier. If the user is continuing an existing plugin, preserve its exact code.
2. For a lookup, query by exact `collectionName` or plugin and return the requested fields or module name. Continue with the remaining steps for definition design or mutation. Check for duplicate `collectionName` before creation.
3. Read every referenced, embedded, parent, and child definition needed to understand the relationship graph.
4. Retrieve `system_roles` from the definition API and create an explicit read/write matrix for each column.
5. Preserve the current `id`, `version`, `plugin`, language pack, prompts, relationships, and unrelated columns when editing.
6. Propose the definition diff. On production, obtain explicit confirmation before the first schema write.
7. Create parent, option/reference, and child definitions in dependency order. Update parent sheet/redirect columns only after the child definition exists.
8. Read every changed definition back and verify unique names, column indexes, roles, endpoints, parent links, version behavior, and plugin ownership.
9. If runtime API or HTML modules are also required, continue with `$kalmes-develop-code`. If the request concerns record values rather than definitions, use `$kalmes-manage-data`.

## Standard data-page preparation

The FAP configuration UI merges its standard language defaults before saving; an API-created definition does not automatically receive them. Before generating standard pages, use `$kalmes-develop-code`'s shared `quick_feature.py` (new definition) or `quick_build.py` (existing definition). Its `prepare_language_pack()` preserves existing labels/custom keys and fills missing standard translations. An empty `languagePack` can produce an undefined Add button and blank breadcrumbs. Keep these labels in the definition, with the template's standard breadcrumbs and global language control; do not repair them through custom HTML/navigation. An explicit request for only schema work does not authorize generating pages.

## Safety

- Never perform CRUD against the backing `dataManagement_config` collection through a generic data endpoint.
- Treat `PATCH {"visibility":"h"}` on a collection definition as destructive. In the current implementation it can remove the backing business collection and its `_record` history, not merely hide the definition. Require an export, exact target confirmation, and a rollback plan immediately before the call.
- Do not silently grant every role. Show the intended role matrix and preserve current restrictions unless broader access is explicitly requested.
- Never invent a related API module or page route when the deployment returns one in `module_name`, `endpoints`, `url`, or `redirectUrl`.

## Completion

Report plugin code, created or updated collection names and IDs, relationship graph, role matrix, API module names, verification results, rollback material, and any definition that could not be safely changed. Require immediate password replacement and session revocation only if password fallback was used.

## Activity attribution

Activity integration requires **Kalmes 2.1.0 or later**. For Kalmes HTTP calls, including reused sessions, follow the shared attribution contract in `$kalmes-connect` → `references/agent-activity.md`: label the actual agent and skill, keep one task UUID, and include the resolved plugin when needed. For local edits in a configured checkout, follow its automatic task-context workflow and AGENTS.md; background observation and synchronization do not depend on Codex, hooks or user-run commands.
