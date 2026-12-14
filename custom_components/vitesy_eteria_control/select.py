from homeassistant.components.select import SelectEntity
from .const import DOMAIN
from .entity import EteriaEntity
from .fan import MODES, EteriaFan

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(EteriaMode(c) for c in hass.data[DOMAIN][entry.entry_id])

class EteriaMode(EteriaEntity, SelectEntity):
    _attr_name = "Mode"
    _attr_icon = "mdi:air-purifier"
    _attr_options = list(MODES)

    def __init__(self, coordinator):
        super().__init__(coordinator, "mode")

    @property
    def current_option(self):
        return next((k for k, v in MODES.items()
                     if v == self.coordinator.data.get("mode")), None)

    async def async_select_option(self, option):
        await EteriaFan.async_set_preset_mode(self, option)
