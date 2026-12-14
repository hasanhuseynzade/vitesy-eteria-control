from homeassistant.components.number import NumberEntity, NumberMode, RestoreNumber
from .entity import EteriaEntity
from .const import DOMAIN

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(CustomSpeed(c) for c in hass.data[DOMAIN][entry.entry_id])

class CustomSpeed(EteriaEntity, RestoreNumber):
    _attr_name = "Custom fan speed"
    _attr_icon = "mdi:fan"
    _attr_native_min_value = 0
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_native_unit_of_measurement = "%"
    _attr_mode = NumberMode.SLIDER

    def __init__(self, coordinator):
        super().__init__(coordinator, "custom_speed")

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        last = await self.async_get_last_number_data()
        if self.coordinator.data.get("mode") == "custom-e":
            self.coordinator.custom_speed = int(self.coordinator.data.get("fan", 50))
        elif last is not None and last.native_value is not None:
            self.coordinator.custom_speed = int(last.native_value)

    @property
    def native_value(self):
        if self.coordinator.data.get("mode") == "custom-e":
            return int(self.coordinator.data.get("fan", self.coordinator.custom_speed))
        return self.coordinator.custom_speed

    async def async_set_native_value(self, value):
        self.coordinator.custom_speed = int(value)
        if self.coordinator.data.get("mode") == "custom-e":
            await self.coordinator.command({"mode": "custom-e", "standby": False,
                                            "auto": False, "realtime": True,
                                            "fan": int(value)})
        self.async_write_ha_state()

    def _handle_coordinator_update(self):
        self.async_write_ha_state()
