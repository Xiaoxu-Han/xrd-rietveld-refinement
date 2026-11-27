#!/usr/bin/env python
"""Plot a GSAS-II refinement as a publication RGB TIFF/PNG.

Example:
    python plot_rietveld.py --gpx fit.gpx --out fit.tiff \
        --dpi 400 --spine-width 1.6 --tick-width 1.4
"""
from __future__ import annotations

import argparse
import json
import os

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
    ap = argparse.ArgumentParser(description="Rietveld publication plot.")
    ap.add_argument("--gpx", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--dpi", type=int, default=None)
    ap.add_argument("--format", default=None, choices=["tiff", "tif", "png", "pdf"])
    ap.add_argument("--spine-width", type=float, default=None)
    ap.add_argument("--tick-width", type=float, default=None)
    ap.add_argument("--config", default=None,
                    help="Path to local_config.yaml (defaults to repo root)")
    ap.add_argument("--title", default=None)
    ap.add_argument("--mask-windows", default="default")
    ap.add_argument("--phase-fractions", default=None,
                    help="Optional JSON dict {phase:[fraction,esd]}")
    args = ap.parse_args()

    cfg = core.load_config(args.config)
    plt_cfg = cfg.get("plot", {})
    artifacts = cfg.get("artifacts", {})
    dpi = args.dpi if args.dpi is not None else plt_cfg.get("dpi", 400)
    fmt = args.format or plt_cfg.get("format", "tiff")
    spine_width = (args.spine_width if args.spine_width is not None
                   else plt_cfg.get("spine_width", 1.6))
    tick_width = (args.tick_width if args.tick_width is not None
                  else plt_cfg.get("tick_width", 1.4))

    core.require_gsasii()
    proj = core.G2Project(gpxfile=args.gpx)
    hist = proj.histogram(0)
    phases = proj.phases()
    windows = parse_windows(args.mask_windows, artifacts.get("mask_windows"))
    rec = core.compute_metrics(proj, hist, phases, windows)

    fractions = None
    if args.phase_fractions:
        fractions = json.loads(args.phase_fractions)
    elif len(phases) > 1:
        fractions = rec.get("phase_fractions")

    title = args.title
    if title is None:
        title = hist.name.replace("PWDR ", "").strip()

    out = core.plot_rietveld(
        hist, phases, args.out,
        title=title,
        phase_fractions=fractions,
        rwp_override=rec.get("Rwp_fit"),
        gof_override=rec.get("GOF"),
        dpi=int(dpi),
        fmt=fmt,
        spine_width=float(spine_width),
        tick_width=float(tick_width),
        colors=plt_cfg.get("colors"),
    )
    print(os.path.abspath(out))


if __name__ == "__main__":
    main()
