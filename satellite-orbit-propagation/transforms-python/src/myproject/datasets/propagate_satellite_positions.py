from datetime import datetime, timedelta, timezone

import pandas as pd
from skyfield.api import EarthSatellite, load
from transforms.api import Input, Output, transform, LightweightInput, LightweightOutput

PROPAGATION_HORIZON_HOURS = 24
PROPAGATION_STEP_MINUTES = 15


@transform.using(
    tle_dataset=Input("/Semantic Architectures-53cd3e/Satellite Orbits/SatelliteTLE"),
    position_history=Output("/Semantic Architectures-53cd3e/Satellite Orbits/SatellitePositionHistory"),
)
def compute(tle_dataset: LightweightInput, position_history: LightweightOutput) -> None:
    tle_df = tle_dataset.pandas()

    ts = load.timescale()
    run_time = datetime.now(timezone.utc)
    num_steps = int((PROPAGATION_HORIZON_HOURS * 60) / PROPAGATION_STEP_MINUTES) + 1
    offsets_minutes = [i * PROPAGATION_STEP_MINUTES for i in range(num_steps)]

    rows = []
    for _, tle_row in tle_df.iterrows():
        satellite = EarthSatellite(
            tle_row["TLE_LINE1"],
            tle_row["TLE_LINE2"],
            tle_row["OBJECT_NAME"],
        )

        for offset_minutes in offsets_minutes:
            target_time = run_time + timedelta(minutes=offset_minutes)
            t = ts.from_datetime(target_time)
            geocentric = satellite.at(t)
            subpoint = geocentric.subpoint()
            velocity_km_s = geocentric.velocity.km_per_s
            speed_km_s = (velocity_km_s[0] ** 2 + velocity_km_s[1] ** 2 + velocity_km_s[2] ** 2) ** 0.5

            rows.append({
                "POSITION_ID": f"{tle_row['NORAD_CAT_ID']}-{int(target_time.timestamp())}",
                "NORAD_CAT_ID": int(tle_row["NORAD_CAT_ID"]),
                "OBJECT_NAME": tle_row["OBJECT_NAME"],
                "TIMESTAMP": target_time,
                "LATITUDE_DEG": subpoint.latitude.degrees,
                "LONGITUDE_DEG": subpoint.longitude.degrees,
                "ALTITUDE_KM": subpoint.elevation.km,
                "SPEED_KM_S": speed_km_s,
                "PROPAGATION_RUN_TIMESTAMP": run_time,
                "TLE_EPOCH": tle_row["EPOCH"],
            })

    output_df = pd.DataFrame(rows)
    output_df["NORAD_CAT_ID"] = output_df["NORAD_CAT_ID"].astype("int32")
    output_df["TIMESTAMP"] = pd.to_datetime(output_df["TIMESTAMP"], utc=True)
    output_df["PROPAGATION_RUN_TIMESTAMP"] = pd.to_datetime(output_df["PROPAGATION_RUN_TIMESTAMP"], utc=True)
    position_history.write_table(output_df)
