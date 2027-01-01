## Home Assistant integration with Orca Energy 

This is early preview of integration. There is still lots of polishing to do as well as figuring out what some of the values mean. It was only tested with heat pump Orca Energy Duo 200 with Floor Heating, and two outlets for Hot Water. 

## Requirements
Orca Heat Pump should be accessible via network by HA. First test your access by connecting to http://{ip_addr_of_orca_hp}. You should see login prompt. Try default admin/admin credentials, it should let you in.

## Installation
For now, just copy folder orca-ha to your custom_components directory and go to Settings -> Devices & Services -> + Add Integration -> Search for "Orca"

Now configure integration using admin/admin, and domain or IP address of Orca Heat Pump. That is it, around 20 entities should be added - Climate, Sensors and Binary Sensors

## Changing Sensors and Binary Sensors
For now, everything in config.yml will be added as entity. If type is set to "boolean", it will become binary sensor, else normal sensor. I managed to dump all field names (a.k.a tags) from heat pump. They are available in "others/all_fields.txt" and can be added to config.yml if you know the type and unit.

## Estimated power
The heat pump does not measure its own electricity. `HP Estimated Power` works out how many watts it draws from what it does report: the power of the outdoor unit in %, the outside temperature, the temperature of the water in the heat pump, and whether it heats, defrosts or only runs its pump.

The numbers for this are in `custom_components/orca/power_estimate.yml`. They were found for one heat pump by comparing it with an energy meter, and checked with 2229 runs in three years. For that heat pump the estimate is about 1 % off on a typical day. For another one they have to be found again.

- Below -7 °C outside it is hardly checked, as there were only 6 hours of that. The electric heater is not included.
- Cooling was never measured, so the sensor is unknown while the heat pump cools.
- What the heat pump draws in standby is not included.

`HP Estimated Energy` adds this up to kWh. To see it in the Energy dashboard, add it there under the individual devices. It counts from the day it is installed and goes on after a restart; time in which the heat pump or Home Assistant can not be reached does not count.
