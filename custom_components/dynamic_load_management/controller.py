"""Configuration validation and Home Assistant controller."""

import asyncio
import logging

from homeassistant.util import dt as dt_util

from .core import PHASES, Charger, Node, allocate, finite_number, infer_phase_currents

_LOGGER = logging.getLogger(__name__)


def validate(config):
    """Validate the topology before storing or using it."""
    if not isinstance(config, dict):
        raise ValueError("Invalid configuration")
    nodes, chargers = config.get("nodes"), config.get("chargers")
    if not isinstance(nodes, list) or not nodes or not isinstance(chargers, list):
        raise ValueError("At least one node and a charger list are required")
    parents = {}
    power_sensors = set()
    for node in nodes:
        if not isinstance(node, dict):
            raise ValueError("Invalid node")
        node_id = node["id"]
        if not isinstance(node_id, str) or not node_id or node_id in parents:
            raise ValueError("Invalid node ID")
        if "display_name" in node and not isinstance(node["display_name"], str):
            raise ValueError("Invalid node display name")
        parent = node.get("parent")
        if parent is not None and (not isinstance(parent, str) or not parent):
            raise ValueError("Invalid parent")
        parents[node_id] = parent
        limits, sensors = node["limits"], node["sensors"]
        if not isinstance(limits, dict) or set(limits) != set(PHASES) or any(
            not finite_number(value) or value <= 0 for value in limits.values()
        ):
            raise ValueError("Invalid phase limits")
        _validate_sensors(sensors, PHASES)
        max_power = node.get("max_power_w")
        power_sensor = node.get("power_sensor")
        if max_power is not None and (not finite_number(max_power) or max_power <= 0):
            raise ValueError("Invalid maximum power")
        if power_sensor is not None and (
            not isinstance(power_sensor, str) or not power_sensor.startswith("sensor.") or len(power_sensor) <= 7
        ):
            raise ValueError("Invalid power sensor")
        if power_sensor is not None and power_sensor in power_sensors:
            raise ValueError("Duplicate power sensor")
        if power_sensor is not None:
            power_sensors.add(power_sensor)
        if max_power is not None and power_sensor is None:
            raise ValueError("A power sensor is required for a maximum power limit")
    for node_id in parents:
        visited = set()
        current = node_id
        while current is not None:
            if current in visited or current not in parents:
                raise ValueError("Invalid hierarchy")
            visited.add(current)
            current = parents[current]

    power_limited_nodes = {
        node["id"] for node in nodes if node.get("max_power_w") is not None
    }
    charger_ids, outputs = set(), set()
    for charger in chargers:
        if not isinstance(charger, dict):
            raise ValueError("Invalid charger")
        charger_id = charger["id"]
        if not isinstance(charger_id, str) or not charger_id or charger_id in charger_ids or charger["node"] not in parents:
            raise ValueError("Invalid charger")
        if "display_name" in charger and not isinstance(charger["display_name"], str):
            raise ValueError("Invalid charger display name")
        charger_ids.add(charger_id)
        phases = charger["phases"]
        if not isinstance(phases, list) or any(not isinstance(phase, str) for phase in phases):
            raise ValueError("Invalid charger phases")
        if len(set(phases)) != len(phases) or not set(phases) <= set(PHASES):
            raise ValueError("Invalid charger phases")
        _validate_sensors(charger["sensors"], phases)
        power_sensor = charger.get("power_sensor")
        if power_sensor is not None and (
            not isinstance(power_sensor, str) or not power_sensor.startswith("sensor.") or len(power_sensor) <= 7
        ):
            raise ValueError("Invalid charger power sensor")
        if power_sensor is not None and power_sensor in power_sensors:
            raise ValueError("Duplicate power sensor")
        if power_sensor is not None:
            power_sensors.add(power_sensor)
        if not phases and power_sensor is None:
            raise ValueError("A power sensor is required when no charger phase is selected")
        phase_switch_threshold = charger.get("phase_switch_threshold_w", 4000)
        if not finite_number(phase_switch_threshold) or phase_switch_threshold <= 0:
            raise ValueError("Invalid phase switch threshold")
        current_node = charger["node"]
        while current_node is not None and current_node not in power_limited_nodes:
            current_node = parents[current_node]
        if current_node is not None and power_sensor is None:
            raise ValueError("A power sensor is required for chargers under a maximum power limit")
        if charger.get("mode") not in ("forward", "separate_limit"):
            raise ValueError("Invalid output mode")
        configured = [(charger["output"], "number"), (charger["enable"], "switch")]
        if charger["mode"] == "separate_limit":
            configured.append((charger["requested_output"], "number"))
        for entity, domain in configured:
            if not isinstance(entity, str) or not entity.startswith(domain + ".") or len(entity) <= len(domain) + 1 or entity in outputs:
                raise ValueError("Invalid or duplicate output")
            outputs.add(entity)
        minimum, maximum = charger.get("min_amp", 6), charger.get("max_amp", 16)
        if not finite_number(minimum) or not finite_number(maximum) or not 0 < minimum <= maximum:
            raise ValueError("Invalid charging limits")
        priority = charger.get("priority", 1)
        if not isinstance(priority, int) or isinstance(priority, bool):
            raise ValueError("Invalid priority")
    for name, default, minimum in (("margin", 1, 0), ("interval", 5, 1), ("max_age", 60, 1)):
        value = config.get(name, default)
        if not finite_number(value) or value < minimum:
            raise ValueError("Invalid " + name)
    return config


def _validate_sensors(sensors, phases):
    if not isinstance(sensors, dict) or set(sensors) != set(phases) or any(
        not isinstance(entity, str) or not entity.startswith("sensor.") or len(entity) <= 7
        for entity in sensors.values()
    ):
        raise ValueError("Invalid current sensors")


class Controller:
    """Manage one integration entry."""

    def __init__(self, hass, config):
        self.hass = hass
        self.config = validate(config)
        self.requests = {charger["id"]: 0 for charger in config["chargers"]}
        self.allowed = {charger["id"]: None for charger in config["chargers"]}
        self.charger_measurements = {charger["id"]: None for charger in config["chargers"]}
        self.applied_targets = None
        self.forwarded_requests = {}
        self.healthy = False
        self.status = "Not evaluated"
        self.entities = []
        self.lock = asyncio.Lock()
        self.closed = False

    def notify(self):
        for entity in self.entities:
            entity.async_write_ha_state()

    def measurement_reported_at(self):
        """Return last-report timestamps for configured measurement entities."""
        entity_ids = set()
        for node in self.config["nodes"]:
            entity_ids.update(node["sensors"].values())
            if node.get("power_sensor"):
                entity_ids.add(node["power_sensor"])
        for charger in self.config["chargers"]:
            entity_ids.update(charger["sensors"].values())
            if charger.get("power_sensor"):
                entity_ids.add(charger["power_sensor"])

        reported_at = {}
        for entity_id in entity_ids:
            state = self.hass.states.get(entity_id)
            if state is not None:
                timestamp = getattr(state, "last_reported", None) or state.last_updated
                reported_at[entity_id] = timestamp.isoformat()
        return reported_at

    @staticmethod
    def _last_reported(state):
        return getattr(state, "last_reported", None) or state.last_updated

    def read(self, entity_id, allow_negative=False):
        state = self.hass.states.get(entity_id)
        if state is None or state.state in ("unknown", "unavailable", "none", ""):
            raise ValueError("Missing or unavailable sensor: " + entity_id)
        age = (dt_util.utcnow() - self._last_reported(state)).total_seconds()
        if age > self.config.get("max_age", 60):
            raise ValueError("Stale sensor: " + entity_id)
        if state.attributes.get("unit_of_measurement") != "A":
            raise ValueError("Sensor must report amperes: " + entity_id)
        value = float(state.state)
        if not finite_number(value) or (value < 0 and not allow_negative):
            raise ValueError("Invalid sensor: " + entity_id)
        return value

    def read_power(self, entity_id, allow_negative=False):
        state = self.hass.states.get(entity_id)
        if state is None or state.state in ("unknown", "unavailable", "none", ""):
            raise ValueError("Missing or unavailable power sensor: " + entity_id)
        age = (dt_util.utcnow() - self._last_reported(state)).total_seconds()
        if age > self.config.get("max_age", 60):
            raise ValueError("Stale power sensor: " + entity_id)
        if state.attributes.get("unit_of_measurement") != "W":
            raise ValueError("Power sensor must report watts: " + entity_id)
        value = float(state.state)
        if not finite_number(value) or (value < 0 and not allow_negative):
            raise ValueError("Invalid power sensor: " + entity_id)
        return value

    def read_charger_measurements(self, charger):
        """Use zero for unusable charger readings so node load is not understated."""
        measurements = {}
        assumed_zero = []
        for phase, entity_id in charger["sensors"].items():
            try:
                measurements[phase] = self.read(entity_id)
            except ValueError as error:
                measurements[phase] = 0
                assumed_zero.append(phase)
                _LOGGER.warning(
                    "Cannot use charger measurement %s for %s (%s); assuming 0 A conservatively",
                    entity_id,
                    charger["id"],
                    error,
                )
        return measurements, assumed_zero

    def read_charger_power(self, charger):
        """Use zero for unusable charger power so node load is not understated."""
        entity_id = charger.get("power_sensor")
        if entity_id is None:
            return 0, None
        try:
            return self.read_power(entity_id), None
        except ValueError as error:
            _LOGGER.warning(
                "Cannot use charger power measurement %s for %s (%s); assuming 0 W conservatively",
                entity_id,
                charger["id"],
                error,
            )
            return 0, str(error)

    async def command(self, entity_id, value):
        state = self.hass.states.get(entity_id)
        if state is None or state.state in ("unknown", "unavailable", "none", ""):
            raise ValueError("Missing or unavailable output: " + entity_id)
        domain = entity_id.split(".", 1)[0]
        if domain == "number":
            await self.hass.services.async_call("number", "set_value", {"entity_id": entity_id, "value": value}, blocking=True)
        elif domain == "switch":
            await self.hass.services.async_call("switch", "turn_on" if value else "turn_off", {"entity_id": entity_id}, blocking=True)
        else:
            raise ValueError("Unsupported output entity")

    async def stop_all(self):
        """Attempt every stop, even if an earlier stop fails."""
        failed = []
        for charger in self.config["chargers"]:
            try:
                await self.command(charger["enable"], False)
            except Exception:
                failed.append(charger["id"])
                _LOGGER.exception("Cannot stop charger %s", charger["id"])
        # A service call is not a physical acknowledgement.
        self.applied_targets = None
        self.forwarded_requests = {}
        if failed:
            raise RuntimeError("Cannot stop chargers: " + ", ".join(failed))

    async def set_minimum_current_fallback(self):
        """Attempt the minimum limit without exceeding each external request."""
        sent = []
        skipped = []
        failed = []
        for charger in self.config["chargers"]:
            charger_id = charger["id"]
            minimum = charger.get("min_amp", 6)
            if minimum > self.requests[charger_id]:
                skipped.append(charger_id)
                _LOGGER.warning(
                    "Minimum-current fallback skipped for %s: request is below min_amp",
                    charger_id,
                )
                continue
            try:
                await self.command(charger["output"], minimum)
                sent.append(charger_id)
            except Exception:
                failed.append(charger_id)
                _LOGGER.exception("Minimum-current fallback failed for %s", charger_id)

        details = []
        if sent:
            details.append("minimum-current command sent: " + ", ".join(sent))
        if skipped:
            details.append("minimum-current fallback skipped below request: " + ", ".join(skipped))
        if failed:
            details.append("minimum-current command failed: " + ", ".join(failed))
        return "; ".join(details)

    async def shutdown(self):
        async with self.lock:
            self.closed = True
            self.healthy = False
            self.status = "Stopped"
            self.allowed = {charger["id"]: None for charger in self.config["chargers"]}
            try:
                await self.stop_all()
            except Exception as error:
                self.status = "ERROR: " + str(error)
                _LOGGER.exception("DLM shutdown failed")
            self.notify()

    async def run(self):
        async with self.lock:
            if self.closed:
                return
            self.allowed = {charger["id"]: None for charger in self.config["chargers"]}
            self.charger_measurements = {charger["id"]: None for charger in self.config["chargers"]}
            try:
                requests = self.requests.copy()
                nodes = [
                    Node(node["id"], node.get("parent"), node["limits"],
                         {phase: self.read(entity, allow_negative=True) for phase, entity in node["sensors"].items()},
                         node.get("max_power_w"),
                         self.read_power(node["power_sensor"], allow_negative=True)
                         if node.get("max_power_w") is not None else None)
                    for node in self.config["nodes"]
                ]
                chargers = []
                measurement_fallbacks = []
                power_fallbacks = []
                power_limited_nodes = {
                    node["id"] for node in self.config["nodes"] if node.get("max_power_w") is not None
                }
                parents = {node["id"]: node.get("parent") for node in self.config["nodes"]}
                for charger in self.config["chargers"]:
                    inferred_phases = not charger["phases"]
                    if inferred_phases:
                        power_entity = charger["power_sensor"]
                        actual_power = self.read_power(power_entity)
                        phases, actual = infer_phase_currents(
                            actual_power,
                            charger.get("phase_switch_threshold_w", 4000),
                        )
                        assumed_zero = []
                        self.charger_measurements[charger["id"]] = {
                            "phases": phases,
                            "values": actual,
                            "estimated": True,
                        }
                    else:
                        phases = tuple(charger["phases"])
                        actual, assumed_zero = self.read_charger_measurements(charger)
                    allocation_request = (
                        charger.get("max_amp", 16)
                        if charger["mode"] == "separate_limit"
                        else requests[charger["id"]]
                    )
                    actual_power = 0
                    power_node = charger["node"]
                    while power_node is not None and power_node not in power_limited_nodes:
                        power_node = parents[power_node]
                    if not inferred_phases and power_node is not None:
                        actual_power, power_error = self.read_charger_power(charger)
                        if power_error:
                            power_fallbacks.append(charger["id"])
                    if assumed_zero:
                        measurement_fallbacks.append(
                            charger["id"] + " (" + ", ".join(phase.upper() for phase in assumed_zero) + ")"
                        )
                    chargers.append(
                        Charger(
                            charger["id"],
                            charger["node"],
                            phases,
                            allocation_request,
                            actual,
                            charger.get("min_amp", 6),
                            charger.get("max_amp", 16),
                            charger.get("priority", 1),
                            actual_power,
                        )
                    )
                targets = allocate(nodes, chargers, self.config.get("margin", 1))
                forwarded = {
                    charger["id"]: min(requests[charger["id"]], charger.get("max_amp", 16))
                    for charger in self.config["chargers"]
                    if charger["mode"] == "separate_limit"
                }
                self.allowed = targets
                if targets != self.applied_targets or forwarded != self.forwarded_requests:
                    await self.stop_all()
                    for charger in self.config["chargers"]:
                        target = targets[charger["id"]]
                        if charger["mode"] == "separate_limit":
                            await self.command(charger["requested_output"], forwarded[charger["id"]])
                            await self.command(charger["output"], target)
                            if forwarded[charger["id"]] > 0 and target > 0:
                                await self.command(charger["enable"], True)
                        elif target > 0:
                            await self.command(charger["output"], target)
                            await self.command(charger["enable"], True)
                self.applied_targets = targets
                self.forwarded_requests = forwarded
                self.healthy = True
                self.status = "Running"
                if measurement_fallbacks:
                    self.status += "; 0 A assumed for charger sensors: " + "; ".join(measurement_fallbacks)
                if power_fallbacks:
                    self.status += "; 0 W assumed for charger power sensors: " + "; ".join(power_fallbacks)
            except Exception as error:
                self.healthy = False
                self.status = "ERROR: " + str(error)
                _LOGGER.exception("DLM safety stop")
                try:
                    await self.stop_all()
                except Exception as stop_error:
                    self.status += "; stop failed: " + str(stop_error)
                fallback_status = await self.set_minimum_current_fallback()
                if fallback_status:
                    self.status += "; " + fallback_status
            self.notify()
