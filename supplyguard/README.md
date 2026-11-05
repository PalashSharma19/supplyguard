# SupplyGuard: Multi-Source Supply Chain Risk & Disruption Predictor

Python does the data analytics; a hand-built HTML, CSS and JavaScript website shows the results.

## Run it

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
python server.py
```

Then open **http://127.0.0.1:5000** in your browser. Press Ctrl+C in the terminal to stop.
(Opening `index.html` directly will not work: the page needs the Python server for its data.)

## Files

| File                     | What it does                                                                                            |
| ------------------------ | ------------------------------------------------------------------------------------------------------- |
| `data_generator.py`    | Creates the 5 data sources, with deliberate missing values, duplicates, corrupted values and messy text |
| `pipeline.py`          | Cleans, merges and engineers features; rule-based risk score (0–100); recommended actions              |
| `analytics.py`         | One function per syllabus unit (see below)                                                              |
| `server.py`            | Flask web server: runs the analysis and sends results to the page as JSON                               |
| `static/index.html`    | Page structure                                                                                          |
| `static/css/style.css` | Design                                                                                                  |
| `static/js/app.js`     | Fetches results and draws every chart with Plotly.js                                                    |

## Syllabus coverage

| Unit                             | Where in the app      | Techniques                                                                                                                                                                                      |
| -------------------------------- | --------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1 Introduction to data analytics | Cleaning the data     | Quantitative vs qualitative data, missing/corrupted data, cleaning, imputation comparison (mean, median, forward fill, group mean, interpolation)                                               |
| 2 Exploratory data analysis      | Exploring the data    | Histogram, box plot, violin plot, frequency distribution, scatter plot, correlation, covariance, heatmaps, pair plot, IQR outlier detection and capping, decorrelation, variable selection, PCA |
| 3 Descriptive analytics          | Describing the data   | Mean, median, mode, std dev, variance, skewness, kurtosis; bar, pie and line charts; dendrogram (hierarchical clustering)                                                                       |
| 4 Diagnostic analytics           | Testing causes        | Hypothesis testing: two t-tests, two ANOVAs, two chi-square tests; root-cause analysis                                                                                                          |
| 5 Predictive analytics           | Predicting disruption | Features and labels, simple and multiple linear regression, logistic regression, SVM, confusion matrix, ROC curve                                                                               |

## How the risk logic works

Risk score = 30% operational + 25% geopolitical + 20% financial + 15% environmental + 10% structural.
Levels: Low (< 25), Medium (< 45), High (< 65), Critical (65+).
The logistic regression model predicts the chance of a disruption next month; a supplier is on
high alert at 70% or more. Priority = half risk score, half predicted chance.

The data is synthetic, generated from realistic cause-and-effect rules so the patterns are genuine.
Real replacements: World Bank governance indicators, GDELT news sentiment, Open-Meteo weather data, company ERP records.
