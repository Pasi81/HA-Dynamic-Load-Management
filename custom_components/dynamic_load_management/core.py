"""Home Assistant-independent phase-aware allocation."""

from dataclasses import dataclass
from math import floor, isfinite

PHASES = ("l1", "l2", "l3")


def finite_number(value):
    """Return whether value is a finite numeric value, excluding booleans."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and isfinite(value)


@dataclass
class Node:
    id: str
    parent: str | None
    limits: dict[str, float]
    measured: dict[str, float]


@dataclass
class Charger:
    id: str
    node: str
    phases: tuple[str, ...]
    request: float
    actual: dict[str, float]
    min_amp: float = 6
    max_amp: float = 16
    priority: int = 1


def allocate(nodes, chargers, margin=1):
    """Allocate whole amps by priority within all ancestor phase limits."""
    if not finite_number(margin) or margin < 0:
        raise ValueError("Invalid safety margin")
    lookup = {node.id: node for node in nodes}
    if not nodes or len(lookup) != len(nodes):
        raise ValueError("Invalid node configuration")

    paths = {}
    for node in nodes:
        path = []
        cursor = node
        while cursor is not None:
            if cursor.id in path:
                raise ValueError("Hierarchy cycle")
            path.append(cursor.id)
            if cursor.parent is not None and cursor.parent not in lookup:
                raise ValueError("Unknown parent node")
            cursor = lookup.get(cursor.parent)
        paths[node.id] = path

    if len({charger.id for charger in chargers}) != len(chargers):
        raise ValueError("Duplicate charger IDs")
    for charger in chargers:
        if charger.node not in lookup:
            raise ValueError("Unknown charger node")
        if not charger.phases or len(set(charger.phases)) != len(charger.phases) or not set(charger.phases) <= set(PHASES):
            raise ValueError("Invalid charger phases")
        if set(charger.actual) != set(charger.phases) or any(
            not finite_number(value) or value < 0 for value in charger.actual.values()
        ):
            raise ValueError("Invalid charger measurements")
        if not all(finite_number(value) for value in (charger.min_amp, charger.max_amp, charger.request)):
            raise ValueError("Invalid charger limits or request")
        if not 0 < charger.min_amp <= charger.max_amp or charger.request < 0:
            raise ValueError("Invalid charger limits or request")
        if not isinstance(charger.priority, int) or isinstance(charger.priority, bool):
            raise ValueError("Invalid charger priority")

    residual = {}
    for node in nodes:
        if set(node.limits) != set(PHASES) or set(node.measured) != set(PHASES):
            raise ValueError("Incomplete node measurements")
        for phase in PHASES:
            maximum, measured = node.limits[phase], node.measured[phase]
            if not finite_number(maximum) or maximum <= 0 or not finite_number(measured) or measured < 0:
                raise ValueError("Invalid node measurement")
            existing_ev = sum(
                charger.actual.get(phase, 0)
                for charger in chargers if node.id in paths[charger.node]
            )
            if existing_ev > measured:
                raise ValueError(f"Charger current exceeds node measurement: {node.id} {phase}")
            base_load = measured - existing_ev
            residual[node.id, phase] = maximum - base_load - margin

    result = {charger.id: 0 for charger in chargers}
    for charger in sorted(chargers, key=lambda item: (item.priority, item.id)):
        available = [residual[node_id, phase] for node_id in paths[charger.node] for phase in charger.phases]
        allowed = max(0, floor(min(charger.request, charger.max_amp, *available)))
        if allowed < charger.min_amp:
            continue
        result[charger.id] = allowed
        for node_id in paths[charger.node]:
            for phase in charger.phases:
                residual[node_id, phase] -= allowed
    return result
