"""Diagnostic sensors."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import UnitOfElectricCurrent, UnitOfPower

from .const import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    controller = hass.data[DOMAIN][entry.entry_id]
    entities = []
    for charger in controller.config["chargers"]:
        entities.extend((
            AllowedCurrent(controller, charger["id"]),
            MaximumAllowedCurrent(controller, charger["id"]),
        ))
    for battery in controller.config.get("batteries", []):
        entities.extend((
            AllowedChargePower(controller, battery["id"]),
            MaximumAllowedChargePower(controller, battery["id"]),
        ))
    entities.append(StatusSensor(controller))
    controller.entities.extend(entities)
    async_add_entities(entities)


class AllowedCurrent(SensorEntity):
    _attr_has_entity_name = False
    _attr_device_class = SensorDeviceClass.CURRENT
    _attr_native_unit_of_measurement = UnitOfElectricCurrent.AMPERE

    def __init__(self, controller, charger_id):
        self.controller = controller
        self.charger_id = charger_id
        self._attr_unique_id = f"dlm_{charger_id}_allowed"
        self._attr_name = f"DLM {charger_id} Limited Current"

    @property
    def native_value(self):
        return self.controller.allowed[self.charger_id]

    @property
    def extra_state_attributes(self):
        measurement = self.controller.charger_measurements[self.charger_id]
        return {
            "dlm_charger_id": self.charger_id,
            "dlm_measurement": "limited_current",
            "dlm_measured_current": measurement["values"] if measurement else None,
            "dlm_current_estimated": bool(measurement and measurement["estimated"]),
            "dlm_control_state": self.controller.charger_control_states[self.charger_id],
        }


class MaximumAllowedCurrent(SensorEntity):
    _attr_has_entity_name = False
    _attr_device_class = SensorDeviceClass.CURRENT
    _attr_native_unit_of_measurement = UnitOfElectricCurrent.AMPERE

    def __init__(self, controller, charger_id):
        self.controller = controller
        self.charger_id = charger_id
        self._attr_unique_id = f"dlm_{charger_id}_maximum_allowed"
        self._attr_name = f"DLM {charger_id} Maximum Allowed Current"

    @property
    def native_value(self):
        return self.controller.maximum_allowed[self.charger_id]

    @property
    def extra_state_attributes(self):
        return {
            "dlm_charger_id": self.charger_id,
            "dlm_measurement": "maximum_allowed_current",
        }


class AllowedChargePower(SensorEntity):
    _attr_has_entity_name = False
    _attr_device_class = SensorDeviceClass.POWER
    _attr_native_unit_of_measurement = UnitOfPower.WATT

    def __init__(self, controller, battery_id):
        self.controller = controller
        self.battery_id = battery_id
        self._attr_unique_id = f"dlm_{battery_id}_allowed_charge_power"
        self._attr_name = f"DLM {battery_id} Limited Charge Power"

    @property
    def native_value(self):
        return self.controller.allowed[self.battery_id]

    @property
    def extra_state_attributes(self):
        measurement = self.controller.charger_measurements[self.battery_id]
        return {
            "dlm_battery_id": self.battery_id,
            "dlm_measurement": "limited_charge_power",
            "dlm_measured_current": measurement["values"] if measurement else None,
            "dlm_current_estimated": bool(measurement and measurement["estimated"]),
            "dlm_control_state": self.controller.charger_control_states[self.battery_id],
            "dlm_eos_instruction": self.controller.eos_instructions.get(self.battery_id),
        }


class MaximumAllowedChargePower(SensorEntity):
    _attr_has_entity_name = False
    _attr_device_class = SensorDeviceClass.POWER
    _attr_native_unit_of_measurement = UnitOfPower.WATT

    def __init__(self, controller, battery_id):
        self.controller = controller
        self.battery_id = battery_id
        self._attr_unique_id = f"dlm_{battery_id}_maximum_allowed_charge_power"
        self._attr_name = f"DLM {battery_id} Maximum Allowed Charge Power"

    @property
    def native_value(self):
        return self.controller.maximum_allowed[self.battery_id]

    @property
    def extra_state_attributes(self):
        return {
            "dlm_battery_id": self.battery_id,
            "dlm_measurement": "maximum_allowed_charge_power",
        }


class StatusSensor(SensorEntity):
    _attr_has_entity_name = False
    _attr_unique_id = "dlm_controller_status"
    _attr_name = "DLM Controller Status"

    def __init__(self, controller):
        self.controller = controller

    @property
    def native_value(self):
        return self.controller.status[:255]

    @property
    def extra_state_attributes(self):
        return {
            "dlm_measurement": "measurement_reported_at",
            "dlm_sensor_last_reported": self.controller.measurement_reported_at(),
            "dlm_charger_control_states": self.controller.charger_control_states,
        }
