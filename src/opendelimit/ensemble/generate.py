"""Generate a reproducible, deduplicated nested constituency ensemble."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

import geopandas as gpd
import networkx as nx
import numpy as np
import pandas as pd

from opendelimit.rules.core import validate_nested_plan

from .core import (
    SeedError,
    assignment_digest,
    group_pcs,
    preflight,
    recom_ensemble,
    seed_assignment,
    unique_assignments,
)


def read_graph(path: Path) -> nx.Graph:
    """Read the JSON graph interchange emitted by the ingest pipeline."""
    data = json.loads(path.read_text())
    graph = nx.Graph()
    for node in data["nodes"]:
        graph.add_node(str(node["id"]), **{k: v for k, v in node.items() if k != "id"})
    for edge in data["links"]:
        graph.add_edge(
            str(edge["source"]),
            str(edge["target"]),
            **{k: v for k, v in edge.items() if k not in {"source", "target"}},
        )
    return graph


def _metrics(graph: nx.Graph, assignment: dict[str, int]) -> dict[str, float]:
    ideal = sum(int(graph.nodes[n]["population"]) for n in graph) / len(set(assignment.values()))
    populations = Counter()
    for node, district in assignment.items():
        populations[district] += int(graph.nodes[node]["population"])
    deviations = [populations[d] / ideal - 1 for d in sorted(populations)]
    cut_edges = sum(assignment[a] != assignment[b] for a, b in graph.edges)
    mean_population = np.mean(deviations)
    return {
        "max_absolute_population_deviation": float(np.max(np.abs(deviations))),
        "mean_absolute_population_deviation": float(np.mean(np.abs(deviations))),
        "population_deviation_variance": float(np.var(deviations)),
        "signed_mean_population_deviation": float(mean_population),
        "cut_edges": float(cut_edges),
    }


def effective_sample_size(values: np.ndarray) -> float:
    """Initial-positive-sequence ESS estimate with an honest small-sample caveat."""
    if len(values) < 4:
        return float(len(values))
    x = np.asarray(values, dtype=float)
    x = x - np.mean(x)
    variance = float(np.dot(x, x) / len(x))
    if variance == 0:
        return 1.0
    autocorrelation = []
    for lag in range(1, len(x)):
        rho = float(np.dot(x[:-lag], x[lag:]) / (len(x) - lag) / variance)
        autocorrelation.append(rho)
    # Geyer initial positive paired sequence (diagnostic approximation).
    paired = []
    for i in range(0, len(autocorrelation) - 1, 2):
        value = autocorrelation[i] + autocorrelation[i + 1]
        if value <= 0:
            break
        paired.append(value)
    tau = 1 + 2 * sum(paired)
    return float(min(len(x), max(1.0, len(x) / tau)))


def _quantiles(values: list[float]) -> dict[str, float]:
    return {
        "min": float(min(values)),
        "p05": float(np.quantile(values, 0.05)),
        "median": float(np.median(values)),
        "mean": float(np.mean(values)),
        "p95": float(np.quantile(values, 0.95)),
        "max": float(max(values)),
    }


def generate(
    graph_path: Path,
    config_path: Path,
    output_dir: Path,
    *,
    plans: int,
    seed: int,
    max_steps: int,
    polygons_path: Path | None,
    require_nc: bool,
) -> dict[str, Any]:
    """Generate and validate plans; writes only into a declared research directory."""
    config = json.loads(config_path.read_text())
    output_dir = output_dir.resolve()
    if config.get("research_use_only") and "processed_shrug_nc" not in str(output_dir):
        raise ValueError("Non-commercial research outputs must stay in processed_shrug_nc")
    if require_nc is not True:
        raise ValueError("SHRUG-derived ensembles require explicit non-commercial acceptance")
    graph = read_graph(graph_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    preflight_report = preflight(graph, config).report
    (output_dir / "preflight.json").write_text(json.dumps(preflight_report, indent=2) + "\n")
    preflight(graph, config).require_feasible()

    initial = seed_assignment(graph, config, seed=seed)
    polygons = None
    if polygons_path is not None:
        polygons = gpd.read_file(polygons_path).to_crs(config["crs_metric"])
        from opendelimit.geo.graph import valid_polygons

        polygons, _ = valid_polygons(polygons)
    validations = []
    unique = unique_assignments(recom_ensemble(graph, initial, config, steps=max_steps, seed=seed))
    if len(unique) < plans:
        raise SeedError(f"Only {len(unique)} unique accepted plans; requested {plans}")
    plans_to_write = unique[:plans]
    rows = []
    membership_rows = []
    metrics_rows = []
    for index, assignment in enumerate(plans_to_write):
        ac_to_pc = group_pcs(assignment, graph, config)
        validation = validate_nested_plan(graph, assignment, ac_to_pc, config, polygons=polygons)
        if not validation.valid:
            raise SeedError(f"Plan {index} failed final validation: {validation.violations}")
        validations.append(validation.to_dict())
        row = {"plan_id": index, "sha256": assignment_digest(assignment)}
        row.update({node: assignment[node] for node in sorted(graph)})
        rows.append(row)
        membership_rows.append({"plan_id": index, "ac_to_pc": ac_to_pc})
        metrics_rows.append({"plan_id": index, **_metrics(graph, assignment)})

    nodes = sorted(graph)
    plans_frame = pd.DataFrame(rows).set_index("plan_id")
    plans_frame.to_parquet(output_dir / "plans.parquet", index=True)
    (output_dir / "pc_memberships.json").write_text(
        json.dumps(membership_rows, indent=2, sort_keys=True) + "\n"
    )
    metrics_frame = pd.DataFrame(metrics_rows).set_index("plan_id")
    metrics_frame.to_parquet(output_dir / "metrics.parquet", index=True)
    distributions = {
        column: _quantiles(metrics_frame[column].astype(float).tolist()) for column in metrics_frame
    }
    ess = {
        column: effective_sample_size(metrics_frame[column].to_numpy()) for column in metrics_frame
    }
    manifest = {
        "schema_version": 1,
        "scope": config.get("scope", "research_ensemble"),
        "licence": config.get("licence"),
        "research_use_only": bool(config.get("research_use_only")),
        "graph_sha256": hashlib.sha256(graph_path.read_bytes()).hexdigest(),
        "config_sha256": hashlib.sha256(config_path.read_bytes()).hexdigest(),
        "seed": seed,
        "requested_plans": plans,
        "written_plans": len(rows),
        "unique_plans": len(rows),
        "max_steps": max_steps,
        "atomic_units": nodes,
        "preflight": preflight_report,
        "all_configured_constraints_passed": all(
            v["configured_constraints_passed"] for v in validations
        ),
        "legal_certification": "NOT_PROVIDED",
        "ess_method": (
            "initial-positive-paired autocorrelation; single-chain diagnostic approximation"
        ),
        "ess": ess,
        "mixing_warning": (
            "ESS is descriptive, not proof of convergence; multi-chain R-hat and current-plan "
            "baseline comparison remain pending"
        ),
        "metrics": distributions,
    }
    (output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--polygons", type=Path)
    parser.add_argument("--plans", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=2011)
    parser.add_argument("--max-steps", type=int, default=5000)
    parser.add_argument("--accept-nc-sa", action="store_true")
    args = parser.parse_args(argv)
    try:
        manifest = generate(
            args.graph,
            args.config,
            args.output,
            plans=args.plans,
            seed=args.seed,
            max_steps=args.max_steps,
            polygons_path=args.polygons,
            require_nc=args.accept_nc_sa,
        )
    except (ValueError, RuntimeError) as error:
        parser.exit(2, f"ENSEMBLE BLOCKED: {error}\n")
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
