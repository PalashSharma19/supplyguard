# SupplyGuard Read-Only Audit

This audit was performed from the existing source files only. No packages were installed, no data was generated, and no existing file was edited, renamed, or deleted. The only output is this new report.

Line numbers refer to the current files:

- `analytics.py`
- `pipeline.py`
- `server.py`
- `static/js/app.js`
- `static/index.html`
- `static/css/style.css`

## Part A: Frontend inventory

### A1. Pages, navigation entries, and sections

The visible navigation in `static/index.html:21-26` contains only:

| Navigation entry | Hash | Section |
|---|---|---|
| Overview | `#overview` | `section#overview` |
| Suppliers | `#suppliers` | `section#suppliers` |
| What-if simulator | `#whatif` | `section#whatif` |

The Unit 1-5 sections exist in the HTML but have no navigation links in the visible nav. They can still be reached by setting the hash manually because they are registered in `PAGES` in `static/js/app.js:58-61`.

#### Overview section

Defined at `static/index.html:39-62`.

| Purpose | Element id |
|---|---|
| Hero title | `heroTitle` |
| Hero text | `heroLede` |
| Supplier map | `map` |
| Map legend | `mapLegend` |
| Summary figures | `figures` |
| Monthly risk/disruption trend | `trendChart` |
| Regional component-score heatmap | `heatChart` |

#### Suppliers section

Defined at `static/index.html:64-84`.

| Purpose | Element id |
|---|---|
| Search field | `supSearch` |
| Risk-level filters | `levelFilter` |
| Supplier table | `supTable` |
| Selected supplier detail | `supDetail` |
| Dynamically-created supplier history chart | `supHist` |

`supHist` is not present in the initial HTML; it is inserted into `supDetail` by `selectSupplier` at `app.js:239-249`.

#### What-if section

Defined at `static/index.html:87-100`.

| Purpose | Element id |
|---|---|
| Supplier selector | `wiSupplier` |
| Reset button | `wiReset` |
| Dynamically-created sliders | `wiSliders` |
| What-if result | `wiResult` |

#### Unit 1 section

Defined at `static/index.html:103-145`.

| Purpose | Element id |
|---|---|
| Raw-source shape cards | `u1Sources` |
| Data-types table | `u1Types` |
| Raw-problems table | `u1Problems` |
| Missing-values chart | `u1Missing` |
| Imputation note | `u1ImpNote` |
| Imputation-MAE chart | `u1Imp` |
| Cleaning-log list | `u1Log` |

#### Unit 2 section

Defined at `static/index.html:147-220`.

| Purpose | Element id |
|---|---|
| Univariate variable selector | `u2Var` |
| Univariate chart-type controls | `u2Kind` |
| Active histogram/box/violin chart | `u2Uni` |
| Frequency table | `u2Freq` |
| X-axis selector | `u2X` |
| Y-axis selector | `u2Y` |
| Correlation/covariance text | `u2XYStats` |
| Scatter chart | `u2Scatter` |
| Correlation/covariance/pair controls | `u2Matrix` |
| Matrix explanation | `u2MatrixNote` |
| Active matrix/pair chart | `u2MatrixChart` |
| Outlier variable selector | `u2OutVar` |
| Before/after capping chart | `u2Out` |
| Outlier statistics definition list | `u2OutStats` |
| Decorrelation table | `u2Decor` |
| Selected/dropped variable chips | `u2Selected` |
| PCA explanation | `u2PcaNote` |
| PCA chart | `u2Pca` |

#### Unit 3 section

Defined at `static/index.html:223-252`.

| Purpose | Element id |
|---|---|
| Summary-statistics table | `u3Summary` |
| Average risk by category chart | `u3Bar` |
| Latest-month risk-level chart | `u3Pie` |
| Monthly trend chart | `u3Line` |
| Disruption-by-region chart | `u3Bar2` |
| Dendrogram | `u3Dendro` |
| Cluster summary | `u3Clusters` |

#### Unit 4 section

Defined at `static/index.html:255-272`.

| Purpose | Element id |
|---|---|
| Statistical-test introduction | `u4Intro` |
| Test cards and their dynamic chart/table content | `u4Tests` |
| Root-cause explanation | `u4RootNote` |
| Root-cause count chart | `u4Root` |
| Disrupted-versus-normal component chart | `u4Compare` |
| Dynamic box-chart ids | `chart_t1`, `chart_t2`, `chart_a1`, `chart_a2` |

The two chi-square tests use dynamically-created contingency tables inside `u4Tests`; they do not receive separate fixed element ids.

#### Unit 5 section

Defined at `static/index.html:275-326`.

| Purpose | Element id |
|---|---|
| Features/label explanation | `u5FLNote` |
| Feature chips | `u5Features` |
| Simple-regression equation | `u5SimpleEq` |
| Simple-regression explanation | `u5SimpleNote` |
| Simple-regression chart | `u5Simple` |
| Multiple-regression explanation | `u5MultiNote` |
| Multiple-regression coefficient table | `u5Coef` |
| Multiple-regression chart | `u5Multi` |
| Classification explanation | `u5ClfNote` |
| Classification metrics table | `u5Metrics` |
| ROC chart | `u5Roc` |
| Logistic confusion matrix | `u5CmLog` |
| SVM confusion matrix | `u5CmSvm` |
| Logistic-coefficient chart | `u5LogCoef` |

### A2. Render-function inventory

The routing table is at `static/js/app.js:58-61`. `show` activates exactly one page and lazily calls its renderer the first time that page is visited (`app.js:63-70`).

#### `renderOverview`

Definition: `app.js:87-132`.

| JSON data read | Elements written | Plotly output |
|---|---|---|
| `R.overview.n`, `likely`, `alert`, `spend_at_risk`, `avg_score`, `high`, `trend`, `heat`; `R.next_month`, `R.month`; `R.suppliers` | `heroTitle`, `heroLede`, `figures`, `mapLegend` | `map`: `scattergeo`, supplier risk map; `trendChart`: bar plus line chart, “Risk score against actual disruptions”; `heatChart`: heatmap, “Where each region's risk comes from” |

#### `renderSuppliers`

Definition: `app.js:145-160`.

| JSON data read | Elements written | Plotly/table output |
|---|---|---|
| `R.suppliers`, `R.overview.alert` | `levelFilter`, `supSearch` event handlers, `supTable`, then `supDetail` through `selectSupplier` | `supTable`: supplier HTML table; `supHist`: dynamically-created bar/line/marker history chart after selection |

`drawSupTable` is defined at `app.js:174-190`. It reads supplier `name`, `country`, `id`, `category`, `level`, `score`, and `prob`.

`selectSupplier` is defined at `app.js:216-249`. It reads the selected supplier's `name`, `id`, `country`, `region`, `category`, `tier`, `single_source`, `score`, `level`, `prob`, and `sub`; it then reads `/api/supplier/<id>` fields `month`, `events`, `delay`, `score`, and `recs`.

#### `renderWhatif`

Definition: `app.js:276-283`.

| JSON data read | Elements written | Plotly/table output |
|---|---|---|
| `R.suppliers` and each supplier's `values` | `wiSupplier`, `wiSliders`, `wiResult` | No Plotly chart or table; it creates controls and a risk-result panel |

`runWhatif` reads `/api/whatif` response fields `score`, `prob`, `level`, `sub`, and `recs` at `app.js:291-308`.

#### `renderUnit1`

Definition: `app.js:311-345`.

| JSON data read | Elements written | Plotly/table output |
|---|---|---|
| `R.unit1.shape_raw`, `types`, `problems`, `missing`, `imputation`, `hidden`, `log` | `u1Sources`, `u1Types`, `u1Problems`, `u1Missing`, `u1ImpNote`, `u1Imp`, `u1Log` | `u1Missing`: horizontal bar chart, missing values; `u1Imp`: horizontal bar chart, imputation MAE; `u1Types` and `u1Problems`: HTML tables; `u1Log`: ordered list |

#### `renderUnit2`

Definition: `app.js:353-376`.

| JSON data read | Elements written | Plotly/table output |
|---|---|---|
| `R.unit2` through `drawUni`, `drawScatter`, `drawMatrix`, `drawOutliers`, and `drawDecor` | `u2Var`, `u2Kind`, `u2X`, `u2Y`, `u2Matrix`, `u2OutVar`, plus all Unit 2 output ids | `u2Uni`: one active histogram, box plot, or violin plot; `u2Scatter`: `scattergl`; `u2MatrixChart`: correlation heatmap, covariance heatmap, or `splom` pair plot; `u2Out`: two box traces for before/after capping; `u2Pca`: bar plus line PCA chart; `u2Freq` and `u2Decor`: HTML tables |

Supporting functions:

- `drawUni`: `app.js:379-390`.
- `stats`: `app.js:392-398`.
- `drawScatter`: `app.js:400-410`.
- `drawMatrix`: `app.js:412-437`.
- `drawOutliers`: `app.js:439-450`.
- `drawDecor`: `app.js:452-466`.

#### `renderUnit3`

Definition: `app.js:471-506`.

| JSON data read | Elements written | Plotly/table output |
|---|---|---|
| `R.unit3.summary`, `by_category`, `levels`, `monthly`, `by_region`, `dendro` | `u3Summary`, `u3Bar`, `u3Pie`, `u3Line`, `u3Bar2`, `u3Dendro`, `u3Clusters` | `u3Bar`: bar chart, average risk by category; `u3Pie`: pie chart, latest-month risk levels; `u3Line`: two-series monthly line chart; `u3Bar2`: bar chart, disruption rate by region; `u3Dendro`: dendrogram line chart; `u3Summary`: HTML table; `u3Clusters`: HTML cluster summary |

#### `renderUnit4`

Definition: `app.js:529-565`.

| JSON data read | Elements written | Plotly/table output |
|---|---|---|
| `R.unit4.alpha`, `tests`, `root`, `compare` | `u4Intro`, `u4Tests`, `u4RootNote`, `u4Root`, `u4Compare`, and dynamic test elements | Four dynamic box charts for `t1`, `t2`, `a1`, `a2`; two dynamic contingency tables for `c1`, `c2`; `u4Root`: bar chart of root-cause counts; `u4Compare`: grouped bar chart of disrupted versus normal component scores |

#### `renderUnit5`

Definition: `app.js:570-625`.

| JSON data read | Elements written | Plotly/table output |
|---|---|---|
| `R.unit5.simple`, `multiple`, `classification` | `u5FLNote`, `u5Features`, `u5SimpleEq`, `u5SimpleNote`, `u5Simple`, `u5MultiNote`, `u5Coef`, `u5Multi`, `u5ClfNote`, `u5Metrics`, `u5Roc`, `u5CmLog`, `u5CmSvm`, `u5LogCoef` | `u5Simple`: scatter plus fitted line; `u5Multi`: actual-vs-predicted scatter plus perfect-prediction line; `u5Roc`: ROC curves; `u5CmLog` and `u5CmSvm`: confusion heatmaps; `u5LogCoef`: horizontal coefficient bar chart; `u5Coef` and `u5Metrics`: HTML tables |

### A3. Counts of charts and tables

Counts below treat one active chart container as one chart. A selector that swaps histogram/box/violin or correlation/covariance/pair content still occupies one chart container.

| Page/section | Charts | Tables | Notes |
|---|---:|---:|---|
| Overview | 3 | 0 | Map, trend, heatmap |
| Suppliers | 1 | 1 | History chart is dynamic after supplier selection |
| What-if | 0 | 0 | Controls and result HTML only |
| Unit 1 | 2 | 2 | Cleaning log is an ordered list, not a table |
| Unit 2 | 5 | 2 | Active univariate and matrix charts count once each |
| Unit 3 | 5 | 1 | Cluster summary is HTML, not a table |
| Unit 4 | 6 | 2 | Four box charts + root + compare; two chi-square tables |
| Unit 5 | 6 | 2 | Two regression charts, ROC, two confusion matrices, coefficient chart |
| **Total** | **28** | **10** |  |

If counting every selectable chart variant rather than chart containers, Unit 2 has three univariate variants and three matrix variants, but only one of each is rendered at a time.

### A4. Lazy, click-triggered, and immediately-visible output

- The initial browser view is `overview`, because `show(location.hash.slice(1) || "overview")` is called after `/api/results` resolves at `app.js:74-84`.
- Each page renderer is lazy: `show` calls it only on first visit (`app.js:63-70`).
- The Overview map, trend, and heatmap are drawn immediately after the results fetch.
- The Suppliers table is drawn when the Suppliers page is first visited. Supplier detail and `supHist` are drawn after selecting a supplier; the first supplier is selected automatically by `renderSuppliers` at `app.js:157-160`.
- The supplier map also supports clicking a point, which changes to/selects the supplier page through `openSupplier` at `app.js:135-140`.
- What-if controls/results are initialized on first visit; API recalculation occurs after slider input, reset, or supplier changes.
- Unit 1-5 content is not drawn until the corresponding hash/page is first visited.
- Within Unit 2, the univariate chart changes after clicking Histogram/Box plot/Violin plot; the matrix chart changes after clicking Correlation/Covariance/Pair plot.
- Unit 2 outlier output changes after changing the variable selector.
- Supplier filters and search redraw only the supplier table.
- Unit 4 test content is created on first Unit 4 visit; four test charts and two contingency tables are generated then.

### A5. JSON keys sent but never read by `app.js`

#### Overview and top-level results

| Sent JSON location | Key not read |
|---|---|
| `RESULTS.overview` (`server.py:65-82`) | None. `n`, `avg_score`, `high`, `likely`, `alert`, `spend_at_risk`, `trend`, and `heat` are all read. |
| `RESULTS` top-level | None of `month`, `next_month`, `overview`, `suppliers`, or `weights` is unused. |
| Each `RESULTS.suppliers` item (`server.py:54-63`) | `priority` is sent but not read by `app.js`. It is used server-side to sort `latest` before serialization (`server.py:53-55`), but its value is not displayed directly. |

#### Unit 1

`shape_clean` is sent by `analytics.py:126-130` but never read by `app.js`.

All other Unit 1 keys are read by `renderUnit1`.

#### Unit 2

The following are sent but not read:

- `decor.selected` (`analytics.py:194`) — `app.js` uses `decor.candidates` and `decor.dropped` to style chips, not `decor.selected`.
- `decor.target_r` (`analytics.py:195`) — not read.

All other Unit 2 top-level and nested keys are read.

#### Unit 3

No Unit 3 keys are sent and unused. `summary`, `by_category`, `by_region`, `levels`, `monthly`, and `dendro` are all read.

#### Unit 4

No Unit 4 keys are sent and unused. `tests`, `alpha`, `root`, and `compare` are all read.

#### Unit 5

`classification.label` (`analytics.py:401`) is sent but never read. The page hard-codes the label text in `index.html:289-290` instead.

The remaining Unit 5 keys are read, including all classification metrics, confusion matrices, ROC arrays, feature names, training/test counts, base rate, and coefficients.

### A6. Browser-side defects and silent-failure risks

#### Confirmed structural consistency

- Every fixed id written by the render functions exists in `static/index.html`, except the intentional dynamic ids `supHist` and `chart_t1/chart_t2/chart_a1/chart_a2`.
- The dynamic ids are created before `plot` is called.
- The server sends the main keys read by the browser: `overview`, `suppliers`, `weights`, `unit1`-`unit5`, plus `/api/supplier` and `/api/whatif` response keys.

#### Potential or actual issues

1. **Unit pages are not linked in the visible navigation.** The HTML nav has only Overview, Suppliers, and What-if (`index.html:21-26`), although `PAGES` includes Unit 1-5 (`app.js:58-61`). The pages are reachable by manually entering `#unit1`, etc., but ordinary users have no visible navigation path to them.
2. **Supplier-detail fetch errors are not handled.** `selectSupplier` calls `fetch(...).then((r) => r.json())` without checking `r.ok` (`app.js:223-224`). A 404 or non-JSON error can make `res.recs` undefined and throw while constructing the detail HTML.
3. **What-if fetch errors are not handled.** `runWhatif` also parses JSON without checking `r.ok` (`app.js:288-293`). A failed request can cause `r.score`, `r.prob`, or `r.sub` access errors.
4. **No catch exists for render-time errors after the initial fetch.** The initial fetch has a catch (`app.js:76-84`), but errors thrown by a page renderer or later API callback are not routed to the visible loading/error box.
5. **`stats` does not guard zero variance or mismatched/empty arrays.** `stats` at `app.js:392-398` computes `cov / Math.sqrt(va * vb)` without checking `n`, `n - 1`, or zero variance. Selecting the same constant-valued variable or receiving invalid data can produce `NaN`/`Infinity` and an unusable displayed correlation.
6. **Browser correlation/covariance formulas use sample covariance but do not match every pandas detail in edge cases.** The covariance calculation divides by `n - 1`, which is the usual sample covariance, and Pearson `r` is algebraically correct for nonconstant equal-length arrays. It does not handle missing values or zero variance; the server-generated Unit 2 columns are expected to be numeric and nonmissing.
7. **Browser IQR capping is display-only.** `drawOutliers` uses server-provided `lower` and `upper` fences and maps every displayed value with `Math.min/Math.max` (`app.js:441-445`). It does not modify the dataframe or server data. This is consistent with the server comment: Unit 2 only demonstrates capping.
8. **The Unit 2 pair plot is sampled server-side.** `analytics.py:161-163` uses `df.sample(500, random_state=1)`. It is safe for the current dataset size, but would fail if a future dataset had fewer than 500 rows unless `replace=True` or a smaller sample were used.
9. **`structuredClone` is required by `plot`.** `app.js:51` calls `structuredClone(BASE)`. Very old browsers without this API would fail before any chart is drawn.
10. **`label` assumes `R.unit2` exists.** The helper at `app.js:30` is only used after results are loaded and Unit 2 is present, so this is not a current startup issue.

## Part B: Removal impact analysis

### B1. The six hypothesis tests and root-cause count in Unit 4

#### Definitions

All six tests are built inside `analytics.unit4` at `analytics.py:263-348`:

| Test id | Test | Definition lines | Inputs |
|---|---|---:|---|
| `t1` | Welch independent t-test: single-source vs multi-source delay | `analytics.py:266-281` | `single_source`, `delay_days` |
| `t2` | Welch independent t-test: trade restriction vs no restriction delay | `analytics.py:283-298` | `trade_restriction`, `delay_days` |
| `a1` | One-way ANOVA: delay by region | `analytics.py:300-315` | `region`, `delay_days` |
| `a2` | One-way ANOVA: defect rate by product category | `analytics.py:317-332` | `category`, `defect_rate` |
| `c1` | Chi-square: region vs disruption | `analytics.py:334-348` | `region`, `disruption_event` |
| `c2` | Chi-square: single source vs disruption | `analytics.py:334-348` | `single_source`, `disruption_event` |

The shared p-value decision helper is `_decision` at `analytics.py:251-255`. Group packaging is `_groups` at `analytics.py:257-261`.

#### References

- `server.py:98` calls `an.unit4(df)`.
- `server.py:89-99` puts the returned dictionary into `RESULTS["unit4"]`.
- `app.js:529-565` reads `R.unit4`, builds the six test displays, and draws their visualizations.
- `index.html:255-272` contains the Unit 4 containers.
- `style.css:263-296` styles the test cards, verdicts, and contingency tables.

There are no direct references to the individual test ids in `server.py`, `index.html`, or `style.css`; the ids are data-driven in `app.js`.

#### What breaks if the tests are removed

- If individual test records disappear but the existing renderer remains, `u.tests.map(...)` and `u.tests.filter(...)` simply render fewer test cards/charts. However, the page text still describes hypothesis testing generally.
- If `unit4` is removed entirely while `server.py:98` and the Unit 4 renderer remain, server startup fails with an import/call result mismatch or `RESULTS["unit4"]` is absent, and visiting Unit 4 throws.
- If the test renderer is removed but the server output remains, Unit 4 data is computed and transmitted but not displayed.
- `_decision` and `_groups` can be removed only after all corresponding test-generation code is removed.

#### Safest removal order

1. Decide whether the Unit 4 page should be removed or replaced.
2. Remove or replace the Unit 4 renderer and its HTML containers, while preserving unrelated pages.
3. Remove the `an.unit4(df)` entry from `RESULTS` in `server.py`.
4. Remove `unit4`, `_decision`, `_groups`, and the six test blocks from `analytics.py`.
5. Remove Unit 4-specific styling from `style.css` only after confirming no replacement uses `.tests`, `.test`, `.hyp`, `.verdict`, `.decision`, `.meaning`, or `.ct`.
6. Remove any Unit 4 navigation/linking added later.

If only one test is being removed, the safest change is to remove its producer block in `unit4`; the generic browser renderer already supports a shorter `tests` list.

### B2. Unit 4 `compare` data

`compare` is built at `analytics.py:345-349`:

```python
compare = {
    "areas": [a.title() for a in WEIGHTS],
    "disrupted": [float(hit[a].mean()) for a in WEIGHTS],
    "normal": [float(df.loc[df["disruption_event"] == 0, a].mean()) for a in WEIGHTS],
}
```

It is returned at `analytics.py:350-353`, passed through `server.py:98`, and read by the grouped bar chart in `app.js:557-561`. The chart is rendered into `u4Compare`, declared in `index.html:268`.

If `unit4` is removed but this graph is retained, the `compare` calculation must be moved to another producer, for example:

1. a separate `component_comparison(df)` function in `analytics.py`;
2. a separate `RESULTS["component_compare"]` entry in `server.py`; and
3. a small renderer change from `R.unit4.compare` to `R.component_compare`.

Alternatively, keep only the `compare` calculation in a replacement analytics function and preserve the existing frontend shape. Do not remove `WEIGHTS` from `pipeline.py`; it is also used by risk scoring, `server.py`, and the browser.

### B3. Simple and multiple linear regression in Unit 5

`unit5` is one function at `analytics.py:365-405` with three sequential blocks:

1. Simple linear regression at `analytics.py:366-375`, returning `simple`.
2. Multiple linear regression at `analytics.py:377-385`, returning `multiple`.
3. Classification at `analytics.py:387-405`, returning `classification` plus `logreg`.

The return shape is:

```python
return {
    "simple": simple,
    "multiple": multiple,
    "classification": {...},
}, logreg
```

Server usage is:

- `server.py:51`: `u5, model = an.unit5(df)`.
- `server.py:54`: `model.predict_proba(...)` uses the returned logistic pipeline.
- `server.py:99`: `u5` is placed into `RESULTS["unit5"]`.

Frontend usage:

- Simple regression: `app.js:572-581`, output `u5SimpleEq`, `u5SimpleNote`, `u5Simple`.
- Multiple regression: `app.js:583-596`, output `u5MultiNote`, `u5Coef`, `u5Multi`.
- Classification: `app.js:598-625`, output `u5ClfNote`, `u5Metrics`, `u5Roc`, `u5CmLog`, `u5CmSvm`, `u5LogCoef`.
- HTML containers: `index.html:294-326`.

The logistic regression and returned model can stay logically untouched if simple and multiple regression are removed, but `unit5` must still return the same two-item structure:

```python
classification_result, logreg_model = ...
return {"classification": classification_result}, logreg_model
```

Then remove `simple` and `multiple` from the returned dictionary and remove their frontend blocks/HTML containers. The server’s `u5, model = an.unit5(df)` and later `model.predict_proba(...)` can remain unchanged.

If the whole `unit5` function is split instead, update `server.py:51` to call the retained classifier function and preserve the fitted model return.

### B4. PCA and decorrelation in Unit 2

Definitions:

- Candidate list and correlation/decorrelation logic: `analytics.py:166-182`.
- PCA: `analytics.py:184-187`.
- Returned `decor` and `pca`: `analytics.py:190-196`.

References:

- `server.py:96` computes and sends all Unit 2 output.
- `app.js:452-466` reads `decor` and `pca`.
- `index.html:203-219` contains the decorrelation/PCA section.
- `style.css:249` styles `.chip.drop`; related generic chip/list styling is around `style.css:240-250`.

`decor.selected` is **not** used by the browser. The browser builds its displayed selected/dropped chips from `decor.candidates` and `decor.dropped` at `app.js:456-458`.

`decor.dropped` is used for chip styling. `decor.candidates` is used to enumerate chips. `decor.pairs` supplies the table. `decor.target_r` is not used.

PCA fields `ratio`, `cum`, `n90`, and `n` are all used by `drawDecor` at `app.js:459-466`.

If PCA/decorrelation is removed:

1. Remove or replace the Unit 2 HTML panel at `index.html:203-219`.
2. Remove `drawDecor()` and its call from `renderUnit2` (`app.js:376` and `app.js:452-466`).
3. Remove `decor` and `pca` production from `analytics.unit2`.
4. Remove only now-unused CSS.

The rest of Unit 2 (`columns`, `freq`, `outliers`, `corr`, `cov`, `pair`) does not depend on PCA or decorrelation.

### B5. Outlier fences/counts and browser capping

Server definition: `analytics.py:150-160`.

For each numeric column in `NUMERIC`, the server returns:

```text
q1, q3, iqr, lower, upper, count
```

Browser references:

- `drawOutliers` reads `R.unit2.outliers[k]` at `app.js:440`.
- It computes capped display values at `app.js:441`.
- It draws before/after box traces at `app.js:443-447`.
- It writes fence/count statistics to `u2OutStats` at `app.js:448-450`.
- HTML containers are `u2Out` and `u2OutStats` at `index.html:199-200`.

The univariate box and violin plots do **not** depend on the outlier fences or counts. They use the raw `R.unit2.columns[k]` data in `drawUni` (`app.js:379-387`). The outlier section is separate.

If outlier metadata is removed, remove the outlier section and `drawOutliers`; the histogram/box/violin selector can remain.

### B6. SVM in Unit 5

SVM definition:

- Model construction and fitting: `analytics.py:393-395`.
- Metrics call: `analytics.py:397-398`.
- SVM result key: `"SVM (RBF kernel)"` at `analytics.py:400`.

SVM-specific frontend elements:

- The metrics table is generic and automatically includes whichever model names are in `Object.keys(c.results)` (`app.js:598-605`).
- ROC chart is generic and draws one curve per result (`app.js:607-611`).
- The SVM confusion matrix is selected specifically by `names[1]` and drawn into `u5CmSvm` (`app.js:613-618`).
- HTML label/container: `index.html:310-316`.
- The heading explicitly says “logistic regression vs SVM” at `index.html:310`.

SVM metrics are not a separate schema: accuracy, precision, recall, F1, ROC AUC, confusion, FPR, and TPR are produced for both models by `_clf_metrics` at `analytics.py:357-362`.

If SVM is removed:

1. Remove the `SVC` import at `analytics.py:17`.
2. Remove SVM construction/fitting at `analytics.py:393-395`.
3. Return only the logistic result from `analytics.py:397-405`.
4. Change the browser so it does not assume `names[1]` exists (`app.js:613-618`).
5. Remove or rename `u5CmSvm` and update the heading/layout in `index.html:310-316`.
6. The generic metrics and ROC chart can remain for one model, but the code should no longer imply a comparison.

Do not merely delete the SVM result while leaving `names[1]`; that would cause `c.results[n]` access to fail.

### B7. `delay_trend`, `stability_change`, and `credit_change`

All three are defined only in `pipeline.py`:

| Column | Definition |
|---|---|
| `delay_trend` | `pipeline.py:99` |
| `stability_change` | `pipeline.py:104-105` |
| `credit_change` | `pipeline.py:106` |

Search across the project found no other references in `analytics.py`, `server.py`, `app.js`, `index.html`, or `style.css`.

Therefore:

- They are not used by the what-if route.
- They are not in `CLASS_FEATURES` (`analytics.py:34-38`).
- They are not used by the logistic classifier.
- They are not used by risk scoring.
- They are not sent as dedicated frontend values.

They can be removed from `merge_and_engineer` without changing current downstream behavior, provided no external code depends on those dataframe columns.

### B8. Unit 2 frequency tables

Frequency tables are produced in `analytics.py:143-148` under `freq`.

They are rendered by `drawUni` at `app.js:388-390` into the `u2Freq` table declared at `index.html:168`.

They are therefore already rendered, updating whenever the selected univariate variable changes.

## Part C: Data already available for new graphs

| Proposed graph | Already in JSON? | Key | Already drawn? |
|---|---|---|---|
| Average risk score by product category | Yes | `unit3.by_category` | Yes, `u3Bar`, `app.js:482-484`, HTML `index.html:236` |
| Disruption rate by region | Yes | `unit3.by_region` | Yes, `u3Bar2`, `app.js:489-491`, HTML `index.html:241` |
| Supplier counts per risk level in latest month | Yes | `unit3.levels` | Yes, `u3Pie`, `app.js:486-489`, HTML `index.html:237` |
| Monthly trend of delay, disruption rate, and risk | Yes | `unit3.monthly` | Yes, `u3Line`, `app.js:491-497`, HTML `index.html:240` |
| Average component scores for disrupted vs normal rows | Yes | `unit4.compare` | Yes, `u4Compare`, `app.js:557-561`, HTML `index.html:268` |
| Correlation heatmap | Yes | `unit2.corr` | Yes, active `u2MatrixChart`, `app.js:429-435` |
| Covariance heatmap | Yes | `unit2.cov` | Yes, selectable in the same `u2MatrixChart` |
| Country clusters/dendrogram | Yes | `unit3.dendro` | Yes, `u3Dendro` and `u3Clusters`, `app.js:499-506` |
| Histograms | Yes | `unit2.columns` | Yes, default `u2Uni` mode |
| Box plots | Yes | `unit2.columns` for univariate plots; `unit2.outliers` for capping demo | Yes |
| Violin plots | Yes | `unit2.columns` | Yes, selectable in `u2Uni` |
| Scatter plot | Yes | `unit2.columns`, `unit2.labels` | Yes, `u2Scatter` |
| Sampled pair plot | Yes | `unit2.pair`, `unit2.pair_cols` | Yes, selectable in `u2MatrixChart` |
| Summary statistics table | Yes | `unit3.summary` | Yes, `u3Summary`, `app.js:475-478` |
| Group summaries | Yes | `unit3.by_category`, `by_region`, `levels`, `unit3.dendro.clusters` | Yes as charts/cluster HTML; no generic separate “group summary” table |

The requested summary and group data already exists and is already rendered. New graphs would mainly require new layout/visualization choices, not new server calculations.

### C10. Scatter of supplier disruption probability versus risk score

The needed values already exist in `server.py`:

- `latest["risk_score"]` comes from `compute_risk_scores` and is used at `server.py:55`.
- `latest["disruption_prob"]` is created by `model.predict_proba(...)` at `server.py:54`.
- Both are serialized per supplier as `score` and `prob` at `server.py:56-58`.
- `R.suppliers` is available to the browser.

A scatter can therefore use:

```javascript
x: R.suppliers.map((s) => s.score)
y: R.suppliers.map((s) => s.prob)
```

Optional point metadata already available includes supplier name, id, country, region, category, level, and spend.

## Part D: Classification facts

### D1. Logistic training split

The logistic pipeline is trained only on the 75% training split:

- Labeled rows are selected at `analytics.py:388`.
- `train_test_split(..., test_size=0.25, random_state=42, stratify=y)` is at `analytics.py:389`.
- `logreg.fit(Xtr, ytr)` is at `analytics.py:395`.
- The returned `logreg` is not refit on all labeled rows.

The same 75/25 split is used for SVM.

### D2. Classifier features

The 16 classifier features are hard-coded in `CLASS_FEATURES` at `analytics.py:34-38`:

```text
delay_3m_avg
on_time_3m_avg
defect_3m_avg
order_fill_rate
disruptions_last_3m
political_stability
news_sentiment
trade_restriction
extreme_weather_index
natural_disaster
credit_score
debt_ratio
revenue_growth
tier
years_partnership
single_source
```

They are not taken from `NUMERIC`, the decorrelation-selected list, or any other shared feature list.

### D3. Classification outputs rendered vs sent-only

`_clf_metrics` returns at `analytics.py:360-362`:

| Output | Sent? | Rendered? |
|---|---|---|
| Accuracy | Yes | Yes, metrics table |
| Precision | Yes | Yes, metrics table |
| Recall | Yes | Yes, metrics table |
| F1 | Yes | Yes, metrics table |
| ROC AUC | Yes | Yes, metrics table and ROC legend |
| Confusion matrix | Yes | Yes, two heatmaps |
| ROC `fpr`/`tpr` | Yes | Yes, ROC chart |
| Logistic coefficients | Yes, `classification.coef` | Yes, `u5LogCoef` |

Other classification fields:

| Field | Sent? | Rendered? |
|---|---|---|
| `features` | Yes | Yes, feature chips |
| `label` | Yes | No; HTML hard-codes the label text |
| `n_train` | Yes | Yes, explanatory text |
| `n_test` | Yes | Yes, explanatory text |
| `base_rate` | Yes | Yes, explanatory text |

### D4. Random states and split settings

| Operation | Settings | Location |
|---|---|---|
| Unit 2 pair sample | `df.sample(500, random_state=1)` | `analytics.py:162` |
| Unit 5 simple-regression display sample | `df.sample(700, random_state=3)` | `analytics.py:371` |
| Unit 5 multiple regression split | `test_size=0.25`, `random_state=42` | `analytics.py:379` |
| Unit 5 classifier split | `test_size=0.25`, `random_state=42`, `stratify=y` | `analytics.py:389` |
| Logistic regression | no `random_state`; deterministic solver/default behavior for this setup | `analytics.py:392` |
| SVM | `random_state=42`, `probability=True`, `kernel="rbf"`, `C=1.0`, `class_weight="balanced"` | `analytics.py:393-394` |

### D5. `ALPHA` and SVM gamma

- `ALPHA = 0.05` at `analytics.py:30`.
- It is used by `_decision` at `analytics.py:252`.
- SVM `gamma` is not explicitly provided in `SVC(...)` at `analytics.py:393-394`; scikit-learn therefore uses its default `gamma="scale"`.

### D6. Regression target and dataframe mutation

Both regressions target `delay_days`:

- Simple regression: `x, y = df[["political_stability"]], df["delay_days"]` at `analytics.py:368`.
- Multiple regression: `train_test_split(df[mfeat], df["delay_days"], ...)` at `analytics.py:379`.

The predictions are stored only in local variables/results:

- Simple predictions are used to build `simple["line_y"]` at `analytics.py:374`.
- Multiple predictions are stored in `pred` and serialized as `multiple["pred"]` at `analytics.py:381-384`.

No predictions are written back into `df`.

### D7. Finance forward/backward fill after merging

After merging, `pipeline.py` fills quarterly finance values per supplier at `pipeline.py:93-95`:

```python
for col in ["credit_score", "debt_ratio", "revenue_growth"]:
    df[col] = df.groupby("supplier_id")[col].transform(lambda s: s.ffill().bfill())
```

The fill is performed after the source merges and before engineered features and the target are created.

## Part E: Final summary

“Safe to remove now” means removal can be isolated without changing another current producer/consumer, assuming the corresponding unused output is also removed. “Needs a change elsewhere first” means a current caller, renderer, or API shape must be changed before deleting the item.

| Item | Safe to remove now | Needs a change elsewhere first | Reason |
|---|---|---|---|
| `delay_trend` | Yes | No | Defined but has no current references outside `pipeline.py:99`. |
| `stability_change` | Yes | No | Defined but unused elsewhere. |
| `credit_change` | Yes | No | Defined but unused elsewhere. |
| `unit2.decor.selected` | Yes | No | Not read by the browser; `candidates`/`dropped` are used instead. |
| `unit2.decor.target_r` | Yes | No | Not read by the browser. |
| Unit 2 PCA | No | Yes | `app.js:459-466` and `index.html:215-216` consume it. |
| Unit 2 decorrelation | No | Yes | `app.js:452-458` and `index.html:203-213` consume it. |
| Unit 2 `freq` | No | Yes | `drawUni` reads it at `app.js:388-390`. |
| Unit 2 outlier metadata | No | Yes | `drawOutliers` reads it at `app.js:440-450`. |
| One Unit 4 test record | Usually yes | Renderer/text review recommended | The generic renderer supports a shorter `tests` array, but explanatory copy may need updating. |
| All of Unit 4 | No | Yes | `server.py:98`, `RESULTS["unit4"]`, Unit 4 HTML, renderer, and styles depend on it. |
| Unit 4 `compare` | No | Yes | `app.js:557-561` and `index.html:268` consume it. |
| Simple regression | No | Yes | `app.js:572-581` and `index.html:294-300` consume `unit5.simple`. |
| Multiple regression | No | Yes | `app.js:583-596` and `index.html:301-305` consume `unit5.multiple`. |
| SVM | No | Yes | Browser assumes a second model at `app.js:613-618`; HTML explicitly labels the comparison. |
| `classification.label` | Yes | No | Sent but not read; label text is hard-coded in HTML. |
| Unit 5 logistic model | No | Yes | `server.py:51`, `server.py:54`, and `server.py:145` need the returned fitted model. |
| `unit1.shape_clean` | Yes | No | Sent but not read by `app.js`. |

### Risks and dependencies before changing code

1. `server.py` executes the complete analysis at import/startup (`server.py:46-101`), so removing a producer can break application startup before any route is served.
2. `unit5` has a two-part return contract: results dictionary plus fitted logistic model (`server.py:51`). Preserve that contract if the classifier remains.
3. The what-if route uses the returned logistic model and the shared `CLASS_FEATURES` list (`server.py:145`).
4. The frontend is data-driven in several places. Removing a model or test can break assumptions such as `names[1]`, even if the server still starts.
5. Unit pages are lazy-loaded, so some broken code will not appear until the relevant hash is visited.
6. The Unit 4 renderer expects each test record to contain `decision`, `stat`, `p`, `question`, `h0`, `h1`, `meaning`, and either box-test group data or contingency-table data.
7. `WEIGHTS` is shared by risk scoring, server serialization, supplier sub-score display, Unit 4 comparison data, and overview heatmap labels.
8. The Unit 2 browser capping demo is not a data-cleaning operation. Removing it does not change the dataframe or risk scores, but it does remove the explanatory visualization.
9. Removing `delay_trend`, `stability_change`, or `credit_change` is low risk based on current references, but external scripts or notebooks outside this workspace could still depend on those columns.
10. The frontend sends/receives large arrays for Unit 2 and Unit 5. Adding graphs by reusing existing JSON is cheaper than adding duplicate server payloads.
11. `unit2.pair` is a fixed random sample of 500 rows. Any future smaller dataset requires changing that assumption.
12. Browser fetch handlers for supplier and what-if endpoints do not check HTTP status before using the JSON response.
13. The browser's correlation helper has no zero-variance/empty-input guard.
14. The Unit 3 summary and group data are already available and rendered; duplicate calculations would create unnecessary maintenance and inconsistent numbers.
15. The classification model is not refit on all labeled rows after evaluation. Its returned model is the 75%-training-split fit, and that same model is used for latest-month probabilities and what-if predictions.
16. The SVM uses implicit `gamma="scale"` because no gamma is specified.

No code changes were made. Ask before changing anything.
