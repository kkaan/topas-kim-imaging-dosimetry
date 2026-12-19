# Coordinates and angle conventions

## Angles

- The XVI `_Frames.xml` manifests record a gantry angle per frame. This is the MV gantry angle (IEC 61217).
- The kV source sits 90° from the MV source: **kV source angle φ = XVI gantry angle + 90°**. At gantry 0° (MV source up) the kV source is at 90°, on the right as seen from the foot of the couch (confirmed by Kaan, 19 Dec 2026).
- The KIM logs record XVI angle + 90° already (median difference 89.4° to 92.1° on PAT03 FX13 and PAT05 FX01, `prime-dose-report/report/tm_xml_comparison.json`). They miss 15 to 35% of frames, so they are a cross-check, not the frame source.

## TOPAS frame

| TOPAS axis | IEC fixed axis | Meaning for a head-first supine patient |
|---|---|---|
| +x | +X | viewer's right from the foot (patient's left) |
| +y | +Z | up (anterior) |
| +z | −Y | away from the gantry (towards the feet) |

The rotation axis is TOPAS z, isocentre is the origin. The focal spot for kV angle φ is at (SAD sin φ, SAD cos φ, 0), which the run files set with `d:Ge/Gantry/RotZ = φ` (TOPAS rotations act on the frame, so the sign is the opposite of what you'd guess). The focal-spot group uses `RotX = -90°` so the beam points at isocentre. Both were confirmed by the geometry check in `docs/test-runs.md`.

## Still to measure (RTI Piranha, expected within a couple of weeks)

kVp, HVL1 and HVL2 on axis, off-axis HVL, air kerma per mAs at isocentre, the lateral bowtie profile, and S20/M20 field edges (film). Every value marked `PLACEHOLDER` in `config/xvi.toml` waits on these.
