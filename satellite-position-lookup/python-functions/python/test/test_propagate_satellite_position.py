from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest

from python_functions.propagate_satellite_position import (
    SatellitePositionResult,
    propagate_satellite_position,
)

# Real TLE for INMARSAT 2-F1 (NORAD 20918), captured 2026-07-29 from Inmarsat3LE.txt.
TLE_LINE1 = "1 20918U 90093A   26210.60526818  .00000017  00000-0  00000-0 0  9996"
TLE_LINE2 = "2 20918  13.0554   6.1120 0006943  16.0031   5.2795  0.98876067 47946"

# Ground truth independently computed via sgp4/skyfield for a fixed timestamp.
# Tolerances allow for floating point / library version differences, not algorithm drift.
FIXED_TIMESTAMP_ISO = "2026-08-03T12:00:00+00:00"
EXPECTED_LAT_DEG = -7.725300329016978
EXPECTED_LON_DEG = -161.71596063837637
EXPECTED_ALT_KM = 36164.831978642906
EXPECTED_SPEED_KM_S = 3.0616195140805553


def _make_mock_tle(epoch=None):
    tle = MagicMock()
    tle.tle_line1 = TLE_LINE1
    tle.tle_line2 = TLE_LINE2
    tle.object_name = "INMARSAT 2-F1"
    tle.epoch = epoch
    return tle


@patch("python_functions.propagate_satellite_position.FoundryClient")
def test_propagate_to_fixed_timestamp(mock_foundry_client_cls):
    mock_client = mock_foundry_client_cls.return_value
    mock_client.ontology.objects.SatelliteTle.get.return_value = _make_mock_tle(
        epoch=datetime(2026, 7, 29, 14, 31, 35, tzinfo=timezone.utc)
    )

    result = propagate_satellite_position(
        norad_cat_id=20918, target_time_iso="2026-08-03T12:00:00Z"
    )

    mock_client.ontology.objects.SatelliteTle.get.assert_called_once_with(20918)
    assert isinstance(result, SatellitePositionResult)
    assert result.norad_cat_id == 20918
    assert result.object_name == "INMARSAT 2-F1"
    assert result.latitude_deg == pytest.approx(EXPECTED_LAT_DEG, abs=1e-6)
    assert result.longitude_deg == pytest.approx(EXPECTED_LON_DEG, abs=1e-6)
    assert result.altitude_km == pytest.approx(EXPECTED_ALT_KM, abs=1e-3)
    assert result.speed_km_s == pytest.approx(EXPECTED_SPEED_KM_S, abs=1e-6)
    assert result.timestamp == FIXED_TIMESTAMP_ISO
    assert result.tle_epoch == "2026-07-29T14:31:35+00:00"


@patch("python_functions.propagate_satellite_position.FoundryClient")
def test_propagate_defaults_to_current_time(mock_foundry_client_cls):
    mock_client = mock_foundry_client_cls.return_value
    mock_client.ontology.objects.SatelliteTle.get.return_value = _make_mock_tle()

    before = datetime.now(timezone.utc)
    result = propagate_satellite_position(norad_cat_id=20918)
    after = datetime.now(timezone.utc)

    result_time = datetime.fromisoformat(result.timestamp)
    assert before <= result_time <= after
    # Sanity range check only (non-deterministic timestamp): this satellite's
    # orbit sits near geostationary altitude, ~35,700-36,200 km.
    assert 30000 < result.altitude_km < 40000
    assert result.tle_epoch == ""


@patch("python_functions.propagate_satellite_position.FoundryClient")
def test_tle_epoch_string_passthrough(mock_foundry_client_cls):
    """If the OSDK ever returns epoch as a plain string rather than a datetime,
    the defensive type check should pass it through unchanged rather than erroring."""
    mock_client = mock_foundry_client_cls.return_value
    mock_client.ontology.objects.SatelliteTle.get.return_value = _make_mock_tle(
        epoch="2026-07-29T14:31:35Z"
    )

    result = propagate_satellite_position(
        norad_cat_id=20918, target_time_iso="2026-08-03T12:00:00Z"
    )

    assert result.tle_epoch == "2026-07-29T14:31:35Z"


@patch("python_functions.propagate_satellite_position.FoundryClient")
def test_unknown_satellite_raises(mock_foundry_client_cls):
    """If the NORAD ID has no matching SatelliteTle object, the OSDK's .get()
    returning None should surface as an error rather than being silently swallowed."""
    mock_client = mock_foundry_client_cls.return_value
    mock_client.ontology.objects.SatelliteTle.get.return_value = None

    with pytest.raises(AttributeError):
        propagate_satellite_position(norad_cat_id=99999999)
