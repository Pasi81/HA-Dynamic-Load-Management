"""Home Assistant panel and WebSocket API for topology setup."""

from pathlib import Path

import probatio
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN
from .controller import validate

PANEL_PATH = f"/api/{DOMAIN}/static"
PANEL_URL = DOMAIN
STATIC_DIRECTORY = Path(__file__).parent / "static"


@websocket_api.websocket_command({
    probatio.Required("type"): f"{DOMAIN}/get_setup",
    probatio.Required("entry_id"): str,
})
@websocket_api.require_admin
@callback
def websocket_get_setup(hass, connection, message):
    """Return the saved topology for the panel."""
    entry = hass.config_entries.async_get_entry(message["entry_id"])
    if entry is None or entry.domain != DOMAIN:
        connection.send_error(message["id"], "not_found", "Integration entry not found")
        return

    config = entry.options.get("topology", entry.data.get("topology", {}))
    connection.send_result(message["id"], {"entry_id": entry.entry_id, "config": config})


@websocket_api.websocket_command({
    probatio.Required("type"): f"{DOMAIN}/save_setup",
    probatio.Required("entry_id"): str,
    probatio.Required("config"): dict,
})
@websocket_api.require_admin
@callback
def websocket_save_setup(hass, connection, message):
    """Validate and save a complete topology from the panel."""
    entry = hass.config_entries.async_get_entry(message["entry_id"])
    if entry is None or entry.domain != DOMAIN:
        connection.send_error(message["id"], "not_found", "Integration entry not found")
        return

    try:
        config = validate(message["config"])
    except (ValueError, TypeError, KeyError) as err:
        connection.send_error(message["id"], "invalid_setup", str(err))
        return

    hass.config_entries.async_update_entry(
        entry,
        options={**entry.options, "topology": config},
    )
    connection.send_result(message["id"], {"saved": True})


async def async_register_panel(hass: HomeAssistant, entry) -> None:
    """Serve the panel resources and register the setup panel once."""
    integration_data = hass.data.setdefault(DOMAIN, {})
    if not integration_data.get("panel_static_registered"):
        await hass.http.async_register_static_paths([
            StaticPathConfig(PANEL_PATH, str(STATIC_DIRECTORY), cache_headers=False)
        ])
        integration_data["panel_static_registered"] = True

    if not integration_data.get("panel_commands_registered"):
        websocket_api.async_register_command(hass, websocket_get_setup)
        websocket_api.async_register_command(hass, websocket_save_setup)
        integration_data["panel_commands_registered"] = True

    if frontend.async_panel_exists(hass, PANEL_URL):
        return

    await panel_custom.async_register_panel(
        hass=hass,
        frontend_url_path=PANEL_URL,
        config_panel_domain=DOMAIN,
        webcomponent_name="dynamic-load-management-panel",
        module_url=f"{PANEL_PATH}/panel.js",
        sidebar_title="Lastmanagement",
        sidebar_icon="mdi:transmission-tower",
        require_admin=True,
        config={"entry_id": entry.entry_id},
    )


@callback
def async_remove_panel(hass: HomeAssistant) -> None:
    """Remove the setup panel when the integration is unloaded."""
    frontend.async_remove_panel(hass, PANEL_URL, warn_if_unknown=False)
