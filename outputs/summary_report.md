# Chronis — Behavioral Insight Report

*Generated at: 2026-06-09 21:48:57*

---

## User: U1
*30 days of data analysed*

### Insights

**Insight:** The daily step count remained broadly stable over the 30-day period, with no statistically meaningful linear trend detected (r = -0.190, p = 0.3138).  
**Confidence:** 0.63  
**Evidence:** slope=-56.9976 units/day; r=-0.190; p=0.3138; n=30; mean=7872.00; std=2636.86; CV=0.335; MA_start=8741.54; MA_end=7392.92; method=linear_regression + rolling_mean  
*Type: trend | Category: physical_activity*

**Insight:** The screen time remained broadly stable over the 30-day period, with no statistically meaningful linear trend detected (r = -0.154, p = 0.4172).  
**Confidence:** 0.61  
**Evidence:** slope=-0.0398 units/day; r=-0.154; p=0.4172; n=30; mean=5.92; std=2.28; CV=0.385; MA_start=7.19; MA_end=5.68; method=linear_regression + rolling_mean  
*Type: trend | Category: screen_time*

**Insight:** On 2026-01-06, exercise duration was unusually high at 87.00 (expected ~38.67).  
**Confidence:** 0.51  
**Evidence:** actual=87.00; expected=38.67; percentile=100.0; anomaly_score=-0.0146; method=isolation_forest; severity=medium  
*Type: anomaly | Category: physical_activity*

**Insight:** On 2026-01-07, daily step count was unusually low at 4134.00 (expected ~7872.00).  
**Confidence:** 0.50  
**Evidence:** actual=4134.00; expected=7872.00; percentile=6.7; anomaly_score=-0.0004; method=isolation_forest; severity=medium  
*Type: anomaly | Category: physical_activity*

**Insight:** Screen time is moderately positively correlated with exercise duration (r = 0.426).  
**Confidence:** 0.49  
**Evidence:** pearson_r=0.4262; p=0.018839; n=30; strength=moderate; direction=positive  
*Type: correlation | Category: cross_metric*

### Abstentions (Insufficient Evidence)

- **sleep_hours**: no meaningful trend detected (r=0.068, p=0.721) (confidence: 0.64)
- **deep_work_hours**: no meaningful trend detected (r=-0.090, p=0.636) (confidence: 0.57)
- **exercise_minutes**: no meaningful trend detected (r=-0.055, p=0.774) (confidence: 0.50)

### Anomalies Detected

| Date | Metric | Value | Expected | Severity | Method |
|------|--------|-------|----------|----------|--------|
| 2026-01-06 | exercise_minutes | 87.00 | 38.67 | medium | isolation_forest |
| 2026-01-07 | steps | 4134.00 | 7872.00 | medium | isolation_forest |

### Cross-Metric Correlations

- screen_time_hours ↔ exercise_minutes: r = 0.426 (moderate positive)

### Summary

- Active insights: 5
- Abstained (weak evidence): 3
- Anomalies detected: 2
- High-severity anomalies: 0

---

## User: U2
*30 days of data analysed*

### Insights

**Insight:** The sleep duration remained broadly stable over the 30-day period, with no statistically meaningful linear trend detected (r = -0.170, p = 0.3692).  
**Confidence:** 0.68  
**Evidence:** slope=-0.0176 units/day; r=-0.170; p=0.3692; n=30; mean=7.14; std=0.91; CV=0.128; MA_start=7.48; MA_end=7.08; method=linear_regression + rolling_mean  
*Type: trend | Category: sleep*

**Insight:** The screen time showed an upward trend over the 30-day observation window, noticeably improved by approximately 1.70 units in total (29.6% relative to the mean of 5.75). The 7-day moving average shifted from 4.32 to 6.22. The user's screen time routine is characterised as a weak routine.  
**Confidence:** 0.66  
**Evidence:** slope=+0.0567 units/day; r=0.258; p=0.1691; n=30; mean=5.75; std=1.94; CV=0.337; MA_start=4.32; MA_end=6.22; method=linear_regression + rolling_mean  
*Type: trend | Category: screen_time*

**Insight:** The exercise duration showed an upward trend over the 30-day observation window, slightly improved by approximately 24.17 units in total (50.5% relative to the mean of 47.83). The 7-day moving average shifted from 31.30 to 59.78. The user's exercise duration routine is characterised as a weak routine.  
**Confidence:** 0.60  
**Evidence:** slope=+0.8056 units/day; r=0.266; p=0.1558; n=30; mean=47.83; std=26.69; CV=0.558; MA_start=31.30; MA_end=59.78; method=linear_regression + rolling_mean  
*Type: trend | Category: physical_activity*

**Insight:** On 2026-01-09, screen time was unusually low at 2.80 (expected ~5.75).  
**Confidence:** 0.50  
**Evidence:** actual=2.80; expected=5.75; percentile=10.0; anomaly_score=-0.0020; method=isolation_forest; severity=medium  
*Type: anomaly | Category: screen_time*

**Insight:** On 2026-01-20, sleep duration was unusually low at 5.80 (expected ~7.14).  
**Confidence:** 0.50  
**Evidence:** actual=5.80; expected=7.14; percentile=6.7; anomaly_score=-0.0004; method=isolation_forest; severity=medium  
*Type: anomaly | Category: sleep*

**Insight:** Deep work hours is moderately positively correlated with exercise duration (r = 0.455).  
**Confidence:** 0.51  
**Evidence:** pearson_r=0.4552; p=0.011495; n=30; strength=moderate; direction=positive  
*Type: correlation | Category: cross_metric*

### Abstentions (Insufficient Evidence)

- **steps**: no meaningful trend detected (r=0.092, p=0.630) (confidence: 0.61)
- **deep_work_hours**: no meaningful trend detected (r=0.096, p=0.614) (confidence: 0.55)

### Anomalies Detected

| Date | Metric | Value | Expected | Severity | Method |
|------|--------|-------|----------|----------|--------|
| 2026-01-09 | screen_time_hours | 2.80 | 5.75 | medium | isolation_forest |
| 2026-01-20 | sleep_hours | 5.80 | 7.14 | medium | isolation_forest |

### Cross-Metric Correlations

- deep_work_hours ↔ exercise_minutes: r = 0.455 (moderate positive)

### Summary

- Active insights: 6
- Abstained (weak evidence): 2
- Anomalies detected: 2
- High-severity anomalies: 0

---

## User: U3
*30 days of data analysed*

### Insights

**Insight:** The sleep duration showed an upward trend over the 30-day observation window, noticeably improved by approximately 1.28 units in total (18.4% relative to the mean of 6.94). The 7-day moving average shifted from 6.40 to 7.32. The user's sleep duration routine is characterised as a strong routine.  
**Confidence:** 0.76  
**Evidence:** slope=+0.0425 units/day; r=0.414; p=0.0228; n=30; mean=6.94; std=0.90; CV=0.130; MA_start=6.40; MA_end=7.32; method=linear_regression + rolling_mean  
*Type: trend | Category: sleep*

**Insight:** The deep work hours showed a downward trend over the 30-day observation window, noticeably declined by approximately 2.27 units in total (74.8% relative to the mean of 3.04). The 7-day moving average shifted from 3.15 to 2.57. The user's deep work hours routine is characterised as a weak routine.  
**Confidence:** 0.66  
**Evidence:** slope=-0.0757 units/day; r=-0.409; p=0.0246; n=30; mean=3.04; std=1.63; CV=0.536; MA_start=3.15; MA_end=2.57; method=linear_regression + rolling_mean  
*Type: trend | Category: productivity*

**Insight:** On 2026-01-15, deep work hours was unusually high at 5.60 (expected ~3.04).  
**Confidence:** 0.50  
**Evidence:** actual=5.60; expected=3.04; percentile=98.3; anomaly_score=-0.0030; method=isolation_forest; severity=medium  
*Type: anomaly | Category: productivity*

**Insight:** On 2026-01-22, screen time was unusually low at 2.30 (expected ~5.50).  
**Confidence:** 0.50  
**Evidence:** actual=2.30; expected=5.50; percentile=3.3; anomaly_score=-0.0044; method=isolation_forest; severity=medium  
*Type: anomaly | Category: screen_time*

**Insight:** Screen time is moderately positively correlated with exercise duration (r = 0.360).  
**Confidence:** 0.29  
**Evidence:** pearson_r=0.3603; p=0.050476; n=30; strength=moderate; direction=positive  
*Type: correlation | Category: cross_metric*

**Insight:** Deep work hours declined over the past week. Average deep work hours changed from 3.68 to 2.39 (-35.0%).  
**Confidence:** 0.89  
**Evidence:** first_half_mean=3.68; second_half_mean=2.39; change=-1.29; percent_change=-35.0%; t=2.3232; p=0.027748  
*Type: week_over_week | Category: productivity*

### Abstentions (Insufficient Evidence)

- **steps**: no meaningful trend detected (r=-0.141, p=0.459) (confidence: 0.63)
- **screen_time_hours**: no meaningful trend detected (r=-0.092, p=0.627) (confidence: 0.58)
- **exercise_minutes**: no meaningful trend detected (r=0.056, p=0.768) (confidence: 0.54)

### Anomalies Detected

| Date | Metric | Value | Expected | Severity | Method |
|------|--------|-------|----------|----------|--------|
| 2026-01-15 | deep_work_hours | 5.60 | 3.04 | medium | isolation_forest |
| 2026-01-22 | screen_time_hours | 2.30 | 5.50 | medium | isolation_forest |

### Cross-Metric Correlations

- screen_time_hours ↔ exercise_minutes: r = 0.360 (moderate positive)

### Week-over-Week Changes

- **deep_work_hours**: 3.68 → 2.39 (-35.0%, p = 0.0277)

### Summary

- Active insights: 6
- Abstained (weak evidence): 3
- Anomalies detected: 2
- High-severity anomalies: 0

---

## User: U4
*30 days of data analysed*

### Insights

**Insight:** The daily step count showed an upward trend over the 30-day observation window, noticeably improved by approximately 3267.80 units in total (41.6% relative to the mean of 7852.57). The 7-day moving average shifted from 7838.22 to 8859.24. The user's daily step count routine is characterised as a weak routine.  
**Confidence:** 0.72  
**Evidence:** slope=+108.9266 units/day; r=0.403; p=0.0273; n=30; mean=7852.57; std=2380.64; CV=0.303; MA_start=7838.22; MA_end=8859.24; method=linear_regression + rolling_mean  
*Type: trend | Category: physical_activity*

**Insight:** The deep work hours showed a downward trend over the 30-day observation window, noticeably declined by approximately 1.94 units in total (57.6% relative to the mean of 3.37). The 7-day moving average shifted from 4.35 to 2.84. The user's deep work hours routine is characterised as a weak routine.  
**Confidence:** 0.65  
**Evidence:** slope=-0.0647 units/day; r=-0.350; p=0.0581; n=30; mean=3.37; std=1.63; CV=0.483; MA_start=4.35; MA_end=2.84; method=linear_regression + rolling_mean  
*Type: trend | Category: productivity*

**Insight:** On 2026-01-12, exercise duration was unusually high at 85.00 (expected ~40.00).  
**Confidence:** 0.51  
**Evidence:** actual=85.00; expected=40.00; percentile=100.0; anomaly_score=-0.0105; method=isolation_forest; severity=medium  
*Type: anomaly | Category: physical_activity*

**Insight:** On 2026-01-22, deep work hours was unusually low at 0.70 (expected ~3.37).  
**Confidence:** 0.50  
**Evidence:** actual=0.70; expected=3.37; percentile=5.0; anomaly_score=-0.0001; method=isolation_forest; severity=medium  
*Type: anomaly | Category: productivity*

**Insight:** Sleep duration is strongly positively correlated with exercise duration (r = 0.535).  
**Confidence:** 0.58  
**Evidence:** pearson_r=0.5352; p=0.002309; n=30; strength=strong; direction=positive  
*Type: correlation | Category: cross_metric*

### Abstentions (Insufficient Evidence)

- **sleep_hours**: no meaningful trend detected (r=0.119, p=0.532) (confidence: 0.66)
- **screen_time_hours**: no meaningful trend detected (r=-0.018, p=0.923) (confidence: 0.56)
- **exercise_minutes**: no meaningful trend detected (r=0.007, p=0.971) (confidence: 0.48)

### Anomalies Detected

| Date | Metric | Value | Expected | Severity | Method |
|------|--------|-------|----------|----------|--------|
| 2026-01-12 | exercise_minutes | 85.00 | 40.00 | medium | isolation_forest |
| 2026-01-22 | deep_work_hours | 0.70 | 3.37 | medium | isolation_forest |

### Cross-Metric Correlations

- sleep_hours ↔ exercise_minutes: r = 0.535 (strong positive)

### Summary

- Active insights: 5
- Abstained (weak evidence): 3
- Anomalies detected: 2
- High-severity anomalies: 0

---

## User: U5
*30 days of data analysed*

### Insights

**Insight:** The deep work hours showed an upward trend over the 30-day observation window, noticeably improved by approximately 1.58 units in total (44.6% relative to the mean of 3.55). The 7-day moving average shifted from 2.38 to 3.84. The user's deep work hours routine is characterised as a weak routine.  
**Confidence:** 0.63  
**Evidence:** slope=+0.0527 units/day; r=0.278; p=0.1364; n=30; mean=3.55; std=1.67; CV=0.470; MA_start=2.38; MA_end=3.84; method=linear_regression + rolling_mean  
*Type: trend | Category: productivity*

**Insight:** The exercise duration remained broadly stable over the 30-day period, with no statistically meaningful linear trend detected (r = 0.214, p = 0.2561).  
**Confidence:** 0.61  
**Evidence:** slope=+0.5602 units/day; r=0.214; p=0.2561; n=30; mean=52.13; std=23.04; CV=0.442; MA_start=46.96; MA_end=54.39; method=linear_regression + rolling_mean  
*Type: trend | Category: physical_activity*

**Insight:** On 2026-01-09, exercise duration was unusually low at 7.00 (expected ~52.13).  
**Confidence:** 0.51  
**Evidence:** actual=7.00; expected=52.13; percentile=3.3; anomaly_score=-0.0234; method=isolation_forest; severity=medium  
*Type: anomaly | Category: physical_activity*

**Insight:** On 2026-01-11, screen time was unusually high at 8.60 (expected ~5.73).  
**Confidence:** 0.50  
**Evidence:** actual=8.60; expected=5.73; percentile=93.3; anomaly_score=-0.0021; method=isolation_forest; severity=medium  
*Type: anomaly | Category: screen_time*

**Insight:** Daily step count is moderately negatively correlated with deep work hours (r = -0.352).  
**Confidence:** 0.28  
**Evidence:** pearson_r=-0.3519; p=0.056498; n=30; strength=moderate; direction=negative  
*Type: correlation | Category: cross_metric*

**Insight:** Sleep duration is moderately positively correlated with screen time (r = 0.350).  
**Confidence:** 0.28  
**Evidence:** pearson_r=0.3499; p=0.058061; n=30; strength=moderate; direction=positive  
*Type: correlation | Category: cross_metric*

### Abstentions (Insufficient Evidence)

- **steps**: no meaningful trend detected (r=-0.070, p=0.714) (confidence: 0.60)
- **sleep_hours**: no meaningful trend detected (r=-0.051, p=0.788) (confidence: 0.64)
- **screen_time_hours**: no meaningful trend detected (r=0.044, p=0.817) (confidence: 0.58)

### Anomalies Detected

| Date | Metric | Value | Expected | Severity | Method |
|------|--------|-------|----------|----------|--------|
| 2026-01-09 | exercise_minutes | 7.00 | 52.13 | medium | isolation_forest |
| 2026-01-11 | screen_time_hours | 8.60 | 5.73 | medium | isolation_forest |

### Cross-Metric Correlations

- steps ↔ deep_work_hours: r = -0.352 (moderate negative)
- sleep_hours ↔ screen_time_hours: r = 0.350 (moderate positive)

### Summary

- Active insights: 6
- Abstained (weak evidence): 3
- Anomalies detected: 2
- High-severity anomalies: 0

---
