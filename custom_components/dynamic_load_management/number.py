"""Virtual requested charging current."""

from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberMode
from homeassistant.const import UnitOfElectricCurrent

from .const import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    controller = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([RequestedCurrent(controller, charger) for charger in controller.config["chargers"]])


class RequestedCurrent(NumberEntity):
    _attr_has_entity_name = False
    _attr_device_class = NumberDeviceClass.CURRENT
    _attr_native_unit_of_measurement = UnitOfElectricCurrent.AMPERE
    _attr_native_min_value = 0
    _attr_native_step = 1
    _attr_mode = NumberMode.BOX

    def __init__(self, controller, charger):
        self.controller = controller
        self.charger_id = charger["id"]
        self._attr_unique_id = f"dlm_{self.charger_id}_request"
        self._attr_name = f"DLM {self.charger_id} Requested Current"
        self._attr_native_max_value = charger.get("max_amp", 16)

    @property
    def native_value(self):
        return self.controller.requests[self.charger_id]

    async def async_set_native_value(self, value):
        self.controller.requests[self.charger_id] = value
        self.async_write_ha_state()
        await self.controller.run()
