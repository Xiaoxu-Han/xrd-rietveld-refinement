#!/usr/bin/env python
"""Create a GSAS-II project from a powder pattern and apply optional masks.

Example:
    python prepare_data.py --data sample.brml --out sample.gpx
    python prepare_data.py --data sample.xye --out sample.gpx \
        --mask-windows '[[20.5,21.0],[21.7,22.3]]'
"""
from __future__ import annotations

import argparse
import json
import os

import rietveld_core as core


def parse_windows(value: str, defaults=None):
    defaults = list(defaults or [])
    if value is None:
        return defaults
    v = value.strip().lower()
    if v in ("none", "no", "off", ""):
        return None
    if v == "default":
        return defaults
    data = json.loads(value)
    return [tuple(float(x) for x in pair) for pair in data]


def main():
    ap = argparse.ArgumentParser(description="Prepare a GSAS-II powder project.")
    ap.add_argument("--data", required=True, help="Input .brml/.xye powder file")
    ap.add_argument("--out", required=True, help="Output .gpx project")
    ap.add_argument("--instprm", default=None,
                    help="GSAS-II .instprm file; created next to --out if omitted")
    ap.add_argument("--config", default=None,
                    help="Path to local_config.yaml (defaults to repo root)")
    ap.add_argument("--mask-windows", default="default",
                    help="'default', 'none', or JSON list of [lo,hi] windows")
    ap.add_argument("--no-mask", action="store_true", help="Do not mask any points")
    args = ap.parse_args()

    out = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    cfg = core.load_config(args.config)
    inst = cfg.get("instrument", {})
    artifacts = cfg.get("artifacts", {})
    instprm = args.instprm or inst.get("instprm_path")
    if instprm:
        instprm = os.path.expanduser(instprm)
    else:
        instprm = os.path.splitext(out)[0] + ".instprm"
    if not os.path.exists(instprm):
        core.make_instprm(
            instprm,
            lam1=inst.get("lam1", 1.54056),
            lam2=inst.get("lam2", 1.54439),
            polariz=inst.get("polarization", 0.7),
            u=inst.get("u", 2.0),
            v=inst.get("v", -2.0),
            w=inst.get("w", 50.0),
            shl=inst.get("shl", 0.002),
            radius_mm=inst.get("radius_mm", 240.0),
        )

    windows = None if args.no_mask else parse_windows(
        args.mask_windows, artifacts.get("mask_windows"))
    core.require_gsasii()
    proj = core.G2Project(newgpx=out)
    hist = core.load_histogram(proj, args.data, instprm)
    keep = core.apply_mask_windows(hist, windows)
    proj.save(out)

    d = hist.data["data"][1]
    summary = {
        "out": out,
        "instprm": instprm,
        "histogram": hist.name,
        "n_points": int(len(d[0])),
        "two_theta_min": float(d[0].min()),
        "two_theta_max": float(d[0].max()),
        "n_masked": int((~keep).sum()),
        "mask_windows": windows,
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
