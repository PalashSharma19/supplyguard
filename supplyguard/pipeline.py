"""
SupplyGuard - Data Pipeline & Risk Logic
----------------------------------------
Step 1  Load the 5 raw sources
Step 2  Clean them (and keep a log of every fix, for the report)
Step 3  Merge them into one supplier-month analytical table
Step 4  Feature engineering (rolling averages, trends, lags)
Step 5  Rule-based SupplyGuard Risk Score (0-100) with 5 sub-scores
Step 6  Create the prediction target: "disruption next month?"
"""

from pathlib import Path
import numpy as np
import pandas as pd

# --------------------------------------------------------------------------
# Risk-score configuration (fixed bounds so scores are comparable over time)
# --------------------------------------------------------------------------
WEIGHTS = {"operational": 0.30, "geopolitical": 0.25, "financial": 0.20,
           "environmental": 0.15, "structural": 0.10}

LEVELS = [(25, "Low"), (45, "Medium"), (65, "High"), (101, "Critical")]
LEVEL_COLORS = {"Low": "#2e9e5b", "Medium": "#e0b000", "High": "#e8742a", "Critical": "#c8312f"}


def _scale(x, lo, hi):
    """Map x linearly onto 0..1 between lo (safe) and hi (dangerous), clipped."""
    return np.clip((np.asarray(x, dtype=float) - lo) / (hi - lo), 0, 1)


# --------------------------------------------------------------------------
# 1 + 2. Load and clean
# --------------------------------------------------------------------------
def load_and_clean(data_dir="data"):
    d = Path(data_dir)
    log = []

    suppliers = pd.read_csv(d / "suppliers.csv")
    operations = pd.read_csv(d / "operations.csv", parse_dates=["month"])
    environment = pd.read_csv(d / "environment.csv", parse_dates=["month"])
    geopolitics = pd.read_csv(d / "geopolitics.csv", parse_dates=["month"])
    financials = pd.read_csv(d / "financials.csv")

    # Text standardisation
    cleaned = suppliers["country"].str.strip().str.title().replace({"Usa": "USA"})
    bad = int((suppliers["country"] != cleaned).sum())
    suppliers["country"] = cleaned
    log.append(f"Standardised {bad} inconsistent country names (case / whitespace).")

    # Duplicates
    before = len(operations)
    operations = operations.drop_duplicates(subset=["supplier_id", "month"])
    log.append(f"Removed {before - len(operations)} duplicate operations records.")

    # Outliers: impossible lead times (> planned + 120 days) treated as entry errors
    delay = operations["actual_lead_time_days"] - operations["planned_lead_time_days"]
    bad_mask = delay > 120
    operations.loc[bad_mask, "actual_lead_time_days"] = np.nan
    log.append(f"Flagged {int(bad_mask.sum())} impossible lead-time values (e.g. 999) as missing.")

    # Missing values: interpolate within each supplier's own time series
    operations = operations.sort_values(["supplier_id", "month"])
    for col in ["actual_lead_time_days", "defect_rate"]:
        n_missing = int(operations[col].isna().sum())
        operations[col] = (operations.groupby("supplier_id")[col]
                           .transform(lambda s: s.interpolate(limit_direction="both")))
        log.append(f"Filled {n_missing} missing '{col}' values by per-supplier interpolation.")

    n_missing = int(financials["credit_score"].isna().sum())
    financials = financials.sort_values(["supplier_id", "quarter"])
    financials["credit_score"] = (financials.groupby("supplier_id")["credit_score"]
                                  .transform(lambda s: s.ffill().bfill()))
    log.append(f"Filled {n_missing} missing credit scores using last known quarter.")

    return {"suppliers": suppliers, "operations": operations, "environment": environment,
            "geopolitics": geopolitics, "financials": financials}, log


# --------------------------------------------------------------------------
# 3 + 4. Merge and engineer features
# --------------------------------------------------------------------------
def merge_and_engineer(src):
    ops = src["operations"].copy()
    ops["quarter"] = ops["month"].dt.year.astype(str) + "Q" + ops["month"].dt.quarter.astype(str)

    df = (ops.merge(src["suppliers"], on="supplier_id", how="left")
             .merge(src["environment"], on=["country", "month"], how="left")
             .merge(src["geopolitics"], on=["country", "month"], how="left")
             .merge(src["financials"], on=["supplier_id", "quarter"], how="left"))
    df = df.sort_values(["supplier_id", "month"]).reset_index(drop=True)

    # Financials are quarterly -> carry forward to monthly rows
    for col in ["credit_score", "debt_ratio", "revenue_growth"]:
        df[col] = df.groupby("supplier_id")[col].transform(lambda s: s.ffill().bfill())

    g = df.groupby("supplier_id")
    df["delay_days"] = (df["actual_lead_time_days"] - df["planned_lead_time_days"]).clip(lower=0)
    df["delay_3m_avg"] = g["delay_days"].transform(lambda s: s.rolling(3, min_periods=1).mean())
    df["delay_trend"] = df["delay_days"] - g["delay_days"].shift(1).fillna(df["delay_days"])
    df["on_time_3m_avg"] = g["on_time_rate"].transform(lambda s: s.rolling(3, min_periods=1).mean())
    df["defect_3m_avg"] = g["defect_rate"].transform(lambda s: s.rolling(3, min_periods=1).mean())
    df["disruptions_last_3m"] = g["disruption_event"].transform(
        lambda s: s.shift(1).rolling(3, min_periods=1).sum()).fillna(0)
    df["stability_change"] = df["political_stability"] - g["political_stability"].shift(1).fillna(
        df["political_stability"])
    df["credit_change"] = df["credit_score"] - g["credit_score"].shift(3).fillna(df["credit_score"])

    # TARGET: will this supplier have a disruption NEXT month?
    df["disruption_next_month"] = g["disruption_event"].shift(-1)
    return df


# --------------------------------------------------------------------------
# 5. Rule-based risk score (transparent, explainable logic)
# --------------------------------------------------------------------------
def compute_risk_scores(df):
    """Works on the full table or a one-row what-if DataFrame."""
    out = pd.DataFrame(index=df.index)
    out["operational"] = np.mean([
        _scale(df["delay_3m_avg"], 1, 12),
        _scale(1 - df["on_time_3m_avg"], 0.03, 0.35),
        _scale(df["defect_3m_avg"], 0.005, 0.05),
    ], axis=0)
    out["financial"] = np.mean([
        _scale(-df["credit_score"], -760, -520),
        _scale(df["debt_ratio"], 0.35, 0.9),
        _scale(-df["revenue_growth"], -0.08, 0.1),
    ], axis=0)
    out["geopolitical"] = np.mean([
        _scale(-df["political_stability"], -1.0, 2.0),
        _scale(-df["news_sentiment"], -0.3, 0.7),
        df["trade_restriction"].astype(float),
    ], axis=0)
    out["environmental"] = np.mean([
        _scale(df["extreme_weather_index"], 3, 9),
        df["natural_disaster"].astype(float),
    ], axis=0)
    out["structural"] = np.mean([
        df["single_source"].astype(float),
        _scale(df["tier"], 1, 3),
        _scale(-df["years_partnership"], -12, -1),
    ], axis=0)

    out = out * 100
    out["risk_score"] = sum(out[k] * w for k, w in WEIGHTS.items())
    out["risk_level"] = out["risk_score"].apply(risk_level)
    return out.round(2)


def risk_level(score):
    for limit, name in LEVELS:
        if score < limit:
            return name
    return "Critical"


def recommendations(row, probability=None):
    """Decision logic: turn scores into concrete mitigation actions."""
    recs = []
    if row["operational"] >= 50:
        recs.append("Operational: schedule a supplier performance review and expedite open orders.")
    if row["geopolitical"] >= 50:
        recs.append("Geopolitical: qualify a backup supplier in a different region and check tariff exposure.")
    if row["financial"] >= 50:
        recs.append("Financial: request updated financial statements; avoid large prepayments.")
    if row["environmental"] >= 50:
        recs.append("Environmental: pre-position inventory ahead of the extreme-weather season.")
    if row["structural"] >= 60:
        recs.append("Structural: this is a concentration risk, so start dual-sourcing this part.")
    if probability is not None:
        extra_days = int(round(probability * 30))
        if probability >= 0.7:
            recs.insert(0, f"URGENT: model predicts {probability:.0%} chance of disruption next month: "
                           f"raise safety stock by ~{extra_days} days of demand now.")
        elif probability >= 0.4:
            recs.append(f"Watch list: {probability:.0%} disruption probability; add ~{extra_days} days safety stock.")
    if not recs:
        recs.append("No action needed. Continue routine monitoring.")
    return recs


# --------------------------------------------------------------------------
# One-call entry point
# --------------------------------------------------------------------------
def build_dataset(data_dir="data"):
    src, log = load_and_clean(data_dir)
    df = merge_and_engineer(src)
    df = pd.concat([df, compute_risk_scores(df)], axis=1)
    log.append(f"Merged 5 sources into {len(df):,} supplier-month rows x {df.shape[1]} columns.")
    return df, log, src


if __name__ == "__main__":
    df, log, _ = build_dataset()
    print("\n".join(log))
    print(df["risk_level"].value_counts())
