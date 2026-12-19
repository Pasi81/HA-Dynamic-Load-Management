"""Dynamic Load Management integration."""

from datetime import timedelta

from homeassistant.helpers.event import async_track_time_interval

from .const import DOMAIN, PLATFORMS
from .controller import Controller
from .panel import async_register_panel, async_remove_panel


async def async_setup_entry(hass, entry):
    config = entry.options.get("topology", entry.data["topology"])
    await async_register_panel(hass, entry)
    entry.async_on_unload(entry.add_update_listener(reload_options))

    if not config.get("nodes"):
        return True

    controller = Controller(hass, config)
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = controller
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    async def tick(_now):
        await controller.run()

    entry.async_on_unload(async_track_time_interval(hass, tick, timedelta(seconds=config.get("interval", 5))))
    await controller.run()
    return True


async def reload_options(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass, entry):
    controller = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    if controller is None:
        async_remove_panel(hass)
        return True

    await controller.shutdown()
    result = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if result:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        async_remove_panel(hass)
    return result
