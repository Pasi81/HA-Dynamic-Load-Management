"""Controller tests using a minimal Home Assistant service/state stub."""

import asyncio
from datetime import datetime, timedelta, timezone
import importlib.util
from pathlib import Path
import sys
import types
import unittest

ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "dynamic_load_management"
package = types.ModuleType("dlm_test")
package.__path__ = [str(ROOT)]
sys.modules["dlm_test"] = package
homeassistant = types.ModuleType("homeassistant")
util = types.ModuleType("homeassistant.util")
util.dt = types.SimpleNamespace(utcnow=lambda: datetime.now(timezone.utc))
homeassistant.util = util
sys.modules["homeassistant"] = homeassistant
sys.modules["homeassistant.util"] = util
spec = importlib.util.spec_from_file_location("dlm_test.controller", ROOT / "controller.py")
controller_module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = controller_module
spec.loader.exec_module(controller_module)


def config(mode="forward"):
    charger = {
        "id": "car", "node": "root", "phases": ["l1"],
        "sensors": {"l1": "sensor.car"}, "mode": mode,
        "output": "number.limit",
    }
    if mode == "separate_limit":
        charger["requested_output"] = "number.request"
    return {
        "nodes": [{"id": "root", "limits": dict.fromkeys(("l1", "l2", "l3"), 10),
                   "sensors": {phase: f"sensor.{phase}" for phase in ("l1", "l2", "l3")}}],
        "chargers": [charger], "margin": 1,
    }


def power_config():
    topology = config()
    topology["nodes"][0].update({"max_power_w": 4000, "power_sensor": "sensor.root_power"})
    topology["nodes"][0]["limits"] = dict.fromkeys(("l1", "l2", "l3"), 32)
    topology["chargers"][0]["power_sensor"] = "sensor.car_power"
    return topology


def inferred_phase_config():
    topology = power_config()
    charger = topology["chargers"][0]
    charger["phases"] = []
    charger["sensors"] = {}
    charger["phase_switch_threshold_w"] = 4000
    return topology


def controlled_config(control_type="button"):
    topology = config()
    charger = topology["chargers"][0]
    charger.update({
        "control_type": control_type,
        "pause_entity": f"{control_type}.pause",
        "resume_entity": f"{control_type}.pause" if control_type == "select" else f"{control_type}.resume",
    })
    if control_type == "select":
        charger["pause_option"] = "Nicht laden"
        charger["resume_option"] = "Laden"
    return topology


def battery_config():
    topology = config()
    topology["nodes"][0]["limits"] = dict.fromkeys(("l1", "l2", "l3"), 10)
    topology["batteries"] = [{
        "id": "storage",
        "node": "root",
        "phases": ["l1", "l2", "l3"],
        "power_sensor": "sensor.battery_power",
        "charge_power_sign": 1,
        "min_charge_power_w": 690,
        "max_charge_power_w": 11040,
        "feedback_tolerance_w": 50,
        "priority": 1,
        "output": "number.battery_limit",
    }]
    return topology


def eos_battery_config():
    topology = battery_config()
    topology["batteries"][0].update({
        "request_source": "eos",
        "instruction_entity": "sensor.eos_storage",
        "instruction_max_age_s": 3600,
    })
    return topology


class Services:
    def __init__(self):
        self.calls = []
        self.fail_zero = False

    async def async_call(self, domain, service, data, blocking):
        self.calls.append((domain, service, data))
        if self.fail_zero and service == "set_value" and data["value"] == 0:
            raise RuntimeError("offline")


def hass():
    now = datetime.now(timezone.utc)
    states = {
        f"sensor.{phase}": types.SimpleNamespace(
            state="0", last_updated=now, last_reported=now, attributes={"unit_of_measurement": "A"}
        )
        for phase in ("l1", "l2", "l3", "car")
    }
    for entity, state in (("number.limit", "0"), ("number.request", "0")):
        states[entity] = types.SimpleNamespace(state=state, last_updated=now, last_reported=now, attributes={})
    for entity in ("sensor.root_power", "sensor.car_power", "sensor.battery_power"):
        states[entity] = types.SimpleNamespace(
            state="0", last_updated=now, last_reported=now, attributes={"unit_of_measurement": "W"}
        )
    states["number.battery_limit"] = types.SimpleNamespace(
        state="0", last_updated=now, last_reported=now, attributes={"unit_of_measurement": "W"}
    )
    states["sensor.eos_storage"] = types.SimpleNamespace(
        state="IDLE", last_updated=now, last_reported=now, attributes={}
    )
    return types.SimpleNamespace(states=states, services=Services())


class ControllerTests(unittest.IsolatedAsyncioTestCase):
    async def test_empty_phase_selection_infers_current_from_power(self):
        instance = hass()
        instance.states["sensor.car_power"].state = "2300"
        controller = controller_module.Controller(instance, inferred_phase_config())
        controller.requests["car"] = 16

        await controller.run()

        self.assertTrue(controller.healthy)
        self.assertEqual(controller.charger_measurements["car"], {
            "phases": ("l1",),
            "values": {"l1": 10},
            "estimated": True,
        })

    async def test_inferred_phases_change_at_configured_threshold(self):
        for power, expected in ((3999, ("l1",)), (4000, ("l1", "l2", "l3"))):
            with self.subTest(power=power):
                instance = hass()
                instance.states["sensor.car_power"].state = str(power)
                controller = controller_module.Controller(instance, inferred_phase_config())

                await controller.run()

                self.assertEqual(controller.charger_measurements["car"]["phases"], expected)

    async def test_unavailable_power_fails_closed_for_inferred_phases(self):
        instance = hass()
        instance.states["sensor.car_power"].state = "unavailable"
        controller = controller_module.Controller(instance, inferred_phase_config())

        with self.assertLogs("dlm_test.controller", level="ERROR"):
            await controller.run()

        self.assertFalse(controller.healthy)
        self.assertIsNone(controller.allowed["car"])
        self.assertIsNone(controller.charger_measurements["car"])

    async def test_unchanged_measurement_is_fresh_when_recently_reported(self):
        instance = hass()
        instance.states["sensor.l1"].last_updated -= timedelta(minutes=2)
        controller = controller_module.Controller(instance, config())
        controller.requests["car"] = 16

        await controller.run()

        self.assertTrue(controller.healthy)
        self.assertEqual(controller.allowed, {"car": 9})

    def test_explicit_measurement_age_remains_configurable(self):
        instance = hass()
        instance.states["sensor.l1"].last_updated -= timedelta(seconds=30)
        instance.states["sensor.l1"].last_reported -= timedelta(seconds=30)
        topology = config()
        topology["max_age"] = 10
        controller = controller_module.Controller(instance, topology)

        with self.assertRaisesRegex(ValueError, "Stale sensor"):
            controller.read("sensor.l1", allow_negative=True)

    async def test_current_output_receives_allocated_target(self):
        instance = hass()
        controller = controller_module.Controller(instance, config())
        controller.requests["car"] = 16
        await controller.run()
        self.assertEqual(controller.allowed, {"car": 9})
        self.assertEqual(
            [(call[0], call[1], call[2]) for call in instance.services.calls],
            [("number", "set_value", {"entity_id": "number.limit", "value": 9})],
        )

    async def test_battery_charge_power_is_limited_with_shared_phase_capacity(self):
        instance = hass()
        controller = controller_module.Controller(instance, battery_config())
        controller.requests["storage"] = 11040

        await controller.run()

        self.assertEqual(controller.allowed, {"car": 0, "storage": 6210})
        self.assertEqual(controller.maximum_allowed["storage"], 690)
        self.assertEqual(
            instance.services.calls,
            [("number", "set_value", {"entity_id": "number.battery_limit", "value": 6210})],
        )

    async def test_eos_forced_charge_request_is_allocated_and_forwarded(self):
        instance = hass()
        instance.states["sensor.eos_storage"].state = "forced_charge"
        instance.states["sensor.eos_storage"].attributes["operation_mode_factor"] = 0.5
        controller = controller_module.Controller(instance, eos_battery_config())

        await controller.run()

        self.assertTrue(controller.healthy)
        self.assertEqual(controller.allowed["storage"], 5520)
        self.assertEqual(
            controller.eos_instructions["storage"]["requested_charge_power_w"],
            5520,
        )
        self.assertEqual(
            instance.services.calls,
            [("number", "set_value", {"entity_id": "number.battery_limit", "value": 5520})],
        )

    async def test_eos_charge_modes_do_not_misread_discharge_factor(self):
        instance = hass()
        controller = controller_module.Controller(instance, eos_battery_config())
        battery = controller.config["batteries"][0]
        instruction = instance.states["sensor.eos_storage"]

        instruction.state = "SELF_CONSUMPTION"
        instruction.attributes["operation_mode_factor"] = 0.1
        request, _ = controller.read_eos_charge_request(battery)
        self.assertEqual(request, 11040)

        instruction.attributes["pv_charge_limit_w"] = 4000
        request, _ = controller.read_eos_charge_request(battery)
        self.assertEqual(request, 4000)

        instruction.state = "IDLE"
        request, _ = controller.read_eos_charge_request(battery)
        self.assertEqual(request, 0)

    async def test_repeated_report_does_not_refresh_old_eos_instruction(self):
        instance = hass()
        state = instance.states["sensor.eos_storage"]
        state.state = "non_export"
        state.last_updated -= timedelta(hours=2)
        controller = controller_module.Controller(instance, eos_battery_config())
        with self.assertLogs("dlm_test.controller", level="ERROR"):
            await controller.run()
        self.assertIn("Stale EOS", controller.status)
        state.attributes["generated_at"] = state.last_reported.isoformat()
        await controller.run()
        self.assertEqual(controller.allowed["storage"], 6210)
        state.attributes["generated_at"] = state.last_updated.isoformat()
        with self.assertLogs("dlm_test.controller", level="ERROR"):
            await controller.run()
        self.assertIsNone(controller.eos_instructions["storage"])
        self.assertEqual(instance.services.calls[-1][2], {"entity_id": "number.battery_limit", "value": 0})

    async def test_stale_or_invalid_eos_instruction_fails_closed(self):
        for mode, attributes, stale in (
            ("UNKNOWN_MODE", {}, False),
            ("FORCED_CHARGE", {}, False),
            ("FORCED_CHARGE", {"operation_mode_factor": 1.1}, False),
            ("NON_EXPORT", {"generated_at": "invalid"}, False),
            ("NON_EXPORT", {"pv_charge_limit_w": -1}, False),
            ("NON_EXPORT", {}, True),
        ):
            with self.subTest(mode=mode, stale=stale):
                instance = hass()
                state = instance.states["sensor.eos_storage"]
                state.state = mode
                state.attributes.update(attributes)
                if stale:
                    state.last_reported -= timedelta(hours=2)
                controller = controller_module.Controller(instance, eos_battery_config())

                with self.assertLogs("dlm_test.controller", level="ERROR"):
                    await controller.run()

                self.assertFalse(controller.healthy)
                self.assertIsNone(controller.allowed["storage"])

    async def test_battery_discharge_is_not_counted_as_available_capacity(self):
        instance = hass()
        instance.states["sensor.battery_power"].state = "-6900"
        controller = controller_module.Controller(instance, battery_config())
        controller.requests["storage"] = 11040

        await controller.run()

        self.assertEqual(controller.allowed["storage"], 0)
        self.assertEqual(instance.services.calls, [])

    async def test_battery_allocation_respects_distribution_power_limit(self):
        instance = hass()
        topology = battery_config()
        topology["nodes"][0].update({"max_power_w": 5000, "power_sensor": "sensor.root_power"})
        topology["chargers"][0]["power_sensor"] = "sensor.car_power"
        topology["nodes"][0]["limits"] = dict.fromkeys(("l1", "l2", "l3"), 32)
        instance.states["sensor.root_power"].state = "3000"
        controller = controller_module.Controller(instance, topology)
        controller.requests["storage"] = 11040

        await controller.run()

        self.assertEqual(controller.allowed["storage"], 1380)

    async def test_battery_power_reduction_waits_for_fresh_feedback(self):
        instance = hass()
        instance.states["sensor.battery_power"].state = "6210"
        instance.states["number.battery_limit"].state = "6210"
        for phase in ("l1", "l2", "l3"):
            instance.states[f"sensor.{phase}"].state = "9"
        topology = battery_config()
        topology["confirmation_duration_s"] = 1
        controller = controller_module.Controller(instance, topology)

        await controller.run()

        self.assertEqual(controller.charger_control_states["storage"]["state"], "stopping")
        self.assertEqual(
            instance.services.calls,
            [("number", "set_value", {"entity_id": "number.battery_limit", "value": 0})],
        )

        instance.states["sensor.battery_power"].state = "0"
        for phase in ("l1", "l2", "l3"):
            instance.states[f"sensor.{phase}"].state = "0"
        await controller.run()
        controller.pending_confirmations["storage"]["below_since"] -= timedelta(seconds=2)
        await controller.run()

        self.assertEqual(controller.charger_control_states["storage"]["state"], "reduction_confirmed")

    async def test_current_reductions_are_sent_before_increases(self):
        instance = hass()
        instance.states["number.limit"].state = "6"
        instance.states["number.limit2"] = types.SimpleNamespace(
            state="16", last_updated=datetime.now(timezone.utc), last_reported=datetime.now(timezone.utc), attributes={}
        )
        instance.states["sensor.car2"] = types.SimpleNamespace(
            state="0", last_updated=datetime.now(timezone.utc), last_reported=datetime.now(timezone.utc),
            attributes={"unit_of_measurement": "A"},
        )
        topology = config()
        second = dict(topology["chargers"][0])
        second.update({"id": "car2", "output": "number.limit2", "sensors": {"l1": "sensor.car2"}, "priority": 2})
        topology["chargers"].append(second)
        controller = controller_module.Controller(instance, topology)
        controller.requests.update({"car": 16, "car2": 16})

        await controller.run()

        outputs = [
            (data["entity_id"], data["value"])
            for _, service, data in instance.services.calls
            if service == "set_value" and data["entity_id"].startswith("number.limit")
        ]
        self.assertEqual(outputs, [("number.limit2", 0)])
        self.assertEqual(controller.allowed, {"car": 6, "car2": 0})
        self.assertEqual(controller.charger_control_states["car2"]["state"], "confirming_reduction")

        controller.pending_confirmations["car2"]["below_since"] -= timedelta(seconds=10)
        await controller.run()

        outputs = [
            (data["entity_id"], data["value"])
            for _, service, data in instance.services.calls
            if service == "set_value" and data["entity_id"].startswith("number.limit")
        ]
        self.assertEqual(outputs, [("number.limit2", 0), ("number.limit", 9)])

    async def test_button_pause_holds_reallocation_until_feedback_confirms_reduction(self):
        instance = hass()
        instance.states["number.limit"].state = "6"
        for entity in ("button.pause", "button.resume"):
            instance.states[entity] = types.SimpleNamespace(
                state="2026-01-01T00:00:00+00:00",
                last_updated=datetime.now(timezone.utc),
                last_reported=datetime.now(timezone.utc),
                attributes={},
            )
        topology = controlled_config()
        topology["confirmation_duration_s"] = 1
        controller = controller_module.Controller(instance, topology)

        await controller.run()

        self.assertEqual(controller.charger_control_states["car"]["state"], "confirming_reduction")
        self.assertFalse(controller.healthy)
        self.assertEqual(
            [(domain, service, data) for domain, service, data in instance.services.calls],
            [
                ("button", "press", {"entity_id": "button.pause"}),
                ("number", "set_value", {"entity_id": "number.limit", "value": 0}),
            ],
        )

        controller.requests["car"] = 16
        await controller.run()
        self.assertEqual(controller.allowed["car"], 0)
        self.assertNotIn(
            ("button", "press", {"entity_id": "button.resume"}),
            instance.services.calls,
        )

        controller.pending_confirmations["car"]["below_since"] -= timedelta(seconds=2)
        await controller.run()

        self.assertEqual(controller.allowed["car"], 9)
        self.assertEqual(instance.services.calls[-2:], [
            ("number", "set_value", {"entity_id": "number.limit", "value": 9}),
            ("button", "press", {"entity_id": "button.resume"}),
        ])

    async def test_select_control_uses_configured_pause_and_resume_options(self):
        instance = hass()
        instance.states["select.pause"] = types.SimpleNamespace(
            state="Laden", last_updated=datetime.now(timezone.utc),
            last_reported=datetime.now(timezone.utc), attributes={},
        )
        topology = controlled_config("select")
        controller = controller_module.Controller(instance, topology)

        await controller.control_action(topology["chargers"][0], "pause")
        await controller.control_action(topology["chargers"][0], "resume")

        self.assertEqual(instance.services.calls, [
            ("select", "select_option", {"entity_id": "select.pause", "option": "Nicht laden"}),
            ("select", "select_option", {"entity_id": "select.pause", "option": "Laden"}),
        ])

    async def test_stale_feedback_keeps_released_capacity_locked(self):
        instance = hass()
        instance.states["number.limit"].state = "6"
        for entity in ("button.pause", "button.resume"):
            instance.states[entity] = types.SimpleNamespace(
                state="ready", last_updated=datetime.now(timezone.utc),
                last_reported=datetime.now(timezone.utc), attributes={},
            )
        instance.states["sensor.car"].last_reported -= timedelta(minutes=2)
        instance.states["sensor.car"].last_updated -= timedelta(minutes=2)
        controller = controller_module.Controller(instance, controlled_config())

        with self.assertLogs("dlm_test.controller", level="WARNING"):
            await controller.run()

        self.assertEqual(controller.allowed["car"], 0)
        self.assertEqual(controller.maximum_allowed["car"], 6)
        self.assertEqual(controller.charger_control_states["car"]["state"], "feedback_unavailable")
        self.assertIn("physical current confirmation", controller.status)

    async def test_power_feedback_confirms_stopped_state_using_watts(self):
        instance = hass()
        instance.states["number.limit"].state = "6"
        instance.states["sensor.car_power"].state = "100"
        topology = inferred_phase_config()
        topology["confirmation_duration_s"] = 1
        controller = controller_module.Controller(instance, topology)
        controller.requests["car"] = 0

        await controller.run()
        self.assertEqual(controller.charger_control_states["car"]["state"], "stopping")

        instance.states["sensor.car_power"].state = "40"
        instance.states["sensor.car_power"].last_reported = datetime.now(timezone.utc)
        await controller.run()
        self.assertEqual(controller.charger_control_states["car"]["state"], "confirming_reduction")

        controller.pending_confirmations["car"]["below_since"] -= timedelta(seconds=2)
        await controller.run()

        self.assertEqual(controller.charger_control_states["car"]["state"], "stopped_confirmed")
        self.assertTrue(controller.healthy)

    async def test_confirmation_timeout_keeps_increases_blocked(self):
        instance = hass()
        instance.states["number.limit"].state = "6"
        instance.states["sensor.car"].state = "6"
        topology = config()
        topology["confirmation_duration_s"] = 1
        topology["confirmation_timeout_s"] = 1
        controller = controller_module.Controller(instance, topology)
        controller.requests["car"] = 0

        await controller.run()
        controller.pending_confirmations["car"]["started_at"] -= timedelta(seconds=2)
        await controller.run()

        self.assertEqual(controller.charger_control_states["car"]["state"], "confirmation_timeout")
        self.assertIn("not confirmed", controller.status)
        self.assertFalse(controller.healthy)
        self.assertIn("car", controller.pending_confirmations)

    async def test_failed_zero_current_does_not_use_positive_fallback(self):
        instance = hass()
        instance.services.fail_zero = True
        controller = controller_module.Controller(instance, config())
        instance.states["sensor.l1"].state = "unavailable"
        with self.assertLogs("dlm_test.controller", level="ERROR"):
            await controller.run()
        self.assertFalse(controller.healthy)
        self.assertIsNone(controller.allowed["car"])
        self.assertIsNone(controller.maximum_allowed["car"])
        self.assertTrue(all(call[2]["value"] == 0 for call in instance.services.calls))

    async def test_errors_request_zero_current_without_positive_fallback(self):
        instance = hass()
        instance.states["sensor.l1"].state = "unavailable"
        controller = controller_module.Controller(instance, config())

        with self.assertLogs("dlm_test.controller", level="ERROR"):
            await controller.run()

        self.assertIsNone(controller.allowed["car"])
        self.assertEqual(
            [(domain, service, data) for domain, service, data in instance.services.calls],
            [("number", "set_value", {"entity_id": "number.limit", "value": 0})],
        )

    async def test_stale_or_wrong_unit_stops(self):
        for kind in ("stale", "unit"):
            with self.subTest(kind=kind):
                instance = hass()
                if kind == "stale":
                    instance.states["sensor.l1"].last_updated -= timedelta(minutes=2)
                    instance.states["sensor.l1"].last_reported -= timedelta(minutes=2)
                else:
                    instance.states["sensor.l1"].attributes["unit_of_measurement"] = "mA"
                controller = controller_module.Controller(instance, config())
                with self.assertLogs("dlm_test.controller", level="ERROR"):
                    await controller.run()
                self.assertFalse(controller.healthy)
                self.assertEqual(instance.services.calls[0][1], "set_value")

    async def test_negative_distribution_current_is_supported(self):
        instance = hass()
        instance.states["sensor.l1"].state = "-1.5"
        controller = controller_module.Controller(instance, config())
        controller.requests["car"] = 16

        await controller.run()

        self.assertTrue(controller.healthy)
        self.assertEqual(controller.allowed, {"car": 10})

    async def test_negative_charger_current_uses_conservative_zero(self):
        instance = hass()
        instance.states["sensor.car"].state = "-0.5"
        controller = controller_module.Controller(instance, config())
        controller.requests["car"] = 16

        with self.assertLogs("dlm_test.controller", level="WARNING"):
            await controller.run()

        self.assertTrue(controller.healthy)
        self.assertEqual(controller.allowed, {"car": 9})
        self.assertIn("0 A assumed for charger sensors: car (L1)", controller.status)

    async def test_unavailable_charger_measurement_still_calculates_maximum(self):
        instance = hass()
        instance.states["sensor.car"].state = "unavailable"
        topology = config()
        topology["nodes"][0]["limits"] = dict.fromkeys(("l1", "l2", "l3"), 32)
        controller = controller_module.Controller(instance, topology)
        controller.requests["car"] = 16

        with self.assertLogs("dlm_test.controller", level="WARNING"):
            await controller.run()

        self.assertTrue(controller.healthy)
        self.assertEqual(controller.allowed, {"car": 16})
        self.assertEqual(controller.maximum_allowed, {"car": 16})
        self.assertIn("0 A assumed for charger sensors: car (L1)", controller.status)

    async def test_shared_headroom_gives_each_requesting_charger_its_minimum_first(self):
        instance = hass()
        instance.states["sensor.l1"].state = "8"
        topology = config()
        topology["nodes"][0]["limits"] = dict.fromkeys(("l1", "l2", "l3"), 32)
        topology["chargers"] = []
        for charger_id, priority in (("first", 1), ("second", 2), ("third", 3)):
            sensor = f"sensor.{charger_id}"
            output = f"number.limit_{charger_id}"
            instance.states[sensor] = types.SimpleNamespace(
                state="0", last_updated=datetime.now(timezone.utc), last_reported=datetime.now(timezone.utc),
                attributes={"unit_of_measurement": "A"},
            )
            instance.states[output] = types.SimpleNamespace(
                state="0", last_updated=datetime.now(timezone.utc), last_reported=datetime.now(timezone.utc),
                attributes={},
            )
            topology["chargers"].append({
                "id": charger_id,
                "node": "root",
                "phases": ["l1"],
                "sensors": {"l1": sensor},
                "mode": "forward",
                "output": output,
                "priority": priority,
            })

        controller = controller_module.Controller(instance, topology)
        controller.requests.update({"first": 16, "second": 16, "third": 16})

        await controller.run()

        expected = {"first": 11, "second": 6, "third": 6}
        self.assertTrue(controller.healthy)
        self.assertEqual(controller.allowed, expected)
        self.assertEqual(controller.maximum_allowed, expected)

    async def test_stale_or_wrong_unit_charger_measurements_use_conservative_zero(self):
        for kind in ("stale", "unit"):
            with self.subTest(kind=kind):
                instance = hass()
                if kind == "stale":
                    instance.states["sensor.car"].last_updated -= timedelta(minutes=2)
                    instance.states["sensor.car"].last_reported -= timedelta(minutes=2)
                else:
                    instance.states["sensor.car"].attributes["unit_of_measurement"] = "mA"
                controller = controller_module.Controller(instance, config())
                controller.requests["car"] = 16

                with self.assertLogs("dlm_test.controller", level="WARNING"):
                    await controller.run()

                self.assertTrue(controller.healthy)
                self.assertEqual(controller.allowed, {"car": 9})

    async def test_separate_limit_can_exceed_zero_request_as_a_limit(self):
        instance = hass()
        controller = controller_module.Controller(instance, config("separate_limit"))

        await controller.run()

        self.assertTrue(controller.healthy)
        self.assertEqual(controller.requests["car"], 0)
        self.assertEqual(controller.allowed["car"], 9)
        self.assertEqual(controller.maximum_allowed["car"], 9)
        self.assertIn(
            ("number", "set_value", {"entity_id": "number.limit", "value": 9}),
            [(domain, service, data) for domain, service, data in instance.services.calls],
        )
        self.assertIn(
            ("number", "set_value", {"entity_id": "number.request", "value": 0}),
            [(domain, service, data) for domain, service, data in instance.services.calls],
        )

    async def test_separate_limit_does_not_raise_a_below_minimum_request(self):
        instance = hass()
        controller = controller_module.Controller(instance, config("separate_limit"))
        controller.requests["car"] = 5

        await controller.run()

        self.assertEqual(controller.allowed["car"], 9)
        self.assertIn(
            ("number", "set_value", {"entity_id": "number.request", "value": 5}),
            [(domain, service, data) for domain, service, data in instance.services.calls],
        )

    async def test_unavailable_output_fails_without_enabling(self):
        instance = hass()
        instance.states["number.limit"].state = "unavailable"
        controller = controller_module.Controller(instance, config())
        controller.requests["car"] = 16
        with self.assertLogs("dlm_test.controller", level="ERROR"):
            await controller.run()
        self.assertFalse(controller.healthy)
        self.assertNotIn("set_value", [call[1] for call in instance.services.calls])

    async def test_power_limit_caps_current_after_measured_base_load(self):
        instance = hass()
        instance.states["sensor.root_power"].state = "1000"
        controller = controller_module.Controller(instance, power_config())
        controller.requests["car"] = 16

        await controller.run()

        self.assertTrue(controller.healthy)
        self.assertEqual(controller.allowed, {"car": 13})

    async def test_charger_power_is_subtracted_from_distribution_measurement(self):
        instance = hass()
        instance.states["sensor.root_power"].state = "3500"
        instance.states["sensor.car_power"].state = "3000"
        controller = controller_module.Controller(instance, power_config())
        controller.requests["car"] = 16

        await controller.run()

        self.assertEqual(controller.allowed, {"car": 15})

    async def test_unavailable_charger_power_is_conservative(self):
        instance = hass()
        instance.states["sensor.root_power"].state = "3500"
        instance.states["sensor.car_power"].state = "unavailable"
        controller = controller_module.Controller(instance, power_config())
        controller.requests["car"] = 16

        with self.assertLogs("dlm_test.controller", level="WARNING"):
            await controller.run()

        self.assertTrue(controller.healthy)
        self.assertEqual(controller.allowed, {"car": 0})
        self.assertIn("0 W assumed for charger power sensors: car", controller.status)

    async def test_unavailable_distribution_power_fails_closed(self):
        instance = hass()
        instance.states["sensor.root_power"].state = "unavailable"
        controller = controller_module.Controller(instance, power_config())
        controller.requests["car"] = 16

        with self.assertLogs("dlm_test.controller", level="ERROR"):
            await controller.run()

        self.assertFalse(controller.healthy)
        self.assertIsNone(controller.allowed["car"])
        self.assertEqual(instance.services.calls[0][1], "set_value")

    async def test_stale_or_wrong_unit_distribution_power_fails_closed(self):
        for kind in ("stale", "unit"):
            with self.subTest(kind=kind):
                instance = hass()
                if kind == "stale":
                    instance.states["sensor.root_power"].last_updated -= timedelta(minutes=2)
                    instance.states["sensor.root_power"].last_reported -= timedelta(minutes=2)
                else:
                    instance.states["sensor.root_power"].attributes["unit_of_measurement"] = "kW"
                controller = controller_module.Controller(instance, power_config())
                controller.requests["car"] = 16

                with self.assertLogs("dlm_test.controller", level="ERROR"):
                    await controller.run()

                self.assertFalse(controller.healthy)
                self.assertIsNone(controller.allowed["car"])

    def test_reported_timestamp_map_includes_measurement_entities(self):
        instance = hass()
        topology = power_config()
        controller = controller_module.Controller(instance, topology)

        reported_at = controller.measurement_reported_at()

        self.assertIn("sensor.l1", reported_at)
        self.assertIn("sensor.root_power", reported_at)
        self.assertIn("sensor.car_power", reported_at)

    async def test_separate_request_updates_when_limit_unchanged(self):
        instance = hass()
        controller = controller_module.Controller(instance, config("separate_limit"))
        controller.requests["car"] = 12
        await controller.run()
        controller.requests["car"] = 14
        await controller.run()
        requests = [data["value"] for _, service, data in instance.services.calls
                    if service == "set_value" and data["entity_id"] == "number.request"]
        self.assertEqual(requests, [12, 14])
        self.assertEqual(controller.allowed["car"], 9)

    async def test_maximum_current_is_available_independently_of_request(self):
        instance = hass()
        controller = controller_module.Controller(instance, config())
        controller.requests["car"] = 6

        await controller.run()

        self.assertEqual(controller.allowed["car"], 6)
        self.assertEqual(controller.maximum_allowed["car"], 9)

    async def test_zero_target_is_written_to_current_number_entity(self):
        instance = hass()
        instance.states["number.limit"].state = "6"
        controller = controller_module.Controller(instance, config())

        await controller.run()

        self.assertEqual(controller.allowed["car"], 0)
        self.assertEqual(controller.maximum_allowed["car"], 6)
        self.assertIn(
            ("number", "set_value", {"entity_id": "number.limit", "value": 0}),
            [(domain, service, data) for domain, service, data in instance.services.calls],
        )

    async def test_shutdown_prevents_queued_restart(self):
        instance = hass()
        controller = controller_module.Controller(instance, config())
        await controller.shutdown()
        calls = len(instance.services.calls)
        controller.requests["car"] = 16
        await controller.run()
        self.assertEqual(len(instance.services.calls), calls)


class ValidationTests(unittest.TestCase):
    def test_control_profiles_validate_domains_and_select_options(self):
        self.assertEqual(
            controller_module.validate(controlled_config()),
            controlled_config(),
        )
        self.assertEqual(
            controller_module.validate(controlled_config("select")),
            controlled_config("select"),
        )

        topology = controlled_config()
        topology["chargers"][0]["resume_entity"] = "select.resume"
        with self.assertRaisesRegex(ValueError, "control entity"):
            controller_module.validate(topology)

        topology = controlled_config("select")
        topology["chargers"][0]["resume_option"] = topology["chargers"][0]["pause_option"]
        with self.assertRaisesRegex(ValueError, "select options"):
            controller_module.validate(topology)

    def test_confirmation_settings_require_valid_order_and_fresh_feedback(self):
        topology = config()
        topology["confirmation_duration_s"] = 20
        topology["confirmation_timeout_s"] = 10
        with self.assertRaisesRegex(ValueError, "Confirmation timeout"):
            controller_module.validate(topology)

        topology = config()
        topology["chargers"][0]["feedback_source"] = "power"
        with self.assertRaisesRegex(ValueError, "Power feedback"):
            controller_module.validate(topology)

    def test_empty_charger_phases_require_a_power_sensor_and_valid_threshold(self):
        topology = inferred_phase_config()
        self.assertEqual(controller_module.validate(topology), topology)

        topology["chargers"][0].pop("power_sensor")
        with self.assertRaisesRegex(ValueError, "power sensor"):
            controller_module.validate(topology)

        topology = inferred_phase_config()
        topology["chargers"][0]["phase_switch_threshold_w"] = 0
        with self.assertRaisesRegex(ValueError, "phase switch threshold"):
            controller_module.validate(topology)

    def test_display_names_are_optional_strings(self):
        topology = config()
        self.assertEqual(controller_module.validate(topology), topology)

        topology["nodes"][0]["display_name"] = "House"
        topology["chargers"][0]["display_name"] = "Car"
        self.assertEqual(controller_module.validate(topology), topology)

        topology["chargers"][0]["display_name"] = 42
        with self.assertRaises(ValueError):
            controller_module.validate(topology)

    def test_distribution_without_chargers_is_valid(self):
        topology = config()
        topology["chargers"] = []

        self.assertEqual(controller_module.validate(topology), topology)

    def test_duplicate_outputs_and_invalid_priority_rejected(self):
        topology = config("separate_limit")
        topology["chargers"][0]["requested_output"] = "number.limit"
        with self.assertRaises(ValueError):
            controller_module.validate(topology)
        topology = config()
        topology["chargers"][0]["priority"] = "high"
        with self.assertRaises(ValueError):
            controller_module.validate(topology)

    def test_legacy_enable_and_select_settings_are_removed(self):
        topology = config()
        topology["chargers"][0]["enable"] = "switch.legacy"
        topology["chargers"][0].update({
            "mode_output": "select.legacy",
            "pause_mode": "off",
            "active_mode": "smart",
        })

        validated = controller_module.validate(topology)

        self.assertNotIn("enable", validated["chargers"][0])
        self.assertNotIn("mode_output", validated["chargers"][0])
        self.assertNotIn("pause_mode", validated["chargers"][0])
        self.assertNotIn("active_mode", validated["chargers"][0])

    def test_power_limit_requires_distribution_and_charger_sensors(self):
        topology = power_config()
        self.assertEqual(controller_module.validate(topology), topology)

        topology["nodes"][0].pop("power_sensor")
        with self.assertRaisesRegex(ValueError, "power sensor"):
            controller_module.validate(topology)

        topology = power_config()
        topology["chargers"][0].pop("power_sensor")
        with self.assertRaisesRegex(ValueError, "power sensor"):
            controller_module.validate(topology)

    def test_power_sensor_cannot_be_reused_for_node_and_charger(self):
        topology = power_config()
        topology["chargers"][0]["power_sensor"] = topology["nodes"][0]["power_sensor"]

        with self.assertRaisesRegex(ValueError, "Duplicate power sensor"):
            controller_module.validate(topology)

    def test_battery_requires_power_feedback_and_nonconflicting_output(self):
        topology = battery_config()
        self.assertEqual(controller_module.validate(topology), topology)

        topology = battery_config()
        topology["chargers"][0]["power_sensor"] = "sensor.car_power"
        topology["batteries"][0]["power_sensor"] = "sensor.car_power"
        with self.assertRaisesRegex(ValueError, "battery power sensor"):
            controller_module.validate(topology)

        topology = battery_config()
        topology["batteries"][0]["power_sensor"] = "sensor.car"
        with self.assertRaisesRegex(ValueError, "battery power sensor"):
            controller_module.validate(topology)

        topology = battery_config()
        topology["batteries"][0]["output"] = topology["chargers"][0]["output"]
        with self.assertRaisesRegex(ValueError, "battery output"):
            controller_module.validate(topology)

    def test_eos_battery_instruction_requires_valid_sensor_and_age(self):
        topology = eos_battery_config()
        self.assertEqual(controller_module.validate(topology), topology)

        topology = eos_battery_config()
        topology["batteries"][0]["instruction_entity"] = "number.eos_storage"
        with self.assertRaisesRegex(ValueError, "EOS instruction sensor"):
            controller_module.validate(topology)

        topology = eos_battery_config()
        topology["batteries"][0]["instruction_max_age_s"] = 0
        with self.assertRaisesRegex(ValueError, "EOS instruction maximum age"):
            controller_module.validate(topology)

        topology = battery_config()
        topology["batteries"][0]["min_charge_power_w"] = 100
        with self.assertRaisesRegex(ValueError, "battery charging power limits"):
            controller_module.validate(topology)


if __name__ == "__main__":
    unittest.main()
