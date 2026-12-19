"""Tests for the setup manager without a Home Assistant runtime."""

import importlib
import json
from pathlib import Path
import sys
import types
import unittest

ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "dynamic_load_management"
PACKAGE_NAME = "dlm_flow_test"


class Required:
    def __init__(self, key, default=None):
        self.key = key
        self.default = default


class FlowBase:
    def __init_subclass__(cls, **kwargs):
        kwargs.pop("domain", None)
        super().__init_subclass__(**kwargs)

    def async_show_form(self, **kwargs):
        return {"type": "form", **kwargs}

    def async_create_entry(self, **kwargs):
        return {"type": "create_entry", **kwargs}

    async def async_set_unique_id(self, unique_id):
        self.unique_id = unique_id

    def _abort_if_unique_id_configured(self):
        return None


class Selector:
    def __init__(self, config=None):
        self.config = config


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

    util = types.ModuleType("homeassistant.util")
    util.dt = types.SimpleNamespace()
    helpers = types.ModuleType("homeassistant.helpers")
    selector = types.ModuleType("homeassistant.helpers.selector")
    selector.SelectSelector = Selector
    selector.SelectSelectorConfig = lambda **kwargs: kwargs
    selector.SelectSelectorMode = types.SimpleNamespace(
        DROPDOWN="dropdown",
        LIST="list",
    )
    selector.NumberSelector = Selector
    selector.NumberSelectorConfig = lambda **kwargs: kwargs
    selector.NumberSelectorMode = types.SimpleNamespace(BOX="box")
    selector.EntitySelector = Selector
    selector.EntitySelectorConfig = lambda **kwargs: kwargs
    selector.TextSelector = Selector
    selector.BooleanSelector = Selector
    helpers.selector = selector
    homeassistant.util = util
    sys.modules.update({
        "homeassistant": homeassistant,
        "homeassistant.config_entries": config_entries,
        "homeassistant.const": const,
        "homeassistant.util": util,
        "homeassistant.helpers": helpers,
        "homeassistant.helpers.selector": selector,
    })

    voluptuous = types.ModuleType("voluptuous")
    voluptuous.Required = Required
    voluptuous.Schema = lambda schema: schema
    sys.modules["voluptuous"] = voluptuous


_install_home_assistant_stubs()
package = types.ModuleType(PACKAGE_NAME)
package.__path__ = [str(ROOT)]
sys.modules[PACKAGE_NAME] = package
config_flow = importlib.import_module(f"{PACKAGE_NAME}.config_flow")
STRINGS_PATH = ROOT / "strings.json"
GERMAN_TRANSLATION_PATH = ROOT / "translations" / "de.json"


def node_form(node_id="house", parent=config_flow.NO_PARENT):
    return {
        "id": node_id,
        "parent": parent,
        "limit_l1": 32,
        "limit_l2": 32,
        "limit_l3": 32,
        "sensor_l1": "sensor.house_l1",
        "sensor_l2": "sensor.house_l2",
        "sensor_l3": "sensor.house_l3",
    }


def charger_form(charger_id="car", mode="forward", node_id="house"):
    return {
        "id": charger_id,
        "node": node_id,
        "phase_l1": True,
        "phase_l2": False,
        "phase_l3": False,
        "priority": 1,
        "min_amp": 6,
        "max_amp": 16,
        "mode": mode,
    }


def existing_topology():
    return {
        "margin": 1,
        "interval": 5,
        "max_age": 20,
        "nodes": [{
            "id": "house",
            "parent": None,
            "limits": {"l1": 32, "l2": 32, "l3": 32},
            "sensors": {
                "l1": "sensor.house_l1",
                "l2": "sensor.house_l2",
                "l3": "sensor.house_l3",
            },
        }],
        "chargers": [{
            "id": "car",
            "node": "house",
            "phases": ["l1"],
            "priority": 1,
            "min_amp": 6,
            "max_amp": 16,
            "sensors": {"l1": "sensor.car_l1"},
            "mode": "forward",
            "output": "number.car_limit",
            "enable": "switch.car",
        }],
    }


class SetupFlowTests(unittest.IsolatedAsyncioTestCase):
    async def test_initial_setup_collects_and_saves_topology(self):
        flow = config_flow.DlmFlow()
        await flow.async_step_user()
        await flow.async_step_setup_menu({"section": "settings"})
        await flow.async_step_settings({"margin": 1, "interval": 5, "max_age": 20})
        await flow.async_step_setup_menu({"section": "nodes"})
        await flow.async_step_node_action({"action": "add"})
        await flow.async_step_node_form(node_form())
        await flow.async_step_setup_menu({"section": "chargers"})
        await flow.async_step_charger_action({"action": "add"})
        await flow.async_step_charger_form(charger_form(mode="separate_limit"))
        await flow.async_step_charger_entities({
            "sensor_l1": "sensor.car_l1",
            "output": "number.car_limit",
            "enable": "switch.car",
            "requested_output": "number.car_requested",
        })

        result = await flow.async_step_setup_menu({"section": "finish"})

        self.assertEqual(result["type"], "create_entry")
        expected = existing_topology()
        expected["chargers"][0]["mode"] = "separate_limit"
        expected["chargers"][0]["requested_output"] = "number.car_requested"
        self.assertEqual(result["data"]["topology"], expected)

    async def test_options_flow_edits_and_extends_existing_setup(self):
        options = config_flow.DlmOptions()
        options.config_entry = types.SimpleNamespace(
            options={},
            data={"topology": existing_topology()},
        )
        await options.async_step_init()
        await options.async_step_setup_menu({"section": "settings"})
        await options.async_step_settings({"margin": 2, "interval": 5, "max_age": 20})
        await options.async_step_setup_menu({"section": "nodes"})
        await options.async_step_node_action({"action": "edit"})
        await options.async_step_node_select({"node_id": "house"})
        edited_node = node_form()
        del edited_node["id"]
        edited_node["limit_l1"] = 30
        await options.async_step_node_form(edited_node)
        await options.async_step_setup_menu({"section": "nodes"})
        await options.async_step_node_action({"action": "add"})
        await options.async_step_node_form(node_form("garage", "house"))
        await options.async_step_setup_menu({"section": "chargers"})
        await options.async_step_charger_action({"action": "add"})
        await options.async_step_charger_form(charger_form("car2", node_id="garage"))
        await options.async_step_charger_entities({
            "sensor_l1": "sensor.car2_l1",
            "output": "number.car2_limit",
            "enable": "switch.car2",
        })

        result = await options.async_step_setup_menu({"section": "finish"})
        updated = result["data"]["topology"]

        self.assertEqual(result["type"], "create_entry")
        self.assertEqual(updated["margin"], 2)
        self.assertEqual(updated["nodes"][0]["limits"]["l1"], 30)
        self.assertEqual(updated["nodes"][1]["parent"], "house")
        self.assertEqual([charger["id"] for charger in updated["chargers"]], ["car", "car2"])
        self.assertEqual(updated["chargers"][1]["node"], "garage")

    async def test_invalid_charging_limits_keep_user_on_form(self):
        flow = config_flow.DlmFlow()
        flow._start_draft(existing_topology())
        await flow.async_step_charger_action({"action": "add"})
        invalid = charger_form("car2")
        invalid["min_amp"] = 20
        result = await flow.async_step_charger_form(invalid)

        self.assertEqual(result["step_id"], "charger_form")
        self.assertEqual(result["errors"], {"base": "invalid_limits"})
        self.assertEqual(len(flow._draft["chargers"]), 1)


class FlowTranslationTests(unittest.TestCase):
    def test_setup_overview_uses_visible_choice_list(self):
        flow = config_flow.DlmFlow()
        schema = flow._menu_schema()
        section_field = next(key for key in schema if key.key == "section")

        self.assertEqual(schema[section_field].config["mode"], "list")

    def test_setup_steps_have_descriptions_and_matching_translations(self):
        with STRINGS_PATH.open(encoding="utf-8") as source_file:
            source = json.load(source_file)
        with GERMAN_TRANSLATION_PATH.open(encoding="utf-8") as translation_file:
            german = json.load(translation_file)

        for flow_name in ("config", "options"):
            source_steps = source[flow_name]["step"]
            translated_steps = german[flow_name]["step"]
            self.assertEqual(set(source_steps), set(translated_steps))
            for step_id, step in source_steps.items():
                with self.subTest(flow=flow_name, step=step_id):
                    self.assertTrue(step.get("description"))
                    self.assertTrue(translated_steps[step_id].get("description"))
                    self.assertEqual(
                        set(step["data"]),
                        set(translated_steps[step_id]["data"]),
                    )
                    self.assertTrue(
                        set(step.get("data_description", {}))
                        <= set(step["data"])
                    )


if __name__ == "__main__":
    unittest.main()
