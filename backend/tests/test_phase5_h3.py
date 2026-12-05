"""Phase 5 H3 service tests.

Run with: python backend/tests/test_phase5_h3.py
"""

import os
import sys

repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, repo_root)

from backend.app.services.geospatial.h3_service import (
    DEFAULT_RESOLUTION,
    latlng_to_cell,
    cell_to_latlng,
    cell_to_boundary,
    cell_to_geojson,
    cells_to_geojson,
    get_neighbours,
    get_resolution,
    validate_cell,
    validate_latlng,
    cell_edge_length_km,
    cell_area_km2,
    resolution_info,
)

passed = 0
failed = 0


def check(name, cond):
    global passed, failed
    if cond:
        print(f"PASS  {name}")
        passed += 1
    else:
        print(f"FAIL  {name}")
        failed += 1


def test_latlng_to_cell_valid():
    cell = latlng_to_cell(48.8566, 2.3522, 7)
    check("latlng_to_cell returns valid cell string", isinstance(cell, str) and len(cell) > 0)
    check("latlng_to_cell roundtrip valid", validate_cell(cell))


def test_latlng_to_cell_invalid_lat():
    try:
        latlng_to_cell(91, 2.3522, 7)
        check("latlng_to_cell invalid lat raises", False)
    except ValueError:
        check("latlng_to_cell invalid lat raises", True)


def test_latlng_to_cell_invalid_lon():
    try:
        latlng_to_cell(48.8566, 181, 7)
        check("latlng_to_cell invalid lon raises", False)
    except ValueError:
        check("latlng_to_cell invalid lon raises", True)


def test_latlng_to_cell_invalid_resolution():
    try:
        latlng_to_cell(48.8566, 2.3522, 16)
        check("latlng_to_cell invalid resolution raises", False)
    except ValueError:
        check("latlng_to_cell invalid resolution raises", True)


def test_cell_to_latlng():
    cell = latlng_to_cell(48.8566, 2.3522, 7)
    lat, lng = cell_to_latlng(cell)
    check("cell_to_latlng returns tuple", isinstance((lat, lng), tuple))
    check("cell_to_latlng within Paris", abs(lat - 48.8566) < 1 and abs(lng - 2.3522) < 1)


def test_cell_to_boundary():
    cell = latlng_to_cell(48.8566, 2.3522, 7)
    boundary = cell_to_boundary(cell)
    check("cell_to_boundary returns sequence", isinstance(boundary, (list, tuple)))
    check("cell_to_boundary has >= 6 vertices", len(boundary) >= 6)


def test_cell_to_geojson():
    cell = latlng_to_cell(48.8566, 2.3522, 7)
    gj = cell_to_geojson(cell)
    check("cell_to_geojson type is Feature", gj["type"] == "Feature")
    check("cell_to_geojson geometry type Polygon", gj["geometry"]["type"] == "Polygon")
    check("cell_to_geojson has h3_index", "h3_index" in gj["properties"])


def test_cells_to_geojson():
    cell = latlng_to_cell(48.8566, 2.3522, 7)
    gj = cells_to_geojson([cell])
    check("cells_to_geojson type is FeatureCollection", gj["type"] == "FeatureCollection")


def test_get_neighbours():
    cell = latlng_to_cell(48.8566, 2.3522, 7)
    neighbours = get_neighbours(cell, 1)
    check("get_neighbours returns list", isinstance(neighbours, list))
    check("get_neighbours excludes original cell", cell not in neighbours)
    check("get_neighbours has 6 neighbours", len(neighbours) == 6)


def test_get_neighbours_k0():
    cell = latlng_to_cell(48.8566, 2.3522, 7)
    neighbours = get_neighbours(cell, 0)
    check("get_neighbours k0 returns [cell]", neighbours == [cell])


def test_validate_cell():
    check("validate_cell valid cell", validate_cell("871fb4662ffffff"))
    check("validate_cell invalid cell", not validate_cell("not-a-cell"))
    try:
        cell_to_latlng("not-a-cell")
        check("cell_to_latlng invalid raises", False)
    except ValueError:
        check("cell_to_latlng invalid raises", True)


def test_validate_latlng():
    check("validate_latlng valid", validate_latlng(48.8566, 2.3522))
    check("validate_latlng invalid lat", not validate_latlng(95, 2.3522))
    check("validate_latlng invalid lon", not validate_latlng(48.8566, 200))


def test_resolution_info():
    info = resolution_info(7)
    check("resolution_info has resolution", info["resolution"] == 7)
    check("cell_edge_length_km positive", cell_edge_length_km() > 0)
    check("cell_area_km2 positive", cell_area_km2() > 0)


def main():
    test_latlng_to_cell_valid()
    test_latlng_to_cell_invalid_lat()
    test_latlng_to_cell_invalid_lon()
    test_latlng_to_cell_invalid_resolution()
    test_cell_to_latlng()
    test_cell_to_boundary()
    test_cell_to_geojson()
    test_cells_to_geojson()
    test_get_neighbours()
    test_get_neighbours_k0()
    test_validate_cell()
    test_validate_latlng()
    test_resolution_info()
    print(f"\n{passed} passed, {failed} failed out of {passed + failed}")
    return failed == 0


if __name__ == "__main__":
    sys.exit(0 if main() else 1)