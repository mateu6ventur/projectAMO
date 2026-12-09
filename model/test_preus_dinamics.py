import json
import subprocess
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from preus_dinamics import Demand, Settings, Week, analyse, evaluate_week, rolling_validation


START = date(2026, 1, 5)


def example(validation_units=77):
    return [
        Week(START + timedelta(weeks=i), price, units)
        for i, (price, units) in enumerate(
            [(4, 80), (6, 70), (8, 60), (10, 50), (6, validation_units)]
        )
    ]


class PricingTests(unittest.TestCase):
    def test_best_fixed_uses_same_weeks_as_median_comparison(self):
        rows = example()
        caps = {START + timedelta(weeks=i): cap for i, cap in enumerate([8, 3, 5, 12], 4)}
        comparison = analyse(rows, Settings(4, 1, 4), caps)["best_fixed_comparison"]
        self.assertEqual(comparison["price"], 8)
        self.assertEqual(comparison["comparable_weeks"], 2)
        self.assertEqual(comparison["excluded_weeks"], 2)
        self.assertEqual(comparison["dynamic_expected_revenue"], 980)
        self.assertEqual(comparison["fixed_expected_revenue"], 960)
        self.assertEqual(comparison["median_expected_revenue"], 840)
        replay = analyse(example(700), Settings(4, 1, 4), caps)
        self.assertEqual(replay["best_fixed_comparison"], comparison)

    def test_rolling_validation_never_trains_on_future_observations(self):
        rows = example() + [Week(START + timedelta(weeks=i), 8, 60) for i in range(5, 8)]
        results = rolling_validation(rows, Settings(4, 2, 4))
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["train_end"], rows[3].week.isoformat())
        self.assertEqual(results[0]["validation_start"], rows[4].week.isoformat())
        self.assertEqual(results[0]["validation_end"], rows[5].week.isoformat())
        self.assertEqual(results[0]["unconstrained_price"], 10)
        self.assertEqual(results[1]["train_weeks"], 6)

    def test_fit_and_policy_comparison(self):
        scenarios = {
            START + timedelta(weeks=i): cap
            for i, cap in enumerate([8, 3, 5, 12], start=4)
        }
        result = analyse(example(), Settings(4, 1, 4), scenarios)
        self.assertEqual((result["model"]["a"], result["model"]["b"]), (100, 5))
        self.assertEqual(result["validation"]["mae_units"], 7)
        self.assertEqual(result["validation"]["baseline_mae_units"], 12)
        self.assertEqual(result["validation"]["distinct_prices"], 1)
        limited, impossible, fixed_infeasible, unrestricted = result["weekly"]
        self.assertEqual(
            (limited["recommended_price"], limited["expected_units"], limited["expected_revenue"]),
            (8, 60, 480),
        )
        self.assertTrue(limited["competitor_affects_result"])
        self.assertEqual(impossible["status"], "no_feasible_price")
        self.assertIsNone(impossible["recommended_price"])
        self.assertEqual(fixed_infeasible["fixed_status"], "no_feasible_price")
        self.assertEqual(unrestricted["recommended_price"], 10)
        self.assertFalse(unrestricted["competitor_affects_result"])
        self.assertEqual(result["comparison"], {
            "comparable_weeks": 2,
            "excluded_weeks": 2,
            "dynamic_expected_revenue": 980,
            "fixed_expected_revenue": 840,
        })
        replay = analyse(example(700), Settings(4, 1, 4), scenarios)
        self.assertEqual(replay["weekly"], result["weekly"])
        self.assertEqual(replay["comparison"], result["comparison"])

    def test_rejects_unsuitable_training_data(self):
        rows = example()
        scenarios = {rows[-1].week: 8}
        cases = [
            (rows[:4], Settings(4, 1, 4), "insufficient_weeks"),
            (rows, Settings(4, 1, 5), "insufficient_distinct_prices"),
            ([Week(row.week, row.price, row.price) for row in rows],
             Settings(4, 1, 4), "non_descending_demand"),
        ]
        for history, settings, status in cases:
            with self.subTest(status=status):
                result = analyse(history, settings, scenarios)
                self.assertEqual(result["status"], status)
                self.assertIsNone(result["weekly"][0]["recommended_price"])

    def test_zero_demand_on_the_viable_range(self):
        result = evaluate_week(START, 4, "ok", Demand(10, 5, 4, 10), 6)
        self.assertEqual(result["status"], "zero_demand")
        self.assertEqual(
            (result["recommended_price"], result["expected_units"], result["expected_revenue"]),
            (4, 0, 0),
        )
        self.assertFalse(result["competitor_affects_result"])

    def test_weekly_cli_with_multiple_products(self):
        with TemporaryDirectory() as directory:
            sales = Path(directory) / "sales.csv"
            competitors = Path(directory) / "competitors.csv"
            settings = Path(directory) / "settings.json"
            lines = ["producte,setmana,preu_unitari,unitats_venudes"]
            for row in reversed(example()):
                lines.append(f"001,{row.week},{row.price},{row.units}")
                lines.append(f"002,{row.week},{row.price},{row.units * 2}")
            sales.write_text("\n".join(lines), encoding="utf-8")
            competitors.write_text(
                "producte,setmana,preu_competidor\n001,2026-03-02,8\n002,2026-03-02,5",
                encoding="utf-8",
            )
            settings.write_text('{"002": {"min_distinct_prices": 4}}', encoding="utf-8")
            run = subprocess.run(
                [sys.executable, "-B", str(Path(__file__).with_name("preus_dinamics.py")),
                 "--weekly", str(sales), "--competitor-table", str(competitors),
                 "--validation-weeks", "1", "--product-settings", str(settings)],
                check=True, capture_output=True, text=True,
            )
        report = json.loads(run.stdout)
        first, second = (report["products"][code] for code in ("001", "002"))
        self.assertEqual(first["weekly"][0]["expected_revenue"], 480)
        self.assertEqual(second["model"]["b"], 10)
        self.assertEqual(second["settings"]["min_distinct_prices"], 4)
        self.assertEqual(second["weekly"][0]["expected_revenue"], 750)
        self.assertEqual(second["comparison"]["excluded_weeks"], 1)

    def test_weekly_cli_with_project_data(self):
        model = Path(__file__).resolve().parent
        run = subprocess.run(
            [sys.executable, "-B", str(model / "preus_dinamics.py"),
             "--weekly", str(model.parent / "dades" / "data_neta" / "taula_setmanal.csv"),
             "--product", "85015", "--min-train-weeks", "16",
             "--min-distinct-prices", "3", "--validation-weeks", "6",
             "--competitor-price", "1.25", "--simulated-competitor"],
            check=True, capture_output=True, text=True,
        )
        report = json.loads(run.stdout)
        result = report["products"]["85015"]
        self.assertTrue(report["competitor_simulated"])
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["train_weeks"], 25)
        self.assertEqual(result["validation"]["weeks"], 6)
        self.assertAlmostEqual(result["validation"]["mae_units"], 38.1666666667)
        self.assertEqual(result["weekly"][0]["recommended_price"], 1.25)


if __name__ == "__main__":
    unittest.main()
