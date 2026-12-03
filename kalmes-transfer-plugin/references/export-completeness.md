# Complete export planning and page instructions

Use this workflow for requests such as “package xxx”, “package by hashtag”, or “tell me what to select on the create-plugin page”. Both direct export and manual instructions use the same verified inventory. A hashtag is a starting selection, not a dependency manifest.

## 1. Resolve identity and mode

Resolve the requested application to its current tags, code folders, FAP ownership and known release profile. Use the user's chosen direct-export or page-guide mode; when unspecified, prepare the inventory before choosing actions. A guide-only request does not authorize exporting or importing.

Reuse established name, version policy, output location and deployment options. Ask only for unresolved choices that affect scope or compatibility. Do not invent a release version or silently overwrite an existing release. A reusable release profile may record aliases, tags, explicit includes/excludes, FAP collections, non-secret ENV examples, platform dependencies, deployment options and output policy. Store it only in the user's project location; never put credentials, live IDs or customer-specific inventories in this skill repository. Resolve IDs and source files again on each run.

## 2. Inventory current source

Authenticate with `$kalmes-connect`. These read paths were observed in a deployed Kalmes 2.0.1 frontend; verify the current deployment's routes, response shape and pagination rather than assuming every version is identical:

- `GET extracode/codeuploader?visibility=v`: active code metadata including `id`, `name`, `type`, `folder`, `hashTag`.
- `GET extraCode/dataManagementConfigApi?visibility=v`: FAP definitions including `id`, `collectionName`, `plugin`, sometimes `pluginName`, and `module_name`.
- `GET extraCode/live/<filename>?plugin=<folder>`: source for an exact metadata item; URL-encode path/query values. Use `$kalmes-develop-code` for the current source-read contract.

Do not treat the first page as the full inventory. Preserve exact filename and folder identity; multiple versions or same-named files require explicit resolution. Exclude inactive items unless the intended release explicitly needs them.

Normalize the optional leading `#` and case for matching, keeping the original tag string for evidence. For conventional whitespace-separated tags, match whole tokens: `#ws` must not select `#ws_fap`. Untagged labels and multiword labels exist; when a label's boundaries are ambiguous, resolve against observed metadata instead of guessing. Do not select the entire platform merely because a broad tag also occurs on a dependency.

For FAP, inspect both `plugin` and `pluginName`. If both exist and disagree, investigate rather than silently choosing one. Match ownership, explicit release selections, module references and code usage. A collection-name prefix is a candidate, not proof of ownership.

## 3. Close the dependency inventory

Read selected source, linked FAP definitions and relevant page/config metadata. Follow newly found dependencies until each required item is included, a documented target prerequisite, or an unresolved blocker. Static matching is evidence, not proof that dynamic references are complete. Record uncertainty about generated names or runtime configuration. Distinguish executable references from examples in guides, comments and docstrings: a documentation-only ENV example is not automatically required. Conversely, a direct import can reveal an untagged API needed by a tagged HTML page. Never execute `Initial` modules, jobs, business APIs or import code to discover dependencies.

Maintain a compact table: **kind / exact identity / evidence / disposition / verification**. Use dispositions **included**, **target prerequisite**, **separate migration**, **optional/excluded**, or **unresolved**.

| Kind | Inspect and resolve |
| --- | --- |
| Code | Python imports, dynamic imports, shared helpers, `UseModules` or HTTP module calls, HTML API calls, template includes and static assets. Follow required shared code deliberately; preserve source folder identity and detect destination filename collisions. |
| FAP | Collections actually read/written, reference fields, embedded structures, parent/detail relationships, and `module_name` data/history/UI modules. A declared module missing from metadata needs classification: verify whether the application actually invokes it, uses a custom business API instead, or expects platform generation. Separate custom-UI functionality from optional generic FAP/history functionality in the supported release scope; do not turn every conventional module name into an invented file requirement. Do not silently drop it or create replacement code as part of export. |
| UI and access | Embedded-page registration, routes, menu placement, language keys, page roles and relevant access configuration. The exporter may derive these from selected code; verify actual `meta.json` content. Check source installation prefixes in override paths and source-specific role names against the target; preserving source metadata is not proof that target navigation or authorization works. Importer support does not prove the exporter included an item. |
| ENV | Actual variable names used by code/templates and whether each is plugin-owned or shared. Record purpose, required/optional status, secret status and safe example. Use targeted metadata queries; never print or bulk export live values. Secret examples remain empty/nonfunctional and must be configured on the target. A shared helper selected by an ENV folder/version value remains a target prerequisite until that exact resolution and compatibility are verified; copying the helper into the application folder alone may not satisfy its URL. |
| Initialization and jobs | Required initialization, seed/config records, schedules and registrations; identify packaged `Initial` behavior and external side effects. Check whether target prerequisites and job recreation are documented. Do not run them during planning. |
| Runtime dependencies | Required platform/plugin versions, Python packages, external services, same-site routes, filesystem assumptions and deployment prefixes. Apply `$yorker-env-portability` when available. Record installation requirements rather than assuming a tar installs runtime libraries. |
| Data and files | Distinguish application definitions, required seed/policy/config data, optional historical/business records and file attachments. Determine whether initialization or runtime defaults recreate each required item. Built-in fallback policy/category definitions can travel with code while administrator overrides remain database records. Distinguish inline/base64 attachments stored in records from platform file URLs and external links; each has a different migration procedure. Inspect ordinary string fields such as account_id, vendor_id and event_id as well as formal schema references: preserve identities or create a source-to-target mapping and update dependent records. Never assume a source account ID exists on another site. A plugin tar does not automatically carry collection records or attached files. Identify the supported separate migration method and ask about data scope only when unresolved. |

Do not modify source tags, FAP ownership, server configuration or dependencies merely to simplify packing. Report needed repairs separately. A required unresolved dependency blocks the claim of a complete release; continue unaffected inspection and produce the gap list. If the user explicitly requests an incomplete archive, label it as incomplete.

## 4. Produce one resolved manifest

Prepare the exact API payload using the current IDs: `name`, `version`, `resources` (`id`, exact `name`, source `plugin`), `fap_ds`, `envs`, `flat`, `expose`. Keep explanatory dependencies and separate migration instructions alongside it, outside the API payload.

For a new release, set `flat=true`, give every entry point and helper a plugin-specific filename prefix, and check for collisions in the target shared directory. Use `flat=false` for a documented need such as keeping code versions side by side, after verifying destination routing. Preserve the recorded mode when inspecting an existing package. For an upgrade that changes mode, follow [deployment-routing.md](deployment-routing.md). Set `expose=false` for a private listing and decide encryption separately.

## 5. Manual page guide

Give the current create-plugin page URL and the following filled-in steps. For each list, include exact identities, expected total and dependencies outside the main tag. Never merely say “search the tag and select all”. If a value is not yet resolved, mark it pending and explain the missing evidence.

| Page step | Required instructions |
| --- | --- |
| Step 1 — Plugin Info | Exact Name and Version; whether **Flat Plugin** and **Private Plugin** are checked, with the reason. |
| Step 2 — Select Codes & Resources | Search term(s), exact filenames and folders to check, exclusions and final unique count. Include shared code outside the tag. |
| Step 3 — Select FAP Collection | Exact collection names and final count; search by collection name if ownership filtering does not find them. |
| Step 4 — Select env | Exact ENV names and safe Example values; separately describe values configured on the target. |
| Step 5 — Save | Reconcile selections and counts, apply/download, then inspect the resulting tar against the manifest. Explain how the downloaded file will be supplied for verification if needed. |

Observed frontend behavior: resource search uses case-insensitive substring matching across name, folder and hashtag; FAP search uses collection name and `pluginName`, so records using `plugin` alone may not match an ownership search. “Select All” toggles the visible subset and preserves selections hidden by other filters. Start from a fresh selection or explicitly clear old selections; compare the final list, not counts alone. Current deployed behavior must be rechecked if the UI changes.

In the observed page, Flat defaults to checked and Private to unchecked. State the desired checkbox values explicitly rather than trusting those defaults. The page omits code names beginning with `logoImg`; if a required resource is unavailable in the UI, report the limitation and the supported alternative, never claim the manual guide produces an equivalent pack.

A page guide is **prepared**, not an exported or verified package. If unsupported data or resources are necessary, include their separate migration steps and owners.

## 6. Direct export and verification

Use the existing export workflow and `inspect_plugin_tar.py`. In addition to structural validity:

- Compare requested resources to both declared and actual files: filename, type, expected tag and source content/checksum where accessible. A stale source ID or same-tag old source must not silently pass. Re-read changed source or rebuild when it changes during export.
- Reconcile FAP definitions, ENV names/examples, embedded pages, language/menu/access metadata and initialization modules against the resolved inventory. Identify missing or unexpected additions; inspect extra content before delivering it.
- Verify no live credentials or unintended private data entered examples or bundled source; report filenames/findings without exposing secret values. Do not silently patch source while packing.
- Keep required separate migrations and target prerequisites with the delivery. Do not treat tar structural validation as dependency or cross-installation validation.

Report the actual verification level: **inventory complete**, **archive verified**, or **target installation verified**. Inventory complete means every required dependency has a supported disposition and no unresolved blockers; explicitly say whether a separate migration is still needed. Target installation verification requires an authorized test on that target with the declared prerequisites and migrations, including pages, APIs, FAP, ENV, access, initialization and jobs. Never claim a self-contained or working cross-site release solely because a download succeeded.

For guide-only delivery, report planned scope, filled page instructions, gaps and verification still pending. For an exported archive, additionally provide the file link, version, checksum, content summary and companion migration/prerequisite instructions. Ask no redundant approval for an already requested export; import retains its separate confirmation gate.
