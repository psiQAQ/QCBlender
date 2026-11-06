# File formats and scientific data

**Bold** means implemented parsing (stored data), computation (derived data), or export (output profiles), within the stated conditions. Plain text means format-carried but unsupported/unverified data. Bold does not imply all pipeline stages, every producer version, or independent scientific validation.

Export here means the listed result outputs, not rewriting the original input format. “Not verified” does not mean “impossible”. Project persistence is documented separately.

Audit baseline: `ff7e32499fe3073d0d7ff1ab35078dc9ab01e164` · 2026-11-06. Source review, not a new Blender/scientific runtime qualification. Optional fields depend on the actual calculation and file contents.

## Main import formats

### Gaussian FCHK (gaussian-fchk)

[.fchk, .fch](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/f_formchk.htm) · `producer_defined`

Real, non-periodic, all-electron HF/DFT within evaluate.prepare() gates; a parsed file is not proof of convergence.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| **Elements and atomic coordinates** | Stored | Implemented | Implemented | Not applicable | Conditional | Not verified |
| **Basis functions; MO coefficients, occupations and energies** | Stored | Implemented | Implemented | Not applicable | Not verified | Not verified |
| **Available SCF and other one-particle density matrices** | Stored | Implemented | Implemented | Not applicable | Not verified | Not verified |
| **Printed total energy, atomic charges and dipole** | Stored | Implemented | Implemented | Not applicable | Conditional | Not verified |
| **Molecular orbital amplitude ψᵢ(r)** | Derived | Not applicable | Not applicable | Conditional | Conditional | Not verified |
| **Total, α, β and spin electron densities** | Derived | Not applicable | Not applicable | Conditional | Conditional | Not verified |
| **Electrostatic potential (nuclear + electronic)** | Derived | Not applicable | Not applicable | Conditional | Conditional | Not verified |
| Cartesian Hessian / force constants and dipole derivatives | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |
| Correlated-density spatial fields | Derived | Not applicable | Not applicable | Not supported | Not supported | Not verified |

**Elements and atomic coordinates** — Condition: Only when the relevant records are present and valid. Units: `source bohr; normalized Å`. Format reference: [fchk](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/f_formchk.htm). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

**Basis functions; MO coefficients, occupations and energies** — Condition: Only when the relevant records are present and valid. Units: `atomic units; basis conventions retained`. Format reference: [fchk](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/f_formchk.htm). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py).

**Available SCF and other one-particle density matrices** — Condition: The adapter retains available matrices. Only qualified SCF matrices participate in the current field evaluator. Units: `producer/quantity dependent`. Format reference: [fchk](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/f_formchk.htm). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py).

**Printed total energy, atomic charges and dipole** — Condition: Only when the relevant records are present and valid. Units: `energy hartree; charge e; dipole e·bohr`. Format reference: [fchk](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/f_formchk.htm). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

**Molecular orbital amplitude ψᵢ(r)** — Condition: Real, non-periodic, all-electron HF/DFT within evaluate.prepare() gates; a parsed file is not proof of convergence. Units: `bohr^(-3/2)`. Format reference: [fchk](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/f_formchk.htm). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [evaluate](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/evaluate.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

**Total, α, β and spin electron densities** — Condition: Real, non-periodic, all-electron HF/DFT within evaluate.prepare() gates; a parsed file is not proof of convergence. Units: `electron/bohr³`. Format reference: [fchk](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/f_formchk.htm). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [evaluate](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/evaluate.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

**Electrostatic potential (nuclear + electronic)** — Condition: Real, non-periodic, all-electron HF/DFT within evaluate.prepare() gates; a parsed file is not proof of convergence. Units: `hartree/e`. Format reference: [fchk](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/f_formchk.htm). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [evaluate](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/evaluate.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

Cartesian Hessian / force constants and dipole derivatives — Condition: Possible FCHK records are not transferred by read_fchk(); do not advertise FCHK vibration playback. Units: `producer/quantity dependent`. Format reference: [fchk](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/f_formchk.htm). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py).

Correlated-density spatial fields — Condition: Storing a correlated density matrix does not qualify its field evaluation. Units: `producer/quantity dependent`. Format reference: [fchk](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/f_formchk.htm). QCBlender evidence: [evaluate](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/evaluate.py).

### Gaussian output (gaussian-log)

[.log, .out](https://cclib.github.io/data.html) · `producer_output`

Gaussian-specific, selected job. No generic ORCA .out support. Multi-geometry jobs cannot silently bind per-atom properties to the final geometry.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| **Atomic coordinates; qualified optimization frames** | Stored | Implemented | Implemented | Not applicable | Conditional | Not verified |
| **Method-resolved energies and convergence records** | Stored | Implemented | Implemented | Not applicable | Conditional | Conditional |
| **Atomic charges and dipole** | Stored | Implemented | Implemented | Not applicable | Conditional | Not verified |
| **Normal-mode displacements, frequencies and IR intensities** | Stored | Implemented | Implemented | Not applicable | Conditional | Conditional |
| **Printed excitation/state-selected energies** | Stored | Implemented | Implemented | Not applicable | Not verified | Not verified |
| Printed MO coefficients and basis records | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |
| Raman activities | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |
| Oscillator strengths and transition properties | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |
| NMR shielding tensors | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |

**Atomic coordinates; qualified optimization frames** — Condition: Only when the relevant records are present and valid. Units: `Å`. Format reference: [cclib](https://cclib.github.io/data.html). QCBlender evidence: [log](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/gaussian_log.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

**Method-resolved energies and convergence records** — Condition: Only when the relevant records are present and valid. Units: `normalized hartree; original units retained`. Format reference: [cclib](https://cclib.github.io/data.html). QCBlender evidence: [log](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/gaussian_log.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

**Atomic charges and dipole** — Condition: Requires an unambiguous geometry association in the selected job. Units: `e; Debye`. Format reference: [cclib](https://cclib.github.io/data.html). QCBlender evidence: [log](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/gaussian_log.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

**Normal-mode displacements, frequencies and IR intensities** — Condition: Only when the relevant records are present and valid. Units: `cm⁻¹; km/mol; normalized display displacements`. Format reference: [cclib](https://cclib.github.io/data.html). QCBlender evidence: [log](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/gaussian_log.py) · [export](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/data_export.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

**Printed excitation/state-selected energies** — Condition: Energy-event parsing only; not full TD spectra, NTO or hole–electron analysis. Units: `producer/quantity dependent`. Format reference: [cclib](https://cclib.github.io/data.html). QCBlender evidence: [log](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/gaussian_log.py).

Printed MO coefficients and basis records — Condition: Only when the relevant records are present and valid. Units: `producer/quantity dependent`. Format reference: [cclib](https://cclib.github.io/data.html). QCBlender evidence: [log](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/gaussian_log.py).

Raman activities — Condition: Only when the relevant records are present and valid. Units: `producer convention`. Format reference: [cclib](https://cclib.github.io/data.html). QCBlender evidence: [log](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/gaussian_log.py).

Oscillator strengths and transition properties — Condition: Only when the relevant records are present and valid. Units: `producer/quantity dependent`. Format reference: [cclib](https://cclib.github.io/data.html). QCBlender evidence: [log](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/gaussian_log.py).

NMR shielding tensors — Condition: Only when the relevant records are present and valid. Units: `producer/quantity dependent`. Format reference: [cclib](https://cclib.github.io/data.html). QCBlender evidence: [log](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/gaussian_log.py).

### Gaussian Cube / scalar-grid profiles (cube)

[.cube, .cub](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_cubegen.htm) · `producer_defined_with_variants`

Single or interleaved multiple scalar datasets, including indexed MO cubes; full affine grids. Positive-count scalar files remain unknown until quantity/unit assignment. No automatic unit conversion.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| **Atomic coordinates and affine sampling grid** | Stored | Implemented | Implemented | Not applicable | Conditional | Not verified |
| **Sampled MO amplitudes (single / multiple)** | Stored | Implemented | Implemented | Not applicable | Conditional | Not verified |
| **Electron / spin / α / β density grids** | Stored | Conditional | Conditional | Not applicable | Conditional | Not verified |
| **Electrostatic-potential grids** | Stored | Conditional | Conditional | Not applicable | Conditional | Not verified |
| **Other externally computed scalar fields** | Stored | Conditional | Conditional | Not applicable | Conditional | Not verified |
| Density-plus-gradient / tensor-specific combined layouts | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |

**Atomic coordinates and affine sampling grid** — Condition: Only when the relevant records are present and valid. Units: `source bohr; all-negative voxel-count Å convention accepted`. Format reference: [cube](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_cubegen.htm). QCBlender evidence: [cube](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/cube.py) · [cube-tests](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/tests/test_science_cube.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

**Sampled MO amplitudes (single / multiple)** — Condition: Only when the relevant records are present and valid. Units: `bohr^(-3/2) for identified MO profile`. Format reference: [cube](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_cubegen.htm). QCBlender evidence: [cube](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/cube.py) · [cube-tests](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/tests/test_science_cube.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

**Electron / spin / α / β density grids** — Condition: Read as scalar values; semantic identity must come from the calculation and explicit declaration. Units: `explicitly assigned; commonly electron/bohr³`. Format reference: [cube](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_cubegen.htm). QCBlender evidence: [cube](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/cube.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

**Electrostatic-potential grids** — Condition: Only when the relevant records are present and valid. Units: `explicitly assigned; commonly hartree/e`. Format reference: [cube](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_cubegen.htm). QCBlender evidence: [cube](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/cube.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

**Other externally computed scalar fields** — Condition: Generic named scalar display is not validation or implementation of ELF, IRI, QTAIM or their generating algorithms. Units: `producer/quantity dependent`. Format reference: [cube](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_cubegen.htm). QCBlender evidence: [cube](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/cube.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

Density-plus-gradient / tensor-specific combined layouts — Condition: Multiple numeric channels do not establish vector/tensor semantics; no dedicated decoder was found. Units: `producer/quantity dependent`. Format reference: [cube](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_cubegen.htm). QCBlender evidence: [cube](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/cube.py).

### Standard XYZ (xyz)

[.xyz](https://openbabel.org/docs/FileFormats/XYZ_cartesian_coordinates_format.html) · `de_facto`

Exactly element/atomic number + three finite Å coordinates. Same atom count/order in all frames; discrete navigation. No extxyz, extra columns, lattice/PBC or implicit energies.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| **Elements and Cartesian coordinates** | Stored | Implemented | Implemented | Not applicable | Conditional | Not verified |
| **Multiple geometry frames** | Stored | Implemented | Implemented | Not applicable | Conditional | Not verified |

**Elements and Cartesian coordinates** — Condition: Only when the relevant records are present and valid. Units: `Å`. Format reference: [xyz](https://openbabel.org/docs/FileFormats/XYZ_cartesian_coordinates_format.html). QCBlender evidence: [xyz](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/xyz.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

**Multiple geometry frames** — Condition: Only when the relevant records are present and valid. Units: `Å; no required physical time`. Format reference: [xyz](https://openbabel.org/docs/FileFormats/XYZ_cartesian_coordinates_format.html). QCBlender evidence: [xyz](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/xyz.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

## Dedicated analysis-input profiles

### IGMH / IRI paired Cube (paired-cube)

[two .cube/.cub](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md) · `application_profile`

Static reference and identical atom order, geometry and grid required. Component/fragment identity is declared, not derived.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| **External δg or IRI scalar field** | Stored | Conditional | Conditional | Not applicable | Conditional | Conditional |
| **External sign(λ₂)ρ color field** | Stored | Conditional | Conditional | Not applicable | Conditional | Conditional |

**External δg or IRI scalar field** — Condition: Only when the relevant records are present and valid. Units: `producer/quantity dependent`. Format reference: [qcb-external](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md) · [cube](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_cubegen.htm). QCBlender evidence: [external-guide](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

**External sign(λ₂)ρ color field** — Condition: Only when the relevant records are present and valid. Units: `producer/quantity dependent`. Format reference: [qcb-external](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md) · [cube](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_cubegen.htm). QCBlender evidence: [external-guide](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

### ETS-NOCV pair Cube (nocv-cube)

[.cube/.cub + pair table](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md) · `application_profile`

Pair/spin and static reference must match the imported ETS-NOCV table; not an NTO importer.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| **Channel deformation density Δρₖ(r)** | Stored | Conditional | Conditional | Not applicable | Conditional | Not verified |

**Channel deformation density Δρₖ(r)** — Condition: Only when the relevant records are present and valid. Units: `declared density unit`. Format reference: [qcb-external](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md) · [cube](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_cubegen.htm). QCBlender evidence: [external-guide](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

### ESP extrema PDB profile (esp-pdb)

[.pdb](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py) · `producer_profile`

Producer-specific C/O labels indicate maxima/minima; the B-factor field carries ESP values. This is not ordinary PDB temperature-factor semantics.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| **ESP extrema positions, kinds and values** | Stored | Conditional | Conditional | Not applicable | Conditional | Not verified |

**ESP extrema positions, kinds and values** — Condition: Only when the relevant records are present and valid. Units: `Å; explicitly declared ESP convention`. Format reference: [qcb-results](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py) · [pdb](https://www.wwpdb.org/documentation/file-format-content/format33/sect9.html). QCBlender evidence: [results](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py) · [external-guide](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md).

### QTAIM CP / path PDB profiles (aim-pdb)

[CPs.pdb, paths.pdb](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py) · `producer_profile`

Specialized CP labels/path grouping; generic proteins, residues and crystallographic models are not supported through this entry.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| **Critical-point positions/types and sampled topological paths** | Stored | Conditional | Conditional | Not applicable | Conditional | Not verified |
| Generic molecular/residue models and PDB annotations | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |

**Critical-point positions/types and sampled topological paths** — Condition: Only when the relevant records are present and valid. Units: `Å`. Format reference: [qcb-results](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py) · [pdb](https://www.wwpdb.org/documentation/file-format-content/format33/sect9.html). QCBlender evidence: [results](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py) · [external-guide](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md).

Generic molecular/residue models and PDB annotations — Condition: Only when the relevant records are present and valid. Units: `producer/quantity dependent`. Format reference: [qcb-results](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py) · [pdb](https://www.wwpdb.org/documentation/file-format-content/format33/sect9.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py).

### QTAIM property-text profile (aim-properties)

[CPprop.txt](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py) · `producer_profile`

Reads key/value records for known CP identifiers. A numeric label is not a guarantee that all units or theoretical definitions have been normalized.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| **Printed critical-point property records** | Stored | Conditional | Conditional | Not applicable | Conditional | Not verified |

**Printed critical-point property records** — Condition: Only when the relevant records are present and valid. Units: `source-specific; retain labels`. Format reference: [qcb-results](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py). QCBlender evidence: [results](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py).

### ESP area-table profile (esp-area)

[.txt](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py) · `producer_profile`

Requires recognized Center/Area header and valid bins; no generic TXT parser or automatic new surface calculation.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| **ESP intervals, surface areas and percentages** | Stored | Conditional | Conditional | Not applicable | Conditional | Conditional |

**ESP intervals, surface areas and percentages** — Condition: Only when the relevant records are present and valid. Units: `declared potential / area units; %`. Format reference: [qcb-results](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py). QCBlender evidence: [results](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py) · [export](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/data_export.py).

### NBO blocks in Gaussian output (nbo-log)

[Gaussian .log/.out](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md) · `producer_profile`

Explicit Gaussian job and NBO block selection; NBO identifiers are not canonical MO indices.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| **NBO occupations, energies and atom/type identities** | Stored | Conditional | Conditional | Not applicable | Conditional | Not verified |
| **Donor–acceptor second-order stabilization E(2)** | Stored | Conditional | Conditional | Not applicable | Conditional | Not verified |

**NBO occupations, energies and atom/type identities** — Condition: Only when the relevant records are present and valid. Units: `occupation in electrons; orbital energy hartree`. Format reference: [qcb-external](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md). QCBlender evidence: [nbo](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/nbo.py) · [external-guide](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

**Donor–acceptor second-order stabilization E(2)** — Condition: Only when the relevant records are present and valid. Units: `E(2) kcal/mol; ΔE and Fij hartree`. Format reference: [qcb-external](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md). QCBlender evidence: [nbo](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/nbo.py) · [external-guide](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

### Ordered IRC FCHK manifest (irc-manifest)

[.csv + .fchk/.fch](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md) · `project_contract`

UTF-8 step,fchk columns, contiguous 1-based steps, unique files. The manifest references data; it does not itself contain wavefunctions.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| **Ordered IRC geometries and per-step energies** | Stored | Conditional | Conditional | Not applicable | Conditional | Conditional |

**Ordered IRC geometries and per-step energies** — Condition: Only when the relevant records are present and valid. Units: `Å; hartree`. Format reference: [qcb-external](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md) · [csv](https://www.rfc-editor.org/rfc/rfc4180). QCBlender evidence: [external-guide](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md) · [export](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/data_export.py).

### Mayer text + step manifest (mayer-profile)

[.txt + .csv](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py) · `project_contract`

Recognized Mayer text blocks; step,mayer_output manifest must match the IRC steps and atom-pair set.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| **Mayer bond orders and stepwise evolution** | Stored | Conditional | Conditional | Not applicable | Conditional | Conditional |

**Mayer bond orders and stepwise evolution** — Condition: Only when the relevant records are present and valid. Units: `dimensionless`. Format reference: [qcb-results](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py) · [qcb-external](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md) · [csv](https://www.rfc-editor.org/rfc/rfc4180). QCBlender evidence: [results](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py) · [external-guide](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md) · [export](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/data_export.py).

### ETS-NOCV pair-table profile (ets-table)

[.txt](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py) · `producer_profile`

Recognized Pair/Energy/Orbital table, explicit spin and energy units; placeholder or conflicting records are rejected.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| **Pair energies, NOCV eigenvalues and orbital energies** | Stored | Conditional | Conditional | Not applicable | Conditional | Not verified |

**Pair energies, NOCV eigenvalues and orbital energies** — Condition: Only when the relevant records are present and valid. Units: `declared kcal/mol or hartree; eigenvalues dimensionless`. Format reference: [qcb-results](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py). QCBlender evidence: [results](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py) · [external-guide](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md).

### Gaussian CSGT/AICD source bundle (aicd-bundle)

[JSON declaration + tensor dump + input + log](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/aicd.py) · `project_contract`

Closed-shell singlet, fixed matching geometry, verified CSGT route and tensor source identity. Finite-grid remapping is for display; it does not recompute the quantum response.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| **Sampled current-response tensors and quadrature weights** | Stored | Conditional | Conditional | Not applicable | Conditional | Conditional |
| **AICD anisotropy and selected-direction response vectors** | Derived | Not applicable | Not applicable | Conditional | Conditional | Conditional |

**Sampled current-response tensors and quadrature weights** — Condition: Only when the relevant records are present and valid. Units: `tensors: atomic current-density / atomic field; weights: original quadrature convention`. Format reference: [qcb-aicd](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/aicd.py). QCBlender evidence: [aicd](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/aicd.py) · [export](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/data_export.py).

**AICD anisotropy and selected-direction response vectors** — Condition: Only when the relevant records are present and valid. Units: `response per unit field; normalized direction`. Format reference: [qcb-aicd](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/aicd.py). QCBlender evidence: [aicd](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/aicd.py) · [export](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/data_export.py).

### Surface-distance projection profile (surface-projection)

[three-column data + scan declaration/log](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md) · `project_contract`

Two-dimensional depth map, not a three-dimensional volume. Unscaled Å source, oriented static reference, valid/missed/unknown states.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| **2D surface-distance samples and validity states** | Stored | Conditional | Conditional | Not applicable | Conditional | Conditional |

**2D surface-distance samples and validity states** — Condition: Only when the relevant records are present and valid. Units: `Å; depth = z_hit − z_start`. Format reference: [qcb-validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md) · [qcb-export](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/data_export.py). QCBlender evidence: [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md) · [export](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/data_export.py).

## External conversion

### Gaussian binary checkpoint (conversion only) (gaussian-chk)

[.chk](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_formchk.htm) · `producer_binary`

Run Gaussian formchk externally, then import the resulting FCHK. QCBlender does not directly read CHK or automatically invoke formchk in the audited path.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| Geometry and checkpoint wavefunction/property records | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |

Geometry and checkpoint wavefunction/property records — Condition: Only when the relevant records are present and valid. Units: `producer/quantity dependent`. Format reference: [formchk](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_formchk.htm). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py).

## Result export

### Scientific CSV + metadata export (result-csv)

[.csv + metadata.json](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/data_export.py) · `project_contract`

Output-specific column schemas. Not round-trip FCHK/Cube export and not a universal CSV importer. Summary export is Markdown + metadata.json.

Original-format writing: Profile-specific persistence / output only

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| **IR, optimization, IRC, Mayer, profiles, paired voxels, ESP area, projection and AICD tables** | Output | Not supported | Not applicable | Not applicable | Not applicable | Conditional |

**IR, optimization, IRC, Mayer, profiles, paired voxels, ESP area, projection and AICD tables** — Condition: Only when the relevant records are present and valid. Units: `producer/quantity dependent`. Format reference: [qcb-export](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/data_export.py) · [csv](https://www.rfc-editor.org/rfc/rfc4180). QCBlender evidence: [export](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/data_export.py).

## Project persistence

### QCBlender project pair (project-pair)

[.blend + .qcdata/](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/README.md) · `project_contract`

Scene and scientific arrays/provenance are separate but must move together. This is project persistence, not a new general-purpose quantum-chemistry exchange format. Original source outputs should be archived separately.

Original-format writing: Profile-specific persistence / output only

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| **Scene, cached arrays and provenance** | Stored | Conditional | Conditional | Not applicable | Conditional | Conditional |

**Scene, cached arrays and provenance** — Condition: Only when the relevant records are present and valid. Units: `per-record scientific units`. Format reference: [qcb-project](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/README.md). QCBlender evidence: [readme](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/README.md) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

## Candidate formats — not implemented

P1/P2/P3 are recommendations from this audit, not accepted milestones or release dates. All candidate importers remain unsupported.

### Molden (molden)

[.molden, .molden.input](https://www.theochem.ru.nl/molden/molden_format.html) · `creator_defined`

Prioritize Gaussian-type basis/MO interchange. Validate spherical/Cartesian ordering and normalization per producer; optional frequency sections require separate acceptance.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| Atomic coordinates | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |
| Basis/primitive functions, MO coefficients and occupations | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |
| Orbital and density fields from complete supported records | Derived | Not applicable | Not applicable | Not supported | Not supported | Not supported |
| Optional modes, frequencies and IR/Raman intensities | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |

Atomic coordinates — Condition: Only when the relevant records are present and valid. Units: `source convention`. Format reference: [molden](https://www.theochem.ru.nl/molden/molden_format.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

Basis/primitive functions, MO coefficients and occupations — Condition: Only when the relevant records are present and valid. Units: `source convention`. Format reference: [molden](https://www.theochem.ru.nl/molden/molden_format.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

Orbital and density fields from complete supported records — Condition: Only when the relevant records are present and valid. Units: `quantity-dependent`. Format reference: [molden](https://www.theochem.ru.nl/molden/molden_format.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

Optional modes, frequencies and IR/Raman intensities — Condition: Only when the relevant records are present and valid. Units: `section-dependent`. Format reference: [molden](https://www.theochem.ru.nl/molden/molden_format.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

### ORCA JSON (orca_2json) (orca-json)

[.json](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/orca_2json.html) · `producer_schema`

Prefer a versioned documented schema over reverse engineering GBW. Presence of densities requires the exporter input/settings; not every JSON is ORCA data.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| Atomic coordinates | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |
| Basis/primitive functions, MO coefficients and occupations | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |
| Orbital and density fields from complete supported records | Derived | Not applicable | Not applicable | Not supported | Not supported | Not supported |
| Optional density matrices and integrals | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |

Atomic coordinates — Condition: Only when the relevant records are present and valid. Units: `source convention`. Format reference: [orca-json](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/orca_2json.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

Basis/primitive functions, MO coefficients and occupations — Condition: Only when the relevant records are present and valid. Units: `source convention`. Format reference: [orca-json](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/orca_2json.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

Orbital and density fields from complete supported records — Condition: Only when the relevant records are present and valid. Units: `quantity-dependent`. Format reference: [orca-json](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/orca_2json.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

Optional density matrices and integrals — Condition: Only when the relevant records are present and valid. Units: `ORCA convention`. Format reference: [orca-json](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/orca_2json.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

### ORCA output (orca-log)

[.out, .log](https://www.faccts.de/docs/orca/6.1/manual/contents/quickstartguide/running.html) · `producer_output`

Needs program detection and a new adapter; renaming an ORCA output to .log does not make it a Gaussian file. Start with geometry/energy/vibration records.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| Atomic coordinates and optimization frames | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |
| Printed energies, charges and vibrational results | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |

Atomic coordinates and optimization frames — Condition: Only when the relevant records are present and valid. Units: `Å / producer convention`. Format reference: [orca-run](https://www.faccts.de/docs/orca/6.1/manual/contents/quickstartguide/running.html) · [orca-hess](https://www.faccts.de/docs/orca/6.1/manual/contents/structurereactivity/frequencies.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

Printed energies, charges and vibrational results — Condition: Only when the relevant records are present and valid. Units: `per-property`. Format reference: [orca-run](https://www.faccts.de/docs/orca/6.1/manual/contents/quickstartguide/running.html) · [orca-hess](https://www.faccts.de/docs/orca/6.1/manual/contents/structurereactivity/frequencies.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

### Multiwfn MWFN (mwfn)

[.mwfn](https://www.cambridge.org/engage/chemrxiv/article-details/62d2a74c468933e3ac5b49aa) · `creator_defined`

Promising contracted-basis interchange; confirm current producer specification and spin/matrix conventions before implementation. Imported MWFN is not execution of all Multiwfn analyses.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| Atomic coordinates | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |
| Basis/primitive functions, MO coefficients and occupations | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |
| Orbital and density fields from complete supported records | Derived | Not applicable | Not applicable | Not supported | Not supported | Not supported |

Atomic coordinates — Condition: Only when the relevant records are present and valid. Units: `source convention`. Format reference: [mwfn-paper](https://www.cambridge.org/engage/chemrxiv/article-details/62d2a74c468933e3ac5b49aa) · [mwfn](https://iodata.readthedocs.io/en/stable/_modules/iodata/formats/mwfn.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

Basis/primitive functions, MO coefficients and occupations — Condition: Only when the relevant records are present and valid. Units: `source convention`. Format reference: [mwfn-paper](https://www.cambridge.org/engage/chemrxiv/article-details/62d2a74c468933e3ac5b49aa) · [mwfn](https://iodata.readthedocs.io/en/stable/_modules/iodata/formats/mwfn.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

Orbital and density fields from complete supported records — Condition: Only when the relevant records are present and valid. Units: `quantity-dependent`. Format reference: [mwfn-paper](https://www.cambridge.org/engage/chemrxiv/article-details/62d2a74c468933e3ac5b49aa) · [mwfn](https://iodata.readthedocs.io/en/stable/_modules/iodata/formats/mwfn.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

### AIM WFX (wfx)

[.wfx](https://aim.tkgristmill.com/wfxformat.html) · `creator_defined`

XML-like, not well-formed XML. EDF/ECP, spin and fractional occupations need explicit policies; first-order data is not a complete many-electron wavefunction.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| Atomic coordinates | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |
| Primitive Gaussian functions, MO coefficients and occupations | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |
| Orbital and density fields from complete supported records | Derived | Not applicable | Not applicable | Not supported | Not supported | Not supported |
| Optional additional electron-density functions | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |

Atomic coordinates — Condition: Only when the relevant records are present and valid. Units: `source convention`. Format reference: [wfx](https://aim.tkgristmill.com/wfxformat.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

Primitive Gaussian functions, MO coefficients and occupations — Condition: Only when the relevant records are present and valid. Units: `source convention`. Format reference: [wfx](https://aim.tkgristmill.com/wfxformat.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

Orbital and density fields from complete supported records — Condition: Only when the relevant records are present and valid. Units: `quantity-dependent`. Format reference: [wfx](https://aim.tkgristmill.com/wfxformat.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

Optional additional electron-density functions — Condition: Only when the relevant records are present and valid. Units: `atomic units`. Format reference: [wfx](https://aim.tkgristmill.com/wfxformat.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

### AIM WFN (wfn)

[.wfn](https://iodata.readthedocs.io/en/latest/_modules/iodata/formats/wfn.html) · `de_facto`

Primitive, decontracted expansion; virtual orbitals and spin information are not guaranteed. Do not promise LUMO display for occupied-only files.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| Atomic coordinates | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |
| Primitive Gaussian functions, MO coefficients and occupations | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |
| Orbital and density fields from complete supported records | Derived | Not applicable | Not applicable | Not supported | Not supported | Not supported |

Atomic coordinates — Condition: Only when the relevant records are present and valid. Units: `source convention`. Format reference: [wfn](https://iodata.readthedocs.io/en/latest/_modules/iodata/formats/wfn.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

Primitive Gaussian functions, MO coefficients and occupations — Condition: Only when the relevant records are present and valid. Units: `source convention`. Format reference: [wfn](https://iodata.readthedocs.io/en/latest/_modules/iodata/formats/wfn.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

Orbital and density fields from complete supported records — Condition: Only when the relevant records are present and valid. Units: `quantity-dependent`. Format reference: [wfn](https://iodata.readthedocs.io/en/latest/_modules/iodata/formats/wfn.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

### ORCA Hessian/frequency file (orca-hess)

[.hess](https://www.faccts.de/docs/orca/6.1/manual/contents/structurereactivity/frequencies.html) · `producer_defined`

Separate vibrational contract and units; optional sections depend on the calculation.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| Atoms and coordinates | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |
| Hessian, frequencies and normal modes | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |

Atoms and coordinates — Condition: Only when the relevant records are present and valid. Units: `producer convention`. Format reference: [orca-hess](https://www.faccts.de/docs/orca/6.1/manual/contents/structurereactivity/frequencies.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

Hessian, frequencies and normal modes — Condition: Only when the relevant records are present and valid. Units: `per-section`. Format reference: [orca-hess](https://www.faccts.de/docs/orca/6.1/manual/contents/structurereactivity/frequencies.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

### Extended XYZ (libAtoms profile) (extxyz)

[.xyz, .extxyz](https://github.com/libAtoms/extxyz) · `creator_defined`

Must remain a separate parser from standard XYZ. Lattice/PBC, additional properties and force/energy units need explicit semantics.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| Atomic coordinates and frames | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |
| Lattice and periodic-boundary flags | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |
| Named per-atom values such as forces or charges; frame metadata | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |

Atomic coordinates and frames — Condition: Only when the relevant records are present and valid. Units: `producer convention`. Format reference: [extxyz](https://github.com/libAtoms/extxyz). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

Lattice and periodic-boundary flags — Condition: Only when the relevant records are present and valid. Units: `producer convention`. Format reference: [extxyz](https://github.com/libAtoms/extxyz). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

Named per-atom values such as forces or charges; frame metadata — Condition: Only when the relevant records are present and valid. Units: `producer convention`. Format reference: [extxyz](https://github.com/libAtoms/extxyz). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

### APBS OpenDX scalar profile (apbs-dx)

[.dx](https://apbs.readthedocs.io/en/latest/formats/opendx.html) · `producer_profile`

Useful for external scalar potentials. Preserve generator-defined units and origin/delta ordering; support of all OpenDX types is not implied.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| Sampled potential or other declared scalar fields | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |

Sampled potential or other declared scalar fields — Condition: Only when the relevant records are present and valid. Units: `producer-declared`. Format reference: [dx](https://apbs.readthedocs.io/en/latest/formats/opendx.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

### VTK ImageData (vtk-vti)

[.vti](https://docs.vtk.org/en/latest/vtk_file_formats/vtkxml_file_format.html) · `maintainer_defined`

General structured data arrays: physical quantities and units are application metadata, not guaranteed by the .vti suffix. Distinguish point versus cell association.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| Named scalar grids (e.g. density when declared) | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |
| Named vector or tensor arrays | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |

Named scalar grids (e.g. density when declared) — Condition: Only when the relevant records are present and valid. Units: `application-defined`. Format reference: [vtk](https://docs.vtk.org/en/latest/vtk_file_formats/vtkxml_file_format.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

Named vector or tensor arrays — Condition: Only when the relevant records are present and valid. Units: `application-defined`. Format reference: [vtk](https://docs.vtk.org/en/latest/vtk_file_formats/vtkxml_file_format.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

### ORCA binary wavefunction (orca-gbw)

[.gbw](https://www.faccts.de/docs/orca/6.1/manual/contents/quickstartguide/running.html) · `producer_binary`

Prefer external orca_2json / orca_2mkl conversion initially; direct parsing requires version-specific binary validation. A converted Cube is Cube support, not GBW support.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| Atomic coordinates | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |
| Basis/primitive functions, MO coefficients and occupations | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |

Atomic coordinates — Condition: Only when the relevant records are present and valid. Units: `source convention`. Format reference: [orca-run](https://www.faccts.de/docs/orca/6.1/manual/contents/quickstartguide/running.html) · [orca-tools](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/utilities.html) · [orca-json](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/orca_2json.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

Basis/primitive functions, MO coefficients and occupations — Condition: Only when the relevant records are present and valid. Units: `source convention`. Format reference: [orca-run](https://www.faccts.de/docs/orca/6.1/manual/contents/quickstartguide/running.html) · [orca-tools](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/utilities.html) · [orca-json](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/orca_2json.html). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

### VASP CHGCAR / CHG (vasp-chgcar)

[CHGCAR, CHG](https://vasp.at/wiki/CHGCAR) · `producer_defined`

Requires periodic-cell data model, VASP normalization and spin-block handling; copying numbers into Cube does not resolve these semantics.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| Periodic structure and lattice | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |
| Charge-density and magnetization grid records | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |

Periodic structure and lattice — Condition: Only when the relevant records are present and valid. Units: `VASP convention`. Format reference: [chgcar](https://vasp.at/wiki/CHGCAR). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

Charge-density and magnetization grid records — Condition: Only when the relevant records are present and valid. Units: `VASP stored normalization`. Format reference: [chgcar](https://vasp.at/wiki/CHGCAR). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

### VASP LOCPOT (vasp-locpot)

[LOCPOT](https://vasp.at/wiki/LOCPOT) · `producer_defined`

Keep generating flags and potential reference. Local effective potential is not automatically electrostatic potential.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| Periodic local-potential grids | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |

Periodic local-potential grids — Condition: Only when the relevant records are present and valid. Units: `eV; generating settings determine meaning`. Format reference: [locpot](https://vasp.at/wiki/LOCPOT). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

### VASP ELFCAR (vasp-elfcar)

[ELFCAR](https://vasp.at/wiki/ELFCAR) · `producer_defined`

Periodic ELF grids, not density or MO amplitudes. Preserve cell and spin conventions.

Original-format writing: Not implemented in the audited import/export paths

| Physical quantity / data | Representation | Import | Parse | Compute | Visualize | Export |
| --- | --- | --- | --- | --- | --- | --- |
| Electron localization function | Stored | Not supported | Not supported | Not applicable | Not supported | Not supported |

Electron localization function — Condition: Only when the relevant records are present and valid. Units: `dimensionless`. Format reference: [elfcar](https://vasp.at/wiki/ELFCAR). QCBlender evidence: [readers](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py) · [validation](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md).

## Source registry and authority

Original-manual mirrors and implementation documentation are labeled explicitly. No third-party manual snapshots are redistributed; no byte-level source snapshot hashes are claimed.

- **xyz** — [Open Babel: XYZ Cartesian coordinates](https://openbabel.org/docs/FileFormats/XYZ_cartesian_coordinates_format.html); `primary_implementation_documentation`; online documentation; Format definition. De facto description, not an official universal XYZ specification.
- **fchk** — [Gaussian 09: Structure of the Formatted Checkpoint File](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/f_formchk.htm); `original_manual_mirror`; Gaussian 09; FCHK version 3; Basis set data; labels; units. Original producer manual hosted by a university. The current gaussian.com/formchk/ endpoint could not be retrieved; do not label this a freshly verified G16 specification.
- **formchk** — [Gaussian 09: formchk utility](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_formchk.htm); `original_manual_mirror`; Gaussian 09; Invocation; version selection. 
- **cube** — [Gaussian 09: cubegen utility and output layouts](https://tungsten.ch.uj.edu.pl/doc/g09doc/g09ur/u_cubegen.htm); `original_manual_mirror`; Gaussian 09; kind; output file formats. Producer profile; variants are not all interchangeable. Current gaussian.com/cubegen/ could not be retrieved.
- **cclib** — [cclib parsed data](https://cclib.github.io/data.html); `primary_implementation_documentation`; 1.8.1; atomcoords; atomcharges; moments; vibrational and electronic properties. Describes parser data, not a universal log-file schema or QCBlender coverage.
- **molden** — [The Molden Format](https://www.theochem.ru.nl/molden/molden_format.html); `creator_specification`; online specification; includes Molden 4.4 conventions; Atoms; GTO; MO; geometries; vibrations. 
- **wfx** — [WFX file format specification](https://aim.tkgristmill.com/wfxformat.html); `creator_specification`; 1.0.4c; Required tags; primitive functions; MO data; EDF. WFX is XML-like but is not well-formed XML.
- **wfn** — [IOData WFN reader/writer](https://iodata.readthedocs.io/en/latest/_modules/iodata/formats/wfn.html); `primary_implementation_documentation`; online IOData source; load_one; primitive expansion. Implementation reference, not an asserted universal original WFN standard.
- **mwfn** — [IOData MWFN reader and original-format reference](https://iodata.readthedocs.io/en/stable/_modules/iodata/formats/mwfn.html); `primary_implementation_documentation`; online IOData source; MWFN convention and load_one. Primary implementation cross-check for the separately linked original MWFN definition. Producer website was not retrievable; current-format extensions need confirmation before reader implementation.
- **extxyz** — [libAtoms Extended XYZ specification](https://github.com/libAtoms/extxyz); `creator_specification`; main README as inspected; Extended XYZ specification; key/value metadata; Properties; Lattice. Separate profile from strict four-column XYZ. Force/energy meanings require producer conventions.
- **orca-json** — [ORCA: orca_2json](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/orca_2json.html); `producer_manual`; 6.1; Invocation; MOs; basis sets; densities. Density export requires corresponding .densities data; JSON is a container, this is an ORCA-specific schema.
- **orca-tools** — [ORCA utility programs](https://www.faccts.de/docs/orca/6.1/manual/contents/utilitiesvisualization/utilities.html); `producer_manual`; 6.1; orca_2mkl; interchange utilities. 
- **orca-run** — [ORCA running and generated files](https://www.faccts.de/docs/orca/6.1/manual/contents/quickstartguide/running.html); `producer_manual`; 6.1; Output files; GBW. Documents user-level contents, not a stable public binary byte layout.
- **orca-hess** — [ORCA vibrational frequencies](https://www.faccts.de/docs/orca/6.1/manual/contents/structurereactivity/frequencies.html); `producer_manual`; 6.1; Hessian files; frequency calculations. 
- **pdb** — [wwPDB coordinate format](https://www.wwpdb.org/documentation/file-format-content/format33/sect9.html); `maintainer_specification`; 3.3; ATOM; HETATM; MODEL. Defines the PDB container. Multiwfn CP/ESP conventions are separate producer profiles.
- **csv** — [RFC 4180: CSV](https://www.rfc-editor.org/rfc/rfc4180); `informational_rfc`; 4180; Section 2. Informational RFC, not a chemistry schema; QCBlender requires specific headers and meanings.
- **dx** — [APBS OpenDX scalar-data profile](https://apbs.readthedocs.io/en/latest/formats/opendx.html); `producer_manual`; online APBS documentation; Regular-grid scalar data. Only the APBS scalar profile is assessed here, not every OpenDX object type.
- **vtk** — [VTK XML file formats](https://docs.vtk.org/en/latest/vtk_file_formats/vtkxml_file_format.html); `maintainer_specification`; online VTK documentation; ImageData; PointData; CellData; DataArray. Named arrays need an independent physical-quantity/unit contract.
- **chgcar** — [VASP CHGCAR](https://vasp.at/wiki/CHGCAR); `producer_manual`; online VASP wiki; Charge density; spin blocks; PAW data. VASP grid normalization and periodic-cell semantics must be retained.
- **locpot** — [VASP LOCPOT](https://vasp.at/wiki/LOCPOT); `producer_manual`; online VASP wiki; Local-potential file. Potential definition depends on generating settings; not automatically molecular ESP.
- **elfcar** — [VASP ELFCAR](https://vasp.at/wiki/ELFCAR); `producer_manual`; online VASP wiki; Electron localization function grid. 
- **qcb-readers** — [QCBlender: qcblender/readers.py](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/readers.py); `project_contract`; ff7e32499fe3073d0d7ff1ab35078dc9ab01e164; read_source; read_fchk. Repository-specific semantics; not a general external standard.
- **qcb-external** — [QCBlender: docs/EXTERNAL_ANALYSIS_IMPORT.md](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/EXTERNAL_ANALYSIS_IMPORT.md); `project_contract`; ff7e32499fe3073d0d7ff1ab35078dc9ab01e164; Dedicated profiles and CSV headers. Repository-specific semantics; not a general external standard.
- **qcb-results** — [QCBlender: qcblender/external_results.py](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/external_results.py); `project_contract`; ff7e32499fe3073d0d7ff1ab35078dc9ab01e164; PDB/TXT record syntax. Repository-specific semantics; not a general external standard.
- **qcb-export** — [QCBlender: qcblender/data_export.py](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/data_export.py); `project_contract`; ff7e32499fe3073d0d7ff1ab35078dc9ab01e164; available_exports; _tables. Repository-specific semantics; not a general external standard.
- **qcb-aicd** — [QCBlender: qcblender/aicd.py](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/qcblender/aicd.py); `project_contract`; ff7e32499fe3073d0d7ff1ab35078dc9ab01e164; FORMAT; parse_dump; import_aicd. Repository-specific semantics; not a general external standard.
- **qcb-validation** — [QCBlender: docs/VALIDATION.md](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/docs/VALIDATION.md); `project_contract`; ff7e32499fe3073d0d7ff1ab35078dc9ab01e164; Input/scientific boundaries. Repository-specific semantics; not a general external standard.
- **qcb-project** — [QCBlender: README.md](https://github.com/psiQAQ/QCBlender/blob/ff7e32499fe3073d0d7ff1ab35078dc9ab01e164/README.md); `project_contract`; ff7e32499fe3073d0d7ff1ab35078dc9ab01e164; Project Saving & Scientific Constraints. Repository-specific semantics; not a general external standard.
- **mwfn-paper** — [mwfn: A Strict, Concise and Extensible Format for Electronic Wavefunction Storage and Exchange](https://www.cambridge.org/engage/chemrxiv/article-details/62d2a74c468933e3ac5b49aa); `creator_preprint`; Version 6, 2022-07-18; DOI 10.26434/chemrxiv-2021-lt04f-v6; Abstract, version history and supplementary-material entry. Original definition reference. Detailed fields in this audit were cross-checked against the separately linked IOData implementation; the full PDF and supplements were not analyzed here.
