from datetime import timedelta
import asyncio
import logging
from time import monotonic
from aiovitesy.api import VitesyApi
from aiovitesy.mqtt import get_shadow
from homeassistant.const import CONF_EMAIL, CONF_PASSWORD
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from .const import DOMAIN
from .api import set_shadow_state

PLATFORMS = ["fan", "light", "binary_sensor", "select", "sensor", "number"]
_LOGGER = logging.getLogger(__name__)

class EteriaCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, api, device):
        super().__init__(hass, _LOGGER, name="Vitesy Eteria",
                         update_interval=timedelta(minutes=5))
        self.api = api
        self.device = device
        self.lock = asyncio.Lock()
        self.pending = {}
        self.pending_until = 0
        self.measurement_refresh = monotonic()
        self.certificate = None
        self.certificate_until = 0
        self.retry_until = 0
        self.retry_delay = 300
        self.custom_speed = 50
        self.last_mode = "standard-e"
        self.last_custom = {"fan": 50, "led_in": 100, "led_out": 100}
        self.mode_store = Store(hass, 1, f"{DOMAIN}.{device.device_id}.last_mode")

    async def async_restore_mode(self):
        saved = await self.mode_store.async_load() or {}
        self.last_mode = saved.get("mode", self.last_mode)
        self.last_custom.update(saved.get("custom", {}))
        self.custom_speed = self.last_custom["fan"]

    def remember_mode(self, state):
        mode = state.get("mode")
        if state.get("standby") is not False or mode not in (
            "auto-e", "silence-e", "standard-e", "performance-e", "custom-e"
        ):
            return
        previous = (self.last_mode, dict(self.last_custom))
        self.last_mode = mode
        if mode == "custom-e":
            for key in self.last_custom:
                if isinstance(state.get(key), (int, float)):
                    self.last_custom[key] = int(state[key])
        if previous != (self.last_mode, self.last_custom):
            self.mode_store.async_delay_save(
                lambda: {"mode": self.last_mode, "custom": dict(self.last_custom)}, 1
            )

    async def async_certificate(self):
        if self.certificate is None or monotonic() >= self.certificate_until:
            self.certificate = await self.api.get_certificate()
            self.certificate_until = monotonic() + 3600
        return self.certificate

    def defer_requests(self, exc):
        self.retry_until = monotonic() + self.retry_delay
        self.retry_delay = min(self.retry_delay * 2, 3600)
        self.certificate = None
        _LOGGER.warning("Vitesy request failed (%s); retry deferred", type(exc).__name__)

    async def _async_update_data(self):
        try:
            async with self.lock:
                if monotonic() < self.retry_until:
                    raise UpdateFailed("Vitesy retry cooldown")
                if monotonic() - self.measurement_refresh >= 600:
                    try:
                        devices = await self.api.get_all_devices()
                        fresh = devices.get(self.device.device_id)
                        if fresh is not None:
                            self.device = fresh
                    except Exception as exc:
                        self.defer_requests(exc)
                        raise UpdateFailed(type(exc).__name__) from exc
                    self.measurement_refresh = monotonic()
                cert = await self.async_certificate()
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
                self.remember_mode(reported)
                reported["custom_speed"] = self.custom_speed
                self.retry_delay = 300
                return reported
        except UpdateFailed:
            raise
        except Exception as exc:
            self.defer_requests(exc)
            raise UpdateFailed(type(exc).__name__) from exc

    async def command(self, state):
        async with self.lock:
            if monotonic() < self.retry_until:
                raise UpdateFailed("Vitesy retry cooldown")
            try:
                cert = await self.async_certificate()
                await set_shadow_state(cert, self.device.device_id, state)
            except Exception as exc:
                self.defer_requests(exc)
                raise
            expected = dict(state)
            if state.get("standby") is True:
                expected.update(fan=0, led_in=0, led_out=0)
            self.pending = expected
            self.pending_until = monotonic() + 10
            updated = {**(self.data or {}), **self.pending, "custom_speed": self.custom_speed}
            self.remember_mode(updated)
            self.async_set_updated_data(updated)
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
            await coordinator.async_restore_mode()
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
