# UI, menu, and language API

## Contents

1. Config
2. Branding: system name and logo
3. Menu structure
4. Embedded pages
5. Languages

## Config

```text
GET   base/config
GET   base/config/<config_id>
PATCH base/config/<config_id>
PATCH base/config/<config_id>?skip_reset_unix=true
PATCH base/config/<config_id>/embedded/<key>
```

Use a Bearer JWT. Current config list responses may contain encrypted `enc_val` intended for the frontend. Prefer the signed-in UI's supported config path when needed. An API helper may transform an authorized response only after verifying the deployed frontend's actual response-transform contract; keep the response and decoded config in memory. Do not guess decryption material, read browser sessions for secrets, or assume a helper from another deployment works unchanged. If the response cannot be read through a verified path, stop that API operation and use the supported signed-in UI. Never commit response dumps, private config backups or frontend bundles to a skill repository.

## Branding: system name and logo

The displayed system name is `config.mes.manufacture_name`. The active logo resource URL is `config.mes.logo`. Do not confuse the system name with `language_pack1.mes` or `language_pack2.mes`, and do not confuse the logo with `theme.header_icon`, which is a header color/value in the current UI.

For a display-only identity lookup, use:

```http
GET {BASE}event/signin/page_url
```

Read `data.title` as the displayed system name and `data.logo` as the active logo reference. This endpoint does not expose the complete config and does not authorize a subsequent write.

### Inputs and backup

Before changing branding, require:

- the desired system name;
- a logo image when replacing the logo;
- confirmation of the target environment.

Read the current config and preserve the complete `mes` object, especially the previous `manufacture_name` and `logo`. A URL/password/account is mandatory under the parent skill's connection rule. Do not download or upload branding through an unauthenticated legacy path.

### Upload the logo

Use the resource endpoint with a Bearer JWT:

```http
POST {BASE}event/files
Authorization: Bearer <JWT>
Content-Type: multipart/form-data

file=<image bytes; filename="logoImg.png">
```

The current frontend renames the selected file to `logoImg.png`. The backend config-pack export also identifies the system logo resource by that name. Prefer a valid PNG, preserve aspect ratio and transparency as required, and validate file signature, size, and rendering because the backend's upload validation is limited.

Typical response:

```json
{
  "status": true,
  "message": "Upload success",
  "data": {
    "urls": [
      {
        "url": "event/files/GENERATED_FILENAME.png",
        "filename": "logoImg.png"
      }
    ]
  }
}
```

Use `data.urls[0].url` as the new `mes.logo`. Record the returned resource ID/URL so an orphan upload can be cleaned up by exact identity if the config patch fails.

### Patch branding

Merge changes into the complete current `mes` object, then patch config:

```http
PATCH {BASE}base/config/<config_id>?skip_reset_unix=true
Authorization: Bearer <JWT>
Content-Type: application/json
```

Conceptual body:

```json
{
  "mes": {
    "manufacture_type": "EXISTING_VALUE",
    "manufacture_name": "New System Name",
    "logo": "event/files/GENERATED_FILENAME.png",
    "other_existing_mes_fields": "PRESERVE_THEM"
  }
}
```

Do not send a literal placeholder or replace `mes` with only `manufacture_name` and `logo`. If changing only the name, keep the current logo. To restore the built-in fallback logo, set `mes.logo` to `null`; this changes the reference but does not automatically delete the uploaded resource.

### Verify branding

Check the public sign-in configuration response without treating it as authorization evidence:

```http
GET {BASE}event/signin/page_url
```

Expected branding fields:

```json
{
  "data": {
    "logo": "event/files/GENERATED_FILENAME.png",
    "title": "New System Name"
  }
}
```

Then verify in an authenticated browser:

- sign-in page or sign-in modal logo and title;
- Navbar/sidebar and default-page logo;
- displayed system name and browser document title;
- browser favicon, which also uses the configured logo in current pages;
- desktop and mobile rendering, transparent background, aspect ratio, and cache refresh.

If the new value is stale, reload supported config state and browser cache before repeating mutations. Do not upload duplicate files as a cache workaround.

### Roll back branding

Patch the saved complete `mes` object or at least its verified previous `manufacture_name` and `logo` while preserving all other fields. Re-run the sign-in response and authenticated UI checks. Delete a newly uploaded orphan resource only by exact ID/URL, only when the user authorizes deletion, and only after confirming no config or page references it.

## Menu structure

Relevant config shape:

```json
{
  "extra_menu": {
    "ordering": [
      "data",
      "manufacture",
      "iot_center",
      "custom-category"
    ],
    "extension": [
      {
        "key": "custom-category",
        "title": "Custom Category",
        "defaultActive": true
      }
    ]
  }
}
```

Built-in and deployment-specific category keys must be discovered. Preserve all unrelated entries when patching.

For a parent/subcategory menu or a category-only page move, use [menu-hierarchy.md](menu-hierarchy.md). The observed frontend groups a flat extension list using translated titles and dotted keys; this is not a general nested `children` schema or a cross-version guarantee.

## Embedded pages

```text
GET  event/overrdiePage
POST event/overrdiePage
POST event/batchPostEmbeddedPage
```

The misspelling `overrdiePage` is part of the contract.

For a category-only move, the verified deployment uses `POST event/batchPostEmbeddedPage` with the current complete page list in the editor's verified request shape. Re-read before writing and reject stale snapshots. In the submitted candidate, change only the selected record's `menu_category` and preserve every other field and record. This endpoint can update server-managed fields such as `updated_at`: allow those readback differences only when their exact fields and update behavior have been confirmed for the deployment. Do not broadly exclude timestamps or unknown fields, or apply this readback exception to pre-write concurrency checks. Do not guess a generic `base/embeddedPageSettings/<id>` write route; it was not available in the observed deployment. See [menu-hierarchy.md](menu-hierarchy.md) for concurrency, verification and rollback.

The following HTML identity and key rules apply to page registration, HTML implementation and explicitly scoped repairs. They do not authorize rewriting a legacy page or connection while changing only its category.

For a new embedded page whose `target_url` points to a Kalmes Extra Code HTML preview route, or a connection being repaired, `key16` is mandatory and must use the same fixed 16-character value used by the Extra Code HTML metadata:

```text
aigencodeskalmes
```

Typical page body for HTML in the shared directory:

```json
{
  "name_key": "MaintenanceHtml",
  "override_path": "/MaintenanceHtml",
  "target_url": "/api/extracode/html/preview/MaintenanceHtml",
  "roles": ["Maintenance"],
  "menu_category": "maintenance",
  "key16": "aigencodeskalmes",
  "index": 10
}
```

Mandatory rules when registering or repairing Extra Code HTML embedded pages:

- For versioned-directory HTML, select its actual installed folder with `plugin=<folder>` in the preview target. Use the destination's verified stored-target/prefix convention and preserve other required query parameters. Keep folder selection separate from `name_key` and `override_path`; follow `$kalmes-transfer-plugin` -> `references/deployment-routing.md` for both modes and HTML-to-API propagation. Read back the target after import or update because rebuilding a URL can drop the selector.

- For `MaintenanceHtml.py`, use `name_key: "MaintenanceHtml"` and a preview URL whose path ends in `/MaintenanceHtml` before any query; use the deployment's verified route prefix. Strip only the final `.py` and preserve exact case. This is required by the current plugin exporter, even when a mismatched page renders correctly via `target_url`.
- Read back the code filename, `name_key`, `override_path`, preview target and both language-pack keys after registration. The filename with only the final `.py` removed, `name_key`, final `override_path` segment, preview module name and both language-pack keys must match exactly, including case.
- Set `override_path` to `/<name_key>` or `<verified deployment prefix>/<name_key>`; only the deployment prefix may differ. For `boshiQualityMonitorPage.py` under `/kalmes`, use `/kalmes/boshiQualityMonitorPage`, never `/kalmes/boshi-quality-monitor`. Menu category and display text may differ. When repairing an existing route, update the original page record and migrate affected menu links/references within the authorized scope. The current plugin importer rebuilds `override_path` from the destination prefix plus `name_key`, and rebuilds `target_url` for newly inserted pages. Inventory legacy routes before transfer and verify the destination prefix, exact filename stem and navigation afterward.

- Send `"key16": "aigencodeskalmes"` when creating the embedded-page record or implementing/repairing its HTML connection.
- Never treat `key16` as optional for a Kalmes Extra Code HTML target.
- Never send `null`, an empty string, `OPTIONAL_HTML_SHARED_SECRET`, or a random/generated value.
- `key16` must match the corresponding Extra Code HTML `random_secrete`, which is also fixed to `aigencodeskalmes`.
- For a legacy connection repair, coordinate the embedded-page value and corresponding HTML metadata together. For a category-only move, preserve the existing pair unchanged, even if it differs from the convention.
- Do not expose `key16` in reports or user-facing HTML content.

Determine whether `roles` is an allow-list for the target deployment and test both access outcomes.

## Languages

Update both packs in one controlled config patch:

```json
{
  "language_pack1": {
    "MaintenanceHtml": "設備保養"
  },
  "language_pack2": {
    "MaintenanceHtml": "Maintenance"
  }
}
```

Merge keys into current packs; do not replace the entire dictionaries with a partial object unless the endpoint performs a verified deep merge.

Reset default language pack:

```text
POST event/language/resetDefault
{}
```

Reset sign-in override:

```text
POST event/signin/resetPage
{}
```

Both resets require confirmation and a rollback copy.
