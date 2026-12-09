"""Tests for recommender.py, using a tiny hand-worked dataset."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import make_example_data  # noqa: E402
import recommender as r  # noqa: E402

MODULES = [
    r.Module("E1", "Early one", "early"),
    r.Module("E2", "Early two", "early"),
    r.Module("L1", "Later one", "later"),
    r.Module("L2", "Later two", "later"),
]
MARKS = {
    "s1": {"E1": 80, "E2": 60, "L1": 75, "L2": 50},
    "s2": {"E1": 90, "E2": 75, "L1": 60, "L2": 80},
    "s3": {"E1": 65, "E2": 72, "L1": 71},
    "s4": {"E1": 75, "E2": 50, "L1": 40},
}
FORBIDDEN = {"support", "both", "takers", "well", "students", "n_students"}


def keys_in(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from keys_in(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from keys_in(v)


class TestRules(unittest.TestCase):
    def test_did_well_threshold(self):
        self.assertEqual(r.did_well({"a": 70, "b": 69}, "threshold", 70), {"a": True, "b": False})

    def test_did_well_own_average_mean_is_not_above(self):
        self.assertEqual(r.did_well({"a": 70, "b": 70}, "own_average", 70), {"a": False, "b": False})
        self.assertEqual(r.did_well({"a": 80, "b": 60}, "own_average", 70), {"a": True, "b": False})

    def test_weights(self):
        self.assertEqual(r.weights({"a": 80, "b": 60, "c": 70}, "threshold", 70), {"a": 80, "c": 70})
        self.assertEqual(r.weights({"a": 80, "b": 60, "c": 70}, "own_average", 70), {"a": 10})


class TestTable(unittest.TestCase):
    def setUp(self):
        self.t = r.build_table(MARKS, MODULES, "threshold", 70)

    def test_support_counts_only_takers(self):
        self.assertEqual(self.t.support["E1"]["L1"], 3)
        self.assertEqual(self.t.support["E1"]["L2"], 2)  # s4 did not take L2
        self.assertEqual(self.t.support["E2"]["L2"], 1)

    def test_links(self):
        self.assertAlmostEqual(r.link(self.t, "E1", "L1"), 1 / 3)
        self.assertAlmostEqual(r.link(self.t, "E1", "L2"), 0.5)
        self.assertAlmostEqual(r.link(self.t, "E2", "L1"), 0.5)
        self.assertAlmostEqual(r.link(self.t, "E2", "L2"), 1.0)

    def test_own_average_table(self):
        t = r.build_table(MARKS, MODULES, "own_average")
        self.assertEqual((t.support["E1"]["L1"], t.both["E1"]["L1"]), (3, 1))
        self.assertEqual((t.support["E2"]["L1"], t.both["E2"]["L1"]), (1, 0))
        self.assertEqual(t.well["L1"], 1)  # s3's only later mark equals its own mean

    def test_score_by_hand(self):
        w = {"E1": 80, "E2": 70}
        s = r.score(self.t, w, min_support=1)
        self.assertAlmostEqual(s["L1"], (80 / 3 + 70 * 0.5) / 150)
        self.assertAlmostEqual(s["L2"], (80 * 0.5 + 70 * 1.0) / 150)

    def test_weak_link_left_out_and_renormalised(self):
        s = r.score(self.t, {"E1": 80, "E2": 70}, min_support=2)
        self.assertAlmostEqual(s["L2"], 0.5)  # E2 -> L2 rests on one student

    def test_none_when_nothing_left(self):
        s = r.score(self.t, {"E1": 80, "E2": 70}, min_support=3)
        self.assertIsNone(s["L2"])
        self.assertAlmostEqual(s["L1"], 1 / 3)

    def test_general(self):
        self.assertAlmostEqual(r.general(self.t, "L1", 1), 0.5)
        self.assertIsNone(r.general(self.t, "L2", 3))  # only two took L2


class TestExport(unittest.TestCase):
    def test_no_counts_or_labels_and_links_meet_min_support(self):
        t = r.build_table(MARKS, MODULES, "threshold", 70)
        data = r.export_table(t, MODULES, min_support=2)
        self.assertFalse(FORBIDDEN & set(keys_in(data)))
        for a, row in data["links"].items():
            for x, v in row.items():
                self.assertGreaterEqual(t.support[a][x], 2)
                self.assertEqual(v, round(r.link(t, a, x), 2))
        self.assertNotIn("L2", data["links"]["E2"])

    def test_read_marks_skips_blanks(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "m.csv"
            p.write_text("student,E1,L1\nx,70,\ny,,55.5\n", encoding="utf-8")
            self.assertEqual(r.read_marks(p), {"x": {"E1": 70.0}, "y": {"L1": 55.5}})


class TestExampleFiles(unittest.TestCase):
    def test_example_data_is_reproducible(self):
        marks_text, modules_text = make_example_data.generate()
        self.assertEqual((ROOT / "example" / "marks.csv").read_text(encoding="utf-8"), marks_text)
        self.assertEqual((ROOT / "example" / "modules.csv").read_text(encoding="utf-8"), modules_text)

    def test_table_js_matches_fresh_export(self):
        marks = r.read_marks(ROOT / "example" / "marks.csv")
        modules = r.read_modules(ROOT / "example" / "modules.csv")
        fresh = r.export_js(marks, modules)
        self.assertEqual((ROOT / "docs" / "table.js").read_text(encoding="utf-8"), fresh)


if __name__ == "__main__":
    unittest.main()
