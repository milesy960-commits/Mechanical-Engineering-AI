"""Offline replay and fault injections on read-only evidence, without CAD."""
from pathlib import Path
import unittest

import ezdxf

from compare import SOURCES, annotation_rows, dim_rows, frame_rows, sw_dimensions

ROOT = Path(__file__).resolve().parents[2]
LOG = ROOT / "08-Projects/D002-API闭环/design-gate/example-15-1/drawing-02/review-11/run-B/run.log"


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.log = LOG.read_text(encoding="utf-8-sig")
        cls.docs = {k: ezdxf.readfile(ROOT / "09-Testing/T-004" / path) for k, path in SOURCES.items()}

    def test_archived_drawing(self):
        for reader, n in ((dim_rows, 23), (frame_rows, 7), (annotation_rows, 18)):
            rows = list(reader(self.log, self.docs))
            self.assertEqual(len(rows), n)
            self.assertTrue(all(r["match"] for r in rows))

    def test_tolerance_change_same_nominal(self):
        # Two same-nominal features share this deviation. Only the first changes.
        log = self.log.replace("TEXT DIM D3 0.030 ", "TEXT DIM D3 0.031 ")
        self.assertEqual([r["id"] for r in dim_rows(log, self.docs) if not r["match"]], ["D3"])

    def test_lost_brackets(self):
        log = self.log.replace("(50)", "50")
        self.assertEqual([r["id"] for r in dim_rows(log, self.docs) if not r["match"]], ["A8"])

    def test_changed_datum(self):
        log = self.log.replace("<IGTOL-SYMMETRY> 0.012 C", "<IGTOL-SYMMETRY> 0.012 D")
        self.assertEqual([r["feature"] for r in frame_rows(log, self.docs) if not r["match"]], ["keyway_1"])

    def test_ambiguous_anchor(self):
        log = self.log.replace("pos=103.2400,", "pos=999.0000,", 1)
        with self.assertRaises(ValueError):
            sw_dimensions(log)


if __name__ == "__main__":
    unittest.main()
