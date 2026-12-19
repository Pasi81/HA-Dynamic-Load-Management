"""Controller health status."""

from homeassistant.components.binary_sensor import BinarySensorEntity

from .const import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    controller = hass.data[DOMAIN][entry.entry_id]
    entity = ControllerHealthy(controller)
    controller.entities.append(entity)
    async_add_entities([entity])


class ControllerHealthy(BinarySensorEntity):
    _attr_has_entity_name = False
    _attr_unique_id = "dlm_healthy"
    _attr_name = "DLM Controller Healthy"

    def __init__(self, controller):
        self.controller = controller

    @property
    def is_on(self):
        return self.controller.healthy
