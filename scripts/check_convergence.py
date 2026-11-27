#!/usr/bin/env python
"""Read a GSAS-II .gpx and report Rwp/GOF/Bragg/ADP/occupancy gates.

Example:
    python check_convergence.py --gpx fit.gpx --json fit.metrics.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import rietveld_core as core


def parse_windows(value: str, defaults=None):
    defaults = list(defaults or [])
    v = value.strip().lower()
    if v in ("none", "no", "off", ""):
        return None
    if v == "default":
        return defaults
    return [tuple(float(x) for x in pair) for pair in json.loads(value)]


def main():
    ap = argparse.ArgumentParser(description="Check Rietveld convergence gates.")
    ap.add_argument("--gpx", required=True)
    ap.add_argument("--json", default=None)
    ap.add_argument("--config", default=None,
                    help="Path to local_config.yaml (defaults to repo root)")
    ap.add_argument("--mask-windows", default="default")
    ap.add_argument("--rwp-max", type=float, default=None)
    ap.add_argument("--gof-max", type=float, default=None)
    ap.add_argument("--bragg-max", type=float, default=None)
    ap.add_argument("--adp-min", type=float, default=None)
    ap.add_argument("--occ-min", type=float, default=None)
    ap.add_argument("--occ-max", type=float, default=None)
    ap.add_argument("--shift-max", type=float, default=None)
    ap.add_argument("--fail-exit", action="store_true")
    args = ap.parse_args()

    cfg = core.load_config(args.config)
    ref = cfg.get("refinement", {})
    artifacts = cfg.get("artifacts", {})

    def pick(value, key, default):
        return value if value is not None else ref.get(key, default)

    core.require_gsasii()
    proj = core.G2Project(gpxfile=args.gpx)
    hist = proj.histogram(0)
    phases = proj.phases()
    windows = parse_windows(args.mask_windows, artifacts.get("mask_windows"))
    rec = core.compute_metrics(proj, hist, phases, windows)
    gates = core.check_gates(
        rec,
        rwp_max=pick(args.rwp_max, "rwp_max", 15.0),
        gof_max=pick(args.gof_max, "gof_max", 2.0),
        bragg_max=pick(args.bragg_max, "bragg_max", 20.0),
        adp_min=pick(args.adp_min, "adp_min", 0.0),
        occ_min=pick(args.occ_min, "occ_min", 0.0),
        occ_max=pick(args.occ_max, "occ_max", 1.2),
        shift_max=pick(args.shift_max, "shift_max", 0.2),
    )
    result = {"metrics": rec, "gates": gates}
    payload = json.dumps(result, indent=2, ensure_ascii=False)
    print(payload)
    if args.json:
        os.makedirs(os.path.dirname(os.path.abspath(args.json)), exist_ok=True)
        with open(args.json, "w", encoding="utf-8") as fh:
            fh.write(payload + "\n")
    if args.fail_exit and not gates["pass"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
