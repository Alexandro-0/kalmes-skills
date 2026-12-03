# Kalmes test, release, and rollback reference

## Test matrix

For every changed API, record method/path, acting role, request category, expected HTTP status/body, observed result, and cleanup.

Select the required categories for the affected surfaces and their dependencies. For a production release, include the applicable release gates and a post-release smoke test.

- readiness and valid/invalid login;
- happy-path create/read/update and safe repeat;
- malformed JSON, missing field, invalid ID, duplicate, and not found;
- missing JWT, invalid JWT, allowed role, denied role, and ownership mismatch;
- file type/size/name and authorized download;
- HTML loading, API error display, translation switch, menu route, and direct URL;
- external timeout/non-2xx response;
- scheduled function repeatability and duplicate job registration;
- FAP definition round-trip, relationship integrity, backing-data preservation, and definition-retirement rollback;
- rollback restoration and removal of newly created references.

Avoid destructive tests on production. Use tagged temporary records and remove them only after verifying exact IDs.

## Source version APIs

```text
GET  extraCode/live/<filename>
POST extraCode/upload/<filename>?manual=1
GET  extracode/codeVersion/<filename>
GET  extracode/codeHistory/<history_name>
```

Capture the current source/version before upload. After upload, read it back and run contract tests. Roll back using the verified previous source rather than reconstructing it from memory.

## Config backup and import

```text
GET  event/config/pack
POST event/config/pack          multipart file
```

Config pack download is restricted to `Day1` in current server code; upload requires JWT but is a high-privilege operation. Never import merely to inspect a pack. Require explicit confirmation and verify target environment identity.

For smaller UI/access changes, save the exact original config fields and embedded-page objects instead of relying only on a full pack.

## Plugin packaging and activation

Use `$kalmes-transfer-plugin` to export, preflight, import, and verify plain or encrypted plugin tar packages. Treat import as a high-impact, non-transactional mutation that can overwrite code and definitions and automatically execute packaged `Initial` modules. Require an immutable version, non-secret package content, exact target backups, explicit confirmation, checksum evidence, read-back verification, and tested rollback.

For HTML/API plugins, use that skill's `references/deployment-routing.md` acceptance scenarios. Default new releases to `flat=true`; verify shared destination metadata, plugin-prefixed code/helper filenames, same-name collisions and backups, and absence of stale application folder selectors. Test the first HTML load in a fresh authorized non-production process without calling the API first, then its API calls. For upgrades, verify that already-running processes use the new helper code, and account for obsolete files and rollback. For a documented `flat=false` exception, verify the complete versioned routing contract. Verify first-install versus existing-page update behavior in either mode. Inspect page startup calls before opening it: activation may write data. Versioned code folders do not by themselves isolate Collections or make switching back a data rollback.

## Rollback order

Prefer this dependency-aware sequence:

1. Stop traffic or disable navigation to the new page.
2. Prevent new scheduled executions; use the verified `kalmesSchedulerApi` only when deployed and authorized, otherwise restore/remove the registering Initial code and restart only through the deployment's approved process.
3. Restore API/HTML/module source versions.
4. Restore embedded-page and menu/access/language config.
5. Restore data only when schema and code compatibility are established.
6. Remove newly uploaded resources and test records by exact ID if safe and requested.
7. Re-run readiness, authentication, old-feature smoke, and access tests.

## Security release notes

The repository documents legacy sensitive routes with insufficient authorization. A passing UI test is not a security test. Record server-side 401/403 evidence. Do not treat public register, hard account deletion, public source download, or JWT-only high-privilege operations as acceptable policy; report and contain them.
