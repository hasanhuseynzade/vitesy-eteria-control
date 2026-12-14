from datetime import timedelta
import asyncio
import logging
from time import monotonic
from aiovitesy.api import VitesyApi
from aiovitesy.mqtt import get_shadow
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from .const import DOMAIN
from .api import set_shadow_state

PLATFORMS = ["fan", "light", "binary_sensor", "select", "sensor", "number"]
_LOGGER = logging.getLogger(__name__)

class EteriaCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, api, device):
        super().__init__(hass, _LOGGER, name="Vitesy Eteria",
                         update_interval=timedelta(seconds=5))
        self.api = api
        self.device = device
        self.lock = asyncio.Lock()
        self.pending = {}
        self.pending_until = 0
        self.measurement_refresh = monotonic()
        self.custom_speed = 50

    async def _async_update_data(self):
        try:
            async with self.lock:
                if monotonic() - self.measurement_refresh >= 300:
                    try:
                        devices = await self.api.get_all_devices()
                        fresh = devices.get(self.device.device_id)
                        if fresh is not None:
                            self.device = fresh
                    except Exception:
                        _LOGGER.warning("Could not refresh Eteria measurements")
                    self.measurement_refresh = monotonic()
                cert = await self.api.get_certificate()
                shadow = await get_shadow(cert, self.device.device_id)
                reported = dict(shadow["state"]["reported"])
                if self.pending:
                    if monotonic() >= self.pending_until:
                        self.pending = {}
                    elif all(reported.get(k) == v for k, v in self.pending.items()):
                        self.pending = {}
                    else:
                        reported.update(self.pending)
                if reported.get("mode") == "custom-e" and isinstance(reported.get("fan"), (int, float)):
                    self.custom_speed = int(reported["fan"])
                reported["custom_speed"] = self.custom_speed
                return reported
        except Exception as exc:
            raise UpdateFailed(type(exc).__name__) from exc

    async def command(self, state):
        async with self.lock:
            cert = await self.api.get_certificate()
            await set_shadow_state(cert, self.device.device_id, state)
            expected = dict(state)
            if state.get("standby") is True:
                expected.update(fan=0, led_in=0, led_out=0)
            self.pending = expected
            self.pending_until = monotonic() + 10
            self.async_set_updated_data({**(self.data or {}), **self.pending, "custom_speed": self.custom_speed})
        await self.async_request_refresh()

async def async_setup_entry(hass, entry):
    api = VitesyApi(entry.data[CONF_EMAIL], entry.data[CONF_PASSWORD],
                    async_get_clientsession(hass))
    from homeassistant.exceptions import ConfigEntryNotReady
    try:
        await api.login()
        devices = await api.get_all_devices()
        coordinators = [EteriaCoordinator(hass, api, d) for d in devices.values()
                        if d.model.upper().startswith("ET")]
        if not coordinators:
            raise ConfigEntryNotReady("No Eteria devices")
        for coordinator in coordinators:
            await coordinator.async_config_entry_first_refresh()
    except Exception as exc:
        raise ConfigEntryNotReady(type(exc).__name__) from exc
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinators
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True

async def async_unload_entry(hass, entry):
    if await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        hass.data[DOMAIN].pop(entry.entry_id)
        return True
    return False
