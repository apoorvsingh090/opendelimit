"""Deterministic seeding and ReCom ensembles for already accepted atomic graphs.

No module in this package changes Census boundaries or invents adjacency. Call
``preflight`` before spending time on a chain; it reports simple but decisive
infeasibility certificates for the configured population band.
"""

from __future__ import annotations

import hashlib
import json
import random
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

import networkx as nx
import numpy as np


class EnsembleError(RuntimeError):
    """Base error for preflight, seeding and chain failures."""


class PreflightError(EnsembleError):
    """The declared graph cannot support the configured plan."""


class SeedError(EnsembleError):
    """The deterministic seed did not satisfy all hard constraints."""


@dataclass(frozen=True)
class Preflight:
    """Machine-readable feasibility and topology preflight result."""

    feasible: bool
    report: dict[str, Any]

    def require_feasible(self) -> None:
        """Raise with actionable blockers unless this preflight passes."""
        if not self.feasible:
            raise PreflightError(json.dumps(self.report, indent=2, sort_keys=True))


def _components(graph: nx.Graph) -> list[set[str]]:
    return [set(component) for component in nx.connected_components(graph)]


def preflight(graph: nx.Graph, config: dict[str, Any]) -> Preflight:
    """Check necessary conditions without running the sampler.

    This is not a complete feasibility solver. A pass means that the elementary
    population-bound and connectivity certificates do not rule out a plan.
    """
    if graph.number_of_nodes() == 0:
        raise PreflightError("Cannot preflight an empty graph")
    ac_seats = int(config["seat_targets"]["ac"])
    pc_seats = int(config["seat_targets"]["pc"])
    if ac_seats <= 0 or pc_seats <= 0 or ac_seats % pc_seats:
        raise PreflightError("Seat targets must be positive and AC seats a multiple of PC seats")
    tolerance = float(config["population_tolerance"])
    if not 0 <= tolerance < 1:
        raise PreflightError("population_tolerance must be in [0, 1)")
    ideal_ac = sum(int(graph.nodes[n]["population"]) for n in graph) / ac_seats
    upper = ideal_ac * (1 + tolerance)
    lower = ideal_ac * (1 - tolerance)
    oversized = sorted(
        (n for n in graph if int(graph.nodes[n]["population"]) > upper + 1e-9),
        key=lambda n: (-int(graph.nodes[n]["population"]), str(n)),
    )
    components = sorted(_components(graph), key=lambda c: (-len(c), sorted(c)[0]))
    non_trivial = [c for c in components if len(c) > 1]
    review_units = config.get("topology_review", {}).get("units", {})
    isolated = sorted(next(iter(c)) for c in components if len(c) == 1)
    blockers: list[str] = []
    if oversized:
        blockers.append("WHOLE_UNIT_EXCEEDS_AC_BAND")
    if not components:
        blockers.append("EMPTY_GRAPH")
    if isolated:
        blockers.append("ISOLATED_UNITS_REQUIRE_REVIEW")
    if not non_trivial:
        blockers.append("NO_CONNECTED_ADJACENCY")
    ideal_pc = ideal_ac * (ac_seats // pc_seats)
    report: dict[str, Any] = {
        "preflight_status": "PASS_NECESSARY_CONDITIONS" if not blockers else "BLOCKED",
        "not_a_feasibility_proof": True,
        "node_count": graph.number_of_nodes(),
        "edge_count": graph.number_of_edges(),
        "population": sum(int(graph.nodes[n]["population"]) for n in graph),
        "ac_seats": ac_seats,
        "pc_seats": pc_seats,
        "ideal_ac_population": ideal_ac,
        "ac_population_band": [lower, upper],
        "ideal_pc_population": ideal_pc,
        "oversized_units": [
            {
                "unit_id": str(n),
                "name": str(graph.nodes[n].get("name", n)),
                "population": int(graph.nodes[n]["population"]),
                "minimum_required_ac_ideal": int(graph.nodes[n]["population"]) / (1 + tolerance),
            }
            for n in oversized
        ],
        "connected_component_sizes": sorted((len(c) for c in components), reverse=True),
        "island_review_status": "NO_ISOLATED_UNITS" if not isolated else "REVIEW_REQUIRED",
        "isolated_unit_reviews": {
            str(unit): review_units.get(str(unit), {}).get("classification", "UNREVIEWED")
            for unit in isolated
        },
        "blockers": blockers,
        "required_action": (
            "Supply a reviewed 2011 ward population-and-geometry crosswalk for oversized towns; "
            "review isolated units explicitly; do not split polygons or impute population"
            if oversized
            else (
                "Review isolated units and approve an explicit policy before proceeding"
                if isolated
                else "Proceed to deterministic seeding"
            )
        ),
    }
    return Preflight(not blockers, report)


def validate_assignment(
    graph: nx.Graph, assignment: dict[str, int], config: dict[str, Any]
) -> None:
    """Check coverage, labels, connectivity and population bounds on a seed."""
    if set(assignment) != set(graph):
        raise SeedError("Seed does not exactly cover graph units")
    expected = int(config["seat_targets"]["ac"])
    if set(assignment.values()) != set(range(expected)):
        raise SeedError(f"Seed must use labels 0..{expected - 1}")
    ideal = sum(int(graph.nodes[n]["population"]) for n in graph) / expected
    tolerance = float(config["population_tolerance"])
    problems = []
    for district in range(expected):
        nodes = [n for n in graph if assignment[n] == district]
        population = sum(int(graph.nodes[n]["population"]) for n in nodes)
        deviation = abs(population / ideal - 1)
        if deviation > tolerance + 1e-12:
            problems.append(f"AC {district}: population {population}, deviation {deviation:.6f}")
        if not nx.is_connected(graph.subgraph(nodes)):
            problems.append(f"AC {district}: disconnected")
    if problems:
        raise SeedError("; ".join(problems))


def seed_assignment(graph: nx.Graph, config: dict[str, Any], *, seed: int = 2011) -> dict[str, int]:
    """Grow connected districts from deterministic, spatially dispersed seeds.

    This is a reproducible heuristic, not an optimality claim. It deliberately
    raises ``SeedError`` rather than relaxing constraints when it cannot find a
    valid starting plan.
    """
    preflight(graph, config).require_feasible()
    expected = int(config["seat_targets"]["ac"])
    ideal = sum(int(graph.nodes[n]["population"]) for n in graph) / expected
    tolerance = float(config["population_tolerance"])
    rng = random.Random(seed)
    nodes = sorted(graph, key=str)
    populations = {n: int(graph.nodes[n]["population"]) for n in nodes}

    # Seeded k-means++ over optional projected coordinates, falling back to
    # deterministic structural features when the graph lacks geometry.
    coords = {
        n: np.array(
            [
                graph.nodes[n].get("x", float(graph.degree(n))),
                graph.nodes[n].get("y", float(populations[n])),
            ],
            dtype=float,
        )
        for n in nodes
    }
    centers = [rng.choice(nodes)]
    distances = {n: float(np.linalg.norm(coords[n] - coords[centers[0]])) ** 2 for n in nodes}
    while len(centers) < expected:
        total = sum(distances.values())
        if total <= 0:
            remaining = [n for n in nodes if n not in centers]
            centers.append(sorted(remaining, key=str)[0])
        else:
            target = rng.random() * total
            running = 0.0
            selected = nodes[-1]
            for n in nodes:
                running += distances[n]
                if running >= target:
                    selected = n
                    break
            centers.append(selected)
        for n in nodes:
            distances[n] = min(
                distances[n], float(np.linalg.norm(coords[n] - coords[centers[-1]])) ** 2
            )
    if len(set(centers)) != expected:
        raise SeedError("Could not select distinct seed nodes")

    assignment = {n: i for i, n in enumerate(centers)}
    groups = {i: {n} for i, n in enumerate(centers)}
    populations_by = {i: populations[n] for i, n in enumerate(centers)}
    unassigned = set(nodes) - set(centers)
    while unassigned:
        candidates = {}
        for district in range(expected):
            boundary = {
                other for n in groups[district] for other in graph[n] if other in unassigned
            }
            if boundary:
                candidates[district] = boundary
        if not candidates:
            raise SeedError("Graph disconnected while growing connected ACs")
        # Feasibility first, then population balance, then stable ID tie-break.
        choices = [
            (
                0 if populations_by[d] + populations[n] <= ideal * (1 + tolerance) + 1e-9 else 1,
                abs(populations_by[d] + populations[n] - ideal) / ideal,
                str(n),
                d,
                n,
            )
            for d, boundary in candidates.items()
            for n in boundary
        ]
        *_, district, node = min(choices)
        assignment[node] = district
        groups[district].add(node)
        populations_by[district] += populations[node]
        unassigned.remove(node)

    # Deterministic boundary repair: single moves followed by swaps. Only
    # moves preserving both connectivity and the configured band are accepted.
    for _ in range(1000):
        try:
            validate_assignment(graph, assignment, config)
            return assignment
        except SeedError:
            pass
        groups = defaultdict(set)
        for n, d in assignment.items():
            groups[d].add(n)
        memberships = defaultdict(list)
        for n, d in assignment.items():
            for other in graph[n]:
                if assignment[other] != d:
                    memberships[n].append(other)
        moved = False
        for n in sorted(memberships, key=str):
            source = assignment[n]
            if len(groups[source]) <= 1:
                continue
            if not nx.is_connected(graph.subgraph(groups[source] - {n})):
                continue
            for m in sorted(set(memberships[n]), key=str):
                target = assignment[m]
                old_source = sum(populations[x] for x in groups[source])
                old_target = sum(populations[x] for x in groups[target])
                if abs((old_source - populations[n]) / ideal - 1) > tolerance + 1e-12:
                    continue
                if abs((old_target + populations[n]) / ideal - 1) > tolerance + 1e-12:
                    continue
                groups[source].remove(n)
                groups[target].add(n)
                assignment[n] = target
                moved = True
                break
            if moved:
                break
        if moved:
            continue
        for n in sorted(memberships, key=str):
            for m in sorted(set(memberships[n]), key=str):
                a, b = assignment[n], assignment[m]
                if a == b:
                    continue
                groups_a, groups_b = groups[a], groups[b]
                if len(groups_a) <= 1 or len(groups_b) <= 1:
                    continue
                if not nx.is_connected(graph.subgraph((groups_a - {n}) | {m})):
                    continue
                if not nx.is_connected(graph.subgraph((groups_b - {m}) | {n})):
                    continue
                pa = sum(populations[x] for x in groups_a) - populations[n] + populations[m]
                pb = sum(populations[x] for x in groups_b) - populations[m] + populations[n]
                if abs(pa / ideal - 1) > tolerance + 1e-12:
                    continue
                if abs(pb / ideal - 1) > tolerance + 1e-12:
                    continue
                groups_a.remove(n)
                groups_a.add(m)
                groups_b.remove(m)
                groups_b.add(n)
                assignment[n], assignment[m] = b, a
                moved = True
                break
            if moved:
                break
        if not moved:
            break
    validate_assignment(graph, assignment, config)
    return assignment


def group_pcs(
    ac_assignment: dict[str, int], graph: nx.Graph, config: dict[str, Any]
) -> dict[int, int]:
    """Balance connected AC groups into equal-sized PCs by deterministic search.

    The AC graph joins ACs sharing at least one atomic adjacency. PC population
    remains a hard validation check; this routine never silently drops a seat.
    """
    from opendelimit.rules.core import validate_nested_plan

    validate_assignment(graph, ac_assignment, config)
    ac_total = int(config["seat_targets"]["ac"])
    pc_total = int(config["seat_targets"]["pc"])
    # Fail fast with the real reason: validate_nested_plan enforces the
    # INTEGRAL_MULTIPLE rule (uniform ACs per PC), so a non-divisible
    # config can never validate — searching for a partition first would
    # only surface the misleading "no connected partition found".
    if ac_total % pc_total:
        raise SeedError(
            f"seat_targets ac={ac_total} must be an integral multiple of "
            f"pc={pc_total} (INTEGRAL_MULTIPLE rule); remainder {ac_total % pc_total}"
        )
    width = ac_total // pc_total
    tolerance = float(config["population_tolerance"])
    ideal_pc = sum(int(graph.nodes[n]["population"]) for n in graph) / pc_total
    ac_population = {
        d: sum(int(graph.nodes[n]["population"]) for n in graph if ac_assignment[n] == d)
        for d in range(ac_total)
    }
    ac_graph = nx.Graph()
    ac_graph.add_nodes_from(range(ac_total))
    for source, target in graph.edges:
        a, b = ac_assignment[source], ac_assignment[target]
        if a != b:
            ac_graph.add_edge(a, b)

    # Exact-size connected-set backtracking. Anchoring on the lowest remaining
    # AC removes rotational symmetry. The cap turns a hard combinatorial input
    # into an explicit SeedError instead of an unbounded run.
    groups: dict[int, set[int]] = {}
    visited = 0

    def connected_groups(remaining: set[int]) -> Iterable[set[int]]:
        anchor = min(remaining)

        def extend(group: set[int], frontier: set[int]) -> Iterable[set[int]]:
            nonlocal visited
            visited += 1
            if visited > 200_000:
                raise SeedError("PC connected-partition search exceeded deterministic cap")
            if len(group) == width:
                yield set(group)
                return
            for node in sorted(frontier):
                updated = group | {node}
                new_frontier = (frontier | {n for n in ac_graph[node] if n in remaining}) - updated
                yield from extend(updated, new_frontier)

        yield from extend({anchor}, {n for n in ac_graph[anchor] if n in remaining})

    def partition(remaining: set[int], pc: int) -> bool:
        if pc == pc_total:
            return not remaining
        for group in connected_groups(remaining):
            population = sum(ac_population[n] for n in group)
            if abs(population / ideal_pc - 1) > tolerance + 1e-12:
                continue
            groups[pc] = group
            if partition(remaining - group, pc + 1):
                return True
        groups.pop(pc, None)
        return False

    if not partition(set(range(ac_total)), 0):
        raise SeedError("No connected equal-size PC partition within population tolerance found")

    def connected(group: set[int]) -> bool:
        return bool(group) and nx.is_connected(ac_graph.subgraph(group))

    # Pairwise AC swaps improve balance while preserving every PC's size and
    # connectivity. A pass cap keeps runtime bounded and reproducible.
    for _ in range(100):
        changed = False
        for a in range(pc_total):
            for b in range(a + 1, pc_total):
                if abs(sum(ac_population[x] for x in groups[a]) / ideal_pc - 1) <= tolerance:
                    continue
                best = None
                for x in sorted(groups[a]):
                    for y in sorted(groups[b]):
                        na = (groups[a] - {x}) | {y}
                        nb = (groups[b] - {y}) | {x}
                        if not connected(na) or not connected(nb):
                            continue
                        pa = sum(ac_population[n] for n in na)
                        pb = sum(ac_population[n] for n in nb)
                        if max(abs(pa / ideal_pc - 1), abs(pb / ideal_pc - 1)) > tolerance + 1e-12:
                            continue
                        score = abs(pa - ideal_pc) + abs(pb - ideal_pc)
                        if best is None or score < best[0]:
                            best = (score, x, y)
                if best is not None:
                    _, x, y = best
                    groups[a].remove(x)
                    groups[a].add(y)
                    groups[b].remove(y)
                    groups[b].add(x)
                    changed = True
        if not changed:
            break
    ac_to_pc = {d: pc for pc, group in groups.items() for d in sorted(group)}
    validation = validate_nested_plan(graph, ac_assignment, ac_to_pc, config)
    if not validation.valid:
        errors = [v.code for v in validation.violations if v.severity == "error"]
        raise SeedError(f"PC grouping failed configured validation: {errors}")
    return ac_to_pc


def recom_ensemble(
    graph: nx.Graph,
    initial: dict[str, int],
    config: dict[str, Any],
    *,
    steps: int,
    seed: int,
) -> Iterable[dict[str, int]]:
    """Yield accepted ReCom states, including the initial state.

    GerryChain is optional so basic preflight remains usable without a sampler
    install. The dependency is pinned in the research extra.
    """
    if steps < 1:
        raise EnsembleError("steps must be positive")
    validate_assignment(graph, initial, config)
    try:
        from gerrychain import MarkovChain, Partition, constraints
        from gerrychain.graph import Graph
        from gerrychain.proposals import ReCom
        from gerrychain.updaters import Tally, cut_edges
    except ImportError as error:
        raise EnsembleError("Install the ensemble extra: pip install -e '.[ensemble]'") from error

    ideal = sum(int(graph.nodes[n]["population"]) for n in graph) / int(
        config["seat_targets"]["ac"]
    )
    tolerance = float(config["population_tolerance"])
    # GerryChain's graph adapter derives TOT_P from node attributes.
    for node in graph:
        graph.nodes[node]["TOT_P"] = int(graph.nodes[node]["population"])
    gc_graph = Graph.from_networkx(graph)
    partition = Partition(
        gc_graph,
        initial,
        {
            "population": Tally("TOT_P", alias="population"),
            "cut_edges": cut_edges,
        },
    )

    def within_bands(current: Partition) -> bool:
        return all(
            abs(current["population"][part] / ideal - 1) <= tolerance + 1e-12
            for part in current.assignment.parts
        )

    proposal = ReCom(pop_col="TOT_P", ideal_pop=ideal, epsilon=tolerance)
    random.seed(seed)
    chain = MarkovChain(
        proposal=proposal,
        constraints=constraints.Validator([within_bands]),
        accept=lambda partition: True,
        initial_state=partition,
        total_steps=steps,
    )
    yield initial
    for state in chain:
        assignment = {
            str(node): int(part) for part, nodes in state.assignment.parts.items() for node in nodes
        }
        validate_assignment(graph, assignment, config)
        yield assignment


def assignment_digest(assignment: dict[str, int]) -> str:
    """Stable digest for deduplication and independent reproduction checks."""
    payload = json.dumps(
        {
            str(key): int(value)
            for key, value in sorted(assignment.items(), key=lambda item: str(item[0]))
        },
        separators=(",", ":"),
        sort_keys=True,
    ).encode()
    return hashlib.sha256(payload).hexdigest()


def unique_assignments(assignments: Iterable[dict[str, int]]) -> list[dict[str, int]]:
    """Deduplicate without changing first-occurrence order."""
    result = []
    seen = set()
    for assignment in assignments:
        digest = assignment_digest(assignment)
        if digest not in seen:
            seen.add(digest)
            result.append(assignment)
    return result
