#!/usr/bin/env python3
"""Baseline yield models on the district panel (results kept in the repository, not reported in the paper).

Usage: python benchmark.py <rebuild_dir>
Target: yield per hectare of each crop (t per ha; jute bales per ha), district records with at least 1,000 acres.
Feature sets: trend (harvest year, plus district identity in the temporal design) and season (trend plus the six
CRU TS crop-season variables). Designs:
  temporal  train on harvest years up to 2019, test on 2020-2025;
  spatial   five-fold cross-validation with folds grouped by former district (no district identity), all years.
Models: ridge regression, random forest, histogram gradient boosting (scikit-learn), fixed random seeds.
Writes validation/benchmark/benchmark_results.csv, benchmark_best.csv and README.md.
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

R = Path(sys.argv[1]).resolve()
OUT = R / "validation/benchmark"; OUT.mkdir(parents=True, exist_ok=True)
CLIM = ["tmax_mean_c", "tmin_mean_c", "rain_total_mm", "vapour_pressure_hpa", "cloud_mean_okta", "wet_days"]
cd = pd.read_csv(R / "out/crops_district.csv")
cs = pd.read_csv(R / "out/cru_season_district.csv")
df = cd.merge(cs, on=["district", "crop", "year"])
df = df[(df.area_acres >= 1000) & df["yield"].notna()].copy()
df["y"] = df.production / (df.area_acres * 0.40468564224)


def models(cat):
    num = [c for c in FEATS if c != "district"]
    pre = ColumnTransformer([("num", StandardScaler(), num)] + ([("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), ["district"])] if cat else []))
    return {"Ridge": make_pipeline(pre, Ridge(alpha=1.0)),
            "Random forest": make_pipeline(pre, RandomForestRegressor(n_estimators=300, min_samples_leaf=3, random_state=0, n_jobs=1)),
            "Gradient boosting": make_pipeline(pre, HistGradientBoostingRegressor(random_state=0))}


rows = []
for crop, g in df.groupby("crop"):
    for design in ("temporal", "spatial"):
        for fs in ("trend", "season"):
            FEATS = ["year"] + (["district"] if design == "temporal" else []) + (CLIM if fs == "season" else [])
            for name, m in models(design == "temporal").items():
                if design == "temporal":
                    tr, te = g[g.year <= 2019], g[g.year >= 2020]
                    m.fit(tr[FEATS], tr.y); pred = m.predict(te[FEATS]); obs = te.y.values
                else:
                    pred = np.zeros(len(g)); obs = g.y.values
                    for itr, ite in GroupKFold(n_splits=5).split(g, g.y, g.region):
                        m.fit(g.iloc[itr][FEATS], g.iloc[itr].y); pred[ite] = m.predict(g.iloc[ite][FEATS])
                rows.append(dict(crop=crop, design=design, features=fs, model=name, n=len(obs),
                                 rmse=float(np.sqrt(mean_squared_error(obs, pred))), r2=float(r2_score(obs, pred))))
res = pd.DataFrame(rows)
best = res.loc[res.groupby(["crop", "design", "features"]).rmse.idxmin()].copy()
ref = best[best.features == "trend"].set_index(["crop", "design"]).rmse
best["skill_vs_trend"] = [1 - (r.rmse / ref[(r.crop, r.design)]) ** 2 if r.features == "season" else np.nan for r in best.itertuples()]
res.round(4).to_csv(OUT / "benchmark_results.csv", index=False)
best.round(4).to_csv(OUT / "benchmark_best.csv", index=False)
(OUT / "README.md").write_text(
    "# Baseline yield models\n\nProduced by `scripts/benchmark.py` on the district panel (records with at least 1,000 acres). "
    "Target: yield per hectare (t per ha; jute bales per ha). Designs: `temporal` (train harvest years to 2019, test "
    "2020-2025) and `spatial` (five folds grouped by former district). Feature sets: `trend` (year, plus district in "
    "the temporal design) and `season` (trend plus six CRU TS crop-season variables). The models are not tuned; the "
    "results are a reference for new models, not a comparison of methods. `skill_vs_trend` = 1 - (RMSE season / RMSE "
    "trend)^2.\n")
print(best[["crop", "design", "features", "model", "n", "rmse", "r2", "skill_vs_trend"]].round(3).to_string(index=False))
