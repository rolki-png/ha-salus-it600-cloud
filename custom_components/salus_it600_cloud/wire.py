"""Shadow cells that any device can report on any endpoint."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

_REPORTED = re.compile(r"ep(\d+):(s[A-Za-z0-9]+:[A-Z][A-Za-z0-9_]*)")

AMBIENT_TEMPERATURE_X100 = "sTempS:MeasuredValue_x100"
OCCUPANCY = "sOccupS:Occupancy"
ZONE_ALARM = "sIASZS:ErrorIASZSAlarmed1"


def find_reported(properties: Mapping[str, Any], service_property: str) -> tuple[str, Any] | None:
    """Return the key and value of service_property on the lowest endpoint that reports it."""
    endpoints = sorted(
        (int(match[1]), key)
        for key in properties
        if (match := _REPORTED.fullmatch(key)) and match[2] == service_property
    )
    if not endpoints:
        return None
    key = endpoints[0][1]
    return key, properties[key]
