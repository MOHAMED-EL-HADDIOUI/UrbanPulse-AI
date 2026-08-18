# Forecasting and Models

UrbanPulse forecasts zone-level trip demand at three horizons: 1 hour (`y_h1`), 3 hours (`y_h3`), and 6 hours (`y_h6`) ahead.

## Features
Features are leakage-safe by construction: lags start at 1 hour, rolling windows end 1 hour before the cutoff, and calendar features are deterministic functions of the timestamp. Families include temporal (lags 1/2/3/24/48/168h, rolling means, ratio vs same-hour-yesterday), spatial (neighborhood previous-hour aggregates from the zone adjacency graph, zone registry attributes), and cross-domain (PM2.5 level/imputation flag/24h rolling mean/6h delta, event counts, data age).

## Baselines
Four explainable baselines anchor every evaluation: persistence (last hour), seasonal naive (same hour yesterday), rolling mean (trailing 24h), and per-zone linear trend. The quantile ensemble must beat the best baseline on MAE to be considered useful.

## Quantile ensemble
The production model predicts the 5th, 50th, and 95th percentiles of future trip volume with XGBoost quantile regression, so every forecast carries a calibrated uncertainty interval. When XGBoost is unavailable the model degrades to ridge regression with empirical residual quantiles - same interface, documented in the run record.

## Evaluation protocol
Splits are strictly chronological, driven by the configured training and validation windows. Metrics: MAE, RMSE, sMAPE, interval coverage (target ~90% for the 5-95 interval), and skill versus the best baseline. No test timestamp ever precedes a training timestamp.

## Registration and drift
Trained models are registered in the model registry (`None -> Staging -> Production -> Archived`) with metrics, params, and lineage. Feature drift between the training reference and recent data is monitored with PSI (Population Stability Index): below 0.10 stable, 0.10-0.25 warning, above 0.25 drift requiring review.
