import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
BETA = ROOT / "08-Projects/T002-shaft-beta"
D002 = ROOT / "08-Projects/D002-API闭环/design-gate/example-15-1"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def run(folder):
    return subprocess.run([sys.executable, "-X", "utf8", "-B", str(HERE/"validate_part.py"), str(folder)],
                          cwd=folder, capture_output=True, encoding="utf8", timeout=30)


class Contract(unittest.TestCase):
    def test_packages(self):
        for folder in (BETA, D002):
            result = run(folder)
            self.assertEqual(result.returncode, 0, result.stderr)

    def reject(self, field, change, reason=""):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            part = read(BETA/"part.json")
            change(part)
            (root/"part.json").write_text(json.dumps(part), encoding="utf8")
            result = run(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("ERROR " + field + ": " + reason, result.stderr)
            self.assertEqual(list(root.rglob("*")), [root/"part.json"])

    def test_missing(self):
        self.reject("/validation_mode", lambda p: p.pop("validation_mode"))

    def test_unknown(self):
        self.reject("/segments/0/extra", lambda p: p["segments"][0].update(extra=True))

    def test_duplicate(self):
        self.reject("/slots/0/id", lambda p: p["slots"][0].update(id="hub"))

    def test_source(self):
        self.reject("/sources/segments/0/length_mm", lambda p: p["sources"].pop("/segments/0/length_mm"))

    def test_length(self):
        self.reject("/segments/3/length_mm", lambda p: p["segments"][3].update(length_mm=0))

    def test_crossing(self):
        self.reject("/slots/0/end_x_mm", lambda p: p["slots"][0].update(end_x_mm=103))

    def test_datum(self):
        self.reject("/gtol/0/datum", lambda p: p["gtol"][0].update(datum="B"))
        self.reject("/datums/A", lambda p: p["datums"].update(A="absent.axis"))

    def test_escape(self):
        self.reject("/attachments/0", lambda p: p.update(attachments=["../other.json"]), "path outside")

    def test_release(self):
        self.reject("/release", lambda p: p.update(release=True))

    def test_design(self):
        for field in ("operating_conditions", "material", "calculation_evidence"):
            def missing(p):
                p.update(validation_mode="design", material="steel",
                         operating_conditions={"speed_rpm":100, "torque_Nm":1},
                         calculation_evidence=["calc.json"])
                p.pop(field)
            self.reject("/"+field, missing)

    def test_beta(self):
        p, expected = read(BETA/"part.json"), read(BETA/"expected.json")
        segments = p["segments"]
        self.assertEqual(len(p["slots"]), 1)
        self.assertEqual(p["holes"], [])
        slot = p["slots"][0]
        dims = {s["id"]+".diameter":s["diameter_mm"] for s in segments}
        dims.update({s["id"]+".length":s["length_mm"] for s in segments[:-1]})
        dims.update({"overall":sum(s["length_mm"] for s in segments),
                     "drive.length":slot["end_x_mm"]-slot["start_x_mm"],
                     "drive.start_from_segment":slot["start_x_mm"]-segments[0]["length_mm"],
                     "drive.width":slot["width_mm"],
                     "drive.diameter_minus_depth":segments[1]["diameter_mm"]-slot["depth_mm"]})
        self.assertEqual(dims, expected["dimensions_mm"])
        for key in ("gtol","datums","roughness_um"):
            self.assertEqual(p[key], expected[key])
        views = p["views"]
        self.assertEqual([views["main"],views["end"]]+[s["label"]+"-"+s["label"] for s in views["sections"]]
                         + views["details"] + views["breakouts"], expected["views"])

    def test_volume(self):
        # Integrate the actual cylindrical cap above the stadium-shaped slot floor.
        p = read(BETA/"part.json")
        slot, = p["slots"]
        self.assertEqual(slot["form"], "A")
        volume = sum(math.pi*(s["diameter_mm"]/2)**2*s["length_mm"] for s in p["segments"])
        radius = next(s["diameter_mm"]/2 for s in p["segments"] if s["id"] == slot["segment"])
        r = slot["width_mm"]/2
        straight = slot["end_x_mm"]-slot["start_x_mm"]-2*r
        step = r/100000
        for i in range(100000):
            z = (i+.5)*step
            height = math.sqrt(radius**2-z**2)-radius+slot["depth_mm"]
            volume -= 2*step*height*(straight+2*math.sqrt(r**2-z**2))
        print(f"beta volume {volume:.6f} mm3")
        self.assertAlmostEqual(volume, read(BETA/"expected.json")["volume_mm3"], delta=.01)

    def test_migration(self):
        p = read(D002/"part.json")
        base, model, drawing = (p["trace"][k] for k in ("base","features","drawing"))
        base.update(units=p["units"], axis=p["axis"].removeprefix("+"),
                    segments=[{k:v for k,v in s.items() if k!="id"} for s in p["segments"]])
        model.update(keyways=[], left_end_holes=p["holes"], shoulder_fillets=p["finishes"]["fillets"],
                     end_chamfers=p["finishes"]["chamfers"])
        for slot in p["slots"]:
            self.assertEqual(slot["direction"], "+Y")
            model["keyways"].append(dict({k:v for k,v in slot.items() if k not in ("id","direction")},
                                         segment=int(slot["segment"][1:])))
        drawing.update(fit_tolerances=p["fits"], technical_requirements=p["technical"],
                       geometric_tolerances=[])
        for k,v in p["datums"].items():
            self.assertEqual(v, drawing["datums"][k]["dimension"]+".axis")
        for key, dest in (("title","drawing_name"),("id","drawing_number"),("material","material"),("notice","notice")):
            self.assertEqual(p[key],drawing["title"][dest])
        for item in p["gtol"]:
            drawing["geometric_tolerances"].append(dict(feature=item["target"],symbol=item["kind"],
                value=item["mm"],**({"datum":item["datum"]} if "datum" in item else {})))
        for row in drawing["surface_roughness"]:
            vals = {p["roughness_um"][face] for face in row.pop("faces")}
            self.assertEqual(len(vals),1)
            row["value"] = vals.pop()
        layout = p["layout"]
        for target in layout["targets"]:
            if target["symbol"]=="Ra":
                value = p["roughness_um"][target.pop("face")]
                if "feature" not in target:
                    target["roughness"] = format(value,"g")
                else:
                    self.assertEqual(value,next(r["value"] for r in drawing["surface_roughness"]
                                                if r["feature"]==target["feature"]))
        self.assertEqual(p["trace"]["roughness_status"]["D4.cylinder"],"依据待核")
        names = ["shaft.json", "model-02-input.json", "drawing-02/axial-dimensions.json",
                 "drawing-02/drawing-parameters.json", "drawing-02/leader-plan.json"]
        self.assertEqual(p["attachments"], names)
        for filename, restored in zip(names, (base,model,p["axial_chain"],drawing,layout), strict=True):
            with self.subTest(filename=filename):
                self.assertEqual(read(D002/filename), restored, filename+" vs part.json")
