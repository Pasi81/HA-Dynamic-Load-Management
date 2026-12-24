"""Tests for the graphical panel entry point without a Home Assistant runtime."""

import importlib
from pathlib import Path
import re
import sys
import types
import unittest

ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "dynamic_load_management"
PACKAGE_NAME = "dlm_flow_test"


class FlowBase:
    def __init_subclass__(cls, **kwargs):
        kwargs.pop("domain", None)
        super().__init_subclass__(**kwargs)

    def async_create_entry(self, **kwargs):
        return {"type": "create_entry", **kwargs}

    def async_abort(self, **kwargs):
        return {"type": "abort", **kwargs}

    async def async_set_unique_id(self, unique_id):
        self.unique_id = unique_id

    def _abort_if_unique_id_configured(self):
        return None


def _install_home_assistant_stubs():
    homeassistant = types.ModuleType("homeassistant")
    config_entries = types.ModuleType("homeassistant.config_entries")
    config_entries.ConfigFlow = FlowBase
    config_entries.OptionsFlow = FlowBase
    homeassistant.config_entries = config_entries
    const = types.ModuleType("homeassistant.const")
    const.Platform = types.SimpleNamespace(
        NUMBER="number",
        SENSOR="sensor",
        BINARY_SENSOR="binary_sensor",
    )
    homeassistant.const = const
    sys.modules.update({
        "homeassistant": homeassistant,
        "homeassistant.config_entries": config_entries,
        "homeassistant.const": const,
    })


_install_home_assistant_stubs()
package = types.ModuleType(PACKAGE_NAME)
package.__path__ = [str(ROOT)]
sys.modules[PACKAGE_NAME] = package
config_flow = importlib.import_module(f"{PACKAGE_NAME}.config_flow")


class SetupFlowTests(unittest.IsolatedAsyncioTestCase):
    async def test_initial_setup_creates_empty_topology_for_panel(self):
        flow = config_flow.DlmFlow()

        result = await flow.async_step_user()

        self.assertEqual(result["type"], "create_entry")
        self.assertEqual(result["title"], "Dynamic Load Management")
        self.assertEqual(
            result["data"]["topology"],
            {
                "margin": 1,
                "interval": 5,
                "max_age": 60,
                "confirmation_duration_s": 10,
                "confirmation_timeout_s": 120,
                "nodes": [],
                "chargers": [],
                "batteries": [],
            },
        )
        self.assertEqual(flow.unique_id, "main")

    async def test_options_flow_directs_user_to_panel(self):
        options_flow = config_flow.DlmFlow.async_get_options_flow(None)

        result = await options_flow.async_step_init()

        self.assertEqual(result, {"type": "abort", "reason": "configure_in_panel"})


class PanelRegistrationTests(unittest.TestCase):
    def test_registered_web_component_matches_javascript_definition(self):
        panel_source = (ROOT / "panel.py").read_text(encoding="utf-8")
        javascript_source = (
            ROOT / "static" / "panel.js"
        ).read_text(encoding="utf-8")
        registered = re.search(r'webcomponent_name="([^"]+)"', panel_source)
        defined = re.search(r'customElements\.define\("([^"]+)"', javascript_source)

        self.assertIsNotNone(registered)
        self.assertIsNotNone(defined)
        self.assertEqual(registered.group(1), defined.group(1))

    def test_panel_uses_shadow_root_event_listeners(self):
        javascript_source = (
            ROOT / "static" / "panel.js"
        ).read_text(encoding="utf-8")

        for event in ("click", "submit", "change"):
            with self.subTest(event=event):
                self.assertIn(
                    f'this.shadowRoot.addEventListener("{event}"',
                    javascript_source,
                )
        self.assertNotIn("this.shadowRoot.onclick", javascript_source)

    def test_entity_fields_allow_typing_and_filtered_suggestions(self):
        javascript_source = (
            ROOT / "static" / "panel.js"
        ).read_text(encoding="utf-8")
        entity_field = re.search(
            r"  _entityField\(name, label, domain, selected, required = true\) \{(.+?)\n  \}",
            javascript_source,
            re.DOTALL,
        )

        self.assertIsNotNone(entity_field)
        self.assertIn('type="text"', entity_field.group(1))
        self.assertIn("listId", entity_field.group(1))
        self.assertIn("<datalist", entity_field.group(1))
        self.assertNotIn("<select", entity_field.group(1))
        self.assertIn(
            ".filter((state) => state.entity_id.startsWith(`${domain}.`))",
            javascript_source,
        )

    def test_overview_separates_maximum_available_and_limited_current(self):
        javascript_source = (
            ROOT / "static" / "panel.js"
        ).read_text(encoding="utf-8")
        sensor_source = (ROOT / "sensor.py").read_text(encoding="utf-8")

        self.assertIn('"dlm_charger_id": self.charger_id', sensor_source)
        self.assertIn('"dlm_measurement": "limited_current"', sensor_source)
        self.assertIn('"dlm_measurement": "maximum_allowed_current"', sensor_source)
        self.assertIn("_calculatedCurrent(charger, \"maximum_allowed_current\")", javascript_source)
        self.assertIn("_calculatedCurrent(charger, \"limited_current\")", javascript_source)
        self.assertIn('maximumAllowedCurrent: "Max. zulässiger Strom"', javascript_source)
        self.assertIn('limitedCurrent: "Aktuell begrenzter Strom"', javascript_source)
        self.assertIn("this._escape(maximumValue)", javascript_source)
        self.assertIn("this._escape(limitedValue)", javascript_source)

    def test_charger_configuration_uses_current_numbers_and_optional_pause_actions(self):
        javascript_source = (ROOT / "static" / "panel.js").read_text(encoding="utf-8")

        self.assertIn('this._entityField("output", this._text("currentOutput"), "number"', javascript_source)
        self.assertIn('this._entityField("pause_entity"', javascript_source)
        self.assertIn('this._entityField("resume_entity"', javascript_source)
        self.assertIn('["button", "controlButton"]', javascript_source)
        self.assertIn('["select", "controlSelect"]', javascript_source)
        self.assertIn('["switch", "controlSwitch"]', javascript_source)
        self.assertIn('this._numberField("confirmation_duration_s"', javascript_source)
        self.assertIn('this._numberField("confirmation_timeout_s"', javascript_source)
        self.assertNotIn("mode_output", javascript_source)
        self.assertNotIn("pause_mode", javascript_source)
        self.assertNotIn("active_mode", javascript_source)
        self.assertNotIn('this._entityField("enable"', javascript_source)
        self.assertNotIn('enable: values.enable.trim()', javascript_source)

    def test_overview_displays_physical_confirmation_status(self):
        javascript_source = (ROOT / "static" / "panel.js").read_text(encoding="utf-8")
        sensor_source = (ROOT / "sensor.py").read_text(encoding="utf-8")

        self.assertIn("_chargerControlState(charger.id)", javascript_source)
        self.assertIn("charger-control-status", javascript_source)
        self.assertIn('"dlm_charger_control_states": self.controller.charger_control_states', sensor_source)

    def test_circuit_limits_are_described_as_hard_phase_ceilings(self):
        javascript_source = (ROOT / "static" / "panel.js").read_text(encoding="utf-8")

        self.assertIn('limitHelp: "Je Stromkreis und Außenleiter separat eintragen.', javascript_source)
        self.assertIn("zeitweilige Überlasten der Sicherungskennlinie werden nicht genutzt", javascript_source)

    def test_panel_uses_controller_report_timestamps_for_sensor_freshness(self):
        javascript_source = (ROOT / "static" / "panel.js").read_text(encoding="utf-8")
        sensor_source = (ROOT / "sensor.py").read_text(encoding="utf-8")

        self.assertIn('"dlm_measurement": "measurement_reported_at"', sensor_source)
        self.assertIn('"dlm_sensor_last_reported": self.controller.measurement_reported_at()', sensor_source)
        self.assertIn("_measurementTimestamp(entityId, state)", javascript_source)
        self.assertIn("dlm_sensor_last_reported", javascript_source)
        self.assertIn("state.last_reported", javascript_source)

    def test_panel_exposes_separate_power_sensor_fields(self):
        javascript_source = (ROOT / "static" / "panel.js").read_text(encoding="utf-8")

        self.assertIn('this._entityField("power_sensor", this._text("powerSensor")', javascript_source)
        self.assertIn('this._entityField("power_sensor", this._text("chargerPowerSensor")', javascript_source)
        self.assertIn('this._numberField("max_power_w", this._text("maximumPower")', javascript_source)
        self.assertIn("unit_of_measurement !== \"W\"", javascript_source)

    def test_panel_supports_power_based_phase_inference_without_phase_sensors(self):
        javascript_source = (ROOT / "static" / "panel.js").read_text(encoding="utf-8")
        sensor_source = (ROOT / "sensor.py").read_text(encoding="utf-8")

        self.assertIn('this._numberField("phase_switch_threshold_w"', javascript_source)
        self.assertIn("!phases.length && !values.power_sensor.trim()", javascript_source)
        self.assertIn("charger.phase_switch_threshold_w = Number(values.phase_switch_threshold_w)", javascript_source)
        self.assertIn('"dlm_measured_current": measurement["values"] if measurement else None', sensor_source)
        self.assertIn('estimatedCurrent: "aus Leistung geschätzt"', javascript_source)

    def test_panel_configures_and_displays_batteries_as_power_participants(self):
        javascript_source = (ROOT / "static" / "panel.js").read_text(encoding="utf-8")
        number_source = (ROOT / "number.py").read_text(encoding="utf-8")
        sensor_source = (ROOT / "sensor.py").read_text(encoding="utf-8")

        self.assertIn('data-action="add-battery"', javascript_source)
        self.assertIn('data-form="battery"', javascript_source)
        self.assertIn('this._entityField("output", this._text("batteryOutput"), "number"', javascript_source)
        self.assertIn('this._numberField("max_charge_power_w"', javascript_source)
        self.assertIn('this._entityField("power_sensor", this._text("batteryPowerSensor"), "sensor"', javascript_source)
        self.assertIn("_calculatedPower(battery, \"maximum_allowed_charge_power\")", javascript_source)
        self.assertIn("_calculatedPower(battery, \"limited_charge_power\")", javascript_source)
        self.assertIn("RequestedChargePower", number_source)
        self.assertIn("MaximumAllowedChargePower", sensor_source)

    def test_save_errors_are_shown_inside_modal_and_power_errors_are_translated(self):
        javascript_source = (ROOT / "static" / "panel.js").read_text(encoding="utf-8")

        self.assertEqual(javascript_source.count("${this._dialogError()}"), 4)
        self.assertIn("!this._dialog && this._error", javascript_source)
        self.assertIn(
            '"A power sensor is required for a maximum power limit": "powerSensorRequired"',
            javascript_source,
        )
        self.assertIn(
            'powerSensorRequired: "Für eine Leistungsgrenze ist ein Wirkleistungssensor der Verteilung erforderlich."',
            javascript_source,
        )


if __name__ == "__main__":
    unittest.main()
