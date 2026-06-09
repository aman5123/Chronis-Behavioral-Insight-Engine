from src.pattern_detector import detect_patterns

def test_detect_patterns_returns_report(single_user_df):
    report = detect_patterns(single_user_df)
    assert report.user_id == "T1"
    assert report.n_days == 30
    assert "steps" in report.trends

def test_trend_increasing(increasing_user_df):
    report = detect_patterns(increasing_user_df)
    assert report.trends["steps"].trend_label == "increasing"

def test_trend_decreasing(decreasing_user_df):
    report = detect_patterns(decreasing_user_df)
    assert report.trends["sleep_hours"].trend_label == "decreasing"

def test_trend_stable(single_user_df):
    report = detect_patterns(single_user_df)
    # The random normal data should mostly be stable
    assert report.trends["sleep_hours"].trend_label == "stable"

def test_insufficient_data_skips_metric(small_user_df):
    report = detect_patterns(small_user_df)
    assert not report.trends  # Should be empty because n_days < MIN_DAYS_FOR_TREND

def test_correlations_computed(single_user_df):
    report = detect_patterns(single_user_df)
    # Just asserting it computes without errors and returns a list
    assert isinstance(report.correlations, list)

def test_week_over_week_computed(single_user_df):
    report = detect_patterns(single_user_df)
    assert isinstance(report.week_over_week, dict)

def test_week_over_week_significant_change(increasing_user_df):
    report = detect_patterns(increasing_user_df)
    wow = report.week_over_week["steps"]
    assert wow.is_significant
    assert wow.direction == "increased"
