"""Write the generated TOPAS includes (collimator, bowtie) and one run file per kV source angle.

Each run file includes the common files and one phantom, sets the gantry rotation for
its source angle and names every scorer's output so the angle is in the file name.

Usage:
  python scripts/make_runs.py --phantom ctdi_body --cassette S20            # every 5 deg
  python scripts/make_runs.py --phantom inair --cassette S20 --angles 0     # in-air reference
  python scripts/make_runs.py --phantom ctdi_body --angles 0 90 --histories 200000
"""
import argparse
import math
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOPAS = ROOT / "topas"
GEN = TOPAS / "generated"


def load_cfg():
    return tomllib.loads((ROOT / "config" / "xvi.toml").read_text())


def write_collimator(cfg, cassette):
    """Flat angular source cut to the field at isocentre.

    TOPAS's flat angular cutoff is symmetric, so an asymmetric field (M20) is not
    yet supported here; it needs a source rotation plus cutoff, or a jaw component.
    """
    c = cfg["collimator"][cassette]
    sad = cfg["geometry"]["sad_cm"]
    if abs(c["x1_cm"] + c["x2_cm"]) > 1e-6 or abs(c["z1_cm"] + c["z2_cm"]) > 1e-6:
        raise SystemExit(f"{cassette}: asymmetric field not implemented yet (see docstring)")
    ax = math.degrees(math.atan(c["x2_cm"] / sad))
    az = math.degrees(math.atan(c["z2_cm"] / sad))
    out = GEN / f"collimator_{cassette}.txt"
    out.write_text(
        f"# Generated from config/xvi.toml [collimator.{cassette}] (field at isocentre "
        f"{c['x2_cm'] - c['x1_cm']:.2f} x {c['z2_cm'] - c['z1_cm']:.2f} cm)\n"
        f"d:So/KV/BeamAngularCutoffX = {ax:.4f} deg\n"
        f"d:So/KV/BeamAngularCutoffY = {az:.4f} deg\n"
    )
    return out


def write_bowtie(cfg, cassette):
    """Stepped equivalent-aluminium bowtie: one Al strip per lateral bin, children of KVFocus.

    In the KVFocus frame the beam travels along +z, local x is the fan (lateral)
    direction and local y the cone (longitudinal) direction.
    """
    b = cfg["bowtie"][cfg["beam"]["filter"]]
    c = cfg["collimator"][cassette]
    sad = cfg["geometry"]["sad_cm"]
    d = b["distance_from_source_cm"]
    scale = d / sad
    w = b["strip_width_cm"]
    n = int(round((c["x2_cm"] - c["x1_cm"]) / w))
    half_len_y = (c["z2_cm"] - c["z1_cm"]) * scale * 0.5 * 1.2  # 20% margin past the field
    lines = [f"# Generated F1 equivalent bowtie ({n} strips). PLACEHOLDER shape until fitted.",
             "# Strip i covers lateral position x_i at isocentre; thickness t(x_i) in mm Al."]
    for i in range(n):
        x_iso = c["x1_cm"] + (i + 0.5) * w
        t = min(b["t0_mm"] + b["a_mm_per_cm2"] * x_iso ** 2, b["t_max_mm"])
        if t <= 0:
            continue
        name = f"BowtieStrip{i:02d}"
        lines += [
            f's:Ge/{name}/Type = "TsBox"',
            f's:Ge/{name}/Parent = "KVFocus"',
            f's:Ge/{name}/Material = "G4_Al"',
            f"d:Ge/{name}/HLX = {0.5 * w * scale:.5f} cm",
            f"d:Ge/{name}/HLY = {half_len_y:.5f} cm",
            f"d:Ge/{name}/HLZ = {0.05 * t:.5f} cm",
            f"d:Ge/{name}/TransX = {x_iso * scale:.5f} cm",
            f"d:Ge/{name}/TransY = 0. cm",
            f"d:Ge/{name}/TransZ = {d:.3f} cm",
        ]
    out = GEN / f"bowtie_{cfg['beam']['filter']}_{cassette}.txt"
    out.write_text("\n".join(lines) + "\n")
    return out


def scorers_in(path):
    names = re.findall(r"^s:Sc/(\w+)/Quantity", path.read_text(), flags=re.M)
    return sorted(set(names))


def tle_scorers_in(path):
    return re.findall(r'^s:Sc/(\w+)/Quantity = "TrackLengthEstimator"', path.read_text(), flags=re.M)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phantom", required=True, help="file stem in topas/phantoms/")
    ap.add_argument("--cassette", default="S20")
    ap.add_argument("--angles", nargs="*", type=float,
                    help="kV source angles (IEC deg); default every angle_step_deg")
    ap.add_argument("--histories", type=int)
    ap.add_argument("--no-bowtie", action="store_true")
    ap.add_argument("--outdir", default=ROOT / "runs")
    a = ap.parse_args()

    cfg = load_cfg()
    GEN.mkdir(parents=True, exist_ok=True)
    spectrum = GEN / "spectrum_120kV.txt"
    if not spectrum.exists():
        raise SystemExit("run scripts/make_spectrum.py first")
    coll = write_collimator(cfg, a.cassette)
    includes = [TOPAS / "common" / f for f in ("world.txt", "physics.txt", "gantry.txt", "source.txt")]
    includes += [spectrum, coll]
    if not a.no_bowtie:
        includes.append(write_bowtie(cfg, a.cassette))
    phantom = TOPAS / "phantoms" / f"{a.phantom}.txt"
    includes.append(phantom)

    step = cfg["simulation"]["angle_step_deg"]
    angles = a.angles if a.angles else [i * step for i in range(int(round(360 / step)))]
    hist = a.histories or cfg["simulation"]["histories_per_angle"]
    tag = f"{a.phantom}_{a.cassette}{'_nobowtie' if a.no_bowtie else ''}"
    outdir = Path(a.outdir) / tag
    outdir.mkdir(parents=True, exist_ok=True)
    scorers = scorers_in(phantom)

    # TOPAS treats several files on one includeFile line as separate chains and refuses
    # a parameter that two chains both inherit from the defaults, so merge everything
    # into one base file per run set.
    base = outdir / "base.txt"
    base.write_text("".join(f"# ---- {p.relative_to(ROOT)}\n{p.read_text()}\n" for p in includes))

    for k, phi in enumerate(angles):
        stem = f"{tag}_kv{phi:05.1f}"
        body = [f"# {stem}: kV source angle {phi} deg IEC (XVI gantry {(phi - cfg['geometry']['kv_offset_deg']) % 360:.1f} deg)",
                f"includeFile = {base}",
                f"d:Ge/Gantry/RotZ = {phi:.3f} deg",
                f"i:So/KV/NumberOfHistoriesInRun = {hist}",
                f"i:Ts/Seed = {1000 + k}"]
        body += [f's:Sc/{s}/InputFile = "{TOPAS / "data" / "Muen.dat"}"' for s in tle_scorers_in(phantom)]
        body += [f's:Sc/{s}/OutputFile = "{outdir / (stem + "_" + s)}"' for s in scorers]
        (outdir / f"{stem}.txt").write_text("\n".join(body) + "\n")
    print(f"wrote {len(angles)} run files to {outdir}")


if __name__ == "__main__":
    main()
