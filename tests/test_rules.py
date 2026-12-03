"""Hand-built toy states for pure rules and nested-plan validation."""

from __future__ import annotations

import geopandas as gpd
import networkx as nx
import pytest
from shapely.geometry import box

from opendelimit.rules import validate_nested_plan, validate_plan
from opendelimit.rules.metrics import (
    compactness_metrics,
    polsby_popper,
    reock,
)


def toy_graph(populations=(100, 100, 100, 100)) -> nx.Graph:
    graph = nx.Graph()
    for node, population in zip("abcd", populations, strict=True):
        graph.add_node(
            node,
            population=population,
            sc_population=10,
            st_population=5,
            district_code="585",
            sub_district_code="5609",
        )
    graph.add_edges_from([("a", "b"), ("a", "c"), ("b", "d"), ("c", "d")])
    return graph


def toy_polygons() -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame(
        {"unit_id": list("abcd")},
        geometry=[box(0, 0, 1, 1), box(1, 0, 2, 1), box(0, 1, 1, 2), box(1, 1, 2, 2)],
        crs="EPSG:32643",
    )


def config(ac: int = 2, pc: int = 1) -> dict:
    return {
        "seat_targets": {"ac": ac, "pc": pc},
        "population_tolerance": 0.10,
        "min_polsby_popper": 0.20,
        "scope": "toy",
    }


def balanced() -> dict[str, int]:
    return {"a": 0, "b": 0, "c": 1, "d": 1}


def codes(result) -> set[str]:
    return {violation.code for violation in result.violations}


def test_balanced_connected_toy_plan_passes() -> None:
    result = validate_plan(toy_graph(), balanced(), config(), polygons=toy_polygons())
    assert result.valid
    assert result.report["max_absolute_population_deviation"] == pytest.approx(0.0)
    assert result.to_dict()["legal_certification"] == "NOT_PROVIDED"


def test_population_deviation_is_flagged() -> None:
    result = validate_plan(toy_graph((100, 100, 100, 400)), balanced(), config())
    assert not result.valid
    assert "POPULATION_DEVIATION" in codes(result)


def test_checkerboard_plan_is_disconnected() -> None:
    result = validate_plan(toy_graph(), {"a": 0, "b": 1, "c": 1, "d": 0}, config())
    assert not result.valid
    assert "DISCONNECTED_ACS" in codes(result)


def test_missing_and_unknown_units_are_flagged() -> None:
    result = validate_plan(toy_graph(), {"a": 0, "b": 0, "c": 1, "x": 1}, config())
    assert {"MISSING_UNITS", "UNKNOWN_UNITS"} <= codes(result)


def test_seat_count_and_labels_are_checked() -> None:
    result = validate_plan(toy_graph(), {"a": 4, "b": 4, "c": 8, "d": 8}, config())
    assert {"SEAT_LABELS"} <= codes(result)


def test_nested_plan_passes_with_whole_acs() -> None:
    result = validate_nested_plan(
        toy_graph(), balanced(), {0: 0, 1: 0}, config(ac=2, pc=1), polygons=toy_polygons()
    )
    assert result.valid
    assert result.report["nested_pc_report"][0]["population"] == 400


def test_nesting_pc_contiguity_is_checked() -> None:
    graph = nx.Graph()
    for node in "abcdefgh":
        graph.add_node(
            node,
            population=100,
            sc_population=10,
            st_population=5,
            district_code="585",
            sub_district_code="5609",
        )
    graph.add_edges_from([("a", "b"), ("c", "d"), ("e", "f"), ("g", "h"), ("b", "c")])
    assignment = {"a": 0, "b": 0, "c": 1, "d": 1, "e": 2, "f": 2, "g": 3, "h": 3}
    result = validate_nested_plan(graph, assignment, {0: 0, 1: 0, 2: 1, 3: 1}, config(ac=4, pc=2))
    assert "DISCONNECTED_PC" in codes(result)


def test_integral_multiple_fails_closed() -> None:
    result = validate_nested_plan(toy_graph(), balanced(), {0: 0, 1: 0}, config(ac=2, pc=3))
    assert not result.valid
    assert "INTEGRAL_MULTIPLE" in codes(result)


def test_admin_splits_and_sc_st_are_reported() -> None:
    result = validate_plan(toy_graph(), balanced(), config())
    assert result.report["split_sub_district_code_count"] == 1
    assert result.report["sc_st_population_report"][0]["sc_share"] == pytest.approx(0.1)
    assert "UNRESOLVED" in result.report["sc_st_legal_status"]


def test_compactness_known_square_values() -> None:
    metrics = compactness_metrics(box(0, 0, 1, 1))
    assert metrics["polsby_popper"] == pytest.approx(3.141592653589793 / 4)
    assert metrics["convex_hull_ratio"] == pytest.approx(1.0)
    assert 0 < reock(box(0, 0, 1, 1)) < 1


def test_invalid_compactness_geometry_fails_honestly() -> None:
    with pytest.raises(ValueError, match="valid non-empty Polygon"):
        polsby_popper(box(0, 0, 0, 0))
