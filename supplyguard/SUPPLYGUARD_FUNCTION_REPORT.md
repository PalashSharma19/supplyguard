# SupplyGuard Function and Data-Flow Investigation

This report documents the read-only investigation of the SupplyGuard Flask analytics project. No Python, JavaScript, HTML, CSS, CSV, or configuration files were changed.

## 1. Functions by file

### `pipeline.py`

| Function | Line | Description |
|---|---:|---|
| `_scale` | 26 | Scales values into the `0..1` risk range and clips them. |
| `load_and_clean` | 34 | Loads five CSV sources, cleans text, removes duplicates, handles outliers, and imputes missing values. |
| `merge_and_engineer` | 82 | Merges all sources and creates rolling, trend, lag, and prediction-target columns. |
| `compute_risk_scores` | 116 | Calculates five weighted risk components, total risk score, and risk level. |
| `risk_level` | 150 | Converts a numeric score into Low, Medium, High, or Critical. |
| `recommendations` | 157 | Produces mitigation recommendations from risk scores and disruption probability. |
| `build_dataset` | 185 | Runs cleaning, merging, feature engineering, and risk scoring as one pipeline. |

### `analytics.py`

| Function | Line | Description |
|---|---:|---|
| `unit1` | 59 | Reports data types, raw data problems, missing values, cleaning logs, and imputation MAE results. |
| `show` | 78 | Formats example values for the Unit 1 type table. |
| `unit2` | 136 | Performs exploratory analysis: distributions, outliers, correlations, pair plots, and PCA. |
| `unit3` | 203 | Produces descriptive statistics, category/region summaries, trends, and country clusters. |
| `_decision` | 251 | Converts a p-value into a statistical decision and explanation. |
| `_groups` | 257 | Groups a dataframe column and returns values and means for each group. |
| `unit4` | 263 | Runs t-tests, ANOVA, chi-square tests, and root-cause comparisons. |
| `_clf_metrics` | 357 | Calculates classification metrics and ROC-curve data. |
| `unit5` | 365 | Runs simple regression, multiple regression, logistic regression, and SVM analysis. |

### `data_generator.py`

| Function | Line | Description |
|---|---:|---|
| `_sigmoid` | 46 | Converts a numeric value into a probability-like value. |
| `generate` | 50 | Creates the five synthetic CSV data sources and deliberately injects data-quality problems. |

### `server.py`

| Function | Line | Description |
|---|---:|---|
| `clean` | 26 | Converts NumPy and pandas values into JSON-compatible Python values. |
| `home` | 106 | Serves `index.html` for `/`. |
| `results` | 111 | Returns the precomputed `RESULTS` object as JSON at `/api/results`. |
| `supplier` | 116 | Returns historical data and recommendations for one supplier. |
| `whatif` | 131 | Recalculates risk for slider-adjusted supplier values at `/api/whatif`. |

## 2. Call locations

| Function | Called by | Exact call locations |
|---|---|---|
| `load_and_clean` | `build_dataset` | `pipeline.py:186` |
| `merge_and_engineer` | `build_dataset` | `pipeline.py:187` |
| `compute_risk_scores` | `build_dataset`, `whatif` | `pipeline.py:188`, `server.py:144` |
| `build_dataset` | Server startup code, pipeline main block | `server.py:50`, `pipeline.py:194` |
| `generate` | Server startup condition, generator main block | `server.py:48`, `data_generator.py:200` |
| `unit1` | Server startup `RESULTS` construction | `server.py:95` |
| `unit2` | Server startup `RESULTS` construction | `server.py:96` |
| `unit3` | Server startup `RESULTS` construction | `server.py:97` |
| `unit4` | Server startup `RESULTS` construction | `server.py:98` |
| `unit5` | Server startup, with its first return item assigned to `u5` | `server.py:51` |

## 3. Function returning the requested dictionary

The function is:

```python
analytics.unit1(data_dir, df, cleaning_log)
```

Its return statement is at `analytics.py:125-130` and contains:

```text
types
problems
missing
log
imputation
hidden
shape_raw
shape_clean
```

It is called at `server.py:95`:

```python
"unit1": an.unit1(DATA, df, log),
```

The return value is received directly into the `"unit1"` key of the `RESULTS` dictionary. There is no separate Python variable for this dictionary.

## 4. Full return-value path

```text
analytics.unit1(...)
    -> RESULTS["unit1"]
    -> GET /api/results
    -> jsonify(RESULTS)
    -> fetch("/api/results") in static/js/app.js
    -> R = data
    -> renderUnit1()
```

Relevant locations:

1. `unit1` creates the dictionary at `analytics.py:125-130`.
2. The dictionary is embedded in `RESULTS` at `server.py:89-99`.
3. The route returns it as JSON at `server.py:111-113`.
4. JavaScript fetches the JSON and assigns it to `R` at `static/js/app.js:74-84`.
5. `renderUnit1` reads `R.unit1` at `static/js/app.js:311`.

### JavaScript readers

| JSON key | JavaScript reader | Frontend output |
|---|---|---|
| `types` | `renderUnit1` | `#u1Types` table |
| `problems` | `renderUnit1` | `#u1Problems` table |
| `missing` | `renderUnit1` | `#u1Missing` Plotly chart |
| `log` | `renderUnit1` | `#u1Log` list |
| `imputation` | `renderUnit1` | `#u1Imp` Plotly chart |
| `hidden` | `renderUnit1` | Text in `#u1ImpNote` |
| `shape_raw` | `renderUnit1` | `#u1Sources` source summary |

None of the requested keys are sent to the browser and ignored:

```text
problems: rendered
missing: rendered
imputation: rendered
shape_raw: rendered
types: rendered
log: rendered
```

Additional observation: `shape_clean` is included in the JSON but is not read anywhere in `static/js/app.js`.

## 5. Dataframe used by the imputation experiment

Inside `unit1`, the experiment uses:

```python
truth = df[["supplier_id", "defect_rate"]].copy()
```

The `df` argument is the final merged and engineered dataframe with risk-score columns, not the raw dataframe.

The call chain is:

```python
df, log, src = build_dataset(DATA)
```

at `server.py:50`, followed by:

```python
an.unit1(DATA, df, log)
```

at `server.py:95`.

`build_dataset` creates this dataframe by:

1. Cleaning and imputing raw data in `load_and_clean`.
2. Merging and engineering features in `merge_and_engineer`.
3. Adding risk scores in `compute_risk_scores`.

Therefore, the experiment operates on the cleaned/merged dataframe.

Yes, the `defect_rate` values it hides could already have been imputed during cleaning. `load_and_clean` imputes missing `defect_rate` values at `pipeline.py:63-70`. The experiment then randomly hides 10% of the already-cleaned values. It does not distinguish originally observed values from values filled during cleaning.

## 6. Terminal output and `__main__` blocks

### Explicit terminal output

The project uses `print`, but not application-level logging.

| Location | Output |
|---|---|
| `server.py:46` | “preparing data and running analysis...” |
| `server.py:101` | Server-ready message |
| `pipeline.py:195-196` | Cleaning log and risk-level counts |
| `data_generator.py:201` | Data-generation confirmation |

There are no explicit `logging` calls in the project source files.

### `if __name__ == "__main__"` blocks

- `data_generator.py:199-201` calls `generate()`.
- `pipeline.py:193-196` calls `build_dataset()`.
- `server.py:153-154` calls `app.run(...)`.

Important: `server.py` performs data preparation and analysis at module import time, before the `__main__` block. The Flask server itself starts only through `app.run(...)`.

## 7. Function result-flow table

| Function | File | Called by | What it returns | Where the result ends up |
|---|---|---|---|---|
| `_scale` | `pipeline.py` | `compute_risk_scores` | NumPy array of scaled values | Risk-score calculation |
| `load_and_clean` | `pipeline.py` | `build_dataset` | Source-data dictionary and cleaning log | Used by pipeline |
| `merge_and_engineer` | `pipeline.py` | `build_dataset` | Merged engineered dataframe | Used by pipeline |
| `compute_risk_scores` | `pipeline.py` | `build_dataset`, `whatif` | Risk-component dataframe | Main dataset or `/api/whatif` |
| `risk_level` | `pipeline.py` | `compute_risk_scores` | Risk-level string | Risk-score dataframe |
| `recommendations` | `pipeline.py` | `supplier`, `whatif` | List of recommendations | `/api/supplier` or `/api/whatif` |
| `build_dataset` | `pipeline.py` | Server startup, pipeline main block | Final dataframe, log, cleaned sources | `server.py`, terminal in main block |
| `_sigmoid` | `data_generator.py` | `generate` | Probability-like float | Synthetic data generation |
| `generate` | `data_generator.py` | Server startup, generator main block | Output directory path | CSV files; terminal confirmation |
| `unit1` | `analytics.py` | `server.py` | Unit 1 dictionary | `RESULTS["unit1"]` -> `/api/results` -> Unit 1 frontend |
| `unit2` | `analytics.py` | `server.py` | EDA dictionary | `RESULTS["unit2"]` -> API -> Unit 2 frontend |
| `unit3` | `analytics.py` | `server.py` | Descriptive-analysis dictionary | `RESULTS["unit3"]` -> API -> Unit 3 frontend |
| `unit4` | `analytics.py` | `server.py` | Statistical-test dictionary | `RESULTS["unit4"]` -> API -> Unit 4 frontend |
| `_decision` | `analytics.py` | `unit4` | Decision string and explanation | Unit 4 result |
| `_groups` | `analytics.py` | `unit4` | Group values and means | Unit 4 result |
| `unit5` | `analytics.py` | `server.py` | Prediction dictionary and fitted logistic model | `RESULTS["unit5"]` plus server predictions |
| `_clf_metrics` | `analytics.py` | `unit5` | Classification metrics and ROC data | Unit 5 result |
| `clean` | `server.py` | `RESULTS`, `supplier`, `whatif` | JSON-compatible object | API responses |
| `home` | `server.py` | Flask `/` route | `index.html` response | Browser page |
| `results` | `server.py` | Flask `/api/results` route | JSON response | JavaScript `R` |
| `supplier` | `server.py` | Flask `/api/supplier/<sid>` route | Supplier-history JSON | Supplier frontend |
| `whatif` | `server.py` | Flask `/api/whatif` route | Scenario score/recommendation JSON | What-if frontend |

## 8. Terminal commands for each stage

Run these commands from:

```powershell
cd C:\Users\gamin\OneDrive\Desktop\supplyguard\supplyguard
```

### Generate synthetic data

This writes or overwrites the CSV files, so do not run it if you want a strictly non-mutating command.

```powershell
python -c "from data_generator import generate; print(generate('data'))"
```

### Run `load_and_clean`

```powershell
python -c "from pipeline import load_and_clean; src, log = load_and_clean('data'); print('CLEANING LOG:'); print(*log, sep='\n'); print('\nSHAPES:'); print({k: v.shape for k, v in src.items()})"
```

### Run `merge_and_engineer`

```powershell
python -c "from pipeline import load_and_clean, merge_and_engineer; src, _ = load_and_clean('data'); df = merge_and_engineer(src); print(df.to_string())"
```

### Run `compute_risk_scores`

```powershell
python -c "from pipeline import load_and_clean, merge_and_engineer, compute_risk_scores; src, _ = load_and_clean('data'); merged = merge_and_engineer(src); print(compute_risk_scores(merged).to_string())"
```

### Run `build_dataset`

```powershell
python -c "from pipeline import build_dataset; df, log, src = build_dataset('data'); print('CLEANING LOG:'); print(*log, sep='\n'); print('\nRISK COUNTS:'); print(df['risk_level'].value_counts()); print('\nDATAFRAME:'); print(df.to_string())"
```

### Run `unit1`

```powershell
python -c "from pipeline import build_dataset; from analytics import unit1; df, log, _ = build_dataset('data'); print(unit1('data', df, log))"
```

### Run `unit2`

```powershell
python -c "from pipeline import build_dataset; from analytics import unit2; df, _, _ = build_dataset('data'); print(unit2(df))"
```

### Run `unit3`

```powershell
python -c "from pipeline import build_dataset; from analytics import unit3; df, _, _ = build_dataset('data'); latest = df[df['month'] == df['month'].max()].copy(); print(unit3(df, latest))"
```

### Run `unit4`

```powershell
python -c "from pipeline import build_dataset; from analytics import unit4; df, _, _ = build_dataset('data'); print(unit4(df))"
```

### Run `unit5`

```powershell
python -c "from pipeline import build_dataset; from analytics import unit5; df, _, _ = build_dataset('data'); result, model = unit5(df); print(result); print('\nMODEL:'); print(model)"
```

### Exercise `/api/results` without starting Flask

This uses Flask's in-process test client and does not open a server port.

```powershell
python -c "from server import app; response = app.test_client().get('/api/results'); print(response.status_code); print(response.get_json())"
```

## Follow-up

The requested report has now been saved as this new Markdown file. If you want a separate helper script that prints:

1. the raw-data problems table,
2. missing values per column, and
3. imputation results sorted by MAE,

confirm first. It can be implemented as a new standalone script without modifying any existing project file.
