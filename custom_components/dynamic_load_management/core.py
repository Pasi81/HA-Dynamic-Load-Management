"""Home Assistant-independent phase-aware allocation."""

from dataclasses import dataclass, replace
from math import ceil, floor, isfinite

PHASES = ("l1", "l2", "l3")
PHASE_VOLTAGE = 230


def finite_number(value):
    """Return whether value is a finite numeric value, excluding booleans."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and isfinite(value)


def infer_phase_currents(power_w, single_phase_threshold_w=4000):
    """Estimate per-phase charger current from total power and a phase threshold."""
    if not finite_number(power_w) or power_w < 0:
        raise ValueError("Invalid charger power")
    if not finite_number(single_phase_threshold_w) or single_phase_threshold_w <= 0:
        raise ValueError("Invalid phase switch threshold")
    phases = ("l1",) if power_w < single_phase_threshold_w else PHASES
    amps = ceil(power_w / (PHASE_VOLTAGE * len(phases)))
    return phases, dict.fromkeys(phases, amps)


@dataclass
class Node:
    id: str
    parent: str | None
    limits: dict[str, float]
    measured: dict[str, float]
    max_power_w: float | None = None
    measured_power_w: float | None = None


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
    actual_power_w: float = 0
    battery: bool = False


def allocate(nodes, chargers, margin=1):
    """Allocate whole amps under phase-current and optional measured-power limits."""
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
            not finite_number(value) or (value < 0 and not charger.battery)
            for value in charger.actual.values()
        ):
            raise ValueError("Invalid charger measurements")
        if not all(finite_number(value) for value in (charger.min_amp, charger.max_amp, charger.request)):
            raise ValueError("Invalid charger limits or request")
        if not 0 < charger.min_amp <= charger.max_amp or charger.request < 0:
            raise ValueError("Invalid charger limits or request")
        if not isinstance(charger.priority, int) or isinstance(charger.priority, bool):
            raise ValueError("Invalid charger priority")
        if not finite_number(charger.actual_power_w) or (
            charger.actual_power_w < 0 and not charger.battery
        ):
            raise ValueError("Invalid charger power measurement")

    residual = {}
    power_residual = {}
    for node in nodes:
        if set(node.limits) != set(PHASES) or set(node.measured) != set(PHASES):
            raise ValueError("Incomplete node measurements")
        if node.max_power_w is not None:
            if (
                not finite_number(node.max_power_w)
                or node.max_power_w <= 0
                or not finite_number(node.measured_power_w)
            ):
                raise ValueError("Invalid node power limit or measurement")
            measured_charger_power = sum(
                charger.actual_power_w
                for charger in chargers if node.id in paths[charger.node]
            )
            power_residual[node.id] = node.max_power_w - (node.measured_power_w - measured_charger_power)
        elif node.measured_power_w is not None and not finite_number(node.measured_power_w):
            raise ValueError("Invalid node power measurement")
        for phase in PHASES:
            maximum, measured = node.limits[phase], node.measured[phase]
            if not finite_number(maximum) or maximum <= 0 or not finite_number(measured):
                raise ValueError("Invalid node measurement")
            existing_ev = sum(
                charger.actual.get(phase, 0)
                for charger in chargers if node.id in paths[charger.node]
            )
            base_load = measured - existing_ev
            residual[node.id, phase] = maximum - base_load - margin

    ordered = sorted(chargers, key=lambda item: (item.priority, item.id))
    result = {charger.id: 0 for charger in ordered}

    def available_amps(charger):
        available = [residual[node_id, phase] for node_id in paths[charger.node] for phase in charger.phases]
        available_power_amps = [
            power_residual[node_id] / (PHASE_VOLTAGE * len(charger.phases))
            for node_id in paths[charger.node]
            if node_id in power_residual
        ]
        return available, available_power_amps

    def consume(charger, amps):
        for node_id in paths[charger.node]:
            for phase in charger.phases:
                residual[node_id, phase] -= amps
            if node_id in power_residual:
                power_residual[node_id] -= amps * PHASE_VOLTAGE * len(charger.phases)

    for charger in ordered:
        minimum = ceil(charger.min_amp)
        if charger.request < minimum or charger.max_amp < minimum:
            continue
        available, available_power_amps = available_amps(charger)
        possible = max(0, floor(min(
            charger.request,
            charger.max_amp,
            *available,
            *available_power_amps,
        )))
        if possible < minimum:
            continue
        result[charger.id] = minimum
        consume(charger, minimum)

    for charger in ordered:
        allocated = result[charger.id]
        if allocated == 0:
            continue
        available, available_power_amps = available_amps(charger)
        remaining_request = min(charger.request, charger.max_amp) - allocated
        additional = max(0, floor(min(
            remaining_request,
            *available,
            *available_power_amps,
        )))
        result[charger.id] += additional
        consume(charger, additional)
    return result


def allocate_maximum(nodes, chargers, margin=1):
    """Allocate each charger's maximum current under the same shared limits."""
    maximum_requests = [replace(charger, request=charger.max_amp) for charger in chargers]
    return allocate(nodes, maximum_requests, margin)
