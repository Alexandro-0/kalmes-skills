#!/usr/bin/env python3
"""Offline behavioral tests for quick_build.py; never contacts a live service."""

import contextlib
import copy
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

import quick_build as qb


RUN_ID = "cf7e0259-e0e7-4095-88c3-da02f58951bd"


class FakeKalmes:
    plugin_hint = ""


    def __init__(self):
        self.project = "project"
        self.calls = []
        self.definition = {"id": "definition-demo", "collectionName": "demo", "type": "dataflow", "columns": [], "plugin": "demo",
                           "languagePack": qb.prepare_language_pack([])[0]}
        self.catalog = []
        self.templates = {}
        self.items = []
        self.sources = {}
        self.settings = []
        self.fail_path = None
        self.fail_as_response = False
        self.corrupt_saved_source = False
        self.lose_tag = False
        self.wrap_html = False
        for kind, (suffix, code_type, group, key, file) in qb.SPECS.items():
            entry = next((r for r in self.catalog if r["key"] == group), None)
            if entry is None:
                entry = {"key": group, "codesTemplate": []}
                self.catalog.append(entry)
            entry["codesTemplate"].append({"key": key, "codeUrl": "extraCode/download/" + file})
            tokens = list(qb.PARAMETERS[kind])
            if code_type == "API":
                text = "\n".join(k.lower() + " = " + (k if k in {"SHOW_INCREASE", "REDIRECT_PAGE_URL"} else repr(k)) for k in tokens)
            else:
                text = "<html><body>" + " ".join(tokens) + "<script>const token = getToken();</script></body></html>"
            self.templates["extraCode/download/" + file] = text

    def add_existing(self, kind="dataApi", tags="demo extra"):
        suffix, code_type, _, key, _ = qb.SPECS[kind]
        name = "demo" + suffix
        self.items.append({"id": "old-" + kind, "name": name + ".py", "type": code_type,
                           "folder": None, "visibility": "v", "hashTag": tags})
        self.sources[name + ".py"] = "# Reviewed existing source\nvalue = 1\n"
        self.settings.append({"id": "setting-" + kind, "key": key, "settingName": name,
                              **qb.parameters(kind, "demo", None), "unrelated": "keep"})

    def request(self, method, path, body=None, **kwargs):
        self.calls.append((method, path, copy.deepcopy(body)))
        if self.fail_path == path:
            if self.fail_as_response:
                return {"status": False, "message": "failed"}
            raise qb.Failure("Fixture request failure")
        parsed = urlsplit(path)
        query = parse_qs(parsed.query)
        if method == "GET":
            if parsed.path == "extracode/dataManagementConfigApi":
                return {"data": [copy.deepcopy(self.definition)]}
            if path == "extraCode/download/fancyArtSet.json":
                return {"data": copy.deepcopy(self.catalog)}
            if path in self.templates:
                return self.templates[path]
            if parsed.path == "extracode/codeuploader":
                visibility = query.get("visibility", ["v"])[0]
                return {"data": copy.deepcopy([r for r in self.items if r.get("visibility", "v") == visibility])}
            if path == "extraCode/fancyArtApi":
                return {"data": copy.deepcopy(self.settings)}
            if path.startswith("extraCode/live/"):
                return {"data": self.sources[path.split("/")[-1]]}
            if path.startswith("extracode/codeVersion/"):
                return {"data": [{"name": "fixture-version.py", "code": "historical private source", "token": "historical-session"}]}
        if method == "POST" and path == "extraCode/overrideCode":
            filename = body["filename"] + ".py"
            self.sources[filename] = body["code"] + ("corrupted" if self.corrupt_saved_source else "")
            if self.wrap_html and body["type"] == "Html":
                self.sources[filename] = "from flask import render_template_string\nhtml_content = " + repr("\n" + self.sources[filename] + "\n") + "\ndef invoke():\n    return render_template_string(html_content)\n"
            item = next((r for r in self.items if r["name"] == filename), None)
            if item is None:
                item = {"id": "new-" + filename, "name": filename, "type": body["type"], "folder": None, "visibility": "v", "hashTag": ""}
                self.items.append(item)
            return {"status": True}
        if method == "PATCH" and path.startswith("extracode/codeuploader/"):
            item = next(r for r in self.items if r["id"] == path.split("/")[-1])
            if not self.lose_tag:
                item.update(body)
            return {"status": True}
        if method == "PATCH" and path == "extracode/dataManagementConfigApi/definition-demo":
            self.definition.update(copy.deepcopy(body))
            return {"status": True}
        if method == "POST" and path == "extracode/fancyArtApi":
            self.settings.append({"id": "new-setting-" + body["settingName"], **body})
            return {"status": True}
        if method == "PATCH" and path.startswith("extracode/fancyArtApi/"):
            next(r for r in self.settings if r["id"] == path.split("/")[-1]).update(body)
            return {"status": True}
        raise AssertionError("Unexpected fixture request: " + method + " " + path)


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.server = FakeKalmes()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def plan(self, outputs=None):
        return qb.build_plan(self.server, "demo", "demo", outputs or list(qb.SPECS))

    def mutations(self):
        return [r for r in self.server.calls if r[0] != "GET"]

    def test_preview_is_read_only_and_reports_pending_acceptance(self):
        definition, plans = self.plan()
        result = qb.public_plan("demo", definition, plans)
        self.assertEqual(len(plans), 4)
        self.assertEqual(self.mutations(), [])
        self.assertEqual(result["validation"]["user_manual_acceptance"], "pending")
        self.assertNotIn("code", result["outputs"][0])

    def test_full_apply_verifies_each_setting_and_repairs_tags(self):
        _, plans = self.plan()
        recovery = Path(qb.apply_plan(self.server, "demo", plans, self.tmp.name))
        self.assertEqual(len(self.server.sources), 4)
        self.assertEqual(len(self.server.settings), 4)
        for item in self.server.items:
            self.assertEqual(item["hashTag"], "demo")
        for method, path, body in self.mutations():
            if path == "extraCode/overrideCode":
                self.assertFalse(body["filename"].endswith(".py"))
                self.assertEqual(body["secrete"], qb.HTML_KEY)
        journal = json.loads((recovery / "journal.json").read_text())
        self.assertEqual(journal["status"], "generated; manual acceptance pending")
        if os.name == "posix":
            self.assertEqual(recovery.stat().st_mode & 0o777, 0o700)
            self.assertEqual((recovery / "journal.json").stat().st_mode & 0o777, 0o600)

    def test_missing_language_is_previewed_then_persisted_before_source_writes(self):
        self.server.definition['languagePack']=[]
        definition,plans=self.plan()
        self.assertEqual(self.mutations(),[])
        preview=qb.public_plan('demo',definition,plans)
        self.assertIn('add',preview['language_pack']['added_keys'])
        recovery=Path(qb.apply_plan(self.server,'demo',plans,self.tmp.name))
        self.assertEqual(self.mutations()[0][1],'extracode/dataManagementConfigApi/definition-demo')
        self.assertEqual(set(self.mutations()[0][2]),{'languagePack'})
        self.assertEqual(self.server.definition['columns'],[])
        self.assertEqual(len(self.server.definition['languagePack']),22)
        self.assertEqual(json.loads((recovery/'language-pack.before.json').read_text())['languagePack'],[])
        self.assertEqual(json.loads((recovery/'journal.json').read_text())['language_pack']['status'],'verified')

    def test_language_write_failure_stops_before_generating_any_program(self):
        self.server.definition['languagePack']=[]
        _,plans=self.plan()
        self.server.fail_path='extracode/dataManagementConfigApi/definition-demo'
        with self.assertRaises(qb.Failure):qb.apply_plan(self.server,'demo',plans,self.tmp.name)
        self.assertEqual(len(self.mutations()),1)
        self.assertEqual(self.server.sources,{})

    def test_language_save_success_without_persistence_does_not_pass(self):
        self.server.definition['languagePack']=[]
        _,plans=self.plan()
        original=self.server.request
        def without_save(method,path,body=None,**kwargs):
            if method=='PATCH' and path.startswith('extracode/dataManagementConfigApi/'):
                return {'status':True}
            return original(method,path,body,**kwargs)
        with patch.object(self.server,'request',side_effect=without_save):
            with self.assertRaises(qb.Failure):qb.apply_plan(self.server,'demo',plans,self.tmp.name)
        self.assertEqual(self.server.sources,{})

    def test_server_wrapped_html_applies_and_records_full_source_hash(self):
        self.server.wrap_html = True
        _, plans = self.plan()
        recovery = Path(qb.apply_plan(self.server, "demo", plans, self.tmp.name))
        journal = json.loads((recovery / "journal.json").read_text())
        self.assertEqual(len(journal["files"]), 4)
        for entry in journal["files"]:
            self.assertEqual(entry["persisted_source_sha256"], qb.digest(self.server.sources[entry["filename"]]))
        self.assertIn("html_content =", self.server.sources["demoDataPage.py"])

    def test_wrapped_but_altered_html_still_stops_before_setting(self):
        self.server.add_existing('dataApi')
        self.server.wrap_html = True
        self.server.corrupt_saved_source = True
        _, plans = self.plan(["dataPage"])
        with self.assertRaises(qb.Failure): qb.apply_plan(self.server, "demo", plans, self.tmp.name)
        self.assertEqual(len(self.mutations()), 1)
        self.assertEqual(len(self.server.settings), 1)

    def test_overwrite_requires_explicit_flag_before_any_mutation(self):
        self.server.add_existing()
        _, plans = self.plan()
        with self.assertRaisesRegex(qb.Failure, "--overwrite"):
            qb.apply_plan(self.server, "demo", plans, self.tmp.name)
        self.assertEqual(self.mutations(), [])

    def test_overwrite_preserves_extra_tags_settings_and_recovery(self):
        self.server.add_existing()
        _, plans = self.plan(["dataApi"])
        recovery = Path(qb.apply_plan(self.server, "demo", plans, self.tmp.name, overwrite=True))
        before = json.loads((recovery / "demoDataApi.before.json").read_text())
        self.assertEqual(before["source"], "# Reviewed existing source\nvalue = 1\n")
        self.assertEqual(before["versions"], [{"name": "fixture-version.py"}])
        self.assertNotIn("historical-session", json.dumps(before))
        self.assertEqual(self.server.items[0]["hashTag"], "demo extra")
        self.assertEqual(self.server.settings[0]["unrelated"], "keep")
        self.assertTrue(any(method == "PATCH" and "fancyArtApi/setting-" in path for method, path, _ in self.mutations()))

    def test_source_readback_mismatch_stops_before_setting_or_next_file(self):
        _, plans = self.plan()
        self.server.corrupt_saved_source = True
        with self.assertRaisesRegex(qb.Failure, "Inspect partial writes"):
            qb.apply_plan(self.server, "demo", plans, self.tmp.name)
        self.assertEqual(len(self.mutations()), 1)
        journal = json.loads(next(Path(self.tmp.name).glob("*/journal.json")).read_text())
        self.assertIn("stopped", journal["status"])

    def test_response_failure_stops_without_retry(self):
        _, plans = self.plan()
        self.server.fail_path = "extraCode/overrideCode"
        self.server.fail_as_response = True
        with self.assertRaises(qb.Failure):
            qb.apply_plan(self.server, "demo", plans, self.tmp.name)
        self.assertEqual(len(self.mutations()), 1)

    def test_tag_persistence_failure_prevents_setting_write(self):
        _, plans = self.plan()
        self.server.lose_tag = True
        with self.assertRaises(qb.Failure):
            qb.apply_plan(self.server, "demo", plans, self.tmp.name)
        self.assertEqual([p for _, p, _ in self.mutations()], ["extraCode/overrideCode", "extracode/codeuploader/new-demoDataApi.py"])

    def test_concurrent_change_after_preview_stops_without_mutations(self):
        self.server.add_existing()
        _, plans = self.plan()
        self.server.sources["demoDataApi.py"] += "# Someone changed this\n"
        with self.assertRaisesRegex(qb.Failure, "Source changed"):
            qb.apply_plan(self.server, "demo", plans, self.tmp.name, overwrite=True)
        self.assertEqual(self.mutations(), [])

    def test_sheet_and_workflow_rejected_before_templates(self):
        for change in ({"type": "workflow"}, {"parentWorkflow": "parent"}, {"columns": [{"type": "sheet"}]}):
            self.server.definition.update(change)
            with self.assertRaises(qb.Failure):
                self.plan()
        self.assertFalse(any("fancyArt" in p for _, p, _ in self.server.calls))

    def test_ambiguous_folder_retired_and_conflicting_ownership_rejected(self):
        for mutation in ("folder", "retired", "duplicate", "ownership"):
            self.server = FakeKalmes()
            self.server.add_existing()
            if mutation == "folder": self.server.items[0]["folder"] = "shared"
            if mutation == "retired": self.server.items[0]["visibility"] = "h"
            if mutation == "duplicate": self.server.items.append({**self.server.items[0], "id": "other"})
            if mutation == "ownership": self.server.items[0]["hashTag"] = "other_plugin"
            with self.assertRaises(qb.Failure): self.plan()
            self.assertEqual(self.mutations(), [])

    def test_foreign_manifest_url_and_missing_parameter_rejected(self):
        self.server.catalog[0]["codesTemplate"][0]["codeUrl"] = "https://untrusted.example/source"
        with self.assertRaisesRegex(qb.Failure, "Template URL"):
            self.plan()
        self.server = FakeKalmes()
        self.server.templates["extraCode/download/datamngApi.code"] = "x = 1"
        with self.assertRaisesRegex(qb.Failure, "expected parameter"):
            self.plan()

    def test_history_parameters_cannot_inject_python(self):
        self.server.add_existing("dataHistoryApi")
        self.server.settings[0]["SHOW_INCREASE"] = "__import__('os').system('fixture')"
        with self.assertRaises(qb.Failure): self.plan()

    def test_settings_cannot_redirect_to_another_collection(self):
        self.server.add_existing()
        self.server.settings[0]["COL_DATAFLOW"] = "other_collection"
        with self.assertRaisesRegex(qb.Failure, "different collection"):
            self.plan()

    def test_credentials_prevent_source_backup(self):
        self.server.add_existing()
        self.server.sources["demoDataApi.py"] = "api_key = 'fixture-only-private-value'"
        with self.assertRaisesRegex(qb.Failure, "credentials"):
            self.plan()
        self.assertEqual(list(Path(self.tmp.name).iterdir()), [])

    def test_optional_history_is_not_generated(self):
        _, plans = self.plan(["dataApi", "dataPage"])
        qb.apply_plan(self.server, "demo", plans, self.tmp.name)
        self.assertEqual(set(self.server.sources), {"demoDataApi.py", "demoDataPage.py"})

    def test_shipped_history_template_endpoint_alias_is_replaced(self):
        path = "extraCode/download/historyTemplatePage.code"
        self.server.templates[path] = self.server.templates[path].replace("NAVIGATE_PAGE_URL", "NAVIGATE_PAGE_ENDPOINT")
        _, plans = self.plan()
        plans = [p for p in plans if p["kind"] == "dataHistoryPage"]
        self.assertIn("demoDataPage:id", plans[0]["code"])
        self.assertNotIn("NAVIGATE_PAGE_ENDPOINT", plans[0]["code"])
        self.assertIn("NAVIGATE_PAGE_URL", plans[0]["parameters"])

    def test_partial_generation_requires_existing_or_selected_dependencies(self):
        with self.assertRaisesRegex(qb.Failure, "Missing dependency"):
            self.plan(["dataPage"])
        self.server.add_existing("dataApi")
        _, plans = self.plan(["dataPage"])
        self.assertEqual(plans[0]["dependencies"][0]["filename"], "demoDataApi.py")
        qb.apply_plan(self.server, "demo", plans, self.tmp.name)
        self.assertIn("demoDataPage.py", self.server.sources)

    def test_history_page_requires_its_api_and_navigation_page(self):
        with self.assertRaisesRegex(qb.Failure, "Missing dependency"):
            self.plan(["dataHistoryPage"])
        self.server.add_existing("dataHistoryApi")
        with self.assertRaisesRegex(qb.Failure, "Missing dependency"):
            self.plan(["dataHistoryPage"])

    def test_definition_change_after_preview_stops_before_any_write(self):
        _, plans = self.plan()
        self.server.definition["parentWorkflow"] = "parent"
        self.server.definition["columns"] = [{"type": "sheet"}]
        with self.assertRaisesRegex(qb.Failure, "definition changed"):
            qb.apply_plan(self.server, "demo", plans, self.tmp.name)
        self.assertEqual(self.mutations(), [])

    def test_reused_dependency_change_stops_before_any_write(self):
        self.server.add_existing("dataApi")
        _, plans = self.plan(["dataPage"])
        self.server.sources["demoDataApi.py"] += "# Changed\n"
        with self.assertRaisesRegex(qb.Failure, "Dependency source changed"):
            qb.apply_plan(self.server, "demo", plans, self.tmp.name)
        self.assertEqual(self.mutations(), [])

    def test_history_navigation_checks_transitive_data_api_dependency(self):
        self.server.add_existing("dataPage")
        self.server.sources["demoDataPage.py"] = "<html>demoDataApi</html>"
        with self.assertRaisesRegex(qb.Failure, "Missing dependency demoDataApi.py"):
            self.plan(["dataHistoryApi", "dataHistoryPage"])
        self.assertEqual(self.mutations(), [])
        self.server.add_existing("dataApi")
        _, plans = self.plan(["dataHistoryApi", "dataHistoryPage"])
        qb.apply_plan(self.server, "demo", plans, self.tmp.name)
        self.assertIn("demoDataHistoryPage.py", self.server.sources)

    def test_api_writes_precede_page_writes_regardless_of_cli_order(self):
        _, plans = self.plan(["dataHistoryPage", "dataPage", "dataHistoryApi", "dataApi"])
        qb.apply_plan(self.server, "demo", plans, self.tmp.name)
        writes = [body["type"] for _, path, body in self.mutations() if path == "extraCode/overrideCode"]
        self.assertEqual(writes, ["API", "API", "Html", "Html"])

    def test_partial_setting_failure_is_journaled(self):
        _, plans = self.plan()
        self.server.fail_path = "extracode/fancyArtApi"
        with self.assertRaises(qb.Failure):
            qb.apply_plan(self.server, "demo", plans, self.tmp.name)
        journal = json.loads(next(Path(self.tmp.name).glob("*/journal.json")).read_text())
        self.assertEqual(len(journal["files"]), 1)
        self.assertIn("setting write pending", journal["files"][0]["status"])
        self.assertEqual(len(self.server.sources), 1)


class ClientTests(unittest.TestCase):
    def test_invalid_labels(self):
        for agent, run in [("bad\r\nname", RUN_ID), ("codex", "invalid"), (" ", RUN_ID)]:
            with self.assertRaises(qb.Failure):
                qb.activity_headers(agent, run)
        with self.assertRaises(qb.Failure):
            qb.plugin_label("bad\nname")
        self.assertEqual(qb.plugin_label("\u6e2c"), "%E6%B8%AC")

    def test_plugin_scope(self):
        client = FakeKalmes()
        qb.build_plan(client, "demo", "different_tag", ["dataApi"])
        self.assertEqual(client.plugin, "demo")
        client.definition["plugin"] = ""
        qb.build_plan(client, "demo", "different_tag", ["dataApi"])
        self.assertEqual(client.plugin, "")
        client.plugin_hint = "explicit"
        client.definition["plugin"] = "other"
        with self.assertRaisesRegex(qb.Failure, "ownership"):
            qb.build_plan(client, "demo", "demo", ["dataApi"])

    def test_authenticated_requests_only(self):
        client = qb.Client("https://kalmes.example/project/api/", "fixture")
        client.activity = qb.activity_headers("codex", RUN_ID)
        client.plugin = "demo"
        with patch.object(client.opener, "open") as opening:
            opening.return_value.__enter__.return_value.read.return_value = b'{"data":{"token":"fixture"}}'
            client.connect()
            client.request("POST", "extraCode/overrideCode", {})
            client.request("PATCH", "extracode/dataManagementConfigApi/id", {"plugin": "demo"})
        ping, login, write, update = [dict(c.args[0].header_items()) for c in opening.call_args_list]
        for headers in (ping, login):
            self.assertFalse(any(k.startswith("X-kalmes") for k in headers))
        for headers in (write, update):
            self.assertEqual(headers["Authorization"], "Bearer fixture")
            self.assertEqual(headers["X-kalmes-agent"], "codex")
            self.assertEqual(headers["X-kalmes-skill"], "kalmes-develop-code")
            self.assertEqual(headers["X-kalmes-run-id"], RUN_ID)
        self.assertEqual(write["X-kalmes-plugin"], "demo")
        self.assertNotIn("X-kalmes-plugin", update)

    def test_https_redirect_and_nonlocal_exception_boundaries(self):
        for url, exception in (("http://kalmes.example/project/api/", False),
                               ("https://user:pass@kalmes.example/project/api/", False),
                               ("https://kalmes.example/project/api/?key=fixture", False),
                               ("https://kalmes.example/project/api/", True),
                               ("https://kalmes.example/proxy/project/api/", False)):
            with self.assertRaises(qb.Failure): qb.Client(url, "fixture", exception)
        with self.assertRaises(qb.Failure):
            qb.NoRedirect().redirect_request(None, None, 302, "", {}, "https://another.example")

    def test_get_401_refresh_once_but_mutation_never_retried(self):
        client = qb.Client("https://kalmes.example/project/api/", "fixture")
        client.activity = qb.activity_headers("codex", RUN_ID)
        client.token = "fixture-session"
        with patch.object(client.opener, "open", side_effect=HTTPError(client.base, 401, "", {}, None)) as opening, patch.object(client, "login") as login:
            with self.assertRaises(qb.Failure): client.request("GET", "extracode/codeuploader")
            self.assertEqual(login.call_count, 1)
            self.assertEqual(opening.call_count, 2)
            for call in opening.call_args_list:
                self.assertEqual(call.args[0].get_header("X-kalmes-run-id"), RUN_ID)
        with patch.object(client.opener, "open", side_effect=HTTPError(client.base, 401, "", {}, None)) as opening, patch.object(client, "login") as login:
            with self.assertRaises(qb.Failure): client.request("POST", "extraCode/overrideCode", {})
            self.assertEqual(opening.call_count, 1)
            login.assert_not_called()

    def test_cli_rejects_unapproved_apply_before_loading_credentials(self):
        args = ["--agent", "codex", "--run-id", RUN_ID, "--url", "https://kalmes.example/project/api/", "--environment", "production", "--collection", "demo", "--hash-tag", "demo", "--apply"]
        with contextlib.redirect_stderr(io.StringIO()), patch.object(qb.getpass, "getpass") as prompt:
            self.assertEqual(qb.main(args), 1)
            self.assertEqual(qb.main(args + ["--backup-dir", "/fixture"]), 1)
            prompt.assert_not_called()

    def test_incomplete_inventory_is_not_treated_as_no_collisions(self):
        with self.assertRaises(qb.Failure): qb.records({"data": [], "total": 5})


class CompatibilityTests(unittest.TestCase):
    def test_standard_language_pack_matches_fap_defaults_and_preserves_custom_labels(self):
        original=[{'key':'add','name':'登記','name2':'Register','custom':'keep'}, {'key':'local','name':'自訂','name2':'Custom'}]
        merged,change=qb.prepare_language_pack(original)
        by_key={row['key']:row for row in merged}
        self.assertTrue(change['needs_update'])
        self.assertEqual(len(merged),23)
        self.assertEqual(by_key['add'],original[0])
        self.assertEqual(by_key['local'],original[1])
        self.assertEqual(by_key['confirm']['name2'],'Confirm')
        self.assertEqual(original[0]['name'],'登記')
        again,change=qb.prepare_language_pack(merged)
        self.assertEqual(again,merged)
        self.assertFalse(change['needs_update'])

    def test_missing_and_blank_translation_fields_are_filled_without_erasing_existing_language(self):
        merged,change=qb.prepare_language_pack([{'key':'add','name':'','name2':'Register'}])
        self.assertEqual(merged[0],{'key':'add','name':'新增','name2':'Register'})
        self.assertIn('add.name',change['filled_fields'])
        with self.assertRaises(qb.Failure):qb.prepare_language_pack([{'key':'add'},{'key':'add'}])
        with self.assertRaises(qb.Failure):qb.prepare_language_pack([{'key':'add','name':42}])

    def test_language_readback_accepts_generated_row_ids_but_not_changed_labels(self):
        self.server = FakeKalmes()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.server.definition["languagePack"] = []
        original = self.server.request
        def request(method, path, body=None, **kwargs):
            result = original(method, path, body, **kwargs)
            if method == "PATCH" and path == "extracode/dataManagementConfigApi/definition-demo":
                for index, row in enumerate(self.server.definition["languagePack"]):
                    row["id"] = "language-" + str(index)
            return result
        self.server.request = request
        _, plans = qb.build_plan(self.server, "demo", "demo", list(qb.SPECS))
        qb.apply_plan(self.server, "demo", plans, self.tmp.name)
        self.assertEqual(len(self.server.sources), 4)
        expected = [{"key": "add", "name": "新增", "name2": "Add"}]
        self.assertFalse(qb.embedded_rows_match([dict(expected[0], id="new", name="Changed")], expected))

    def test_raw_html_and_literal_wrappers_match_without_executing(self):
        html = '<html><body>fixture</body></html>'
        self.assertTrue(qb.generated_source_matches(html, html, 'Html'))
        self.assertTrue(qb.generated_source_matches("html_content = " + repr('\n'+html+'\r\n'), html, 'Html'))
        self.assertFalse(qb.generated_source_matches("html_content = " + repr(html+'changed'), html, 'Html'))
        self.assertFalse(qb.generated_source_matches("html_content = ", html, 'Html'))
        self.assertFalse(qb.generated_source_matches("html_content = build_html()", html, 'Html'))
        self.assertFalse(qb.generated_source_matches("html_content = " + repr(html) + "\nhtml_content = 'other'", html, 'Html'))
        self.assertFalse(qb.generated_source_matches("html_content = " + repr(html) + "\nhtml_content += 'other'", html, 'Html'))
        self.assertFalse(qb.generated_source_matches("html_content: str = " + repr(html), html, 'Html'))
        self.assertFalse(qb.generated_source_matches("html_content = " + repr(html), html, 'API'))
        self.assertFalse(qb.generated_source_matches("html_content = __import__('os').system('never-execute')", html, 'Html'))

    def test_session_adapter_rejects_unrecognized_or_ambiguous_template(self):
        for code in ('<html></html>', 'const token = getToken(); const token = getToken();'):
            with self.assertRaises(qb.Failure): qb.adapt_page_session(code)
        self.assertIn('function getPageToken()', qb.adapt_page_session('const token = getToken();'))

    @unittest.skipUnless(os.environ.get('KALMES_TEST_NODE') or shutil.which('node'), 'Node.js needed only for JavaScript behavior tests')
    def test_session_helper_port_legacy_and_storage_failure_behaviors(self):
        node = os.environ.get('KALMES_TEST_NODE') or shutil.which('node')
        cases = [
            {'path':'/demo/api/preview','port':'17202','storage':{'demo17202':'{"iframe_token":"fixture-port"}'},'expected':'fixture-port'},
            {'path':'/other/api/preview','port':'8443','storage':{'other8443':'{"iframe_token":"fixture-other"}'},'expected':'fixture-other'},
            {'path':'/demo/api/preview','port':'','storage':{'demo':'{"iframe_token":"fixture-standard"}'},'expected':'fixture-standard'},
            {'path':'/demo/api/preview','port':'17202','storage':{},'expected':'fixture-fallback'},
            {'path':'/demo/api/preview','port':'17202','storage':{'demo17202':'malformed'},'expected':'fixture-fallback'},
            {'path':'/demo/api/preview','port':'17202','storage':{'demo17202':'null'},'expected':'fixture-fallback'},
            {'path':'/demo/api/preview','port':'17202','storage':{'demo17202':'{"iframe_token":12}'},'expected':'fixture-fallback'},
            {'path':'/demo/api/preview','port':'17202','storage':{'demo17202':'{"iframe_token":" "}'},'expected':'fixture-fallback'},
            {'path':'/demo/api/preview','port':'17202','storage':{},'throws':True,'expected':'fixture-fallback'},
        ]
        program = """const fs=require('node:fs'),vm=require('node:vm');
const input=JSON.parse(fs.readFileSync(0,'utf8'));
const results=input.cases.map(c=>{
  let fallback=0;
  const context={window:{location:{pathname:c.path,port:c.port}},
    localStorage:{getItem:k=>{if(c.throws)throw Error('fixture storage denied');return c.storage[k]||null;}},
    getToken:()=>{fallback++;return 'fixture-fallback';}};
  const value=vm.runInNewContext(input.code+'\\ntoken;',context);
  return {value,fallback};
}); process.stdout.write(JSON.stringify(results));"""
        result = subprocess.run([node, '-e', program],input=json.dumps({'code':qb.PAGE_SESSION_BOOTSTRAP,'cases':cases}),text=True,capture_output=True,check=True)
        values=json.loads(result.stdout)
        for case, value in zip(cases,values):
            self.assertEqual(value['value'],case['expected'])
            self.assertEqual(value['fallback'],int(case['expected']=='fixture-fallback'))


if __name__ == "__main__":
    unittest.main()
