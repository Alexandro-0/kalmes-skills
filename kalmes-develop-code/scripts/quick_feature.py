#!/usr/bin/env python3
"""Create a standard collection/API/page/history feature from a planned definition.

Default mode previews. --apply creates a missing definition and calls the shared
generator. Existing differing schemas require review, never automatic replacement.
"""
import argparse
import getpass
import json
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode

import quick_build as qb


def prepare_definition(value):
    if not isinstance(value, dict):
        raise qb.Failure("Definition must be a JSON object")
    allowed = {"collectionName", "displayName", "columns", "type", "parentWorkflow", "childrenProcedure", "languagePack", "apiPrompt", "uiPrompt", "version", "plugin"}
    if set(value) - allowed:
        raise qb.Failure("Definition contains unsupported/generated fields; use a create payload")
    body = dict(value)
    collection = body.get("collectionName", "")
    if not isinstance(collection, str) or not qb.IDENTIFIER.fullmatch(collection):
        raise qb.Failure("Invalid collection identifier")
    if not isinstance(body.get("displayName"), str) or not body["displayName"].strip():
        raise qb.Failure("A user-facing displayName is required")
    body.setdefault("type", "dataflow")
    body.setdefault("parentWorkflow", "")
    body.setdefault("childrenProcedure", "")
    body.setdefault("version", "2.0+")
    body.setdefault("apiPrompt", [])
    body.setdefault("uiPrompt", "")
    body.setdefault("plugin", collection)
    if body["type"] != "dataflow" or body["parentWorkflow"] or body["childrenProcedure"] or body["version"] != "2.0+":
        raise qb.Failure("One-command creation supports standalone dataflow 2.0+ definitions")
    if not isinstance(body["plugin"], str) or not qb.TAG.fullmatch(body["plugin"]) or body["plugin"].startswith("#"):
        raise qb.Failure("A stable plugin code is required")
    columns = body.get("columns")
    if not isinstance(columns, list) or not columns:
        raise qb.Failure("Plan at least one column before creating a feature")
    seen = set()
    for column in columns:
        if not isinstance(column, dict):
            raise qb.Failure("Each column must be an object")
        key = column.get("key", "")
        if not isinstance(key, str) or not qb.IDENTIFIER.fullmatch(key) or key in seen or key in {"id", "_id", "visibility", "created_at", "updated_at"}:
            raise qb.Failure("Column keys must be unique, non-reserved identifiers")
        seen.add(key)
        if column.get("type") not in {"string", "number", "date", "select"}:
            raise qb.Failure("This entrypoint supports standard scalar/select fields; review relationships separately")
        if any(not isinstance(column.get(label), str) or not column[label].strip() for label in ("name1", "name2")):
            raise qb.Failure("Plan both language names for every column")
        permissions = column.get("rolePermissions")
        if not isinstance(permissions, dict) or any(not isinstance(permissions.get(k), list) or not all(isinstance(r, str) for r in permissions[k]) for k in ("r", "w")):
            raise qb.Failure("Plan explicit read/write roles for every column")
    body["languagePack"], _ = qb.prepare_language_pack(body.get("languagePack"))
    return body


def definition_matches(stored, proposed):
    return all(qb.embedded_rows_match(stored.get(k), value) if k in {"columns", "languagePack"}
               else stored.get(k) == value for k, value in proposed.items())


def preview_feature(client, definition, canonical, outputs=None):
    outputs = list(qb.SPECS) if outputs is None else outputs
    collection = definition["collectionName"]
    response = client.request("GET", "extracode/dataManagementConfigApi?" + urlencode({"collectionName": collection}))
    stored = [r for r in qb.records(response) if r.get("collectionName") == collection]
    if len(stored) > 1:
        raise qb.Failure("Duplicate collection definitions require review")
    if stored:
        if not definition_matches(stored[0], {k: definition[k] for k in ("collectionName", "displayName", "columns", "type", "parentWorkflow", "childrenProcedure", "version", "plugin")}):
            raise qb.Failure("Existing schema differs from the proposed definition; review its diff separately")
        actual, plans = qb.build_plan(client, collection, canonical, outputs)
    else:
        roles = response.get("system_roles")
        if not isinstance(roles, list) or not all(isinstance(role, str) for role in roles):
            raise qb.Failure("Definition API must return system_roles before a new schema write")
        requested = {role for column in definition["columns"] for action in ("r", "w") for role in column["rolePermissions"][action]}
        if not requested.issubset(set(roles)):
            raise qb.Failure("Proposed column permissions contain roles not returned by this deployment")
        actual, plans = qb.build_plan(client, collection, canonical, outputs, definition_override=definition)
        if any(plan["existing"] for plan in plans):
            raise qb.Failure("Source filenames already exist without the proposed collection; review ownership")
    report = qb.public_plan(collection, actual, plans)
    report["definition_action"] = "reuse" if stored else "create"
    return stored, plans, report


def apply_feature(client, definition, canonical, backup_dir, overwrite=False, outputs=None):
    outputs = list(qb.SPECS) if outputs is None else outputs
    stored, plans, report = preview_feature(client, definition, canonical, outputs)
    reviewed_plans = plans
    if any(plan["existing"] for plan in plans) and not overwrite:
        raise qb.Failure("Existing source requires explicit --overwrite after source review")
    run = Path(backup_dir) / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-feature-" + uuid.uuid4().hex[:10])
    run.mkdir(parents=True, mode=0o700)
    journal = {"collection": definition["collectionName"], "definition_action": report["definition_action"], "status": "prepared", "user_manual_acceptance": "pending"}
    qb.private_json(run / "definition.before.json", {"definition": stored[0] if stored else None, "proposed": definition})
    qb.private_json(run / "feature-journal.json", journal)
    try:
        if not stored:
            again = qb.records(client.request("GET", "extracode/dataManagementConfigApi?" + urlencode({"collectionName": definition["collectionName"]})))
            if any(row.get("collectionName") == definition["collectionName"] for row in again):
                raise qb.Failure("Collection appeared after preview; inspect before retrying")
            journal["status"] = "definition write pending"
            qb.private_json(run / "feature-journal.json", journal)
            qb.checked(client.request("POST", "extracode/dataManagementConfigApi", definition))
            rows = qb.records(client.request("GET", "extracode/dataManagementConfigApi?" + urlencode({"collectionName": definition["collectionName"]})))
            created = [r for r in rows if r.get("collectionName") == definition["collectionName"]]
            if len(created) != 1 or not created[0].get("id") or not definition_matches(created[0], definition):
                raise qb.Failure("Created definition did not read back as planned")
            journal["definition_id"] = created[0]["id"]
            expected_definition = created[0]
        else:
            journal["definition_id"] = stored[0]["id"]
            expected_definition = stored[0]
        journal["status"] = "definition verified; generation pending"
        qb.private_json(run / "feature-journal.json", journal)
        actual, plans = qb.build_plan(client, definition["collectionName"], canonical, outputs)
        if actual != expected_definition:
            raise qb.Failure("Definition changed across the creation/generation boundary")
        def source_plan(plan):
            return {k: v for k, v in plan.items() if k not in {"definition", "language_pack"}}
        if ([source_plan(p) for p in plans] != [source_plan(p) for p in reviewed_plans]
                or any(not qb.embedded_rows_match(p["language_pack"], previous["language_pack"])
                       for p, previous in zip(plans, reviewed_plans))):
            raise qb.Failure("Templates, parameters or targets changed since feature preview")
        recovery = qb.apply_plan(client, definition["collectionName"], plans, run / "source-recovery", overwrite)
        journal.update({"status": "definition and standard programs generated; manual acceptance pending", "source_recovery": recovery})
        qb.private_json(run / "feature-journal.json", journal)
    except qb.Failure as exc:
        journal["status"] = "stopped; inspect partial definition/source writes before retry"
        journal["stopping_reason"] = str(exc)
        qb.private_json(run / "feature-journal.json", journal)
        raise qb.Failure(f"Feature creation stopped: {exc}; recovery journal: {run / 'feature-journal.json'}") from None
    result = qb.public_plan(definition["collectionName"], actual, plans)
    result["validation"]["source_and_metadata"] = "readback passed; this does not test runtime behavior or access"
    return result | {"definition_action": report["definition_action"], "definition_id": actual["id"],
                     "recovery_directory": str(run), "generation_recovery_directory": recovery, "mode": "apply"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--definition", type=Path, required=True)
    qb.add_activity_arguments(parser)
    parser.add_argument("--url", required=True)
    parser.add_argument("--environment", required=True, choices=("development", "test", "staging", "production"))
    parser.add_argument("--hash-tag", required=True)
    parser.add_argument("--outputs", nargs="+", choices=tuple(qb.SPECS), default=list(qb.SPECS))
    parser.add_argument("--api-key-env", default="KALMES_API_KEY")
    parser.add_argument("--allow-local-self-signed", action="store_true")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--backup-dir", type=Path)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--production-approved", action="store_true")
    args = parser.parse_args(argv)
    client = None
    try:
        if args.apply and not args.backup_dir:
            raise qb.Failure("--apply requires --backup-dir")
        if args.apply and args.environment == "production" and not args.production_approved:
            raise qb.Failure("Production writes require explicit authorization and --production-approved")
        if not qb.TAG.fullmatch(args.hash_tag) or not qb.IDENTIFIER.fullmatch(args.api_key_env):
            raise qb.Failure("Invalid canonical hashtag or environment variable name")
        definition = prepare_definition(json.loads(args.definition.read_text(encoding="utf-8")))
        activity = qb.activity_headers(args.agent, args.run_id)
        plugin = qb.plugin_label(definition["plugin"])
        key = os.environ.get(args.api_key_env) or getpass.getpass("Kalmes API key (hidden): ")
        if not key:
            raise qb.Failure("An API key is required")
        client = qb.Client(args.url, key, args.allow_local_self_signed)
        key = None
        client.activity = activity
        client.plugin_hint = client.plugin = plugin
        client.connect()
        if args.apply:
            result = apply_feature(client, definition, args.hash_tag, args.backup_dir, args.overwrite, args.outputs)
        else:
            _, _, result = preview_feature(client, definition, args.hash_tag, args.outputs)
            result["mode"] = "preview"
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except qb.Failure as exc:
        print(json.dumps({"status": "stopped", "message": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    except (OSError, ValueError, TypeError, KeyError):
        print(json.dumps({"status": "stopped", "message": "Invalid input/storage or unsupported contract; inspect state before retry"}), file=sys.stderr)
        return 1
    finally:
        if client:
            client.close()


if __name__ == "__main__":
    sys.exit(main())
