"""Create a configuration entry for the graphical setup panel."""

from homeassistant import config_entries

from .const import DOMAIN


class DlmFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Create the single controller entry."""

    VERSION = 1
    MINOR_VERSION = 2

    @staticmethod
    def async_get_options_flow(config_entry):
        """Return the fallback options flow for older Home Assistant versions."""
        return DlmOptions()

    async def async_step_user(self, user_input=None):
        """Create an empty entry; configuration continues in the graphical panel."""
        await self.async_set_unique_id("main")
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title="Dynamic Load Management",
            data={
                "topology": {
                    "margin": 1,
                    "interval": 5,
                    "max_age": 60,
                    "confirmation_duration_s": 10,
                    "confirmation_timeout_s": 120,
                    "nodes": [],
                    "chargers": [],
                    "batteries": [],
                }
            },
        )


class DlmOptions(config_entries.OptionsFlow):
    """Direct users to the graphical configuration panel."""

    async def async_step_init(self, user_input=None):
        """The integration's options are managed by its panel."""
        return self.async_abort(reason="configure_in_panel")
