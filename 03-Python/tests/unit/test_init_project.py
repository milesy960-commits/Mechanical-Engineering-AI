"""Test neutral project scaffolding and P1 interoperability with temporary files."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from mechcalc.drawing_verification_config import DESIGN_PROFILES
from mechcalc.init_project import INITIAL_FILES, MAX_PATH_LENGTH, PROJECT_DIRECTORIES, REPO_ROOT, init_project, main


class InitProjectTests(unittest.TestCase):
    def setUp(self):
        # Windows sandbox TEMP may itself be nearly 200 UTF-16 units. Use an
        # isolated test-only directory under the known repo, removed by cleanup.
        self.temp = tempfile.TemporaryDirectory(prefix="p2-test-", dir=REPO_ROOT / "03-Python")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve() / "projects"
        self.root.mkdir()

    def create(self, project_id="P001", name="Neutral project", design_type="other"):
        return init_project(project_id, name, design_type, projects_root=self.root)

    def read(self, path):
        return json.loads(path.read_text(encoding="utf-8"))

    def test_empty_project_structure_and_unverified_status(self):
        target = self.create()
        self.assertEqual(target.name, "P001-Neutral project")
        dirs = {p.relative_to(target).as_posix() for p in target.rglob("*") if p.is_dir()}
        files = {p.relative_to(target).as_posix() for p in target.rglob("*") if p.is_file()}
        self.assertEqual(dirs, set(PROJECT_DIRECTORIES))
        self.assertEqual(files, set(INITIAL_FILES))
        self.assertEqual(list((target / "03-Verification").iterdir()), [])
        self.assertEqual({p.name for p in (target / "07-Inspection").iterdir()}, {"evidence"})
        meta = self.read(target / "project.json")
        self.assertEqual(meta["project_id"], "P001")
        self.assertEqual(meta["project_name"], "Neutral project")
        self.assertEqual(meta["status"], "未完成")
        self.assertEqual(meta["verification_status"], "未验证")
        self.assertEqual(meta["artifact_index"], [])

    def test_command_initializes_and_rejects_duplicate(self):
        # Exercise the CLI entry point with a temporary repository layout, so
        # the real 08-Projects remains unchanged during tests.
        fake = self.root / "repo"
        for path in ("08-Projects/templates/project.json", "08-Projects/templates/lessons-learned.md",
                     "08-Projects/PROJECT-TEMPLATE.md", "10-Documentation/templates/drawing-verification-checklist.json"):
            dest = fake / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes((REPO_ROOT / path).read_bytes())
        argv = ["--id", "C1", "--name", "通用", "--design-type", "other"]
        with patch("mechcalc.init_project.REPO_ROOT", fake.resolve()):
            for expected in (0, 1):
                output = io.StringIO()
                with redirect_stdout(output):
                    self.assertEqual(main(argv), expected)
                result = json.loads(output.getvalue())
                self.assertEqual(result["status"], "未完成" if expected == 0 else "创建失败")
        self.assertTrue((fake / "08-Projects/C1-通用/checklist.json").is_file())

    def test_all_design_profiles_and_other_reuse_P1_template(self):
        original = self.read(REPO_ROOT / "10-Documentation/templates/drawing-verification-checklist.json")
        for i, kind in enumerate(("other", *DESIGN_PROFILES)):
            with self.subTest(kind=kind):
                target = self.create(f"P{i}", "Common", kind)
                self.assertEqual(self.read(target / "project.json")["design_type"], kind)
                expected = dict(original, project_id=f"P{i}", design_type=kind)
                self.assertEqual(self.read(target / "checklist.json"), expected)

    def test_chinese_names_and_shared_templates(self):
        target = self.create("项目01", "支架与螺栓连接")
        self.assertEqual(target.name, "项目01-支架与螺栓连接")
        meta = self.read(target / "project.json")
        self.assertEqual(meta["project_name"], "支架与螺栓连接")
        self.assertEqual(meta["design_type"], "other")
        brief = (target / "01-Inputs/project-brief.md").read_text(encoding="utf-8")
        self.assertEqual(brief, (REPO_ROOT / "08-Projects/PROJECT-TEMPLATE.md").read_text(encoding="utf-8"))
        lessons = (target / "09-Lessons-Learned/lessons-learned.md").read_text(encoding="utf-8")
        for field in ("日期", "现象", "根因", "修复", "本应拦住它的检查关口", "可推广的通用场景"):
            self.assertIn(field, lessons)

    def test_existing_project_not_overwritten_case_insensitive(self):
        target = self.create()
        marker = target / "01-Inputs/keep.txt"
        marker.write_text("must remain", encoding="utf-8")
        before = (target / "project.json").read_bytes()
        for pid, name in (("P001", "Neutral project"), ("p001", "NEUTRAL PROJECT")):
            with self.subTest(pid=pid, name=name):
                with self.assertRaises(FileExistsError):
                    self.create(pid, name)
        self.assertEqual((target / "project.json").read_bytes(), before)
        self.assertEqual(marker.read_text(encoding="utf-8"), "must remain")

    def test_windows_illegal_chars_and_trailing_dot_or_space(self):
        for invalid in [*(f"x{c}y" for c in '<>:"/\\|?*'), "end.", "end ", "\x01name", "", " ", ".", ".."]:
            for field in ("id", "name"):
                with self.subTest(invalid=invalid, field=field):
                    with self.assertRaises(ValueError):
                        self.create(invalid, "safe") if field == "id" else self.create("P001", invalid)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_windows_device_names_including_extensions(self):
        names = ["CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))]
        for name in names:
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    self.create(name.lower(), "safe")
                with self.assertRaises(ValueError):
                    self.create("P001", name.lower() + ".txt")
        self.assertEqual(list(self.root.iterdir()), [])

    def test_escape_names_and_invalid_design_type(self):
        for invalid in ("../escape", "..\\escape", str(self.root.parent / "escape"), "D:\\outside"):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    self.create("P001", invalid)
        with self.assertRaises(ValueError):
            self.create(design_type="bespoke_unregistered_type")
        self.assertEqual(list(self.root.iterdir()), [])
        self.assertFalse((self.root.parent / "escape").exists())

    def test_path_length_enforces_longest_descendant(self):
        # ASCII boundary case, computed against the real resolved temp root.
        longest = max((*PROJECT_DIRECTORIES, *INITIAL_FILES), key=lambda p: len(str(Path(p))))
        fixed = len(str(self.root / "P-" / longest).encode("utf-16-le")) // 2
        at_limit = "x" * (MAX_PATH_LENGTH - fixed)
        self.assertTrue(at_limit)
        with self.assertRaises(ValueError):
            self.create("P", at_limit + "x")
        self.assertEqual(list(self.root.iterdir()), [])
        target = self.create("P", at_limit)
        self.assertEqual(max(len(str(p).encode("utf-16-le")) // 2 for p in target.rglob("*")), MAX_PATH_LENGTH)

    def test_P1_empty_project_and_evidence_path_integration(self):
        target = self.create("P001", "连接试验", next(iter(DESIGN_PROFILES)))
        report_path = target / "03-Verification/verification-report.json"
        checklist_path = target / "checklist.json"
        command = [sys.executable, "-m", "mechcalc.verify_drawing", str(checklist_path), str(report_path)]

        def run():
            process = subprocess.run(command, capture_output=True, encoding="utf-8")
            self.assertEqual(process.returncode, 1, process.stderr)
            self.assertEqual(process.stderr, "")
            result = json.loads(process.stdout)
            self.assertEqual(result["overall"], "未完成")
            return result

        self.assertTrue(run()["blockers"])
        # A deliberately incomplete, TEST-ONLY P0 record lets the P1 command
        # traverse evidence validation without fabricating a passing report.
        report_path.write_text(json.dumps({"overall": "整体未通过", "items": []}, ensure_ascii=False), encoding="utf-8")
        evidence = target / "07-Inspection/evidence/probe.log"
        evidence.write_text("test-only UTF-8 evidence", encoding="utf-8")
        checklist = self.read(checklist_path)
        reference = "07-Inspection/evidence/probe.log"
        checklist["checks"]["drawing_method"]["evidence"] = [reference]
        checklist_path.write_text(json.dumps(checklist, ensure_ascii=False), encoding="utf-8")
        result = run()
        self.assertEqual(len(result["evidence_files"]), 1)
        self.assertEqual(result["evidence_files"][0]["path"], reference)
        self.assertFalse(any(b["category"] == "缺证据" and b["location"].startswith("checks.drawing_method.evidence")
                             for b in result["blockers"]))
        # A different directory is not a project-local evidence file.
        outside = self.root / "outside.log"
        outside.write_text("test outside project", encoding="utf-8")
        checklist["checks"]["drawing_method"]["evidence"] = ["../outside.log"]
        checklist_path.write_text(json.dumps(checklist, ensure_ascii=False), encoding="utf-8")
        result = run()
        self.assertEqual(result["evidence_files"], [])
        self.assertTrue(any(b["category"] == "缺证据" and "项目目录之外" in b["reason"] for b in result["blockers"]))
