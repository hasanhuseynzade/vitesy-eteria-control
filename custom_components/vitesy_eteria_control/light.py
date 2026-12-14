from homeassistant.components.light import LightEntity, ColorMode, ATTR_BRIGHTNESS
from .entity import EteriaEntity
from .const import DOMAIN

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(EteriaLight(c, key, name)
        for c in hass.data[DOMAIN][entry.entry_id]
        for key, name in [("led_in", "Inner LED"), ("led_out", "Outer LED")])

class EteriaLight(EteriaEntity, LightEntity):
    _attr_supported_color_modes = {ColorMode.BRIGHTNESS}
    _attr_color_mode = ColorMode.BRIGHTNESS

    def __init__(self, coordinator, key, name):
        super().__init__(coordinator, key)
        self.key = key
        self._attr_name = name

    @property
    def brightness(self):
        return round(self.coordinator.data.get(self.key, 0) * 255 / 100)

    @property
    def is_on(self):
        return self.brightness > 0

    async def async_turn_on(self, **kwargs):
        await self.coordinator.command({self.key: round(kwargs.get(ATTR_BRIGHTNESS, 255) * 100 / 255)})

    async def async_turn_off(self, **kwargs):
        await self.coordinator.command({self.key: 0})
