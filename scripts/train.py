import json
from pathlib import Path
from zipfile import ZipFile

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

ROOT = Path(__file__).resolve().parents[1]
BRANDS = {
    "audi.csv": "Audi",
    "bmw.csv": "BMW",
    "ford.csv": "Ford",
    "hyundi.csv": "Hyundai",
    "merc.csv": "Mercedes-Benz",
    "skoda.csv": "Skoda",
    "toyota.csv": "Toyota",
    "vauxhall.csv": "Vauxhall",
    "vw.csv": "Volkswagen",
}
CATEGORICAL = ["vehicle", "fuel_type", "transmission"]
NUMERIC = ["year", "mileage_km", "engine_size"]
FEATURES = CATEGORICAL + NUMERIC


def main() -> None:
    parts = []
    with ZipFile(ROOT / "data/uk-used-cars.zip") as archive:
        for filename, brand in BRANDS.items():
            frame = pd.read_csv(archive.open(filename))
            frame["vehicle"] = brand + " " + frame["model"].str.strip()
            frame["mileage_km"] = (frame["mileage"] * 1.609344).round().astype(int)
            parts.append(
                frame.rename(columns={"fuelType": "fuel_type", "engineSize": "engine_size"})
            )
    data = pd.concat(parts, ignore_index=True)
    # Focus on modern cars and remove impossible registration years.
    clean = data[FEATURES + ["price"]].dropna()
    clean = (
        clean.loc[
            clean["year"].between(2000, 2020)
            & clean["mileage_km"].between(0, 520000)
            & clean["engine_size"].between(0, 6.6)
            & (clean["price"] > 0)
        ]
        .drop_duplicates()
        .reset_index(drop=True)
    )
    x, y = clean[FEATURES], clean["price"]
    groups = pd.util.hash_pandas_object(x, index=False)
    train, test = next(
        GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42).split(x, y, groups)
    )
    preprocessing = ColumnTransformer(
        [
            ("categories", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
            ("numbers", "passthrough", NUMERIC),
        ]
    )
    model = Pipeline(
        [
            ("preprocess", preprocessing),
            (
                "regressor",
                RandomForestRegressor(
                    n_estimators=70,
                    max_depth=18,
                    min_samples_leaf=4,
                    max_features=0.7,
                    random_state=42,
                    n_jobs=2,
                ),
            ),
        ]
    )
    model.fit(x.iloc[train], y.iloc[train])
    predicted = model.predict(x.iloc[test])
    # Publish only models represented in the training data.
    vehicles = sorted(set(x.iloc[train]["vehicle"]))
    catalog = ROOT / "autoprice/domain/catalog.py"
    catalog.write_text(
        '"""Vehicle choices generated from the training dataset."""\n\nVEHICLES = (\n'
        + "".join(f"    {json.dumps(name, ensure_ascii=False)},\n" for name in vehicles)
        + ")\n",
        encoding="utf-8",
    )
    info = {
        "name": "RandomForestRegressor",
        "version": "2.0.0",
        "dataset": "100,000 UK Used Car Data set",
        "source_updated": "2020-07-04",
        "market": "United Kingdom",
        "currency": "GBP",
        "year_range": [2000, 2020],
        "features": {
            **dict.fromkeys(CATEGORICAL, "string"),
            "year": "integer",
            "mileage_km": "integer",
            "engine_size": "number",
        },
        "metrics": {
            "mae": round(float(mean_absolute_error(y.iloc[test], predicted)), 2),
            "r2": round(float(r2_score(y.iloc[test], predicted)), 4),
        },
        "rows_raw": len(data),
        "rows_clean": len(clean),
        "rows_train": len(train),
        "rows_test": len(test),
        "vehicle_count": len(vehicles),
        "random_state": 42,
    }
    directory = ROOT / "artifacts"
    directory.mkdir(exist_ok=True)
    joblib.dump(model, directory / "model.joblib", compress=3)
    (directory / "model-info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
