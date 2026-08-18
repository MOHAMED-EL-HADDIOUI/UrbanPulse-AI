"""Shared API dependencies: lazily constructed singletons for the app."""

from __future__ import annotations

import logging
from functools import lru_cache

from urbanpulse.anomaly.alerts import AlertEngine
from urbanpulse.decision.engine import Constraints, DecisionEngine
from urbanpulse.llm.copilot import Copilot
from urbanpulse.settings import Settings
from urbanpulse.settings import settings as default_settings
from urbanpulse.stream.broker import Broker, make_broker
from urbanpulse.tracking.registry import ModelRegistry

log = logging.getLogger("urbanpulse.api")


@lru_cache
def get_settings() -> Settings:
    return default_settings


@lru_cache
def get_copilot() -> Copilot:
    log.info("Building copilot knowledge index")
    return Copilot(get_settings())


@lru_cache
def get_broker() -> Broker:
    return make_broker(get_settings())


@lru_cache
def get_alert_engine() -> AlertEngine:
    return AlertEngine(get_settings())


@lru_cache
def get_registry() -> ModelRegistry:
    return ModelRegistry(get_settings())


@lru_cache
def get_decision_engine() -> DecisionEngine:
    return DecisionEngine(Constraints())
