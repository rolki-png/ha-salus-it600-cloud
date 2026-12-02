"""Tests for Salus thermostat entities."""

import asyncio
from collections.abc import Awaitable, Callable
from unittest.mock import MagicMock, patch

import pytest
from homeassistant.components.climate import ClimateEntityFeature, HVACAction, HVACMode

from custom_components.salus_it600_cloud import climate
from custom_components.salus_it600_cloud.climate import SalusCloudClimate

from . import fixtures
from .helpers import CALL_LATER, FakeApi, create_coordinator


def _entity(coordinator: object, device_id: str = fixtures.THERMOSTAT_ID) -> SalusCloudClimate:
    entity = SalusCloudClimate(coordinator, device_id, coordinator.data[device_id])
    entity.hass = MagicMock()
    entity.async_write_ha_state = MagicMock()
    return entity


async def test_setup_creates_thermostats_only() -> None:
    """Climate entities are created for thermostats, not for relays or the gateway."""

    coordinator, _, _ = await create_coordinator()
    entry = MagicMock()
    entry.runtime_data = coordinator
    add_entities = MagicMock()

    await climate.async_setup_entry(MagicMock(), entry, add_entities)

    assert [entity.unique_id for entity in add_entities.call_args.args[0]] == [
        f"salus_it600_cloud_{fixtures.GATEWAY_ID}_{fixtures.THERMOSTAT_ID}",
        f"salus_it600_cloud_{fixtures.GATEWAY_ID}_{fixtures.THERMOSTAT_2_ID}",
    ]


async def test_a_thermostat_model_the_name_lists_miss_is_found_by_its_shadow() -> None:
    """A hard-wired it600ThermHW_AC reports thermostat cells, so it gets a climate entity. The wiring centre does not."""

    coordinator, _, _ = await create_coordinator()
    coordinator.data = {
        **coordinator.data,
        "hw-thermostat": {
            "id": "hw-thermostat",
            "name": "Szoba 3",
            "model": "it600ThermHW_AC",
            "_gateway_id": fixtures.GATEWAY_ID,
            "_shadow_properties": {"ep9:sIT600TH:LocalTemperature_x100": 1500},
            "_fresh": True,
        },
        "wiring-centre": {
            "id": "wiring-centre",
            "name": "iT600 Wiring Centre",
            "model": "it600WCNH",
            "_gateway_id": fixtures.GATEWAY_ID,
            "_shadow_properties": {"ep8:sIT600WC:Error10": 0},
            "_fresh": True,
        },
    }
    entry = MagicMock()
    entry.runtime_data = coordinator
    add_entities = MagicMock()

    await climate.async_setup_entry(MagicMock(), entry, add_entities)

    unique_ids = [entity.unique_id for entity in add_entities.call_args.args[0]]
    assert f"salus_it600_cloud_{fixtures.GATEWAY_ID}_hw-thermostat" in unique_ids
    assert f"salus_it600_cloud_{fixtures.GATEWAY_ID}_wiring-centre" not in unique_ids


async def test_entity_name_is_unchanged() -> None:
    """Existing names (and therefore entity ids) of thermostats stay the same."""

    coordinator, _, _ = await create_coordinator()
    entity = _entity(coordinator)

    assert entity.name == "Apartmán A Termostat pokoj"
    assert entity.unique_id == f"salus_it600_cloud_{fixtures.GATEWAY_ID}_{fixtures.THERMOSTAT_ID}"
    assert entity.has_entity_name is False
    assert entity.translation_key == "thermostat"


async def test_schedule_mode_state() -> None:
    """Thermostat following its schedule is heating with schedule preset."""

    api = FakeApi()
    api.shadows[fixtures.THERMOSTAT_CODE] = fixtures.thermostat_shadow(
        hold_type=0, temperature_x100=2250, setpoint_x100=2100
    )
    coordinator, _, _ = await create_coordinator(api)
    entity = _entity(coordinator)

    assert (entity.hvac_mode, entity.preset_mode, entity.hvac_action) == (HVACMode.HEAT, "schedule", HVACAction.IDLE)
    assert (entity.current_temperature, entity.target_temperature) == (22.5, 21.0)


async def test_manual_mode_actively_heating() -> None:
    """Running state reports active heating."""

    api = FakeApi()
    shadow = fixtures.thermostat_shadow(hold_type=2)
    shadow["state"]["reported"]["11"]["properties"]["ep9:sIT600TH:RunningState"] = 1
    api.shadows[fixtures.THERMOSTAT_CODE] = shadow
    coordinator, _, _ = await create_coordinator(api)
    entity = _entity(coordinator)

    assert (entity.hvac_mode, entity.preset_mode, entity.hvac_action) == (HVACMode.HEAT, "manual", HVACAction.HEATING)


async def test_standby_mode_state() -> None:
    """Thermostat in stand-by (frost protection) is off when demand was reported."""

    api = FakeApi()
    api.shadows[fixtures.THERMOSTAT_CODE] = fixtures.thermostat_shadow(hold_type=7)
    coordinator, _, _ = await create_coordinator(api)
    entity = _entity(coordinator)

    assert (entity.hvac_mode, entity.preset_mode, entity.hvac_action) == (HVACMode.OFF, "away", HVACAction.OFF)


async def test_missing_running_state_stays_unknown_in_heat() -> None:
    """Heat mode with no RunningState is unknown, not idle."""

    api = FakeApi()
    shadow = fixtures.thermostat_shadow(hold_type=0)
    del shadow["state"]["reported"]["11"]["properties"]["ep9:sIT600TH:RunningState"]
    api.shadows[fixtures.THERMOSTAT_CODE] = shadow
    coordinator, _, _ = await create_coordinator(api)
    entity = _entity(coordinator)

    assert entity.hvac_mode is HVACMode.HEAT
    assert entity.hvac_action is None
    assert "running_state" not in entity.extra_state_attributes


async def test_standby_without_running_state_is_not_off_action() -> None:
    """Stand-by does not hide a missing RunningState behind HVACAction.OFF."""

    api = FakeApi()
    shadow = fixtures.thermostat_shadow(hold_type=7)
    del shadow["state"]["reported"]["11"]["properties"]["ep9:sIT600TH:RunningState"]
    api.shadows[fixtures.THERMOSTAT_CODE] = shadow
    coordinator, _, _ = await create_coordinator(api)
    entity = _entity(coordinator)

    assert entity.hvac_mode is HVACMode.OFF
    assert entity.preset_mode == "away"
    assert entity.hvac_action is None


@pytest.mark.parametrize("running", [True, False, None, 1.0])
async def test_unreadable_running_state_is_unknown_action(running: object) -> None:
    """A present non-integer RunningState is unknown, including bool True which equals 1."""

    api = FakeApi()
    shadow = fixtures.thermostat_shadow(hold_type=2)
    shadow["state"]["reported"]["11"]["properties"]["ep9:sIT600TH:RunningState"] = running
    api.shadows[fixtures.THERMOSTAT_CODE] = shadow
    coordinator, _, _ = await create_coordinator(api)
    entity = _entity(coordinator)

    assert entity.hvac_mode is HVACMode.HEAT
    assert entity.hvac_action is None
    assert "running_state" not in entity.extra_state_attributes


async def test_attributes_follow_the_observation() -> None:
    """Cards keep the same attribute names, filled from the observation."""

    coordinator, _, _ = await create_coordinator()

    assert _entity(coordinator).extra_state_attributes == {
        "hold_type": "Schedule",
        "system_mode": "Heat",
        "battery_voltage": "3.0V",
        "running_state": "Idle",
    }


async def test_thermostat_without_reported_state_is_unavailable() -> None:
    """A thermostat without state data is unavailable instead of showing made-up heat/manual values."""

    api = FakeApi()
    del api.shadows[fixtures.THERMOSTAT_CODE]
    coordinator, _, _ = await create_coordinator(api)

    assert _entity(coordinator).available is False
    assert _entity(coordinator, fixtures.THERMOSTAT_2_ID).available is True


@pytest.mark.parametrize(
    ("action", "hold_type"),
    [
        (lambda entity: entity.async_set_hvac_mode(HVACMode.OFF), 7),
        (lambda entity: entity.async_set_hvac_mode(HVACMode.HEAT), 0),
        (lambda entity: entity.async_set_preset_mode("schedule"), 0),
        (lambda entity: entity.async_set_preset_mode("manual"), 2),
        (lambda entity: entity.async_set_preset_mode("away"), 7),
        (lambda entity: entity.async_turn_off(), 7),
        (lambda entity: entity.async_turn_on(), 0),
    ],
    ids=["hvac-off", "hvac-heat", "preset-schedule", "preset-manual", "preset-away", "turn-off", "turn-on"],
)
async def test_mode_commands_set_hold_type(
    action: Callable[[SalusCloudClimate], Awaitable[None]], hold_type: int
) -> None:
    """Mode changes are sent as hold type of the thermostat."""

    coordinator, connection, _ = await create_coordinator()
    entity = _entity(coordinator)

    with patch(CALL_LATER):
        await action(entity)

    assert connection.published == [(fixtures.THERMOSTAT_CODE, "11", {"ep9:sIT600TH:SetHoldType": hold_type})]


async def test_turning_off_one_thermostat_turns_off_all_with_sync() -> None:
    """With synchronization, turning off one thermostat turns off every thermostat of the apartment at once."""

    coordinator, connection, _ = await create_coordinator(sync=True)
    entity = _entity(coordinator)

    with patch(CALL_LATER):
        await entity.async_turn_off()

    assert sorted(code for code, _, _ in connection.published) == sorted(
        [fixtures.THERMOSTAT_CODE, fixtures.THERMOSTAT_2_CODE]
    )
    assert _entity(coordinator, fixtures.THERMOSTAT_2_ID).hvac_mode == HVACMode.OFF
    assert entity.supported_features & ClimateEntityFeature.TURN_OFF


async def test_set_temperature_shows_new_target_immediately() -> None:
    """New target temperature is shown right after the command, before the device reports it."""

    coordinator, connection, _ = await create_coordinator()
    entity = _entity(coordinator)

    with patch(CALL_LATER):
        await entity.async_set_temperature(temperature=21.5)

    assert connection.published == [
        (
            fixtures.THERMOSTAT_CODE,
            "11",
            {
                "ep9:sIT600TH:SetHeatingSetpoint_x100": 2150,
                "ep9:sIT600TH:SetHoldType": 2,
                "ep9:sIT600TH:SetSystemMode": 4,
            },
        )
    ]
    assert entity.target_temperature == 21.5
    assert entity.preset_mode == "manual"


async def test_slider_drags_collapse_to_one_temperature_write(monkeypatch: pytest.MonkeyPatch) -> None:
    """A burst of setpoints sends only the latest write."""

    monkeypatch.setattr(climate, "TARGET_TEMPERATURE_DEBOUNCE_SECONDS", 0.05)
    coordinator, connection, _ = await create_coordinator()
    entity = _entity(coordinator)

    with patch(CALL_LATER):
        first = asyncio.create_task(entity.async_set_temperature(temperature=20.0))
        await asyncio.sleep(0.01)
        second = asyncio.create_task(entity.async_set_temperature(temperature=21.5))
        await asyncio.gather(first, second)

    assert connection.published == [
        (
            fixtures.THERMOSTAT_CODE,
            "11",
            {
                "ep9:sIT600TH:SetHeatingSetpoint_x100": 2150,
                "ep9:sIT600TH:SetHoldType": 2,
                "ep9:sIT600TH:SetSystemMode": 4,
            },
        )
    ]
    assert entity.target_temperature == 21.5


MIN_HEAT = "ep9:sIT600TH:MinHeatSetpoint_x100"
MAX_HEAT = "ep9:sIT600TH:MaxHeatSetpoint_x100"


async def _climate_with(**properties: object) -> SalusCloudClimate:
    api = FakeApi()
    shadow = fixtures.thermostat_shadow(hold_type=0)
    shadow["state"]["reported"]["11"]["properties"].update(properties)
    api.shadows[fixtures.THERMOSTAT_CODE] = shadow
    coordinator, _, _ = await create_coordinator(api)
    return _entity(coordinator)


@pytest.mark.parametrize(
    ("minimum", "maximum", "low", "high"),
    [
        (500, 3500, 5.0, 35.0),
        (700, 3200, 7.0, 32.0),
        (0, 4000, 0.0, 40.0),
    ],
)
async def test_min_and_max_temp_follow_reported_heat_limits(
    minimum: int, maximum: int, low: float, high: float
) -> None:
    """The slider range is the reported heat limits. Mode stays heat, and presets stay schedule, manual, and away."""

    entity = await _climate_with(**{MIN_HEAT: minimum, MAX_HEAT: maximum})

    assert entity.min_temp == low
    assert entity.max_temp == high
    assert entity.hvac_mode is HVACMode.HEAT
    assert entity.hvac_modes == [HVACMode.HEAT, HVACMode.OFF]
    assert entity.preset_mode == "schedule"
    assert entity.preset_modes == ["schedule", "manual", "away"]


async def test_missing_heat_limits_keep_five_and_thirty_five() -> None:
    """No limit cells, and an empty shadow, both keep 5°C and 35°C."""

    coordinator, _, _ = await create_coordinator()
    entity = _entity(coordinator)

    assert (entity.min_temp, entity.max_temp) == (5.0, 35.0)

    coordinator.data[fixtures.THERMOSTAT_ID]["_shadow_properties"] = {}
    assert (entity.min_temp, entity.max_temp) == (5.0, 35.0)


async def test_one_heat_limit_leaves_the_other_default() -> None:
    entity = await _climate_with(**{MIN_HEAT: 700})

    assert entity.min_temp == 7.0
    assert entity.max_temp == 35.0


async def test_unreadable_heat_limit_keeps_the_default() -> None:
    entity = await _climate_with(**{MIN_HEAT: True, MAX_HEAT: 32.0})

    assert entity.min_temp == 5.0
    assert entity.max_temp == 35.0


async def test_current_humidity_is_the_reported_percent() -> None:
    """The climate entity shows the same whole percent the humidity sensor records."""

    entity = await _climate_with(**{"ep9:sIT600TH:SunnySetpoint_x100": 67})

    assert entity.current_humidity == 67.0
    assert entity.hvac_mode is HVACMode.HEAT


async def test_missing_or_unreadable_humidity_stays_unset() -> None:
    missing = await _climate_with()
    garbage = await _climate_with(**{"ep9:sIT600TH:SunnySetpoint_x100": True})
    no_sensor = await _climate_with(**{"ep9:sIT600TH:SunnySetpoint_x100": 0})

    assert missing.current_humidity is None
    assert garbage.current_humidity is None
    assert no_sensor.current_humidity is None


async def test_cooling_cells_do_not_add_a_cool_mode() -> None:
    """A reported cooling setpoint does not change heat, off, or the three presets."""

    entity = await _climate_with(
        **{
            "ep9:sIT600TH:CoolingControl": 1,
            "ep9:sIT600TH:CoolingSetpoint_x100": 1800,
        }
    )

    assert entity.hvac_mode is HVACMode.HEAT
    assert entity.hvac_modes == [HVACMode.HEAT, HVACMode.OFF]
    assert entity.preset_modes == ["schedule", "manual", "away"]
    assert (entity.min_temp, entity.max_temp) == (5.0, 35.0)
    assert entity.target_temperature_low == 21.0


COOLING_SETPOINT = "ep9:sIT600TH:CoolingSetpoint_x100"
COOLING_CONTROL = "ep9:sIT600TH:CoolingControl"
HEAT_ONLY_FEATURES = (
    ClimateEntityFeature.TARGET_TEMPERATURE
    | ClimateEntityFeature.PRESET_MODE
    | ClimateEntityFeature.TURN_ON
    | ClimateEntityFeature.TURN_OFF
)
RANGE_WRITE = {
    "ep9:sIT600TH:SetHeatingSetpoint_x100": 1900,
    "ep9:sIT600TH:SetCoolingSetpoint_x100": 2500,
    "ep9:sIT600TH:SetHoldType": 2,
}


async def test_heat_only_thermostat_keeps_exactly_its_features() -> None:
    entity = await _climate_with()

    assert entity.supported_features == HEAT_ONLY_FEATURES
    assert entity.target_temperature_high is None


@pytest.mark.parametrize("cooling", [True, 18.0, "1800", None])
async def test_an_unreadable_cooling_setpoint_does_not_add_the_range(cooling: object) -> None:
    entity = await _climate_with(**{COOLING_CONTROL: 1, COOLING_SETPOINT: cooling})

    assert entity.supported_features == HEAT_ONLY_FEATURES


@pytest.mark.parametrize("control", [{}, {COOLING_CONTROL: 0}, {COOLING_CONTROL: True}])
async def test_a_cooling_setpoint_without_cooling_control_does_not_add_the_range(control: dict[str, object]) -> None:
    """Heat-only SQ610s report a leftover cooling setpoint below their heating setpoint, such as 6 °C."""
    entity = await _climate_with(**{COOLING_SETPOINT: 600, **control})

    assert entity.supported_features == HEAT_ONLY_FEATURES
    assert entity.target_temperature_high is None


async def test_a_reported_cooling_setpoint_adds_the_target_range() -> None:
    entity = await _climate_with(**{COOLING_CONTROL: 1, COOLING_SETPOINT: 2600})

    assert entity.supported_features == (
        HEAT_ONLY_FEATURES & ~ClimateEntityFeature.TARGET_TEMPERATURE
    ) | ClimateEntityFeature.TARGET_TEMPERATURE_RANGE
    assert entity.target_temperature_low == 21.0
    assert entity.target_temperature_high == 26.0
    assert entity.target_temperature is None
    assert entity.hvac_modes == [HVACMode.HEAT, HVACMode.OFF]


async def test_range_keeps_the_reported_heat_limits() -> None:
    entity = await _climate_with(**{COOLING_CONTROL: 1, COOLING_SETPOINT: 2600, MIN_HEAT: 700, MAX_HEAT: 3200})

    assert (entity.min_temp, entity.max_temp) == (7.0, 32.0)


async def test_set_temperature_range_publishes_both_setpoints_and_a_manual_hold_in_one_update() -> None:
    api = FakeApi()
    shadow = fixtures.thermostat_shadow(hold_type=0)
    shadow["state"]["reported"]["11"]["properties"][COOLING_SETPOINT] = 2600
    shadow["state"]["reported"]["11"]["properties"][COOLING_CONTROL] = 1
    api.shadows[fixtures.THERMOSTAT_CODE] = shadow
    coordinator, connection, _ = await create_coordinator(api)
    entity = _entity(coordinator)

    with patch(CALL_LATER):
        await entity.async_set_temperature(target_temp_low=19.0, target_temp_high=25.0)

    assert connection.published == [(fixtures.THERMOSTAT_CODE, "11", RANGE_WRITE)]
    assert entity.target_temperature_low == 19.0
    assert entity.target_temperature_high == 25.0
    assert entity.preset_mode == "manual"


async def test_range_slider_drags_collapse_to_one_write(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(climate, "TARGET_TEMPERATURE_DEBOUNCE_SECONDS", 0.05)
    api = FakeApi()
    shadow = fixtures.thermostat_shadow(hold_type=0)
    shadow["state"]["reported"]["11"]["properties"][COOLING_SETPOINT] = 2600
    shadow["state"]["reported"]["11"]["properties"][COOLING_CONTROL] = 1
    api.shadows[fixtures.THERMOSTAT_CODE] = shadow
    coordinator, connection, _ = await create_coordinator(api)
    entity = _entity(coordinator)

    with patch(CALL_LATER):
        first = asyncio.create_task(entity.async_set_temperature(target_temp_low=18.0, target_temp_high=24.0))
        await asyncio.sleep(0.01)
        second = asyncio.create_task(entity.async_set_temperature(target_temp_low=19.0, target_temp_high=25.0))
        await asyncio.gather(first, second)

    assert connection.published == [(fixtures.THERMOSTAT_CODE, "11", RANGE_WRITE)]


async def test_a_call_with_no_target_publishes_nothing() -> None:
    coordinator, connection, _ = await create_coordinator()
    entity = _entity(coordinator)

    await entity.async_set_temperature()
    await entity.async_set_temperature(target_temp_low=19.0)

    assert connection.published == []
