from pathlib import Path
 
# Paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR      = PROJECT_ROOT / "data"
OUTPUT_DIR    = PROJECT_ROOT / "outputs"
 
DEFAULT_DATA_FILE = DATA_DIR / "Chronis_TaskA_Synthetic_Behavioral_Data_v2-2.csv"

# Dataset contract  – column names we expect in the raw CSV
REQUIRED_COLUMNS = [
    "user_id",
    "date",
    "steps",
    "sleep_hours",
    "screen_time_hours",
    "deep_work_hours",
    "exercise_minutes",
]
 
METRIC_COLUMNS = [
    "steps",
    "sleep_hours",
    "screen_time_hours",
    "deep_work_hours",
    "exercise_minutes",
]
 
# Pattern detection thresholds 
# Minimum days of data required for any trend analysis
MIN_DAYS_FOR_TREND = 7
 
# A regression slope is considered meaningful only when
# |slope| / mean  >=  SLOPE_SIGNIFICANCE_RATIO.
# This makes the threshold relative, so a "1 unit/day" slope means very
# different things for steps (mean ~8000) vs sleep (mean ~7).
SLOPE_SIGNIFICANCE_RATIO = 0.005   # 0.5% change per day relative to mean
 
# Minimum |r| (Pearson correlation of metric vs time) to call a trend
# "strong" enough to report.  Below this → abstain.
MIN_R_FOR_TREND = 0.25
 
# Moving-average window used to smooth daily noise
MOVING_AVG_WINDOW = 7  # days
 
# Coefficient-of-variation threshold for "strong routine" label.
# CV = std / mean.  Low CV → consistent routine.
ROUTINE_STRONG_CV   = 0.15   # CV <= 0.15  → strong routine
ROUTINE_WEAK_CV     = 0.30   # CV >= 0.30  → weak routine
 
# Anomaly detection thresholds 
# Z-score magnitude required to flag a data point as an anomaly
ZSCORE_THRESHOLD = 2.5
 
# Isolation Forest contamination estimate (fraction of expected outliers)
ISO_FOREST_CONTAMINATION = 0.05
 
# Minimum data points required to run Isolation Forest (needs enough
# samples to estimate a meaningful decision boundary)
ISO_FOREST_MIN_SAMPLES = 14
 
# Confidence scoring weights
# Confidence is a weighted average of four sub-scores.
# Weights must sum to 1.0.
CONFIDENCE_WEIGHTS = {
    "trend_strength":    0.35,   # |r| value from linear regression
    "data_completeness": 0.25,   # fraction of expected days present
    "consistency":       0.25,   # 1 - normalised CV (lower variance → higher)
    "sample_size":       0.15,   # log-scaled fraction of available days
}
 
# Confidence below this → abstain rather than emit a weak insight
ABSTENTION_THRESHOLD = 0.40
# Insight generation
# Minimum |slope| in original units to describe a trend as "significant"
INSIGHT_SLOPE_UNIT_THRESHOLD = {
    "steps":              50,    # > 50 steps/day change
    "sleep_hours":        0.02,  # > 0.02 hours/day change
    "screen_time_hours":  0.02,
    "deep_work_hours":    0.02,
    "exercise_minutes":   0.5,   # > 0.5 min/day change
}