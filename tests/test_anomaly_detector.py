from src.anomaly_detector import detect_anomalies

def test_detect_anomalies_returns_list(single_user_df):
    anomalies = detect_anomalies(single_user_df, use_isolation_forest=False)
    assert isinstance(anomalies, list)

def test_zscore_detects_outlier(anomalous_user_df):
    anomalies = detect_anomalies(anomalous_user_df, use_isolation_forest=False)
    # Should detect the extreme high and low in steps
    steps_anomalies = [a for a in anomalies if a.metric == "steps"]
    assert len(steps_anomalies) >= 2
    
def test_no_anomalies_on_clean_data(increasing_user_df):
    anomalies = detect_anomalies(increasing_user_df, use_isolation_forest=False)
    # increasing trend is smooth, so no Z-score anomalies expected
    assert len(anomalies) == 0

def test_severity_classification(anomalous_user_df):
    anomalies = detect_anomalies(anomalous_user_df, use_isolation_forest=False)
    for a in anomalies:
        assert a.severity in ["high", "medium"]

def test_anomaly_has_percentile_rank(anomalous_user_df):
    anomalies = detect_anomalies(anomalous_user_df, use_isolation_forest=False)
    for a in anomalies:
        assert 0 <= a.percentile_rank <= 100

def test_anomaly_explanation(anomalous_user_df):
    anomalies = detect_anomalies(anomalous_user_df, use_isolation_forest=False)
    for a in anomalies:
        assert a.date in a.explanation

def test_isolation_forest_disabled_with_few_samples(small_user_df):
    anomalies = detect_anomalies(small_user_df, use_isolation_forest=True)
    # Isolation forest requires >= 14 samples, so it shouldn't produce any IF anomalies
    # Z-score also requires >= 3, which is barely met, but no variance anomalies
    assert len(anomalies) == 0
