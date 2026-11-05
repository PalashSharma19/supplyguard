"""
SupplyGuard - Web server
Run:  python server.py   then open http://127.0.0.1:5000

Python does all the analysis once at start-up; the HTML/CSS/JavaScript
front end (in /static) asks for the results through three small JSON APIs.
"""

from pathlib import Path
import math
import numpy as np
import pandas as pd
from flask import Flask, jsonify, request

from data_generator import generate
from pipeline import build_dataset, compute_risk_scores, recommendations, WEIGHTS
import analytics as an

BASE = Path(__file__).parent
DATA = BASE / "data"
app = Flask(__name__, static_folder="static", static_url_path="")
app.json.sort_keys = False
ALERT = 0.70   # probability at which a supplier goes on high alert


def clean(o):
    """Convert numpy / pandas values into plain JSON-friendly Python values."""
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, np.ndarray):
        return clean(o.tolist())
    if isinstance(o, (np.bool_, bool)):
        return bool(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (float, np.floating)):
        return None if math.isnan(o) or math.isinf(o) else round(float(o), 5)
    if isinstance(o, pd.Timestamp):
        return o.strftime("%Y-%m")
    return o


# ---------------------------------------------------------------- analysis
print("SupplyGuard: preparing data and running analysis...")
if not (DATA / "suppliers.csv").exists():
    generate(DATA)

df, log, src = build_dataset(DATA)
u5, model = an.unit5(df)

latest = df[df["month"] == df["month"].max()].copy()
latest["disruption_prob"] = model.predict_proba(latest[an.CLASS_FEATURES])[:, 1]
latest["priority"] = 0.5 * latest["risk_score"] / 100 + 0.5 * latest["disruption_prob"]
latest = latest.sort_values("priority", ascending=False)

suppliers = [{
    "id": r.supplier_id, "name": r.supplier_name, "country": r.country, "region": r.region,
    "category": r.category, "lat": r.latitude, "lon": r.longitude, "spend": r.annual_spend_usd,
    "single_source": int(r.single_source), "tier": int(r.tier),
    "score": r.risk_score, "level": r.risk_level, "prob": r.disruption_prob, "priority": r.priority,
    "sub": {k: getattr(r, k) for k in WEIGHTS},
    # current conditions, used as the starting point of the what-if sliders
    "values": {
        "delay_days": r.delay_3m_avg, "on_time_rate": r.on_time_3m_avg, "defect_rate": r.defect_3m_avg,
        "order_fill_rate": r.order_fill_rate, "political_stability": r.political_stability,
        "news_sentiment": r.news_sentiment, "extreme_weather_index": r.extreme_weather_index,
        "trade_restriction": r.trade_restriction, "natural_disaster": r.natural_disaster,
        "credit_score": r.credit_score, "debt_ratio": r.debt_ratio, "revenue_growth": r.revenue_growth,
        "single_source": r.single_source,
    },
} for r in latest.itertuples()]

region_heat = latest.groupby("region")[list(WEIGHTS)].mean()
trend = df.groupby("month").agg(risk=("risk_score", "mean"), dis=("disruption_event", "mean"))

RESULTS = clean({
    "month": df["month"].max().strftime("%B %Y"),
    "next_month": (df["month"].max() + pd.offsets.MonthBegin(1)).strftime("%B %Y"),
    "overview": {
        "n": len(latest),
        "avg_score": latest["risk_score"].mean(),
        "high": int(latest["risk_level"].isin(["High", "Critical"]).sum()),
        "likely": int((latest["disruption_prob"] >= ALERT).sum()),
        "alert": ALERT,
        "spend_at_risk": latest.loc[latest["disruption_prob"] >= ALERT, "annual_spend_usd"].sum(),
        "trend": {"month": [m.strftime("%b %y") for m in trend.index],
                  "risk": trend["risk"].tolist(), "dis": (trend["dis"] * 100).tolist()},
        "heat": {"regions": region_heat.index.tolist(), "areas": [a.title() for a in WEIGHTS],
                 "values": region_heat.values.tolist()},
    },
    "suppliers": suppliers,
    "weights": WEIGHTS,
    "unit1": an.unit1(DATA, df, log),
    "unit2": an.unit2(df),
    "unit3": an.unit3(df, latest),
    "unit4": an.unit4(df),
    "unit5": u5,
})
print("SupplyGuard: ready at http://127.0.0.1:5000")


# ---------------------------------------------------------------- routes
@app.route("/")
def home():
    return app.send_static_file("index.html")


@app.route("/api/results")
def results():
    return jsonify(RESULTS)


@app.route("/api/supplier/<sid>")
def supplier(sid):
    hist = df[df["supplier_id"] == sid]
    if hist.empty:
        return jsonify({"error": f"No supplier with id {sid}"}), 404
    row = latest[latest["supplier_id"] == sid].iloc[0]
    return jsonify(clean({
        "month": [m.strftime("%b %y") for m in hist["month"]],
        "score": hist["risk_score"].tolist(),
        "delay": hist["delay_days"].tolist(),
        "events": hist["disruption_event"].tolist(),
        "recs": recommendations(row, row["disruption_prob"]),
    }))


@app.route("/api/whatif", methods=["POST"])
def whatif():
    body = request.get_json()
    base = latest[latest["supplier_id"] == body["id"]]
    if base.empty:
        return jsonify({"error": "Unknown supplier"}), 404
    row = base.copy()
    for key, value in body["values"].items():
        row[key] = float(value)
    # sliders set the "current" value, so keep the 3-month averages in step
    row["delay_3m_avg"] = row["delay_days"]
    row["on_time_3m_avg"] = row["on_time_rate"]
    row["defect_3m_avg"] = row["defect_rate"]

    scores = compute_risk_scores(row).iloc[0]
    prob = float(model.predict_proba(row[an.CLASS_FEATURES])[:, 1][0])
    return jsonify(clean({
        "score": scores["risk_score"], "level": scores["risk_level"], "prob": prob,
        "sub": {k: scores[k] for k in WEIGHTS},
        "recs": recommendations(scores, prob),
    }))


if __name__ == "__main__":
    app.run(debug=False, port=5000)
