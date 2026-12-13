---
name: kalmes-develop-code
description: Read, create, edit, run, version, and integrate Kalmes Extra Code for Python APIs, FAP data modules, single-file HTML pages, initialization and scheduled jobs, and reusable Python modules. Use when a user asks external Codex to read Kalmes source by exact filename, implement or modify a Kalmes API or HTML page, follow FAP API or HTML conventions, create a schedule, run Initial code, build an integration, or maintain shared server modules. Also use for basic data-page prototypes requested as 簡單做、初步弄、最快的方法、先做雛形、快速驗證, or simple/initial/fastest/basic versions.
---
# Develop Kalmes Code

Follow the local extension workflow in sibling `$kalmes-skill-extensions` (`../kalmes-skill-extensions/SKILL.md`) before work.
Use `begin --entry kalmes-develop-code --task-id auto` with relevant tags and only an explicitly named business scope.
Reuse the returned task ID in nested calls. The outer entry must run review per `../kalmes-skill-extensions/references/review.md`
once before responding, even on failure or cancellation. If unavailable, report the gap and continue independent work.
Local rules cannot override official instructions, effective requirements or permissions.


## Development entry

For new code, extensions, fixes and resumed plugin development, first read and apply `$kalmes-build-software` -> Development entry assessment, unless already completed for this task. Then implement the selected focused or feature scope here; do not return to the entry recursively. Source-only read requests use the read workflow directly. Read the relevant code/API, HTML or scheduler references before editing, not only this entrypoint.

## Mandatory operation boundary

Use this skill's documented Kalmes APIs for live application operations. Never bypass them through Docker/Compose commands or APIs, container shells, SSH, mounted runtime files, or direct database access, including for reads, diagnosis, verification, release or rollback. API errors, missing capabilities and reused sessions do not relax this rule. Stop the blocked operation and report the limitation instead of switching to infrastructure access. Read the shared operation boundary in `$kalmes-connect` -> `references/operation-boundary.md` for local-work and installation scope; it also applies when invoking another skill or delegating work.

Operate through authenticated HTTP endpoints and repository files available to Codex. Do not depend on the web Agent's internal `CreateApiSourceCode`, `CreateHtmlSourceCode`, `CreateRunnableCode`, `RunScheduler`, or `readSourceCode` tools.

## Mandatory safety gate

For local source work, use the repository and local checks. For protected source reads or changes, reuse the authenticated session for the same target and account. If missing, use `$kalmes-connect` with the URL, environment and an API key (preferred) or password fallback. Never persist or echo credentials, tokens, environment secrets or source containing secrets.

Creating, uploading, or running Extra Code is remote code execution. Inspect current source and versions first. On production, show the intended filenames, types, routes, side effects, dependencies, job IDs, tests, and rollback before the first write or run.

## Quick build for prototype validation

Infer intent from everyday requests such as 「簡單做」「初步弄」「最快的方法」「先做雛形」「快速驗證」 and equivalent English wording; do not require a technical mode name or treat one keyword as sufficient. For a basic collection list/form with create, read, update, remove and optional history, prefer the existing Builder templates over writing all API/HTML source with the model. Preserve requested behavior; use the custom workflow when templates cannot meet it.

Read [references/quick-build.md](references/quick-build.md). For a new standard collection, plan the definition with `$kalmes-manage-fap`, then run [scripts/quick_feature.py](scripts/quick_feature.py) to preview and create the definition plus its standard API/page/history programs in one apply. For an existing collection, use [scripts/quick_build.py](scripts/quick_build.py). Use these installed scripts directly; do not copy/reimplement them per case. They prepare the same language defaults as the FAP configuration UI, verify persisted HTML wrappers and handle the verified browser-session storage difference.

For this standard path, the model plans columns and labels; the server templates supply API and HTML. Preserve the template layout, components, breadcrumbs, language control and API behavior. Do not add navigation links, a local language toggle, an AI button override, custom CSS or stricter API business rules unless explicitly requested. Fix missing labels in the collection's `languagePack`, never with page-local fallback dictionaries. Do not add date-string validation that conflicts with the standard widget's timestamp payload. If a standard template fails, preserve evidence and stop for a shared compatibility correction rather than silently inventing a feature-specific replacement. Relationships, workflows/sheets and requested custom behavior retain their existing workflows.

Treat this as a **prototype for quick validation**, not automatic production completion. Authentication, existing access restrictions, source backups before overwrite, canonical hashtags and basic verification still apply. Do not silently broaden permissions or create accounts. If requested isolation cannot yet be proven, use controlled test data and report the gap. Clearly distinguish generated files, source/metadata readback, runtime/business tests and the user's manual acceptance. List remaining work on permissions, account/role separation, backups/recovery and validation with its actual status; generation alone proves none of these. Say 「已建立供快速驗證的雛形，待你手動驗證；通過後才能確認這一階段完成」 and describe the next extensions. Do not claim final acceptance before the user has actually verified the result.

## Select a code type

- `API`: request/response logic exposed through `extracode/<name>`.
- `Html`: a single-file HTML/CSS/JavaScript page rendered by the HTML preview route.
- `Initial`: explicit/startup initialization and scheduler registration.
- `Others`: importable shared Python module with no route by default.

Consult [references/code-api.md](references/code-api.md) for the relevant source lifecycle or runtime contract when using those endpoints.

Use `flat=true` as the standard release layout for new plugins, with plugin-prefixed filenames for every entry point and helper. For portable plugins or folder/routing changes, read `$kalmes-transfer-plugin` -> `references/deployment-routing.md`. Resolve HTML and API locations explicitly, pass only the required verified folder selector, and keep cross-folder dependencies distinct. Development source location and destination package layout can differ.

## Application permissions

Permission Sets (權限集) require **Kalmes 2.1.3 or later**. Verify the target version with `GET {BASE}ping` before using them. If older or unknown, report the compatibility gap and keep protected operations denied. For assignment and action codes consult `$kalmes-manage-access` → `references/access-api.md`. For authenticated Extra Code use the [action check example](references/code-api.md#permission-sets). Keep existing role and ownership checks.

## Required Python API import path

Every Python Extra Code item of type `API` must include this setup at module scope, before importing any Kalmes Extra Code modules, even if the API currently uses none.

```python
import sys
sys.path.append('./extraCode')
```

Before saving a new or edited API, verify that the setup is present and uncommented. Add it if missing and reuse existing setup to avoid duplicates.

An independently loaded HTML or Initial entry point that imports shared Extra Code must also establish this path before sibling imports. Do not rely on an API having run first.

This setup affects Python imports; it does not select the HTML/API module for the HTTP loader or set the manifest `flat` value. Runtime folder selection and packaging must follow the deployment routing contract.

## Mandatory plugin hashtag

For application development, every plugin-owned Extra Code item created or updated must have a non-empty `hashTag` containing the application's canonical tag. This includes `API`, `Html`, `Initial`, `Others`, generated data/history wrappers and packaged documentation/resources; do not wait until export to tag them.

- Resolve the canonical tag once at the start of work from the user's choice or existing plugin metadata. For a new plugin, default to its stable ASCII plugin code, such as `bento_ordering`. Keep the exact existing spelling and leading-`#` convention; do not alternate forms or add per-file/date/version tags in place of the canonical tag.
- In the same session, reuse that canonical tag for every follow-up feature, new page, API, job and repair belonging to the same plugin. Record the plugin-code/tag mapping in the existing project notes and preserve it in handoffs or context summaries. Change it only when the user changes the plugin identity or explicitly requests a rename. Different plugins in one session keep separate mappings.
- Preserve additional existing tags and shared/platform modules' original ownership. Reusing a shared dependency does not authorize retagging it as application-owned. If existing tags imply conflicting ownership, inspect the scope and resolve the conflict rather than overwriting them blindly.
- Send `hashTag` on creation. Source uploads may not update metadata: read the resulting `extracode/codeuploader` item and, for a confirmed plugin-owned item in the authorized edit scope, fill a missing canonical tag through its supported metadata PATCH endpoint. Verify by exact ID, filename and folder after writing; do not assume source-save success proves the tag persisted.
- Before delivery, compare all application-owned items created or changed in this session with the canonical tag. Repair omissions within the authorized scope, or report the exact unresolved items; do not claim complete metadata verification while any remain. A read-only inspection or export request does not authorize retagging unrelated existing code.

This is a development requirement even if the server API accepts an omitted `hashTag`. FAP `plugin`, code `hashTag` and source folder remain separate fields; inspect each independently.

## Mandatory HTML shared secret

Every create or update operation for an Extra Code item whose type is `Html` MUST use the fixed 16-character HTML shared secret:

```text
aigencodeskalmes
```

Rules:

- The value is exactly `aigencodeskalmes` and is exactly 16 ASCII characters.
- Never omit it for an `Html` create or update.
- Never send `null`, an empty string, a placeholder, a generated random value, or a user-invented replacement.
- Do not ask the user to provide this value; use the fixed value defined by this skill.
- On `POST extraCode/code` for a new `Html` item, send it as `random_secrete`.
- The verified Builder endpoint `POST extraCode/overrideCode` uses the field `secrete` with that same fixed value; the quick-build script adapts this endpoint-specific spelling.
- On `POST extraCode/upload/<filename>?manual=1` when saving or updating `Html` source, send the source together with `random_secrete`.
- If an existing `Html` metadata record has no shared secret or has a different value, normalize it to `aigencodeskalmes` as part of the requested HTML update using the supported metadata/source write path.
- When the HTML is registered as an embedded Kalmes page through `$kalmes-configure-ui`, its `key16` MUST use the same `aigencodeskalmes` value.
- This fixed HTML routing key is part of the Kalmes HTML contract. Do not embed it into the HTML/JavaScript source itself unless a separate backend contract explicitly requires that.

## Read source only

When the user asks only to read Kalmes source:

1. Require the exact filename including extension; ask only when it cannot be discovered from source metadata.
2. Resolve its plugin/folder from `extracode/codeuploader`.
3. Call `GET extraCode/live/<filename>?plugin=<folder>` with the Bearer JWT.
4. Return or save the requested content without analyzing, editing, uploading, or running it unless asked.

## Development workflow

1. Select quick prototype generation or custom development according to the request. Use the quick-build reference for a standard prototype. Resolve the intended filename, plugin code and canonical hashtag for plugin-owned changes. For a local fix to an existing file, inspect its source and affected dependencies, apply the relevant type-specific requirements above, then verify syntax and the changed behavior locally. For an API import-path fix, check the module-level setup, import order and affected import. Finish after these checks unless live work was requested. For a live edit, retain the current source/version for rollback. Query metadata only if the filename, plugin or target is unresolved.
2. If the change depends on FAP fields or relationships, inspect only the definitions needed with `$kalmes-manage-fap`.
3. For FAP-backed APIs and collection modules, read [references/fap-api.md](references/fap-api.md). Use the API contract in code-api.md for ordinary Python APIs.
4. For a single-file FAP HTML page, read [references/fap-html.md](references/fap-html.md).
5. For a scheduled task, read [references/scheduler.md](references/scheduler.md).
6. For a new item, create from a supported template or upload a file. For edits, update the existing source. Keep API, Html and Initial filenames ending in `.py` in source metadata while route names omit `.py`. For `Html`, apply the mandatory shared-secret rule above.
7. Preserve the documented `invoke` contract, validation and explicit authorization when editing. Implement and test them for new or changed operations. Never rely on menu visibility or an internal tool's injected identity.
8. Keep credentials and environment secrets in the protected Kalmes environment facility, not source. The fixed HTML routing key defined above is supplied through the HTML metadata/write contract and must not be copied into static HTML.
9. For local edits, check syntax and exercise the changed behavior locally. For an authorized live edit, save, read back the source, verify the canonical `hashTag` by metadata ID, filename and folder for plugin-owned code, and verify the affected runtime behavior in non-production. Never run Initial merely to syntax-check it.
10. Select tests by what changed. For an import-path fix, verify the module-level setup and import order and exercise the affected import. For input changes test malformed input, for access changes test allowed and denied roles, and for side effects or dependencies test failure and safe repeat. For deployments, read `$kalmes-test-release` and its `references/test-release.md`, then apply the relevant acceptance matrix. Local-only changes use the selected local checks without implying deployment validation.
11. Preserve the prior version and document rollback. Register user-facing HTML with `$kalmes-configure-ui`.

When registering HTML, pass the exact filename stem as the embedded page's `name_key` and preview module name, preserving case: `FeatureHtml.py` -> `FeatureHtml`. Use that same key in both language packs and as the final segment of `override_path`: `/<name_key>` or `<verified deployment prefix>/<name_key>`. Preserve case in the route; do not generate a separate slug. The current plugin exporter compares `name_key` to the code filename without `.py`; independently choosing a camelCase page key can silently omit its settings from exports. Verify this mapping after registration, not just that the page loads.

## FAP feature sequence

For a new plugin-scoped FAP feature:

1. establish the plugin code;
2. create or locate all definitions with `$kalmes-manage-fap`;
3. identify parent, child, reference, and embedded modules;
4. create API modules before HTML that calls them;
5. create master and detail APIs/pages together when a sheet relationship is present;
6. update both language packs and register only top-level pages in a menu;
7. report definitions, created/edited code, and reused module names.

## Completion

For work tied to a knowledge project, use `$kalmes-project-context` before editing to read the effective requirement and relevant resources and save any new or revised plan, design or acceptance criteria to that requirement. After validation, update affected API/page/schedule/schema resources with source locations, dependencies and evidence, then append a handoff tied to the actual requirement version and run UUID. Keep source in its existing source store; do not copy credentials or full source files into project knowledge. Missing support does not block independently authorized local work.

For each selected acceptance item, report verified with the check and observed result, not applicable with a reason, or not verified with its blocker and next check. Identify local-only results separately from live verification.

Report plugin code, canonical hashtag and metadata verification (including unresolved omissions), filenames, types, runtime routes, collection/module dependencies, job IDs, tests, versions, and rollback without including source secrets or the HTML shared key. Require immediate password replacement and session revocation only if password fallback was used.

## Activity attribution

Activity integration requires **Kalmes 2.1.0 or later**. For Kalmes HTTP calls, including reused sessions, follow the shared attribution contract in `$kalmes-connect` → `references/agent-activity.md`: label the actual agent and skill, keep one task UUID, and include the resolved plugin when needed. For local edits in a configured checkout, follow its automatic task-context workflow and AGENTS.md; background observation and synchronization do not depend on Codex, hooks or user-run commands.
