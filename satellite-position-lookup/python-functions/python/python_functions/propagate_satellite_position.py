from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional
import logging

from functions.api import function
from ontology_sdk import FoundryClient
from skyfield.api import EarthSatellite, load

logger = logging.getLogger(__name__)


@dataclass
class SatellitePositionResult:
    norad_cat_id: int
    object_name: str
    timestamp: str
    latitude_deg: float
    longitude_deg: float
    altitude_km: float
    speed_km_s: float
    tle_epoch: str


@function
def propagate_satellite_position(
    norad_cat_id: int, target_time_iso: Optional[str] = None
) -> SatellitePositionResult:
    """Look up a satellite's current TLE by NORAD catalog ID and propagate its position
    (via SGP4) to the given ISO 8601 UTC timestamp, defaulting to the current time."""
    client = FoundryClient()
    tle = client.ontology.objects.SatelliteTle.get(norad_cat_id)

    if target_time_iso:
        target_time = datetime.fromisoformat(target_time_iso.replace("Z", "+00:00"))
    else:
        target_time = datetime.now(timezone.utc)

    satellite = EarthSatellite(tle.tle_line1, tle.tle_line2, tle.object_name)
    ts = load.timescale()
    t = ts.from_datetime(target_time)
    geocentric = satellite.at(t)
    subpoint = geocentric.subpoint()
    velocity_km_s = geocentric.velocity.km_per_s
    speed_km_s = (
        velocity_km_s[0] ** 2 + velocity_km_s[1] ** 2 + velocity_km_s[2] ** 2
    ) ** 0.5

    logger.info(
        "Propagated %s (NORAD %s) to %s", tle.object_name, norad_cat_id, target_time.isoformat()
    )

    return SatellitePositionResult(
        norad_cat_id=norad_cat_id,
        object_name=tle.object_name,
        timestamp=target_time.isoformat(),
        latitude_deg=subpoint.latitude.degrees,
        longitude_deg=subpoint.longitude.degrees,
        altitude_km=subpoint.elevation.km,
        speed_km_s=speed_km_s,
        tle_epoch=tle.epoch.isoformat() if hasattr(tle.epoch, "isoformat") else (str(tle.epoch) if tle.epoch else ""),
    )
