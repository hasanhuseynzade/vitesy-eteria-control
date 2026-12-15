from homeassistant.components.fan import FanEntity, FanEntityFeature
from .entity import EteriaEntity
from .const import DOMAIN

MODES = {"Off": "off", "Auto": "auto-e", "Silence": "silence-e",
         "Standard": "standard-e", "Performance": "performance-e",
         "Custom": "custom-e"}
STANDARD = {"mode": "standard-e", "standby": False, "fan": 50,
            "auto": False, "led_in": 100, "led_out": 100, "realtime": False}

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(entity for c in hass.data[DOMAIN][entry.entry_id]
                       for entity in (EteriaFan(c), EteriaHomeKitFan(c)))

class EteriaFan(EteriaEntity, FanEntity):
    _attr_name = None
    _attr_supported_features = (FanEntityFeature.SET_SPEED | FanEntityFeature.PRESET_MODE |
                                FanEntityFeature.TURN_ON | FanEntityFeature.TURN_OFF)
    _attr_preset_modes = ["auto", "silence", "standard", "performance", "custom"]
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
        if not self.is_on:
            return None
        mode = self.coordinator.data.get("mode")
        return next((name.lower() for name, value in MODES.items()
                     if value == mode and name != "Off"), None)

    async def async_turn_on(self, percentage=None, preset_mode=None, **kwargs):
        if preset_mode is not None:
            await self.async_set_preset_mode(preset_mode)
        elif percentage is not None:
            await self.async_set_percentage(percentage)
        else:
            if self.is_on:
                return
            mode = self.coordinator.last_mode
            if mode == "custom-e":
                settings = dict(self.coordinator.last_custom)
                self.coordinator.custom_speed = settings["fan"]
                await self.coordinator.command({**settings, "mode": mode,
                                                "standby": False, "auto": False,
                                                "realtime": True})
            else:
                name = next((name for name, value in MODES.items()
                             if value == mode and name != "Off"), "Standard")
                await self.async_set_preset_mode(name)

    async def async_turn_off(self, **kwargs):
        await self.coordinator.command({"mode": "off", "standby": True, "realtime": False})

    async def async_set_percentage(self, percentage):
        if percentage == 0:
            await self.async_turn_off()
        else:
            self.coordinator.custom_speed = percentage
            await self.coordinator.command({"mode": "custom-e", "standby": False,
                                            "auto": False, "fan": percentage, "realtime": True})

    async def async_set_preset_mode(self, preset_mode):
        preset_mode = preset_mode.capitalize()
        data = self.coordinator.data
        state = {"mode": MODES[preset_mode],
                 "realtime": preset_mode == "Custom"}
        if preset_mode == "Off":
            state["standby"] = True
        else:
            state.update(standby=False, auto=preset_mode == "Auto")
        fixed = {"Silence": (25, 100, 0), "Standard": (50, 100, 100),
                 "Performance": (100, 100, 100)}
        if preset_mode in fixed:
            state.update(zip(("fan", "led_in", "led_out"), fixed[preset_mode]))
        elif preset_mode == "Custom":
            state.update(fan=self.coordinator.custom_speed,
                         led_in=int(data.get("led_in", 0)),
                         led_out=int(data.get("led_out", 0)))
        if data.get("utc"):
            state["utc"] = data["utc"]
        await self.coordinator.command(state)


class EteriaHomeKitFan(EteriaFan):
    """Optional HomeKit-specific control with a single automatic preset."""
    _attr_name = "HomeKit"
    _attr_entity_registry_enabled_default = False
    _attr_preset_modes = ["auto"]

    def __init__(self, coordinator):
        EteriaEntity.__init__(self, coordinator, "fan_homekit")

    @property
    def preset_mode(self):
        return "auto" if super().preset_mode == "auto" else None
