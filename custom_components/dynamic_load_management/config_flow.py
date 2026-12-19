"""Step-by-step configuration for Dynamic Load Management."""

from copy import deepcopy

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector

from .const import DOMAIN
from .controller import validate
from .core import PHASES

NO_PARENT = "__no_parent__"


def _select(
    options,
    translation_key=None,
    mode=selector.SelectSelectorMode.DROPDOWN,
):
    config = {
        "options": options,
        "mode": mode,
    }
    if translation_key:
        config["translation_key"] = translation_key
    return selector.SelectSelector(
        selector.SelectSelectorConfig(**config)
    )


def _number(minimum, maximum, step=1):
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=minimum,
            max=maximum,
            step=step,
            mode=selector.NumberSelectorMode.BOX,
        )
    )


def _entity(domain):
    return selector.EntitySelector(selector.EntitySelectorConfig(domain=domain))


class _SetupFlowMixin:
    """Shared wizard used for first-time setup and later changes."""

    def _start_draft(self, config):
        self._draft = deepcopy(config)
        self._draft.setdefault("margin", 1)
        self._draft.setdefault("interval", 5)
        self._draft.setdefault("max_age", 20)
        self._draft.setdefault("nodes", [])
        self._draft.setdefault("chargers", [])
        self._editing_node_id = None
        self._editing_charger_id = None
        self._pending_charger = None

    async def async_step_setup_menu(self, user_input=None):
        if user_input is not None:
            section = user_input["section"]
            if section == "settings":
                return await self.async_step_settings()
            if section == "nodes":
                return await self.async_step_node_action()
            if section == "chargers":
                if not self._draft["nodes"]:
                    return self.async_show_form(
                        step_id="setup_menu",
                        data_schema=self._menu_schema(),
                        errors={"base": "add_node_first"},
                    )
                return await self.async_step_charger_action()
            if section == "finish":
                try:
                    config = validate(self._draft)
                except (ValueError, TypeError, KeyError):
                    return self.async_show_form(
                        step_id="setup_menu",
                        data_schema=self._menu_schema(),
                        errors={"base": "invalid_topology"},
                    )
                return await self._async_finish(config)

        return self.async_show_form(step_id="setup_menu", data_schema=self._menu_schema())

    @staticmethod
    def _menu_schema():
        return vol.Schema({
            vol.Required("section"): _select(
                ["settings", "nodes", "chargers", "finish"],
                "section",
                selector.SelectSelectorMode.LIST,
            )
        })

    async def async_step_settings(self, user_input=None):
        if user_input is not None:
            self._draft.update(user_input)
            return await self.async_step_setup_menu()

        return self.async_show_form(
            step_id="settings",
            data_schema=vol.Schema({
                vol.Required("margin", default=self._draft["margin"]): _number(0, 1000, 0.1),
                vol.Required("interval", default=self._draft["interval"]): _number(1, 3600),
                vol.Required("max_age", default=self._draft["max_age"]): _number(1, 86400),
            }),
        )

    async def async_step_node_action(self, user_input=None):
        if user_input is not None:
            if user_input["action"] == "edit":
                return await self.async_step_node_select()
            self._editing_node_id = None
            return await self.async_step_node_form()

        actions = ["add", "edit"] if self._draft["nodes"] else ["add"]
        return self.async_show_form(
            step_id="node_action",
            data_schema=vol.Schema({
                vol.Required("action"): _select(
                    actions, "action", selector.SelectSelectorMode.LIST
                )
            }),
        )

    async def async_step_node_select(self, user_input=None):
        if user_input is not None:
            self._editing_node_id = user_input["node_id"]
            return await self.async_step_node_form()

        return self.async_show_form(
            step_id="node_select",
            data_schema=vol.Schema({
                vol.Required("node_id"): _select([node["id"] for node in self._draft["nodes"]])
            }),
        )

    def _node_descendants(self, node_id):
        descendants = {node_id}
        changed = True
        while changed:
            changed = False
            for node in self._draft["nodes"]:
                if node.get("parent") in descendants and node["id"] not in descendants:
                    descendants.add(node["id"])
                    changed = True
        return descendants

    async def async_step_node_form(self, user_input=None):
        current = next(
            (node for node in self._draft["nodes"] if node["id"] == self._editing_node_id),
            None,
        )
        if user_input is not None:
            node_id = current["id"] if current else user_input["id"]
            other_ids = {node["id"] for node in self._draft["nodes"] if node is not current}
            allowed_parents = self._available_parents(current)
            if node_id == allowed_parents[0]:
                return self.async_show_form(
                    step_id="node_form", data_schema=self._node_schema(current, user_input),
                    errors={"base": "reserved_id"},
                )
            if node_id in other_ids:
                return self.async_show_form(
                    step_id="node_form", data_schema=self._node_schema(current, user_input),
                    errors={"base": "duplicate_id"},
                )

            parent_id = user_input["parent"]
            if parent_id not in allowed_parents:
                return self.async_show_form(
                    step_id="node_form", data_schema=self._node_schema(current, user_input),
                    errors={"base": "invalid_parent"},
                )

            node = {
                "id": node_id,
                "parent": None if parent_id == allowed_parents[0] else parent_id,
                "limits": {phase: user_input[f"limit_{phase}"] for phase in PHASES},
                "sensors": {phase: user_input[f"sensor_{phase}"] for phase in PHASES},
            }
            if current:
                self._draft["nodes"][self._draft["nodes"].index(current)] = node
            else:
                self._draft["nodes"].append(node)
            self._editing_node_id = None
            return await self.async_step_setup_menu()

        return self.async_show_form(
            step_id="node_form",
            data_schema=self._node_schema(current),
        )

    def _available_parents(self, current):
        excluded = self._node_descendants(current["id"]) if current else set()
        no_parent = NO_PARENT
        existing_ids = {node["id"] for node in self._draft["nodes"]}
        while no_parent in existing_ids:
            no_parent += "_"
        return [no_parent] + [
            node["id"] for node in self._draft["nodes"] if node["id"] not in excluded
        ]

    def _node_schema(self, current, values=None):
        schema = {}
        if current is None:
            id_key = vol.Required("id", default=values["id"]) if values and "id" in values else vol.Required("id")
            schema[id_key] = selector.TextSelector()

        parents = self._available_parents(current)
        parent_value = current.get("parent") if current else None
        if values and values.get("parent") in parents:
            parent_value = values["parent"]
        schema[vol.Required(
            "parent",
            default=parent_value if parent_value is not None else parents[0],
        )] = _select(parents, "parent")

        for phase in PHASES:
            limit_value = current["limits"][phase] if current else 35
            sensor_value = current["sensors"][phase] if current else None
            if values:
                limit_value = values.get(f"limit_{phase}", limit_value)
                sensor_value = values.get(f"sensor_{phase}", sensor_value)
            schema[vol.Required(
                f"limit_{phase}", default=limit_value
            )] = _number(0.1, 1000, 0.1)
            key = vol.Required(f"sensor_{phase}")
            if sensor_value:
                key = vol.Required(f"sensor_{phase}", default=sensor_value)
            schema[key] = _entity("sensor")
        return vol.Schema(schema)

    async def async_step_charger_action(self, user_input=None):
        if user_input is not None:
            if user_input["action"] == "edit":
                return await self.async_step_charger_select()
            self._editing_charger_id = None
            return await self.async_step_charger_form()

        actions = ["add", "edit"] if self._draft["chargers"] else ["add"]
        return self.async_show_form(
            step_id="charger_action",
            data_schema=vol.Schema({
                vol.Required("action"): _select(
                    actions, "action", selector.SelectSelectorMode.LIST
                )
            }),
        )

    async def async_step_charger_select(self, user_input=None):
        if user_input is not None:
            self._editing_charger_id = user_input["charger_id"]
            return await self.async_step_charger_form()

        return self.async_show_form(
            step_id="charger_select",
            data_schema=vol.Schema({
                vol.Required("charger_id"): _select([
                    charger["id"] for charger in self._draft["chargers"]
                ])
            }),
        )

    async def async_step_charger_form(self, user_input=None):
        current = next(
            (
                charger for charger in self._draft["chargers"]
                if charger["id"] == self._editing_charger_id
            ),
            None,
        )
        if user_input is not None:
            charger_id = current["id"] if current else user_input["id"]
            other_ids = {
                charger["id"] for charger in self._draft["chargers"] if charger is not current
            }
            if charger_id in other_ids:
                return self.async_show_form(
                    step_id="charger_form", data_schema=self._charger_schema(current, user_input),
                    errors={"base": "duplicate_id"},
                )

            phases = [
                phase for phase in PHASES if user_input[f"phase_{phase}"]
            ]
            if not phases:
                return self.async_show_form(
                    step_id="charger_form", data_schema=self._charger_schema(current, user_input),
                    errors={"base": "select_phase"},
                )

            priority = user_input["priority"]
            if (
                isinstance(priority, bool)
                or not isinstance(priority, (int, float))
                or not float(priority).is_integer()
            ):
                return self.async_show_form(
                    step_id="charger_form", data_schema=self._charger_schema(current, user_input),
                    errors={"base": "invalid_priority"},
                )
            if user_input["min_amp"] > user_input["max_amp"]:
                return self.async_show_form(
                    step_id="charger_form", data_schema=self._charger_schema(current, user_input),
                    errors={"base": "invalid_limits"},
                )

            self._pending_charger = {
                "id": charger_id,
                "node": user_input["node"],
                "phases": phases,
                "priority": int(priority),
                "min_amp": user_input["min_amp"],
                "max_amp": user_input["max_amp"],
                "mode": user_input["mode"],
            }
            return await self.async_step_charger_entities()

        return self.async_show_form(
            step_id="charger_form",
            data_schema=self._charger_schema(current),
        )

    def _charger_schema(self, current, values=None):
        schema = {}
        if current is None:
            id_key = vol.Required("id", default=values["id"]) if values and "id" in values else vol.Required("id")
            schema[id_key] = selector.TextSelector()

        node_value = current["node"] if current else self._draft["nodes"][0]["id"]
        schema[vol.Required(
            "node", default=values.get("node", node_value) if values else node_value
        )] = _select([node["id"] for node in self._draft["nodes"]])
        for phase in PHASES:
            phase_value = phase in current["phases"] if current else True
            if values:
                phase_value = values.get(f"phase_{phase}", phase_value)
            schema[vol.Required(
                f"phase_{phase}",
                default=phase_value,
            )] = selector.BooleanSelector()
        priority_value = current.get("priority", 1) if current else 1
        min_value = current.get("min_amp", 6) if current else 6
        max_value = current.get("max_amp", 16) if current else 16
        mode_value = current.get("mode", "forward") if current else "forward"
        if values:
            priority_value = values.get("priority", priority_value)
            min_value = values.get("min_amp", min_value)
            max_value = values.get("max_amp", max_value)
            mode_value = values.get("mode", mode_value)
        schema[vol.Required(
            "priority", default=priority_value
        )] = _number(0, 1000)
        schema[vol.Required("min_amp", default=min_value)] = _number(0.1, 1000, 0.1)
        schema[vol.Required("max_amp", default=max_value)] = _number(0.1, 1000, 0.1)
        schema[vol.Required("mode", default=mode_value)] = _select(
            ["forward", "separate_limit"], "mode"
        )
        return vol.Schema(schema)

    async def async_step_charger_entities(self, user_input=None):
        current = next(
            (
                charger for charger in self._draft["chargers"]
                if charger["id"] == self._editing_charger_id
            ),
            None,
        )
        if user_input is not None:
            record = deepcopy(current) if current else {}
            record.update(self._pending_charger)
            record["sensors"] = {
                phase: user_input[f"sensor_{phase}"]
                for phase in self._pending_charger["phases"]
            }
            record["output"] = user_input["output"]
            record["enable"] = user_input["enable"]
            if self._pending_charger["mode"] == "separate_limit":
                record["requested_output"] = user_input["requested_output"]
            else:
                record.pop("requested_output", None)

            configured_outputs = [record["output"], record["enable"]]
            if "requested_output" in record:
                configured_outputs.append(record["requested_output"])
            other_outputs = {
                entity
                for charger in self._draft["chargers"]
                if charger is not current
                for entity in (
                    charger["output"],
                    charger["enable"],
                    *([charger["requested_output"]] if "requested_output" in charger else []),
                )
            }
            if len(set(configured_outputs)) != len(configured_outputs) or any(
                entity in other_outputs for entity in configured_outputs
            ):
                return self.async_show_form(
                    step_id="charger_entities",
                    data_schema=self._charger_entities_schema(current, user_input),
                    errors={"base": "duplicate_output"},
                )

            if current:
                self._draft["chargers"][self._draft["chargers"].index(current)] = record
            else:
                self._draft["chargers"].append(record)
            self._editing_charger_id = None
            self._pending_charger = None
            return await self.async_step_setup_menu()

        return self.async_show_form(
            step_id="charger_entities",
            data_schema=self._charger_entities_schema(current),
        )

    def _charger_entities_schema(self, current, values=None):
        schema = {}
        old_sensors = current.get("sensors", {}) if current else {}
        for phase in self._pending_charger["phases"]:
            sensor_value = old_sensors.get(phase)
            if values:
                sensor_value = values.get(f"sensor_{phase}", sensor_value)
            key = vol.Required(f"sensor_{phase}")
            if sensor_value:
                key = vol.Required(f"sensor_{phase}", default=sensor_value)
            schema[key] = _entity("sensor")

        for field, domain in (("output", "number"), ("enable", "switch")):
            key = vol.Required(field)
            field_value = current.get(field) if current else None
            if values:
                field_value = values.get(field, field_value)
            if field_value:
                key = vol.Required(field, default=field_value)
            schema[key] = _entity(domain)

        if self._pending_charger["mode"] == "separate_limit":
            key = vol.Required("requested_output")
            requested_value = current.get("requested_output") if current else None
            if values:
                requested_value = values.get("requested_output", requested_value)
            if requested_value:
                key = vol.Required("requested_output", default=requested_value)
            schema[key] = _entity("number")
        return vol.Schema(schema)

    async def _async_finish(self, config):
        raise NotImplementedError


class DlmFlow(config_entries.ConfigFlow, _SetupFlowMixin, domain=DOMAIN):
    """Configure a controller through the setup wizard."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        self._start_draft({
            "margin": 1,
            "interval": 5,
            "max_age": 20,
            "nodes": [],
            "chargers": [],
        })
        return await self.async_step_setup_menu()

    async def _async_finish(self, config):
        await self.async_set_unique_id("main")
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title="Dynamic Load Management",
            data={"topology": config},
        )

    @staticmethod
    def async_get_options_flow(config_entry):
        return DlmOptions()


class DlmOptions(config_entries.OptionsFlow, _SetupFlowMixin):
    """Edit or extend an existing setup through the same wizard."""

    async def async_step_init(self, user_input=None):
        config = self.config_entry.options.get(
            "topology", self.config_entry.data["topology"]
        )
        self._start_draft(config)
        return await self.async_step_setup_menu()

    async def _async_finish(self, config):
        return self.async_create_entry(
            title="",
            data={"topology": config},
        )
