"""mAs delivered per kV source angle bin, from the XVI frame manifests.

Reads exposed_frames.csv (one row per exposed frame, XVI gantry angle from _Frames.xml)
and per_acquisition.csv (mA and pulse length per acquisition). The kV source angle is
the XVI gantry angle + kv_offset_deg (90). KIM logs are a cross-check only: they miss
15 to 35 percent of exposed frames.

Output columns: patient, fraction, preset, cassette, kv_bin_deg, frames, mAs
Usage:
  python scripts/angle_weights.py --report-dir "<prime-dose-report>/report" --out runs/weights.csv
  python scripts/angle_weights.py ... --preset 4a          # one preset only
"""
import argparse
import csv
import tomllib
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report-dir", required=True)
    ap.add_argument("--out", default=ROOT / "runs" / "weights.csv")
    ap.add_argument("--preset", action="append", help="limit to these preset codes")
    ap.add_argument("--patient", action="append")
    a = ap.parse_args()

    cfg = tomllib.loads((ROOT / "config" / "xvi.toml").read_text())
    step = cfg["simulation"]["angle_step_deg"]
    offset = cfg["geometry"]["kv_offset_deg"]
    presets = cfg["presets"]
    rep = Path(a.report_dir)

    acq = {}
    with open(rep / "per_acquisition.csv", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            acq[r["uid"]] = r

    bins = defaultdict(lambda: [0, 0.0])
    unknown = defaultdict(int)
    with open(rep / "exposed_frames.csv", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            code = r["preset"]
            if a.preset and code not in a.preset:
                continue
            if a.patient and r["patient"] not in a.patient:
                continue
            ac = acq.get(r["uid"])
            if ac and ac["ma"] and ac["ms"]:
                mas = float(ac["ma"]) * float(ac["ms"]) / 1000.0
            elif code in presets:
                mas = presets[code][0] * cfg["beam"]["pulse_ms"] / 1000.0
            else:
                unknown[code] += 1
                continue
            cassette = presets.get(code, [None, "S20"])[1]
            phi = (float(r["angle"]) + offset) % 360.0
            kbin = (round(phi / step) * step) % 360.0
            key = (r["patient"], r["fraction"], code, cassette, kbin)
            bins[key][0] += 1
            bins[key][1] += mas

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["patient", "fraction", "preset", "cassette", "kv_bin_deg", "frames", "mAs"])
        for k in sorted(bins):
            w.writerow([*k, bins[k][0], f"{bins[k][1]:.3f}"])
    total = sum(v[1] for v in bins.values())
    print(f"wrote {out}: {len(bins)} rows, {sum(v[0] for v in bins.values())} frames, {total:.1f} mAs")
    if unknown:
        print("skipped frames with unknown preset:", dict(unknown))


if __name__ == "__main__":
    main()
