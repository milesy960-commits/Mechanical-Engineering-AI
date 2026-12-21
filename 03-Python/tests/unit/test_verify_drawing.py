"""Record-gate fixtures: temporary text files are not CAD evidence or real designs."""
import copy
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from mechcalc.drawing_verification_config import CHECKS, POPUP_WARNING_KEYWORDS, OTHER_FORBIDDEN_NAME_KEYWORDS
from mechcalc.verification import verify_design
from mechcalc.verify_drawing import DISCLAIMER, verify_records


class DrawingRecordTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name) / "project"
        self.base.mkdir()
        for name in ("original.sldprt", "copy.sldprt", "record.log", "bom.csv", "user.log",
                     *(f"check-{k}.log" for k in CHECKS)):
            (self.base / name).write_text(f"test-only nonempty evidence: {name}", encoding="utf-8")
        # P0 example 15-1 already sourced and verified; only bind its IDs to a
        # simulated BOM. All CAD/file evidence here is synthetic for record tests.
        example = Path(__file__).resolve().parents[2] / "examples/verification-shaft-textbook.json"
        claims = json.loads(example.read_text(encoding="utf-8"))
        for claim in claims["checks"]:
            claim["id"] = "S1::" + claim["kind"]
        self.report = verify_design(claims)
        assert self.report["overall"] == "整体通过"
        self.doc = {
            "schema_version": 1, "project_id": "record-test", "design_type": "transmission_shaft",
            "model": {"type": "part", "path": "original.sldprt", "deliverable": "model_only", "drawing_path": ""},
            "drawing_method": {"mode": "screen", "cad_app": "SolidWorks", "cad_version": "2023 SP5.0", "macros": []},
            "popup_log": {"all_events_recorded": True, "events": []},
            "bom": {"source": "model_part_table", "source_model": "original.sldprt", "evidence_format": "export",
                    "evidence": ["bom.csv"], "all_instances_reconciled": True,
                    "objects": [{"id": "S1", "name": "shaft", "bom_row": "1", "quantity": 1, "roles": ["shaft"]}],
                    "gear_stages": []},
            "critical_dimensions": [],
            "parameter_update": {"copy_path": "copy.sldprt", "copy_isolated": True, "original_unchanged": True,
                                 "parameter": "diameter", "unit": "mm", "before": 55, "changed": 56, "restored": 55,
                                 "rebuild_changed": "通过", "rebuild_restored": "通过"},
            "checks": {k: {"result": "通过", "reason": "", "evidence": [f"check-{k}.log"]} for k in CHECKS},
        }
        for k in ("assembly", "engineering_drawing"):
            self.doc["checks"][k].update(result="不适用", reason="single part/model-only test")
        for row in self.report["items"]:
            dimension_log = f"dimension-{row['kind']}.log"
            (self.base / dimension_log).write_text(f"test-only readback: {row['kind']}", encoding="utf-8")
            self.doc["critical_dimensions"].append({"object_id": "S1", "kind": row["kind"], "field": row["field"],
                "unit": "mm", "model_value": row["submitted"], "report_value": row["submitted"], "comparison_tolerance": 0,
                "tolerance_basis": "Exact comparison in tests", "result": "通过", "evidence": [dimension_log]})

    def result(self):
        return verify_records(self.doc, self.report, base_dir=self.base)

    def blocked(self, category):
        result = self.result()
        self.assertEqual(result["overall"], "未完成")
        self.assertIn(category, [b["category"] for b in result["blockers"]])
        return result

    def test_complete(self):
        result = self.result()
        self.assertEqual(result["overall"], "记录完整", result)
        self.assertEqual(result["说明"], DISCLAIMER)
        self.assertEqual(result["blockers"], [])

    def test_other_role_name_disguise(self):
        disguised = {"id": "OTHER1", "name": "cover", "bom_row": "2", "quantity": 1,
                     "roles": ["other"], "classification_basis": "test declared non-transmitting cover"}
        self.doc["bom"]["objects"].append(disguised)
        self.assertEqual(self.result()["overall"], "记录完整")
        for keyword in OTHER_FORBIDDEN_NAME_KEYWORDS:
            with self.subTest(keyword=keyword):
                disguised["name"] = f"spare-{keyword.upper()}-part"
                result = self.blocked("未核验项")
                self.assertIn("名称显示为承载或传动件,不得归为other",
                              [b["reason"] for b in result["blockers"]])

    def test_evidence_outside_project_absolute_and_parent(self):
        outside = self.base.parent / "outside.log"
        outside.write_text("real file outside project", encoding="utf-8")
        for reference in (str(outside), "../outside.log"):
            with self.subTest(reference=reference):
                self.doc["checks"]["drawing_method"]["evidence"] = [reference]
                result = self.blocked("缺证据")
                self.assertTrue(any("项目目录之外" in b["reason"] for b in result["blockers"]))
        self.doc["checks"]["drawing_method"]["evidence"] = [str(self.base / "check-drawing_method.log")]
        self.assertEqual(self.result()["overall"], "记录完整")

    def test_evidence_same_file_reused_between_checks_and_dimensions(self):
        ref = self.doc["checks"]["drawing_method"]["evidence"][0]
        self.doc["checks"]["popup_log"]["evidence"] = [ref]
        result = self.blocked("缺证据")
        self.assertTrue(any("SHA-256重复" in b["reason"] for b in result["blockers"]))
        self.doc["checks"]["popup_log"]["evidence"] = ["check-popup_log.log"]
        self.doc["critical_dimensions"][0]["evidence"] = [ref]
        self.blocked("缺证据")

    def test_evidence_copy_renamed_and_same_item_duplicate(self):
        ref = self.doc["critical_dimensions"][0]["evidence"][0]
        renamed = self.base / "different-name.txt"
        renamed.write_bytes((self.base / ref).read_bytes())
        self.doc["critical_dimensions"][1]["evidence"] = [renamed.name]
        self.blocked("缺证据")
        self.doc["critical_dimensions"][1]["evidence"] = [f"dimension-{self.doc['critical_dimensions'][1]['kind']}.log"]
        self.doc["critical_dimensions"][0]["evidence"] = [ref, "./" + ref]
        self.blocked("缺证据")

    def test_image_format_signatures(self):
        # Signature-only byte fixtures, not actual screenshots.
        headers = {"png": b"\x89PNG\r\n\x1a\n", "jpg": b"\xff\xd8\xff", "jpeg": b"\xff\xd8\xff",
                   "webp": b"RIFF\x00\x00\x00\x00WEBP", "bmp": b"BM"}
        for suffix, header in headers.items():
            with self.subTest(suffix=suffix):
                name = f"image.{suffix}"
                path = self.base / name
                self.doc["checks"]["drawing_method"]["evidence"] = [name]
                path.write_bytes(b"text pretending to be an image")
                self.blocked("缺证据")
                path.write_bytes(header + b"test-only signature")
                self.assertEqual(self.result()["overall"], "记录完整")
        (self.base / "image.png").write_bytes(headers["jpeg"])
        self.doc["checks"]["drawing_method"]["evidence"] = ["image.png"]
        self.blocked("缺证据")

    def test_text_json_xlsx_and_pdf_format(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr("test.xml", "<test/>")
        samples = {"txt": (b"\xff\xfe\xff", "有效文本".encode("utf-8")),
                   "csv": (b"  \n", b"name,quantity\nshaft,1\n"),
                   "json": (b"{bad json", b'{"test": 1}'),
                   "xlsx": (b"PK\x03\x04invalid zip", buffer.getvalue()),
                   "pdf": (b"not a PDF", b"%PDF-1.7\n test only")}
        for suffix, (bad, good) in samples.items():
            with self.subTest(suffix=suffix):
                name = f"format.{suffix}"
                path = self.base / name
                self.doc["checks"]["drawing_method"]["evidence"] = [name]
                path.write_bytes(bad)
                self.blocked("缺证据")
                path.write_bytes(good)
                self.assertEqual(self.result()["overall"], "记录完整")

    def test_evidence_audit_size_and_hash(self):
        result = self.result()
        self.assertEqual(result["overall"], "记录完整")
        entries = result["evidence_files"]
        self.assertEqual(len(entries), len(CHECKS) + len(self.report["items"]) + 1)
        self.assertEqual(len({x["sha256"] for x in entries}), len(entries))
        for item in entries:
            data = (self.base / item["path"]).read_bytes()
            self.assertEqual(item["sha256"], hashlib.sha256(data).hexdigest())
            self.assertEqual(item["size_bytes"], len(data))
        self.doc["checks"]["drawing_method"]["evidence"] = ["absent.log"]
        failed = self.blocked("缺证据")
        self.assertEqual(len(failed["evidence_files"]), len(entries)-1)

    def test_missing_evidence(self):
        self.doc["checks"]["critical_dimensions"]["evidence"] = []
        self.blocked("缺证据")

    def test_empty_or_nonexistent_file(self):
        (self.base / "empty.log").touch()
        for name in ("empty.log", "absent.log", "."):
            self.doc["checks"]["drawing_method"]["evidence"] = [name]
            with self.subTest(name=name):
                self.blocked("缺证据")

    def test_missing_required_kind(self):
        self.report["items"] = self.report["items"][1:]
        result = self.blocked("缺必验项")
        self.assertEqual(result["未声明的必验项"][0]["object_id"], "S1")

    def test_BOM_second_shaft_never_inferred_from_report(self):
        self.doc["bom"]["objects"].append({"id": "S2", "name": "shaft2", "bom_row": "2", "quantity": 1, "roles": ["shaft"]})
        result = self.blocked("缺必验项")
        self.assertEqual({x["object_id"] for x in result["未声明的必验项"]}, {"S2"})
        self.assertEqual(len(result["未声明的必验项"]), 2)

    def test_BOM_evidence_and_source_required(self):
        self.doc["bom"]["source"] = "verification_report"
        self.doc["bom"]["evidence"] = []
        self.blocked("缺证据")
        self.blocked("未核验项")

    def test_BOM_quantity_must_expand(self):
        self.doc["bom"]["objects"][0]["quantity"] = 3
        self.blocked("未核验项")

    def test_BOM_missing_export_or_screenshot_type(self):
        self.doc["bom"]["evidence"] = ["record.log"]
        self.blocked("缺证据")

    def test_core_checks_cannot_be_exempted(self):
        for name in ("drawing_method", "popup_log", "critical_dimensions", "parameter_update", "calculation_coverage"):
            with self.subTest(name=name):
                old = self.doc["checks"][name].copy()
                self.doc["checks"][name].update(result="不适用", reason="test")
                self.blocked("未核验项")
                self.doc["checks"][name] = old

    def test_not_applicable_must_have_reason_and_evidence(self):
        self.doc["checks"]["assembly"].update(reason="", evidence=[])
        self.blocked("未核验项")
        self.blocked("缺证据")

    def test_model_copy_distinct_and_isolated(self):
        self.doc["parameter_update"]["copy_path"] = "./original.sldprt"
        self.blocked("未核验项")
        self.doc["parameter_update"]["copy_path"] = "copy.sldprt"
        self.doc["parameter_update"]["copy_isolated"] = False
        self.blocked("未核验项")

    def test_parameter_changed_and_restored(self):
        self.doc["parameter_update"]["restored"] = 56
        self.blocked("未核验项")

    def test_all_warning_keywords_block_unreported_dismissal(self):
        for keyword in POPUP_WARNING_KEYWORDS:
            self.doc["popup_log"]["events"] = [{"original_text": keyword.upper(), "cause": "test", "action": "dismissed",
                 "status": "已处理", "evidence": ["record.log"], "reported_before_dismissal": False}]
            with self.subTest(keyword=keyword):
                self.blocked("未处理警告")

    def test_reported_resolved_warning_with_decision(self):
        event = {"original_text": "Rebuild Warning", "cause": "test", "action": "user-approved repair", "status": "已处理",
                 "evidence": ["record.log"], "reported_before_dismissal": True, "user_decision": "approved", "user_report_evidence": ["user.log"]}
        self.doc["popup_log"]["events"] = [event]
        self.assertEqual(self.result()["overall"], "记录完整")
        event["status"] = "待处理"
        self.blocked("未处理警告")

    def test_empty_log_must_explicitly_confirm(self):
        self.doc["popup_log"]["all_events_recorded"] = False
        self.blocked("未处理警告")

    def test_macro_metadata_required(self):
        self.doc["drawing_method"]["mode"] = "mixed"
        self.blocked("未核验项")
        self.doc["drawing_method"]["macros"] = [{"filename": "test.bas", "version": "test-version"}]
        self.assertEqual(self.result()["overall"], "记录完整")

    def test_calculation_failure_even_if_overall_tampered(self):
        self.report["items"][0]["status"] = "不满足"
        self.blocked("验算不满足")
        self.report["items"][0]["status"] = "无法核验"
        self.blocked("未核验项")

    def test_incomplete_or_estimated_report_row(self):
        self.report["items"][0]["source_quality"] = "估读值"
        self.blocked("未核验项")
        self.report["items"][0].pop("source_quality")
        self.report["items"][0].pop("source")
        self.blocked("未核验项")

    def test_readback_disagrees_with_report_or_value_missing(self):
        item = self.doc["critical_dimensions"][0]
        item["model_value"] += 1
        self.blocked("未核验项")
        item["report_value"] = item["model_value"]
        self.blocked("未核验项")
        self.doc["critical_dimensions"] = []
        self.blocked("未核验项")

    def test_reducer_missing_objects_and_gear_strength(self):
        self.doc["design_type"] = "two_stage_spur_reducer"
        for i in (1, 2):
            for k in ("P", "G"):
                self.doc["bom"]["objects"].append({"id": f"{k}{i}", "name": "gear", "bom_row": f"{k}{i}", "quantity": 1, "roles": ["gear"]})
            self.doc["bom"]["gear_stages"].append({"id": f"ST{i}", "pinion_id": f"P{i}", "gear_id": f"G{i}", "pairing_basis": "test"})
        result = self.blocked("缺必验项")
        self.assertEqual({x["object_id"] for x in result["未声明的必验项"] if x["kind"] == "spur_gear_strength"}, {"ST1", "ST2"})
        self.assertTrue({"ST1", "ST2"}.issubset({x["object_id"] for x in result["未声明的必验项"] if x["kind"] == "stage"}))
        for i in (1, 2):
            for field in ("contact_strength", "bending_strength"):
                self.report["items"].append({"id": f"ST{i}::spur_gear_strength", "kind": "spur_gear_strength", "field": field, "status": "满足"})
        self.assertTrue(any(b["location"] == "ST1::spur_gear_strength" and b["category"] == "未核验项" for b in self.result()["blockers"]))

    def test_assembly_check_not_skippable(self):
        self.doc["model"]["type"] = "assembly"
        self.doc["bom"]["source"] = "assembly_bom"
        self.blocked("未核验项")
        self.doc["checks"]["assembly"]["result"] = "通过"
        self.doc["assembly"] = {"interference_count": 0, "floating_count": 0, "unconstrained_count": 0, "mates_verified": True}
        self.assertEqual(self.result()["overall"], "记录完整")
        self.doc["assembly"]["floating_count"] = 1
        self.blocked("未核验项")

    def test_engineering_drawing_required(self):
        self.doc["model"].update(deliverable="model_and_drawing", drawing_path="record.log")
        self.blocked("未核验项")
        self.doc["checks"]["engineering_drawing"]["result"] = "通过"
        self.doc["engineering_drawing"] = {"dimension_chain_closed": True, "title_block_matches": True,
                                           "parts_list_matches": True, "critical_dimensions_marked": True}
        self.assertEqual(self.result()["overall"], "记录完整")
        self.doc["engineering_drawing"]["critical_dimensions_marked"] = False
        self.blocked("未核验项")

    def test_cli_exit_and_malformed_json(self):
        checklist, report = self.base / "checklist.json", self.base / "report.json"
        report.write_text(json.dumps(self.report, ensure_ascii=False), encoding="utf-8")
        for expected in (0, 1):
            checklist.write_text(json.dumps(self.doc, ensure_ascii=False), encoding="utf-8")
            process = subprocess.run([sys.executable, "-m", "mechcalc.verify_drawing", str(checklist), str(report)], capture_output=True, encoding="utf-8")
            self.assertEqual(process.returncode, expected, process.stderr)
            self.assertEqual(json.loads(process.stdout)["overall"], "记录完整" if expected == 0 else "未完成")
            self.doc["checks"]["drawing_method"]["evidence"] = []
        checklist.write_text("{", encoding="utf-8")
        process = subprocess.run([sys.executable, "-m", "mechcalc.verify_drawing", str(checklist), str(report)], capture_output=True, encoding="utf-8")
        self.assertEqual(process.returncode, 1)
        self.assertEqual(json.loads(process.stdout)["overall"], "未完成")
