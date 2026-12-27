from logging import getLogger
from time import monotonic
from homeassistant.components.sensor import SensorEntity
from homeassistant.core import callback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .power_estimate import TAG_PERCENT, PowerEstimate, read_settings

_LOGGER = getLogger(__name__)
DOMAIN = 'orca'
SENSOR_TYPES = ['multimode', 'power_factor', 'temperature']

async def async_setup_entry(hass, entry, async_add_entities, discovery_info=None):
    _LOGGER.info(f'Configuring ORCA sensors')
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        OrcaSensor(coordinator, tag) for tag, obj in coordinator.data.items() if obj.type in SENSOR_TYPES
    )
    if TAG_PERCENT in coordinator.data:
        settings = await hass.async_add_executor_job(read_settings)
        async_add_entities([OrcaEstimatedPower(coordinator, PowerEstimate(settings))])

class OrcaSensor(CoordinatorEntity, SensorEntity):
    def __init__(self, coordinator, tag):
        """Pass coordinator to CoordinatorEntity."""
        super().__init__(coordinator)
        self.tag = tag
        _type = self.coordinator.data[self.tag].type
        if _type not in ['temperature', 'multimode', 'power_factor']:
            return
        _LOGGER.debug(f'Setting up sensor {self.coordinator.data[self.tag].name}')
        if _type != 'multimode':  # this is not a supported option
            self._attr_device_class = _type
        if _type in ['temperature', 'power_factor']:  # lets Home Assistant keep long-term statistics
            self._attr_state_class = 'measurement'
        _unit = self.coordinator.data[self.tag].unit
        _LOGGER.debug(f'Unit is {_unit}')
        if _unit:
            self._attr_native_unit_of_measurement = _unit
        self._attr_name = self.coordinator.data[self.tag].name
        self._attr_unique_id = self.coordinator.data[self.tag].name

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        self._attr_native_value  = self.coordinator.data[self.tag].value
        self.async_write_ha_state()


class OrcaEstimatedPower(CoordinatorEntity, SensorEntity):
    """What the heat pump draws now, worked out from its other sensors. It is not measured."""
    _attr_name = 'HP Estimated Power'
    _attr_unique_id = 'HP Estimated Power'
    _attr_device_class = 'power'
    _attr_state_class = 'measurement'
    _attr_native_unit_of_measurement = 'W'
    _attr_suggested_display_precision = 0

    def __init__(self, coordinator, estimate):
        super().__init__(coordinator)
        self.estimate = estimate
        self._attr_native_value = estimate.update(coordinator.data, monotonic())

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        if self.coordinator.last_update_success:
            self._attr_native_value = self.estimate.update(self.coordinator.data, monotonic())
        self.async_write_ha_state()
