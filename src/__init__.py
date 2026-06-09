"""
Chronis — Behavioral Insight Engine

Analyzes daily behavioral data to discover patterns, detect anomalies,
and generate evidence-backed, human-readable insights with confidence scores.
"""

from src.data_loader import load_data, get_user_data, DataValidationError
from src.pattern_detector import detect_patterns, PatternReport, TrendResult
from src.anomaly_detector import detect_anomalies, AnomalyRecord
from src.insight_generator import generate_insights, Insight
from src.confidence_scorer import score_confidence, ConfidenceBreakdown

__all__ = [
    "load_data",
    "get_user_data",
    "DataValidationError",
    "detect_patterns",
    "PatternReport",
    "TrendResult",
    "detect_anomalies",
    "AnomalyRecord",
    "generate_insights",
    "Insight",
    "score_confidence",
    "ConfidenceBreakdown",
]
