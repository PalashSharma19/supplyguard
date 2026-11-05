"""
SupplyGuard - Data Generator
----------------------------
Creates five realistic (synthetic) data sources that a real supply chain team
would have to combine:

  1. suppliers.csv    - master data about each supplier (static)
  2. operations.csv   - monthly delivery performance per supplier
  3. environment.csv  - monthly weather / natural-disaster index per country
  4. geopolitics.csv  - monthly political stability, news sentiment, trade bans
  5. financials.csv   - quarterly financial health per supplier

Hidden "true risk" drives everything, so the data has real patterns to discover.
We also deliberately inject data-quality problems (missing values, duplicates,
outliers, messy text) so the cleaning step in pipeline.py has work to do.
"""

from pathlib import Path
import numpy as np
import pandas as pd

# country: (region, lat, lon, base political stability [-2.5..2.5], base weather risk [0..10])
COUNTRIES = {
    "China":        ("Asia",          35.0, 103.0, -0.3, 5.0),
    "Vietnam":      ("Asia",          16.0, 108.0,  0.0, 6.0),
    "India":        ("Asia",          21.0,  78.0, -0.6, 6.5),
    "Taiwan":       ("Asia",          23.7, 121.0,  0.8, 5.5),
    "Bangladesh":   ("Asia",          23.7,  90.4, -1.0, 7.5),
    "Indonesia":    ("Asia",          -2.5, 118.0, -0.4, 6.0),
    "Japan":        ("Asia",          36.2, 138.3,  1.0, 5.0),
    "Germany":      ("Europe",        51.2,  10.4,  0.7, 2.5),
    "Poland":       ("Europe",        52.0,  19.1,  0.5, 2.5),
    "Turkey":       ("Europe",        39.0,  35.2, -1.1, 4.0),
    "Mexico":       ("Americas",      23.6, -102.5, -0.7, 5.0),
    "USA":          ("Americas",      38.0,  -97.0,  0.3, 4.5),
    "Brazil":       ("Americas",     -14.2,  -51.9, -0.5, 4.5),
    "South Africa": ("Africa",       -30.6,   22.9, -0.3, 3.5),
    "Egypt":        ("Africa",        26.8,   30.8, -1.2, 3.0),
}

CATEGORIES = ["Electronics", "Raw Materials", "Textiles", "Chemicals", "Auto Parts"]
TRANSPORT = ["Sea", "Air", "Rail", "Road"]
PLANNED_LEAD = {"Sea": 35, "Air": 7, "Rail": 20, "Road": 10}


def _sigmoid(x):
    return 1 / (1 + np.exp(-x))


def generate(data_dir="data", n_suppliers=120, n_months=24, seed=42):
    rng = np.random.default_rng(seed)
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)

    months = pd.date_range("2024-10-01", periods=n_months, freq="MS")
    countries = list(COUNTRIES)

    # ---------------- 1. Suppliers (master data) ----------------
    sup = []
    for i in range(n_suppliers):
        c = rng.choice(countries)
        region, lat, lon, _, _ = COUNTRIES[c]
        mode = rng.choice(TRANSPORT, p=[0.5, 0.15, 0.15, 0.2])
        sup.append({
            "supplier_id": f"SUP{i + 1:03d}",
            "supplier_name": f"{rng.choice(['Apex','Nova','Global','Prime','Delta','Orion','Zenith','Vertex','Summit','Atlas'])} "
                             f"{rng.choice(['Industries','Components','Materials','Manufacturing','Trading','Works'])} {i + 1}",
            "country": c,
            "region": region,
            "category": rng.choice(CATEGORIES),
            "tier": int(rng.choice([1, 2, 3], p=[0.5, 0.35, 0.15])),
            "years_partnership": int(rng.integers(1, 16)),
            "annual_spend_usd": round(float(rng.lognormal(13.5, 0.8)), 2),
            "single_source": int(rng.random() < 0.3),
            "transport_mode": mode,
            "latitude": lat + rng.normal(0, 2.0),
            "longitude": lon + rng.normal(0, 2.0),
            "_hidden_quality": rng.normal(0, 0.6),  # unobserved supplier quality
        })
    suppliers = pd.DataFrame(sup)

    # ---------------- 2. Environment (country x month) ----------------
    env = []
    for c in countries:
        base_w = COUNTRIES[c][4]
        phase = rng.uniform(0, 2 * np.pi)
        for t, m in enumerate(months):
            w = base_w + 2.0 * np.sin(2 * np.pi * t / 12 + phase) + rng.normal(0, 1.0)
            w = float(np.clip(w, 0, 10))
            env.append({"country": c, "month": m, "extreme_weather_index": round(w, 2),
                        "natural_disaster": int(w > 8.0 and rng.random() < 0.6)})
    environment = pd.DataFrame(env)

    # ---------------- 3. Geopolitics (country x month) ----------------
    # One simulated "trade-war shock" so the data contains a real event.
    shock_country, shock_months = "China", range(14, 19)
    geo = []
    for c in countries:
        s = COUNTRIES[c][3]
        for t, m in enumerate(months):
            s = 0.9 * s + 0.1 * COUNTRIES[c][3] + rng.normal(0, 0.12)  # slow random walk
            if c == shock_country and t in shock_months:
                s_eff = s - 1.0
            else:
                s_eff = s
            p_restrict = _sigmoid(-2.5 - 1.8 * s_eff)
            restricted = int(rng.random() < p_restrict or (c == shock_country and t in shock_months))
            sentiment = np.clip(0.35 * s_eff - 0.3 * restricted + rng.normal(0, 0.15), -1, 1)
            geo.append({"country": c, "month": m,
                        "political_stability": round(float(s_eff), 3),
                        "news_sentiment": round(float(sentiment), 3),
                        "trade_restriction": restricted,
                        "conflict_events": int(rng.poisson(max(0.2, 2 - 1.5 * s_eff)))})
    geopolitics = pd.DataFrame(geo)

    # ---------------- 4 & 5. Financials + Operations (supplier x month) ----------------
    env_idx = environment.set_index(["country", "month"])
    geo_idx = geopolitics.set_index(["country", "month"])
    fin_rows, ops_rows = [], []

    for _, s in suppliers.iterrows():
        credit = rng.normal(690, 55)
        debt = np.clip(rng.normal(0.5, 0.15), 0.1, 0.95)
        prev_latent = 0.0
        for t, m in enumerate(months):
            # financial health drifts slowly
            credit = np.clip(credit + rng.normal(-1, 8), 420, 830)
            debt = np.clip(debt + rng.normal(0.003, 0.02), 0.05, 0.98)
            growth = rng.normal(0.04 - 0.15 * (debt - 0.5), 0.05)

            e = env_idx.loc[(s.country, m)]
            g = geo_idx.loc[(s.country, m)]

            # ---- hidden true risk (the "physics" of our simulated world) ----
            latent = (
                -1.0 * g.political_stability
                + 1.4 * g.trade_restriction
                + 0.22 * (e.extreme_weather_index - 5)
                + 1.2 * e.natural_disaster
                + 0.006 * (680 - credit)
                + 2.0 * (debt - 0.5)
                + 0.7 * s.single_source
                + 0.25 * (s.tier - 1)
                - 0.04 * (s.years_partnership - 8)
                + s._hidden_quality
                + rng.normal(0, 0.35)
            )
            latent = 0.6 * latent + 0.4 * prev_latent  # risk has momentum
            prev_latent = latent

            planned = PLANNED_LEAD[s.transport_mode]
            delay = max(0.0, 1.5 + 2.2 * latent + rng.normal(0, 1.5))
            on_time = float(np.clip(0.93 - 0.07 * latent + rng.normal(0, 0.04), 0.2, 1.0))
            defect = float(np.clip(0.012 + 0.007 * latent + rng.normal(0, 0.004), 0.0, 0.2))
            fill = float(np.clip(0.97 - 0.04 * latent + rng.normal(0, 0.02), 0.4, 1.0))
            disrupted = int(rng.random() < _sigmoid(-3.2 + 1.3 * latent))

            ops_rows.append({
                "supplier_id": s.supplier_id, "month": m,
                "orders_placed": int(rng.integers(5, 40)),
                "planned_lead_time_days": planned,
                "actual_lead_time_days": round(planned + delay, 1),
                "on_time_rate": round(on_time, 3),
                "defect_rate": round(defect, 4),
                "order_fill_rate": round(fill, 3),
                "disruption_event": disrupted,
            })
            if m.month in (1, 4, 7, 10):  # financials are only reported quarterly
                fin_rows.append({
                    "supplier_id": s.supplier_id,
                    "quarter": f"{m.year}Q{(m.month - 1) // 3 + 1}",
                    "credit_score": round(float(credit)),
                    "debt_ratio": round(float(debt), 3),
                    "revenue_growth": round(float(growth), 3),
                })

    operations = pd.DataFrame(ops_rows)
    financials = pd.DataFrame(fin_rows)

    # ---------------- Inject realistic data-quality problems ----------------
    idx = rng.choice(len(operations), int(0.03 * len(operations)), replace=False)
    operations.loc[idx, "defect_rate"] = np.nan                       # missing values
    idx = rng.choice(len(operations), 8, replace=False)
    operations.loc[idx, "actual_lead_time_days"] = 999.0              # data-entry errors
    operations = pd.concat([operations, operations.sample(25, random_state=seed)])  # duplicates
    idx = rng.choice(len(financials), int(0.04 * len(financials)), replace=False)
    financials.loc[idx, "credit_score"] = np.nan
    messy = rng.choice(len(suppliers), 10, replace=False)              # inconsistent text
    suppliers.loc[messy, "country"] = suppliers.loc[messy, "country"].str.upper() + " "

    suppliers.drop(columns="_hidden_quality").to_csv(data_dir / "suppliers.csv", index=False)
    operations.sample(frac=1, random_state=seed).to_csv(data_dir / "operations.csv", index=False)
    environment.to_csv(data_dir / "environment.csv", index=False)
    geopolitics.to_csv(data_dir / "geopolitics.csv", index=False)
    financials.to_csv(data_dir / "financials.csv", index=False)
    return data_dir


if __name__ == "__main__":
    out = generate()
    print(f"Generated 5 data sources in ./{out}/")
