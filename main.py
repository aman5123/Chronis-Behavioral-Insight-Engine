#!/usr/bin/env python3
"""
Chronis — Behavioral Insight Engine
====================================
Single-command entry point for the full analysis pipeline.

Usage:
    python main.py
    python main.py --data path/to/data.csv
    python main.py --output path/to/output_dir
    python main.py --data data/custom.csv --output results/
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import datetime
from pathlib import Path

# Ensure project root is on the import path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import DEFAULT_DATA_FILE, OUTPUT_DIR, METRIC_COLUMNS
from src.data_loader import load_data, get_user_data
from src.pattern_detector import detect_patterns
from src.anomaly_detector import detect_anomalies
from src.insight_generator import generate_insights


# ---------------------------------------------------------------------------
# Logging setup
# ---------------------------------------------------------------------------

def _setup_logging(verbose: bool = False) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )


# ---------------------------------------------------------------------------
# Pipeline orchestration
# ---------------------------------------------------------------------------

def run_pipeline(data_path: Path, output_dir: Path) -> dict:
    """Execute the full Chronis pipeline and return structured results.

    Steps:
      1. Load and validate data
      2. For each user:
         a. Detect behavioral patterns (trends, correlations, week-over-week)
         b. Detect anomalies (z-score + Isolation Forest)
         c. Generate evidence-backed insights with confidence scores
      3. Write all results to output directory
    """
    logger = logging.getLogger("chronis.pipeline")

    # ── Step 1: Load data ──
    logger.info("=" * 60)
    logger.info("CHRONIS — Behavioral Insight Engine")
    logger.info("=" * 60)
    df = load_data(data_path)
    user_ids = sorted(df["user_id"].unique())
    logger.info("Processing %d users: %s", len(user_ids), user_ids)

    # ── Step 2: Per-user analysis ──
    all_results = {}

    for uid in user_ids:
        logger.info("-" * 40)
        logger.info("User: %s", uid)
        logger.info("-" * 40)

        user_df = get_user_data(df, uid)

        # 2a. Pattern discovery
        pattern_report = detect_patterns(user_df)

        # 2b. Anomaly detection
        anomaly_records = detect_anomalies(user_df)

        # 2c. Insight generation (integrates patterns + anomalies)
        insights = generate_insights(pattern_report, anomalies=anomaly_records)

        # Package results
        all_results[uid] = {
            "user_id": uid,
            "n_days": pattern_report.n_days,
            "trends": {
                m: {
                    "trend_label": t.trend_label,
                    "routine_label": t.routine_label,
                    "slope_per_day": round(t.slope_per_day, 6),
                    "r_value": round(t.r_value, 4),
                    "p_value": round(t.p_value, 6),
                    "mean": round(t.mean, 2),
                    "std": round(t.std, 2),
                    "cv": round(t.cv, 4),
                    "moving_avg_start": round(t.moving_avg_start, 2),
                    "moving_avg_end": round(t.moving_avg_end, 2),
                    "explanation": t.explanation,
                }
                for m, t in pattern_report.trends.items()
            },
            "correlations": [c.to_dict() for c in pattern_report.correlations],
            "week_over_week": {
                m: w.to_dict()
                for m, w in pattern_report.week_over_week.items()
            },
            "anomalies": [a.to_dict() for a in anomaly_records],
            "insights": [i.to_dict() for i in insights],
            "summary": {
                "total_insights": len([i for i in insights if not i.abstained]),
                "abstained_insights": len([i for i in insights if i.abstained]),
                "total_anomalies": len(anomaly_records),
                "high_severity_anomalies": len(
                    [a for a in anomaly_records if a.severity == "high"]
                ),
            },
        }

    # ── Step 3: Write output ──
    output_dir.mkdir(parents=True, exist_ok=True)

    full_report = {
        "generated_at": datetime.now().isoformat(),
        "data_source": str(data_path),
        "n_users": len(user_ids),
        "users": all_results,
    }

    # Full JSON report
    report_path = output_dir / "insights_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(full_report, f, indent=2, ensure_ascii=False)
    logger.info("Full report written to %s", report_path)

    # Per-user JSON files
    per_user_dir = output_dir / "per_user"
    per_user_dir.mkdir(exist_ok=True)
    for uid, data in all_results.items():
        user_path = per_user_dir / f"{uid}.json"
        with open(user_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    logger.info("Per-user reports written to %s", per_user_dir)

    # Human-readable summary report (Markdown)
    summary_path = output_dir / "summary_report.md"
    _write_summary_report(summary_path, all_results)
    logger.info("Summary report written to %s", summary_path)

    logger.info("=" * 60)
    logger.info("Pipeline complete. %d users processed.", len(user_ids))
    logger.info("=" * 60)

    return full_report


# ---------------------------------------------------------------------------
# Summary report writer
# ---------------------------------------------------------------------------

def _write_summary_report(path: Path, all_results: dict) -> None:
    """Generate a human-readable Markdown summary report."""
    lines = [
        "# Chronis — Behavioral Insight Report",
        "",
        f"*Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*",
        "",
        "---",
        "",
    ]

    for uid, data in all_results.items():
        lines.append(f"## User: {uid}")
        lines.append(f"*{data['n_days']} days of data analysed*")
        lines.append("")

        # --- Active insights (non-abstained) ---
        active_insights = [i for i in data["insights"] if not i["abstained"]]
        abstained = [i for i in data["insights"] if i["abstained"]]

        if active_insights:
            lines.append("### Insights")
            lines.append("")
            for ins in active_insights:
                lines.append(f"**Insight:** {ins['insight']}  ")
                lines.append(f"**Confidence:** {ins['confidence']:.2f}  ")
                lines.append(f"**Evidence:** {ins['evidence']}  ")
                lines.append(f"*Type: {ins['insight_type']} | Category: {ins['category']}*")
                lines.append("")

        # --- Abstentions ---
        if abstained:
            lines.append("### Abstentions (Insufficient Evidence)")
            lines.append("")
            for ins in abstained:
                lines.append(
                    f"- **{ins['metric']}**: {ins['abstain_reason']} "
                    f"(confidence: {ins['confidence']:.2f})"
                )
            lines.append("")

        # --- Anomalies ---
        anomalies = data["anomalies"]
        if anomalies:
            lines.append("### Anomalies Detected")
            lines.append("")
            lines.append("| Date | Metric | Value | Expected | Severity | Method |")
            lines.append("|------|--------|-------|----------|----------|--------|")
            for a in anomalies:
                lines.append(
                    f"| {a['date']} | {a['metric']} | {a['actual_value']:.2f} "
                    f"| {a['expected_value']:.2f} | {a['severity']} "
                    f"| {a['detection_method']} |"
                )
            lines.append("")

        # --- Correlations ---
        correlations = data["correlations"]
        if correlations:
            lines.append("### Cross-Metric Correlations")
            lines.append("")
            for c in correlations:
                lines.append(
                    f"- {c['metric_a']} ↔ {c['metric_b']}: "
                    f"r = {c['pearson_r']:.3f} ({c['strength']} {c['direction']})"
                )
            lines.append("")

        # --- Week-over-Week ---
        wow_items = data["week_over_week"]
        sig_wow = {k: v for k, v in wow_items.items() if v["is_significant"]}
        if sig_wow:
            lines.append("### Week-over-Week Changes")
            lines.append("")
            for metric, w in sig_wow.items():
                lines.append(
                    f"- **{metric}**: {w['first_half_mean']:.2f} → "
                    f"{w['second_half_mean']:.2f} "
                    f"({w['percent_change']:+.1f}%, p = {w['p_value']:.4f})"
                )
            lines.append("")

        # --- Summary stats ---
        s = data["summary"]
        lines.append("### Summary")
        lines.append("")
        lines.append(f"- Active insights: {s['total_insights']}")
        lines.append(f"- Abstained (weak evidence): {s['abstained_insights']}")
        lines.append(f"- Anomalies detected: {s['total_anomalies']}")
        lines.append(f"- High-severity anomalies: {s['high_severity_anomalies']}")
        lines.append("")
        lines.append("---")
        lines.append("")

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Chronis — Behavioral Insight Engine",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python main.py\n"
            "  python main.py --data data/custom.csv\n"
            "  python main.py --output results/ --verbose\n"
        ),
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=DEFAULT_DATA_FILE,
        help=f"Path to the input CSV file (default: {DEFAULT_DATA_FILE})",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=OUTPUT_DIR,
        help=f"Directory for output files (default: {OUTPUT_DIR})",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable debug-level logging",
    )

    args = parser.parse_args()
    _setup_logging(verbose=args.verbose)

    try:
        run_pipeline(data_path=args.data, output_dir=args.output)
    except Exception as exc:
        logging.getLogger("chronis").error("Pipeline failed: %s", exc, exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
