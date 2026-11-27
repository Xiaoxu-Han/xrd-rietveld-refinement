#!/usr/bin/env python
"""Run one generic staged single-phase Rietveld refinement.

Example:
    python run_rietveld.py --data sample.brml --cif phase.cif \
        --out fit.gpx --phase-name phase --x 0.10 --kind generic \
        --mask-windows default --artifact-peaks default --sh-order 6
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


def parse_peaks(value: str, defaults=None):
    defaults = list(defaults or [])
    v = value.strip().lower()
    if v in ("none", "no", "off", ""):
        return None
    if v == "default":
        return defaults
    return [float(x) for x in json.loads(value)]


def main():
    ap = argparse.ArgumentParser(description="Staged GSAS-II Rietveld refinement.")
    ap.add_argument("--data", required=True)
    ap.add_argument("--cif", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--instprm", default=None)
    ap.add_argument("--config", default=None,
                    help="Path to local_config.yaml (defaults to repo root)")
    ap.add_argument("--phase-name", default="phase")
    ap.add_argument("--x", type=float, default=0.0,
                    help="Nominal doping x for A/B occupancy decoration")
    ap.add_argument("--kind", default="generic",
                    choices=["generic", "r3c", "preserve"])
    ap.add_argument("--mask-windows", default="default")
    ap.add_argument("--artifact-peaks", default="default")
    ap.add_argument("--bkg-terms", type=int, default=None)
    ap.add_argument("--sh-order", type=int, default=None,
                    help="0 = no preferred orientation; 6 = SH6")
    ap.add_argument("--refine-size", action="store_true")
    ap.add_argument("--o-uiso", type=float, default=None)
    ap.add_argument("--title", default=None)
    ap.add_argument("--rwp-max", type=float, default=None)
    ap.add_argument("--gof-max", type=float, default=None)
    args = ap.parse_args()

    out = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    cfg = core.load_config(args.config)
    inst = cfg.get("instrument", {})
    ref = cfg.get("refinement", {})
    artifacts = cfg.get("artifacts", {})
    decoration = (cfg.get("phase") or {}).get("decoration")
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
    bkg_terms = args.bkg_terms if args.bkg_terms is not None else ref.get("bkg_terms", 20)
    sh_order = args.sh_order if args.sh_order is not None else ref.get("sh_order", 0)
    o_uiso = args.o_uiso if args.o_uiso is not None else ref.get("o_uiso", 0.02)
    refine_size = bool(args.refine_size or ref.get("refine_size", False))
    rwp_max = args.rwp_max if args.rwp_max is not None else ref.get("rwp_max", 15.0)
    gof_max = args.gof_max if args.gof_max is not None else ref.get("gof_max", 2.0)

    windows = parse_windows(args.mask_windows, artifacts.get("mask_windows"))
    peaks = parse_peaks(args.artifact_peaks, artifacts.get("artifact_peaks"))
    core.require_gsasii()
    proj = core.G2Project(newgpx=out)
    hist = core.load_histogram(proj, args.data, instprm)
    core.apply_mask_windows(hist, windows)
    ph = proj.add_phase(args.cif, phasename=args.phase_name, histograms=[hist])
    core.prepare_phase(ph, args.x, kind=args.kind, decoration=decoration)
    core.staged_refine(
        proj, hist, ph,
        bkg_terms=bkg_terms,
        artifact_peaks=peaks,
        sh_order=sh_order,
        refine_size=refine_size,
        o_uiso=o_uiso,
        out_gpx=out,
    )
    rec = core.compute_metrics(proj, hist, [ph], windows)
    gates = core.check_gates(rec, rwp_max=rwp_max, gof_max=gof_max)
    result = {"metrics": rec, "gates": gates}
    metrics_path = os.path.splitext(out)[0] + ".metrics.json"
    with open(metrics_path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2, ensure_ascii=False)
    print(json.dumps({
        "gpx": out,
        "metrics_json": metrics_path,
        "Rwp_all": rec["Rwp_all"],
        "Rwp_artifact_excluded": rec["Rwp_artifact_excluded"],
        "GOF": rec["GOF"],
        "pass": gates["pass"],
        "failures": gates["failures"],
    }, indent=2))


if __name__ == "__main__":
    main()
