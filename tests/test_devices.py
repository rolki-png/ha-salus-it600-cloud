"""Device classification by model and type."""

import pytest

from custom_components.salus_it600_cloud.devices import is_climate_device, is_switch_device


@pytest.mark.parametrize("model", ["C900T", "TRV3RF", "c900t-eu"])
def test_new_thermostat_models_are_climate_not_switch(model: str) -> None:
    device = {"model": model, "type": "device"}

    assert is_climate_device(device)
    assert not is_switch_device(device)


@pytest.mark.parametrize(
    ("model", "device_type"),
    [("SP600", "device"), ("sp600", None), ("", "Smart_Relay"), (None, "smart_relay")],
)
def test_smart_plug_and_smart_relay_type_are_switches(model: str | None, device_type: str | None) -> None:
    device = {"model": model, "type": device_type}

    assert is_switch_device(device)
    assert not is_climate_device(device)


@pytest.mark.parametrize("model", ["SR600", "RS600", "SPE600"])
def test_existing_switch_models_stay_switches(model: str) -> None:
    assert is_switch_device({"model": model, "type": "device"})
