"""Build a population-weighted adjacency graph from village polygons."""

from __future__ import annotations

import geopandas as gpd
import networkx as nx
import pandas as pd
from shapely.geometry.base import BaseGeometry

NodeAttributes = dict[str, object]


def valid_polygons(
    frame: gpd.GeoDataFrame, *, repair: bool = False
) -> tuple[gpd.GeoDataFrame, pd.DataFrame]:
    """Separate usable polygon/multipolygon records; never silently drop bad rows."""
    rows = []
    keep: list[bool] = []
    for value in frame.geometry:
        is_polygon = isinstance(value, BaseGeometry) and value.geom_type in {
            "Polygon",
            "MultiPolygon",
        }
        usable = bool(is_polygon and not value.is_empty and value.is_valid)
        if is_polygon and not usable and repair and not value.is_empty:
            value = value.buffer(0)
            usable = value.is_valid and not value.is_empty
        keep.append(usable)
        rows.append(
            {
                "original_valid": bool(is_polygon and value.is_valid),
                "usable": usable,
                "repaired": bool(is_polygon and not value.is_valid and usable),
                "geometry_type": value.geom_type if value is not None else None,
            }
        )
    audit = pd.DataFrame(rows, index=frame.index)
    out = frame.loc[keep].copy()
    if repair:
        out.geometry = frame.loc[keep].geometry.buffer(0)
    return out, audit


def build_graph(
    frame: gpd.GeoDataFrame,
    *,
    adjacency: str = "rook",
    boundary_tolerance: float = 1e-8,
) -> tuple[nx.Graph, pd.DataFrame]:
    """Construct a graph; rook requires a positive-length shared boundary.

    Candidate generation uses a spatial index, but the final test is geometric.
    Point contacts therefore do not become rook edges. Units remain isolated if
    no qualifying neighbour exists; no ferry links or buffers are invented.
    """
    if adjacency not in {"rook", "queen"}:
        raise ValueError("adjacency must be 'rook' or 'queen'")
    if frame["unit_id"].duplicated().any():
        raise ValueError("Graph input has duplicate unit_id values")
    if frame.crs is None:
        raise ValueError("Graph input requires a projected CRS for metric adjacency")

    graph = nx.Graph()
    for _, row in frame.iterrows():
        attributes: NodeAttributes = {
            "population": int(row["TOT_P"]),
            "sc_population": int(row["P_SC"]),
            "st_population": int(row["P_ST"]),
            "district_code": str(row["District"]),
            "sub_district_code": str(row["sub_district_code_2011"]),
            "name": str(row["Name"]),
        }
        graph.add_node(str(row["unit_id"]), **attributes)

    edges: list[tuple[str, str, float]] = []
    spatial_index = frame.sindex
    positions = list(frame.index)
    for position, source_index in enumerate(positions):
        source = frame.loc[source_index]
        candidates = spatial_index.query(source.geometry, predicate="intersects")
        for candidate_position in candidates:
            if candidate_position <= position:
                continue
            target = frame.loc[positions[candidate_position]]
            intersection = source.geometry.intersection(target.geometry)
            if adjacency == "rook":
                weight = float(intersection.length)
                qualifies = weight > boundary_tolerance
            else:
                weight = float(intersection.length)
                qualifies = not intersection.is_empty
            if qualifies:
                edges.append((str(source["unit_id"]), str(target["unit_id"]), weight))
                graph.add_edge(str(source.unit_id), str(target.unit_id), shared_length=weight)
    edge_frame = pd.DataFrame(edges, columns=["source", "target", "shared_length"])
    return graph, edge_frame


def connected_components(graph: nx.Graph) -> list[set[str]]:
    """Return connected components, including isolated nodes."""
    return [set(component) for component in nx.connected_components(graph)]


def validate_assignment_contiguity(graph: nx.Graph, assignment: dict[str, int]) -> list[str]:
    """Return sorted district IDs whose induced subgraphs are disconnected."""
    by_district: dict[int, set[str]] = {}
    for node, district in assignment.items():
        if node not in graph:
            raise ValueError(f"Assignment references unknown unit: {node}")
        by_district.setdefault(int(district), set()).add(node)
    disconnected = []
    for district, nodes in by_district.items():
        if nodes and not nx.is_connected(graph.subgraph(nodes)):
            disconnected.append(str(district))
    return sorted(disconnected)
