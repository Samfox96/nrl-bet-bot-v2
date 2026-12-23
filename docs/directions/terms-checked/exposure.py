"""Counts what the repo's saved files show, for the "Terms checked" directions page.

Throwaway: it only feeds index.html. Counts only, never names, picks or prices.
Run: python3 docs/directions/terms-checked/exposure.py   (rewrites facts.js next to it)
"""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _rows(path):
    if not path.exists():
        return 0
    with open(path, newline="", encoding="utf-8") as f:
        return sum(1 for _ in csv.DictReader(f))


def count(data_dir):
    data = Path(data_dir)
    rounds_with_prices = comparisons = picks = pick_weeks = 0
    prediction_files = sorted((data / "predictions_history").glob("*.json"))
    for p in prediction_files:
        n = sum(len(r.get("try_scorer_edges") or []) for r in json.loads(p.read_text())["results"])
        comparisons += n
        rounds_with_prices += n > 0
    for p in sorted((data / "picks_history").glob("*.json")):
        picks += len(json.loads(p.read_text()).get("picks") or [])
        pick_weeks += 1
    return {
        "prediction_rounds": len(prediction_files),
        "rounds_with_prices": rounds_with_prices,
        "price_comparisons": comparisons,
        "picks": picks,
        "pick_weeks": pick_weeks,
        "player_rows": _rows(data / "historical_player_match_rows.csv") + _rows(data / "nrl_master.csv"),
        "match_rows": _rows(data / "match_data_FINAL_fixed.csv"),
    }


if __name__ == "__main__":
    facts = count(HERE.parents[2] / "data")
    (HERE / "facts.js").write_text("window.FACTS = " + json.dumps(facts, indent=2) + "\n")
    print(json.dumps(facts, indent=2))
