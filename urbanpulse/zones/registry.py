"""Zone registry: a curated subset of NYC TLC taxi zones.

The production system would load the official taxi-zone shapefile from the NYC
Open Data portal. For a reproducible offline demo we ship a curated subset of
40 real zones with their approximate centroids (from the TLC zones dataset).
Zone identifiers are stable ``TZ-<location_id>`` strings so a future drop-in of
the full shapefile requires no schema change.

Neighbor graph: zones within ``neighbor_radius_m`` of each other are connected.
The graph is undirected and cached per radius.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np

# (location_id, name, borough, lat, lon, base_trips_per_hour, profile, hub_score)
# profile in {hub, spoke, residential, industrial, airport, quiet}
# Coordinates are approximate centroids of the official TLC taxi zones.
_ZONE_ROWS: list[tuple[int, str, str, float, float, float, str, float]] = [
    (1, "Newark Airport", "EWR", 40.6895, -74.1745, 150, "airport", 0.8),
    (7, "Astoria", "Queens", 40.7685, -73.9230, 220, "residential", 0.5),
    (10, "Baisley Park", "Queens", 40.6760, -73.7700, 90, "residential", 0.3),
    (13, "Battery Park City", "Manhattan", 40.7110, -74.0165, 240, "hub", 0.7),
    (24, "Bloomingdale", "Manhattan", 40.7970, -73.9660, 200, "residential", 0.5),
    (26, "Borough Park", "Brooklyn", 40.6330, -73.9900, 180, "residential", 0.4),
    (33, "Brooklyn Heights", "Brooklyn", 40.6960, -73.9930, 260, "hub", 0.6),
    (35, "Brownsville", "Brooklyn", 40.6620, -73.9090, 80, "quiet", 0.25),
    (37, "Bushwick South", "Brooklyn", 40.6980, -73.9200, 120, "residential", 0.35),
    (41, "Central Harlem North", "Manhattan", 40.8120, -73.9440, 150, "residential", 0.4),
    (43, "Central Park", "Manhattan", 40.7825, -73.9655, 320, "hub", 0.75),
    (48, "Clinton East", "Manhattan", 40.7590, -73.9900, 480, "hub", 0.9),
    (50, "Clinton West", "Manhattan", 40.7600, -73.9980, 460, "hub", 0.9),
    (61, "Crown Heights North", "Brooklyn", 40.6710, -73.9360, 130, "residential", 0.35),
    (68, "East Chelsea", "Manhattan", 40.7465, -74.0015, 520, "hub", 0.95),
    (74, "East Harlem South", "Manhattan", 40.7940, -73.9360, 210, "residential", 0.5),
    (79, "East Village", "Manhattan", 40.7280, -73.9830, 500, "hub", 0.9),
    (87, "Financial District North", "Manhattan", 40.7075, -74.0090, 430, "hub", 0.85),
    (90, "Flatbush", "Brooklyn", 40.6360, -73.9620, 110, "residential", 0.3),
    (95, "Garment District", "Manhattan", 40.7540, -73.9860, 560, "hub", 0.95),
    (100, "Governor's Island", "Manhattan", 40.6890, -74.0180, 10, "quiet", 0.1),
    (107, "Greenwich Village South", "Manhattan", 40.7300, -74.0000, 540, "hub", 0.95),
    (113, "Hamilton Heights", "Manhattan", 40.8230, -73.9480, 120, "residential", 0.35),
    (114, "Hamilton Heights South", "Manhattan", 40.8180, -73.9530, 130, "residential", 0.35),
    (125, "Hudson Sq", "Manhattan", 40.7240, -74.0080, 380, "hub", 0.8),
    (127, "Hunts Point", "Bronx", 40.8090, -73.8860, 60, "industrial", 0.2),
    (137, "Jamaica Center", "Queens", 40.7040, -73.7960, 200, "hub", 0.55),
    (140, "Kensington", "Brooklyn", 40.6420, -73.9780, 90, "residential", 0.3),
    (142, "Kips Bay", "Manhattan", 40.7390, -73.9770, 300, "residential", 0.6),
    (144, "LaGuardia Airport", "Queens", 40.7769, -73.8740, 260, "airport", 0.85),
    (148, "Lenox Hill East", "Manhattan", 40.7640, -73.9620, 420, "hub", 0.85),
    (151, "Lincoln Square East", "Manhattan", 40.7730, -73.9830, 400, "hub", 0.85),
    (152, "Lincoln Square West", "Manhattan", 40.7750, -73.9880, 390, "hub", 0.85),
    (158, "Lower East Side", "Manhattan", 40.7170, -73.9860, 380, "hub", 0.8),
    (161, "Madison", "Manhattan", 40.7520, -73.9770, 500, "hub", 0.9),
    (162, "Manhattan Valley", "Manhattan", 40.7980, -73.9630, 220, "residential", 0.5),
    (163, "Manhattanville", "Manhattan", 40.8170, -73.9560, 100, "residential", 0.3),
    (164, "Marble Hill", "Manhattan", 40.8760, -73.9100, 70, "residential", 0.25),
    (166, "Midtown Center", "Manhattan", 40.7550, -73.9800, 620, "hub", 1.0),
    (170, "Murray Hill", "Manhattan", 40.7480, -73.9760, 440, "hub", 0.85),
    (186, "Penn Station/Madison Sq West", "Manhattan", 40.7500, -73.9930, 580, "hub", 0.95),
    (211, "SoHo", "Manhattan", 40.7230, -74.0020, 460, "hub", 0.9),
    (229, "Times Sq/Theatre District", "Manhattan", 40.7580, -73.9850, 700, "hub", 1.0),
    (230, "TriBeCa/Civic Center", "Manhattan", 40.7170, -74.0060, 400, "hub", 0.8),
    (234, "Union Sq", "Manhattan", 40.7360, -73.9910, 520, "hub", 0.9),
    (236, "Upper East Side North", "Manhattan", 40.7730, -73.9560, 350, "residential", 0.7),
    (237, "Upper East Side South", "Manhattan", 40.7650, -73.9620, 430, "hub", 0.85),
    (239, "Upper West Side South", "Manhattan", 40.7830, -73.9770, 340, "residential", 0.7),
    (243, "Van Cortlandt Village", "Bronx", 40.8850, -73.8940, 60, "residential", 0.2),
    (246, "Washington Heights North", "Manhattan", 40.8580, -73.9350, 110, "residential", 0.3),
    (249, "West Chelsea/Hudson Yards", "Manhattan", 40.7530, -74.0030, 450, "hub", 0.85),
    (255, "Williamsburg (North Side)", "Brooklyn", 40.7180, -73.9570, 320, "hub", 0.7),
    (261, "Woodside", "Queens", 40.7480, -73.9060, 170, "residential", 0.4),
    (262, "World Trade Center", "Manhattan", 40.7100, -74.0130, 350, "hub", 0.8),
    (263, "Yorkville East", "Manhattan", 40.7760, -73.9480, 260, "residential", 0.6),
    (264, "Yorkville West", "Manhattan", 40.7780, -73.9520, 270, "residential", 0.6),
]


@dataclass(frozen=True)
class Zone:
    zone_id: str
    location_id: int
    name: str
    borough: str
    lat: float
    lon: float
    base_trips_per_hour: float
    profile: str
    hub_score: float
    area_square_km: float  # approximate


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in meters."""
    r = 6_371_000.0
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dp, dl = np.radians(lat2 - lat1), np.radians(lon2 - lon1)
    a = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return float(2 * r * np.arcsin(np.sqrt(a)))


@lru_cache(maxsize=1)
def load_zones() -> dict[str, Zone]:
    """Return the zone registry keyed by stable zone_id (``TZ-<location_id>``)."""
    zones: dict[str, Zone] = {}
    for loc_id, name, borough, lat, lon, base, profile, hub in _ZONE_ROWS:
        # rough area heuristic: hubs are small/dense, quiet zones larger
        area = 0.25 if hub >= 0.8 else (0.6 if hub >= 0.5 else 1.5)
        zones[f"TZ-{loc_id:03d}"] = Zone(
            zone_id=f"TZ-{loc_id:03d}",
            location_id=loc_id,
            name=name,
            borough=borough,
            lat=lat,
            lon=lon,
            base_trips_per_hour=base,
            profile=profile,
            hub_score=hub,
            area_square_km=area,
        )
    return zones


def zone_ids() -> list[str]:
    return list(load_zones().keys())


@lru_cache(maxsize=8)
def zone_neighbors(radius_m: float = 1300.0) -> dict[str, list[str]]:
    """Undirected neighbor graph: zones within ``radius_m`` of each other."""
    zones = load_zones()
    ids = list(zones.keys())
    graph: dict[str, list[str]] = {zid: [] for zid in ids}
    for i, a in enumerate(ids):
        za = zones[a]
        for b in ids[i + 1 :]:
            zb = zones[b]
            if haversine_m(za.lat, za.lon, zb.lat, zb.lon) <= radius_m:
                graph[a].append(b)
                graph[b].append(a)
    # every zone must have at least one neighbor (fall back to 3 nearest)
    for zid in ids:
        if not graph[zid]:
            z = zones[zid]
            dists = sorted(
                (haversine_m(z.lat, z.lon, zones[o].lat, zones[o].lon), o) for o in ids if o != zid
            )
            graph[zid] = [o for _, o in dists[:3]]
            for o in graph[zid]:
                if zid not in graph[o]:
                    graph[o].append(zid)
    return graph
