"""The counts behind docs/directions/terms-checked (made-up files, no real data)."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "docs/directions/terms-checked/exposure.py"
spec = importlib.util.spec_from_file_location("exposure", SCRIPT)
exposure = importlib.util.module_from_spec(spec)
spec.loader.exec_module(exposure)


class ExposureCounts(unittest.TestCase):
    def test_counts_only_what_is_there(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            (d / "predictions_history").mkdir()
            (d / "picks_history").mkdir()
            (d / "predictions_history/a.json").write_text(json.dumps({"results": [{"try_scorer_edges": [{}, {}]}, {}]}))
            (d / "predictions_history/b.json").write_text(json.dumps({"results": [{"status": "skipped"}]}))
            (d / "picks_history/a.json").write_text(json.dumps({"picks": [{}, {}, {}]}))
            (d / "nrl_master.csv").write_text('player_name,note\nMade Up,"two\nlines"\nAlso Made Up,x\n')
            c = exposure.count(d)
        self.assertEqual((c["prediction_rounds"], c["rounds_with_prices"], c["price_comparisons"]), (2, 1, 2))
        self.assertEqual((c["picks"], c["pick_weeks"]), (3, 1))
        self.assertEqual((c["player_rows"], c["match_rows"]), (2, 0))

    def test_empty_folder_is_all_zero(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(set(exposure.count(t).values()), {0})


if __name__ == "__main__":
    unittest.main()
