"""Synthetic trip data, ML model and Power BI export. Run: python analytics.py"""
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

VEH = {"Car": 1.0, "LCV": 1.615, "Bus/Truck": 3.385, "3 axle": 3.692, "Multi axle": 5.308, "Oversized": 6.462}

def make_data(n=3000, seed=42):
    g = np.random.default_rng(seed)
    v = g.choice(list(VEH), n, p=[.55, .15, .15, .05, .07, .03])
    km = g.uniform(30, 1500, n).round(1)
    plazas = np.maximum(0, np.round(km / 65 + g.normal(0, 1, n))).astype(int)
    rate = g.normal(1.8, .2, n)
    toll = (np.minimum(km, plazas * 60) * rate * [VEH[x] for x in v]).round()
    date = pd.Timestamp("2026-01-01") + pd.to_timedelta(g.integers(0, 365, n), "D")
    return pd.DataFrame({"TripID": range(1, n + 1), "Date": date.strftime("%Y-%m-%d"), "Vehicle": v,
                         "DistanceKm": km, "Plazas": plazas, "FastagToll": toll, "UpiToll": (toll * 1.25).round(2)})

def features(d):
    return pd.DataFrame({"DistanceKm": d.DistanceKm, "Plazas": d.Plazas, "Factor": d.Vehicle.map(VEH)})

def train(d):
    Xa, Xb, ya, yb = train_test_split(features(d), d.FastagToll, test_size=.2, random_state=42)
    m = RandomForestRegressor(n_estimators=120, min_samples_leaf=3, random_state=42).fit(Xa, ya)
    p = m.predict(Xb)
    return m, mean_absolute_error(yb, p), r2_score(yb, p)

if __name__ == "__main__":
    d = make_data()
    d.to_csv("powerbi/trips.csv", index=False)
    pd.DataFrame({"Vehicle": list(VEH), "Factor": list(VEH.values())}).to_csv("powerbi/vehicles.csv", index=False)
    print("MAE %.0f  R2 %.3f" % train(d)[1:])
