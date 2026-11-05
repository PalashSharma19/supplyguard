"""
SupplyGuard - Analytics (one function per syllabus unit)
--------------------------------------------------------
Unit 1  Introduction: data types, data problems, cleaning, imputation
Unit 2  EDA: univariate, bivariate, multivariate, outliers, decorrelation
Unit 3  Descriptive: summary statistics, bar / pie / line charts, dendrogram
Unit 4  Diagnostic: t-test, ANOVA, chi-square, root causes
Unit 5  Predictive: simple & multiple regression, logistic regression, SVM

Every function returns plain Python dicts/lists so the web page can draw them.
"""

from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
from scipy.cluster.hierarchy import linkage, dendrogram, fcluster
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.svm import SVC
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score,
                             roc_auc_score, roc_curve, confusion_matrix, r2_score,
                             mean_squared_error)

from pipeline import WEIGHTS

ALPHA = 0.05

# Readable names for the numeric columns we analyse
NUMERIC = {
    "delay_days": "Delivery delay (days)",
    "on_time_rate": "On-time rate",
    "defect_rate": "Defect rate",
    "order_fill_rate": "Order fill rate",
    "credit_score": "Credit score",
    "debt_ratio": "Debt ratio",
    "political_stability": "Political stability",
    "news_sentiment": "News sentiment",
    "extreme_weather_index": "Extreme weather index",
    "risk_score": "Risk score",
}

# Features (X) and label (y) for the classifiers in Unit 5
CLASS_FEATURES = [
    "delay_3m_avg", "on_time_3m_avg", "defect_3m_avg", "order_fill_rate", "disruptions_last_3m",
    "political_stability", "news_sentiment", "trade_restriction", "extreme_weather_index",
    "natural_disaster", "credit_score", "debt_ratio", "revenue_growth",
    "tier", "years_partnership", "single_source",
]
LABEL = "disruption_next_month"


# =========================================================================
# UNIT 1 - Introduction to data analytics
# =========================================================================
def unit1(data_dir, df, cleaning_log):
    raw = {n: pd.read_csv(Path(data_dir) / f"{n}.csv")
           for n in ["suppliers", "operations", "environment", "geopolitics", "financials"]}

    # --- Types of data: quantitative vs qualitative ---
    data_types = [
        ("supplier_id", "Qualitative", "Nominal (identifier)"),
        ("country", "Qualitative", "Nominal"),
        ("category", "Qualitative", "Nominal"),
        ("transport_mode", "Qualitative", "Nominal"),
        ("risk_level", "Qualitative", "Ordinal (Low < Medium < High < Critical)"),
        ("tier", "Qualitative", "Ordinal (1 < 2 < 3)"),
        ("single_source", "Qualitative", "Binary (yes / no)"),
        ("orders_placed", "Quantitative", "Discrete (counted)"),
        ("conflict_events", "Quantitative", "Discrete (counted)"),
        ("delay_days", "Quantitative", "Continuous (measured)"),
        ("defect_rate", "Quantitative", "Continuous (ratio)"),
        ("credit_score", "Quantitative", "Continuous (interval-like)"),
    ]
    def show(v):
        return f"{v:.3f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)
    types_table = [{"column": c, "example": show(df[c].iloc[0]), "type": t, "subtype": s}
                   for c, t, s in data_types]

    # --- Real-world data problems found in the raw files ---
    ops = raw["operations"]
    sup = raw["suppliers"]
    tidy = sup["country"].str.strip().str.title().replace({"Usa": "USA"})
    problems = [
        {"problem": "Missing values", "where": "operations.defect_rate, financials.credit_score",
         "count": int(ops["defect_rate"].isna().sum() + raw["financials"]["credit_score"].isna().sum()),
         "fix": "Interpolation within each supplier / last known value"},
        {"problem": "Duplicate records", "where": "operations",
         "count": int(ops.duplicated(subset=["supplier_id", "month"]).sum()),
         "fix": "Dropped exact supplier-month duplicates"},
        {"problem": "Corrupted values", "where": "operations.actual_lead_time_days",
         "count": int(((ops["actual_lead_time_days"] - ops["planned_lead_time_days"]) > 120).sum()),
         "fix": "Impossible values (999 days) set to missing, then imputed"},
        {"problem": "Inconsistent text", "where": "suppliers.country",
         "count": int((sup["country"] != tidy).sum()),
         "fix": "Trimmed spaces and standardised capitalisation"},
    ]
    missing_by_col = []
    for name, d in raw.items():
        for col, n in d.isna().sum().items():
            if n > 0:
                missing_by_col.append({"column": f"{name}.{col}", "missing": int(n),
                                       "percent": round(100 * n / len(d), 2)})

    # --- Imputation experiment: hide 10% of known values, compare methods ---
    rng = np.random.default_rng(7)
    truth = df[["supplier_id", "defect_rate"]].copy()
    hide = rng.random(len(truth)) < 0.10
    s = truth["defect_rate"].mask(hide)
    by_sup = s.groupby(truth["supplier_id"])
    methods = {
        "Mean": s.fillna(s.mean()),
        "Median": s.fillna(s.median()),
        "Forward fill": by_sup.ffill().fillna(s.mean()),
        "Supplier mean": s.fillna(by_sup.transform("mean")),
        "Linear interpolation": by_sup.transform(lambda x: x.interpolate(limit_direction="both")),
    }
    imputation = [{"method": m, "mae": float(np.abs(v[hide] - truth["defect_rate"][hide]).mean())}
                  for m, v in methods.items()]
    imputation.sort(key=lambda r: r["mae"])

    return {
        "types": types_table, "problems": problems, "missing": missing_by_col,
        "log": cleaning_log, "imputation": imputation, "hidden": int(hide.sum()),
        "shape_raw": {n: list(d.shape) for n, d in raw.items()},
        "shape_clean": list(df.shape),
    }


# =========================================================================
# UNIT 2 - Exploratory data analysis
# =========================================================================
def unit2(df):
    cols = list(NUMERIC)

    # Raw columns for histograms / box / violin / scatter (drawn in the browser)
    columns = {c: df[c].round(4).tolist() for c in cols}
    for c in ["risk_level", "region", "category"]:
        columns[c] = df[c].tolist()

    # Frequency distribution tables
    freq = {}
    for c in cols:
        counts, edges = np.histogram(df[c], bins=8)
        rel = counts / counts.sum()
        freq[c] = [{"interval": f"{edges[i]:.3g} – {edges[i + 1]:.3g}", "freq": int(counts[i]),
                    "rel": float(rel[i]), "cum": float(rel[: i + 1].sum())} for i in range(len(counts))]

    # Outlier detection (IQR rule) - treatment = capping at the fences
    outliers = {}
    for c in cols:
        q1, q3 = df[c].quantile([0.25, 0.75])
        iqr = q3 - q1
        lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        outliers[c] = {"q1": q1, "q3": q3, "iqr": iqr, "lower": lo, "upper": hi,
                       "count": int(((df[c] < lo) | (df[c] > hi)).sum())}

    # Pair plot sample
    pair_cols = ["delay_days", "political_stability", "credit_score", "extreme_weather_index"]
    sample = df.sample(500, random_state=1)
    pair = {c: sample[c].round(3).tolist() for c in pair_cols + ["risk_level"]}

    # Decorrelation & variable selection:
    # if two features have |r| > 0.75, keep the one more related to the label.
    cand = ["delay_days", "delay_3m_avg", "on_time_rate", "on_time_3m_avg", "defect_rate",
            "defect_3m_avg", "order_fill_rate", "political_stability", "news_sentiment",
            "extreme_weather_index", "credit_score", "debt_ratio", "revenue_growth", "years_partnership"]
    labeled = df.dropna(subset=[LABEL])
    cm = labeled[cand].corr()
    target_r = labeled[cand].corrwith(labeled[LABEL]).abs()
    all_pairs = [(a, b, cm.loc[a, b]) for i, a in enumerate(cand) for b in cand[i + 1:]]
    all_pairs.sort(key=lambda t: -abs(t[2]))          # strongest correlation first
    dropped, pairs = set(), []
    for a, b, r in all_pairs:
        if abs(r) > 0.75 and a not in dropped and b not in dropped:
            keep, drop = (a, b) if target_r[a] >= target_r[b] else (b, a)
            dropped.add(drop)
            pairs.append({"a": a, "b": b, "r": r, "keep": keep, "drop": drop})
    selected = [c for c in cand if c not in dropped]

    # PCA: the classic decorrelation technique (new axes are uncorrelated)
    pca = PCA().fit(StandardScaler().fit_transform(labeled[cand]))
    ev = pca.explained_variance_ratio_
    n90 = int(np.searchsorted(np.cumsum(ev), 0.90) + 1)

    return {
        "labels": NUMERIC, "columns": columns, "freq": freq, "outliers": outliers,
        "corr": {"cols": cols, "values": df[cols].corr().round(3).values.tolist()},
        "cov": {"cols": cols, "values": df[cols].cov().values.tolist()},
        "pair": pair, "pair_cols": pair_cols,
        "decor": {"pairs": pairs, "selected": selected, "dropped": sorted(dropped),
                  "candidates": cand, "target_r": target_r.round(3).to_dict()},
        "pca": {"ratio": ev.tolist(), "cum": np.cumsum(ev).tolist(), "n90": n90, "n": len(cand)},
    }


# =========================================================================
# UNIT 3 - Descriptive analytics
# =========================================================================
def unit3(df, latest):
    summary = []
    for c in ["delay_days", "on_time_rate", "defect_rate", "credit_score",
              "political_stability", "extreme_weather_index", "risk_score"]:
        x = df[c]
        summary.append({
            "variable": NUMERIC.get(c, c), "mean": x.mean(), "median": x.median(),
            "mode": x.round(2).mode().iloc[0], "std": x.std(), "var": x.var(),
            "min": x.min(), "max": x.max(), "range": x.max() - x.min(),
            "skew": x.skew(), "kurtosis": x.kurt(),
        })

    by_cat = df.groupby("category")["risk_score"].mean().sort_values(ascending=False)
    by_region = (df.groupby("region")["disruption_event"].mean() * 100).sort_values(ascending=False)
    levels = latest["risk_level"].value_counts().reindex(["Low", "Medium", "High", "Critical"]).fillna(0)
    monthly = df.groupby("month").agg(delay=("delay_days", "mean"),
                                      disruption=("disruption_event", "mean"),
                                      risk=("risk_score", "mean"))

    # Dendrogram: hierarchical clustering of countries by their average risk profile
    prof_cols = ["delay_days", "defect_rate", "political_stability",
                 "extreme_weather_index", "credit_score", "risk_score"]
    prof = df.groupby("country")[prof_cols].mean()
    Z = linkage(StandardScaler().fit_transform(prof), method="ward")
    d = dendrogram(Z, labels=prof.index.tolist(), no_plot=True)
    groups = fcluster(Z, 3, criterion="maxclust")
    clusters = {}
    for country, g in zip(prof.index, groups):
        clusters.setdefault(int(g), []).append(country)

    return {
        "summary": summary,
        "by_category": {"x": by_cat.index.tolist(), "y": by_cat.values.tolist()},
        "by_region": {"x": by_region.index.tolist(), "y": by_region.values.tolist()},
        "levels": {"x": levels.index.tolist(), "y": levels.values.tolist()},
        "monthly": {"month": [m.strftime("%b %y") for m in monthly.index],
                    "delay": monthly["delay"].tolist(),
                    "disruption": (monthly["disruption"] * 100).tolist(),
                    "risk": monthly["risk"].tolist()},
        "dendro": {"icoord": d["icoord"], "dcoord": d["dcoord"], "labels": d["ivl"],
                   "clusters": clusters,
                   "risk": prof["risk_score"].round(1).to_dict()},
    }


# =========================================================================
# UNIT 4 - Diagnostic analytics (hypothesis testing)
# =========================================================================
def _decision(p, yes, no):
    if p < ALPHA:
        return "Reject H₀", yes
    return "Fail to reject H₀", no


def _groups(df, col, by, order=None):
    keys = order or sorted(df[by].unique())
    return [{"name": str(k), "values": df.loc[df[by] == k, col].round(3).tolist(),
             "mean": float(df.loc[df[by] == k, col].mean())} for k in keys]


def unit4(df):
    tests = []

    # 1. Independent t-test: single-source vs multi-source suppliers
    a = df.loc[df["single_source"] == 1, "delay_days"]
    b = df.loc[df["single_source"] == 0, "delay_days"]
    t, p = stats.ttest_ind(a, b, equal_var=False)
    dec, txt = _decision(p, f"Single-source suppliers are late by {a.mean() - b.mean():.2f} more days "
                            "on average, and this difference is statistically significant.",
                         "There is no significant difference in delay between the two groups.")
    tests.append({"id": "t1", "test": "Independent t-test (Welch)", "stat_name": "t", "stat": t, "p": p,
                  "question": "Do single-source suppliers deliver later than multi-source ones?",
                  "h0": "Mean delay is the same for single-source and multi-source suppliers.",
                  "h1": "Mean delay is different between the two groups.",
                  "decision": dec, "meaning": txt, "chart": "box", "y": "Delivery delay (days)",
                  "groups": [{**g, "name": n} for g, n in
                             zip(_groups(df, "delay_days", "single_source", [1, 0]),
                                 ["Single source", "Multi source"])]})

    # 2. t-test: trade restriction active vs not
    a = df.loc[df["trade_restriction"] == 1, "delay_days"]
    b = df.loc[df["trade_restriction"] == 0, "delay_days"]
    t, p = stats.ttest_ind(a, b, equal_var=False)
    dec, txt = _decision(p, f"Trade restrictions add about {a.mean() - b.mean():.1f} days of delay on average.",
                         "Trade restrictions do not significantly change delay.")
    tests.append({"id": "t2", "test": "Independent t-test (Welch)", "stat_name": "t", "stat": t, "p": p,
                  "question": "Do trade restrictions increase delivery delays?",
                  "h0": "Mean delay is the same with and without a trade restriction.",
                  "h1": "Mean delay differs when a trade restriction is active.",
                  "decision": dec, "meaning": txt, "chart": "box", "y": "Delivery delay (days)",
                  "groups": [{**g, "name": n} for g, n in
                             zip(_groups(df, "delay_days", "trade_restriction", [1, 0]),
                                 ["Restriction active", "No restriction"])]})

    # 3. One-way ANOVA: delay across regions
    groups = _groups(df, "delay_days", "region")
    f, p = stats.f_oneway(*[g["values"] for g in groups])
    worst = max(groups, key=lambda g: g["mean"])["name"]
    dec, txt = _decision(p, f"At least one region has a different mean delay; {worst} has the highest.",
                         "Mean delay is similar across regions.")
    tests.append({"id": "a1", "test": "One-way ANOVA", "stat_name": "F", "stat": f, "p": p,
                  "question": "Does the average delay differ between regions?",
                  "h0": "All regions have the same mean delay.",
                  "h1": "At least one region's mean delay is different.",
                  "decision": dec, "meaning": txt, "chart": "box", "y": "Delivery delay (days)",
                  "groups": groups})

    # 4. One-way ANOVA: defect rate across product categories
    groups = _groups(df, "defect_rate", "category")
    f, p = stats.f_oneway(*[g["values"] for g in groups])
    dec, txt = _decision(p, "Defect rates differ between product categories.",
                         "Product category does not explain defect rates; quality depends on other factors.")
    tests.append({"id": "a2", "test": "One-way ANOVA", "stat_name": "F", "stat": f, "p": p,
                  "question": "Do some product categories have more defects than others?",
                  "h0": "All categories have the same mean defect rate.",
                  "h1": "At least one category's mean defect rate is different.",
                  "decision": dec, "meaning": txt, "chart": "box", "y": "Defect rate",
                  "groups": groups})

    # 5 & 6. Chi-square tests of independence
    for tid, col, name, q in [
        ("c1", "region", "Region", "Is disruption related to the supplier's region?"),
        ("c2", "single_source", "Single source", "Is disruption related to being a single source?"),
    ]:
        table = pd.crosstab(df[col], df["disruption_event"])
        chi2, p, dof, expected = stats.chi2_contingency(table)
        dec, txt = _decision(p, f"Disruption and {name.lower()} are associated (not independent).",
                             f"Disruption appears independent of {name.lower()}.")
        rows = ["Yes" if r == 1 else "No" if r == 0 else str(r) for r in table.index] \
            if col == "single_source" else [str(r) for r in table.index]
        tests.append({"id": tid, "test": "Chi-square test of independence", "stat_name": "χ²",
                      "stat": chi2, "p": p, "dof": int(dof), "question": q,
                      "h0": f"{name} and disruption are independent.",
                      "h1": f"{name} and disruption are associated.",
                      "decision": dec, "meaning": txt, "chart": "contingency",
                      "rows": rows, "cols": ["No disruption", "Disruption"],
                      "observed": table.values.tolist(), "expected": expected.round(1).tolist()})

    # Root cause: in months with a disruption, which risk area scored highest?
    hit = df[df["disruption_event"] == 1]
    root = hit[list(WEIGHTS)].idxmax(axis=1).value_counts()
    compare = {
        "areas": [a.title() for a in WEIGHTS],
        "disrupted": [float(hit[a].mean()) for a in WEIGHTS],
        "normal": [float(df.loc[df["disruption_event"] == 0, a].mean()) for a in WEIGHTS],
    }
    return {"tests": tests, "alpha": ALPHA,
            "root": {"x": [i.title() for i in root.index], "y": root.values.tolist(), "n": len(hit)},
            "compare": compare}


# =========================================================================
# UNIT 5 - Predictive analytics
# =========================================================================
def _clf_metrics(y, prob):
    pred = (prob >= 0.5).astype(int)
    fpr, tpr, _ = roc_curve(y, prob)
    return {"Accuracy": accuracy_score(y, pred), "Precision": precision_score(y, pred, zero_division=0),
            "Recall": recall_score(y, pred), "F1": f1_score(y, pred), "ROC AUC": roc_auc_score(y, prob),
            "confusion": confusion_matrix(y, pred).tolist(), "fpr": fpr.tolist(), "tpr": tpr.tolist()}


def unit5(df):
    # ---- Simple linear regression: delay = b0 + b1 * political_stability ----
    x, y = df[["political_stability"]], df["delay_days"]
    lr = LinearRegression().fit(x, y)
    xs = np.linspace(x.min().iloc[0], x.max().iloc[0], 2)
    samp = df.sample(700, random_state=3)
    simple = {"slope": lr.coef_[0], "intercept": lr.intercept_, "r2": lr.score(x, y),
              "x": samp["political_stability"].tolist(), "y": samp["delay_days"].tolist(),
              "line_x": xs.tolist(), "line_y": lr.predict(pd.DataFrame({"political_stability": xs})).tolist()}

    # ---- Multiple linear regression ----
    mfeat = ["political_stability", "extreme_weather_index", "credit_score",
             "debt_ratio", "trade_restriction", "single_source"]
    Xtr, Xte, ytr, yte = train_test_split(df[mfeat], df["delay_days"], test_size=0.25, random_state=42)
    mlr = LinearRegression().fit(Xtr, ytr)
    pred = mlr.predict(Xte)
    multiple = {"features": mfeat, "coef": mlr.coef_.tolist(), "intercept": mlr.intercept_,
                "r2": r2_score(yte, pred), "rmse": float(np.sqrt(mean_squared_error(yte, pred))),
                "actual": yte.iloc[:500].tolist(), "pred": pred[:500].tolist()}

    # ---- Classification: will the supplier be disrupted next month? ----
    labeled = df.dropna(subset=[LABEL])
    X, y = labeled[CLASS_FEATURES], labeled[LABEL].astype(int)
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)

    logreg = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced"))
    svm = make_pipeline(StandardScaler(), SVC(kernel="rbf", C=1.0, probability=True,
                                              class_weight="balanced", random_state=42))
    logreg.fit(Xtr, ytr)
    svm.fit(Xtr, ytr)
    results = {"Logistic regression": _clf_metrics(yte, logreg.predict_proba(Xte)[:, 1]),
               "SVM (RBF kernel)": _clf_metrics(yte, svm.predict_proba(Xte)[:, 1])}

    coefs = pd.Series(logreg[-1].coef_[0], index=CLASS_FEATURES).sort_values()
    return {
        "simple": simple, "multiple": multiple,
        "classification": {"results": results, "features": CLASS_FEATURES, "label": LABEL,
                           "n_train": len(Xtr), "n_test": len(Xte), "base_rate": float(y.mean()),
                           "coef": {"x": coefs.values.tolist(), "y": coefs.index.tolist()}},
    }, logreg
