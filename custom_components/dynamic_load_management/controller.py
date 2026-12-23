"""Configuration validation and Home Assistant controller."""

import asyncio
import logging

from homeassistant.util import dt as dt_util

from .core import PHASES, Charger, Node, allocate, allocate_maximum, finite_number, infer_phase_currents

_LOGGER = logging.getLogger(__name__)


def validate(config):
    """Validate the topology before storing or using it."""
    if not isinstance(config, dict):
        raise ValueError("Invalid configuration")
    if not isinstance(config.get("chargers"), list):
        raise ValueError("At least one node and a charger list are required")
    config = dict(config)
    config["chargers"] = [dict(charger) if isinstance(charger, dict) else charger for charger in config.get("chargers", [])]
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
    charger_ids, outputs, action_entities = set(), set(), set()
    for charger in chargers:
        if not isinstance(charger, dict):
            raise ValueError("Invalid charger")
        for legacy_key in ("enable", "mode_output", "pause_mode", "active_mode"):
            charger.pop(legacy_key, None)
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
        feedback_source = charger.get("feedback_source", "current" if phases else "power")
        if feedback_source not in ("current", "power"):
            raise ValueError("Invalid charger feedback source")
        if feedback_source == "current" and not phases:
            raise ValueError("Current feedback requires selected charger phases")
        if feedback_source == "power" and power_sensor is None:
            raise ValueError("Power feedback requires a charger power sensor")
        feedback_tolerance = charger.get(
            "feedback_tolerance_a" if feedback_source == "current" else "feedback_tolerance_w",
            0.5 if feedback_source == "current" else 50,
        )
        if not finite_number(feedback_tolerance) or feedback_tolerance < 0:
            raise ValueError("Invalid charger feedback tolerance")
        if charger.get("mode") not in ("forward", "separate_limit"):
            raise ValueError("Invalid output mode")
        configured = [(charger["output"], "number")]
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
        control_type = charger.get("control_type", "none")
        if control_type not in ("none", "button", "select", "switch"):
            raise ValueError("Invalid charger control type")
        if control_type != "none":
            domain = control_type
            pause_entity, resume_entity = charger.get("pause_entity"), charger.get("resume_entity")
            for entity in set((pause_entity, resume_entity)):
                if (
                    not isinstance(entity, str)
                    or not entity.startswith(domain + ".")
                    or len(entity) <= len(domain) + 1
                    or entity in action_entities
                ):
                    raise ValueError("Invalid or duplicate charger control entity")
                action_entities.add(entity)
            if control_type == "button" and pause_entity == resume_entity:
                raise ValueError("Pause and resume buttons must be different entities")
            if control_type == "select":
                pause_option, resume_option = charger.get("pause_option"), charger.get("resume_option")
                if (
                    not isinstance(pause_option, str)
                    or not pause_option.strip()
                    or not isinstance(resume_option, str)
                    or not resume_option.strip()
                    or pause_option == resume_option
                ):
                    raise ValueError("Invalid charger select options")
    for name, default, minimum in (
        ("margin", 1, 0),
        ("interval", 5, 1),
        ("max_age", 60, 1),
        ("confirmation_duration_s", 10, 1),
        ("confirmation_timeout_s", 120, 1),
    ):
        value = config.get(name, default)
        if not finite_number(value) or value < minimum:
            raise ValueError("Invalid " + name)
    if config.get("confirmation_timeout_s", 120) < config.get("confirmation_duration_s", 10):
        raise ValueError("Confirmation timeout must be at least the confirmation duration")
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
        self.maximum_allowed = {charger["id"]: None for charger in config["chargers"]}
        self.charger_measurements = {charger["id"]: None for charger in config["chargers"]}
        self.charger_control_states = {
            charger["id"]: {"state": "not_evaluated"} for charger in config["chargers"]
        }
        self.applied_targets = None
        self.forwarded_requests = {}
        self.pending_confirmations = {}
        self.paused_by_dlm = set()
        self.control_initialized = set()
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

    def read_output_current(self, entity_id):
        """Read a current number output so reductions can precede increases."""
        state = self.hass.states.get(entity_id)
        if state is None or state.state in ("unknown", "unavailable", "none", ""):
            raise ValueError("Missing or unavailable output: " + entity_id)
        value = float(state.state)
        if not finite_number(value) or value < 0:
            raise ValueError("Invalid current output: " + entity_id)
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

    def read_confirmation_feedback(self, charger):
        """Read the selected physical feedback source without a success-shaped fallback."""
        source = charger.get("feedback_source", "current" if charger["phases"] else "power")
        if source == "current":
            return {
                "source": "current",
                "values": {phase: self.read(entity_id) for phase, entity_id in charger["sensors"].items()},
                "phases": tuple(charger["phases"]),
            }
        power = self.read_power(charger["power_sensor"])
        phases = tuple(charger["phases"])
        if not phases:
            phases, _ = infer_phase_currents(
                power,
                charger.get("phase_switch_threshold_w", 4000),
            )
        return {"source": "power", "value": power, "phases": phases}

    def feedback_within_target(self, charger, feedback, target):
        """Return whether fresh measured draw is within the commanded current ceiling."""
        if feedback is None:
            return None
        if feedback["source"] == "current":
            tolerance = charger.get("feedback_tolerance_a", 0.5)
            return all(value <= target + tolerance for value in feedback["values"].values())
        tolerance = charger.get("feedback_tolerance_w", 50)
        allowed_power = target * 230 * len(feedback["phases"]) + tolerance
        return feedback["value"] <= allowed_power

    def update_confirmation_states(self, targets, baseline_targets, feedback, feedback_errors):
        """Track measured reductions and report which targets still hold shared capacity."""
        now = dt_util.utcnow()
        pending = set()
        confirmation_duration = self.config.get("confirmation_duration_s", 10)
        confirmation_timeout = self.config.get("confirmation_timeout_s", 120)

        for charger in self.config["chargers"]:
            charger_id = charger["id"]
            target = targets[charger_id]
            measured_within = self.feedback_within_target(
                charger,
                feedback.get(charger_id),
                target,
            )
            previous = baseline_targets[charger_id]
            needs_confirmation = (
                target < previous
                or measured_within is False
                or (target == 0 and measured_within is None)
            )
            state = self.pending_confirmations.get(charger_id)
            if state is not None or needs_confirmation:
                if state is None or state["target"] != target:
                    state = {"target": target, "started_at": now, "below_since": None}
                    self.pending_confirmations[charger_id] = state
                if measured_within:
                    if state["below_since"] is None:
                        state["below_since"] = now
                    elapsed_below = (now - state["below_since"]).total_seconds()
                    if elapsed_below >= confirmation_duration:
                        self.pending_confirmations.pop(charger_id, None)
                        final_state = "stopped_confirmed" if target == 0 else "reduction_confirmed"
                        self.charger_control_states[charger_id] = {
                            "state": final_state,
                            "target": target,
                            "feedback": feedback.get(charger_id),
                        }
                        continue
                else:
                    state["below_since"] = None

                pending.add(charger_id)
                timed_out = (now - state["started_at"]).total_seconds() >= confirmation_timeout
                if timed_out:
                    status = "confirmation_timeout"
                elif measured_within is None:
                    status = "feedback_unavailable"
                elif measured_within:
                    status = "confirming_reduction"
                elif target == 0:
                    status = "stopping"
                else:
                    status = "confirming_reduction"
                self.charger_control_states[charger_id] = {
                    "state": status,
                    "target": target,
                    "feedback": feedback.get(charger_id),
                    "error": feedback_errors.get(charger_id),
                }
                continue

            if measured_within is None:
                status = "feedback_unavailable"
            elif target == 0:
                status = "stopped_confirmed"
            elif self.feedback_within_target(charger, feedback[charger_id], 0):
                status = "awaiting_vehicle"
            else:
                status = "within_limit"
            self.charger_control_states[charger_id] = {
                "state": status,
                "target": target,
                "feedback": feedback.get(charger_id),
                "error": feedback_errors.get(charger_id),
            }
        return pending

    async def command(self, entity_id, value):
        state = self.hass.states.get(entity_id)
        if state is None or state.state in ("unknown", "unavailable", "none", ""):
            raise ValueError("Missing or unavailable output: " + entity_id)
        domain = entity_id.split(".", 1)[0]
        if domain == "number":
            await self.hass.services.async_call("number", "set_value", {"entity_id": entity_id, "value": value}, blocking=True)
        else:
            raise ValueError("Unsupported output entity")

    async def control_action(self, charger, action):
        """Call a configured manufacturer-independent Home Assistant pause/resume action."""
        control_type = charger.get("control_type", "none")
        if control_type == "none":
            return
        entity_id = charger[f"{action}_entity"]
        state = self.hass.states.get(entity_id)
        if state is None or state.state in ("unknown", "unavailable", "none", ""):
            raise ValueError("Missing or unavailable charger control entity: " + entity_id)
        if control_type == "button":
            domain, service = "button", "press"
            data = {"entity_id": entity_id}
        elif control_type == "select":
            domain, service = "select", "select_option"
            data = {
                "entity_id": entity_id,
                "option": charger[f"{action}_option"],
            }
        elif control_type == "switch":
            domain = "switch"
            service = "turn_off" if action == "pause" else "turn_on"
            data = {"entity_id": entity_id}
        else:
            raise ValueError("Unsupported charger control type")
        await self.hass.services.async_call(domain, service, data, blocking=True)

    async def set_zero_current(self):
        """Attempt to set every charger current output to zero."""
        failed = []
        for charger in self.config["chargers"]:
            action_succeeded = False
            if charger.get("control_type", "none") != "none":
                try:
                    await self.control_action(charger, "pause")
                    self.paused_by_dlm.add(charger["id"])
                    self.control_initialized.add(charger["id"])
                    action_succeeded = True
                except Exception:
                    failed.append(charger["id"])
                    _LOGGER.exception("Cannot pause charger %s", charger["id"])
            output_state = self.hass.states.get(charger["output"])
            output_minimum = output_state.attributes.get("min", 0) if output_state is not None else 0
            if (
                action_succeeded
                and finite_number(output_minimum)
                and output_minimum > 0
            ):
                continue
            try:
                await self.command(charger["output"], 0)
            except Exception:
                failed.append(charger["id"])
                _LOGGER.exception("Cannot set zero current for charger %s", charger["id"])
        self.applied_targets = None
        self.forwarded_requests = {}
        if failed:
            raise RuntimeError("Cannot set zero current for chargers: " + ", ".join(failed))

    async def shutdown(self):
        async with self.lock:
            self.closed = True
            self.healthy = False
            self.status = "Stopped"
            self.allowed = {charger["id"]: None for charger in self.config["chargers"]}
            self.maximum_allowed = {charger["id"]: None for charger in self.config["chargers"]}
            try:
                await self.set_zero_current()
            except Exception as error:
                self.status = "ERROR: " + str(error)
                _LOGGER.exception("DLM shutdown failed")
            self.notify()

    async def run(self):
        async with self.lock:
            if self.closed:
                return
            self.allowed = {charger["id"]: None for charger in self.config["chargers"]}
            self.maximum_allowed = {charger["id"]: None for charger in self.config["chargers"]}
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
                feedback = {}
                feedback_errors = {}
                power_limited_nodes = {
                    node["id"] for node in self.config["nodes"] if node.get("max_power_w") is not None
                }
                parents = {node["id"]: node.get("parent") for node in self.config["nodes"]}
                for charger in self.config["chargers"]:
                    try:
                        feedback[charger["id"]] = self.read_confirmation_feedback(charger)
                    except ValueError as error:
                        feedback[charger["id"]] = None
                        feedback_errors[charger["id"]] = str(error)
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
                maximum_targets = allocate_maximum(nodes, chargers, self.config.get("margin", 1))
                forwarded = {
                    charger["id"]: min(requests[charger["id"]], charger.get("max_amp", 16))
                    for charger in self.config["chargers"]
                    if charger["mode"] == "separate_limit"
                }
                if self.applied_targets is None:
                    baseline_targets = {
                        charger["id"]: self.read_output_current(charger["output"])
                        for charger in self.config["chargers"]
                    }
                else:
                    baseline_targets = dict(self.applied_targets)

                pending = self.update_confirmation_states(
                    targets,
                    baseline_targets,
                    feedback,
                    feedback_errors,
                )
                effective_targets = {
                    charger_id: min(target, baseline_targets[charger_id])
                    if pending and target > baseline_targets[charger_id]
                    else target
                    for charger_id, target in targets.items()
                }
                self.allowed = effective_targets
                self.maximum_allowed = {
                    charger_id: min(target, baseline_targets[charger_id])
                    if pending and target > baseline_targets[charger_id]
                    else target
                    for charger_id, target in maximum_targets.items()
                }

                for charger in self.config["chargers"]:
                    charger_id = charger["id"]
                    if (
                        effective_targets[charger_id] == 0
                        and charger.get("control_type", "none") != "none"
                        and charger_id not in self.paused_by_dlm
                        and (
                            baseline_targets[charger_id] > 0
                            or self.feedback_within_target(charger, feedback.get(charger_id), 0) is not True
                        )
                    ):
                        await self.control_action(charger, "pause")
                        self.paused_by_dlm.add(charger_id)
                        self.control_initialized.add(charger_id)

                output_changes = [
                    (target > baseline_targets[charger["id"]], charger, target)
                    for charger in self.config["chargers"]
                    if (target := effective_targets[charger["id"]]) != baseline_targets[charger["id"]]
                ]
                written_outputs = set()
                for increasing, charger, target in sorted(output_changes, key=lambda change: change[0]):
                    charger_id = charger["id"]
                    if not increasing and target == 0:
                        output_state = self.hass.states.get(charger["output"])
                        output_minimum = (
                            output_state.attributes.get("min", 0)
                            if output_state is not None
                            else 0
                        )
                        if not (
                            charger.get("control_type", "none") != "none"
                            and finite_number(output_minimum)
                            and output_minimum > 0
                        ):
                            await self.command(charger["output"], target)
                            written_outputs.add(charger_id)
                    else:
                        await self.command(charger["output"], target)
                        written_outputs.add(charger_id)

                for charger in self.config["chargers"]:
                    charger_id = charger["id"]
                    target = effective_targets[charger_id]
                    has_request = requests[charger_id] >= charger.get("min_amp", 6)
                    if (
                        target > 0
                        and has_request
                        and charger.get("control_type", "none") != "none"
                        and (charger_id in self.paused_by_dlm or charger_id not in self.control_initialized)
                    ):
                        if charger_id not in written_outputs:
                            await self.command(charger["output"], target)
                        await self.control_action(charger, "resume")
                        self.paused_by_dlm.discard(charger_id)
                        self.control_initialized.add(charger_id)

                for charger in self.config["chargers"]:
                    charger_id = charger["id"]
                    if charger["mode"] == "separate_limit":
                        await self.command(charger["requested_output"], forwarded[charger_id])

                self.applied_targets = effective_targets
                self.forwarded_requests = forwarded
                timed_out = [
                    charger_id for charger_id in pending
                    if self.charger_control_states[charger_id]["state"] == "confirmation_timeout"
                ]
                self.healthy = not pending
                self.status = "Running"
                if pending:
                    if timed_out:
                        self.status = "ERROR: physical current reduction not confirmed: " + ", ".join(timed_out)
                    else:
                        self.status = "WAITING: physical current confirmation: " + ", ".join(sorted(pending))
                if measurement_fallbacks:
                    self.status += "; 0 A assumed for charger sensors: " + "; ".join(measurement_fallbacks)
                if power_fallbacks:
                    self.status += "; 0 W assumed for charger power sensors: " + "; ".join(power_fallbacks)
                if feedback_errors:
                    self.status += "; feedback unavailable: " + "; ".join(
                        charger_id for charger_id in feedback_errors
                    )
            except Exception as error:
                self.healthy = False
                self.status = "ERROR: " + str(error)
                _LOGGER.exception("DLM safety stop")
                try:
                    await self.set_zero_current()
                except Exception as pause_error:
                    self.status += "; zero-current command failed: " + str(pause_error)
            self.notify()
