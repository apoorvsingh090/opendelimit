"""Toy tests for adjacency and contiguity semantics."""

from __future__ import annotations

import geopandas as gpd
import pytest
from shapely.geometry import Polygon, box

from opendelimit.geo.graph import (
    build_graph,
    connected_components,
    valid_polygons,
    validate_assignment_contiguity,
)


def frame(geometries, ids: list[str]) -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame(
        {
            "unit_id": ids,
            "TOT_P": [100] * len(ids),
            "P_SC": [1] * len(ids),
            "P_ST": [1] * len(ids),
            "District": ["585"] * len(ids),
            "sub_district_code_2011": ["5609"] * len(ids),
            "Name": ids,
        },
        geometry=geometries,
        crs="EPSG:32643",
    )


def test_shared_edge_is_rook_adjacent() -> None:
    graph, edges = build_graph(frame([box(0, 0, 1, 1), box(1, 0, 2, 1)], ["a", "b"]))
    assert graph.has_edge("a", "b")
    assert edges.iloc[0]["shared_length"] == pytest.approx(1.0)


def test_point_contact_is_not_rook_but_is_queen() -> None:
    geometries = [box(0, 0, 1, 1), box(1, 1, 2, 2)]
    rook, _ = build_graph(frame(geometries, ["a", "b"]), adjacency="rook")
    queen, _ = build_graph(frame(geometries, ["a", "b"]), adjacency="queen")
    assert not rook.has_edge("a", "b")
    assert queen.has_edge("a", "b")


def test_island_remains_isolated() -> None:
    graph, _ = build_graph(frame([box(0, 0, 1, 1), box(5, 5, 6, 6)], ["a", "b"]))
    assert sorted(map(len, connected_components(graph))) == [1, 1]


def test_disconnected_assignment_is_reported() -> None:
    graph, _ = build_graph(frame([box(0, 0, 1, 1), box(5, 5, 6, 6)], ["a", "b"]))
    assert validate_assignment_contiguity(graph, {"a": 1, "b": 1}) == ["1"]
    assert validate_assignment_contiguity(graph, {"a": 1, "b": 2}) == []


def test_unknown_assignment_unit_fails() -> None:
    graph, _ = build_graph(frame([box(0, 0, 1, 1)], ["a"]))
    with pytest.raises(ValueError, match="unknown unit"):
        validate_assignment_contiguity(graph, {"missing": 1})


def test_invalid_geometry_is_audited_not_silently_dropped() -> None:
    invalid = Polygon([(0, 0), (1, 1), (1, 0), (0, 1), (0, 0)])
    clean, audit = valid_polygons(frame([invalid, box(3, 3, 4, 4)], ["bad", "good"]))
    assert len(clean) == 1
    assert audit["usable"].tolist() == [False, True]


def test_duplicate_graph_nodes_fail() -> None:
    with pytest.raises(ValueError, match="duplicate unit_id"):
        build_graph(frame([box(0, 0, 1, 1), box(2, 2, 3, 3)], ["a", "a"]))


def test_missing_crs_fails() -> None:
    data = frame([box(0, 0, 1, 1)], ["a"]).set_crs(None, allow_override=True)
    with pytest.raises(ValueError, match="projected CRS"):
        build_graph(data)
