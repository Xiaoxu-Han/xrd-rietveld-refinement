# Troubleshooting — XRD Rietveld refinement with GSAS-II

This file collects errors, divergence causes, and fixes encountered during
real refinements of doped perovskite / ferroelectric powders.  The fixes are
deliberately conservative: preserve data self-consistency, avoid overfitting,
and never force a phase that the data do not support.

## 1. Import and environment

### `ModuleNotFoundError: xmltodict` / Bruker `.brml` reader skipped
- Cause: GSAS-II's Bruker BRML importer needs `xmltodict`.
- Fix: install `xmltodict` in the same Python environment as GSAS-II.
- Check: `python -c "import xmltodict; from GSASII.GSASIIscriptable import G2Project"`.

### Instrument parameters are missing or wrong geometry
- Cause: no `.instprm`, or a single-wavelength file interpreted as
  Debye-Scherrer.
- Fix: include `Lam1` and `Lam2` (Cu Kα) so GSAS-II sets Bragg-Brentano;
  explicitly add `Diff-type:Bragg-Brentano` and `Gonio.radius`.
- The default generated file uses Cu Kα1 = 1.54056 Å, Kα2 = 1.54439 Å,
  I(Kα2)/I(Kα1) = 0.5, U=2, V=-2, W=50, SH/L=0.002.

### `.xye` data are treated as normalized rather than counts
- `.xye` third column is σ; GSAS-II sets w = 1/σ².
- If rebinned counts are used, σ = sqrt(sum counts) and y = sum counts.
- Coarse rebinning (factor 3–6) often destabilizes peak-shape refinement;
  do not use rebinning to game Rwp.

## 2. “Ouch #8: no reflections in data range”

Exact message:

```text
Ouch #8: no reflections in data range.
Rethink PWDR limits for phase ... and histogram ...
```

Common causes and fixes:

1. **Cell collapsed or drifted after a bad cell refinement**
   - Reset the phase cell to the CIF values.
   - Re-run background/scale/zero first; do not refine the cell until the
     reflection list is valid.
2. **Wrong/incompatible CIF space-group setting**
   - Check the CIF symmetry operations against GSAS-II.
   - P4/mbm CIFs (e.g. COD 2002944, 2310805) may have 8 symmetry operations
     instead of GSAS-II's 16 and fail. Standardize via Bilbao or reject.
   - Bilbao “CIF to Standard Setting” requires a `BCS_API_KEY`; without it
     GSAS-II cannot fix the setting automatically.
3. **Manually built high-symmetry phase**
   - Adding atoms manually to a cubic `P m -3 m` phase can produce a corrupted
     reflection list (huge 2θ, negative multiplicity). Use a CIF with proper
     site symmetry instead of manual `add_atom` for high-symmetry phases.
   - `Pm-3m` CIF 4002948 produced a bad reflection list; pure `1011064.cif`
     worked (but the fit was poor).
4. **Histogram limits wrong**
   - Check `hist.data['Limits']`; reset to the data range.
5. **Cell/phase not linked to histogram**
   - Ensure the phase was added with `histograms=[hist]`.

## 3. Scale/SVD singularity

Exact warning:

```text
SVD problem(s) likely from:
  :0:Scale
Note highly correlated parameters:
 ** 0:0:Scale and :0:Scale (@100.00%)
```

- Cause: both the histogram scale and the phase scale are being refined for a
  single phase; they are 100% correlated.
- Fix:
  - Single phase: refine the **histogram scale**, set phase HAP `Scale` False.
  - Two phases: fix histogram scale; fix one phase scale; refine the other.
  - Never refine every phase scale and the histogram scale together.

## 4. Zero vs sample Shift correlation

Exact warning:

```text
 ** :0:Zero and :0:Shift (@99.99%)
```

- Cause: zero offset and sample displacement have nearly identical angular
  dependence over a limited 2θ range.
- Fix: refine **zero only** (recommended) or **shift only**, not both.
- If shift is refined alone, check its sign/units and whether it is physical;
  a value of thousands of µm is a sign of divergence.

## 5. Negative or absurd ADPs

Symptoms:
- `O1 Uiso = -0.35`, `B-site cation Uiso = -5.6`, `adp_min = -85`.
- Large positive O Uiso compensating for profile mismatch.

Fixes:
1. Fix O Uiso at 0.01–0.03 Å²; refine only cation ADPs.
2. Tie equivalent atoms:
   - A site: host/substituent cations share `AUiso`.
   - B site: host/substituent cations share `AUiso`.
3. If a cation Uiso goes negative, fix it at 0.01 and re-converge.
4. Do not interpret unphysical ADPs as real disorder.

## 6. Negative or >1.2 occupancy

Symptoms:
- `substituent_host occupancy = -0.08`.
- Sum of A-site occupancies not equal to 1.
- Zero-occupancy atoms refining to huge Uiso (e.g. mixed R3c site labels
  with occupancy 0 and Uiso ~1e6).

Fixes:
- Keep nominal occupancies unless there is strong evidence.
- If refining, add equation constraints:
  - A site: host + substituents = 1.
  - B site: host + substituents = 1.
- For zero-occupancy atoms: `occupancy=0`, `uiso=0.01`,
  `refinement_flags=' '` (never refine).
- If an occupancy becomes negative, revert to nominal.

## 7. Size / microstrain instability

Symptoms:
- Size refines to 0.001 µm (lower bound).
- Mustrain becomes negative (e.g. −416, −745 µstrain).
- Rwp improves slightly but parameters are unphysical.

Fix:
- Fix size = 1 µm and mustrain = 1000 µstrain (resolution limit).
- Report that sample broadening is at the instrumental resolution limit.
- Only accept size/strain if both are positive and stable across stages.

## 8. Spherical-harmonics preferred orientation

Symptoms:
- SH6 coefficients can reach 5–12 in overfitted refinements.
- Rwp improves by 0.3–0.7% but the texture is not independently proven.

Fix:
- Treat SH as empirical intensity correction, not proven texture.
- If coefficients are large, turn SH off or use March-Dollade.
- Do not add SH order 8 just to lower Rwp; improvements are usually <0.05%
  and coefficients grow.

## 9. Two-phase refinement

Symptoms:
- Second phase scale goes to 0 or to 4.6; Rwp worsens to 40–70%.
- Phase fractions have enormous esd.
- Overlapping peaks cause scale/cell/ADP correlations.

Fixes:
1. Freeze the main phase (atoms, cell, scale).
2. Fix histogram scale.
3. Refine only the second-phase scale and cell.
4. Initialize the second scale at 0.02–0.05.
5. Accept only if:
   - second fraction >2–3% and esd significant;
   - Rwp improves >0.5–1%;
   - Bragg R and characteristic residuals improve.
6. If accepted, run full two-phase with both phases’ cells/atoms and
   constraints.
7. For a minority high-temperature phase, a fraction <0.5% is not meaningful
   even if the esd is small.

## 10. Le Bail / extraction errors

Exact message:

```text
Error message: 'RefList'
***** Refinement error *****
```

- Cause: Le Bail was requested before a reflection list existed.
- Fix: run one Rietveld cycle first to generate the reflection list, then set
  `LeBail=True`; or skip Le Bail and use Rietveld.
- Le Bail is a profile-only diagnostic; it does not validate the structural
  model.

## 11. Rebinned data

Symptoms:
- Factor 4–6 rebinning leads to Rwp 50–60%, cell collapse, or “no reflections”.
- Factor 2 gives Rwp worse than the original step.

Fix:
- Do not rebin to improve Rwp. Coarse bins lose peak-shape information.
- If rebinning is required for data size, propagate Poisson errors and use a
  robust background/profile protocol; validate against the original data.

## 12. Plot save error (Windows-mounted workspace)

Exact error:

```text
OSError: [Errno 22] Invalid argument: '.../figure.png'
```

- Cause: an existing file on the mounted filesystem refuses to be overwritten
  (or is held by another process).
- Fix:
  - `os.remove(out)` before `savefig`, if it exists.
  - Wrap plot generation in try/except so a plot failure does not invalidate a
    completed refinement.
  - Save with `facecolor='white'`, then convert to RGB TIFF with Pillow.
  - Use LZW compression; write 400 DPI for journal submission.

## 13. Plot layout problems

Symptoms:
- Rwp/GOF text overlaps the tallest peak.
- Legend overlaps bars/peaks.

Fixes:
- Add top margin ≈0.18 × intensity span.
- Use short metrics: `Rwp = ...%` and `GOF (χ²) = ...`.
- Put metrics in the upper-left; legend upper-right.
- Do not put a long “raw/excluded” line inside the plot; keep it in the caption
  or summary table.
- For bar charts, omit values >26% or use a broken axis; otherwise bars clip.

## 14. CIF / phase-assignment pitfalls

- **P/Q/R are nearly degenerate in lab Cu Kα XRD.** Rwp differences of
  0.1–1% are not sufficient to prove a phase. Use dielectric/neutron/
  synchrotron/PDF evidence and difference plots.
- **Pbcm vs Pbma**: same tilt family, different setting; Pbcm can be nearly
  degenerate with Pbma. Do not call it a new phase without other evidence.
- **R3c**: R3c perovskite CIFs may be relevant, but R3c often fits worse than P/Q in
  lab XRD. Zero-occupancy atoms must be deactivated.
- **6-layer Pnma**: many atoms, slow, easily unstable; only use with strong
  constraints and as a minority candidate.
- **High-temperature phases (Cmcm, P4/mbm, Pm-3m)**: unlikely as RT majority;
  test only as minority/average structures. P4/mbm CIFs may have incompatible
  symmetry; Pm-3m CIF 4002948 may have a reflection-list bug.
- **Do not force R to match dielectric data.** If dielectric transitions
  decrease below RT with doping, the RT phase is on the high-temperature side;
  this is often P→Q, not P→R. Near a P/Q phase boundary the two models can be
  statistically indistinguishable; use dielectric or local-structure evidence
  as a tie-breaker, not Rwp alone.
- **Nanoscale/relaxor coexistence**: average XRD can be P/Q while local domains
  are R-like; this is not necessarily a contradiction. Confirm with PDF/TEM/
  neutron.

## 15. Quick diagnostic sequence

1. Does the `.gpx` have a valid reflection list?
   - `hist.data['Reflection Lists'][phase]['RefList']` non-empty and 2θ values
     within the data range.
2. Are histogram and phase scales both refined?
   - Check `hist.SampleParameters['Scale']` and phase `Scale`.
3. Is zero or shift singular?
   - Check `Rvals['msg']` / `lst` correlations.
4. Are any cation ADPs negative?
   - `check_convergence.py --gpx ... --adp-min 0`.
5. Are occupancies negative or >1.2?
   - `check_convergence.py --gpx ...`.
6. Is the second phase fraction >2–3% and significant?
   - Check `ComputeMassFracs()` and esd.
7. Is the residual dominated by artifacts?
   - Plot obs/calc/difference; check W Lα/Cu Kβ/Al windows.
8. Is the residual dominated by strong peak shape?
   - Improve profile/background; do not add phases blindly.
9. Does the cell volume follow a smooth trend with composition?
   - A discontinuous volume often indicates a bad phase/cell assignment.
10. Does the phase assignment agree with independent evidence?
    - Dielectric, Raman, neutron, synchrotron, PDF, TEM.
