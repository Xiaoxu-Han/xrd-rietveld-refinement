# Example data source and license

## Source

The example is the official **GSAS-II tutorial “Fitting laboratory X-ray powder
data for fluoroapatite”**:

- Tutorial page: <https://advancedphotonsource.github.io/GSAS-II-tutorials/LabData/Laboratory%20X.htm>
- Repository: <https://github.com/AdvancedPhotonSource/GSAS-II-tutorials>
- Directory: `LabData/data/`

Files used in this repository:

| File | Original name | Purpose |
|---|---|---|
| `FAP.XRA` | `LabData/data/FAP.XRA` | Laboratory Cu Kα powder pattern |
| `INST_XRY.PRM` | `LabData/data/INST_XRY.PRM` | GSAS instrument parameter file |
| `FAP.cif` | derived from `LabData/data/FAP.EXP` | Starting structural model (P 63/m, Ca5(PO4)3F) |

`FAP.cif` was generated from the phase block of the official `FAP.EXP` file
(cell, space group, atom coordinates, occupancies, and Uiso). No experimental
data from the authors of this repository are included.

## License

The GSAS-II tutorial data are distributed under the **GSAS-II Open Source
License** (Copyright 2010, UChicago Argonne, LLC). The full license text is
included in `examples/LICENSE_GSAS-II.txt`.

The MIT license in the repository root applies to the **code and documentation
written for this project**, not to the GSAS-II tutorial data. Redistributions of
the example data must retain the GSAS-II copyright and license notice.

## Citation

If you use the example data, cite GSAS-II and the original tutorial:

- Toby, B. H.; Von Dreele, R. B. *General Structure Analysis System (GSAS)*,
  Los Alamos National Laboratory Report LAUR 86-748 (2000).
- GSAS-II: <https://gsas-ii.readthedocs.io/>
- GSAS-II tutorials: <https://github.com/AdvancedPhotonSource/GSAS-II-tutorials>
