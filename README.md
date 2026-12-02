# Salus iT600 Cloud for Home Assistant

Home Assistant custom integration for Salus iT600 devices through the Salus Cloud API (EU/UK).

## Features

- Climate control for SQ610 and related thermostats, with a heat and cool target range on thermostats with cooling control switched on
- MQTT shadow push with REST poll fallback
- Room temperature, humidity, heating setpoint, a floor temperature sensor when the thermostat has a floor probe, and a cooling setpoint sensor when the shadow reports cooling
- Heat-demand binary sensor from `RunningState`
- An ambient temperature sensor, and zone alarm and occupancy binary sensors, on any device whose shadow reports them
- Battery level, signal strength, link quality, a problem sensor, and a keypad lock when the thermostat reports them
- Switches, binary sensors, and OneTouch buttons when present on the account, including C900T and TRV3RF thermostats and SP600 plugs
- Options for poll timing and the failed-poll repair
- A diagnostics download that omits the account password and gateway secrets

Device notes for this account are in [Supported devices](docs/supported-devices.md).

## Install with HACS (custom repository)

1. HACS → Integrations → ⋮ → Custom repositories
2. Repository: `https://github.com/rolki-png/ha-salus-it600-cloud`
3. Category: Integration
4. Download **Salus iT600 Cloud**, then restart Home Assistant
5. Settings → Devices & services → Add Integration → Salus iT600 Cloud
6. Sign in with the same email and password as the Salus Smart Home app

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=rolki-png&repository=ha-salus-it600-cloud&category=integration)

## Manual install

Copy `custom_components/salus_it600_cloud` into your Home Assistant `config/custom_components/` directory and restart.

## Requirements

- Home Assistant 2025.8 or newer
- Salus Smart Home (EU) cloud account
- Network access to Cognito, Salus service API, and AWS IoT

## Development

Home Assistant needs Linux or macOS (or WSL/Docker on Windows).

```bash
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements_test.txt
pytest
ruff check custom_components tests
```

`pytest` reads its settings (including `asyncio_mode = "auto"`) from `pyproject.toml`, so no extra flags are needed.

## Support

Open an issue at https://github.com/rolki-png/ha-salus-it600-cloud/issues

## License

MIT. See [LICENSE](LICENSE).
