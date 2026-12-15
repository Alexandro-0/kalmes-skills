---
name: kalmes-configure-ui
description: Read or configure Kalmes branding, displayed system name, logo, embedded pages, menu categories, subcategories and ordering, routes, labels, and two language packs. Use when identifying the live Kalmes system name, replacing its name or logo, adding a custom HTML page, reorganizing menus or moving pages into subcategories, creating hierarchical menus, changing translations, or resetting language and sign-in page configuration.
---

# Configure Kalmes UI

**禁止自動更新。** Kalmes 平台與官方 Skills 各自需要本次明確授權。查詢不含下載，下載不含安裝。遵守同層 `../kalmes-skill-extensions/references/update-policy.md`。
Use the native file workflow in sibling `$kalmes-skill-extensions` (`../kalmes-skill-extensions/SKILL.md`) with only the explicitly named business scope.
Nested calls share that scope. The outermost entry performs review per `../kalmes-skill-extensions/references/review.md` once.
Never install or request Python, Node.js or other tools for Skills. Preserve official requirements and permissions.


## Mandatory operation boundary

Use this skill's documented Kalmes APIs for live application operations. Never bypass them through Docker/Compose commands or APIs, container shells, SSH, mounted runtime files, or direct database access, including for reads, diagnosis, verification, release or rollback. API errors, missing capabilities and reused sessions do not relax this rule. Stop the blocked operation and report the limitation instead of switching to infrastructure access. Read the shared operation boundary in `$kalmes-connect` -> `references/operation-boundary.md` for local-work and installation scope; it also applies when invoking another skill or delegating work.

## Read-only system identity

For a request that only asks for the displayed Kalmes system name or logo, call `GET event/signin/page_url` and return `data.title` and, when requested, `data.logo`. This public sign-in response is the smallest supported read path and is not authorization evidence. Do not collect a password when this response fully answers the request.

## Connection rule

For protected calls, reuse the valid session for the same target and account. If missing, connect with `$kalmes-connect`. Never persist or echo credentials/JWTs. For password fallback, require password replacement and session revocation at handoff.

Consult the relevant section of [references/ui-api.md](references/ui-api.md) for the affected config, menu, embedded page or language pack.

For parent/subcategory menus or a category-only page move, read [references/menu-hierarchy.md](references/menu-hierarchy.md). It covers deployment checks, dotted category keys, translations, ordering, full-key access rules, batch updates, cache verification and precise rollback. Menu organization does not change plugin ownership, FAP definitions, Extra Code or package membership.

For Extra Code pages installed in plugin folders, also follow `$kalmes-transfer-plugin` -> `references/deployment-routing.md`. Keep the exact page-name contract while selecting the installed HTML folder through the verified preview query. Verify that iframe URL assembly preserves it and that the page calls the intended API folder.

## HTML registration and connection scope

When creating an embedded Extra Code `Html` page, implementing its HTML connection, or explicitly repairing that connection, use this fixed 16-character `key16` value:

```text
aigencodeskalmes
```

Rules:

- `key16` is mandatory for embedded Extra Code HTML pages.
- The value must be exactly `aigencodeskalmes`.
- Never omit it, set it to `null`, use an empty value, generate a random value, or ask the user for a replacement.
- It must match the `random_secrete` used when the corresponding `Html` Extra Code is created or updated by `$kalmes-develop-code`.
- Normalize a legacy connection only when connection repair is in scope, coordinating the page value and corresponding HTML metadata together.
- Do not include the key in completion reports or user-facing page content.

For a category-only move, preserve the existing page and HTML connection pair, including legacy values. In the submitted candidate, change only the selected page's `menu_category`; preserve ID, `name_key`, route, target URL/query, roles, page index, visibility and all other fields. API readback may differ only in explicitly verified server-managed fields, such as a deployment-confirmed `updated_at` update; keep all other comparisons strict and never ignore unknown fields. This exception does not relax the full-state pre-write concurrency check. Follow `references/menu-hierarchy.md` for the separate comparison stages. Do not normalize keys, rename routes or update Extra Code as a side effect of menu organization. Report an observed connection problem separately without exposing its values.

## Workflow

When registering or explicitly repairing an embedded Extra Code HTML page, derive `name_key` from the exact code filename by removing only the final `.py`; preserve case. For example, `RinkFlowHomePage.py` requires `name_key: "RinkFlowHomePage"` and a preview URL whose path ends in `/RinkFlowHomePage` (before any query). The current plugin exporter matches this name exactly and silently omits mismatches. A working preview alone does not prove export compatibility. Keep both language-pack label keys equal to `name_key`. The final path segment of `override_path` MUST also equal this exact filename stem: use `/<name_key>` without a deployment prefix, or `<verified deployment prefix>/<name_key>` when one is required. Preserve case; do not substitute a display label, lowercase form, or kebab-case slug. For example, `boshiQualityMonitorPage.py` under `/kalmes`, use `/kalmes/boshiQualityMonitorPage`. Custom display text and menu category may differ. This route naming requirement is separate from the exporter's `name_key` matching behavior.

For existing mismatches, report the affected record and references before changing identity. When repair is in scope, update the existing record by ID, migrate its labels/references and links to any changed `override_path`, and verify navigation; do not create a duplicate page or blindly rename code. See the embedded-page section of `references/ui-api.md` for export/import limitations.

1. Select the steps for the requested surface. Read and save the current values needed for its update and rollback. A branding-only change needs the current `mes` object; page registration also needs the relevant menu, role and language state.
2. For branding changes, save the current `mes.manufacture_name` and `mes.logo`; upload the replacement logo, merge its returned URL and the new name into the complete current `mes` object, then patch config.
3. Choose unique stable keys for route, page, menu category, and translation labels.
4. Ensure the target HTML Extra Code route works before registering the page.
5. For page registration or connection repair, set `override_path`, `target_url`, `menu_category`, `roles`, language name keys, and the mandatory HTML key under the connection rules above. For category-only moves, follow the preservation and batch-update workflow in `references/menu-hierarchy.md` instead.
6. Update `extra_menu.ordering` and `extra_menu.extension` without dropping unrelated categories.
7. Add every new label to both `language_pack1` and `language_pack2`. Do not silently copy one language unless the user requests it.
8. Apply category/action access through `$kalmes-manage-access`.
9. Reload and verify the affected surface. For a brand change, check the displayed identity. For navigation or embedded-page changes, test desktop/mobile and direct routes, both languages, allowed/denied access, missing-page behavior and the HTML key mapping as applicable. Separate API checks from browser checks; report untested languages, viewports and roles explicitly instead of treating a successful admin desktop check as complete coverage.

## Mutation rules

- Patch only intended config fields; merge with current state instead of replacing the whole document.
- Preserve the complete current `mes` object when changing `mes.logo` or `mes.manufacture_name`; do not replace it with a two-field partial object.
- Treat uploaded logo files as untrusted. Prefer PNG for the current `logoImg.png` convention, validate content/size, and never upload SVG/HTML active content without an explicit security review.
- Preserve existing menu extension entries and ordering unless removal is requested.
- The deployed endpoint is misspelled `overrdiePage`; use it exactly.
- Apply the HTML key convention when creating or repairing connections; preserve existing connection pairs during category-only changes.
- Do not use menu visibility as server authorization.
- Reset endpoints are destructive configuration resets; require explicit confirmation and a saved copy.

## Completion

Report previous/new system name and logo URL without sensitive data, page route, target URL, menu category/order, language keys, roles, tests, and rollback. Do not expose `key16` or the HTML shared key in the report. Require immediate password replacement and session revocation only if password fallback was used.

## Activity attribution

Activity integration requires **Kalmes 2.1.0 or later**. For Kalmes HTTP calls, including reused sessions, follow the shared attribution contract in `$kalmes-connect` → `references/agent-activity.md`: label the actual agent and skill, keep one task UUID, and include the resolved plugin when needed. For local edits in a configured checkout, follow its automatic task-context workflow and AGENTS.md; background observation and synchronization do not depend on Codex, hooks or user-run commands.
