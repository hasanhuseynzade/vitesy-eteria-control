from homeassistant.components.sensor import SensorEntity, SensorDeviceClass, SensorStateClass
from .const import DOMAIN
from .entity import EteriaEntity

SENSORS = (
    ("air_quality_score", "Air quality score", None, "%", None),
    ("carbon_dioxide", "Carbon dioxide", SensorDeviceClass.CO2, "ppm", "co2"),
    ("humidity", "Humidity", SensorDeviceClass.HUMIDITY, "%", "hum"),
    ("temperature", "Temperature", SensorDeviceClass.TEMPERATURE, "°C", "tmp"),
    ("volatile_organic_compounds", "Volatile organic compounds parts",
     SensorDeviceClass.VOLATILE_ORGANIC_COMPOUNDS_PARTS, "ppm", "voc"),
)

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(EteriaSensor(c, s) for c in hass.data[DOMAIN][entry.entry_id]
                       for s in SENSORS)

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
