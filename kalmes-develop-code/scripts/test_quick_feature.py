"""Offline feature-level contract tests; no live services or credentials."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlsplit

import quick_build as qb
import quick_feature as qf
from test_quick_build import FakeKalmes


def proposed():
    return qf.prepare_definition({
        "collectionName": "demo", "displayName": "測試",
        "columns": [{"key": "amount", "name1": "金額", "name2": "Amount", "type": "number",
                     "required": True, "hidden": False, "index": 0,
                     "rolePermissions": {"r": ["Operator"], "w": ["Operator"]}}]})


class FeatureServer(FakeKalmes):
    def __init__(self):
        super().__init__()
        self.definition = None
        self.corrupt_definition = False

    def request(self, method, path, body=None, **kwargs):
        if urlsplit(path).path == "extracode/dataManagementConfigApi" and method == "GET":
            self.calls.append((method, path, None))
            return {"data": [copy.deepcopy(self.definition)] if self.definition else [], "system_roles": ["Operator"]}
        if method == "POST" and path == "extracode/dataManagementConfigApi":
            self.calls.append((method, path, copy.deepcopy(body)))
            self.definition = {"id": "definition-demo", **copy.deepcopy(body)}
            for field in ("columns", "languagePack"):
                for index, row in enumerate(self.definition[field]):
                    row.setdefault("id", field + "-assigned-" + str(index))
            if self.corrupt_definition:
                self.definition["columns"] = []
            return {"status": True}
        return super().request(method, path, body, **kwargs)


class FeatureTests(unittest.TestCase):
    def setUp(self):
        self.server = FeatureServer()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_new_feature_preview_is_read_only_with_complete_standard_language(self):
        definition = proposed()
        _, plans, report = qf.preview_feature(self.server, definition, "demo")
        self.assertEqual(report["definition_action"], "create")
        self.assertEqual(len(plans), 4)
        self.assertTrue(all(m == "GET" for m, _, _ in self.server.calls))
        self.assertIn("add", {r["key"] for r in definition["languagePack"]})

    def test_requested_data_only_creates_no_history_sources(self):
        result = qf.apply_feature(self.server, proposed(), "demo", self.tmp.name, outputs=["dataApi", "dataPage"])
        self.assertEqual(set(self.server.sources), {"demoDataApi.py", "demoDataPage.py"})
        self.assertEqual(len(result["outputs"]), 2)

    def test_one_apply_creates_definition_and_four_verified_sources(self):
        result = qf.apply_feature(self.server, proposed(), "demo", self.tmp.name)
        self.assertEqual(len(self.server.sources), 4)
        mutations = [(m, p) for m, p, _ in self.server.calls if m != "GET"]
        self.assertEqual(mutations[0], ("POST", "extracode/dataManagementConfigApi"))
        journal = json.loads((Path(result["recovery_directory"]) / "feature-journal.json").read_text())
        self.assertEqual(journal["user_manual_acceptance"], "pending")
        self.assertIn("generated", journal["status"])
        self.assertEqual(result["definition_id"], "definition-demo")
        self.assertIn("readback passed", result["validation"]["source_and_metadata"])

    def test_different_existing_schema_rejected_without_writes(self):
        self.server.definition = {"id": "definition-demo", **proposed(), "displayName": "Other"}
        with self.assertRaises(qb.Failure):
            qf.apply_feature(self.server, proposed(), "demo", self.tmp.name)
        self.assertTrue(all(m == "GET" for m, _, _ in self.server.calls))

    def test_orphan_source_collision_does_not_create_definition(self):
        self.server.add_existing()
        with self.assertRaises(qb.Failure):
            qf.apply_feature(self.server, proposed(), "demo", self.tmp.name, overwrite=True)
        self.assertIsNone(self.server.definition)
        self.assertTrue(all(m == "GET" for m, _, _ in self.server.calls))

    def test_unknown_role_rejected_before_any_write(self):
        definition = proposed()
        definition["columns"][0]["rolePermissions"]["w"] = ["Invented"]
        with self.assertRaises(qb.Failure):
            qf.apply_feature(self.server, definition, "demo", self.tmp.name)
        self.assertTrue(all(m == "GET" for m, _, _ in self.server.calls))

    def test_generated_embedded_ids_do_not_hide_schema_or_label_changes(self):
        definition = proposed()
        saved = copy.deepcopy(definition)
        for field in ("columns", "languagePack"):
            for index, row in enumerate(saved[field]):
                row["id"] = field + str(index)
        self.assertTrue(qf.definition_matches(saved, definition))
        saved["columns"][0]["required"] = False
        self.assertFalse(qf.definition_matches(saved, definition))
        saved = copy.deepcopy(definition)
        saved["languagePack"][0]["name"] = "Changed"
        self.assertFalse(qf.definition_matches(saved, definition))

    def test_generated_id_cannot_collide_with_existing_id_in_either_order(self):
        expected = [{"key": "a", "id": "existing"}, {"key": "b"}]
        actual = [dict(row, id="existing") for row in expected]
        self.assertFalse(qb.embedded_rows_match(actual, expected))
        self.assertFalse(qb.embedded_rows_match(list(reversed(actual)), list(reversed(expected))))

    def test_failed_readback_keeps_definition_and_journal_no_source_writes(self):
        self.server.corrupt_definition = True
        with self.assertRaises(qb.Failure):
            qf.apply_feature(self.server, proposed(), "demo", self.tmp.name)
        self.assertIsNotNone(self.server.definition)
        self.assertEqual(self.server.sources, {})
        journals = list(Path(self.tmp.name).rglob("feature-journal.json"))
        self.assertEqual(len(journals), 1)
        self.assertIn("stopped", json.loads(journals[0].read_text())["status"])
        self.assertFalse(any(m == "DELETE" for m, _, _ in self.server.calls))

    def test_existing_source_requires_overwrite_and_successful_reuse(self):
        self.server.definition = {"id": "definition-demo", **proposed()}
        self.server.add_existing()
        with self.assertRaises(qb.Failure):
            qf.apply_feature(self.server, proposed(), "demo", self.tmp.name)
        self.assertTrue(all(m == "GET" for m, _, _ in self.server.calls))
        result = qf.apply_feature(self.server, proposed(), "demo", self.tmp.name, overwrite=True)
        self.assertEqual(result["definition_action"], "reuse")
        self.assertFalse(any(m == "POST" and p == "extracode/dataManagementConfigApi" for m, p, _ in self.server.calls))

    def test_template_changed_after_definition_write_stops_before_source_write(self):
        original = self.server.request
        def request(method, path, body=None, **kwargs):
            result = original(method, path, body, **kwargs)
            if method == "POST" and path == "extracode/dataManagementConfigApi":
                self.server.templates["extraCode/download/datamngApi.code"] += "\n# changed after preview\n"
            return result
        self.server.request = request
        with self.assertRaises(qb.Failure):
            qf.apply_feature(self.server, proposed(), "demo", self.tmp.name)
        self.assertEqual(self.server.sources, {})
        self.assertIsNotNone(self.server.definition)


if __name__ == "__main__":
    unittest.main()
