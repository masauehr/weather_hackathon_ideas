"""ID-37 追加確認: 11/6以降だけの再推定・雨の日を1日ずつ除く確認・収集データの概要。

使い方: python3 src/robustness.py  （対象は2026-12-14まで。結果は results/d75/ に出力）
"""
import json
import os
import sys

sys.argv = [sys.argv[0], "d75", "2026-12-14"]   # analyze_prelim の出力先と最終日
import pandas as pd

import analyze_prelim as a

FE = ["busroute", "date", "dowhour"]
rows = []


def est(df, label, ycol, xs):
    beta, se, days = a.fe_ols(df[ycol].values, df[xs].values,
                              [df[g].values for g in FE], df["date"].values)
    for x, b, s in zip(xs, beta, se):
        rows.append(dict(標本=label, 目的変数=ycol, 説明変数=x, 係数=b, SE=s,
                         t=b / s, 日数=days, n=len(df)))


d = a.load()
lo, hi = d["delay_seconds"].quantile([0.005, 0.995])
d["y"] = d["delay_seconds"].clip(lo, hi)
d["late5"] = (d["delay_seconds"] > 300).astype(float)
p = d["precipitation10m_mm"]
d["rain"] = (p > 0).astype(float)
d["weak"] = ((p > 0) & (p < 1.0)).astype(float)
d["mid"] = (p >= 1.0).astype(float)

new = d[d["date"] >= "2026-11-06"].reset_index(drop=True)
for label, df in [("11/6以降 全日", new), ("11/6以降 平日", new[new["dow"] < 5].reset_index(drop=True))]:
    for ycol in ["y", "late5"]:
        est(df, label, ycol, ["rain"])
        est(df, label, ycol, ["weak", "mid"])

rain_rows = d.groupby("date")["rain"].sum()
days = rain_rows[rain_rows >= 500].index
for day in days:
    est(d[d["date"] != day].reset_index(drop=True), f"除外 {day}", "y", ["rain"])
pd.DataFrame(rows).to_csv(os.path.join(a.OUT, "robustness.csv"), index=False)

# 収集データの概要（観測点は生ログから数える）
raw = pd.read_csv(a.CSV, usecols=["polled_at", "busroute", "busstop", "amedas_station",
                                  "amedas_station_dist_km"]).dropna()
raw = raw[raw["polled_at"].str.slice(0, 10) <= "2026-12-14"]
after = raw["polled_at"] >= "2026-11-26"
summary = dict(
    events=len(d), days=int(d["date"].nunique()), routes=int(d["busroute"].nunique()),
    stops=int(d["busstop"].nunique()), rain_events=int(d["rain"].sum()),
    rain_1mm=int(d["mid"].sum()), rain_days_500=len(days),
    rain_share_500=float(rain_rows[days].sum() / rain_rows.sum()),
    mean_dry=float(d.loc[d.rain == 0, "delay_seconds"].mean()),
    mean_rain=float(d.loc[d.rain == 1, "delay_seconds"].mean()),
    median_all=float(d["delay_seconds"].median()),
    late5_dry=float(d.loc[d.rain == 0, "late5"].mean()),
    late5_rain=float(d.loc[d.rain == 1, "late5"].mean()),
    dist_median_km=float(raw["amedas_station_dist_km"].median()),
    stations_before_1125=raw.loc[~after, "amedas_station"].value_counts().to_dict(),
    stations_after_1126=raw.loc[after, "amedas_station"].value_counts().to_dict(),
    hours={int(k): int(v) for k, v in d["hour"].value_counts().sort_index().items()},
)
with open(os.path.join(a.OUT, "summary.json"), "w") as f:
    json.dump(summary, f, ensure_ascii=False, indent=2)
print(json.dumps(summary, ensure_ascii=False))
r = pd.DataFrame(rows)
print(r.round(4).to_string(index=False))
