from homeassistant.components.fan import FanEntity, FanEntityFeature
from .entity import EteriaEntity
from .const import DOMAIN

MODES = {"Auto": "auto-e", "Silence": "silence-e", "Standard": "standard-e",
         "Performance": "performance-e", "Custom": "custom-e"}
STANDARD = {"mode": "standard-e", "standby": False, "fan": 50,
            "auto": False, "led_in": 100, "led_out": 100}

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(EteriaFan(c) for c in hass.data[DOMAIN][entry.entry_id])

class EteriaFan(EteriaEntity, FanEntity):
    _attr_name = None
    _attr_supported_features = (FanEntityFeature.SET_SPEED | FanEntityFeature.PRESET_MODE |
                                FanEntityFeature.TURN_ON | FanEntityFeature.TURN_OFF)
    _attr_preset_modes = list(MODES)
    _attr_speed_count = 100

    def __init__(self, coordinator):
        super().__init__(coordinator, "fan")

    @property
    def is_on(self):
        return not self.coordinator.data.get("standby", True)

    @property
    def percentage(self):
        return int(self.coordinator.data.get("fan", 0)) if self.is_on else 0

    @property
    def preset_mode(self):
        return next((k for k, v in MODES.items() if v == self.coordinator.data.get("mode")), None)

    async def async_turn_on(self, percentage=None, preset_mode=None, **kwargs):
        if preset_mode is not None:
            await self.async_set_preset_mode(preset_mode)
        elif percentage is not None:
            await self.async_set_percentage(percentage)
        else:
            await self.coordinator.command(dict(STANDARD))

    async def async_turn_off(self, **kwargs):
        await self.coordinator.command({"mode": "off", "standby": True})

    async def async_set_percentage(self, percentage):
        if percentage == 0:
            await self.async_turn_off()
        else:
            await self.coordinator.command({"mode": "custom-e", "standby": False,
                                            "auto": False, "fan": percentage})

    async def async_set_preset_mode(self, preset_mode):
        if preset_mode == "Standard":
            await self.coordinator.command(dict(STANDARD))
            return
        # Experimental: speeds and automatic behavior require device validation.
        speeds = {"Silence": 25, "Performance": 100, "Custom": 50}
        state = {"mode": MODES[preset_mode], "standby": False, "auto": preset_mode == "Auto"}
        if preset_mode in speeds:
            state["fan"] = speeds[preset_mode]
        await self.coordinator.command(state)
