---
name: kalmes-transfer-plugin
description: Export Kalmes plugin components into a portable .tar pack and safely preflight, import, upgrade, verify, and roll back plain or device-bound encrypted plugin packs through authenticated APIs. Use when a user asks to export, download, package, inspect, install, import, upload, migrate, or upgrade a Kalmes plugin tar; move a plugin between Kalmes environments; diagnose a plugin pack format or import failure; package an application by hashtag with dependency checks; or get exact create-plugin page selections for a complete release.
---

# Transfer Kalmes Plugin Packs

**禁止自動更新。** Kalmes 平台與官方 Skills 各自需要本次明確授權。查詢不含下載，下載不含安裝。遵守同層 `../kalmes-skill-extensions/references/update-policy.md`。
Use the native file workflow in sibling `$kalmes-skill-extensions` (`../kalmes-skill-extensions/SKILL.md`) with only the explicitly named business scope.
Nested calls share that scope. The outermost entry performs review per `../kalmes-skill-extensions/references/review.md` once.
Never install or request Python, Node.js or other tools for Skills. Preserve official requirements and permissions.


## Mandatory operation boundary

Use this skill's documented Kalmes APIs for live application operations. Never bypass them through Docker/Compose commands or APIs, container shells, SSH, mounted runtime files, or direct database access, including for reads, diagnosis, verification, release or rollback. API errors, missing capabilities and reused sessions do not relax this rule. Stop the blocked operation and report the limitation instead of switching to infrastructure access. Read the shared operation boundary in `$kalmes-connect` -> `references/operation-boundary.md` for local-work and installation scope; it also applies when invoking another skill or delegating work.

Use the authenticated Kalmes plugin-pack APIs for portable Extra Code releases. Do not confuse a plugin pack with a full config pack or a Docker image tar.

## Connection and safety gate

For inspection of a supplied plain tar, run the local preflight and report its findings. For live export or import, reuse the valid session for the same target and acting account; otherwise connect with `$kalmes-connect`. Never persist or echo credentials or JWTs.

For export, resolve the intended plugin name, immutable version, exact code/FAP/ENV scope, and a secure local output path from the current request or established release profile. Discover the scope rather than requiring the user to enumerate dependencies. Ask only about unresolved choices. For import, require the tar path, whether it is plain or device-bound encrypted, and the expected plugin/version.

Treat import as a high-impact mutation. It can overwrite code and metadata, merge ENV/UI/language/access/FAP definitions, and automatically execute every packaged `Initial` module. It is not transactional and may partially succeed. Before upload, inventory collisions, back up every affected object, state the exact target and changes, and obtain explicit confirmation immediately before the mutation. Never upload a tar merely to inspect it.

Read [references/plugin-pack-api.md](references/plugin-pack-api.md) before exporting or importing. Use `$kalmes-test-release` for acceptance and rollback testing.

For portable HTML/API plugins or a change of installation mode, also read [references/deployment-routing.md](references/deployment-routing.md). Choose the mode and verify source locations, destination folders, page targets, and API callers together; `flat` is not an isolated packaging switch.

## Complete application packaging

For hashtag-based packaging, application completeness checks, or manual page instructions, read [references/export-completeness.md](references/export-completeness.md). Build one dependency inventory and resolved manifest for either delivery mode. Account for shared code, FAP relations, UI/access metadata, ENV, initialization, runtime prerequisites and separate data/file migrations. Resolve required gaps before calling a release complete.

A guide must give exact values, selections, options and counts for each page step. A guide alone is not an exported package; structural tar validation alone is not a working target installation.

## Choose the operation

- Prepare exact page instructions: use the completeness workflow and give filled Step 1–5 selections plus any separate migration requirements; do not export merely to produce a guide.
- Export a plain portable pack: `POST event/plugin/pack` with JSON; save the binary response.
- Import or upgrade a plain pack: `POST extracode/pluginPack` with multipart field `file`.
- Import a device-bound encrypted pack: `POST event/activenpg` with multipart field `file` only when it was prepared for the target installation.
- Do not use `event/config/pack` for plugins. Do not use the manager-only `event/dvenpg` encryption workflow unless the user explicitly requests that separate distribution process and its server-side source tar is available.

## Preflight a plain tar

Before import and after export use the host's safe archive reading capability to perform every check below, following the bundled inspector contract. If verification is unavailable, stop before import or mark the export unverified. Do not request additional software.

The inspector reads without extracting. Stop on an invalid archive, unsafe member, ambiguous plugin root, invalid UTF-8/JSON metadata, missing declared file, duplicate path, size-limit violation, or missing required metadata. Review shared-directory collision warnings, unknown code types, unlisted files, and packaged `Initial` modules. `flat=true` is the standard deployment mode, not a format defect.

Review page-routing warnings for missing, stale, or ambiguous `plugin` selectors. They do not make a structurally valid tar invalid: an importer may rewrite targets. Resolve them against the destination's actual behavior; `VALID` does not establish HTML-to-API routing or runtime readiness.

For every expected embedded HTML page, add `--expect-page ExactFilenameStem` (repeatable). Derive the expected set from source page registrations and the requested scope, never from the tar's potentially incomplete `override`. Missing expected pages or incompatible Extra Code page names fail inspection. HTML files without page registrations can be intentional; without an expected set the inspector warns, but cannot establish export completeness.

For an encrypted pack, do not claim that plain-tar inspection passed. Verify its trusted origin, checksum, expected plugin/version, and target installation binding through an approved channel.

## Export workflow

1. Confirm source environment and resolve metadata, source folders, FAP definition IDs and ENV names for the requested resources. Reuse readiness from the current connection. For a complete application release, close the dependency inventory using the completeness reference; a hashtag match alone is insufficient.
2. Use a stable ASCII `name` and immutable `version` containing only letters, digits, dots, underscores, or hyphens. Reject separators, traversal text, or a reused release version.
3. Select a non-empty `resources` list with each current metadata `id`, exact filename, and source `plugin` folder. Select FAP definitions by ID. Package ENV names with non-secret examples only; the exporter does not copy current ENV values.
   Read source pages via `GET event/overrdiePage` and associate them with selected HTML modules using their preview `target_url`. Require each associated `name_key` to equal its exact filename without the final `.py`. If mismatched, report it and repair only when in scope; do not silently export without that page. Record expected page keys independently of the exported metadata. The exporter reads config through its compatibility hook; do not assume `embeddedPageSettings` will automatically be included.
4. Use explicit `flat=true` as the standard for new plugin releases. Prefix every code filename, including helpers, with a stable plugin-specific name and review shared-directory collisions. Use `flat=false` only for a documented need such as side-by-side code versions with verified destination routing; preserve existing packs during inspection rather than silently converting them. Keep `resources[].plugin` pointing to the actual source regardless of destination mode. Set `expose` independently and follow the deployment routing contract for page/API selectors.
5. Submit the manifest to `POST event/plugin/pack`. Require a successful binary response; preserve the server filename when available and calculate a SHA-256 checksum.
6. Check each expected page against the actual archive entries. Confirm `meta.json` matches the requested name/version/scope, every selected code file is declared and present, and `override` includes the expected pages with their roles, menu categories and labels in both language packs. Treat missing expected settings as an incomplete export even if the download succeeded. An empty `override` is valid for API-only or deliberately unregistered HTML packs, not for a requested transfer of registered pages. Reconcile contents and source versions with the resolved dependency inventory, including FAP, UI/access metadata and ENV; list required separate migrations and target prerequisites.
7. Store the tar and checksum in the approved release location. Do not treat the pack as a backup of business data, arbitrary resources, ENV secrets, or complete system config.

## Import workflow

1. Preflight the plain tar locally. Record its SHA-256, plugin name/version, `flat`, `expose`, code files/types, ENV names, FAP collections, UI/language keys, and all `Initial` files. For encrypted tar, record equivalent trusted release metadata without attempting ordinary tar inspection.
2. Verify the authenticated target and inventory collisions. Back up matching code metadata/source/versions, ENV records, embedded pages, affected config language/menu/access fields, FAP definitions, scheduler/job state and any data needed to reverse `Initial` effects.
3. Produce a collision and change plan. Remember that importing updates or inserts declared objects but does not remove obsolete objects from an older release.
4. Run non-production compatibility tests. Immediately before upload, identify the target environment, checksum, plugin/version, collisions, automatic `Initial` execution, backup, and rollback plan; obtain explicit confirmation.
5. Upload exactly one lowercase `.tar` file in multipart field `file` to the correct plain or encrypted endpoint. Do not blindly retry a timeout or ambiguous result because the first request may have written data and executed `Initial` code.
6. Evaluate both HTTP status and response body. HTTP 200 alone is insufficient; an invalid extension can return a failure body with 200, while successful imports normally return `Plugin Upgrade Success!` and may list ENV values requiring configuration.
7. Read back and verify every code file and metadata record, HTML `key16` contract, ENV, embedded page, language key, menu/access rule, and FAP definition. Compare the installed folder with the final preview and application API requests, including query propagation and existing-page upgrades; do not assume exported targets survive import. Configure required ENV values through the approved secret path.
8. Verify `Initial` side effects and logs independently; its exception can be logged without making the overall import response fail. Run allowed/denied API tests, page tests, job-duplication checks, and old-feature smoke tests.
9. On failure, stop further execution and restore in dependency order with `$kalmes-test-release`. Never improvise deletion of partially imported objects without exact IDs and verified backups.

## Completion

For guide-only work, report the resolved inventory, exact page instructions, gaps and pending verification. For executed transfers, report the operation, source and target environments, plugin/version, plain or encrypted mode, filename, size, SHA-256, included or affected resources, preflight result, confirmation, HTTP result, read-back tests, `Initial` verification, required ENV follow-up, rollback material, and unresolved risks. State whether only inventory, the exported archive, or the target installation was verified. Never include secrets, JWTs, ENV values, or sensitive source.

## Activity attribution

Activity integration requires **Kalmes 2.1.0 or later**. For Kalmes HTTP calls, including reused sessions, follow the shared attribution contract in `$kalmes-connect` → `references/agent-activity.md`: label the actual agent and skill, keep one task UUID, and include the resolved plugin when needed. For local edits in a configured checkout, follow its automatic task-context workflow and AGENTS.md; background observation and synchronization do not depend on Codex, hooks or user-run commands.
