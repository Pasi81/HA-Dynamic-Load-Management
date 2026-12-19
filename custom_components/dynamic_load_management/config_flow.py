"""JSON topology configuration flow."""

import json

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector

from .const import DOMAIN
from .controller import validate

DEFAULT = {
    "margin": 1,
    "interval": 5,
    "max_age": 20,
    "nodes": [
        {"id": "haus", "parent": None, "limits": {"l1": 35, "l2": 35, "l3": 35},
         "sensors": {"l1": "sensor.haus_l1", "l2": "sensor.haus_l2", "l3": "sensor.haus_l3"}},
        {"id": "garage", "parent": "haus", "limits": {"l1": 32, "l2": 32, "l3": 32},
         "sensors": {"l1": "sensor.garage_l1", "l2": "sensor.garage_l2", "l3": "sensor.garage_l3"}},
    ],
    "chargers": [
        {"id": f"wb{i}", "node": "garage", "phases": ["l1", "l2", "l3"], "priority": i,
         "min_amp": 6, "max_amp": 16,
         "sensors": {phase: f"sensor.wb{i}_{phase}" for phase in ("l1", "l2", "l3")},
         "mode": "forward", "output": f"number.wb{i}_current", "enable": f"switch.wb{i}_enable"}
        for i in range(1, 4)
    ],
}


def schema(default):
    return vol.Schema({
        vol.Required("topology", default=json.dumps(default, indent=2)): selector.TextSelector(
            selector.TextSelectorConfig(multiline=True)
        )
    })


class DlmFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Configure a single controller."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                config = validate(json.loads(user_input["topology"]))
            except (ValueError, TypeError, KeyError):
                errors["base"] = "invalid_topology"
            else:
                await self.async_set_unique_id("main")
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title="Dynamic Load Management", data={"topology": config})
        return self.async_show_form(step_id="user", data_schema=schema(DEFAULT), errors=errors)

    @staticmethod
    def async_get_options_flow(config_entry):
        return DlmOptions()


class DlmOptions(config_entries.OptionsFlow):
    """Edit a topology."""

    async def async_step_init(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                config = validate(json.loads(user_input["topology"]))
            except (ValueError, TypeError, KeyError):
                errors["base"] = "invalid_topology"
            else:
                return self.async_create_entry(data={"topology": config})
        current = self.config_entry.options.get("topology", self.config_entry.data["topology"])
        return self.async_show_form(step_id="init", data_schema=schema(current), errors=errors)
