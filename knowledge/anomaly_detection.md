# Anomaly Detection and Alerts

UrbanPulse runs layered anomaly detection over zone-hour data and turns detections into actionable alerts.

## Detection layers
1. **Statistical layer** - a robust z-score comparing the observed trip volume to its seasonal expectation (same hour yesterday, falling back to the trailing 24-hour mean), scaled by a per-zone residual standard deviation fitted on training data. It produces explainable reasons such as "trip volume spike: observed 812 vs expected 240 (z=4.3)".
2. **Isolation Forest layer** - an unsupervised multivariate outlier score over the numeric feature vector. It catches unusual combinations (for example low trips while PM2.5 is high) that a univariate test would miss.

The two layers are blended into a single calibrated score in [0, 1].

## Alerts
A zone-hour becomes an alert when its score meets or exceeds the configured alert threshold (default 0.80). Consecutive hours in the same zone merge into one alert event with a peak score and a severity tier: critical (>= 0.9), high (>= 0.8), medium (>= 0.6), low otherwise. Alerts are deduplicated by id and appended to a JSONL store that the API and dashboard subscribe to.

## Evaluation against ground truth
In synthetic mode the platform injects labeled anomalies (mobility spikes, citywide pollution episodes, service bursts). The alert engine scores itself against these labels, reporting precision and recall so detection quality is measurable, not just asserted.

## Streaming evaluation
The same detector is served in the streaming path: the idempotent processor consumes zone-hour events, enriches them with recent history, scores them, and publishes alerts to the alert topic. Dead-letter capture handles malformed events without blocking the stream.
