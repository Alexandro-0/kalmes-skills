# Menu subcategories and category-only moves

## Scope and deployment evidence

Use this workflow for a parent category → subcategory → page menu, or for moving an existing page without changing its identity or connection. These rules were observed in one deployed frontend and an authorized API/UI trial on 2026-12-08. Verify the target deployment's behavior before reusing them; they are not a version-wide API guarantee.

The trial verified desktop parent/subcategory display, collapse/expand, the moved page loading its original content, removal of its old menu entry, and API preservation checks for page ID, `name_key`, `override_path`, `target_url` including query, `roles`, intended `menu_category`, `index`, `visibility`, and in-memory `key16`. It did not establish equality of every server timestamp: the batch endpoint updates management fields such as `updated_at`. The second language was checked through API readback only. Mobile, second-language browser rendering and other roles were not tested. Do not present that evidence as broader acceptance.

## Data model and grouping

`extra_menu.extension` remains a flat array. The observed menu builder does not use a generic `parent_key` or nested `children` field. Use a stable unique full category key with one ASCII dot, such as `production.masterData`.

For a dotted key, the builder overwrites `extension.title` with:

```text
t(key.split('.')[0]) + '.' + t(fullKey)
```

The top and side menus then group the display title by its first ASCII dot. The first segment becomes the parent; all remaining segments form a single child label. Consequently:

- Configure both the parent translation key (`production`) and the full child key (`production.masterData`) in both language packs. Translate the child as its child name only, not `Parent.Child`.
- Editing `extension.title` alone does not reliably change the displayed category. Translation keys control it in this deployment.
- Use one parent and one child level. A deeper key or more dots in a title do not create arbitrary nested menus.
- Inspect existing translation/category keys before choosing a parent. In particular, an existing generic key such as `mes` may already serve another purpose.
- Check translated labels in both packs: distinct parent keys with the same translated parent title can merge into one visual group; duplicated child labels can be ambiguous. Literal ASCII dots in labels can introduce unintended grouping. Resolve accidental collisions before writing.
- Assign each page's `menu_category` to the full child key. The parent is synthesized by grouping; the trial needed no empty parent extension entry.
- Ordinary empty categories are filtered in the observed deployment; its test area has special behavior. Do not create dummy pages or assume an empty category will be visible.

Illustrative additions, not a complete patch body:

```json
{
  "extensionEntry": {
    "key": "production.masterData",
    "title": "資料維護",
    "defaultActive": true
  },
  "language_pack1": {
    "production": "生產管理",
    "production.masterData": "資料維護"
  },
  "language_pack2": {
    "production": "Production",
    "production.masterData": "Master Data"
  }
}
```

Merge the entry into `extra_menu.extension` and merge both label sets into the complete current dictionaries. `extensionEntry` is explanatory, not a config field. A parent label can be shared by several children; do not overwrite or later delete it without checking those uses.

## Ordering and permissions

`extra_menu.ordering` contains full category keys, including each child key. Parent and child group order depends on the sorted categories and their first appearance. Preserve the relative order of unrelated keys and each page's existing `index`. Check the resulting groups rather than assuming a separate parent key controls their order. `defaultActive` is an existing category setting, not a new hierarchy schema; verify actual collapse/expand behavior in the target UI.

Inspect the complete current `mes_menu_accessibility`, including `category_deny_list` and `action_deny_list`, and the selected pages' `roles` before moving them. The observed frontend filters by full category key before grouping. A parent title grants no automatic inheritance to its children.

- For a new destination child, map the source category's denial roles to that child's exact full key. Missing or empty denial entries can broaden visibility; verify their effective meaning in the deployment.
- When combining multiple source categories or using an existing destination, compare every source's denial rules and any destination rules. Do not overwrite destination rules or silently union/intersect incompatible policies. Resolve the requested visibility with the user if the move would change access beyond the authorized scope; separate children can preserve different policies.
- Preserve other category entries, all action/path denial rules and page role lists. Do not remove source rules while other pages still use that source category.
- In the observed ACCESS UI, a checked role means allowed, while `category_deny_list` stores denied roles. Do not reverse this mapping.
- Menu visibility is not server authorization. Use `$kalmes-manage-access` for access changes and check relevant roles and direct routes/backing APIs when applicable. Record any untested access outcomes.

## Read, merge and write through supported APIs

Use the parent skill's connection and activity-attribution rules. Use the config and embedded-page endpoints documented in [ui-api.md](ui-api.md); no Docker, filesystem or direct database fallback for live operations.

1. Read the current config and complete embedded-page list. Identify selected records by stable ID, checking their names/routes to avoid duplicates. Keep the full working state, including connection fields, in memory; save only the non-secret before/after values needed for the intended category/config rollback. Do not persist HTML connection keys or credentials in backups or reports.
2. Check keys, translations, ordering and full-key permission mappings. Build the merged config and page candidates, then review the exact delta before writing. In a category-only submission, the only page-record difference from the fresh source list must be the selected `menu_category`; all other records and fields stay equal, including management fields. Preserve ID, `name_key`, `override_path`, `target_url` and all query selectors, `roles`, `index`, `visibility`, existing `key16` and its corresponding HTML connection. Do not rename routes or normalize a legacy connection. Do not mutate FAP, plugin ownership, Extra Code or business records.
3. Re-read immediately before each write and compare the complete state against the state used to build its payload, including management timestamps and unknown fields. Do not use the post-write exception below to mask pre-write changes. If changed, rebuild from fresh state and review again; do not send the stale full list. This reduces, but does not eliminate, races without server-side conditional writes. If changes keep recurring, stop the write and report the contention instead of repeatedly overwriting.
4. Patch only the affected config fields with `PATCH base/config/<config_id>?skip_reset_unix=true`. Send merged complete `extra_menu`, both language dictionaries and `mes_menu_accessibility` when those objects change, preserving unrelated nested values. Do not assume deep merge, send only the illustrative additions, or replace the whole config. For `enc_val`, follow the verified response-transform or signed-in UI path in `ui-api.md`.
5. Use `POST event/batchPostEmbeddedPage`, matching the deployed editor's verified request envelope and full-list semantics. Submit the current complete list with only the selected categories changed. The trial had no usable generic `base/embeddedPageSettings/<id>` write route; do not invent one. If the batch contract cannot be verified, use the supported editor or report the API limitation.
6. Read both resources back and compare the page list with the submitted candidate by stable page ID, checking record count, uniqueness and the exact ID set. Compare all fields, explicitly including `name_key`, `override_path`, `target_url` including query, `roles`, `menu_category`, `index`, `visibility` and in-memory `key16`. Keep other business/routing fields and unknown fields strict, including unexpected additions or removals. Compare config with its intended merged values, preserving unrelated translations, ordering and access rules. Report secret-bearing field equality only. Config and page writes are separate operations; after a partial failure, inspect what actually succeeded before retrying or rolling back.

### Narrow post-write management-field exception

`batchPostEmbeddedPage` can update server-managed metadata such as `updated_at`. Before treating such a readback difference as expected, establish the exact field/path, affected records and expected update behavior from the deployed contract or a confirmed observation. Permit only those specific management-field differences; do not infer an exemption from a field name, an `_at` suffix, or a projection that silently drops unlisted fields. A normal confirmed timestamp update is not an unrelated business-field mutation, but an unknown field, changed route/query, roles, visibility or connection must still fail comparison. Do not add a field to the exception merely to make a failed comparison pass.

This exception applies only to post-write readback, including rollback readback. It does not permit editing timestamps in the candidate or ignoring a timestamp-only change in the optimistic concurrency check. Record which management differences were expected and which business fields were checked; do not claim whole-record or timestamp equality when only the preservation projection was verified in a previous trial.

## Browser verification and cache

After successful readback, reload the affected UI and check the parent/child labels, order, collapse/expand, absence of duplicate/old entries, and that the selected page and its original direct route still load the expected content. A DOM snapshot may still contain collapsed elements: inspect visibility, layout or computed collapse state instead of treating text presence as proof that collapse failed.

The trial's first reload fetched the new config but retained old menu state; a second reload showed the new menu without another write. On stale display, compare API state with browser state and refresh supported config/cache state. Do not repeat mutations or uploads as a cache workaround, and do not promise exactly two reloads on every version. If supported refresh still leaves stale state, report the discrepancy and investigate within authorized interfaces.

Separate API readback, desktop UI, mobile UI, each language and each tested role in the completion record. API equality for the second language is not proof that its translated grouping renders correctly. Mark checks not performed instead of inheriting coverage from this trial.

## Precise rollback

Read the latest state and reverse only this task's recorded delta. Restore selected pages' original categories by ID while preserving their current other fields and all other pages. If a selected category or config value has since changed from what this task wrote, reconcile that conflict before undoing it; do not overwrite a later user's edit.

Only after confirming no current pages use the added child, remove this task's extension entry, ordering item, child translation keys and child denial entry when still unchanged. Remove a newly introduced parent translation only when no remaining category or other label usage needs it. Restore pre-existing values that this task intentionally changed instead of deleting them. Merge these reversals into the current complete objects/list; never replay an old whole-config or whole-page-list snapshot. Repeat API comparisons and browser checks, and report any retained shared entries or incomplete rollback.

## Offline review scenarios

Use synthetic data for skill review; these cases are not claims of live testing.

| Request or condition | Required decision or observable result |
| --- | --- |
| Move one legacy HTML page under a new child | Only its category changes in the candidate; ID, route, roles, visibility, query selectors and the existing connection pair remain unchanged. |
| Readback changes only a deployment-confirmed `updated_at` field in the expected records and format | Accept the known server update and report it separately; do not claim timestamp equality. |
| Readback adds/removes an unknown field or changes a route/query, role, visibility or connection alongside `updated_at` | Reject the unexpected differences; the management exception must not hide them. |
| A timestamp-like field is not confirmed as server-managed, or a known management update has unexpected behavior | Fail comparison and inspect the deployment contract; do not widen the exception automatically. |
| Only `updated_at` changes before submission, or the candidate edits it itself | Rebuild the stale candidate or reject its extra delta; readback exceptions do not apply. |
| Add two children under one parent | Both full keys have child-only translations in both packs; they group under one translated parent, without an empty parent extension. |
| Request a third category level | Explain the observed one-child-level limit; do not invent a nested schema. |
| Distinct parent keys translate to the same title, or labels contain ASCII dots | Detect accidental merging/splitting in both languages and resolve the labels before writing. |
| Insert a child among interleaved categories | Review first-appearance grouping; preserve unrelated key order and page indices. |
| Source denies a role but destination has different rules | Compare full-key access and page roles; do not infer inheritance or silently change destination visibility. |
| Another editor changes a page between snapshot and submission | Refresh and rebuild the complete list; preserve that edit and stop if contention continues. |
| API reads back correctly but menu stays old; collapsed text appears in DOM | Refresh supported state without another mutation; verify visual/computed collapse and actual page loading. |
| Rollback after another page starts using the new child | Restore selected pages where still applicable; retain the used category and shared labels/rules. |
| Empty category or API-only second-language check | Do not add dummy content or claim UI/role/mobile verification that did not occur. |
