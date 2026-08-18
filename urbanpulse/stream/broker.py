"""Broker abstraction: in-memory by default, Kafka-compatible when configured.

The rest of the platform only ever talks to the ``Broker`` interface, so the
same producers/consumers run against an in-process queue (offline demo) or a
real Kafka cluster (``KAFKA_BOOTSTRAP_SERVERS`` set + ``kafka-python``
installed) without code changes.
"""

from __future__ import annotations

import logging
import threading
from collections import defaultdict, deque
from dataclasses import dataclass, field

from urbanpulse.settings import Settings
from urbanpulse.settings import settings as default_settings

log = logging.getLogger("urbanpulse.stream")

TOPIC_ZONE_HOUR = "urbanpulse.zone_hour"
TOPIC_ALERTS = "urbanpulse.alerts"
TOPIC_DEAD_LETTER = "urbanpulse.dead_letter"


@dataclass(frozen=True)
class Message:
    topic: str
    key: str
    payload: dict
    offset: int
    metadata: dict = field(default_factory=dict)


class Broker:
    """Minimal publish/subscribe interface shared by all backends."""

    def publish(self, topic: str, key: str, payload: dict) -> Message:
        raise NotImplementedError

    def subscribe(self, topic: str) -> deque[Message]:
        """Return the live queue for a topic (consumers pop from it)."""
        raise NotImplementedError

    def stats(self) -> dict:
        raise NotImplementedError


class InMemoryBroker(Broker):
    """Thread-safe in-process broker; the offline default."""

    def __init__(self) -> None:
        self._topics: dict[str, deque[Message]] = defaultdict(deque)
        self._offsets: dict[str, int] = defaultdict(int)
        self._lock = threading.Lock()

    def publish(self, topic: str, key: str, payload: dict) -> Message:
        with self._lock:
            offset = self._offsets[topic]
            self._offsets[topic] += 1
            msg = Message(topic=topic, key=key, payload=payload, offset=offset)
            self._topics[topic].append(msg)
            return msg

    def subscribe(self, topic: str) -> deque[Message]:
        return self._topics[topic]

    def stats(self) -> dict:
        with self._lock:
            return {t: len(q) for t, q in self._topics.items()}


class KafkaBroker(Broker):  # pragma: no cover - requires external cluster
    """Thin adapter over kafka-python; used only when explicitly configured."""

    def __init__(self, bootstrap_servers: str):
        from kafka import KafkaConsumer, KafkaProducer  # optional dependency

        self._producer = KafkaProducer(
            bootstrap_servers=bootstrap_servers.split(","),
            value_serializer=lambda v: __import__("json").dumps(v).encode("utf-8"),
            key_serializer=lambda k: k.encode("utf-8"),
        )
        self._consumers: dict[str, KafkaConsumer] = {}
        self._bootstrap = bootstrap_servers

    def publish(self, topic: str, key: str, payload: dict) -> Message:
        self._producer.send(topic, key=key, value=payload)
        self._producer.flush()
        return Message(topic=topic, key=key, payload=payload, offset=-1)

    def subscribe(self, topic: str) -> deque[Message]:
        raise NotImplementedError(
            "Kafka consumption is pull-based via poll(); use the consumer directly"
        )

    def stats(self) -> dict:
        return {"backend": "kafka", "bootstrap": self._bootstrap}


def make_broker(settings: Settings = default_settings) -> Broker:
    """Factory: Kafka when configured and available, otherwise in-memory."""
    if settings.kafka_bootstrap_servers:
        try:
            broker = KafkaBroker(settings.kafka_bootstrap_servers)
            log.info("Using Kafka broker at %s", settings.kafka_bootstrap_servers)
            return broker
        except ImportError:
            log.warning("kafka-python not installed; falling back to in-memory broker")
        except Exception as exc:
            log.warning("Kafka unavailable (%s); falling back to in-memory broker", exc)
    return InMemoryBroker()
