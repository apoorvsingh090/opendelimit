"""Validate a long-form unit-to-AC/PC CSV against a built graph."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import geopandas as gpd
import networkx as nx
import pandas as pd

from .core import validate_nested_plan

ROOT = Path(__file__).resolve().parents[3]


def read_plan(path: Path) -> pd.DataFrame:
    """Read a plan, rejecting duplicate unit assignments and missing columns."""
    plan = pd.read_csv(path, dtype={"unit_id": str})
    required = {"unit_id", "ac_id", "pc_id"}
    if required - set(plan.columns):
        raise ValueError(f"Plan requires columns {sorted(required)}")
    if plan["unit_id"].duplicated().any():
        raise ValueError("Each unit must occur exactly once in a plan")
    for column in ("ac_id", "pc_id"):
        plan[column] = pd.to_numeric(plan[column], errors="raise").astype(int)
    return plan


def validate_csv(config_path: Path, graph_path: Path, plan_path: Path) -> dict:
    """Load inputs and return a JSON-ready nested validation result."""
    config = json.loads(config_path.read_text())
    document = json.loads(graph_path.read_text())
    graph = nx.Graph()
    for node in document["nodes"]:
        graph.add_node(node["id"], **{key: value for key, value in node.items() if key != "id"})
    for edge in document["links"]:
        graph.add_edge(edge["source"], edge["target"])
    plan = read_plan(plan_path)
    ac_assignment = dict(zip(plan["unit_id"], plan["ac_id"], strict=True))
    ac_to_pc = plan[["ac_id", "pc_id"]].drop_duplicates().set_index("ac_id")["pc_id"].to_dict()
    if len(ac_to_pc) != plan["ac_id"].nunique():
        raise ValueError("An AC is assigned to more than one PC")
    polygons = gpd.read_file(ROOT / "data" / "processed" / "village_polygons.geojson").to_crs(
        config["crs_metric"]
    )
    result = validate_nested_plan(graph, ac_assignment, ac_to_pc, config, polygons=polygons)
    return result.to_dict()


def main() -> None:
    """CLI entry point; exit status 2 signals configured-constraint failure."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "configs" / "goa_2011.json")
    parser.add_argument("--graph", type=Path, default=ROOT / "data" / "processed" / "graph.json")
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = validate_csv(args.config, args.graph, args.plan)
    text = json.dumps(result, indent=2)
    if args.output:
        args.output.write_text(text + "\n")
    print(text)
    if not result["configured_constraints_passed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
