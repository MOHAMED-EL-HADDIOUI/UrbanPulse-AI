"""UrbanPulse AI - real-time multimodal urban intelligence platform.

Package layout:

- :mod:`urbanpulse.settings`   - configuration (env + YAML)
- :mod:`urbanpulse.zones`      - zone registry and spatial graph
- :mod:`urbanpulse.data`       - ingestion, lakehouse, quality, synthetic data
- :mod:`urbanpulse.features`   - leakage-safe feature engineering
- :mod:`urbanpulse.ml`         - forecasting, anomaly detection, evaluation
- :mod:`urbanpulse.tracking`   - experiment tracking and model registry
- :mod:`urbanpulse.stream`     - broker abstraction, replayer, stream processor
- :mod:`urbanpulse.decision`   - constrained intervention simulation
- :mod:`urbanpulse.llm`        - retrieval, typed tools, copilot providers
- :mod:`urbanpulse.api`        - FastAPI application (serving + dashboard)
"""

__version__ = "0.1.0"
