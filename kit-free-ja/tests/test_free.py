import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import events  # noqa: E402
import experiments as ex  # noqa: E402


class FreeTest(unittest.TestCase):
    def setUp(self):
        self.old = os.getcwd()
        self.tmp = tempfile.TemporaryDirectory()
        os.chdir(self.tmp.name)

    def tearDown(self):
        os.chdir(self.old)
        self.tmp.cleanup()

    def test_events(self):
        line = 'PJC_EVENT {"business":"biz_a","kind":"launch","title":"公開","date":"2026-01-05","status":"%s"}'
        self.assertEqual(len(events.ingest(line % "scheduled", "t", "s")[0]), 1)
        self.assertEqual(len(events.ingest(line % "scheduled", "t", "s")[0]), 0)
        self.assertEqual(len(events.ingest(line % "done", "t", "s")[0]), 1)
        _, bad = events.parse('PJC_EVENT {"business":"Biz A","kind":"x"}')
        self.assertEqual(len(bad), 1)

    def test_experiments(self):
        d = {"id": "a1", "business": "biz_a", "title": "t", "metric": "m", "start": "2026-01-01",
             "judge": "2026-01-15", "keep": "k", "stop": "s"}
        ex.add(d)
        with self.assertRaises(ValueError):
            ex.add({**d, "id": "a2", "stop": ""})
        self.assertEqual(len(ex.due("2026-01-15")), 1)
        with self.assertRaises(ValueError):
            ex.set_status("a1", "stopped")
        n, bad = ex.ingest('PJC_METRIC {"business":"biz_a","exp":"a1","metric":"m","value":3}\n'
                           'PJC_EXP {"id":"a1","status":"kept","note":"ok"}\nPJC_EXP {"id":"zz","status":"kept"}', "s")
        self.assertEqual((n, len(bad)), (2, 1))
        self.assertEqual(ex.current()["a1"]["status"], "kept")

    def test_businesses_json_applies_to_all_paths(self):
        with open("businesses.json", "w", encoding="utf-8") as fh:
            fh.write('["biz_a"]')
        d = {"id": "x1", "business": "biz_z", "title": "t", "metric": "m", "start": "2026-01-01",
             "judge": "2026-01-15", "keep": "k", "stop": "s"}
        with self.assertRaises(ValueError):
            ex.add(d)
        n, bad = ex.ingest('PJC_METRIC {"business":"biz_z","metric":"m","value":1}', "s")
        self.assertEqual((n, len(bad)), (0, 1))

    def test_status_rejects_business_removed_from_allowlist(self):
        ex.add({"id": "a1", "business": "biz_a", "title": "t", "metric": "m",
                "start": "2026-01-01", "judge": "2026-01-15", "keep": "k", "stop": "s"})
        with open("businesses.json", "w", encoding="utf-8") as fh:
            fh.write('["biz_b"]')
        with self.assertRaisesRegex(ValueError, "business が不明"):
            ex.set_status("a1", "stopped", note="理由")
        n, bad = ex.ingest('PJC_EXP {"id":"a1","status":"stopped","note":"理由"}', "s")
        self.assertEqual((n, len(bad)), (0, 1))
        self.assertIn("business が不明", bad[0])
        self.assertEqual(ex.current()["a1"]["status"], "running")

    def test_limit_on_reopen_and_next_step_on_report(self):
        base = {"business": "biz_a", "title": "t", "metric": "m", "start": "2026-01-01",
                "judge": "2026-01-15", "keep": "k", "stop": "s"}
        for i in range(3):
            ex.add({**base, "id": f"r{i}"})
        ex.set_status("r0", "kept")
        ex.add({**base, "id": "r3"})
        with self.assertRaises(ValueError):
            ex.set_status("r0", "running")
        n, bad = ex.ingest('PJC_EXP {"id":"r1","status":"stopped"}', "s")
        self.assertEqual((n, len(bad)), (0, 1))

    def test_unclosed_brace_reported_and_calendar_date(self):
        n, bad = ex.ingest('PJC_METRIC {"business":"biz_a","metric":"m","value":1\nPJC_EXP {"id":"a","status":"kept"', "s")
        self.assertEqual((n, len(bad)), (0, 2))
        _, bad = events.parse('PJC_EVENT {"business":"biz_a","kind":"launch","title":"x","date":"2026-02-30","status":"done"}')
        self.assertEqual(len(bad), 1)

    def test_readme_sample_report_matches(self):
        root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
        with open(os.path.join(root, "templates", "report.example.txt"), encoding="utf-8") as fh:
            text = fh.read()
        ex.add({"id": "a-first", "business": "biz_a", "title": "t", "metric": "store_views_7d",
                "start": "2026-01-05", "judge": "2026-01-19", "keep": "k", "stop": "s"})
        added, bad = events.ingest(text, "daily", "SID-A-EXAMPLE")
        self.assertEqual((len(added), bad), (1, []))
        n, bad = ex.ingest(text, "SID-A-EXAMPLE")
        self.assertEqual((n, bad), (1, []))
        self.assertEqual(len(ex.due("2026-01-19")), 1)


if __name__ == "__main__":
    unittest.main()
