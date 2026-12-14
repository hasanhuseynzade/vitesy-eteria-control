import logging
import voluptuous as vol
from aiovitesy.api import VitesyApi
from homeassistant import config_entries
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

class EteriaConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                api = VitesyApi(user_input[CONF_EMAIL], user_input[CONF_PASSWORD],
                                async_get_clientsession(self.hass))
                await api.login()
                devices = await api.get_all_devices()
                if not any(d.model.upper().startswith("ET") for d in devices.values()):
                    errors["base"] = "no_devices"
                else:
                    await self.async_set_unique_id(user_input[CONF_EMAIL].strip().lower())
                    self._abort_if_unique_id_configured()
                    return self.async_create_entry(title="Vitesy Eteria", data=user_input)
            except Exception as exc:
                _LOGGER.debug("Vitesy login failed: %s", type(exc).__name__)
                errors["base"] = "cannot_connect"
        return self.async_show_form(step_id="user", errors=errors, data_schema=vol.Schema({
            vol.Required(CONF_EMAIL): str, vol.Required(CONF_PASSWORD): str,
        }))
