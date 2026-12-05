"""H3 hexagonal geospatial service.

Provides H3 (Uber's Hierarchical Hexagonal Spatial Index) operations for
EcoPulse environmental risk mapping:

- Latitude/longitude -> H3 cell index (configurable resolution)
- H3 cell index -> polygon boundary (GeoJSON-compatible)
- H3 cell centre coordinates
- Neighbouring cells (k-ring)
- Validation of H3 cell indexes and coordinates
- Resolution metadata (edge length, area estimates at each resolution)

Default resolution is 7 (approximately 5.3 km edge length, ~12 km2 area),
suitable for environmental monitoring at city scale.

Important: H3 is a spatial indexing scheme. It does not create measurements
from nothing — cells without source observations are simply absent from
aggregated results.
"""

from __future__ import annotations

try:
    import h3
except ImportError as exc:  # pragma: no cover - installed at runtime
    raise ImportError(
        "The `h3` package is required for geospatial services. Install it with `pip install h3`."
    ) from exc

# Default H3 resolution for EcoPulse. Resolution 7 gives hexagons with an
# edge length of roughly 5.3 km and an area of roughly 12 km2 — appropriate
# for city-scale environmental risk mapping.
DEFAULT_RESOLUTION = 7

# Valid H3 resolution range is 0..15.
MIN_RESOLUTION = 0
MAX_RESOLUTION = 15


def latlng_to_cell(latitude: float, longitude: float, resolution: int = DEFAULT_RESOLUTION) -> str:
    """Convert a latitude/longitude pair to an H3 cell index.

    Args:
        latitude: Latitude in decimal degrees, must be in [-90, 90].
        longitude: Longitude in decimal degrees, must be in [-180, 180].
        resolution: H3 resolution (0-15). Defaults to DEFAULT_RESOLUTION.

    Returns:
        H3 cell index string (e.g. ``871fb4662ffffff``).

    Raises:
        ValueError: If coordinates are out of range or resolution is invalid.
    """
    if not -90.0 <= latitude <= 90.0:
        raise ValueError(f"Latitude {latitude} out of range [-90, 90]")
    if not -180.0 <= longitude <= 180.0:
        raise ValueError(f"Longitude {longitude} out of range [-180, 180]")
    if not isinstance(resolution, int) or not MIN_RESOLUTION <= resolution <= MAX_RESOLUTION:
        raise ValueError(f"Resolution {resolution} out of range [{MIN_RESOLUTION}, {MAX_RESOLUTION}]")

    return h3.latlng_to_cell(latitude, longitude, resolution)


def cell_to_latlng(cell: str) -> tuple[float, float]:
    """Return the centre (latitude, longitude) of an H3 cell.

    Args:
        cell: H3 cell index string.

    Returns:
        Tuple of ``(latitude, longitude)`` in decimal degrees.

    Raises:
        ValueError: If the cell index is invalid.
    """
    if not _is_valid_cell(cell):
        raise ValueError(f"Invalid H3 cell index: {cell!r}")

    return h3.cell_to_latlng(cell)


def cell_to_boundary(cell: str) -> list[list[float]]:
    """Return the polygon boundary of an H3 cell as lat/lng vertex pairs.

    Args:
        cell: H3 cell index string.

    Returns:
        List of ``(latitude, longitude)`` vertex pairs outlining the hexagon.

    Raises:
        ValueError: If the cell index is invalid.
    """
    if not _is_valid_cell(cell):
        raise ValueError(f"Invalid H3 cell index: {cell!r}")

    return h3.cell_to_boundary(cell)


def cell_to_geojson(cell: str) -> dict:
    """Return an H3 cell as a GeoJSON Polygon feature.

    Args:
        cell: H3 cell index string.

    Returns:
        A GeoJSON ``Feature`` with a ``Polygon`` geometry containing the
        closed ``[lng, lat]`` boundary ring plus ``properties`` including
        the H3 index and centre coordinates.

    Raises:
        ValueError: If the cell index is invalid.
    """
    if not _is_valid_cell(cell):
        raise ValueError(f"Invalid H3 cell index: {cell!r}")

    lat, lng = cell_to_latlng(cell)
    boundary = cell_to_boundary(cell)

    # GeoJSON coordinates are closed [longitude, latitude] rings (RFC 7946).
    ring = [[v_lng, v_lat] for v_lat, v_lng in boundary]
    if ring and ring[0] != ring[-1]:
        ring.append(list(ring[0]))
    return {
        "type": "Feature",
        "geometry": {
            "type": "Polygon",
            "coordinates": [ring],
        },
        "properties": {
            "h3_index": cell,
            "centre_lat": lat,
            "centre_lng": lng,
        },
    }


def cells_to_geojson(cells: list[str]) -> dict:
    """Return multiple H3 cells as a GeoJSON FeatureCollection.

    Args:
        cells: List of H3 cell index strings.

    Returns:
        GeoJSON ``FeatureCollection`` of Polygon features.
    """
    features = [cell_to_geojson(cell) for cell in cells]
    return {
        "type": "FeatureCollection",
        "features": features,
    }


def get_neighbours(cell: str, k_ring: int = 1) -> list[str]:
    """Return the neighbouring H3 cells within k-ring distance.

    Args:
        cell: H3 cell index string.
        k_ring: Number of rings out to include (1 = immediate neighbours).

    Returns:
        List of H3 cell index strings (does not include the input cell itself
        unless k_ring == 0).

    Raises:
        ValueError: If the cell index is invalid or k_ring is negative.
    """
    if not _is_valid_cell(cell):
        raise ValueError(f"Invalid H3 cell index: {cell!r}")
    if not isinstance(k_ring, int) or k_ring < 0:
        raise ValueError(f"k_ring must be a non-negative integer, got {k_ring!r}")

    disk = h3.grid_disk(cell, k_ring)
    if k_ring == 0:
        return disk
    return [c for c in disk if c != cell]


def get_resolution(cell: str) -> int:
    """Return the H3 resolution of a cell index.

    Args:
        cell: H3 cell index string.

    Returns:
        Resolution integer (0-15).

    Raises:
        ValueError: If the cell index is invalid.
    """
    if not _is_valid_cell(cell):
        raise ValueError(f"Invalid H3 cell index: {cell!r}")
    return h3.get_resolution(cell)


def validate_cell(cell: str) -> bool:
    """Return True if ``cell`` is a valid H3 cell index, False otherwise."""
    return _is_valid_cell(cell)


def validate_latlng(latitude: float, longitude: float) -> bool:
    """Return True if the coordinates are valid latitude/longitude values."""
    try:
        lat = float(latitude)
        lng = float(longitude)
    except (TypeError, ValueError):
        return False
    return -90.0 <= lat <= 90.0 and -180.0 <= lng <= 180.0


def cell_edge_length_km(resolution: int = DEFAULT_RESOLUTION) -> float:
    """Approximate H3 hexagon edge length in kilometres at a given resolution.

    These are empirical averages; actual edge length varies slightly with
    latitude.
    """
    if not isinstance(resolution, int) or not MIN_RESOLUTION <= resolution <= MAX_RESOLUTION:
        raise ValueError(f"Resolution {resolution} out of range [{MIN_RESOLUTION}, {MAX_RESOLUTION}]")
    return h3.average_hexagon_edge_length(resolution, unit="km")


def cell_area_km2(resolution: int = DEFAULT_RESOLUTION) -> float:
    """Approximate H3 hexagon area in square kilometres at a given resolution."""
    if not isinstance(resolution, int) or not MIN_RESOLUTION <= resolution <= MAX_RESOLUTION:
        raise ValueError(f"Resolution {resolution} out of range [{MIN_RESOLUTION}, {MAX_RESOLUTION}]")
    return h3.average_hexagon_area(resolution, unit="km^2")


def resolution_info(resolution: int = DEFAULT_RESOLUTION) -> dict:
    """Return metadata about an H3 resolution level."""
    return {
        "resolution": resolution,
        "edge_length_km": cell_edge_length_km(resolution),
        "area_km2": cell_area_km2(resolution),
    }


def _is_valid_cell(cell: str) -> bool:
    try:
        return h3.is_valid_index(cell)
    except Exception:
        return False


__all__ = [
    "DEFAULT_RESOLUTION",
    "MAX_RESOLUTION",
    "MIN_RESOLUTION",
    "cell_area_km2",
    "cell_edge_length_km",
    "cell_to_boundary",
    "cell_to_geojson",
    "cell_to_latlng",
    "cells_to_geojson",
    "get_neighbours",
    "get_resolution",
    "latlng_to_cell",
    "resolution_info",
    "validate_cell",
    "validate_latlng",
]
