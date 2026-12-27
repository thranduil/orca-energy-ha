from homeassistant.components.water_heater import WaterHeaterEntity, WaterHeaterEntityFeature
from homeassistant.const import UnitOfTemperature, ATTR_TEMPERATURE
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.core import callback
from typing import Any
from logging import getLogger

_LOGGER = getLogger(__name__)
DOMAIN = 'orca'

WH_ACTION_IDLE = "idle"
WH_ACTION_HEAT = "heating"

async def async_setup_entry(hass, entry, async_add_entities, discovery_info=None):
    _LOGGER.info(f'Configuring ORCA water heater')
    orca = hass.data[DOMAIN]['orca_obj']
    coordinator = hass.data[DOMAIN][entry.entry_id]

    async_add_entities(
            [OrcaWaterHeater(coordinator, orca)]
        )

class OrcaWaterHeater(CoordinatorEntity, WaterHeaterEntity):
    def __init__(self, coordinator, orca):
        super().__init__(coordinator, orca)
        self.orca = orca
        self.coordinator = coordinator
        self._attr_name = 'orca_water_heater'
        self._attr_unique_id = 'b53d1ef8-17b9-49ca-8c82-73f16a4b9b5b'
        self._attr_temperature_unit = UnitOfTemperature.CELSIUS
        self._attr_min_temp = 30.0
        self._attr_max_temp = 60.0
        self._attr_current_temperature = float()
        self._attr_target_temperature = float()
        
        self._attr_current_operation = WH_ACTION_IDLE
        self._attr_operation_list = [WH_ACTION_IDLE, WH_ACTION_HEAT]

        self._attr_supported_features = (
            WaterHeaterEntityFeature.TARGET_TEMPERATURE
            | WaterHeaterEntityFeature.AWAY_MODE
        )

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        
        self._attr_target_temperature = self.coordinator.value('2_Temp_vode_sanitarna')
        self._attr_current_temperature = self.coordinator.value('2_Poti3')

        valve_status = self.coordinator.value('2_Preklop_PV1')
        self._attr_current_operation = None if valve_status is None else WH_ACTION_IDLE
        if valve_status == 'hot_water':
            self._attr_current_operation = self.coordinator.value('2_Rezim_delov_TC')
        
        self.async_write_ha_state()

    @property
    def is_away_mode_on(self):
        """Return True if hot water heating is disabled"""
        turned_on = self.coordinator.value('2_SV_vklop')
        return None if turned_on is None else not turned_on

    def set_temperature(self, **kwargs: Any) -> None:
        if temperature := kwargs.get(ATTR_TEMPERATURE, 0) * 10:
            resp = self.orca.set_value('2_Temp_vode_sanitarna', temperature)

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Set it, then ask the heat pump right away what it has now."""
        await super().async_set_temperature(**kwargs)
        await self.coordinator.async_request_refresh()

    def turn_away_mode_on(self) -> None:
        """Disable hot water heating."""
        self.orca.set_value('2_SV_vklop', 0)

    async def async_turn_away_mode_on(self) -> None:
        """Set it, then ask the heat pump right away what it has now."""
        await super().async_turn_away_mode_on()
        await self.coordinator.async_request_refresh()

    def turn_away_mode_off(self) -> None:
        """Enable hot water heating."""
        self.orca.set_value('2_SV_vklop', 1)

    async def async_turn_away_mode_off(self) -> None:
        """Set it, then ask the heat pump right away what it has now."""
        await super().async_turn_away_mode_off()
        await self.coordinator.async_request_refresh()
