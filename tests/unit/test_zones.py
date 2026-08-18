"""Zone registry: count, ID format, neighbor graph, haversine."""

from __future__ import annotations

import math

from urbanpulse.zones.registry import (
    haversine_m,
    load_zones,
    zone_ids,
    zone_neighbors,
)


def test_registry_has_curated_zones():
    zones = load_zones()
    assert len(zones) == 56
    assert len(zone_ids()) == 56


def test_zone_ids_are_stable_prefixed():
    for zid in zone_ids():
        assert zid.startswith("TZ-")
        assert len(zid) == 6
        int(zid.split("-")[1])  # numeric location id


def test_zone_fields_sane():
    for z in load_zones().values():
        assert 40.4 < z.lat < 41.0
        assert -74.4 < z.lon < -73.6
        assert z.base_trips_per_hour > 0
        assert 0 < z.hub_score <= 1.0
        assert z.profile in {"hub", "spoke", "residential", "industrial", "airport", "quiet"}


def test_neighbor_graph_undirected_and_connected():
    graph = zone_neighbors()
    assert set(graph) == set(zone_ids())
    for zid, nbrs in graph.items():
        assert len(nbrs) >= 1, f"{zid} has no neighbors"
        for n in nbrs:
            assert zid in graph[n], f"{zid}->{n} is not symmetric"


def test_haversine_known_distance():
    # JFK-ish (40.6413, -73.7781) to LGA-ish (40.7769, -73.8740): ~16km
    d = haversine_m(40.6413, -73.7781, 40.7769, -73.8740)
    assert 14_000 < d < 18_000


def test_haversine_zero():
    assert haversine_m(40.7, -74.0, 40.7, -74.0) == 0.0


def test_haversine_symmetric():
    a = haversine_m(40.7, -74.0, 40.8, -73.9)
    b = haversine_m(40.8, -73.9, 40.7, -74.0)
    assert math.isclose(a, b, rel_tol=1e-9)
