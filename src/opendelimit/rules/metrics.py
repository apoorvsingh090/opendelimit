"""Geometry compactness metrics calculated in a metric CRS."""

from __future__ import annotations

import math

from shapely.geometry import Polygon
from shapely.geometry.base import BaseGeometry
from shapely.validation import explain_validity


def _polygon(geometry: BaseGeometry) -> Polygon:
    if geometry.geom_type != "Polygon" or geometry.is_empty or not geometry.is_valid:
        raise ValueError(
            f"Metric requires one valid non-empty Polygon: {explain_validity(geometry)}"
        )
    return geometry  # type: ignore[return-value]


def polsby_popper(geometry: BaseGeometry) -> float:
    """Return 4*pi*area/perimeter-squared (circle = 1, axis-square = pi/4)."""
    polygon = _polygon(geometry)
    if polygon.length == 0:
        raise ValueError("Polsby-Popper is undefined for zero perimeter")
    return 4 * math.pi * polygon.area / (polygon.length**2)


def reock(geometry: BaseGeometry) -> float:
    """Return area divided by minimum-enclosing-circle area (circle = 1)."""
    from shapely import minimum_bounding_circle

    polygon = _polygon(geometry)
    circle = _polygon(minimum_bounding_circle(polygon))
    if circle.area == 0:
        raise ValueError("Reock is undefined for zero-area enclosing circle")
    return polygon.area / circle.area


def convex_hull_ratio(geometry: BaseGeometry) -> float:
    """Return area divided by convex-hull area (convex shape = 1)."""
    polygon = _polygon(geometry)
    hull = _polygon(polygon.convex_hull)
    if hull.area == 0:
        raise ValueError("Convex-hull ratio is undefined for zero-area hull")
    return polygon.area / hull.area


def compactness_metrics(geometry: BaseGeometry) -> dict[str, float]:
    """Return all configured standard metrics without mutating geometry."""
    return {
        "polsby_popper": polsby_popper(geometry),
        "reock": reock(geometry),
        "convex_hull_ratio": convex_hull_ratio(geometry),
    }
