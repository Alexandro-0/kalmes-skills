# Account and access API

## Account endpoints

```text
GET   base/account
GET   base/account/<account_id>
POST  register
PATCH base/account/<account_id>
POST  force-reset-password
POST  force-delete-account
```

Typical creation body:

```json
{"account":"user@example.com","password":"TEMPORARY","role":"Operator"}
```

Typical role update:

```json
{"role":"Admin"}
```

Force reset:

```json
{"account":"user@example.com","password":"NEW_TEMPORARY"}
```

Known built-in roles include `Day1`, `Reseller`, `SuperUser`, `Admin`, `Operator`, `Kanban`, `SI`, and `Client`; inspect the deployment for custom roles.

Use an authenticated administrator for account writes. Legacy route checks vary by version. Never assume a successful login grants administrative access.

## Permission Sets

**Requires Kalmes 2.1.3 or later.** Check the deployed version in the `message` from `GET {BASE}ping` using the target selected through `$kalmes-connect`. Compare numeric version components (2.1.2 fails, 2.1.3 and 2.1.10 qualify). If older, missing or ambiguous, do not use these fields or helpers. Report the required upgrade or version check. A skills revision does not establish the server version.

### Configure and assign

1. In Service Settings → ROLES → Permission Sets, enter a stable code such as `Production`, add the set and edit its Chinese and English labels. Use a leading ASCII letter followed by letters, digits, underscores or hyphens, up to 64 characters total. Avoid reserved keys `constructor` and `prototype`.
2. Enter **one action code at a time**. Press Enter or click Add code. Remove individual tags with ×. Do not enter comma-separated text. Actions start with an ASCII letter and allow ASCII letters, digits, underscores, dots, colons and hyphens, up to 128 characters. Use unique, case-sensitive codes within a set. Save the page.
3. In Account → Create or Edit, keep one Role and select zero or more Permission Sets. Confirm and reopen the account to verify. Existing accounts without assignments have no additional actions.
4. SuperUser, Reseller and Day1 can maintain definitions. Admin can also assign existing sets to editable accounts. Do not assign to protected SuperUser, Reseller or Day1 accounts.

### API examples

Read the current decoded configuration and target account first. Keep the previous catalog and assignments for rollback. Recheck for concurrent changes before writing. The examples show complete field values. Merge with existing values to preserve unrelated entries.

`PATCH base/config/<config_id>` replaces the catalog field. Changing a shared definition affects every assigned account.

```json
{
  "permission_sets": {
    "Production": {"zh": "生產管理", "en": "Production", "actions": ["report.create", "report.edit"]},
    "Quality": {"zh": "品質管理", "en": "Quality", "actions": ["quality.approve"]}
  }
}
```

`PATCH base/account/<account_id>` replaces the assignment list. Omit `role` to leave it unchanged. The same field is accepted at authenticated account creation.

```json
{"permission_sets": ["Production", "Quality"]}
```

Read back `GET base/account/<account_id>` → `data.permission_sets`. Omit the field to preserve assignments on PATCH. Use `[]` only for an intended full removal. Unknown or duplicate assignments return 400. Removing a set still assigned to an active account returns 409. Review dependencies and obtain explicit authorization before unassigning or deleting. Restore required definitions before restoring previous assignments.

### Effective access

Actions are the union of assigned sets. The example grants `report.create`, `report.edit` and `quality.approve`. Removing Quality revokes `quality.approve` unless another assigned set grants it. There is no automatic administrator bypass in `AccountManager.has_permission(uid, action)`. Existing role, ownership, menu and page restrictions still apply. The menu `action_deny_list` controls paths independently.

For Extra Code see `$kalmes-develop-code` → `references/code-api.md`. Test a permitted action, a denied action, an unauthenticated request and revocation after removing the last grant. Verify the actual protected API and record the target version and results.

## Custom roles and menu access

Patch the config document:

```json
{
  "extra_roles": ["Client", "Maintenance"],
  "language_pack1": {"_Maintenance": "維修人員"},
  "language_pack2": {"_Maintenance": "Maintenance"},
  "mes_menu_accessibility": {
    "category_deny_list": {
      "iot_center": ["Operator", "Kanban"]
    },
    "action_deny_list": [
      {"path": "/config/settings", "roles": ["Operator", "Kanban"]}
    ]
  }
}
```

`category_deny_list` and `action_deny_list` are denial structures. Merge carefully; an omitted role may grant visibility.

## Embedded-page roles

Use:

```text
GET  event/overrdiePage
POST event/overrdiePage
POST event/batchPostEmbeddedPage
```

Page objects contain `roles`. Current frontend combines some privileged default roles with page roles. Verify actual allow/deny behavior with direct navigation and the page's backing APIs.

## Backend authorization

The config mesLogic hook permits config patch for `Reseller`, `Day1`, `SI`, `Admin`, or `SuperUser`, while some frontend settings pages are narrower. Follow the stricter intended policy. Menu and route controls are frontend-facing; each Extra Code API must implement its own role/ownership authorization.
