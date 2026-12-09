"""Estimació i optimització setmanal del Projecte 9."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from io import BytesIO
from math import isfinite
from pathlib import Path
from statistics import linear_regression, mean, median, median_low
from zipfile import BadZipFile, ZipFile


@dataclass(frozen=True)
class Week:
    week: date
    price: float
    units: float


@dataclass(frozen=True)
class Settings:
    min_train_weeks: int = 4
    validation_weeks: int = 2
    min_distinct_prices: int = 2

    def __post_init__(self):
        for key, minimum in (
            ("min_train_weeks", 2), ("validation_weeks", 1), ("min_distinct_prices", 2)
        ):
            value = getattr(self, key)
            if type(value) is not int or value < minimum:
                raise ValueError(f"{key} ha de ser un enter >= {minimum}")


@dataclass(frozen=True)
class Demand:
    a: float
    b: float
    min_price: float
    max_price: float

    def predict(self, price):
        return max(0.0, self.a - self.b * price)

    def recommend(self, cap):
        upper = min(cap, self.max_price)
        if upper < self.min_price:
            return "no_feasible_price", None, True
        if self.predict(self.min_price) == 0:
            return "zero_demand", self.min_price, False
        unconstrained = min(self.max_price, max(self.min_price, self.a / self.b / 2))
        price = min(upper, unconstrained)
        return "ok", price, price < unconstrained


def analyse(history, settings, competitor):
    history = sorted(history, key=lambda row: row.week)
    train = history[:-settings.validation_weeks]
    validation = history[len(train):]
    prices = [row.price for row in train]
    distinct = len(set(prices))
    result = {
        "settings": asdict(settings),
        "train_weeks": len(train),
        "distinct_train_prices": distinct,
        "validation": {
            "weeks": len(validation),
            "distinct_prices": len({row.price for row in validation}),
            "mae_units": None,
            "baseline_mae_units": None,
        },
        "model": None,
        "fixed_price": None,
    }

    model = None
    fixed_price = None
    if len(train) < settings.min_train_weeks:
        status = "insufficient_weeks"
    elif distinct < settings.min_distinct_prices:
        status = "insufficient_distinct_prices"
    else:
        slope, intercept = linear_regression(prices, [row.units for row in train])
        status = "non_descending_demand"
        if slope < 0:
            status = "ok"
            model = Demand(intercept, -slope, min(prices), max(prices))
            fixed_price = median_low(prices)
            result["model"] = asdict(model)
            result["fixed_price"] = fixed_price
            result["validation"]["mae_units"] = mean(
                abs(row.units - model.predict(row.price)) for row in validation
            )
            baseline_units = median(row.units for row in train)
            result["validation"]["baseline_mae_units"] = mean(
                abs(row.units - baseline_units) for row in validation
            )

    scenarios = competitor if isinstance(competitor, dict) else {
        row.week: competitor for row in validation
    }
    weekly = [
        evaluate_week(week, cap, status, model, fixed_price)
        for week, cap in sorted(scenarios.items())
    ]
    comparable = [
        row for row in weekly
        if row["expected_revenue"] is not None and row["fixed_expected_revenue"] is not None
    ]
    result["status"] = status
    result["weekly"] = weekly
    result["comparison"] = {
        "comparable_weeks": len(comparable),
        "excluded_weeks": len(weekly) - len(comparable),
        "dynamic_expected_revenue": sum(row["expected_revenue"] for row in comparable) if comparable else None,
        "fixed_expected_revenue": sum(row["fixed_expected_revenue"] for row in comparable) if comparable else None,
    }
    feasible = comparable
    best_fixed = None
    if model is not None and feasible:
        cap = min(row["competitor_price"] for row in feasible)
        _, price, _ = model.recommend(cap)
        best_fixed = {
            "selection": "oracle_known_scenario_caps",
            "price": price,
            "comparable_weeks": len(feasible),
            "excluded_weeks": len(weekly) - len(feasible),
            "dynamic_expected_revenue": sum(row["expected_revenue"] for row in feasible),
            "fixed_expected_revenue": len(feasible) * price * model.predict(price),
            "median_expected_revenue": sum(row["fixed_expected_revenue"] for row in feasible),
        }
    result["best_fixed_comparison"] = best_fixed
    return result


def rolling_validation(history, settings):
    history = sorted(history, key=lambda row: row.week)
    results = []
    for end in range(settings.min_train_weeks + settings.validation_weeks,
                     len(history) + 1, settings.validation_weeks):
        sample = history[:end]
        validation = sample[-settings.validation_weeks:]
        result = analyse(sample, settings, {})
        model = Demand(**result["model"]) if result["model"] else None
        results.append({
            "train_end": sample[-settings.validation_weeks - 1].week.isoformat(),
            "validation_start": validation[0].week.isoformat(),
            "validation_end": validation[-1].week.isoformat(),
            "train_weeks": result["train_weeks"],
            "distinct_train_prices": result["distinct_train_prices"],
            "status": result["status"],
            "validation": result["validation"],
            "unconstrained_price": model.recommend(model.max_price)[1] if model else None,
        })
    return results


def evaluate_week(week, cap, status, model, fixed_price):
    price = units = revenue = affects = fixed_revenue = None
    fixed_status = status
    if model is not None:
        status, price, affects = model.recommend(cap)
        if price is not None:
            units = model.predict(price)
            revenue = price * units
        fixed_status = "no_feasible_price"
        if fixed_price <= cap:
            fixed_status = "ok"
            fixed_revenue = fixed_price * model.predict(fixed_price)
    return {
        "week": week.isoformat(),
        "competitor_price": cap,
        "status": status,
        "recommended_price": price,
        "expected_units": units,
        "expected_revenue": revenue,
        "competitor_affects_result": affects,
        "fixed_status": fixed_status,
        "fixed_expected_revenue": fixed_revenue,
    }


def read_table(path, columns, alternate_columns=()):
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if not set(columns).issubset(reader.fieldnames or []):
            expected = ", ".join(columns)
            if alternate_columns and set(alternate_columns).issubset(reader.fieldnames or []):
                columns = alternate_columns
            else:
                if alternate_columns:
                    expected += f" o {', '.join(alternate_columns)}"
                raise ValueError(f"{path}: calen les columnes {expected}")
        for row in reader:
            try:
                values = [row[column].strip() for column in columns]
                if not all(values):
                    raise ValueError("hi ha un camp buit")
                product, week, *numbers = values
                week = date.fromisoformat(week)
                if week.weekday() != 0:
                    raise ValueError("la setmana ha de ser la data del dilluns")
                numbers = [float(number) for number in numbers]
                if any(not isfinite(number) or number < 0 for number in numbers):
                    raise ValueError("els valors numèrics han de ser finits i no negatius")
                yield product, week, numbers
            except (ValueError, AttributeError) as error:
                raise ValueError(f"{path}, línia {reader.line_num}: {error}") from error


def read_weekly(path, selected):
    products = defaultdict(dict)
    for product, week, (price, units) in read_table(
        path, ("producte", "setmana", "preu_unitari", "unitats_venudes"),
        ("codi_producte", "setmana", "preu", "unitats"),
    ):
        if selected and product not in selected:
            continue
        if price == 0:
            raise ValueError(f"{path}: preu zero per a {product}, {week}")
        if week in products[product]:
            raise ValueError(f"{path}: setmana duplicada per a {product}, {week}")
        products[product][week] = Week(week, price, units)
    return {product: list(weeks.values()) for product, weeks in products.items()}


def read_competitors(path):
    products = defaultdict(dict)
    for product, week, (price,) in read_table(path, ("producte", "setmana", "preu_competidor")):
        if week in products[product]:
            raise ValueError(f"{path}: setmana duplicada per a {product}, {week}")
        products[product][week] = price
    return products


def read_uci(path, selected, country):
    try:
        from openpyxl import load_workbook
    except ImportError as error:
        raise ValueError("per llegir UCI, instal·la openpyxl amb python -m pip install -r requirements.txt") from error

    source = path
    if path.suffix.lower() == ".zip":
        with ZipFile(path) as archive:
            sheets = [name for name in archive.namelist() if name.lower().endswith(".xlsx")]
            if len(sheets) != 1:
                raise ValueError(f"{path}: cal un sol fitxer .xlsx dins del ZIP")
            source = BytesIO(archive.read(sheets[0]))

    totals = defaultdict(lambda: defaultdict(Counter))
    workbook = load_workbook(source, read_only=True, data_only=True)
    try:
        rows = workbook.active.values
        headers = next(rows, ())
        columns = ["StockCode", "InvoiceDate", "UnitPrice", "Quantity", "InvoiceNo"]
        if country:
            columns.append("Country")
        if not set(columns).issubset(headers):
            raise ValueError(f"{path}: calen les columnes {', '.join(columns)}")
        indices = [headers.index(column) for column in columns]
        for row in rows:
            code, timestamp, price, units, invoice, *market = (row[i] for i in indices)
            product = str(code).strip()
            if selected and product not in selected:
                continue
            if country and market[0] != country:
                continue
            if str(invoice).upper().startswith("C") or price is None or units is None:
                continue
            if price <= 0 or units <= 0:
                continue
            day = timestamp.date()
            monday = day - timedelta(days=day.weekday())
            totals[product][monday][price] += units
    finally:
        workbook.close()

    history, excluded = {}, {}
    for product, weeks in totals.items():
        history[product] = [
            Week(week, price, units)
            for week, prices in weeks.items() if len(prices) == 1
            for price, units in prices.items()
        ]
        excluded[product] = len(weeks) - len(history[product])
    return history, excluded


def simulated_example():
    start = date(2026, 1, 5)
    return {"DEMO": [
        Week(start + timedelta(weeks=i), price, units)
        for i, (price, units) in enumerate([(4, 80), (6, 70), (8, 60), (10, 50), (6, 70), (8, 60)])
    ]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="exemple simulat")
    source.add_argument("--weekly", type=Path, help="taula setmanal CSV (p. ex. dades/data_neta/taula_setmanal.csv)")
    source.add_argument("--uci", type=Path, help="fitxer original UCI ZIP o XLSX")
    parser.add_argument("--product", action="append", help="codi de producte, repetible")
    parser.add_argument("--country", help="mercat de les transaccions UCI")
    parser.add_argument("--min-train-weeks", type=int, default=4)
    parser.add_argument("--validation-weeks", type=int, default=2)
    parser.add_argument("--min-distinct-prices", type=int, default=2)
    parser.add_argument("--product-settings", type=Path, help="JSON amb ajustos per producte")
    caps = parser.add_mutually_exclusive_group()
    caps.add_argument("--competitor-price", type=float)
    caps.add_argument("--competitor-table", type=Path, help="preus setmanals en CSV")
    parser.add_argument("--simulated-competitor", action="store_true", help="marca els preus aportats com a simulats")
    parser.add_argument("--rolling-validation", action="store_true", help="afegeix validació en diversos talls cronològics")
    args = parser.parse_args()
    if args.country and not args.uci:
        parser.error("--country requereix --uci")
    if not args.demo and args.competitor_price is None and not args.competitor_table:
        parser.error("indica --competitor-price o --competitor-table")
    try:
        defaults = Settings(args.min_train_weeks, args.validation_weeks, args.min_distinct_prices)
        overrides = {}
        if args.product_settings:
            with args.product_settings.open(encoding="utf-8-sig") as file:
                config = json.load(file)
            if not isinstance(config, dict) or any(not isinstance(value, dict) for value in config.values()):
                raise ValueError("la configuració ha de ser un objecte JSON amb un objecte per codi")
            overrides = {
                code: Settings(**(asdict(defaults) | settings)) for code, settings in config.items()
            }

        selected = set(args.product or [])
        excluded = {}
        if args.uci:
            history, excluded = read_uci(args.uci, selected, args.country)
        elif args.weekly:
            history = read_weekly(args.weekly, selected)
        else:
            history = simulated_example()

        competitor = args.competitor_price
        if competitor is not None and (not isfinite(competitor) or competitor < 0):
            raise ValueError("el preu del competidor ha de ser finit i no negatiu")
        table = read_competitors(args.competitor_table) if args.competitor_table else None
        generated = competitor is None and table is None
        if generated:
            table = {"DEMO": {row.week: cap for row, cap in zip(history["DEMO"][-2:], (8, 3))}}
        products = {}
        for code in sorted(selected or history.keys()):
            scenarios = table.get(code, {}) if table is not None else competitor
            result = analyse(history.get(code, []), overrides.get(code, defaults), scenarios)
            if args.rolling_validation:
                result["rolling_validation"] = rolling_validation(history.get(code, []), overrides.get(code, defaults))
            if args.uci:
                result["excluded_multi_price_weeks"] = excluded.get(code, 0)
            products[code] = result
        if not products:
            raise ValueError("no hi ha productes a l'entrada")
        report = {
            "sales_source": "simulated" if args.demo else ("uci" if args.uci else "weekly"),
            "competitor_simulated": generated or args.simulated_competitor,
            "products": products,
        }
        print(json.dumps(report, indent=2, allow_nan=False))
    except (OSError, ValueError, TypeError, BadZipFile) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
