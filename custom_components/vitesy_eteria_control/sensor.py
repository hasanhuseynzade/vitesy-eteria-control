from homeassistant.components.sensor import SensorEntity, SensorDeviceClass, SensorStateClass
from .const import DOMAIN
from .entity import EteriaEntity

SENSORS = (
    ("air_quality_score", "Air quality score", None, "%", None),
    ("carbon_dioxide", "CO2", SensorDeviceClass.CO2, "ppm", "co2"),
    ("humidity", "Humidity", SensorDeviceClass.HUMIDITY, "%", "hum"),
    ("temperature", "Temperature", SensorDeviceClass.TEMPERATURE, "°C", "tmp"),
    ("volatile_organic_compounds", "VOC",
     SensorDeviceClass.VOLATILE_ORGANIC_COMPOUNDS_PARTS, "ppm", "voc"),
)

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(EteriaSensor(c, s) for c in hass.data[DOMAIN][entry.entry_id]
                       for s in SENSORS)
    async_add_entities(EstimatedTVOC(c) for c in hass.data[DOMAIN][entry.entry_id])

class EteriaSensor(EteriaEntity, SensorEntity):
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator, description):
        key, name, device_class, unit, reading = description
        super().__init__(coordinator, key)
        self._attr_name = name
        self._attr_device_class = device_class
        self._attr_native_unit_of_measurement = unit
        self.reading = reading
        if reading is None:
            self._attr_icon = "mdi:air-filter"
            self._attr_suggested_display_precision = 0

    @property
    def native_value(self):
        device = self.coordinator.device
        if self.reading is None:
            score = device.measurement.get("score")
            return score * 100 if isinstance(score, (int, float)) else None
        reading = device.readings.get(self.reading)
        return reading.value if reading is not None else None


class EstimatedTVOC(EteriaEntity, SensorEntity):
    """Approximate VOC mass concentration using toluene equivalent at 25 C."""
    _attr_name = "TVOC (Estimated, toluene equivalent)"
    _attr_device_class = SensorDeviceClass.VOLATILE_ORGANIC_COMPOUNDS
    _attr_native_unit_of_measurement = "µg/m³"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_registry_enabled_default = False

    def __init__(self, coordinator):
        super().__init__(coordinator, "tvoc_estimated")

    @property
    def native_value(self):
        reading = self.coordinator.device.readings.get("voc")
        if reading is None or reading.unit != "ppm" or not isinstance(reading.value, (int, float)):
            return None
        return round(reading.value * 92.14 / 24.45 * 1000, 1)
