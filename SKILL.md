---
name: xrd-rietveld-refinement
description: Use when performing, troubleshooting, or automating Rietveld refinement of powder XRD data with GSAS-II (Bruker .brml, .xye, CIF phases), especially perovskite phase identification (P/Q/R/Pbcm/R3c), staged parameter release, artifact handling, two-phase tests, convergence gates, and publication TIFF plots. Requires the GSAS-II Python API, numpy, matplotlib, and Pillow.
---

# XRD Rietveld Refinement (GSAS-II)

## When to use

- Refining laboratory Cu Kα or synchrotron/neutron powder XRD with GSAS-II.
- Distinguishing subtle perovskite polymorphs (Pbma/Pbcm/P21ma/Pbnm/R3c/Pnma supercells).
- Building a staged, reproducible refinement rather than releasing all parameters at once.
- Handling W Lα / Cu Kβ / Al sample-holder artifacts.
- Testing a second phase or a minority high-temperature phase.
- Checking convergence, diagnosing divergence, and producing journal-style TIFF figures.

## Dependencies

- Python environment with **GSAS-II** (tested: GSAS-II 5.10.3, Python 3.13).
- `GSASII.GSASIIscriptable.G2Project`.
- `numpy`, `matplotlib`, `Pillow`, `xmltodict` (for Bruker .brml).
- The GSAS-II binaries must be co-located with the Python package.

Quick check:

```bash
python -c "from GSASII.GSASIIscriptable import G2Project; print('GSAS-II OK')"
```

## Inputs

- Powder pattern: Bruker `.brml` or three-column `.xye` (2θ, intensity, σ).
- Instrument parameter file (`.instprm`), or generate the default Cu Kα file with `prepare_data.py`.
- Starting CIF(s).
- Nominal composition `x` for A/B site occupancy decoration.
- Known artifact windows / holder lines (optional but recommended).

## Configuration precedence

The scripts load settings in this order:

1. **CLI arguments** (highest priority).
2. **`local_config.yaml`** in the repository root, if present.
3. **Built-in defaults** in `rietveld_core.py` (lowest priority).

Copy `config.example.yaml` to `local_config.yaml` and edit only your local
copy. `local_config.yaml` is git-ignored and must never contain unpublished
data paths, sample IDs, or credentials. `config.example.yaml` is the public
template and must contain no absolute local paths.

`--kind generic` and `--kind r3c` are **beta**: they read the A/B substitution
model from `phase.decoration`, and they are not covered by the bundled smoke
test. `--kind preserve` ignores `phase.decoration` and is the tested path. The
pre-normalization occupancy is `host: 1 + host_slope*x` and
`substituent: coefficient*x`, then each site is normalized to a total of 1.
See `config.example.yaml`.

Useful keys:

```yaml
phase:
  decoration: null          # required for --kind generic / r3c
instrument:
  instprm_path: null          # null = auto-generate a Cu Kα .instprm
  lam1: 1.54056
  lam2: 1.54439
  polarization: 0.7
  u: 2.0
  v: -2.0
  w: 50.0
  shl: 0.002
cif_search_paths: []
refinement:
  bkg_terms: 20
  o_uiso: 0.02
  sh_order: 0
  refine_size: false
  rwp_max: 15.0
  gof_max: 2.0
  bragg_max: 20.0
plot:
  dpi: 400
  format: tiff
  spine_width: 1.6
  tick_width: 1.4
  colors:
    obs: "#08306b"
    calc: "#d62728"
    difference: "#6baed6"
    bragg: ["#2ca02c", "#ff7f0e"]
```

## SOP — parameter release order

Do not release all parameters at once. Use this order and re-converge after each stage.

0. **Inspect and validate**
   - Check 2θ range, step, counting time, wavelength, geometry.
   - Check CIF space-group setting, cell, atom labels, occupancies, and compatibility with GSAS-II.
   - Identify W Lα / Cu Kβ / Al-holder / unknown impurity lines.
   - Decide whether to mask artifacts or model them as fixed-position Gaussian background peaks.
1. **Background + scale + zero**
   - Chebyshev-1, start with 8–12 terms; increase to 20–25 only if needed.
   - Refine histogram scale (single phase) and zero.
   - Keep structure, cell, profile fixed.
2. **Unit cell**
   - Refine cell parameters only.
   - If the cell collapses or “no reflections” appears, reset to CIF cell and check space group/limits.
3. **Peak profile**
   - Refine U, V, W, X, Y, SH/L.
   - Inspect FWHM vs 2θ and asymmetry.
4. **Size / microstrain**
   - Try isotropic size/mustrain; accept only if positive and stable.
   - If size hits a lower bound or mustrain goes negative, fix at 1 µm / 1000 µstrain and report that sample broadening is at the resolution limit.
5. **Preferred orientation**
   - March-Dollade first; use spherical harmonics (SH, order 6) only for weak texture.
   - SH coefficients >3–5 are suspicious; treat as empirical and consider turning SH off.
6. **Constraints**
   - Tie dopant/host atoms on the same A site: dAx, dAy, dAz, AUiso.
   - Tie host and substituent cations on the same B site.
   - Tie O ADPs or fix O Uiso at 0.01–0.03 Å².
   - Fix occupancies to nominal unless there is strong evidence; if refining, add sum constraints (A site = 1, B site = 1).
7. **ADPs**
   - Refine cation isotropic ADPs only; keep O ADPs fixed/tied.
   - Reject negative or absurd ADPs; revert/fix the offending atom.
8. **Atomic coordinates**
   - Refine B-site cation coordinates first.
   - Then O coordinates, preferably with bond-distance restraints (B–O, A–O).
   - Keep A-site dopants tied to the host A-site position.
9. **Occupancies**
   - Only if physically justified and stable.
   - Add equation constraints: A-site sum = 1, B-site sum = 1.
   - If any occupancy goes negative or >1.2, revert to nominal.
10. **Final refinement**
    - Re-converge all selected parameters.
    - Check gates, residual difference curve, cell-volume trend, and phase fractions.
    - Save `.gpx`, JSON metrics, and figures.

## Convergence gates

| Metric | Target | Action if failed |
|---|---|---|
| Rwp (artifact-excluded) | <10% aspirational; <15% acceptable for lab data | Check profile/background/artifacts; do not add phases blindly |
| Rwp (all data) | Report separately | Artifact peaks can dominate; report both raw and masked |
| GOF | 1.0–2.0 | >2.5: inspect residuals, profile, background, ADP/occupancy |
| Bragg R | <15–20% | Check structural model/intensities |
| Cation Uiso | >0, usually 0.005–0.08 Å² | Fix/tie or revert; never accept negative Uiso |
| O Uiso | fixed 0.01–0.03 Å² | Tie/fix; O ADPs are poorly determined by lab X-ray |
| Occupancy | 0–1.2, site sums constrained | Revert to nominal |
| Max shift/esd | <0.1 (acceptable <0.2) | Add cycles, fix correlated parameters |
| Second phase | >2–3% and significant esd | Reject if fraction is at noise level |
| Difference curve | No systematic residual at strong peaks | Improve profile/background; consider texture/stacking faults |

Report **Rwp(all)** and **Rwp(artifact-excluded)** separately. Never compare an all-data Rwp to a masked Rwp without saying so.

## Anti-divergence fallback

1. **Rwp jumps >2× or refinement diverges**
   - Revert to the last good `.gpx`.
   - Fix the parameter just released; re-converge.
   - Reduce the number of free parameters; add constraints.
2. **Negative Uiso**
   - Fix/tie O ADPs first.
   - Tie equivalent A-site/B-site atoms.
   - If a cation Uiso remains negative, fix it at 0.01 and continue.
3. **Negative or >1.2 occupancy**
   - Revert to nominal occupancy.
   - Add A-site/B-site sum constraints.
   - Set zero-occupancy atoms to `refinement_flags=' '`, Uiso=0.01.
4. **Size/mustrain unstable**
   - Fix size = 1 µm, mustrain = 1000 µstrain.
   - Do not interpret fixed values as real crystallite size/strain.
5. **Scale/SVD singularity**
   - Do not refine histogram scale and phase scale simultaneously for a single phase.
   - For two phases: fix histogram scale, fix one phase scale, refine the other.
6. **Zero/Shift 100% correlated**
   - Refine zero only, or shift only; never both without a constraint.
7. **SH coefficients explode**
   - Turn off SH; use March-Dollade or no preferred orientation.
   - Do not interpret large SH coefficients as proven texture.
8. **Two-phase fit unstable**
   - Freeze main-phase atoms/cell/scale.
   - Fix histogram scale.
   - Refine second-phase scale and cell only.
   - Require >2–3% fraction and >0.5–1% Rwp improvement before full two-phase.
9. **“No reflections in data range”**
   - Reset cell to CIF.
   - Check space-group setting and histogram limits.
   - Avoid incompatible CIFs; standardize with Bilbao if available.
   - Use a CIF rather than manually adding atoms for high-symmetry phases.
10. **CIF symmetry mismatch**
    - Reject or standardize the CIF; never force incompatible symmetry operations.
11. **Artifact background peaks go negative**
    - Remove that peak or fix its intensity to 0.
    - Prefer masking over negative background peaks.
12. **Plot save error**
    - Remove the existing output file before `savefig`.
    - Wrap plot generation in try/except so a plot failure does not invalidate a completed refinement.
    - Convert to RGB TIFF with Pillow for journal submission.

## Artifact handling

- Common W Lα / Cu Kβ lines: ~20.76, 22.04, 31.28, 37.06, 44.7, 55.5, 64.9, 73.4°.
- Al holder: ~38.5, 44.7, 65.0, 78.2°.
- Unknown weak line: do not assign it to a phase without evidence; mask or model as a background/impurity peak.
- Two valid strategies:
  1. mask windows (weights → 0) and report `Rwp(masked)`;
  2. model fixed-position Gaussian background peaks and report `Rwp(all)`.
- Always report both raw and artifact-excluded Rwp if artifacts are present.
- Public defaults define **no** mask windows or artifact peaks. Put
  lab-specific values in `local_config.yaml` under
  `artifacts.mask_windows` and `artifacts.artifact_peaks`.

## Two-phase rules

- Use only when single-phase residuals show phase-specific peaks or when phase coexistence is physically expected.
- Start with main phase frozen: refine second scale + cell only.
- Accept only if:
  - second fraction >2–3% and esd significant;
  - Rwp improves by >0.5–1%;
  - Bragg R and characteristic residuals improve;
  - parameters remain physical.
- If accepted, run full two-phase with both cells/atoms, but constrain site occupancies and ADPs.
- Beware: overlapping peaks can make phase fractions and ADPs strongly correlated.

## Plotting standard

- Yobs: dark-blue crosses, scatter only.
- Ycalc: red solid line.
- Difference: light-blue solid line, offset below the pattern.
- Bragg marks: green vertical ticks between difference and pattern; second phase in orange on a second row.
- Four black spines, inward ticks, no y tick numbers, serif font.
- Rwp and GOF in the upper-left; legend upper-right; phase percentages in the minority legend.
- TIFF: RGB, 400 DPI, LZW compression; remove existing file before saving.
- Add extra top margin (≈0.18 × intensity span) so metrics do not overlap the tallest peak.

## Scripts

| Script | Purpose |
|---|---|
| `scripts/rietveld_core.py` | Shared library: data import, masks, background peaks, composition decoration, constraints, staged refinement, metrics, gates, plotting. |
| `scripts/prepare_data.py` | Create a GSAS-II project from `.brml`/`.xye`, write/read `.instprm`, apply masks. |
| `scripts/run_rietveld.py` | Run one generic staged single-phase refinement from CLI arguments. |
| `scripts/check_convergence.py` | Read a `.gpx`, print metrics and gate pass/fail, optional JSON output. |
| `scripts/plot_rietveld.py` | Publication TIFF/PNG plot with thick borders/ticks, Bragg rows, Rwp/GOF. |

## Quick start (placeholder paths)

```bash
python scripts/prepare_data.py \
  --data sample.brml \
  --out sample.gpx \
  --instprm sample.instprm

python scripts/run_rietveld.py \
  --data sample.brml \
  --cif phase.cif \
  --out fit.gpx \
  --phase-name phase \
  --x 0.10 \
  --kind generic \
  --sh-order 6

python scripts/check_convergence.py --gpx fit.gpx --json fit_metrics.json

python scripts/plot_rietveld.py \
  --gpx fit.gpx \
  --out fit.tiff \
  --dpi 400 \
  --spine-width 1.6 \
  --tick-width 1.4
```

`--kind generic` / `--kind r3c` are beta and require `phase.decoration`; the
bundled fluoroapatite example uses the tested `--kind preserve` path.

## References

- `references/troubleshooting.md` — errors, divergence causes, and fixes collected from real refinements.
- `README.md` — installation, configuration, example data, and copy-paste prompts.
- `examples/DATA_SOURCE.md` — provenance and license of the bundled standard data.
