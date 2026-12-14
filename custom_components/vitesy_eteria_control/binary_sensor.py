from homeassistant.components.binary_sensor import BinarySensorEntity, BinarySensorDeviceClass
from .entity import EteriaEntity
from .const import DOMAIN

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(EteriaConnected(c) for c in hass.data[DOMAIN][entry.entry_id])

class EteriaConnected(EteriaEntity, BinarySensorEntity):
    _attr_name = "Connected"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, coordinator):
        super().__init__(coordinator, "connected")

    @property
    def is_on(self):
        return self.coordinator.data.get("connected")
