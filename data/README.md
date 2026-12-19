# data/

Nothing in this folder is committed. Point the scripts at local copies or set the
paths in `config/local.toml` (also ignored).

Inputs the scripts read:

| Input | Where it lives | Used by |
|---|---|---|
| `exposed_frames.csv` (one row per exposed XVI frame, with XVI gantry angle) | `prime-dose-report/report/` (OneDrive) | `scripts/angle_weights.py` |
| `per_acquisition.csv` (preset, kV, mA, ms per acquisition) | `prime-dose-report/report/` | `scripts/angle_weights.py` |
| `stationary_runs.csv` | `prime-dose-report/report/` | stationary-frame maps (later) |
| Planning CT, RTSTRUCT, RTPLAN, RTDOSE | PRIME exports (A8 specification) | patient runs (later) |

Do not copy the XVI preset `.INI` files from `references/cbct-settings/`:
they carry identifying patient details.
