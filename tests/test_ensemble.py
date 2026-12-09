"""Tests for fail-closed preflight, deterministic seeds and ReCom ensembles."""

from __future__ import annotations

import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import networkx as nx
import numpy as np
import pytest

from opendelimit.ensemble.core import (
    PreflightError,
    assignment_digest,
    group_pcs,
    preflight,
    seed_assignment,
    unique_assignments,
)
from opendelimit.ensemble.generate import effective_sample_size, generate, read_graph


def grid(columns: int, rows: int, population: int = 100) -> nx.Graph:
    graph = nx.grid_2d_graph(columns, rows)
    graph = nx.relabel_nodes(graph, lambda node: f"{node[0]}-{node[1]}")
    for node in graph:
        graph.nodes[node].update(
            population=population,
            sc_population=1,
            st_population=1,
            district_code="585",
            sub_district_code="05609",
            name=node,
        )
    return graph


def config(ac: int = 3, pc: int = 1) -> dict:
    return {
        "seat_targets": {"ac": ac, "pc": pc},
        "population_tolerance": 0.1,
        "minimum_polsby_popper": 0.2,
        "scope": "toy",
    }


def test_preflight_detects_oversized_whole_unit() -> None:
    graph = grid(2, 1)
    graph.nodes["0-0"]["population"] = 301
    result = preflight(graph, config(ac=2))
    assert not result.feasible
    assert result.report["blockers"] == ["WHOLE_UNIT_EXCEEDS_AC_BAND"]
    assert result.report["oversized_units"][0]["unit_id"] == "0-0"
    with pytest.raises(PreflightError, match="WHOLE_UNIT_EXCEEDS"):
        result.require_feasible()


def test_preflight_reports_isolated_units_without_repair() -> None:
    graph = nx.Graph()
    graph.add_node("island", population=100)
    result = preflight(graph, config(ac=1))
    assert not result.feasible
    assert result.report["isolated_unit_reviews"] == {"island": "UNREVIEWED"}
    assert graph.number_of_edges() == 0


def test_seed_is_deterministic_connected_and_balanced() -> None:
    graph = grid(4, 3)
    cfg = config()
    first = seed_assignment(graph, cfg, seed=42)
    random.seed(999)
    second = seed_assignment(graph, cfg, seed=42)
    assert first == second
    assert set(first.values()) == {0, 1, 2}
    for district in range(3):
        nodes = [n for n in graph if first[n] == district]
        assert nx.is_connected(graph.subgraph(nodes))
        assert len(nodes) == 4


def test_seed_does_not_relax_infeasible_population() -> None:
    graph = grid(2, 1)
    graph.nodes["0-0"]["population"] = 301
    with pytest.raises(PreflightError):
        seed_assignment(graph, config(ac=2))


def test_pc_grouping_enforces_nesting_and_population() -> None:
    graph = grid(3, 2)
    cfg = config(ac=6, pc=2)
    assignment = seed_assignment(graph, cfg)
    ac_to_pc = group_pcs(assignment, graph, cfg)
    assert set(ac_to_pc) == set(range(6))
    assert all(list(ac_to_pc.values()).count(pc) == 3 for pc in range(2))


def test_pc_grouping_supports_uneven_ac_pc_division() -> None:
    # 10 ACs into 3 PCs cannot use equal group sizes (4+3+3). Regression:
    # width = ac // pc assumed exact divisibility, so this always raised
    # "No connected equal-size PC partition" even for feasible inputs.
    graph = grid(5, 2)
    cfg = config(ac=10, pc=3)
    cfg["population_tolerance"] = 0.25  # PC ideal 333: 400 dev 20%, 300 dev 10%
    assignment = {node: i for i, node in enumerate(sorted(graph))}
    ac_to_pc = group_pcs(assignment, graph, cfg)
    assert set(ac_to_pc) == set(range(10))
    sizes = sorted(list(ac_to_pc.values()).count(pc) for pc in range(3))
    assert sizes == [3, 3, 4]


def test_recom_yields_valid_accepted_states() -> None:
    if importlib.util.find_spec("gerrychain") is None:
        pytest.skip("optional ensemble extra is not installed")
    # Run the scientific stack in a child process so matplotlib/scipy memory is
    # released before the large cached SHRUG integration test in the same suite.
    code = """
import networkx as nx
from opendelimit.ensemble.core import recom_ensemble, seed_assignment
graph = nx.grid_2d_graph(4, 3)
graph = nx.relabel_nodes(graph, lambda node: f"{node[0]}-{node[1]}")
for node in graph:
    graph.nodes[node].update(population=100, sc_population=1, st_population=1)
cfg = {"seat_targets": {"ac": 3, "pc": 1}, "population_tolerance": 0.1}
initial = seed_assignment(graph, cfg)
states = list(recom_ensemble(graph, initial, cfg, steps=8, seed=5))
assert len(states) >= 2
assert states[0] == initial
for state in states:
    assert set(state) == set(graph)
    assert set(state.values()) == {0, 1, 2}
"""
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr


def test_deduplication_and_digest_are_order_independent() -> None:
    assert assignment_digest({"b": 1, "a": 0}) == assignment_digest({"a": 0, "b": 1})
    assert len(unique_assignments([{"a": 0}, {"a": 0}, {"a": 1}])) == 2


def test_ess_detects_constant_series_and_independent_noise() -> None:
    assert effective_sample_size(np.ones(20)) == 1.0
    rng = np.random.default_rng(5)
    assert effective_sample_size(rng.normal(size=1000)) > 500


def test_generate_blocks_real_scope_when_output_not_isolated(tmp_path: Path) -> None:
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"research_use_only": True, "licence": "CC-BY-NC-SA-4.0"}))
    graph_path = tmp_path / "graph.json"
    graph_path.write_text("{}")
    with pytest.raises(ValueError, match="processed_shrug_nc"):
        generate(
            graph_path,
            cfg,
            tmp_path,
            plans=1,
            seed=1,
            max_steps=1,
            polygons_path=None,
            require_nc=True,
        )


def test_graph_reader_uses_json_interchange(tmp_path: Path) -> None:
    data = {
        "nodes": [{"id": "a", "population": 10}, {"id": "b", "population": 20}],
        "links": [{"source": "a", "target": "b", "shared_length": 1}],
    }
    path = tmp_path / "graph.json"
    path.write_text(json.dumps(data))
    graph = read_graph(path)
    assert sum(nx.get_node_attributes(graph, "population").values()) == 30
    assert graph.has_edge("a", "b")
