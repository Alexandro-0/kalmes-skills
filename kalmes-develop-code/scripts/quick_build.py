#!/usr/bin/env python3
"""Preview or generate a basic Kalmes data page and history from server templates.

Standard library only. Default mode reads; --apply performs source/config writes.
Credentials are accepted from a named environment variable or a hidden prompt.
"""

import argparse
import ast
import getpass
import hashlib
import json
import os
import re
import ssl
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlsplit
from uuid import UUID
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener


HTML_KEY = "aigencodeskalmes"
IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,99}\Z")
TAG = re.compile(r"#?[A-Za-z0-9_-]+\Z")
SPECS = {
    "dataApi": ("DataApi", "API", "DataflowManagement0.0.1", "dataflowMngApi", "datamngApi.code"),
    "dataPage": ("DataPage", "Html", "DataflowManagement0.0.1", "dataflowMngPage", "datamngPage.code"),
    "dataHistoryApi": ("DataHistoryApi", "API", "History-basic0.0.1", "historyApi", "historyTemplateApi.code"),
    "dataHistoryPage": ("DataHistoryPage", "Html", "History-basic0.0.1", "historyPage", "historyTemplatePage.code"),
}
PARAMETERS = {
    "dataApi": {"COL_DATAFLOW": "{collection}"},
    "dataPage": {"DATAFLOW_API": "{collection}DataApi"},
    "dataHistoryApi": {"COL_SOURCE": "{collection}", "SHOW_INCREASE": "[]", "REDIRECT_PAGE_URL": "{}"},
    "dataHistoryPage": {"HISTORY_API": "{collection}DataHistoryApi", "ENABLE_NAVIGATE": "enable", "NAVIGATE_PAGE_URL": "{collection}DataPage:id"},
}
# Builder stores this as NAVIGATE_PAGE_URL, while some shipped history-page
# templates use NAVIGATE_PAGE_ENDPOINT. Keep storage spelling, adapt replacement.
ALIASES = {"dataHistoryPage": {"NAVIGATE_PAGE_URL": "NAVIGATE_PAGE_ENDPOINT"}}
PAGE_SESSION_BOOTSTRAP = """// Compatibility: the current frontend may key its session by project + API port.
    function getPageToken() {
      try {
        const project = window.location.pathname.split('/').filter(Boolean)[0] || '';
        const session = JSON.parse(localStorage.getItem(project + window.location.port) || '{}');
        if (session && typeof session.iframe_token === 'string' && session.iframe_token.trim()) {
          return session.iframe_token;
        }
      } catch (error) {}
      return getToken();
    }
    const token = getPageToken();"""


class Failure(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise Failure("Redirect refused; verify the configured Kalmes URL")


def digest(source):
    return hashlib.sha256(source.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def generated_source_matches(saved, expected, code_type):
    if digest(saved) == digest(expected):
        return True
    if code_type != "Html":
        return False
    # Some deployments persist raw HTML inside a Python rendering module.
    # Inspect its literal content without importing/executing downloaded code.
    try:
        tree = ast.parse(saved)
        assignments = [node for node in tree.body if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign))
                       and any(isinstance(target, ast.Name) and target.id == "html_content"
                               for target in (node.targets if isinstance(node, ast.Assign) else [node.target]))]
        if len(assignments) != 1 or not isinstance(assignments[0], ast.Assign):
            return False
        html = ast.literal_eval(assignments[0].value)
    except (SyntaxError, ValueError, TypeError, RecursionError):
        return False
    return isinstance(html, str) and digest(html.strip("\r\n")) == digest(expected.strip("\r\n"))


def adapt_page_session(code):
    marker = "const token = getToken();"
    if code.count(marker) != 1:
        raise Failure("Review template token initialization before session compatibility adaptation")
    return code.replace(marker, PAGE_SESSION_BOOTSTRAP)


def prepare_language_pack(language_pack):
    """Mirror FAP UI defaults, preserving existing translations and custom keys."""
    if language_pack is None:
        language_pack = []
    if not isinstance(language_pack, list):
        raise Failure("Collection languagePack must be a list")
    defaults = json.loads((Path(__file__).resolve().parent.parent / "assets" / "fap-language-defaults.json").read_text(encoding="utf-8"))
    merged = []
    by_key = {}
    for row in language_pack:
        if not isinstance(row, dict) or not isinstance(row.get("key"), str) or not row["key"]:
            raise Failure("Invalid languagePack entry")
        if row["key"] in by_key:
            raise Failure("Duplicate languagePack key; resolve translations before generation")
        copied = dict(row)
        merged.append(copied)
        by_key[row["key"]] = copied
    added, filled = [], []
    for default in defaults:
        key = default["key"]
        if key not in by_key:
            copied = dict(default)
            merged.append(copied)
            by_key[key] = copied
            added.append(key)
        else:
            for field in ("name", "name2"):
                value = by_key[key].get(field)
                if value is not None and not isinstance(value, str):
                    raise Failure("Standard languagePack labels must be text")
                if value is None or not value.strip():
                    by_key[key][field] = default[field]
                    filled.append(key + "." + field)
    return merged, {"added_keys": added, "filled_fields": filled, "needs_update": merged != language_pack}


def embedded_rows_match(actual, expected):
    """Allow only server-assigned embedded IDs absent from a submitted row."""
    if not isinstance(actual, list) or len(actual) != len(expected):
        return False
    assigned = set()
    for saved, proposed in zip(actual, expected):
        if not isinstance(saved, dict) or not isinstance(proposed, dict):
            return False
        normalized = dict(saved)
        if "id" in normalized:
            identity = normalized["id"]
            if not isinstance(identity, str) or not identity or identity in assigned:
                return False
            assigned.add(identity)
            if "id" not in proposed:
                normalized.pop("id")
        if normalized != proposed:
            return False
    return True


def checked(value):
    if isinstance(value, dict):
        if value.get("status") is False or value.get("success") is False or value.get("error"):
            raise Failure("Kalmes reported an unsuccessful operation")
        message = str(value.get("message", "")).lower()
        if re.search(r"\b(error|failed|failure|forbidden|unauthorized)\b", message):
            raise Failure("Kalmes reported an unsuccessful operation")
    return value


def records(value):
    checked(value)
    data = value.get("data") if isinstance(value, dict) else None
    if not isinstance(data, list) or not all(isinstance(row, dict) for row in data):
        raise Failure("Expected a record list; inspect this deployment's API contract")
    for key in ("total", "total_count", "totalCount"):
        total = value.get(key)
        if isinstance(total, int) and total > len(data):
            raise Failure("Inventory is paginated; obtain a complete inventory before generating")
    return data


def source_text(value):
    checked(value)
    if isinstance(value, dict):
        value = value.get("data")
        if isinstance(value, dict):
            value = value.get("code") or value.get("source_code") or value.get("source")
    if not isinstance(value, str) or not value.strip():
        raise Failure("Source endpoint did not return non-empty text")
    return value


def version_references(value):
    """Keep recovery identifiers, never historical source or session metadata."""
    checked(value)
    data = value.get("data", []) if isinstance(value, dict) else []
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list):
        return []
    fields = ("id", "name", "filename", "fileName", "version", "history_name", "created_at", "created_at_format")
    return [{k: row[k] for k in fields if k in row and isinstance(row[k], (str, int, float))}
            for row in data if isinstance(row, dict)]


def reject_credentials(source):
    # A conservative guard, not a substitute for reviewing current source.
    if re.search(r"eyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", source):
        raise Failure("Source may contain a JWT; review it before backup or generation")
    if re.search(r"(?i)(?:api[_-]?key|password|access[_-]?token|authorization)\s*[:=]\s*['\"][^'\"\r\n]{12,}['\"]", source):
        raise Failure("Source may contain credentials; review it before backup or generation")


def add_activity_arguments(parser):
    parser.add_argument("--agent", required=True, help="Actual agent name")
    parser.add_argument("--run-id", required=True, help="Task UUID shared across preview and apply")


def activity_headers(agent, run_id):
    if not agent or not re.fullmatch(r"[\w. /:@+\-]{1,160}", agent) or not agent.strip():
        raise Failure("Provide a valid --agent identifier")
    try:
        task = UUID(run_id or "")
    except ValueError:
        raise Failure("Provide the task UUID with --run-id") from None
    return {"X-Kalmes-Agent": quote(agent.strip(), safe=""),
            "X-Kalmes-Skill": "kalmes-develop-code", "X-Kalmes-Run-Id": str(task)}


def plugin_label(plugin):
    if not plugin:
        return ""
    if not isinstance(plugin, str) or not re.fullmatch(r"[\w. /:@+\-]{1,160}", plugin) or not plugin.strip():
        raise Failure("Invalid activity plugin identifier")
    return quote(plugin.strip(), safe="")


class Client:
    def __init__(self, base, api_key, allow_local_self_signed=False):
        parsed = urlsplit(base)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise Failure("Use an HTTPS API URL without credentials, query, or fragment")
        project_match = re.fullmatch(r"/([A-Za-z_][A-Za-z0-9_]{0,99})/api/?", parsed.path)
        if not project_match:
            raise Failure("Use /<project>/api/; prefixed project paths require deployment-specific review")
        self.base = base.rstrip("/") + "/"
        self.project = project_match.group(1)
        context = ssl.create_default_context()
        if allow_local_self_signed:
            if parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
                raise Failure("The self-signed exception is restricted to loopback hosts")
            context = ssl._create_unverified_context()
        self.opener = build_opener(NoRedirect(), HTTPSHandler(context=context))
        self.activity = {}
        self.plugin_hint = self.plugin = ""
        self.api_key = api_key
        self.token = ""

    def close(self):
        self.api_key = ""
        self.token = ""

    def login(self):
        response = self.request("POST", "login/api-key", {"api_key": self.api_key}, authenticated=False)
        self.token = response.get("data", {}).get("token", "")
        if not isinstance(self.token, str) or not self.token:
            raise Failure("API key login did not return a token")

    def connect(self):
        ping = self.request("GET", "ping", authenticated=False)
        if not isinstance(ping, dict) or ping.get("ready") is False:
            raise Failure("Kalmes is not ready")
        self.login()

    def request(self, method, path, body=None, authenticated=True, refresh=True):
        if path.startswith("/") or "://" in path or ".." in path or "#" in path or "\\" in path:
            raise Failure("Refused an unsafe API path")
        headers = {"Accept": "application/json, text/plain"}
        if authenticated:
            if not self.token:
                raise Failure("An authenticated session is required")
            if not self.activity:
                raise Failure("Missing task attribution")
            headers.update(self.activity)
            if self.plugin and not (isinstance(body, dict) and body.get("plugin")):
                headers["X-Kalmes-Plugin"] = self.plugin
            headers["Authorization"] = "Bearer " + self.token
        if body is not None:
            headers["Content-Type"] = "application/json"
        req = Request(self.base + path, data=None if body is None else json.dumps(body).encode("utf-8"), headers=headers, method=method)
        try:
            with self.opener.open(req, timeout=30) as response:
                text = response.read().decode("utf-8")
        except HTTPError as exc:
            if exc.code == 401 and method == "GET" and authenticated and refresh:
                self.login()
                return self.request(method, path, body, refresh=False)
            # Mutation outcomes can be uncertain; never replay a write.
            raise Failure(f"{method} failed with HTTP {exc.code}; no mutation retry was attempted") from None
        except (URLError, OSError, UnicodeError):
            raise Failure(f"{method} transport failed; inspect state before retrying any write") from None
        try:
            return checked(json.loads(text))
        except json.JSONDecodeError:
            if method != "GET":
                raise Failure("Write returned non-JSON data; inspect state before retrying") from None
            return text


def metadata(client):
    active = records(client.request("GET", "extracode/codeuploader?visibility=v"))
    hidden = records(client.request("GET", "extracode/codeuploader?visibility=h"))
    merged = {}
    for row in active + hidden:
        row_id = row.get("id")
        if not row_id:
            raise Failure("Code metadata has no stable ID")
        merged[row_id] = row
    return list(merged.values())


def existing_code(inventory, filename):
    matches = [r for r in inventory if r.get("name") == filename]
    if len(matches) > 1:
        raise Failure(f"Ambiguous filename across metadata records: {filename}")
    if not matches:
        return None
    item = matches[0]
    if item.get("folder") not in (None, "") or item.get("visibility", "v") != "v":
        raise Failure(f"Packaged/folder or retired target requires manual review: {filename}")
    return item


def tags_for(item, canonical):
    old = (item or {}).get("hashTag") or ""
    if not isinstance(old, str):
        raise Failure("Unsupported hashtag metadata format")
    tags = old.split()
    if tags and canonical not in tags:
        raise Failure("Existing code has another ownership tag; resolve ownership before overwriting")
    return " ".join(dict.fromkeys(tags + [canonical]))


def setting_for(settings, name):
    matches = [s for s in settings if s.get("settingName") == name]
    if len(matches) > 1:
        raise Failure(f"Duplicate template settings: {name}")
    return matches[0] if matches else None


def parameters(kind, collection, setting):
    result = {key: value.format(collection=collection) if "{collection}" in value else value for key, value in PARAMETERS[kind].items()}
    if setting:
        if not setting.get("id"):
            raise Failure("Existing template setting has no ID")
        for key in result:
            value = setting.get(key)
            if not isinstance(value, str):
                raise Failure(f"Existing setting is missing a text parameter: {key}")
            if key in {"COL_DATAFLOW", "DATAFLOW_API", "COL_SOURCE", "HISTORY_API"} and value != result[key]:
                raise Failure(f"Existing setting points to a different collection/API: {key}")
            result[key] = value
    if "SHOW_INCREASE" in result:
        try:
            increase = ast.literal_eval(result["SHOW_INCREASE"])
            redirects = ast.literal_eval(result["REDIRECT_PAGE_URL"])
        except (ValueError, SyntaxError):
            raise Failure("History settings must contain literal lists/dictionaries") from None
        if not isinstance(increase, list) or not all(isinstance(k, str) and IDENTIFIER.fullmatch(k) for k in increase):
            raise Failure("Invalid history increase columns")
        if not isinstance(redirects, dict) or not all(isinstance(k, str) and IDENTIFIER.fullmatch(k) and isinstance(v, str) for k, v in redirects.items()):
            raise Failure("Invalid history redirect settings")
        # Re-encode literals so stored text cannot inject executable Python.
        result["SHOW_INCREASE"] = repr(increase)
        result["REDIRECT_PAGE_URL"] = repr(redirects)
    if "ENABLE_NAVIGATE" in result and result["ENABLE_NAVIGATE"] not in {"enable", "disable"}:
        raise Failure("Unsupported history navigation setting")
    if "NAVIGATE_PAGE_URL" in result and re.search(r"[\x00-\x20'\"`<>\\]", result["NAVIGATE_PAGE_URL"]):
        raise Failure("Unsafe history navigation value")
    return result


def build_plan(client, collection, canonical, outputs, definition_override=None):
    if not IDENTIFIER.fullmatch(collection) or not TAG.fullmatch(canonical):
        raise Failure("Use a stable collection identifier and one canonical hashtag")
    if not outputs or any(kind not in SPECS for kind in outputs):
        raise Failure("Select at least one supported output")
    # Always deploy APIs before pages, regardless of CLI argument ordering.
    outputs = [kind for kind in ("dataApi", "dataHistoryApi", "dataPage", "dataHistoryPage") if kind in outputs]
    client.plugin = client.plugin_hint
    if definition_override is None:
        definitions = records(client.request("GET", "extracode/dataManagementConfigApi?" + urlencode({"collectionName": collection})))
        definitions = [r for r in definitions if r.get("collectionName") == collection]
    else:
        # Prospective read-only preview. apply_plan still verifies a real stored definition.
        definitions = [definition_override] if definition_override.get("collectionName") == collection else []
    if len(definitions) != 1:
        raise Failure("Expected exactly one existing collection definition")
    definition = definitions[0]
    owner = plugin_label(definition.get("plugin"))
    if client.plugin and owner and client.plugin != owner:
        raise Failure("Activity plugin does not match collection ownership")
    client.plugin = owner or client.plugin
    if definition.get("type") != "dataflow" or definition.get("parentWorkflow") or definition.get("childrenProcedure") or any(c.get("type") in {"sheet", "redirect"} for c in definition.get("columns", [])):
        raise Failure("Quick build supports a standalone dataflow only; use the existing development workflow for relationships")
    language_pack, language_changes = prepare_language_pack(definition.get("languagePack"))
    if language_changes["needs_update"] and not definition.get("id"):
        raise Failure("Definition ID is required to persist the standard language pack")
    templates = records(client.request("GET", "extraCode/download/fancyArtSet.json"))
    settings = records(client.request("GET", "extraCode/fancyArtApi"))
    inventory = metadata(client)
    plans = []
    for kind in outputs:
        suffix, code_type, group_key, template_key, template_file = SPECS[kind]
        name = collection + suffix
        groups = [r for r in templates if r.get("key") == group_key]
        options = [r for group in groups for r in group.get("codesTemplate", []) if r.get("key") == template_key]
        if len(groups) != 1 or len(options) != 1:
            raise Failure(f"Missing or ambiguous supported template: {template_key}")
        template_path = options[0].get("codeUrl")
        # Match the verified Builder contract; do not follow arbitrary manifest URLs.
        if template_path != "extraCode/download/" + template_file:
            raise Failure("Template URL differs from the verified contract; inspect the Builder before continuing")
        setting = setting_for(settings, name)
        if setting and setting.get("key") != template_key:
            raise Failure("Stored setting uses another template")
        params = parameters(kind, collection, setting)
        code = source_text(client.request("GET", template_path))
        for key, value in params.items():
            alias = ALIASES.get(kind, {}).get(key)
            markers = [key] + ([alias] if alias else [])
            if not any(marker in code for marker in markers):
                raise Failure(f"Template no longer contains expected parameter: {key}")
            for marker in markers:
                code = code.replace(marker, value)
        known_markers = set(params) | set(ALIASES.get(kind, {}).values())
        if any(re.search(r"\b" + key + r"\b", code) for key in known_markers):
            raise Failure("Unresolved template parameter")
        if code_type == "Html":
            code = adapt_page_session(code)
        reject_credentials(code)
        if code_type == "API":
            try:
                ast.parse(code)
            except SyntaxError:
                raise Failure("Generated API is not valid Python; inspect current template/settings") from None
        elif "<html" not in code.lower():
            raise Failure("Generated page is not an HTML document")
        item = existing_code(inventory, name + ".py")
        if item and item.get("type") != code_type:
            raise Failure("Existing code has another type")
        merged_tags = tags_for(item, canonical)
        old_source = None
        versions = None
        if item:
            old_source = source_text(client.request("GET", "extraCode/live/" + name + ".py"))
            reject_credentials(old_source)
            versions = version_references(client.request("GET", "extracode/codeVersion/" + name + ".py"))
        plans.append({"name": name, "kind": kind, "type": code_type, "template": template_key, "template_path": template_path,
                      "parameters": params, "code": code, "existing": item, "old_source": old_source,
                      "versions": versions, "setting": setting, "hashTag": merged_tags, "definition": definition,
                      "language_pack": language_pack, "language_changes": language_changes})
    selected = {p["kind"] for p in plans}
    dependencies = {}
    for p in plans:
        required = {"dataPage": ["dataApi"], "dataHistoryPage": ["dataHistoryApi"]}.get(p["kind"], [])[:]
        if p["kind"] == "dataHistoryPage" and p["parameters"]["ENABLE_NAVIGATE"] == "enable":
            if p["parameters"]["NAVIGATE_PAGE_URL"] != collection + "DataPage:id":
                raise Failure("Custom navigation requires integration review before partial generation")
            # The navigation page also depends on the standard data API.
            required.extend(["dataPage", "dataApi"])
        for kind in required:
            if kind in selected or kind in dependencies:
                continue
            suffix, code_type, _, _, _ = SPECS[kind]
            name = collection + suffix + ".py"
            item = existing_code(inventory, name)
            if not item or item.get("type") != code_type:
                raise Failure(f"Missing dependency {name}; include it in --outputs or verify an existing module")
            existing_source = source_text(client.request("GET", "extraCode/live/" + name))
            dependencies[kind] = {"filename": name, "metadata": item, "source_sha256": digest(existing_source)}
    for p in plans:
        p["dependencies"] = list(dependencies.values())
    return definition, plans


def public_plan(collection, definition, plans):
    warnings = []
    if not definition.get("plugin"):
        warnings.append("Collection has no plugin ownership; resolve it separately before packaging")
    history = definition.get("module_name", {}).get("api", {}).get("history")
    if history and history != collection + "DataHistoryApi":
        warnings.append("Definition history module name differs from Builder output; verify links before integration")
    return {"stage": "prototype", "collection": collection, "collection_plugin": definition.get("plugin"),
            "language_pack": {"definition_id": definition.get("id"), **plans[0]["language_changes"]},
            "warnings": warnings, "outputs": [{"filename": p["name"] + ".py", "type": p["type"],
                "template": p["template"], "source_sha256": digest(p["code"]), "overwrite": bool(p["existing"]),
                "hashTag": p["hashTag"], "setting_action": "PATCH" if p["setting"] else "POST"} for p in plans],
            "reused_dependencies": [d["filename"] for d in plans[0]["dependencies"]] if plans else [],
            "validation": {"source_and_metadata": "not yet applied", "business_behavior": "not tested", "role_separation": "not tested", "user_manual_acceptance": "pending"}}


def private_json(path, value):
    text = json.dumps(value, ensure_ascii=False, indent=2)
    # Backup files must not contain reusable credentials or session claims.
    reject_credentials(text)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("x", encoding="utf-8") as stream:
        os.chmod(temp, 0o600)
        stream.write(text)
    temp.replace(path)


def verify_unchanged(client, plans):
    if not plans:
        raise Failure("No outputs selected")
    definition = plans[0]["definition"]
    collection = definition["collectionName"]
    definitions = records(client.request("GET", "extracode/dataManagementConfigApi?" + urlencode({"collectionName": collection})))
    matches = [row for row in definitions if row.get("collectionName") == collection]
    if matches != [definition]:
        raise Failure("Collection definition changed after preview; rebuild the plan")
    inventory = metadata(client)
    settings = records(client.request("GET", "extraCode/fancyArtApi"))
    for dependency in plans[0]["dependencies"]:
        current = existing_code(inventory, dependency["filename"])
        if current != dependency["metadata"]:
            raise Failure("Dependency metadata changed after preview; rebuild the plan")
        source = source_text(client.request("GET", "extraCode/live/" + dependency["filename"]))
        if digest(source) != dependency["source_sha256"]:
            raise Failure("Dependency source changed after preview; rebuild the plan")
    for p in plans:
        current = existing_code(inventory, p["name"] + ".py")
        if current != p["existing"] or setting_for(settings, p["name"]) != p["setting"]:
            raise Failure("Metadata/settings changed after preview; rebuild the plan")
        if current:
            current_source = source_text(client.request("GET", "extraCode/live/" + p["name"] + ".py"))
            if digest(current_source) != digest(p["old_source"]):
                raise Failure("Source changed after preview; rebuild the plan")


def apply_plan(client, collection, plans, backup_dir, overwrite=False):
    if any(p["existing"] for p in plans) and not overwrite:
        raise Failure("Existing code will be overwritten; review it and explicitly use --overwrite")
    verify_unchanged(client, plans)
    root = Path(backup_dir)
    root.mkdir(parents=True, exist_ok=True)
    run_dir = root / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:10])
    run_dir.mkdir(mode=0o700)
    journal = {"stage": "prototype", "collection": collection, "status": "prepared", "files": []}
    definition = plans[0]["definition"]
    private_json(run_dir / "language-pack.before.json", {"definition_id": definition.get("id"),
                 "collectionName": collection, "languagePack": definition.get("languagePack")})
    # Back up all targets before the first remote mutation.
    for p in plans:
        item = p["existing"]
        old_setting = p["setting"]
        snapshot = {"filename": p["name"] + ".py", "source": p["old_source"],
                    "setting": {k: old_setting.get(k) for k in ("id", "key", "settingName", *p["parameters"])} if old_setting else None,
                    "metadata": {k: item.get(k) for k in ("id", "name", "folder", "plugin", "type", "hashTag")} if item else None,
                    "versions": p["versions"]}
        private_json(run_dir / (p["name"] + ".before.json"), snapshot)
    private_json(run_dir / "journal.json", journal)
    try:
        if plans[0]["language_changes"]["needs_update"]:
            journal["language_pack"] = {"definition_id": definition["id"], "status": "write pending"}
            private_json(run_dir / "journal.json", journal)
            checked(client.request("PATCH", "extracode/dataManagementConfigApi/" + definition["id"],
                                   {"languagePack": plans[0]["language_pack"]}))
            rows = records(client.request("GET", "extracode/dataManagementConfigApi?" + urlencode({"collectionName": collection})))
            matches = [row for row in rows if row.get("collectionName") == collection and row.get("id") == definition["id"]]
            if len(matches) != 1 or not embedded_rows_match(matches[0].get("languagePack"), plans[0]["language_pack"]):
                raise Failure("Standard language pack readback differs from the submitted values")
            for field in ("columns", "type", "plugin", "parentWorkflow", "childrenProcedure", "version", "displayName"):
                if matches[0].get(field) != definition.get(field):
                    raise Failure("Definition fields changed while applying the language pack")
            journal["language_pack"]["status"] = "verified"
            private_json(run_dir / "journal.json", journal)
        for p in plans:
            entry = {"filename": p["name"] + ".py", "status": "source write pending"}
            journal["files"].append(entry)
            private_json(run_dir / "journal.json", journal)
            payload = {"proj_root": client.project, "filename": p["name"], "type": p["type"], "code": p["code"],
                       "plugin_full_name": None, "secrete": HTML_KEY, "hashTag": p["hashTag"]}
            checked(client.request("POST", "extraCode/overrideCode", payload))
            entry["status"] = "source response received; verification pending"
            private_json(run_dir / "journal.json", journal)
            saved = source_text(client.request("GET", "extraCode/live/" + p["name"] + ".py"))
            if not generated_source_matches(saved, p["code"], p["type"]):
                raise Failure("Source readback differs from generated source")
            entry["persisted_source_sha256"] = digest(saved)
            item = existing_code(metadata(client), p["name"] + ".py")
            if not item or item.get("type") != p["type"]:
                raise Failure("Saved code metadata is missing or has another type")
            if p["existing"] and item["id"] != p["existing"]["id"]:
                raise Failure("Saved code metadata ID changed unexpectedly")
            if (item.get("hashTag") or "") != p["hashTag"]:
                checked(client.request("PATCH", "extracode/codeuploader/" + item["id"], {"hashTag": p["hashTag"]}))
                verified = existing_code(metadata(client), p["name"] + ".py")
                if not verified or verified["id"] != item["id"] or verified.get("hashTag") != p["hashTag"]:
                    raise Failure("Hashtag metadata did not persist")
            entry.update({"metadata_id": item["id"], "status": "source and metadata verified; setting write pending"})
            private_json(run_dir / "journal.json", journal)
            body = {"key": p["template"], "settingName": p["name"], **p["parameters"]}
            if p["setting"]:
                checked(client.request("PATCH", "extracode/fancyArtApi/" + p["setting"]["id"], body))
            else:
                checked(client.request("POST", "extracode/fancyArtApi", body))
            setting = setting_for(records(client.request("GET", "extraCode/fancyArtApi")), p["name"])
            if not setting or any(setting.get(k) != v for k, v in body.items()):
                raise Failure("Template setting readback differs from submitted parameters")
            entry.update({"setting_id": setting.get("id"), "status": "source, metadata and setting verified"})
            private_json(run_dir / "journal.json", journal)
        journal["status"] = "generated; manual acceptance pending"
        private_json(run_dir / "journal.json", journal)
    except Failure:
        journal["status"] = "stopped; inspect partial writes before retry or rollback"
        private_json(run_dir / "journal.json", journal)
        raise Failure(f"Generation stopped. Inspect partial writes and recovery material: {run_dir}") from None
    return str(run_dir)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    add_activity_arguments(p)
    p.add_argument("--plugin", help="Known plugin code for the initial collection lookup")
    p.add_argument("--url", required=True, help="HTTPS API root ending in /<project>/api/")
    p.add_argument("--environment", required=True, choices=("development", "test", "staging", "production"))
    p.add_argument("--collection", required=True)
    p.add_argument("--hash-tag", required=True, help="Exact canonical plugin hashtag")
    p.add_argument("--outputs", nargs="+", choices=tuple(SPECS), default=list(SPECS))
    p.add_argument("--api-key-env", default="KALMES_API_KEY", help="Environment variable name, never the key itself")
    p.add_argument("--allow-local-self-signed", action="store_true", help="Only after user approval, for loopback HTTPS")
    p.add_argument("--apply", action="store_true", help="Write reviewed generated sources and settings")
    p.add_argument("--backup-dir", type=Path, help="Required for every --apply; source snapshots need protected storage")
    p.add_argument("--overwrite", action="store_true", help="Explicitly authorize replacing reviewed existing targets")
    p.add_argument("--production-approved", action="store_true", help="Record explicit approval of production code writes")
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    client = None
    try:
        if args.apply and not args.backup_dir:
            raise Failure("--apply requires --backup-dir")
        if args.apply and args.environment == "production" and not args.production_approved:
            raise Failure("Production writes require explicit user authorization and --production-approved")
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", args.api_key_env):
            raise Failure("Invalid API key environment variable name")
        activity = activity_headers(args.agent, args.run_id)
        plugin = plugin_label(args.plugin)
        key = os.environ.get(args.api_key_env) or getpass.getpass("Kalmes API key (hidden): ")
        if not key:
            raise Failure("An API key is required")
        client = Client(args.url, key, args.allow_local_self_signed)
        key = None
        client.activity = activity
        client.plugin_hint = client.plugin = plugin
        client.connect()
        definition, plans = build_plan(client, args.collection, args.hash_tag, list(dict.fromkeys(args.outputs)))
        result = public_plan(args.collection, definition, plans)
        result["mode"] = "apply" if args.apply else "preview"
        if args.apply:
            result["recovery_directory"] = apply_plan(client, args.collection, plans, args.backup_dir, args.overwrite)
            result["validation"]["source_and_metadata"] = "readback passed; this does not test runtime behavior or access"
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except Failure as exc:
        print(json.dumps({"status": "stopped", "message": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    except (OSError, ValueError, TypeError, KeyError):
        print(json.dumps({"status": "stopped", "message": "Unexpected input, storage or contract error; inspect state before retrying"}), file=sys.stderr)
        return 1
    finally:
        if client:
            client.close()


if __name__ == "__main__":
    sys.exit(main())
