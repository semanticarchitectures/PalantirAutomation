# PalantirAutomation

Satellite orbit propagation built on Palantir Foundry, backed by the Semantic Architectures Ontology.

## Contents

- **`satellite-orbit-propagation/`** — Python Transforms repository. Scheduled pipeline (`propagate_satellite_positions.py`) that reads TLE elements from the `SatelliteTLE` dataset, propagates every satellite forward via SGP4 (15-minute cadence over a 24-hour horizon), and writes snapshots to `SatellitePositionHistory`. Backs the `SatellitePosition` ontology object type.

- **`satellite-position-lookup/`** — Python Functions repository. On-demand function (`propagate_satellite_position`) that looks up a satellite's current TLE via the `SatelliteTle` OSDK object type and returns its real-time propagated position (lat/lon/altitude/speed) for a given NORAD catalog ID and timestamp.

Both repositories mirror their source-of-truth in Foundry Code Repositories (Stemma git). Data (`SatelliteTLE`, `SatelliteCatalog`, `SatellitePositionHistory` datasets) and ontology object types (`Satellite`, `SatelliteTle`, `SatellitePosition`) live in the `Satellite Orbits` Foundry project and are not included in this mirror.
