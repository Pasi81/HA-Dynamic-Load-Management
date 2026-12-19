"""Dynamic Load Management integration."""

from datetime import timedelta

from homeassistant.helpers.event import async_track_time_interval

from .const import DOMAIN, PLATFORMS
from .controller import Controller


async def async_setup_entry(hass, entry):
    config = entry.options.get("topology", entry.data["topology"])
    controller = Controller(hass, config)
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = controller
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    async def tick(_now):
        await controller.run()

    entry.async_on_unload(async_track_time_interval(hass, tick, timedelta(seconds=config.get("interval", 5))))
    entry.async_on_unload(entry.add_update_listener(reload_options))
    await controller.run()
    return True


async def reload_options(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass, entry):
    controller = hass.data[DOMAIN][entry.entry_id]
    await controller.shutdown()
    result = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if result:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return result
