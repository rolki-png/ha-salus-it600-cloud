# Supported devices

One EU Premium account's device shadow, read in October 2026, is the inventory below. The entities are what this integration creates.

## Thermostat

The account shadow has a thermostat on endpoint 9, cluster `sIT600TH`. That is the SQ610 climate device.

The climate entity offers heat and off. Presets are schedule, manual, and frost protection. The target temperature is the heating setpoint. A slider drag waits 0.3 seconds, then the integration writes the last value. The current temperature comes from `LocalTemperature_x100`. The minimum and maximum follow `MinHeatSetpoint_x100` and `MaxHeatSetpoint_x100` when those cells are integers. A missing minimum stays at 5°C. A missing maximum stays at 35°C.

A thermostat that reports `CoolingControl` as the integer 1 and `CoolingSetpoint_x100` as an integer gets a heat and cool target range in place of the single target temperature. Heat-only thermostats often report a leftover cooling setpoint below the heating setpoint, so the setpoint alone does not add the range. The low end is the heating setpoint and the high end is the cooling setpoint. Setting the range publishes both setpoints and a manual hold in one update, after the same 0.3 second wait. The range uses the same minimum and maximum as the heating slider. Any other thermostat keeps the single target temperature only.

Cool stays disabled. `SystemMode` is in the shadow. The integer that means cool is not proven, so the entity does not offer cool, and a range write leaves `SystemMode` alone.

### Sensors

The thermostat gets these sensors when the matching shadow cell is present.

- Temperature, from the room reading.
- Humidity, when `SunnySetpoint_x100` is present and not 0. The Salus temperature curve labels that cell Humidity. The cloud integer is already a percent: 60 is 60%. It is not scaled like `LocalTemperature_x100`. A thermostat without a humidity sensor, such as the hard-wired `it600ThermHW_AC`, reports 0.
- Heating setpoint.
- Floor temperature, on a thermostat with a floor probe. See Floor probe below.
- Cooling setpoint, only when `CoolingControl` is the integer 1 or `CoolingSetpoint_x100` is present. The sensor does not turn on cool mode.
- Battery level, the raw `BatteryLevel` integer. There is no percent unit, so a reported 0 stays 0.
- Signal strength, `LastMessageRSSI_d`, in dBm.
- Link quality, `LastMessageLQI_d`, as a raw integer.

### Binary sensors

- Running state, from `RunningState`. The integer 1 means heating. Any other integer means idle. A missing or non-integer value stays unknown.
- Problem. The sensor exists when the thermostat has reported `Error01` through `Error32`. It is on when any of those values is the integer 1. The `error_codes` attribute lists those codes.

### Lock

Keypad lock exists when `LockKey` is present. Lock and unlock write `SetLockKey`.

## Ambient temperature and shadow flags

Any device whose shadow reports one of these cells on any endpoint gets the matching entity. When several endpoints report the same cell, the lowest endpoint wins. Each entity is added beside the entities a device already had, so no existing entity changes its id or its source.

- Ambient temperature, from `sTempS:MeasuredValue_x100`, in hundredths of a degree. A value that is not an integer shows as unknown.
- Zone alarm, a binary sensor from `sIASZS:ErrorIASZSAlarmed1`. The integer 1 is on, any other integer is off, and a value that is not an integer is unknown.
- Occupancy, a binary sensor from `sOccupS:Occupancy`, read the same way.

The device class of both binary sensors is door for OS600 and motion for MS600. Otherwise the existing type and model rules apply, and occupancy falls back to the occupancy class.

## Humidity

`SunnySetpoint_x100` is the humidity cell. The Salus app shows it on the temperature curve. A thermostat that reports the key gets a humidity sensor, and the climate entity reports the same percent. A thermostat without the key gets neither. Home Assistant history records the sensor, so the percent is available beside temperature.

## Floor probe

`CloudySetpoint_x100` is the floor probe reading, in hundredths of a degree like `LocalTemperature_x100`. The Salus app shows it under the underfloor heating icon: a cloud value of 1999 appears as 20°.

`OUTSensorProbe` decides whether a thermostat gets the sensor. The integer 1 adds it, and any other value hides it, even when `CloudySetpoint_x100` is present. The cell name suggests other models may use it for a setpoint, so the probe flag wins. A thermostat that does not report `OUTSensorProbe` gets the sensor when `CloudySetpoint_x100` is present.

A reading of exactly 0 means no reading, as with humidity. A thermostat sends it while a probe is set up but not reporting yet, so the sensor shows unknown. Without a probe flag, a 0 floor cell adds no sensor.

`OUTSensorType` is 0 on the thermostats seen reporting a floor reading. One `it600ThermHW_AC` reported type 1 with a reading of 0. The integration does not read the type yet.

## Wiring centre

Endpoint 8 reports cluster `sIT600WC`. The shadow includes wiring-centre errors `Error10` through `Error20`, `Error26` through `Error29`, and `ErrorCodeWC_d`. The integration creates no entities for those cells. The thermostat problem sensor ignores them.

## Boiler receiver

Endpoint 7 reports `sIT600I:RelayStatus`, plus `Mode` and the link counters `LastMessageLQI_d` and `LastMessageRSSI_d`. A switch entity reads `ep9:sOnOffS:OnOff` on a device whose type is switch or relay, or whose model starts with RS600, SPE600, SR600, or SP600. A device type `Smart_Relay` is a switch too. SP600 is assumed to use the same `OnOff` cell as SR600. `RelayStatus` on endpoint 7 does not become a switch.

## Other devices the code still creates

The climate check also accepts model prefixes HTRP-RF, TS600, VS10, VS20, SQ610, FC600, C900T, and TRV3RF. Any device whose shadow reports `ep9:sIT600TH` cells is a thermostat too, whatever its model is called. The hard-wired `it600ThermHW_AC` is found that way.

Devices can sit inside floor or room groups made in the Salus app. The cloud then nests them, and any OneTouch rules, one level down in the gateway details. A group has an `items` list but no device code. Setup reads grouped and ungrouped devices alike.

When the device list contains them, the integration also creates these entities.

- A switch for RS600, SPE600, SR600, or SP600, or for a device of type `Smart_Relay`.
- A binary sensor for a door, a window, motion, occupancy, or a WLS contact. A WLS contact uses the moisture class. A window contact is a window, and a door contact is a door. A contact with no state field stays unknown.
- A button for a OneTouch rule you created. A rule whose name starts with `_` is skipped.
- A temperature sensor for a device whose type is a temperature sensor.

The gateway is a Home Assistant device. Its network settings and AWS IoT properties are not entities.
