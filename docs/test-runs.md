# Test runs

Short checks in the cloud build (OpenTOPAS 4.3.1, Geant4 11.4.3 conda-forge, 4 cores).
Beam values are still placeholders (SpekPy 120 kV, 2.5 mm Al, HVL1 4.17 mm Al, placeholder
bowtie and S20 field), so these numbers test the model's plumbing, not the XVI.

## Geometry check, 19 Dec 2026 (`topas/phantoms/geometry_check.txt`, 1M histories)

32 × 32 × 10 cm water box, 8 mm axial grid. The hottest voxel must be on the entrance side.

| kV source angle | Expected entrance | Hottest voxel |
|---|---|---|
| 0° | top (+y) | x = 0.4, y = 15.6 cm ✓ |
| 90° | right from the foot (+x) | x = 15.6, y = −0.4 cm ✓ |
| 270° | left (−x) | x = −15.6, y = 1.2 cm ✓ |

Two fixes came out of this: the focal-spot group needs `RotX = -90 deg` to aim the beam at
isocentre (+90 sent it away from the phantom), and the gantry group needs `RotZ = +φ`
(−φ mirrored the source to the opposite side).

## CTDI body phantom, 4 static angles (1M histories each), air kerma per history (Gy)

Analogue `DoseToMedium` in the 13 cm³ air cavities gave mostly zeros (a handful of
interactions per million histories), so the cavities now use the photon track-length
estimator (air collision kerma, `topas/data/Muen.dat` from the OpenTOPAS examples).

| kV angle | Top | Right | Bottom | Left | Centre |
|---|---|---|---|---|---|
| 0° | 1.52e-9 | 3.2e-11 | 6.9e-12 | 3.0e-11 | 1.37e-10 |
| 90° | 3.1e-11 | 1.54e-9 | 3.1e-11 | 6.1e-12 | 1.37e-10 |
| 180° | 6.7e-12 | 2.8e-11 | 1.51e-9 | 3.0e-11 | 1.34e-10 |
| 270° | 2.9e-11 | 6.1e-12 | 3.0e-11 | 1.53e-9 | 1.36e-10 |

Rotationally symmetric as it should be: centre within 2.5% across angles, entrance bore
about 11 times the centre, exit bore about 0.45% of entrance. Lateral bores sit at 15 cm,
just outside the placeholder S20 half-field (13.85 cm), so they see scatter only.

In air at isocentre, angle 0°: 1.49e-9 Gy per history (air kerma, TLE). This is the
denominator that turns every result into Gy per mAs once the Piranha air kerma per mAs
is measured.
