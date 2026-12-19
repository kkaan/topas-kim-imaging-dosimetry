# TOPAS KIM imaging dosimetry

OpenTOPAS Monte Carlo model of the Elekta XVI kV beam used for KIM in the PRIME trial,
for organ and skin dose from MotionView, learning-arc and set-up CBCT imaging.

Method (research plan, Dec 2026): measurement-based equivalent source (SpekPy spectrum
plus equivalent aluminium F1 bowtie, after Turner 2009 / McMillan 2013), one dose map per
kV source angle per primary, weighted by the mAs delivered at each angle from the XVI
frame manifests. Validate in air, in the 32 cm CTDI body phantom (pencil chamber, 4a),
then in an anthropomorphic pelvis phantom. Cross-check in EGSnrc.

**Status: scaffold. Every beam value marked `PLACEHOLDER` in `config/xvi.toml` waits on the
RTI Piranha measurements (kVp, HVL, air kerma per mAs) and film (field edges, bowtie profile).
No result from this repo is reportable until those are in.**

## Layout

| Path | What it is |
|---|---|
| `config/xvi.toml` | Beam, geometry, collimator, bowtie and preset settings (one place to edit) |
| `topas/common/` | World, physics (Livermore EM, 10 µm cut), rotating gantry, kV source |
| `topas/phantoms/` | `ctdi_body.txt` (5 air cavities, 10 cm, track-length air kerma), `inair.txt` (isocentre reference + lateral profile), `geometry_check.txt` |
| `topas/data/Muen.dat` | Elemental mass energy-absorption coefficients for the track-length estimator (from the OpenTOPAS examples) |
| `topas/generated/` | Written by scripts: spectrum, collimator cutoffs, stepped bowtie |
| `scripts/make_spectrum.py` | SpekPy 120 kV spectrum; tunes Al to the measured HVL1 once it is set |
| `scripts/make_runs.py` | One TOPAS run file per kV source angle for a phantom and cassette |
| `scripts/angle_weights.py` | mAs per kV angle bin per patient, fraction and preset from `exposed_frames.csv` |
| `docs/test-runs.md` | Geometry check and first CTDI-phantom test results |
| `env/build_topas_conda.sh` | Builds OpenTOPAS 4.3.1 on conda-forge Geant4 11.4.3 (Linux/WSL), writes a `topas.sh` launcher |
| `docs/coordinates.md` | Angle conventions (kV = XVI gantry + 90°) and the TOPAS ↔ IEC axis mapping |
| `data/` | Not committed. Patient data and frame tables stay in OneDrive |

## Quick start

```bash
pip install spekpy numpy
python scripts/make_spectrum.py
python scripts/make_runs.py --phantom inair --angles 0 --histories 1000000
python scripts/make_runs.py --phantom ctdi_body --cassette S20      # 72 angles
python scripts/angle_weights.py --report-dir "<prime-dose-report>/report" --preset 4a
for f in runs/ctdi_body_S20/ctdi_body_S20_kv*.txt; do ~/tools/topas.sh "$f"; done
```

OpenTOPAS 4.3.1 on Geant4 11.4.3. Build it with `env/build_topas_conda.sh` (on Windows, inside WSL). Production runs belong on a workstation or the HPC; the cloud session is only for short tests.

## Known gaps

- M20 is an asymmetric field; the flat angular cutoff in TOPAS is symmetric, so M20 needs
  a jaw component or a rotated source before 4c/4cc can run.
- No couch model yet; no aggregation script yet (dose per history → Gy per mAs → course dose).
- Patient CT import (TsDicomPatient, Schneider HU conversion) not started.
