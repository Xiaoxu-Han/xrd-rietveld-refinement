# xrd-rietveld-refinement

A reproducible, staged **Rietveld refinement workflow for powder XRD** built on
the GSAS-II Python API. It is designed for complex perovskite datasets where
naive “release everything” refinements diverge, and where subtle polymorphs
(Pbma / Pbcm / P21ma / Pbnm / R3c / Pnma supercells) are difficult to
distinguish by visual inspection.

The skill provides:

- A defined **parameter-release SOP** (background → cell → profile →
  size/strain → texture → constraints → ADPs → coordinates → occupancies).
- **Convergence gates** for Rwp, GOF, Bragg R, ADPs, occupancies, and
  shift/esd.
- **Anti-divergence fallbacks** for the common GSAS-II failure modes.
- Artifact handling for W Lα / Cu Kβ / Al sample-holder lines.
- Single-phase and two-phase Bragg-mark plotting.
- Publication-ready **RGB TIFF, 400 DPI** figures.

![Demo Rietveld fit](assets/demo_fit.png)

*Demo: official GSAS-II fluoroapatite laboratory Cu Kα tutorial data refined
with this workflow (`--kind preserve`, Rwp = 9.38%, GOF = 1.68).*

## Workflow overview

1. **Import and validate** the pattern and CIF; check space-group setting and
   artifact lines.
2. **Background + scale + zero** — Chebyshev background, no structural release.
3. **Unit cell**.
4. **Peak profile** — U, V, W, X, Y, SH/L.
5. **Size / microstrain** — accept only if positive and stable; otherwise fix
   at the resolution limit.
6. **Preferred orientation** — March-Dollade first; SH6 only for weak texture.
7. **Constraints** — tie host/substituent cations on A and B sites; fix O ADPs.
8. **Cation ADPs** — reject negative/absurd values.
9. **Atomic coordinates** — B-site first, then O with restraints.
10. **Occupancies** — only with A-site/B-site sum constraints.
11. **Final convergence check** and publication figure.

See [`SKILL.md`](SKILL.md) for the full SOP and gates.

## Requirements

- Python 3.10+ (tested with 3.13).
- **GSAS-II** installed separately (conda/pixi/source). The Python package must
  expose `GSASII.GSASIIscriptable.G2Project`.
- `numpy`, `matplotlib`, `Pillow`, `PyYAML`, `xmltodict`.

```bash
# Example: activate your GSAS-II environment first
python -c "from GSASII.GSASIIscriptable import G2Project; print('GSAS-II OK')"
pip install -r requirements.txt
```

GSAS-II is not installed from this repository; see
<https://gsas-ii.readthedocs.io/> for installation.

## Configuration

Copy the public template and edit only your local copy:

```bash
cp config.example.yaml local_config.yaml
```

`local_config.yaml` is **git-ignored**. Never put unpublished data paths,
sample IDs, credentials, or private CIF libraries in `config.example.yaml`.

Precedence:

```text
CLI arguments  >  local_config.yaml  >  built-in defaults
```

Useful keys include the default `.instprm` path, CIF search paths, the
`phase.decoration` A/B substitution model, refinement thresholds, plot colors,
DPI, and spine/tick width. If `instrument.instprm_path` is `null`, a Cu Kα
`.instprm` is generated automatically. `phase.decoration` is required for
`--kind generic` and `--kind r3c`; `--kind preserve` does not use it.

## Mode status

| Mode | Status | Notes |
|---|---|---|
| `--kind preserve` | Stable | Covered by the bundled fluoroapatite smoke test. |
| `--kind generic` | Beta | Requires `phase.decoration`; validate against your own CIF/instrument before production use. |
| `--kind r3c` | Beta | Requires `phase.decoration`; validate against your own CIF/instrument before production use. |

## Example data

`examples/fluoroapatite/` contains the official GSAS-II tutorial data for
laboratory Cu Kα fluoroapatite:

- `FAP.XRA` — powder pattern.
- `INST_XRY.PRM` — instrument parameters.
- `FAP.cif` — starting model derived from the official tutorial `FAP.EXP`.

Source and license details: [`examples/DATA_SOURCE.md`](examples/DATA_SOURCE.md).
The example data remain under the GSAS-II Open Source License; the code in this
repository is MIT-licensed.

## Quick start

```bash
# 1. Prepare a GSAS-II project (optional; run_rietveld also imports directly)
python scripts/prepare_data.py \
  --data examples/fluoroapatite/FAP.XRA \
  --out /tmp/fap_prepared.gpx \
  --instprm examples/fluoroapatite/INST_XRY.PRM \
  --mask-windows none

# 2. Run the staged refinement
python scripts/run_rietveld.py \
  --data examples/fluoroapatite/FAP.XRA \
  --cif examples/fluoroapatite/FAP.cif \
  --out /tmp/fap_fit.gpx \
  --phase-name FAP \
  --x 0 \
  --kind preserve \
  --mask-windows none \
  --artifact-peaks none \
  --bkg-terms 10 \
  --sh-order 0

# 3. Check convergence gates
python scripts/check_convergence.py \
  --gpx /tmp/fap_fit.gpx \
  --json /tmp/fap_metrics.json \
  --mask-windows none

# 4. Publication figure
python scripts/plot_rietveld.py \
  --gpx /tmp/fap_fit.gpx \
  --out /tmp/fap_fit.png \
  --format png \
  --dpi 400 \
  --spine-width 1.6 \
  --tick-width 1.4
```

Use `--kind generic` and `--x <doping>` for A/B-site occupancy decoration.
This path is **beta**: the substitution model is read from `phase.decoration`
in `local_config.yaml` (see `config.example.yaml`), and results should be
validated against your own system. Use `--kind preserve` for a fully occupied
standard structure such as fluoroapatite; this is the path covered by the
bundled example.

## Natural-language prompts

These are examples of how to invoke the skill in an agent session:

1. **Refine a standard pattern**
   > Use `xrd-rietveld-refinement` to refine
   > `examples/fluoroapatite/FAP.XRA` with `FAP.cif` and
   > `INST_XRY.PRM`, follow the staged SOP, and report Rwp(all),
   > Rwp(artifact-excluded), GOF, Bragg R, and the final cell.

2. **Screen perovskite polymorphs**
   > Use `xrd-rietveld-refinement` to screen Pbcm, P21ma, and Pbnm CIFs against
   > my laboratory Cu Kα pattern. Use nominal A/B occupancy, tie equivalent
   > sites, keep O ADPs fixed, and reject any phase that does not improve both
   > Rwp and Bragg R.

3. **Make a publication figure**
   > Use `xrd-rietveld-refinement` to plot the refined `.gpx` as an RGB TIFF
   > at 400 DPI with dark-blue Yobs crosses, red Ycalc, light-blue difference,
   > green/orange Bragg rows, inward ticks, and Rwp/GOF in the upper-left.

## Repository layout

```text
.
├── SKILL.md
├── README.md
├── LICENSE
├── requirements.txt
├── config.example.yaml
├── .gitignore
├── assets/demo_fit.png
├── examples/
│   ├── DATA_SOURCE.md
│   ├── LICENSE_GSAS-II.txt
│   └── fluoroapatite/
│       ├── FAP.XRA
│       ├── FAP.cif
│       └── INST_XRY.PRM
├── references/troubleshooting.md
└── scripts/
    ├── rietveld_core.py
    ├── prepare_data.py
    ├── run_rietveld.py
    ├── check_convergence.py
    └── plot_rietveld.py
```

## Scope and caveats

- Lab Cu Kα XRD cannot definitively distinguish P/Q/R polymorphs when Rwp
  differences are <1%; use dielectric, neutron, synchrotron, PDF, or TEM
  evidence.
- SH coefficients are empirical; large values (>3–5) are suspicious.
- Fixed size/mustrain means “instrument-resolution limit”, not a real
  crystallite size.
- Artifact peaks must be masked or modelled; report both raw and
  artifact-excluded Rwp.
- `--kind generic` / `--kind r3c` are beta. The bundled example uses
  `--kind preserve`; decoration-driven refinements require independent
  validation of occupancies, ADPs, and convergence.
- Rwp <10% is aspirational for complex doped perovskites. Report the best
  achievable value and explain profile/phase limits honestly.

## License

Code and documentation: **MIT** (see [`LICENSE`](LICENSE)).

Example data: **GSAS-II Open Source License** (see
[`examples/LICENSE_GSAS-II.txt`](examples/LICENSE_GSAS-II.txt)).
