# Chronis — Behavioral Insight Engine

> A statistical analysis pipeline that ingests daily behavioral data, discovers trends
> and anomalies, quantifies cross-metric relationships, and produces evidence-backed
> natural-language insights — each accompanied by a calibrated confidence score and an
> explicit abstention mechanism that refuses to make claims when the evidence is insufficient.

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Components](#components)
  - [Component 1 — Pattern Discovery](#component-1--pattern-discovery)
  - [Component 2 — Anomaly Detection](#component-2--anomaly-detection)
  - [Component 3 — Insight Generation](#component-3--insight-generation)
  - [Component 4 — Evidence Sufficiency (Confidence & Abstention)](#component-4--evidence-sufficiency-confidence--abstention)
- [Quick Start](#quick-start)
- [CLI Options](#cli-options)
- [Output Format](#output-format)
- [Running Tests](#running-tests)
- [Project Structure](#project-structure)
- [Dataset](#dataset)

---

## Overview

Chronis processes longitudinal behavioral data (daily step counts, sleep duration,
screen time, deep work hours, and exercise minutes) for multiple users. It applies
a battery of classical statistical methods — linear regression, rolling means, z-scores,
Isolation Forest, Pearson correlation, and Welch's t-test — to detect behavioral trends,
flag anomalies, uncover cross-metric relationships, and identify week-over-week shifts.
Every finding is translated into a human-readable insight with a multi-factor confidence
score. When evidence is too weak, the system **abstains** rather than risk a false claim.



---

## Architecture

```
┌───────────────────────────────────────────────────────────────────┐
│                        main.py (Orchestrator)                     │
│                                                                   │
│   ┌────────────┐   ┌──────────────┐   ┌──────────────────────┐   │
│   │ Data       │──▶│ Pattern      │──▶│ Insight              │   │
│   │ Loading    │   │ Discovery    │   │ Generation           │   │
│   │            │   │              │   │                      │   │
│   │ • CSV I/O  │   │ • Trends     │   │ • Trend insights     │   │
│   │ • Schema   │   │ • Corr.      │   │ • Anomaly insights   │   │
│   │   valid.   │   │ • WoW        │   │ • Correlation ins.   │   │
│   │ • Type     │   │              │   │ • WoW insights       │   │
│   │   coercion │   └──────────────┘   │                      │   │
│   │ • Quality  │          │           └──────────┬───────────┘   │
│   │   checks   │   ┌──────────────┐              │               │
│   └────────────┘   │ Anomaly      │──────────────┘               │
│                    │ Detection    │                               │
│                    │              │   ┌──────────────────────┐   │
│                    │ • Z-score    │   │ Confidence           │   │
│                    │ • Isolation  │──▶│ Scoring              │   │
│                    │   Forest     │   │                      │   │
│                    └──────────────┘   │ • 4-factor model     │   │
│                                      │ • Abstention logic    │   │
│                                      └──────────────────────┘   │
│                                              │                    │
│                              ┌────────────────┘                   │
│                              ▼                                    │
│                    ┌──────────────────────┐                       │
│                    │ Output               │                       │
│                    │ • insights_report.json│                       │
│                    │ • per_user/*.json     │                       │
│                    │ • summary_report.md   │                       │
│                    └──────────────────────┘                       │
└───────────────────────────────────────────────────────────────────┘
```

**Pipeline flow:**

```
Data Loading → Pattern Discovery → Anomaly Detection → Insight Generation → Output
                                                            ▲
                                                Confidence Scoring
                                                (gate: abstain if < 0.40)
```

---

## Components

### Component 1 — Pattern Discovery

**Module:** `src/pattern_detector.py`

Performs three complementary analyses for each user:

| Analysis | Method | What It Captures |
|----------|--------|------------------|
| **Linear trend** | OLS linear regression + 7-day rolling mean | Slope, direction, and strength of monotonic change over 30 days |
| **Cross-metric correlation** | Pearson correlation (all metric pairs) | Co-movement between behaviors (e.g., more exercise → better sleep) |
| **Week-over-week comparison** | Welch's t-test (first half vs. second half) | Recent behavioral shifts within the observation window |

**Trend detection details:**

- Fits `metric ~ day_index` via `scipy.stats.linregress`, yielding slope, r-value, and p-value.
- Computes a 7-day rolling mean to smooth daily noise and track directional shifts.
- Classifies trends as `increasing`, `decreasing`, or `stable` using two independent gates:
  - Minimum |r| ≥ 0.25 (linear signal strength)
  - Relative slope ≥ 0.5% of the metric mean per day (practical significance)
- Labels routine consistency via coefficient of variation (CV): strong (≤ 0.15), moderate, or weak (≥ 0.30).

**Correlation detection:**

- Computes pairwise Pearson r for all 10 metric pairs per user.
- Reports only moderate (|r| ≥ 0.3) or strong (|r| ≥ 0.5) correlations.

**Week-over-week detection:**

- Splits each user's time series at the midpoint.
- Applies Welch's t-test (does not assume equal variance).
- Flags a change as significant only when p < 0.05 **and** |percent change| > 5%.

---

### Component 2 — Anomaly Detection

**Module:** `src/anomaly_detector.py`

Uses a **dual-method** approach to maximize coverage:

| Method | Type | Catches |
|--------|------|---------|
| **Z-score** | Univariate | Single-metric extremes (\|z\| ≥ 2.5) |
| **Isolation Forest** | Multivariate | Days where the *combination* of all metrics is unusual, even if no single metric is extreme |

**Z-score method:**

- Computes per-metric z-scores against the user's own history.
- Expected value uses a leave-one-out rolling window (±7 days).
- Severity: `high` if |z| ≥ 3.75 (1.5× threshold), else `medium`.
- Includes percentile rank for context.

**Isolation Forest method:**

- Runs only when scikit-learn is available and n ≥ 14.
- Contamination rate: 5% (expects ~1–2 anomalous days per 30-day window).
- Deduplicates against z-score results to avoid double-reporting.
- Reports the top contributing metric per flagged day.

---

### Component 3 — Insight Generation

**Module:** `src/insight_generator.py`

Converts statistical results into four types of natural-language insights:

| Insight Type | Source | Example |
|-------------|--------|---------|
| **Trend** | Linear regression + rolling mean | *"Daily step count showed a downward trend over 30 days, declining by ~2,700 steps total."* |
| **Anomaly** | Z-score / Isolation Forest | *"On 2026-01-09, daily step count was unusually high at 11,600 (expected ~7,800)."* |
| **Correlation** | Pearson correlation | *"Exercise duration is moderately positively correlated with sleep duration (r = 0.42)."* |
| **Week-over-week** | Welch's t-test | *"Screen time declined over the past week. Average changed from 6.2 to 4.8 (−22.6%)."* |

Each insight includes:
- A plain-English statement
- A confidence score (0–1)
- Quantitative evidence string
- Behavioral category (physical_activity, sleep, screen_time, productivity)

---

### Component 4 — Evidence Sufficiency (Confidence & Abstention)

**Module:** `src/confidence_scorer.py`

#### Confidence Model

The confidence score is a weighted average of four sub-scores:

| Sub-score | Weight | Measures | Range |
|-----------|--------|----------|-------|
| `trend_strength` | 0.35 | \|r\| from linear regression | [0, 1] |
| `data_completeness` | 0.25 | Fraction of expected days present | [0, 1] |
| `consistency` | 0.25 | 1 − CV (lower variance → higher score) | [0, 1] |
| `sample_size` | 0.15 | log(n) / log(n_expected), capped at 1.0 | [0, 1] |

#### Abstention Strategy

The system **refuses to emit an insight** when any of three independent conditions hold:

1. **Overall confidence < 0.40** — the weighted score is too low to justify a claim.
2. **Too few observations** — fewer than 7 days of data, regardless of other scores.
3. **No meaningful trend** — the metric is labelled `stable`, |r| < 0.15, and p > 0.10 (statistically and practically insignificant).

Abstained insights are included in the output with `abstained: true` and a human-readable reason, so reviewers can see *what the system chose not to say* and why.

---

## Quick Start

```bash
# 1. Clone the repository
git clone <repository-url>
cd chronis

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the pipeline
python main.py
```

Output files are written to the `outputs/` directory by default.

---

## CLI Options

| Flag | Type | Default | Description |
|------|------|---------|-------------|
| `--data` | Path | `data/Chronis_TaskA_Synthetic_Behavioral_Data_v2-2.csv` | Path to the input CSV file |
| `--output` | Path | `outputs/` | Directory for output files |
| `--verbose`, `-v` | Flag | Off | Enable debug-level logging |

**Examples:**

```bash
# Use default data and output paths
python main.py

# Custom data file
python main.py --data data/custom_dataset.csv

# Custom output directory with verbose logging
python main.py --output results/ --verbose
```

---

## Output Format

The pipeline produces three output files:

| File | Format | Contents |
|------|--------|----------|
| `insights_report.json` | JSON | Full structured report with all users, trends, anomalies, correlations, and insights |
| `per_user/<user_id>.json` | JSON | Individual per-user reports |
| `summary_report.md` | Markdown | Human-readable summary with tables and formatted insights |

### Example Insight (Assessment Format)

```
Insight:   Physical activity declined over the past week.
Confidence: 0.84
Evidence:  Average daily steps decreased from 8,100 to 5,400.
```

### JSON Insight Structure

```json
{
  "user_id": "U1",
  "metric": "steps",
  "insight_type": "trend",
  "insight": "The daily step count showed a downward trend over the 30-day observation window, slightly declined by approximately 1,890.00 units in total (24.0% relative to the mean of 7,878.23).",
  "confidence": 0.7142,
  "evidence": "slope=-63.0000 units/day; r=-0.312; p=0.0930; n=30; mean=7878.23; std=2543.08; CV=0.323; MA_start=8300.14; MA_end=7024.57; method=linear_regression + rolling_mean",
  "category": "physical_activity",
  "abstained": false,
  "confidence_breakdown": {
    "sub_scores": {
      "trend_strength": 0.312,
      "data_completeness": 1.0,
      "consistency": 0.677,
      "sample_size": 1.0
    },
    "weights": {
      "trend_strength": 0.35,
      "data_completeness": 0.25,
      "consistency": 0.25,
      "sample_size": 0.15
    }
  }
}
```

### Example Abstention

```json
{
  "user_id": "U2",
  "metric": "sleep_hours",
  "insight_type": "trend",
  "insight": "",
  "confidence": 0.3812,
  "abstained": true,
  "abstain_reason": "overall confidence 0.381 is below abstention threshold 0.4; no meaningful trend detected (r=0.045, p=0.812)"
}
```

---

## Running Tests

```bash
# Run all tests with verbose output
pytest tests/ -v

# Run with coverage report
pytest tests/ -v --cov=src --cov-report=term-missing
```

---

## Project Structure

```
chronis/
├── main.py                          # CLI entry point & pipeline orchestrator
├── requirements.txt                 # Python dependencies
├── README.md                        # This file
├── decisions.md                     # Methodology & design rationale
│
├── src/
│   ├── __init__.py
│   ├── config.py                    # All thresholds, weights, and paths
│   ├── data_loader.py               # CSV loading, schema validation, type coercion
│   ├── pattern_detector.py          # Trend, correlation, and week-over-week analysis
│   ├── anomaly_detector.py          # Z-score and Isolation Forest anomaly detection
│   ├── insight_generator.py         # Natural-language insight composition
│   └── confidence_scorer.py         # 4-factor confidence model + abstention logic
│
├── data/
│   └── Chronis_TaskA_Synthetic_     # Synthetic behavioral dataset
│       Behavioral_Data_v2-2.csv     #   (5 users × 30 days × 5 metrics)
│
├── outputs/                         # Generated reports (created at runtime)
│   ├── insights_report.json
│   ├── summary_report.md
│   └── per_user/
│       ├── U1.json
│       ├── U2.json
│       └── ...
│
└── tests/
    └── __init__.py
```

---

## Dataset

The included synthetic dataset (`data/Chronis_TaskA_Synthetic_Behavioral_Data_v2-2.csv`) contains:

| Property | Value |
|----------|-------|
| **Users** | 5 (U1–U5) |
| **Duration** | 30 days (2026-01-01 to 2026-01-30) |
| **Total rows** | 150 (5 users × 30 days) |
| **Metrics** | `steps`, `sleep_hours`, `screen_time_hours`, `deep_work_hours`, `exercise_minutes` |

Each row represents one day of behavioral observations for one user. The data is fully synthetic and designed to contain a mix of stable patterns, trends, anomalies, and cross-metric correlations to exercise all pipeline components.

---

*Chronis — because understanding behavior requires understanding time.*
