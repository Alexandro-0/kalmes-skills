# Extra Code API and contracts

Use `{BASE}` for the configured API root and a Bearer JWT for protected calls.

## Metadata and source lifecycle

```text
GET   extracode/codeuploader?visibility=v
POST  extracode/codeuploader                         multipart file
PATCH extracode/codeuploader/<id>                    metadata/visibility, including hashTag
POST  extraCode/code                                 create from template
GET   extraCode/live/<filename>?plugin=<folder>      read source
POST  extraCode/upload/<filename>?manual=1           save/update source
GET   extracode/codeVersion/<filename>
GET   extracode/codeHistory/<history_name>
POST  extracode/run/<filename>
```

`POST extraCode/code` requires JWT and a `pro` or `premium` license.

For plugin development, `hashTag` is required by the skill even where optional in the server schema. Resolve the canonical tag once per plugin and reuse it throughout the session. The `inventory_tools` value below is an example, not a literal tag for other applications. Preserve an existing tag's spelling and any additional tags.

Typical body for non-HTML types:

```json
{
  "name": "FeatureApi.py",
  "type": "API",
  "hashTag": "inventory_tools"
}
```

For `Html`, the fixed 16-character shared secret is mandatory:

```json
{
  "name": "FeatureHtml.py",
  "type": "Html",
  "random_secrete": "aigencodeskalmes",
  "hashTag": "inventory_tools"
}
```

After creating or uploading source, read `extracode/codeuploader?visibility=v`, resolve the exact metadata ID by filename and folder, and verify its `hashTag`. If source upload did not persist the tag, use the metadata endpoint rather than assuming arbitrary source-upload fields are accepted:

```http
PATCH {BASE}extracode/codeuploader/<EXACT_METADATA_ID>
Authorization: Bearer <JWT>
Content-Type: application/json

{"hashTag": "inventory_tools"}
```

The example assumes a single tag. When existing additional tags are present, preserve them in the payload. Read metadata back after PATCH; never change visibility or unrelated fields to set a tag. Read-only inspection does not authorize this mutation.

Supported template types are `API`, `Html`, `Initial`, and `Others`. Source read/write has additional license constraints in current backend behavior. Treat HTTP 403 as a license or authorization boundary, not a reason to seek a bypass.

### Mandatory Html secret contract

For every Extra Code item whose type is `Html`, use:

```text
random_secrete = "aigencodeskalmes"
```

The value `aigencodeskalmes` is exactly 16 ASCII characters.

This rule applies to both creating and updating HTML:

- When creating an `Html` item with `POST extraCode/code`, include `"random_secrete": "aigencodeskalmes"`.
- When saving or updating `Html` source with `POST extraCode/upload/<filename>?manual=1`, include the same `random_secrete` value together with `code`.
- Never omit the field for an `Html` write.
- Never use `null`, an empty string, `HTML_SHARED_SECRET_IF_NEEDED`, another placeholder, or a randomly generated value.
- If an existing `Html` item has no secret or a different secret, normalize its metadata to `aigencodeskalmes` as part of the HTML update using the supported metadata/source write path.
- If the page is also registered through the embedded-page API, `key16` must be `aigencodeskalmes` so the Extra Code HTML and embedded-page records use the same value.
- Do not place this fixed routing key inside the HTML/JavaScript source unless another explicit backend contract requires it.

Example HTML source update:

```http
POST {BASE}extraCode/upload/FeatureHtml.py?manual=1
Authorization: Bearer <JWT>
Content-Type: application/json
```

```json
{
  "code": "<UPDATED_HTML_SOURCE>",
  "random_secrete": "aigencodeskalmes"
}
```

After the write, read the source/metadata back and verify that the HTML item still uses `aigencodeskalmes`.

## Quick prototype generation

For a basic collection page/history generated from Builder templates, use [quick-build.md](quick-build.md). Its `POST extraCode/overrideCode` contract uses `filename` **without** `.py` and the fixed HTML routing value under `secrete`; this differs from `name`/`random_secrete` above. Metadata and source reads still use names **with** `.py`. Source saving, settings saving and hashtag verification are separate operations, not one atomic generation API. Some servers wrap raw HTML into a Python renderer; use the shared helper's AST/literal-content comparison and retain the full persisted-module hash rather than comparing the entire wrapper with raw HTML.

## Runtime API routes

For a file `FeatureApi.py`, the route name is normally `FeatureApi`:

```text
GET|POST|PATCH|DELETE extracode/FeatureApi
GET|POST|PATCH|DELETE extracode/FeatureApi/<resource_id>
```

The module must expose:

```python
import sys
sys.path.append('./extraCode')

def invoke(method, query_param, data, header, resource_id=None, uid=None):
    return 200, {"message": "success", "data": {}}
```

Optional authorization hook:

```python
def customize_authorization(method, query_param, data, header, resource_id=None):
    return True
```

The handler loads code dynamically and may use the hook to permit or deny. Implement explicit allow/deny logic and test it. Validate `method`, payload, IDs, role/ownership, and exception behavior inside the module.

## HTML

```text
GET extracode/html/preview/<name>
GET|POST|PATCH|DELETE extracode/html/preview/api/<api_name>[/<resource_id>]
```

An Html module returns a Flask response from `invoke`. Escape untrusted content, use authenticated APIs, restrict parent-window messaging, and do not embed credentials or JWTs in static HTML. Register the displayed application route separately through embedded-page APIs.

All HTML create/update operations must follow the mandatory `random_secrete = "aigencodeskalmes"` contract above.

## Initial and schedule

Run an Initial file explicitly with:

```text
POST extracode/run/<filename>
```

The endpoint imports the file and calls parameterless `invoke()`. It executes arbitrary code; require confirmation on production.

Scheduler pattern:

```python
import JobListener

def invoke():
    def event():
        pass

    JobListener.add_cron_job(
        "feature-overdue-daily",
        event,
        hour=23,
        minute=59,
        misfire_grace_time=60,
    )
    # Or add_interval_job(job_id, event, seconds=..., misfire_grace_time=60)
```

Use deterministic job IDs and functions safe for retries. The server starts Initial code during initialization. Avoid destructive work directly in initialization; register jobs or perform idempotent setup.

## Modules

Create shared code as `Others`, then import and reload it from API/Html/Initial code where hot editing is expected:

```python
import importlib
import FeatureModule
importlib.reload(FeatureModule)
```

Do not expose a module as an HTTP API unless it implements the API contract intentionally.

## High-risk legacy behavior

Some source download/preview routes are less protected than their write routes. Always authenticate anyway. Never use a public legacy route to retrieve code without authorization. Path components must be controlled and must not contain traversal sequences.
