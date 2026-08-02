# Palantir Foundry Work Summary — Satellite Orbit Propagation

This document summarizes work done via the Palantir MCP connection against the **Semantic Architectures Ontology**, and flags every step that required manual action in the Foundry web UI (the MCP toolset cannot perform these).

---

## 1. Ontology exploration (starter data)

- Listed available ontologies and object types via MCP. Found the **AIP Now Ontology** starter pack (`ExampleFlight`, `ExampleAircraft`, `ExampleAirport`, `ExampleCarrier`, `ExampleRoute`, etc. — 11 object types of aviation demo data).
- Inspected `ExampleFlight`'s full property list and link types (to Airport, Carrier, Route, Aircraft, FlightSensor).
- Ran filtered/aggregated queries: flights departing and arriving Boston (BOS) on 2023-01-02, cross-referenced by tail number to identify true connecting flights vs. same-route turnarounds.

**Manual UI actions:** None — read-only exploration.

---

## 2. Satellite catalog (SATCAT) data

- User supplied a SATCAT CSV export (`satcat.csv`, 70,122 rows: satellites, rocket bodies, debris).
- Loaded as the `SatelliteCatalog` dataset and created the **`Satellite`** object type (17 properties: NORAD ID, launch/decay dates, orbital period, inclination, apogee/perigee, RCS, etc.).
- Queried object-type distribution (DEB/PAY/R-B/UNK breakdown) and searched for photoreconnaissance satellites by name-pattern matching (SATCAT has no "mission purpose" field, so this was necessarily approximate).

**Manual UI actions required:**
1. **Approve and merge the ontology branch proposal** for the `Satellite` object type. The MCP tool creates the proposal but cannot merge it — a human with ontology merge rights must open the proposal URL and approve/merge it in the Foundry UI. This needed to be done twice due to confusion between "approve" and "merge" being separate actions.
2. **Add a project reference to the backing dataset.** The `SatelliteCatalog` dataset was created in the user's personal Foundry folder (the intended shared project was a locked Marketplace-installed pack with no write access), which caused an *"indexing failure — datasource is in a different project"* error on the object type. Fixed by manually adding the dataset as a resource reference from the dataset's "..." menu → **Add to Project** → into the `Satellite Orbits` project.

---

## 3. Satellite orbit propagation

Full build-out of both a **scheduled batch** and an **on-demand** orbit propagation capability.

### 3a. TLE data ingestion
- User supplied a real TLE file (`Inmarsat3LE.txt`, 19 Inmarsat satellites, 3-line format).
- Parsed into structured fields (epoch, inclination, RAAN, eccentricity, argument of perigee, mean anomaly, mean motion, BSTAR, plus raw `TLE_LINE1`/`TLE_LINE2` strings) and loaded as the `SatelliteTLE` dataset.
- Validated SGP4 propagation locally against this data using the `sgp4` and `skyfield` Python libraries before building anything in Foundry.

**Manual UI actions required:** None for this step.

### 3b. Scheduled batch propagation (Python Transforms)
- Created a **new Foundry project, `Satellite Orbits`**, in the same namespace as the ontology (the original Marketplace project was not writable).
- Created and cloned a Python Transforms code repository (`satellite-orbit-propagation`).
- Added `sgp4`/`skyfield` as conda runtime dependencies.
- Wrote a scheduled transform that propagates all 19 satellites forward at 15-minute intervals over a 24-hour horizon (1,843 position snapshots per run), writing to a new `SatellitePositionHistory` dataset.
- Iterated through three build cycles fixing schema issues (timestamp columns landing as `STRING` instead of `TIMESTAMP`; `NORAD_CAT_ID` landing as `LONG` instead of `INTEGER` to match the `Satellite` object type's primary key) — all caught and fixed via CI build checks, no manual UI involved.
- Created the **`SatellitePosition`** object type (backed by `SatellitePositionHistory`) and a `ONE_TO_MANY` link to `Satellite`.

**Manual UI actions required:**
1. **Approve and merge the ontology branch proposal** for `SatellitePosition` + its link type. This one took three attempts — the proposal stayed `OPEN` twice despite the user believing it had merged, until the actual **Merge** button (distinct from "Approve") was clicked.

### 3c. On-demand propagation (Python Functions)
- Attempted to create a Python Functions repository via MCP — **no such tool exists** (only `create_python_transforms_code_repository` is available; Functions repos have no programmatic creation path).
- Created the **`SatelliteTLE`** object type (backed by the `SatelliteTLE` dataset, exposing `tle_line1`/`tle_line2` and parsed orbital elements) and a `ONE_TO_ONE` link to `Satellite`, so the on-demand function could look up a satellite's TLE via the Ontology SDK rather than reading the raw dataset directly (Python Functions are Ontology/OSDK-centric, with no first-class raw-dataset read API).
- Once the repo and OSDK import existed, wrote and published `propagate_satellite_position` — takes a NORAD catalog ID (+ optional timestamp), looks up the satellite's TLE via the generated OSDK client, runs SGP4 propagation, and returns lat/lon/altitude/speed.
- Published as version `0.0.2` via `publish_function` (git tag + push, then polled the resulting CI build to confirm success).

**Manual UI actions required (the bulk of the human effort in this whole project):**
1. **Create the Python Functions code repository** (`satellite-position-lookup`) from scratch: Foundry UI → project → **New → Code Repository → Functions → Python**. No MCP tool covers this.
2. **Approve and merge the ontology branch proposal** for the `SatelliteTLE` object type + link.
3. **Import the `SatelliteTLE` object type as a resource** into the Functions repo: **Resources page → Ontology SDK tab → Add → Object Types** → select `SatelliteTle` (and `Satellite`) → save. (Note: the UI labeling here — "Ontology SDK tab" / "Object Types" — differed from Foundry's general documentation wording of "Resource imports sidebar" / "Add → Ontology," so this took a couple of clarifying rounds to locate correctly.)
4. **Generate and install the OSDK**: name the generated package, click **Create new version**, wait for generation, click **Install**, and confirm `BUILD SUCCESSFUL` in the Task Runner panel. Only after this did the `ontology_sdk` Python package actually appear as an installable dependency, which the function code depends on.

---

## 4. GitHub mirror

- Pushed both Foundry repositories (`satellite-orbit-propagation`, `satellite-position-lookup`) as a single commit into `github.com/semanticarchitectures/PalantirAutomation` (previously empty repo), preserving each as a top-level subdirectory. Scanned both for accidentally committed secrets first (none found — only CI environment-variable references resolved by Foundry's own secret store at build time).

**Manual UI actions required:** None — used `gh` CLI and standard git push, authenticated via the existing GitHub CLI session.

---

## Summary table — manual Foundry UI actions

| # | Action | Where | Why MCP couldn't do it |
|---|---|---|---|
| 1 | Approve/merge ontology branch proposal (×3: `Satellite`, `SatellitePosition`, `SatelliteTLE`) | Ontology branch proposal page | Merge requires human review/sign-off by design; no merge-approval tool exists |
| 2 | Add dataset as a project resource reference | Dataset "..." menu → Add to Project | No MCP tool creates cross-project Compass resource references |
| 3 | Create Python Functions code repository | Project → New → Code Repository → Functions → Python | No MCP tool exists for this (only Python Transforms repos are creatable programmatically) |
| 4 | Import object type as a Functions-repo resource | Repo → Resources → Ontology SDK tab → Add → Object Types | Resource imports for Functions repos are UI-only (`resources.json` is explicitly not manually editable) |
| 5 | Generate and install the Ontology SDK | Repo → SDK Generation tab → Create version → Install | SDK generation/install is a UI-driven build task with no MCP equivalent |

## What's live now

- `Satellite` — 70,122 SATCAT objects
- `SatelliteTLE` — 19 Inmarsat satellites with full orbital elements
- `SatellitePosition` — 1,843 SGP4-propagated position snapshots (24h horizon, refreshed per pipeline run)
- On-demand `propagate_satellite_position` Function — live, published v0.0.2

## Known gap

The batch propagation pipeline currently runs only on **manual build triggers**. Setting up a true recurring schedule (e.g. every 6 hours) requires the Foundry UI's **Data → Schedules** feature on the `SatellitePositionHistory` dataset — not yet done, and not exposed via MCP.
