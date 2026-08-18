"""In-memory broker and broker factory fallback."""

from __future__ import annotations

from urbanpulse.settings import Settings
from urbanpulse.stream.broker import InMemoryBroker, make_broker


def test_publish_assigns_offsets():
    b = InMemoryBroker()
    m0 = b.publish("t", "k1", {"v": 1})
    m1 = b.publish("t", "k2", {"v": 2})
    assert (m0.offset, m1.offset) == (0, 1)
    assert m0.topic == "t" and m0.payload == {"v": 1}


def test_subscribe_returns_live_queue():
    b = InMemoryBroker()
    q = b.subscribe("t")
    b.publish("t", "k", {"v": 1})
    assert len(q) == 1
    assert q.popleft().payload == {"v": 1}


def test_stats_per_topic():
    b = InMemoryBroker()
    b.publish("a", "k", {})
    b.publish("a", "k", {})
    b.publish("b", "k", {})
    assert b.stats() == {"a": 2, "b": 1}


def test_factory_falls_back_to_in_memory(tmp_path):
    # Kafka configured but kafka-python missing (this env) -> graceful fallback
    s = Settings(data_dir=tmp_path / "d", kafka_bootstrap_servers="localhost:9092")
    broker = make_broker(s)
    assert isinstance(broker, InMemoryBroker)


def test_factory_in_memory_by_default(tmp_path):
    s = Settings(data_dir=tmp_path / "d")
    assert isinstance(make_broker(s), InMemoryBroker)
