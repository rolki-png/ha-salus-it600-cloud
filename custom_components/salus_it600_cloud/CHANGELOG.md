# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.7.1] - 2026-12-03

### Removed

- The heat and cool target range from 1.7.0. Heat-only SQ610 thermostats report `CoolingControl` 1 with a cooling setpoint, so 1.7.0 showed them a range instead of their single target temperature. Automations calling `climate.set_temperature` with `temperature` failed on them, and the `temperature` attribute was empty. Every thermostat has the single target again. The cooling setpoint sensor is unchanged.

## [1.7.0] - 2026-12-03

### Added

- C900T and TRV3RF are thermostats. SP600 and devices of type `Smart_Relay` are switches.
- An ambient temperature sensor (`ambient_temperature`) from `sTempS:MeasuredValue_x100`, and zone alarm (`zone_alarm`) and occupancy (`occupancy`) binary sensors from `sIASZS:ErrorIASZSAlarmed1` and `sOccupS:Occupancy`, on any device whose shadow reports them. The lowest endpoint wins. OS600 reads as a door and MS600 as motion.
- A heat and cool target range on thermostats that report `CoolingControl` 1 and an integer `CoolingSetpoint_x100`. It replaces the single target temperature on those thermostats. Setting it publishes both setpoints and a manual hold in one update. Heat-only thermostats keep exactly their current features, even though many report a leftover cooling setpoint, and HVAC modes are unchanged.
- A TLA+ model of the AWS IoT connection lifecycle runs in CI, with a lint that keeps paho callbacks to a hand-off.

### Fixed

- A command sent while the cloud connection drops and comes back waits for the new connection instead of failing with "The client is not currently connected".
- A connection that drops before any subscription is answered no longer turns push updates off until Home Assistant restarts. Only a subscription AWS IoT actually refuses does.
- Push updates are decided per subscribing connection, so a stale callback from an old connection cannot settle them.

## [1.6.1] - 2026-11-20

### Fixed

- Setup no longer fails when the cloud sends a device's `type` or `model` as null. The sensor and binary sensor platforms crashed and left every Salus sensor unavailable.
- A floor probe reading of exactly 0 is unknown instead of 0.00°C. Thermostats send 0 while a probe is set up but not reporting yet. Without a probe flag, a 0 floor cell adds no sensor.

## [1.6.0] - 2026-11-20

### Fixed

- Devices inside floor or room groups made in the Salus app are found again. With groups, the cloud nests devices and OneTouch rules one level down, and setup found no devices at all.
- A thermostat model missing from the model and name lists, such as the hard-wired `it600ThermHW_AC`, gets a climate entity when its shadow reports thermostat cells.
- A humidity of 0 no longer shows as 0%. Thermostats without a humidity sensor report 0, so they get no humidity sensor and the climate entity shows no humidity.

## [1.5.0] - 2026-11-20

### Added

- A floor temperature sensor on thermostats with a floor probe. The Salus app shows `CloudySetpoint_x100` as the floor reading, in hundredths of a degree. `OUTSensorProbe` 1 adds the sensor and any other value hides it. A thermostat that does not report `OUTSensorProbe` gets the sensor when the floor cell is present. Diagnostics now keep `OUTSensorProbe`.

## [1.4.0] - 2026-10-26

### Added

- A humidity sensor when the thermostat reports `SunnySetpoint_x100`. The Salus temperature curve labels that cell Humidity. The cloud integer is already a percent, so 60 is 60%. The climate entity shows the same reading, and Home Assistant history records the sensor.

## [1.3.0] - 2026-10-26

### Added

- Config entry diagnostics. The download leaves out the account email, the password, and gateway secrets. It keeps thermostat state, device identity, and whether AWS IoT refused push updates.
- Options for the poll interval, the poll interval while updates are pushed, the command confirmation delay, and how many failed polls open the cloud-unavailable repair.
- Discovery of devices that appear after the first setup. Home Assistant may remove a device only after a non-empty device list omits it.
- Thermostat sensors for battery level, signal strength, and link quality. Battery level is the raw `BatteryLevel` integer, with no percent unit.
- A problem binary sensor for thermostat `Error01` through `Error32`, and a keypad lock that writes `SetLockKey`.
- Translations for thermostat presets and those child entities. Entity ids stay the same.
- A cooling setpoint sensor when the shadow reports cooling. Cool stays disabled. The `SystemMode` value for cool is not proven.
- Setpoint writes wait 0.3 seconds, so a slider drag sends the last temperature.
- A repair when Salus Cloud stays unreachable.
- Manifest loggers for this integration and `paho.mqtt`, a brand logo, and [supported devices](../../docs/supported-devices.md).
- A Ruff check in CI.

### Removed

- Humidity and battery sensors that read REST fields the cloud shadow does not report. This account's shadow has no humidity property.

### Changed

- A WLS contact uses the moisture device class. A window contact is a window, and a door contact is a door. A binary sensor with no state field stays unknown.
- Climate minimum and maximum follow `MinHeatSetpoint_x100` and `MaxHeatSetpoint_x100` when those cells are integers. A missing minimum stays at 5°C. A missing maximum stays at 35°C.
- Home Assistant 2025.8 is the minimum. The options flow uses `OptionsFlowWithReload`, which that release added.

## [1.1.0] - 2026-09-11

### Added
- **Thermostat mode synchronization** (integration option "Synchronize thermostat modes"): changing the mode
  (off / schedule / manual / stand-by, including `climate.turn_on` / `climate.turn_off`) of one thermostat in
  Home Assistant applies it to all thermostats of the same gateway at once. Target temperatures are not synchronized.
- Device state changes pushed over AWS IoT MQTT (shadow documents); polling runs every 5 minutes as a safety net.
  Falls back to polling every 30 seconds when AWS IoT does not allow the subscription.
- `climate.turn_on` / `climate.turn_off` support.
- Reauthentication flow when Salus Cloud rejects the password.
- Test suite for API client, MQTT connection, device state tracking, coordinator and entities.

### Fixed
- Thermostats no longer show made-up `heat` / `manual` / no temperature for ~30 seconds when one Salus API call
  fails; the last known state is kept and entities become unavailable only after 10 minutes without data.
- API timeouts are reported as connection errors (previously empty error messages).
- MQTT publish can no longer block forever; the previous MQTT client is always stopped before reconnecting.
- Commanded state is shown immediately and a poll arriving before the device applies the command no longer reverts it.
- Token validity is read from the token instead of assuming 3 hours.
- Failed MQTT connection no longer reports a misleading "no current event loop" error.

### Changed
- Gateways, devices and OneTouch rules are cached and re-read every 15 minutes; regular polling fetches only device
  states (1 API request instead of 3).
- MQTT connection is established at startup and AWS credentials are renewed in the background, so commands are sent
  immediately without looking up device index or gateway first.
- API responses (containing personal data) are no longer logged.
- Code split into `api.py` (REST), `mqtt.py` (AWS IoT), `state.py`, `coordinator.py` and `entity.py`; `gateway.py` removed.
- paho-mqtt callback API version 2 (`paho-mqtt>=2.0.0`); devices link to the gateway with `via_device_id`.

## [1.0.3] - 2025-11-12

### Fixed
- 🐛 **Critical: AWS IoT credentials expiration**
  - Fixed issue where credentials expired after ~1 hour causing all control operations to fail
  - Error symptoms: "WebSocket handshake error, connection not upgraded" and MQTT rc=7 (not authorized)
  - Added `_aws_credentials_expiry` field to track credential expiration time
  - Parse expiration timestamp from AWS GetCredentialsForIdentity response
  - Automatically refresh credentials 5 minutes before expiration
  - Disconnect and reconnect MQTT client when credentials are refreshed
  - Improved error handling for MQTT disconnections during publish operations
  - Added retry logic for publish operations after reconnection

### Changed
- AWS IoT credentials now automatically renewed before expiration
- MQTT client properly disconnects before credential refresh
- Better connection state management (check both flag and actual connection)

### Technical Details
- Credentials from Cognito Identity Pool expire after ~1 hour
- `_ensure_mqtt_connected()` now checks expiration before every connection
- Fallback expiration: 1 hour if timestamp not provided by AWS
- This ensures uninterrupted device control functionality 24/7

## [1.0.2] - 2025-10-31

### Fixed
- 🐛 **HVAC action state detection**
  - Fixed typo in `hvac_action` property causing incorrect state display
  - Changed `ep9:sIT600_TH:RunningState` to `ep9:sIT600TH:RunningState`
  - Now correctly shows "heating" or "idle" based on actual thermostat state
  - Running state attribute was showing correctly, but hvac_action wasn't
- 📝 **Logging improvements**
  - Changed all INFO logs to DEBUG level
  - Reduced log verbosity during normal operation
  - Only WARNING and ERROR messages shown by default
  - Debug information (API requests, MQTT operations, device states) now at DEBUG level
  - Applied to gateway.py, climate.py, config_flow.py, and button.py

### Changed
- Cleaner logs with less noise during normal operation
- Better log level classification (INFO → DEBUG for routine operations)

## [1.0.1] - 2025-10-31

### Fixed
- 🐛 **MQTT WebSocket connection to AWS IoT**
  - Fixed "WebSocket handshake error, connection not upgraded"
  - Added proper connection synchronization using `asyncio.Event`
  - Improved connection timeout handling (10 seconds)
  - Added connection result verification (rc code check)
  - Better TLS/SSL configuration with cert verification
- 🔧 **Device index detection**
  - Fixed hardcoded device index "11" issue
  - Device index now automatically detected from shadow data
  - Stored as `_shadow_device_index` during device initialization
  - Fallback to "11" if detection fails
- 📝 **Debug logging improvements**
  - Extensive MQTT operation logging
  - Device index information in logs
  - WebSocket URL details (first 100 chars)
  - Error tracebacks for better debugging
  - Proper log level mapping for paho-mqtt

### Changed
- Gateway functions now accept optional `device_index` parameter:
  - `set_temperature(device_code, temperature, device_index=None)`
  - `set_hold_mode(device_code, mode, device_index=None)`
  - `set_switch_state(device_code, state, device_index=None)`
- MQTT connection now waits for actual connection before proceeding
- Better error messages with more context

### Technical Details
- Added `_mqtt_connect_event` and `_mqtt_connect_rc` for connection tracking
- Improved `_ensure_mqtt_connected()` with proper async/sync coordination
- Enhanced `update_device_shadow()` with automatic device index discovery
- Better exception handling with full tracebacks

## [1.0.0] - 2025-01-XX

### Added
- ✨ **Full device control** via AWS IoT MQTT
  - Set thermostat target temperature
  - Change thermostat preset modes (Schedule/Manual/Away)
  - Control switches and relays (turn on/off)
  - Trigger OneTouch automation rules
- 🌡️ **Climate entities** with full functionality
  - Current and target temperature display
  - Three preset modes: Schedule, Manual, Away/Frost
  - HVAC action display (heating/idle/off)
  - Extra state attributes (hold_type, system_mode, battery_voltage, running_state)
- 🔌 **Switch entities** with full control
  - RS600, SPE600, SR600 models
  - Turn on/off functionality
  - State feedback
- 📊 **Sensor entities**
  - Temperature sensors
  - Humidity sensors
  - Battery voltage sensors
- 🚪 **Binary sensor entities**
  - Door/window sensors (WLS models)
  - Motion and occupancy sensors
- 🎯 **Button entities** for OneTouch rules
  - Trigger predefined automation rules
  - Auto-filter system rules
  - Show only user-created rules
- 🔐 **AWS Cognito authentication**
  - SRP (Secure Remote Password) authentication
  - Automatic token refresh
  - Session management
- 📡 **AWS IoT MQTT** communication
  - Real-time device shadow updates
  - WebSocket connection over TLS
  - Automatic reconnection
- 🏷️ **Gateway-specific entity naming**
  - Entity IDs include gateway name
  - Prevents conflicts with multiple gateways
  - Format: `{gateway_slug}_{device_slug}`
- ⚙️ **Configuration flow**
  - User-friendly setup via UI
  - Email/password authentication
  - Automatic device discovery
- 🔄 **Data coordinator**
  - 30-second polling interval
  - Efficient state updates
  - Error handling and retry logic
- 📝 **Comprehensive logging**
  - Debug mode support
  - MQTT connection logging
  - API request/response logging

### Technical Details
- **Authentication**: AWS Cognito with pycognito library
- **MQTT Client**: paho-mqtt for AWS IoT
- **API Base**: service-api.eu.premium.salusconnect.io
- **Region**: EU (eu-central-1)
- **Polling**: 30 seconds
- **Device Shadow**: AWS IoT standard pattern

### Known Limitations
- Only EU region supported (eu-central-1)
- Requires internet connection (cloud-only)
- No local API support
- 30-second polling delay for non-MQTT updates

### Requirements
- Home Assistant 2023.1+
- Python 3.11+
- Active Salus Smart Home account
- Internet connection

## [0.1.0] - 2024-XX-XX (Development)

### Added
- Initial development version
- Read-only implementation
- Basic authentication
- Device discovery
- Entity creation (read-only)

---

## Planned features

These items are not in 1.6.0.

- Schedule viewing and editing
- US region accounts
- A local API, if Salus publishes one

---

## Migration Guides

### Upgrading from pre-1.0 (read-only) versions

**Entity ID Changes**:
Old versions used simple entity IDs like `climate.termostat_pokoj`.
Version 1.0+ uses gateway-specific IDs like `climate.apartman_245_5_termostat_pokoj`.

**Steps**:
1. Note down your current entity IDs
2. Update the integration
3. Remove and re-add the integration
4. Update automations and scripts with new entity IDs

**Unique ID Format**:
- Old: `salus_it600_cloud_{device_id}`
- New: `salus_it600_cloud_{gateway_id}_{device_id}`

This allows multiple gateways without conflicts.
