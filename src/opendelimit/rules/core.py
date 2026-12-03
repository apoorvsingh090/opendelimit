"""Pure validators for population, contiguity, nesting and compactness.

Statutory text and OpenDelimit modelling assumptions are deliberately separated.
A PASS means the configured checks passed; it is never a legal certification.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass, field
from typing import Any

import geopandas as gpd
import networkx as nx

from ..geo.graph import validate_assignment_contiguity
from .metrics import compactness_metrics


@dataclass(frozen=True)
class Violation:
    """A machine-readable validation failure."""

    code: str
    severity: str
    message: str
    unit_ids: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        """Convert to a JSON-ready dictionary."""
        return asdict(self)


@dataclass
class PlanValidation:
    """Validation outcome with hard violations and non-certifying diagnostics."""

    valid: bool
    violations: list[Violation] = field(default_factory=list)
    report: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert the complete result to a JSON-ready dictionary."""
        return {
            "configured_constraints_passed": self.valid,
            "legal_certification": "NOT_PROVIDED",
            "violations": [item.to_dict() for item in self.violations],
            **self.report,
        }


def _population_table(
    graph: nx.Graph, assignment: dict[str, int]
) -> tuple[list[dict[str, Any]], float, float]:
    ideal = sum(int(graph.nodes[node]["population"]) for node in graph) / len(
        set(assignment.values())
    )
    rows = []
    for district in sorted(set(assignment.values())):
        nodes = [node for node, value in assignment.items() if value == district]
        population = sum(int(graph.nodes[node]["population"]) for node in nodes)
        rows.append(
            {
                "district_id": district,
                "unit_count": len(nodes),
                "population": population,
                "ideal_population": ideal,
                "relative_deviation": population / ideal - 1,
                "sc_population": sum(int(graph.nodes[node]["sc_population"]) for node in nodes),
                "st_population": sum(int(graph.nodes[node]["st_population"]) for node in nodes),
            }
        )
    return rows, ideal, max(abs(row["relative_deviation"]) for row in rows)


def admin_split_counts(graph: nx.Graph, assignment: dict[str, int]) -> dict[str, Any]:
    """Measure how many districts/sub-districts are split across plan districts."""
    result: dict[str, Any] = {}
    for attribute in ("district_code", "sub_district_code"):
        memberships: dict[str, set[int]] = defaultdict(set)
        for node, district in assignment.items():
            memberships[str(graph.nodes[node][attribute])].add(district)
        result[f"split_{attribute}_count"] = sum(len(values) > 1 for values in memberships.values())
        result[f"max_seats_per_{attribute}"] = max(map(len, memberships.values()), default=0)
    return result


def _geometry_report(
    polygons: gpd.GeoDataFrame | None, assignment: dict[str, int]
) -> tuple[dict[str, list[dict[str, Any]]], list[Violation], float | None]:
    if polygons is None:
        return {"compactness": []}, [], None
    if polygons.crs is None or polygons.crs.is_geographic:
        raise ValueError("Compactness requires polygons in a projected CRS")
    geometry_by_unit = dict(zip(polygons["unit_id"].astype(str), polygons.geometry, strict=True))
    if set(geometry_by_unit) != set(assignment):
        raise ValueError("Polygon units must exactly match assignment units")
    rows = []
    violations = []
    for district in sorted(set(assignment.values())):
        nodes = [node for node, value in assignment.items() if value == district]
        try:
            from shapely.ops import unary_union

            dissolved: Any = unary_union([geometry_by_unit[node] for node in nodes])
            if dissolved.geom_type == "MultiPolygon":
                violations.append(
                    Violation(
                        "MULTIPOLYGON_GEOMETRY",
                        "error",
                        "District geometry has multiple polygon parts",
                        tuple(sorted(nodes)),
                    )
                )
                dissolved = max(dissolved.geoms, key=lambda geometry: geometry.area)
            metrics = compactness_metrics(dissolved)
        except ValueError as error:
            violations.append(
                Violation("COMPACTNESS_GEOMETRY", "error", str(error), tuple(sorted(nodes)))
            )
            continue
        rows.append({"district_id": district, **metrics})
    minimum = min((row["polsby_popper"] for row in rows), default=None)
    return {"compactness": rows}, violations, minimum


def validate_plan(
    graph: nx.Graph,
    assignment: dict[str, int],
    config: dict[str, Any],
    *,
    polygons: gpd.GeoDataFrame | None = None,
) -> PlanValidation:
    """Validate one AC-level plan against configured hard constraints."""
    violations: list[Violation] = []
    nodes = {str(node) for node in graph.nodes}
    assigned = {str(node): int(district) for node, district in assignment.items()}
    missing = sorted(nodes - set(assigned))
    unknown = sorted(set(assigned) - nodes)
    if missing:
        violations.append(
            Violation("MISSING_UNITS", "error", "Plan omits graph units", tuple(missing))
        )
    if unknown:
        violations.append(
            Violation("UNKNOWN_UNITS", "error", "Plan has unknown units", tuple(unknown))
        )
    if missing or unknown:
        return PlanValidation(False, violations, {"population": [], "compactness": []})

    expected = int(config["seat_targets"]["ac"])
    labels = sorted(set(assigned.values()))
    if len(labels) != expected:
        violations.append(
            Violation(
                "SEAT_COUNT",
                "error",
                f"Expected {expected} ACs, found {len(labels)}",
                tuple(str(label) for label in labels),
            )
        )
    if set(labels) != set(range(expected)):
        violations.append(
            Violation(
                "SEAT_LABELS", "error", "AC labels must be contiguous integers starting at zero"
            )
        )

    disconnected = validate_assignment_contiguity(graph, assigned)
    if disconnected:
        violations.append(
            Violation(
                "DISCONNECTED_ACS",
                "error",
                "AC induced subgraphs are disconnected",
                tuple(disconnected),
            )
        )

    population_rows, ideal, max_deviation = _population_table(graph, assigned)
    tolerance = float(config["population_tolerance"])
    outside = [row for row in population_rows if abs(row["relative_deviation"]) > tolerance + 1e-12]
    if outside:
        violations.append(
            Violation(
                "POPULATION_DEVIATION",
                "error",
                f"AC population exceeds +/-{tolerance:.1%}",
                tuple(str(row["district_id"]) for row in outside),
            )
        )

    geometry_report, geometry_violations, min_pp = _geometry_report(polygons, assigned)
    violations.extend(geometry_violations)
    if min_pp is not None:
        low = [row for row in geometry_report["compactness"] if row["polsby_popper"] < min_pp]
        if low:
            violations.append(
                Violation(
                    "COMPACTNESS_MINIMUM",
                    "warning",
                    f"Polsby-Popper below configured modelling minimum {min_pp}",
                    tuple(str(row["district_id"]) for row in low),
                )
            )

    sc_st_rows = []
    for row in population_rows:
        sc_st_rows.append(
            {
                **row,
                "sc_share": row["sc_population"] / row["population"] if row["population"] else None,
                "st_share": row["st_population"] / row["population"] if row["population"] else None,
            }
        )
    report = {
        "scope": config.get("scope", "toy_or_unspecified"),
        "assumption_notice": (
            "Population tolerance and compactness threshold are modelling assumptions"
        ),
        "population": population_rows,
        "ideal_population": ideal,
        "max_absolute_population_deviation": max_deviation,
        "compactness": geometry_report["compactness"],
        "min_polsby_popper": min_pp,
        **admin_split_counts(graph, assigned),
        "sc_st_population_report": sc_st_rows,
        "sc_st_legal_status": "UNRESOLVED: no statutory threshold supplied in reviewed Bill",
        "women_rotation": "POST_HOC_OUT_OF_SCOPE",
    }
    return PlanValidation(
        not any(item.severity == "error" for item in violations), violations, report
    )


def validate_nested_plan(
    graph: nx.Graph,
    ac_assignment: dict[str, int],
    ac_to_pc: dict[int, int],
    config: dict[str, Any],
    *,
    polygons: gpd.GeoDataFrame | None = None,
) -> PlanValidation:
    """Validate ACs, then group whole ACs into equally sized connected PCs."""
    base = validate_plan(graph, ac_assignment, config, polygons=polygons)
    violations = list(base.violations)
    report = dict(base.report)
    pc_total = int(config["seat_targets"]["pc"])
    ac_total = int(config["seat_targets"]["ac"])
    if ac_total % pc_total:
        violations.append(
            Violation(
                "INTEGRAL_MULTIPLE", "error", f"{ac_total} ACs is not a multiple of {pc_total} PCs"
            )
        )
        return PlanValidation(False, violations, report)

    expected_acs = set(range(ac_total))
    if set(ac_to_pc) != expected_acs:
        violations.append(
            Violation("PC_MEMBERSHIP_COVERAGE", "error", "ac_to_pc must map every AC exactly once")
        )
        return PlanValidation(False, violations, report)
    pc_labels = sorted(set(ac_to_pc.values()))
    if pc_labels != list(range(pc_total)):
        violations.append(Violation("PC_LABELS", "error", "PC labels must be 0..PC total-1"))
        return PlanValidation(False, violations, report)

    ac_graph = nx.Graph()
    ac_graph.add_nodes_from(expected_acs)
    for left, right in graph.edges:
        if ac_assignment[str(left)] != ac_assignment[str(right)]:
            ac_graph.add_edge(ac_assignment[str(left)], ac_assignment[str(right)])
    expected_per_pc = ac_total // pc_total
    pc_rows = []
    for pc in pc_labels:
        members = sorted(ac for ac, value in ac_to_pc.items() if value == pc)
        if len(members) != expected_per_pc:
            violations.append(
                Violation(
                    "PC_AC_COUNT",
                    "error",
                    f"PC {pc} has {len(members)} ACs; expected {expected_per_pc}",
                    tuple(map(str, members)),
                )
            )
        if members and not nx.is_connected(ac_graph.subgraph(members)):
            violations.append(
                Violation(
                    "DISCONNECTED_PC",
                    "error",
                    f"PC {pc} ACs are disconnected",
                    tuple(map(str, members)),
                )
            )
        nodes = [node for node, ac in ac_assignment.items() if ac_to_pc[ac] == pc]
        population = sum(int(graph.nodes[node]["population"]) for node in nodes)
        pc_rows.append({"pc_id": pc, "ac_ids": members, "population": population})
    pc_ideal = sum(row["population"] for row in pc_rows) / pc_total
    for row in pc_rows:
        row["ideal_population"] = pc_ideal
        row["relative_deviation"] = row["population"] / pc_ideal - 1
        if abs(row["relative_deviation"]) > float(config["population_tolerance"]) + 1e-12:
            violations.append(
                Violation(
                    "PC_POPULATION_DEVIATION", "error", f"PC {row['pc_id']} outside tolerance"
                )
            )
    report["nested_pc_report"] = pc_rows
    report["nesting"] = "BY_CONSTRUCTION: each atomic unit belongs to one AC and each AC to one PC"
    return PlanValidation(
        not any(item.severity == "error" for item in violations), violations, report
    )
