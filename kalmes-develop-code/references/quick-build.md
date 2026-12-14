# Quick build: a basis for prototype validation

## Use and boundaries

The command lines below are maintainer examples only. Use the documented Kalmes APIs with the host's native secure request capabilities and all stated validation gates. Never install dependencies. Stop before writes if the equivalent checks or backup cannot be completed.

Use ordinary intent, not an exact trigger phrase. Examples: 「幫我簡單做一個設備清單，可以新增修改並查歷史」「先初步弄一版讓我驗證」「用最快的方法做個基礎」, or “make a simple first version.” Fit the requirement to existing Builder templates before choosing this mode. A dashboard, approval flow or external integration does not become a basic data form merely because the user says “quick.”

The shared flow supports **one standalone `dataflow` collection** with standard CRUD and history, at an HTTPS `/<project>/api/` URL with one project path segment. Additional proxy prefixes require deployment-specific review. It rejects parent/child workflows, sheet/redirect fields, source-folder targets, retired/ambiguous filenames and conflicting ownership tags. Those remain available through the existing development workflow. Column types and field permissions still come from the FAP definition; inspect their behavior before claiming support for a particular field or role. `quick_feature.py` creates a missing planned definition and the four standard programs. `quick_build.py` generates programs for an existing definition. Neither creates users, roles, menus, embedded-page registrations, test records or a production release.

The Builder derives filenames from the collection name. For a new collection intended for a portable plugin, choose a plugin-prefixed collection name so its generated entry points carry the release prefix. For an existing collection, preserve its name and references. Before packaging, check the resulting names, shared helpers, import paths and page/API routes against the release rules in `$kalmes-transfer-plugin` → `references/deployment-routing.md`.

Plan columns, required/unique values, reference needs, bilingual names and field access with `$kalmes-manage-fap`. Do not omit requested behavior to fit the templates. Keep the generated page's standard layout and behavior unless the user asks for changes. Do not add custom navigation, duplicate breadcrumbs, local language toggles, AI overrides or stricter API/date validation as prototype embellishments. A broad word such as “功能” alone does not require custom development when standard record pages satisfy the actual scope. Use controlled data while account isolation is unverified. A quick prototype is a starting point for extension, not permission to expose real data or remove existing restrictions.

## Verified Builder contract

Research confirmed the following behavior with authenticated source reads and browser breakpoints before each write. **The remote writes were not executed during the initial breakpoint research**; this is not evidence that an installation's complete write/role flow has passed acceptance. Inspect target deployment contracts if template keys, payloads or response shapes change.

All paths below are relative to the configured `/<project>/api/` root. Authenticate through `$kalmes-connect`; send its Bearer JWT on protected reads as well as writes.

| Request | Purpose |
| --- | --- |
| `GET extraCode/download/fancyArtSet.json` | Template catalog |
| `GET extracode/dataManagementConfigApi?collectionName=<name>` | Collection schema and relationships |
| `POST extracode/dataManagementConfigApi` | Create a missing planned definition (feature entrypoint only) |
| `PATCH extracode/dataManagementConfigApi/<id>` | Persist missing standard language entries only |
| `GET extraCode/fancyArtApi` | Existing template parameters |
| `GET extraCode/download/<template>.code` | Current server template |
| `GET extracode/codeuploader?visibility=v` (and `h`) | Collision and metadata inventory |
| `GET extraCode/live/<name>.py` | Current/persisted root-folder source |
| `GET extracode/codeVersion/<name>.py` | Existing version references |
| `POST extraCode/overrideCode` | Save one generated program |
| `PATCH extracode/codeuploader/<id>` | Set missing canonical hashtag, preserving other tags |
| `POST extracode/fancyArtApi` or `PATCH extracode/fancyArtApi/<id>` | Save one template parameter setting |

The first **Generate Code** button opens the Builder with `?q=<collectionName>`. It does not itself generate programs. The Builder's **Generate Legacy Code** button fetches templates, replaces parameters in the browser, writes each program and then saves its parameters. There is no verified single “generate everything for this collection” backend endpoint. Keep the UI's exact button name only for locating it; explain this mode to users as **快速建立／雛形驗證**.

For collection `equipment_demo`, the supported mapping is:

| Output | Type | Catalog / template key | Replacements |
| --- | --- | --- | --- |
| `equipment_demoDataApi.py` | `API` | `DataflowManagement0.0.1` / `dataflowMngApi` | `COL_DATAFLOW=equipment_demo` |
| `equipment_demoDataPage.py` | `Html` | `DataflowManagement0.0.1` / `dataflowMngPage` | `DATAFLOW_API=equipment_demoDataApi` |
| `equipment_demoDataHistoryApi.py` | `API` | `History-basic0.0.1` / `historyApi` | `COL_SOURCE=equipment_demo`, `SHOW_INCREASE=[]`, `REDIRECT_PAGE_URL={}` |
| `equipment_demoDataHistoryPage.py` | `Html` | `History-basic0.0.1` / `historyPage` | `HISTORY_API=equipment_demoDataHistoryApi`, `ENABLE_NAVIGATE=enable`, `NAVIGATE_PAGE_URL=equipment_demoDataPage:id` |

Compatibility note: some shipped history-page templates contain `NAVIGATE_PAGE_ENDPOINT` although the Builder stores/passes `NAVIGATE_PAGE_URL`. The helper replaces either known marker with the reviewed navigation value while retaining the stored parameter name. It rejects other missing/unresolved parameters rather than guessing.

Download paths respectively end in `datamngApi.code`, `datamngPage.code`, `historyTemplateApi.code`, `historyTemplatePage.code`. Preserve compatible existing parameters; stop if they point to another collection/API or contain unsafe substitutions. API templates use `save_record` events; history templates read `<collectionName>_record`. Source inspection establishes that mechanism, not proof of successful runtime history recording.

For `overrideCode`, send `proj_root`, `filename` **without `.py`**, `type`, full template-derived `code`, `plugin_full_name: null` for supported root-folder targets, and `secrete` containing the fixed HTML value from the main skill. The helper also sends `hashTag`, then verifies metadata and repairs it through the documented metadata PATCH if this endpoint ignores it. Do not copy the field spelling `random_secrete` from the other source-save endpoints into this payload. Preserve the fixed HTML value across both contracts. No model-generated full source is needed for these standard templates.

The settings body contains `key` (template key), `settingName` (filename without `.py`) and its parameter keys above. These are **four source programs plus four settings**, ordinarily eight write requests for a complete set before any extra metadata repair. Existing settings use PATCH. File counts, write counts and verified capabilities are different things. The collection API may report a history module name different from the Builder's `DataHistoryApi` name; review actual generated modules and integration links rather than changing the definition automatically.

## Standard language preparation

`fapAiConfigPage` merges 22 `defaultLanguagePack` entries before its normal save. Direct API creation with an empty pack bypasses that step; the standard page then reads absent `add`/breadcrumb labels. `assets/fap-language-defaults.json` mirrors those UI defaults. `prepare_language_pack()` preserves existing translations, custom keys and additional fields, appends missing keys, fills blank language counterparts and rejects duplicate keys or invalid standard labels. It does not rename existing breadcrumbs or invent page-specific navigation.

A preview reports missing/filled keys without writes. The existing-definition helper backs up the definition, PATCHes only its `languagePack`, reads it back (allowing only newly assigned row IDs), and verifies the collection structure/ownership did not change before saving source. The feature entrypoint supplies this complete pack at definition creation. If a deployment changes its UI defaults, inspect its live source and update the shared asset deliberately. Do not put fallback dictionaries in generated HTML. Verify standard labels, breadcrumbs and the existing global language behavior in a browser, in addition to CRUD/history.

## Shared compatibility handling

The first purchase-list live exercise exposed two deployment differences. Keep their resolution in the shared script rather than requiring a per-feature copy:

- `overrideCode` can persist raw HTML inside a Python renderer with a top-level literal `html_content`. `generated_source_matches()` first accepts exact source hashes, otherwise parses Html wrappers with Python AST without importing/executing them. Require a single ordinary assignment containing a literal string and compare its HTML, normalizing CRLF and surrounding newlines only. Reject changed content, malformed Python, duplicate/augmented assignments or dynamic expressions. Keep `persisted_source_sha256` for the full saved module in the journal. This checks embedded content, not arbitrary wrapper execution safety; review unexpected renderer changes rather than weakening the comparison.
- Some current frontends store the existing browser session under **project name + API port**, while `MesFunctionUtils.getToken()` reads the project-only key/cookie. The generated page's local `getPageToken()` first reads the current same-origin project/port key and accepts a non-empty string `iframe_token`, then falls back to the existing `getToken()` for older storage/cookie behavior or storage errors. It runs after the shared helper and before page initialization, without replacing global helpers or writing storage. The script requires the known single `const token = getToken();` marker; changed/ambiguous templates stop for review. No host, fixed port, API key or actual session value is baked into source. This does not establish compatibility with all reverse-proxy/API-origin arrangements.

Offline JavaScript behavior tests can run with Node.js through `KALMES_TEST_NODE` (or Node on PATH); Node is a test dependency only. The generation script remains Python standard-library-only. Exercise both generated page types in an authenticated browser after shared-script generation; API readback alone cannot establish successful page login. Avoid API-key re-login during the browser phase because that can invalidate the account's existing browser session on this deployment. Preserve prior failed/successful evidence, append the common-version result, and distinguish generator checks, runtime tests and human acceptance.

## Script operation

Both commands require `--agent` and `--run-id`. Set the example shell variables `AGENT` and `RUN_ID` to the actual agent and the current task UUID from auto-start (otherwise generate one UUID per task). Reuse both across preview and apply. Authenticated calls use `kalmes-develop-code`. For an existing collection, pass `--plugin` when already known so the first lookup is labeled. Otherwise the client learns ownership from the definition. Never substitute the hashtag or URL prefix.

`scripts/quick_build.py` uses Python 3.9+ standard libraries. Run `--help` for flags. It accepts an API key from the environment variable named by `--api-key-env` (default `KALMES_API_KEY`), otherwise from a hidden prompt. Never put a key or JWT in a command argument, file, example or report. The helper keeps its session in process memory, refuses HTTP and redirects, and does not print full source, routing keys or server error bodies.

For a new feature, save the planned FAP create payload as a credential-free JSON file. Include stable collection/plugin identifiers, display name, columns with bilingual names, explicit existing roles, required/hidden flags and deterministic indexes. The entrypoint prepares standard language defaults; it does not design or broaden permissions. Inspect the deployment's `system_roles` first. Preview and apply:

```sh
python scripts/quick_feature.py --definition /protected/planned-definition.json \
  --agent "$AGENT" --run-id "$RUN_ID" --url https://kalmes.example/project/api/ --environment test --hash-tag equipment_demo
python scripts/quick_feature.py --definition /protected/planned-definition.json \
  --agent "$AGENT" --run-id "$RUN_ID" --url https://kalmes.example/project/api/ --environment test --hash-tag equipment_demo \
  --apply --backup-dir /protected/kalmes-recovery
```

The feature entrypoint accepts a standalone `dataflow` 2.0+ create payload with scalar/select columns. Existing definitions must match the proposed schema and ownership; differing definitions require separate diff review, never automatic replacement. The definition API assigns embedded row IDs: comparison permits only a new nonempty unique `id` absent from a submitted column/language row, while requiring all submitted labels, permissions and other fields to match exactly. Existing supplied IDs must remain unchanged. It previews templates/collisions before creating a definition, rechecks creation races, verifies the saved definition, and then calls the same shared generation functions. Existing sources still require reviewed `--overwrite`. Journals retain partial state after a failed create/readback/source write; there is no transaction or automatic destructive cleanup. Reinspect before a retry.

For an existing definition, use the narrower source-generation entrypoint. Preview performs login plus GET requests and **no generation or definition writes**:

```sh
python scripts/quick_build.py \
  --agent "$AGENT" --run-id "$RUN_ID" --url https://kalmes.example/project/api/ \
  --environment test --collection equipment_demo --hash-tag equipment_demo
```

Review exact outputs, ownership, collisions and the target environment before applying the already-authorized change set:

```sh
python scripts/quick_build.py \
  --agent "$AGENT" --run-id "$RUN_ID" --url https://kalmes.example/project/api/ \
  --environment test --collection equipment_demo --hash-tag equipment_demo \
  --apply --backup-dir /protected/kalmes-recovery
```

- To omit history, select `--outputs dataApi dataPage`. Do not generate an unneeded history page solely because it is a default. A page-only selection requires its dependent API (and navigation page, if enabled) to exist or be included in the selection; the helper reads and tracks reused dependencies without changing their ownership.
- For existing targets, review their source and versions, then add `--overwrite` only when replacing those exact files is authorized. It can erase customizations. A new file may still become active remotely; source creation remains code deployment.
- All apply runs require a backup directory. It contains protected per-run snapshots of existing source, relevant settings, metadata and version references, plus a mutation journal. Review source for embedded credentials first; the script's conservative literal/JWT guard is not a comprehensive secret audit. Do not persist secret-bearing source or print backups in chat.
- Production execution also requires the user authorization described by the main skill and `--production-approved`; this flag records that authorization, it does not grant it.
- `--allow-local-self-signed` is accepted only for loopback HTTPS **after** user approval under `$kalmes-connect`. It is not a production TLS policy.

The helper preflights the entire selection and standard dependency graph, orders all APIs before HTML regardless of argument order, rejects unsupported/ambiguous contracts, checks the definition, targets and reused dependencies for changes since planning, backs up before writes, checks each response, verifies API source or literal embedded HTML by hash and exact metadata ID/type/folder/tag, then writes and reads back the setting. It never automatically retries a mutation, clears collections, runs Initial code or rolls back by deleting records. A GET may refresh API-key authentication once on 401. The journal records pending/verified steps; a timeout or failure can leave partial remote changes. Reinspect state and journal before deciding whether to resume or restore. There is no transaction or atomic concurrency guarantee. The HTML key is submitted through the verified payload; source readback alone does not validate its runtime route or embedded-page key.

Rollback an overwritten target by reviewing its `.before.json`, then restoring the saved source and relevant setting fields through the corresponding authenticated endpoints, preserving metadata ID and tags. For newly created targets, use the journal IDs to assess impact before separately authorized retirement/removal; do not clear a collection or delete FAP definitions to undo code generation. Restoring source is not restoration of business data. Retain snapshots according to the user's data-handling requirements.

## Validation and user handoff

The CLI's successful result proves **source, hashtag metadata and settings readback only**. It does not test browser operation, CRUD/history events, validation rules, role enforcement, account separation, recovery, menu registration or production readiness.

After an authorized apply, use a controlled example to test the requested list/form and history flow. Do not run record-writing tests against real business data without scope. Check allowed and denied access if suitable test accounts exist; otherwise leave that result explicitly pending. Reuse existing account/role configuration instead of creating accounts or expanding access automatically. Keep the existing custom-development and release workflows for the next extensions.

Tell the user, in natural language:

> 已建立供快速驗證的雛形，可以作為後續延伸的基礎。目前已確認的是［實際檢查內容］；權限與帳號區別、備份／還原及完整驗證的狀態分別是［已驗證／待處理／本次未涵蓋］。請你手動跑過［具體操作］；你確認結果後，這個驗證階段才算完成。

Give a short checklist appropriate to the request: open the page with the intended account; create/read/edit/remove a disposable record; verify each requested history event; check denied-account behavior where available; note the first business extension needed. Do not claim “permissions are done” because the account is Admin, “backup is verified” because a file exists, or “accepted” because the generator returned success. When delivering **this skill or script itself**, distinguish automated/offline tests from a user's real invocation; mark it **待使用者手動驗證** until the user has exercised it. No scheduled reminder or production hardening work is implied by this handoff.
